from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from apps.learning.models import TopicProgress
from apps.learning.services import TopicAccessService
from .models import AssessmentAttempt, AssessmentResponse


def validate_assessment_publication(assessment):
    if not assessment.pk:
        raise ValidationError("An assessment must be saved before it can be published.")

    questions = list(assessment.questions.filter(is_active=True))
    if not questions:
        raise ValidationError("A published assessment must contain at least one active question.")

    for question in questions:
        options = list(question.options.all())
        if len(options) < 2:
            raise ValidationError(
                f"Question {question.pk} must contain at least two options."
            )
        if sum(1 for option in options if option.is_correct) != 1:
            raise ValidationError(
                f"Question {question.pk} must contain exactly one correct option."
            )
        if question.marks < 1:
            raise ValidationError(
                f"Question {question.pk} must award positive marks."
            )

    return True


def build_assessment_snapshot(assessment):
    questions = list(
        assessment.questions.filter(is_active=True)
        .prefetch_related("options")
        .order_by("display_order", "id")
    )
    snapshot_questions = []
    for question in questions:
        options = list(question.options.all().order_by("display_order", "id"))
        snapshot_questions.append({
            "question_id": str(question.id),
            "question_text": question.question_text,
            "code_snippet": question.code_snippet,
            "programming_language": question.programming_language,
            "marks": question.marks,
            "explanation": question.explanation,
            "correct_option_id": str(next(option.id for option in options if option.is_correct)),
            "options": [{"option_id": str(option.id), "option_text": option.option_text} for option in options],
        })
    if assessment.shuffle_questions:
        import random
        random.shuffle(snapshot_questions)
    if assessment.shuffle_options:
        import random
        for question in snapshot_questions:
            random.shuffle(question["options"])
    return {
        "assessment_id": assessment.id,
        "passing_percentage": assessment.passing_percentage,
        "time_limit_minutes": assessment.time_limit_minutes,
        "questions": snapshot_questions,
    }


def takeable_attempt_payload(attempt):
    snapshot = attempt.question_snapshot
    expiration = None
    if snapshot.get("time_limit_minutes"):
        expiration = attempt.started_at + timedelta(minutes=snapshot["time_limit_minutes"])
    return {
        "id": attempt.id,
        "assessment_title": attempt.assessment.title,
        "topic": {"id": attempt.assessment.topic_id, "title": attempt.assessment.topic.title},
        "attempt_number": attempt.attempt_number,
        "started_at": attempt.started_at,
        "expiration_time": expiration,
        "question_count": len(snapshot["questions"]),
        "passing_percentage": snapshot["passing_percentage"],
        "status": attempt.status,
        "questions": [{
            "question_id": question["question_id"],
            "question_text": question["question_text"],
            "code_snippet": question["code_snippet"],
            "marks": question["marks"],
            "options": question["options"],
        } for question in snapshot["questions"]],
    }


def grade_answer_snapshot(snapshot, answers):
    if not isinstance(answers, list):
        raise ValidationError({"answers": "Answers must be a list."})
    answer_map = {}
    for answer in answers:
        if not isinstance(answer, dict):
            raise ValidationError({"answers": "Each answer must be an object."})
        question_id = str(answer.get("question_id", ""))
        option_id = str(answer.get("selected_option_id", ""))
        if question_id in answer_map:
            raise ValidationError({"code": "DUPLICATE_ANSWER", "detail": "A question can only be answered once."})
        if not question_id or not option_id:
            raise ValidationError({"answers": "Each answer requires question_id and selected_option_id."})
        answer_map[question_id] = option_id

    snapshot_questions = {question["question_id"]: question for question in snapshot["questions"]}
    if set(answer_map) != set(snapshot_questions):
        raise ValidationError({"code": "INCOMPLETE_SUBMISSION", "detail": "All mandatory questions must be answered."})

    total_marks = 0
    obtained_marks = 0
    correct_answers = 0
    question_results = []
    for question_id, question in snapshot_questions.items():
        selected = answer_map[question_id]
        valid_options = {option["option_id"] for option in question["options"]}
        if selected not in valid_options:
            raise ValidationError({
                "code": "INVALID_OPTION",
                "detail": "Selected option does not belong to the question.",
                "question_id": question_id,
            })
        marks = question["marks"]
        total_marks += marks
        is_correct = selected == question["correct_option_id"]
        awarded = marks if is_correct else 0
        obtained_marks += awarded
        correct_answers += 1 if is_correct else 0
        question_results.append({
            "question_id": question_id,
            "question_text": question["question_text"],
            "selected_option_id": selected,
            "is_correct": is_correct,
            "marks_awarded": awarded,
            "correct_option_id": question["correct_option_id"],
            "explanation": question["explanation"],
        })

    percentage = (
        Decimal(obtained_marks) * Decimal(100) / Decimal(total_marks)
        if total_marks else Decimal("0")
    ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return {
        "total_questions": len(snapshot_questions),
        "answered_questions": len(answer_map),
        "correct_answers": correct_answers,
        "incorrect_answers": len(snapshot_questions) - correct_answers,
        "total_marks": total_marks,
        "obtained_marks": obtained_marks,
        "percentage": percentage,
        "is_passed": percentage >= Decimal(snapshot["passing_percentage"]),
        "question_results": question_results,
    }


@transaction.atomic
def submit_attempt(attempt, answers):
    if attempt.status != AssessmentAttempt.Status.IN_PROGRESS:
        raise ValidationError({"code": "ATTEMPT_NOT_IN_PROGRESS", "detail": "This attempt cannot be submitted again."})

    snapshot = attempt.question_snapshot
    if snapshot.get("time_limit_minutes"):
        expiration = attempt.started_at + timedelta(minutes=snapshot["time_limit_minutes"])
        if timezone.now() >= expiration:
            attempt.status = AssessmentAttempt.Status.EXPIRED
            attempt.save(update_fields=["status", "updated_at"])
            raise ValidationError({"code": "ATTEMPT_EXPIRED", "detail": "The assessment attempt has expired."})

    graded = grade_answer_snapshot(snapshot, answers)
    responses = [
        AssessmentResponse(
            attempt=attempt,
            question_snapshot_reference=result["question_id"],
            selected_option_snapshot_reference=result["selected_option_id"],
            is_correct=result["is_correct"],
            marks_awarded=result["marks_awarded"],
        )
        for result in graded["question_results"]
    ]

    attempt.status = AssessmentAttempt.Status.SUBMITTED
    attempt.total_questions = graded["total_questions"]
    attempt.answered_questions = graded["answered_questions"]
    attempt.correct_answers = graded["correct_answers"]
    attempt.incorrect_answers = graded["incorrect_answers"]
    attempt.total_marks = graded["total_marks"]
    attempt.obtained_marks = graded["obtained_marks"]
    attempt.percentage = graded["percentage"]
    attempt.is_passed = graded["is_passed"]
    attempt.submitted_at = timezone.now()
    attempt.save()
    AssessmentResponse.objects.bulk_create(responses)

    topic = attempt.assessment.topic
    required = topic.assessments.filter(is_required=True, is_published=True)
    all_passed = all(
        AssessmentAttempt.objects.filter(
            student=attempt.student,
            assessment=assessment,
            status=AssessmentAttempt.Status.SUBMITTED,
            is_passed=True,
        ).exists()
        for assessment in required
    )
    progress, _ = TopicProgress.objects.get_or_create(student=attempt.student, topic=topic)
    if all_passed:
        progress.status = TopicProgress.Status.COMPLETED
        progress.assessment_passed = True
        progress.completed_at = timezone.now()
    else:
        progress.status = TopicProgress.Status.RETRY_REQUIRED
    progress.last_accessed_at = timezone.now()
    progress.save()

    service = TopicAccessService(attempt.student)
    ordered = service.published_ordered_topics(topic.module.course)
    index = next((i for i, item in enumerate(ordered) if item.id == topic.id), None)
    next_topic = None
    if index is not None and index + 1 < len(ordered):
        candidate = ordered[index + 1]
        candidate_state = service.topic_state(candidate, ordered)
        if candidate_state["is_accessible"]:
            next_topic = candidate_state

    completed_count = sum(
        TopicProgress.objects.filter(
            student=attempt.student,
            topic=item,
            status=TopicProgress.Status.COMPLETED,
        ).exists()
        for item in ordered
    )
    return {
        "attempt_number": attempt.attempt_number,
        "total_questions": attempt.total_questions,
        "answered_questions": attempt.answered_questions,
        "correct_answers": attempt.correct_answers,
        "incorrect_answers": attempt.incorrect_answers,
        "total_marks": attempt.total_marks,
        "obtained_marks": attempt.obtained_marks,
        "percentage": float(attempt.percentage),
        "passing_percentage": attempt.passing_percentage_snapshot,
        "is_passed": attempt.is_passed,
        "topic_completed": progress.status == TopicProgress.Status.COMPLETED,
        "next_topic": next_topic,
        "course_progress": {
            "completed": completed_count,
            "total": len(ordered),
            "percentage": round(completed_count * 100 / len(ordered), 2) if ordered else 0,
        },
    }

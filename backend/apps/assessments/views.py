from datetime import timedelta

from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.learning.services import TopicAccessService
from apps.learning.models import TopicProgress
from apps.core.throttles import GuestAssessmentRateThrottle
from .models import Assessment, AssessmentAttempt, GuestAssessmentAttempt
from .services import (
    build_assessment_snapshot,
    grade_answer_snapshot,
    submit_attempt,
    takeable_attempt_payload,
)


def guest_attempt_payload(attempt):
    snapshot = attempt.question_snapshot
    return {
        "token": str(attempt.token),
        "assessment_title": attempt.assessment.title,
        "topic": {"id": attempt.assessment.topic_id, "title": attempt.assessment.topic.title},
        "started_at": attempt.started_at,
        "expiration_time": attempt.expires_at,
        "question_count": len(snapshot["questions"]),
        "passing_percentage": snapshot["passing_percentage"],
        "status": attempt.status,
        "practice_mode": "guest",
        "questions": [{
            "question_id": question["question_id"],
            "question_text": question["question_text"],
            "code_snippet": question["code_snippet"],
            "marks": question["marks"],
            "options": question["options"],
        } for question in snapshot["questions"]],
    }


class GuestAssessmentStartView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [GuestAssessmentRateThrottle]

    @transaction.atomic
    def post(self, request, assessment_id):
        assessment = Assessment.objects.select_related("topic__module__course__category").filter(
            pk=assessment_id,
            is_published=True,
            topic__is_published=True,
            topic__module__course__status="PUBLISHED",
            topic__module__course__published_at__isnull=False,
            topic__module__course__category__is_active=True,
        ).first()
        if not assessment:
            return Response({"detail": "Assessment not found."}, status=status.HTTP_404_NOT_FOUND)
        if not assessment.topic.module.course.is_free:
            return Response(
                {"code": "ENROLLMENT_REQUIRED", "detail": "Enroll in this course to practice this assessment."},
                status=status.HTTP_403_FORBIDDEN,
            )

        snapshot = build_assessment_snapshot(assessment)
        if not snapshot["questions"]:
            return Response(
                {"code": "ASSESSMENT_UNAVAILABLE", "detail": "Assessment has no valid active questions."},
                status=status.HTTP_409_CONFLICT,
            )
        GuestAssessmentAttempt.objects.filter(expires_at__lt=timezone.now()).delete()
        lifetime = assessment.time_limit_minutes or 120
        attempt = GuestAssessmentAttempt.objects.create(
            assessment=assessment,
            passing_percentage_snapshot=assessment.passing_percentage,
            question_snapshot=snapshot,
            expires_at=timezone.now() + timedelta(minutes=lifetime),
        )
        return Response(guest_attempt_payload(attempt), status=status.HTTP_201_CREATED)


class GuestAssessmentSubmitView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [GuestAssessmentRateThrottle]

    @transaction.atomic
    def post(self, request, attempt_token):
        attempt = GuestAssessmentAttempt.objects.select_related(
            "assessment",
            "assessment__topic",
        ).select_for_update().filter(token=attempt_token).first()
        if not attempt:
            return Response({"detail": "Practice attempt not found."}, status=status.HTTP_404_NOT_FOUND)
        if attempt.status != GuestAssessmentAttempt.Status.IN_PROGRESS:
            return Response(
                {"code": "ATTEMPT_NOT_IN_PROGRESS", "detail": "This practice attempt cannot be submitted again."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if timezone.now() >= attempt.expires_at:
            attempt.status = GuestAssessmentAttempt.Status.EXPIRED
            attempt.save(update_fields=["status", "updated_at"])
            return Response(
                {"code": "ATTEMPT_EXPIRED", "detail": "The practice attempt has expired."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        graded = grade_answer_snapshot(attempt.question_snapshot, request.data.get("answers", []))
        attempt.status = GuestAssessmentAttempt.Status.SUBMITTED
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
        return Response({
            "practice_mode": "guest",
            "official_progress_updated": False,
            "total_questions": graded["total_questions"],
            "answered_questions": graded["answered_questions"],
            "correct_answers": graded["correct_answers"],
            "incorrect_answers": graded["incorrect_answers"],
            "total_marks": graded["total_marks"],
            "obtained_marks": graded["obtained_marks"],
            "percentage": float(graded["percentage"]),
            "passing_percentage": attempt.passing_percentage_snapshot,
            "is_passed": graded["is_passed"],
            "question_results": graded["question_results"],
        })


class AssessmentStartView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, assessment_id):
        assessment = Assessment.objects.select_related("topic__module__course").filter(
            pk=assessment_id,
            is_published=True,
            topic__is_published=True,
        ).first()
        if not assessment:
            return Response({"detail": "Assessment not found."}, status=status.HTTP_404_NOT_FOUND)

        access = TopicAccessService(request.user).require_access(assessment.topic)
        if isinstance(access, Response):
            return access

        active_attempt = AssessmentAttempt.objects.select_for_update().filter(
            student=request.user,
            assessment=assessment,
            status=AssessmentAttempt.Status.IN_PROGRESS,
        ).first()
        if active_attempt:
            snapshot_time = active_attempt.question_snapshot
            if snapshot_time.get("time_limit_minutes"):
                from datetime import timedelta
                from django.utils import timezone
                expiration = active_attempt.started_at + timedelta(minutes=snapshot_time["time_limit_minutes"])
                if timezone.now() >= expiration:
                    active_attempt.status = AssessmentAttempt.Status.EXPIRED
                    active_attempt.save(update_fields=["status", "updated_at"])
                else:
                    return Response(takeable_attempt_payload(active_attempt), status=status.HTTP_200_OK)
            else:
                return Response(takeable_attempt_payload(active_attempt), status=status.HTTP_200_OK)

        if assessment.max_attempts:
            count = AssessmentAttempt.objects.filter(
                student=request.user,
                assessment=assessment,
            ).count()
            if count >= assessment.max_attempts:
                return Response(
                    {"code": "ATTEMPT_LIMIT_REACHED", "detail": "Maximum assessment attempts reached."},
                    status=status.HTTP_409_CONFLICT,
                )

        snapshot = build_assessment_snapshot(assessment)
        if not snapshot["questions"]:
            return Response(
                {"code": "ASSESSMENT_UNAVAILABLE", "detail": "Assessment has no valid active questions."},
                status=status.HTTP_409_CONFLICT,
            )
        latest = AssessmentAttempt.objects.select_for_update().filter(
            student=request.user,
            assessment=assessment,
        ).order_by("-attempt_number").first()
        attempt = AssessmentAttempt.objects.create(
            student=request.user,
            assessment=assessment,
            attempt_number=(latest.attempt_number + 1) if latest else 1,
            total_questions=len(snapshot["questions"]),
            passing_percentage_snapshot=assessment.passing_percentage,
            question_snapshot=snapshot,
        )
        return Response(takeable_attempt_payload(attempt), status=status.HTTP_201_CREATED)


class AssessmentAttemptDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, attempt_id):
        attempt = AssessmentAttempt.objects.select_related(
            "assessment",
            "assessment__topic",
        ).filter(pk=attempt_id, student=request.user).first()
        if not attempt:
            return Response({"detail": "Attempt not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(takeable_attempt_payload(attempt))


class AssessmentAttemptSubmitView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, attempt_id):
        attempt = AssessmentAttempt.objects.select_related(
            "assessment",
            "assessment__topic",
            "assessment__topic__module",
            "assessment__topic__module__course",
        ).select_for_update().filter(
            pk=attempt_id,
            student=request.user,
        ).first()
        if not attempt:
            return Response({"detail": "Attempt not found."}, status=status.HTTP_404_NOT_FOUND)
        access = TopicAccessService(request.user).require_access(attempt.assessment.topic)
        if isinstance(access, Response):
            return access
        result = submit_attempt(attempt, request.data.get("answers", []))
        return Response(result)


class AssessmentAttemptResultView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, attempt_id):
        attempt = AssessmentAttempt.objects.select_related(
            "assessment",
            "assessment__topic",
        ).filter(pk=attempt_id, student=request.user).first()
        if not attempt:
            return Response({"detail": "Attempt not found."}, status=status.HTTP_404_NOT_FOUND)
        if attempt.status != AssessmentAttempt.Status.SUBMITTED:
            return Response(
                {"detail": "Assessment result is not available until submission."},
                status=status.HTTP_409_CONFLICT,
            )

        snapshot = attempt.question_snapshot
        responses = {
            response.question_snapshot_reference: response
            for response in attempt.responses.all()
        }
        question_results = []
        for question in snapshot["questions"]:
            response = responses.get(question["question_id"])
            question_results.append({
                "question_id": question["question_id"],
                "question_text": question["question_text"],
                "selected_option_id": response.selected_option_snapshot_reference if response else None,
                "is_correct": response.is_correct if response else False,
                "marks_awarded": response.marks_awarded if response else 0,
                "correct_option_id": question["correct_option_id"],
                "explanation": question["explanation"],
            })
        service = TopicAccessService(request.user)
        ordered = service.published_ordered_topics(attempt.assessment.topic.module.course)
        completed = sum(
            TopicProgress.objects.filter(
                student=request.user,
                topic=topic,
                status=TopicProgress.Status.COMPLETED,
            ).exists()
            for topic in ordered
        )
        next_topic = None
        topic = attempt.assessment.topic
        index = next((i for i, item in enumerate(ordered) if item.id == topic.id), None)
        if index is not None and index + 1 < len(ordered):
            candidate = ordered[index + 1]
            state = service.topic_state(candidate, ordered)
            if state["is_accessible"]:
                next_topic = {"id": candidate.id, "title": candidate.title, "is_accessible": True}
        progress_status = attempt.assessment.topic.student_progress.filter(
            student=request.user
        ).first()
        return Response({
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
            "question_results": question_results,
            "topic_completed": bool(progress_status and progress_status.status == "COMPLETED"),
            "next_topic": next_topic,
            "course_progress": {
                "completed": completed,
                "total": len(ordered),
                "percentage": round(completed * 100 / len(ordered), 2) if ordered else 0,
            },
        })


class MyAssessmentAttemptsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        attempts = AssessmentAttempt.objects.filter(
            student=request.user
        ).select_related("assessment", "assessment__topic", "assessment__topic__module__course").order_by("-started_at")

        course_slug = request.query_params.get("course")
        topic_id = request.query_params.get("topic")
        assessment_id = request.query_params.get("assessment")
        passed = request.query_params.get("passed")
        if course_slug:
            attempts = attempts.filter(assessment__topic__module__course__slug=course_slug)
        if topic_id:
            attempts = attempts.filter(assessment__topic_id=topic_id)
        if assessment_id:
            attempts = attempts.filter(assessment_id=assessment_id)
        if passed in {"true", "false"}:
            attempts = attempts.filter(is_passed=(passed == "true"))

        page_size = 20
        return Response([{
            "id": attempt.id,
            "attempt_number": attempt.attempt_number,
            "assessment": attempt.assessment.title,
            "topic": attempt.assessment.topic.title,
            "course": attempt.assessment.topic.module.course.title,
            "status": attempt.status,
            "percentage": float(attempt.percentage),
            "is_passed": attempt.is_passed,
            "started_at": attempt.started_at,
            "submitted_at": attempt.submitted_at,
        } for attempt in attempts[:page_size]])

from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.courses.models import Course, Topic
from apps.learning.models import Enrollment as CourseEnrollment, TopicProgress

from .models import (
    AssignmentSubmission,
    InternshipAssignment,
    InternshipCompletion,
    InternshipEnrollment,
    InternshipPayment,
    InternshipProject,
    MentorEvaluation,
    ProjectSubmission,
)


def course_completion_check(student, course):
    topics = list(
        Topic.objects.filter(
            module__course=course,
            module__is_published=True,
            is_published=True,
        ).order_by("module__display_order", "module__id", "display_order", "id")
    )
    if not Course.objects.publicly_visible().filter(pk=course.pk).exists() or not topics:
        return False, "Complete the published course before applying."
    if not CourseEnrollment.objects.filter(
        student=student,
        course=course,
        status__in=[CourseEnrollment.Status.ACTIVE, CourseEnrollment.Status.COMPLETED],
    ).exists():
        return False, "Enroll in the course before applying for its internship."

    progress_by_topic = {
        item.topic_id: item
        for item in TopicProgress.objects.filter(student=student, topic__in=topics)
    }
    for topic in topics:
        progress = progress_by_topic.get(topic.id)
        if not progress or progress.status != TopicProgress.Status.COMPLETED:
            return False, "Complete every published course topic before applying."
        if topic.requires_assessment and not progress.assessment_passed:
            return False, "Pass every required course assessment before applying."
    return True, ""


def enrollment_eligibility(student, program, plan):
    if program.status != program.Status.PUBLISHED:
        return False, ["This internship program is not open for enrollment."]
    if not Course.objects.publicly_visible().filter(pk=program.course_id).exists():
        return False, ["The associated course is not currently published."]
    if not plan.is_published or not program.plans.filter(pk=plan.pk).exists():
        return False, ["Choose a plan that is published for this program."]
    if plan.eligibility_requires_course_completion:
        complete, reason = course_completion_check(student, program.course)
        if not complete:
            return False, [reason]
    return True, []


@transaction.atomic
def create_pending_enrollment(student, program, plan):
    if getattr(student, "role", None) != student.Role.STUDENT:
        raise ValidationError("Only student accounts can enroll in an internship.")
    eligible, reasons = enrollment_eligibility(student, program, plan)
    if not eligible:
        raise ValidationError({"eligibility": reasons})
    if InternshipEnrollment.objects.filter(
        student=student,
        program=program,
        status__in=[
            InternshipEnrollment.Status.PAYMENT_PENDING,
            InternshipEnrollment.Status.ACTIVE,
        ],
    ).exists():
        raise ValidationError({"enrollment": "You already have a pending or active enrollment in this program."})
    enrollment = InternshipEnrollment.objects.create(
        student=student,
        program=program,
        plan=plan,
        status=InternshipEnrollment.Status.PAYMENT_PENDING,
        snapshot_price=plan.price,
        snapshot_currency=plan.currency,
        snapshot_duration_days=plan.duration_days,
        course_completion_verified=plan.eligibility_requires_course_completion,
    )
    payment = InternshipPayment.objects.create(
        enrollment=enrollment,
        amount=enrollment.snapshot_price,
        currency=enrollment.snapshot_currency,
    )
    return enrollment, payment


@transaction.atomic
def verify_payment_and_activate(payment, provider_payment_id, verified_by=None):
    payment = InternshipPayment.objects.select_for_update().select_related(
        "enrollment",
        "enrollment__student",
        "enrollment__program",
        "enrollment__plan",
    ).get(pk=payment.pk)
    if payment.status == InternshipPayment.Status.VERIFIED:
        if payment.provider_payment_id == provider_payment_id:
            return payment.enrollment
        raise ValidationError("This payment has already been verified with a different reference.")
    if payment.status != InternshipPayment.Status.PENDING:
        raise ValidationError("Only pending payments can be verified.")
    if not provider_payment_id:
        raise ValidationError("A verified provider payment reference is required.")
    if payment.amount != payment.enrollment.snapshot_price or payment.currency != payment.enrollment.snapshot_currency:
        raise ValidationError("Payment does not match the enrollment price snapshot.")

    now = timezone.now()
    payment.status = InternshipPayment.Status.VERIFIED
    payment.provider_payment_id = provider_payment_id
    payment.verified_at = now
    payment.verified_by = verified_by
    payment.save(update_fields=["status", "provider_payment_id", "verified_at", "verified_by", "updated_at"])
    enrollment = activate_verified_enrollment(payment.enrollment, payment)
    from apps.core.notifications import send_user_notification

    transaction.on_commit(lambda: send_user_notification(
        enrollment.student,
        "Internship payment confirmed",
        (
            f"Your payment of {payment.currency} {payment.amount} for "
            f"{enrollment.program.title} was verified successfully."
        ),
        "payment_confirmed",
    ))
    transaction.on_commit(lambda: send_user_notification(
        enrollment.student,
        "Your internship is now active",
        (
            f"Your enrollment in {enrollment.program.title} is active. "
            f"Your internship begins {enrollment.starts_at:%Y-%m-%d} and ends "
            f"{enrollment.ends_at:%Y-%m-%d}."
        ),
        "internship_enrollment",
    ))
    return enrollment


def activate_verified_enrollment(enrollment, payment):
    enrollment = InternshipEnrollment.objects.select_for_update().get(pk=enrollment.pk)
    if enrollment.status != InternshipEnrollment.Status.PAYMENT_PENDING:
        raise ValidationError("Only payment-pending enrollments can be activated.")
    if payment.enrollment_id != enrollment.id or payment.status != InternshipPayment.Status.VERIFIED:
        raise ValidationError("A verified payment for this enrollment is required.")
    eligible, reasons = enrollment_eligibility(enrollment.student, enrollment.program, enrollment.plan)
    if not eligible:
        raise ValidationError({"eligibility": reasons})
    start = payment.verified_at or timezone.now()
    enrollment.status = InternshipEnrollment.Status.ACTIVE
    enrollment.payment_verified_at = start
    enrollment.starts_at = start
    enrollment.ends_at = start + timedelta(days=enrollment.snapshot_duration_days)
    enrollment.save(update_fields=[
        "status",
        "payment_verified_at",
        "starts_at",
        "ends_at",
        "active_student_program_key",
        "updated_at",
    ])
    return enrollment


def require_active_enrollment(enrollment):
    if enrollment.status != InternshipEnrollment.Status.ACTIVE:
        raise ValidationError("Internship access is available only after verified payment and activation.")
    if not enrollment.payment_verified_at:
        raise ValidationError("A verified payment is required before internship access.")


@transaction.atomic
def create_assignment_submission(enrollment, assignment, payload):
    enrollment = InternshipEnrollment.objects.select_for_update().get(pk=enrollment.pk)
    require_active_enrollment(enrollment)
    if (
        not assignment.is_published
        or not assignment.module.is_published
        or assignment.module.plan_id != enrollment.plan_id
    ):
        raise ValidationError("This assignment is not available in the enrolled plan.")
    latest = AssignmentSubmission.objects.filter(
        enrollment=enrollment,
        assignment=assignment,
    ).order_by("-attempt_number", "-id").first()
    if latest and latest.status != AssignmentSubmission.Status.RESUBMISSION_REQUIRED:
        raise ValidationError("Wait for mentor feedback before submitting another attempt.")
    attempt_number = latest.attempt_number + 1 if latest else 1
    if attempt_number > assignment.max_attempts:
        raise ValidationError("The maximum number of attempts has been reached.")
    submission = AssignmentSubmission(
        enrollment=enrollment,
        assignment=assignment,
        attempt_number=attempt_number,
        **payload,
    )
    submission.full_clean()
    submission.save()
    return submission


@transaction.atomic
def create_project_submission(enrollment, project, payload):
    enrollment = InternshipEnrollment.objects.select_for_update().get(pk=enrollment.pk)
    require_active_enrollment(enrollment)
    if not project.is_published or project.plan_id != enrollment.plan_id:
        raise ValidationError("This project is not available in the enrolled plan.")
    latest = ProjectSubmission.objects.filter(
        enrollment=enrollment,
        project=project,
    ).order_by("-attempt_number", "-id").first()
    if latest and latest.status != ProjectSubmission.Status.RESUBMISSION_REQUIRED:
        raise ValidationError("Wait for mentor feedback before submitting another attempt.")
    attempt_number = latest.attempt_number + 1 if latest else 1
    if attempt_number > project.max_attempts:
        raise ValidationError("The maximum number of project attempts has been reached.")
    submission = ProjectSubmission(
        enrollment=enrollment,
        project=project,
        attempt_number=attempt_number,
        **payload,
    )
    submission.full_clean()
    submission.save()
    return submission


def latest_assignment_submission(enrollment, assignment):
    return AssignmentSubmission.objects.filter(
        enrollment=enrollment,
        assignment=assignment,
    ).order_by("-attempt_number", "-id").first()


def latest_project_submission(enrollment, project):
    return ProjectSubmission.objects.filter(
        enrollment=enrollment,
        project=project,
    ).order_by("-attempt_number", "-id").first()


def has_approved_mentor_evaluation(submission, mentor_id):
    return submission.evaluations.filter(
        mentor_id=mentor_id,
        decision=MentorEvaluation.Decision.APPROVED,
    ).exists()


def internship_progress(enrollment):
    assignments = InternshipAssignment.objects.filter(
        module__program=enrollment.program,
        module__plan=enrollment.plan,
        module__is_published=True,
        is_published=True,
        is_required=True,
    )
    projects = InternshipProject.objects.filter(
        program=enrollment.program,
        plan=enrollment.plan,
        is_published=True,
        is_required=True,
    )
    total = assignments.count() + projects.count()
    assignment_statuses = {}
    for submission in AssignmentSubmission.objects.filter(
        enrollment=enrollment,
        assignment__in=assignments,
    ).order_by("assignment_id", "-attempt_number", "-id"):
        assignment_statuses.setdefault(submission.assignment_id, submission.status)
    project_statuses = {}
    for submission in ProjectSubmission.objects.filter(
        enrollment=enrollment,
        project__in=projects,
    ).order_by("project_id", "-attempt_number", "-id"):
        project_statuses.setdefault(submission.project_id, submission.status)
    completed = sum(
        assignment_statuses.get(assignment.id) == AssignmentSubmission.Status.APPROVED
        for assignment in assignments
    ) + sum(
        project_statuses.get(project.id) == ProjectSubmission.Status.APPROVED
        for project in projects
    )
    return {
        "completed_items": completed,
        "total_items": total,
        "percentage": round(completed * 100 / total, 2) if total else 0,
    }


def completion_eligibility(enrollment):
    reasons = []
    now = timezone.now()
    if enrollment.status != InternshipEnrollment.Status.ACTIVE:
        reasons.append("Enrollment must be active.")
    if not enrollment.payment_verified_at or not InternshipPayment.objects.filter(
        enrollment=enrollment,
        status=InternshipPayment.Status.VERIFIED,
    ).exists():
        reasons.append("Payment must be verified.")
    if not enrollment.ends_at or now < enrollment.ends_at:
        reasons.append("The required internship duration has not elapsed.")
    if not enrollment.assigned_mentor_id:
        reasons.append("A mentor must be assigned.")

    assignments = InternshipAssignment.objects.filter(
        module__program=enrollment.program,
        module__plan=enrollment.plan,
        module__is_published=True,
        is_published=True,
        is_required=True,
    )
    for assignment in assignments:
        submission = latest_assignment_submission(enrollment, assignment)
        if not submission or submission.status != AssignmentSubmission.Status.APPROVED:
            reasons.append(f"Required assignment not approved: {assignment.title}.")
        elif enrollment.assigned_mentor_id and not has_approved_mentor_evaluation(
            submission,
            enrollment.assigned_mentor.user_id,
        ):
            reasons.append(f"Required assignment lacks an approved mentor evaluation: {assignment.title}.")

    projects = InternshipProject.objects.filter(
        program=enrollment.program,
        plan=enrollment.plan,
        is_published=True,
        is_required=True,
    )
    for project in projects:
        submission = latest_project_submission(enrollment, project)
        if not submission or submission.status != ProjectSubmission.Status.APPROVED:
            reasons.append(f"Required project not approved: {project.title}.")
        elif enrollment.assigned_mentor_id and not has_approved_mentor_evaluation(
            submission,
            enrollment.assigned_mentor.user_id,
        ):
            reasons.append(f"Required project lacks an approved mentor evaluation: {project.title}.")
    return {"eligible": not reasons, "reasons": reasons, "checked_at": now}


@transaction.atomic
def recommend_completion(enrollment, mentor, final_feedback):
    enrollment = InternshipEnrollment.objects.select_for_update().select_related(
        "assigned_mentor__user",
        "student",
        "program",
    ).get(pk=enrollment.pk)
    if not enrollment.assigned_mentor_id or enrollment.assigned_mentor.user_id != mentor.id:
        raise ValidationError("Only the assigned mentor can recommend completion.")
    result = completion_eligibility(enrollment)
    if not result["eligible"]:
        raise ValidationError({"completion": result["reasons"]})
    completion, created = InternshipCompletion.objects.get_or_create(
        enrollment=enrollment,
        defaults={
            "mentor": mentor,
            "final_feedback": final_feedback,
            "eligibility_verified_at": result["checked_at"],
            "mentor_approved_at": result["checked_at"],
        },
    )
    if not created:
        raise ValidationError("A final completion recommendation already exists.")
    enrollment.status = InternshipEnrollment.Status.COMPLETED
    enrollment.save(update_fields=["status", "active_student_program_key", "updated_at"])
    from apps.certificates.services import issue_certificate
    from apps.core.notifications import send_user_notification

    transaction.on_commit(lambda: send_user_notification(
        enrollment.student,
        "Internship completed",
        f"Your mentor has approved completion of {enrollment.program.title}.",
        "internship_completion",
    ))

    return completion, issue_certificate(enrollment)


@transaction.atomic
def evaluate_submission(submission, mentor, score, feedback, decision):
    submission_model = AssignmentSubmission if isinstance(submission, AssignmentSubmission) else ProjectSubmission
    submission = submission_model.objects.select_for_update().select_related(
        "enrollment__assigned_mentor__user",
        "enrollment__program",
    ).get(pk=submission.pk)
    enrollment = submission.enrollment
    if not enrollment.assigned_mentor_id or enrollment.assigned_mentor.user_id != mentor.id:
        raise ValidationError("Only the assigned mentor can evaluate this submission.")
    if enrollment.status != InternshipEnrollment.Status.ACTIVE:
        raise ValidationError("Only active internship enrollments can be evaluated.")
    if submission.status != submission.Status.SUBMITTED:
        raise ValidationError("Only pending submissions can be evaluated.")
    if mentor.role != mentor.Role.MENTOR:
        raise ValidationError("Only mentor accounts can evaluate submissions.")
    if decision not in MentorEvaluation.Decision.values:
        raise ValidationError("Select an approved evaluation decision.")
    maximum = (
        submission.assignment.max_score
        if isinstance(submission, AssignmentSubmission)
        else submission.project.max_score
    )
    if score < 0 or score > maximum:
        raise ValidationError({"score": f"Score must be between 0 and {maximum}."})
    if not feedback.strip():
        raise ValidationError({"feedback": "Feedback is required."})
    evaluation_fields = {
        "mentor": mentor,
        "score": score,
        "feedback": feedback,
        "decision": decision,
    }
    if isinstance(submission, AssignmentSubmission):
        evaluation_fields["assignment_submission"] = submission
        submission.status = (
            AssignmentSubmission.Status.APPROVED
            if decision == MentorEvaluation.Decision.APPROVED
            else AssignmentSubmission.Status.RESUBMISSION_REQUIRED
        )
    else:
        evaluation_fields["project_submission"] = submission
        submission.status = (
            ProjectSubmission.Status.APPROVED
            if decision == MentorEvaluation.Decision.APPROVED
            else ProjectSubmission.Status.RESUBMISSION_REQUIRED
        )
    evaluation = MentorEvaluation.objects.create(**evaluation_fields)
    submission.save(update_fields=["status", "updated_at"])
    return evaluation

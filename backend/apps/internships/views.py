from django.conf import settings
from pathlib import Path

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from django.http import FileResponse
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.certificates.services import certificate_eligibility, verification_url
from apps.core.throttles import PublicLearningRateThrottle
from apps.payments.services import payment_checkout_enabled

from .models import (
    AssignmentSubmission,
    InternshipAssignment,
    InternshipCompletion,
    InternshipEnrollment,
    InternshipModule,
    InternshipPayment,
    InternshipPlan,
    InternshipProgram,
    InternshipProject,
    ProjectSubmission,
)
from .permissions import IsMentor, IsStudent
from .serializers import (
    AssignmentSubmissionSerializer,
    InternshipEnrollmentCreateSerializer,
    InternshipEnrollmentListSerializer,
    InternshipModuleSerializer,
    InternshipPaymentSerializer,
    InternshipPlanSerializer,
    InternshipProgramDetailSerializer,
    InternshipProgramListSerializer,
    InternshipProjectSerializer,
    MentorEvaluationCreateSerializer,
    MentorEvaluationSerializer,
    ProjectSubmissionSerializer,
    SubmissionCreateSerializer,
)
from .services import (
    completion_eligibility,
    create_assignment_submission,
    create_pending_enrollment,
    create_project_submission,
    enrollment_eligibility,
    evaluate_submission,
    internship_progress,
    recommend_completion,
)


def validation_detail(error):
    if getattr(error, "message_dict", None):
        return error.message_dict
    messages = getattr(error, "messages", None)
    return messages if messages else str(error)


def assigned_enrollment_or_404(enrollment_id, mentor):
    profile = mentor.mentor_profile
    return get_object_or_404(
        InternshipEnrollment.objects.select_related("student", "program", "plan", "assigned_mentor"),
        pk=enrollment_id,
        assigned_mentor=profile,
        program__mentors=profile,
    )


class InternshipProgramListView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [PublicLearningRateThrottle]

    def get(self, request):
        plans = InternshipPlan.objects.filter(is_published=True)
        programs = (
            InternshipProgram.objects.filter(
                status=InternshipProgram.Status.PUBLISHED,
                course__status="PUBLISHED",
                course__category__is_active=True,
                course__published_at__isnull=False,
                plans__in=plans,
            )
            .select_related("course")
            .prefetch_related(Prefetch("plans", queryset=plans))
            .distinct()
        )
        return Response(InternshipProgramListSerializer(programs, many=True).data)


class InternshipProgramDetailView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [PublicLearningRateThrottle]

    def get(self, request, program_slug):
        program = get_object_or_404(
            InternshipProgram.objects.select_related("course").prefetch_related(
                Prefetch("plans", queryset=InternshipPlan.objects.filter(is_published=True))
            ),
            slug=program_slug,
            status=InternshipProgram.Status.PUBLISHED,
            course__status="PUBLISHED",
            course__category__is_active=True,
            course__published_at__isnull=False,
        )
        context = {}
        plan_slug = request.query_params.get("plan")
        if plan_slug:
            plan = get_object_or_404(
                InternshipPlan,
                slug=plan_slug,
                is_published=True,
                programs=program,
            )
            context["plan_id"] = plan.id
        return Response(InternshipProgramDetailSerializer(program, context=context).data)


class InternshipEligibilityView(APIView):
    permission_classes = [IsStudent]

    def get(self, request):
        program = get_object_or_404(
            InternshipProgram.objects.select_related("course"),
            slug=request.query_params.get("program"),
            status=InternshipProgram.Status.PUBLISHED,
        )
        plan = get_object_or_404(
            InternshipPlan,
            slug=request.query_params.get("plan"),
            is_published=True,
            programs=program,
        )
        eligible, reasons = enrollment_eligibility(request.user, program, plan)
        return Response({
            "eligible": eligible,
            "reasons": reasons,
            "program": program.slug,
            "plan": plan.slug,
            "course_completion_required": plan.eligibility_requires_course_completion,
        })


class InternshipEnrollmentCreateView(APIView):
    permission_classes = [IsStudent]

    def post(self, request):
        if not settings.DEBUG or not settings.ENABLE_PAID_INTERNSHIP_ENROLLMENT:
            return Response(
                {
                    "detail": "Paid internship enrollment is coming soon.",
                    "code": "feature_disabled",
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        serializer = InternshipEnrollmentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            enrollment, payment = create_pending_enrollment(
                request.user,
                serializer.validated_data["program"],
                serializer.validated_data["plan"],
            )
        except DjangoValidationError as error:
            detail = validation_detail(error)
            conflict = isinstance(detail, dict) and "enrollment" in detail
            return Response(
                {"detail": detail},
                status=status.HTTP_409_CONFLICT if conflict else status.HTTP_400_BAD_REQUEST,
            )
        except IntegrityError:
            return Response(
                {"detail": "You already have a pending or active enrollment in this program."},
                status=status.HTTP_409_CONFLICT,
            )
        return Response({
            "id": enrollment.id,
            "status": enrollment.status,
            "program": enrollment.program.slug,
            "plan": enrollment.plan.slug,
            "snapshot_price": enrollment.snapshot_price,
            "snapshot_currency": enrollment.snapshot_currency,
            "snapshot_duration_days": enrollment.snapshot_duration_days,
            "payment": InternshipPaymentSerializer(payment).data,
        }, status=status.HTTP_201_CREATED)


class MyInternshipEnrollmentsView(APIView):
    permission_classes = [IsStudent]

    def get(self, request):
        enrollments = (
            InternshipEnrollment.objects.filter(student=request.user)
            .select_related("program", "plan")
            .prefetch_related("payments")
        )
        return Response(InternshipEnrollmentListSerializer(enrollments, many=True).data)


class StudentInternshipDetailView(APIView):
    permission_classes = [IsStudent]

    def get(self, request, enrollment_id):
        enrollment = get_object_or_404(
            InternshipEnrollment.objects.select_related("program", "plan", "assigned_mentor__user")
            .prefetch_related("payments"),
            pk=enrollment_id,
            student=request.user,
        )
        payment = enrollment.payments.order_by("-created_at", "-id").first()
        active = enrollment.status in {
            InternshipEnrollment.Status.ACTIVE,
            InternshipEnrollment.Status.COMPLETED,
        }
        modules = []
        projects = []
        if active:
            module_queryset = (
                InternshipModule.objects.filter(
                    program=enrollment.program,
                    plan=enrollment.plan,
                    is_published=True,
                )
                .prefetch_related(
                    Prefetch(
                        "assignments",
                        queryset=InternshipAssignment.objects.filter(is_published=True),
                    )
                )
            )
            modules = InternshipModuleSerializer(module_queryset, many=True).data
            project_queryset = InternshipProject.objects.filter(
                program=enrollment.program,
                plan=enrollment.plan,
                is_published=True,
            )
            projects = InternshipProjectSerializer(project_queryset, many=True).data

        assignment_submissions = AssignmentSubmission.objects.filter(
            enrollment=enrollment,
        ).prefetch_related("evaluations__mentor")
        project_submissions = ProjectSubmission.objects.filter(
            enrollment=enrollment,
        ).prefetch_related("evaluations__mentor")
        completion_record = getattr(enrollment, "completion", None)
        certificate = getattr(enrollment, "certificate", None)
        certificate_requirements = certificate_eligibility(enrollment)
        if enrollment.status == InternshipEnrollment.Status.ACTIVE:
            completion = completion_eligibility(enrollment)
        elif enrollment.status == InternshipEnrollment.Status.COMPLETED and completion_record:
            completion = {"eligible": True, "reasons": [], "checked_at": completion_record.eligibility_verified_at}
        else:
            completion = {
                "eligible": False,
                "reasons": ["Enrollment must be active before completion can be evaluated."],
                "checked_at": None,
            }
        return Response({
            **InternshipEnrollmentListSerializer(enrollment).data,
            "program_description": enrollment.program.description,
            "plan_description": enrollment.plan.description,
            "payment": InternshipPaymentSerializer(payment).data if payment else None,
            "payment_checkout_enabled": payment_checkout_enabled(),
            "payments": InternshipPaymentSerializer(
                enrollment.payments.order_by("created_at", "id"),
                many=True,
            ).data,
            "mentor": (
                enrollment.assigned_mentor.user.get_full_name()
                or enrollment.assigned_mentor.user.username
            ) if enrollment.assigned_mentor_id else None,
            "modules": modules,
            "projects": projects,
            "assignment_submissions": AssignmentSubmissionSerializer(
                assignment_submissions, many=True, context={"request": request},
            ).data,
            "project_submissions": ProjectSubmissionSerializer(
                project_submissions, many=True, context={"request": request},
            ).data,
            "progress": internship_progress(enrollment) if active else {
                "completed_items": 0,
                "total_items": 0,
                "percentage": 0,
            },
            "completion_eligibility": completion,
            "completion_recommendation": {
                "feedback": completion_record.final_feedback,
                "approved_at": completion_record.mentor_approved_at,
            } if completion_record else None,
            "certificate_eligibility": certificate_requirements,
            "certificate": {
                "id": certificate.id,
                "certificate_number": certificate.certificate_number,
                "status": "revoked" if certificate.revoked_at else "issued",
                "issued_at": certificate.issued_at,
                "verification_url": verification_url(certificate),
            } if certificate else None,
        })


class StudentAssignmentSubmissionView(APIView):
    permission_classes = [IsStudent]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def post(self, request, enrollment_id, assignment_id):
        enrollment = get_object_or_404(
            InternshipEnrollment.objects.select_related("program", "plan"),
            pk=enrollment_id,
            student=request.user,
        )
        assignment = get_object_or_404(InternshipAssignment.objects.select_related("module"), pk=assignment_id)
        serializer = SubmissionCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            submission = create_assignment_submission(enrollment, assignment, serializer.validated_data)
        except DjangoValidationError as error:
            return Response({"detail": validation_detail(error)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(
            AssignmentSubmissionSerializer(submission, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class StudentProjectSubmissionView(APIView):
    permission_classes = [IsStudent]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def post(self, request, enrollment_id, project_id):
        enrollment = get_object_or_404(
            InternshipEnrollment.objects.select_related("program", "plan"),
            pk=enrollment_id,
            student=request.user,
        )
        project = get_object_or_404(InternshipProject, pk=project_id)
        serializer = SubmissionCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            submission = create_project_submission(enrollment, project, serializer.validated_data)
        except DjangoValidationError as error:
            return Response({"detail": validation_detail(error)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(
            ProjectSubmissionSerializer(submission, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class SubmissionDownloadView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, submission_kind, submission_id):
        if submission_kind == "assignments":
            model = AssignmentSubmission
        elif submission_kind == "projects":
            model = ProjectSubmission
        else:
            return Response({"detail": "Unknown submission type."}, status=status.HTTP_404_NOT_FOUND)

        submission = get_object_or_404(model.objects.select_related("enrollment__student"), pk=submission_id)
        allowed = submission.enrollment.student_id == request.user.id
        if request.user.role == request.user.Role.MENTOR and hasattr(request.user, "mentor_profile"):
            profile = request.user.mentor_profile
            allowed = allowed or (
                submission.enrollment.assigned_mentor_id == profile.id
                and submission.enrollment.program.mentors.filter(pk=profile.pk).exists()
            )
        if not allowed or not submission.attachment:
            return Response({"detail": "Submission file not found."}, status=status.HTTP_404_NOT_FOUND)
        submission.attachment.open("rb")
        return FileResponse(
            submission.attachment,
            as_attachment=True,
            filename=Path(submission.attachment.name).name,
        )


class MentorDashboardView(APIView):
    permission_classes = [IsMentor]

    def get(self, request):
        profile = request.user.mentor_profile
        program_ids = profile.assigned_programs.values_list("id", flat=True)
        enrollments = (
            InternshipEnrollment.objects.filter(
                assigned_mentor=profile,
                program_id__in=program_ids,
                status=InternshipEnrollment.Status.ACTIVE,
            )
            .select_related("student", "program", "plan")
        )
        enrollment_items = [{
            "id": item.id,
            "student_name": item.student.get_full_name() or item.student.username,
            "student_username": item.student.username,
            "program_title": item.program.title,
            "plan_name": item.plan.name,
            "starts_at": item.starts_at,
            "ends_at": item.ends_at,
            "progress": internship_progress(item),
            "completion_eligibility": completion_eligibility(item),
        } for item in enrollments]
        assignment_submissions = AssignmentSubmission.objects.filter(
            enrollment__assigned_mentor=profile,
            enrollment__program_id__in=program_ids,
            enrollment__status=InternshipEnrollment.Status.ACTIVE,
            status=AssignmentSubmission.Status.SUBMITTED,
        ).select_related("enrollment__student", "assignment", "enrollment__program")
        project_submissions = ProjectSubmission.objects.filter(
            enrollment__assigned_mentor=profile,
            enrollment__program_id__in=program_ids,
            enrollment__status=InternshipEnrollment.Status.ACTIVE,
            status=ProjectSubmission.Status.SUBMITTED,
        ).select_related("enrollment__student", "project", "enrollment__program")
        pending = [{
            "id": item.id,
            "kind": "assignment",
            "title": item.assignment.title,
            "student_name": item.enrollment.student.get_full_name() or item.enrollment.student.username,
            "program_title": item.enrollment.program.title,
            "enrollment_id": item.enrollment_id,
            "attempt_number": item.attempt_number,
            "submitted_at": item.submitted_at,
            "response_text": item.response_text,
            "submission_url": item.submission_url,
            "attachment_name": Path(item.attachment.name).name if item.attachment else None,
            "max_score": item.assignment.max_score,
        } for item in assignment_submissions] + [{
            "id": item.id,
            "kind": "project",
            "title": item.project.title,
            "student_name": item.enrollment.student.get_full_name() or item.enrollment.student.username,
            "program_title": item.enrollment.program.title,
            "enrollment_id": item.enrollment_id,
            "attempt_number": item.attempt_number,
            "submitted_at": item.submitted_at,
            "response_text": item.response_text,
            "submission_url": item.submission_url,
            "attachment_name": Path(item.attachment.name).name if item.attachment else None,
            "max_score": item.project.max_score,
        } for item in project_submissions]
        return Response({
            "assigned_students": enrollment_items,
            "assigned_programs": [{
                "slug": program.slug,
                "title": program.title,
            } for program in profile.assigned_programs.all()],
            "pending_submissions": pending,
        })


class MentorEvaluateSubmissionView(APIView):
    permission_classes = [IsMentor]

    def post(self, request, submission_kind, submission_id):
        serializer = MentorEvaluationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        profile = request.user.mentor_profile
        if submission_kind == "assignments":
            submission = get_object_or_404(
                AssignmentSubmission.objects.select_related(
                    "enrollment__assigned_mentor",
                    "enrollment__program",
                    "assignment",
                ),
                pk=submission_id,
                enrollment__assigned_mentor=profile,
                enrollment__program__mentors=profile,
            )
        elif submission_kind == "projects":
            submission = get_object_or_404(
                ProjectSubmission.objects.select_related(
                    "enrollment__assigned_mentor",
                    "enrollment__program",
                    "project",
                ),
                pk=submission_id,
                enrollment__assigned_mentor=profile,
                enrollment__program__mentors=profile,
            )
        else:
            return Response({"detail": "Unknown submission type."}, status=status.HTTP_404_NOT_FOUND)
        try:
            evaluation = evaluate_submission(
                submission,
                request.user,
                serializer.validated_data["score"],
                serializer.validated_data["feedback"],
                serializer.validated_data["decision"],
            )
        except DjangoValidationError as error:
            return Response({"detail": validation_detail(error)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(MentorEvaluationSerializer(evaluation).data, status=status.HTTP_201_CREATED)


class MentorCompletionRecommendationView(APIView):
    permission_classes = [IsMentor]

    def post(self, request, enrollment_id):
        enrollment = assigned_enrollment_or_404(enrollment_id, request.user)
        feedback = request.data.get("final_feedback", "")
        if not isinstance(feedback, str) or not feedback.strip():
            return Response({"final_feedback": ["Final feedback is required."]}, status=status.HTTP_400_BAD_REQUEST)
        try:
            completion, certificate = recommend_completion(enrollment, request.user, feedback)
        except DjangoValidationError as error:
            return Response({"detail": validation_detail(error)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({
            "enrollment_id": completion.enrollment_id,
            "mentor_approved_at": completion.mentor_approved_at,
            "official_certificate_issued": certificate is not None,
            "certificate_number": certificate.certificate_number if certificate else None,
        }, status=status.HTTP_201_CREATED)

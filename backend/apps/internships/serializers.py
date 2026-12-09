from rest_framework import serializers
from django.db.models import Prefetch

from .models import (
    AssignmentSubmission,
    InternshipAssignment,
    InternshipEnrollment,
    InternshipModule,
    InternshipPayment,
    InternshipPlan,
    InternshipProgram,
    InternshipProject,
    MentorEvaluation,
    ProjectSubmission,
)


class InternshipPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = InternshipPlan
        fields = (
            "id",
            "slug",
            "name",
            "duration_days",
            "price",
            "currency",
            "description",
            "eligibility_requires_course_completion",
        )


class InternshipAssignmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = InternshipAssignment
        fields = (
            "id",
            "slug",
            "title",
            "instructions",
            "requirements",
            "evaluation_criteria",
            "due_after_days",
            "max_score",
            "max_attempts",
            "is_required",
            "display_order",
        )


class InternshipModuleSerializer(serializers.ModelSerializer):
    assignments = InternshipAssignmentSerializer(many=True, read_only=True)

    class Meta:
        model = InternshipModule
        fields = (
            "id",
            "week_number",
            "title",
            "learning_objectives",
            "lesson_content",
            "deliverables",
            "assignments",
        )


class InternshipProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = InternshipProject
        fields = (
            "id",
            "slug",
            "title",
            "problem_statement",
            "instructions",
            "requirements",
            "technologies",
            "evaluation_criteria",
            "due_after_days",
            "max_score",
            "max_attempts",
            "is_required",
        )


class InternshipProgramListSerializer(serializers.ModelSerializer):
    course_title = serializers.CharField(source="course.title", read_only=True)
    course_slug = serializers.CharField(source="course.slug", read_only=True)
    plans = InternshipPlanSerializer(many=True, read_only=True)

    class Meta:
        model = InternshipProgram
        fields = ("id", "slug", "title", "description", "eligibility_summary", "course_title", "course_slug", "plans")


class InternshipProgramDetailSerializer(InternshipProgramListSerializer):
    modules = serializers.SerializerMethodField()
    projects = serializers.SerializerMethodField()

    class Meta(InternshipProgramListSerializer.Meta):
        fields = InternshipProgramListSerializer.Meta.fields + ("modules", "projects")

    def get_modules(self, obj):
        plan_id = self.context.get("plan_id")
        queryset = obj.modules.filter(is_published=True, plan__is_published=True)
        if plan_id:
            queryset = queryset.filter(plan_id=plan_id)
        assignments = InternshipAssignment.objects.filter(is_published=True)
        return InternshipModuleSerializer(
            queryset.prefetch_related(Prefetch("assignments", queryset=assignments)),
            many=True,
        ).data

    def get_projects(self, obj):
        plan_id = self.context.get("plan_id")
        queryset = obj.projects.filter(is_published=True, plan__is_published=True)
        if plan_id:
            queryset = queryset.filter(plan_id=plan_id)
        return InternshipProjectSerializer(queryset, many=True).data


class InternshipEnrollmentCreateSerializer(serializers.Serializer):
    program_slug = serializers.SlugField()
    plan_slug = serializers.SlugField()

    def validate(self, attrs):
        try:
            attrs["program"] = InternshipProgram.objects.select_related("course").get(
                slug=attrs["program_slug"],
                status=InternshipProgram.Status.PUBLISHED,
            )
        except InternshipProgram.DoesNotExist as exc:
            raise serializers.ValidationError({"program_slug": "Choose a published internship program."}) from exc
        try:
            attrs["plan"] = InternshipPlan.objects.get(
                slug=attrs["plan_slug"],
                is_published=True,
                programs=attrs["program"],
            )
        except InternshipPlan.DoesNotExist as exc:
            raise serializers.ValidationError({"plan_slug": "Choose a published plan for this program."}) from exc
        return attrs


class SubmissionCreateSerializer(serializers.Serializer):
    response_text = serializers.CharField(required=False, allow_blank=True, max_length=20000)
    submission_url = serializers.URLField(required=False, allow_blank=True)
    attachment = serializers.FileField(required=False, allow_null=True)

    def validate(self, attrs):
        if not any((attrs.get("response_text"), attrs.get("submission_url"), attrs.get("attachment"))):
            raise serializers.ValidationError("Provide written work, a submission URL, or an attachment.")
        return attrs


class MentorEvaluationCreateSerializer(serializers.Serializer):
    score = serializers.DecimalField(max_digits=6, decimal_places=2, min_value=0)
    feedback = serializers.CharField(max_length=10000)
    decision = serializers.ChoiceField(choices=MentorEvaluation.Decision.choices)

    def validate_feedback(self, value):
        if not value.strip():
            raise serializers.ValidationError("Feedback is required.")
        return value


class InternshipPaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = InternshipPayment
        fields = (
            "id",
            "amount",
            "currency",
            "provider",
            "provider_order_id",
            "provider_payment_id",
            "status",
            "created_at",
            "verified_at",
        )


class MentorEvaluationSerializer(serializers.ModelSerializer):
    mentor_name = serializers.SerializerMethodField()

    class Meta:
        model = MentorEvaluation
        fields = ("id", "score", "feedback", "decision", "mentor_name", "reviewed_at")

    def get_mentor_name(self, obj):
        return obj.mentor.get_full_name() or obj.mentor.username


class AssignmentSubmissionSerializer(serializers.ModelSerializer):
    evaluations = MentorEvaluationSerializer(many=True, read_only=True)
    attachment_name = serializers.CharField(source="attachment.name", read_only=True)

    class Meta:
        model = AssignmentSubmission
        fields = (
            "id",
            "assignment_id",
            "attempt_number",
            "response_text",
            "submission_url",
            "attachment_name",
            "status",
            "submitted_at",
            "evaluations",
        )


class ProjectSubmissionSerializer(serializers.ModelSerializer):
    evaluations = MentorEvaluationSerializer(many=True, read_only=True)
    attachment_name = serializers.CharField(source="attachment.name", read_only=True)

    class Meta:
        model = ProjectSubmission
        fields = (
            "id",
            "project_id",
            "attempt_number",
            "response_text",
            "submission_url",
            "attachment_name",
            "status",
            "submitted_at",
            "evaluations",
        )


class InternshipEnrollmentListSerializer(serializers.ModelSerializer):
    program_title = serializers.CharField(source="program.title", read_only=True)
    program_slug = serializers.CharField(source="program.slug", read_only=True)
    plan_name = serializers.CharField(source="plan.name", read_only=True)
    payment_status = serializers.SerializerMethodField()

    class Meta:
        model = InternshipEnrollment
        fields = (
            "id",
            "program_title",
            "program_slug",
            "plan_name",
            "snapshot_price",
            "snapshot_currency",
            "snapshot_duration_days",
            "status",
            "payment_status",
            "starts_at",
            "ends_at",
            "created_at",
        )

    def get_payment_status(self, obj):
        payment = obj.payments.order_by("-created_at", "-id").first()
        return payment.status if payment else None

from django.contrib import admin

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
    MentorEvaluation,
    MentorProfile,
    ProjectSubmission,
)


class AssignmentInline(admin.TabularInline):
    model = InternshipAssignment
    extra = 0


@admin.register(InternshipPlan)
class InternshipPlanAdmin(admin.ModelAdmin):
    list_display = ("name", "duration_days", "price", "currency", "is_published")
    list_filter = ("is_published", "eligibility_requires_course_completion")
    search_fields = ("name", "slug")
    ordering = ("display_order", "duration_days")


@admin.register(InternshipProgram)
class InternshipProgramAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "status", "published_at")
    list_filter = ("status",)
    search_fields = ("title", "slug", "course__title")
    filter_horizontal = ("plans",)
    readonly_fields = ("published_at",)


@admin.register(InternshipModule)
class InternshipModuleAdmin(admin.ModelAdmin):
    list_display = ("title", "program", "plan", "week_number", "is_published")
    list_filter = ("program", "plan", "is_published")
    search_fields = ("title", "program__title", "plan__name")
    inlines = (AssignmentInline,)


@admin.register(InternshipAssignment)
class InternshipAssignmentAdmin(admin.ModelAdmin):
    list_display = ("title", "module", "max_score", "max_attempts", "is_required", "is_published")
    list_filter = ("is_published", "is_required", "module__program", "module__plan")
    search_fields = ("title", "slug", "module__title")


@admin.register(InternshipProject)
class InternshipProjectAdmin(admin.ModelAdmin):
    list_display = ("title", "program", "plan", "max_score", "max_attempts", "is_published")
    list_filter = ("program", "plan", "is_published", "is_required")
    search_fields = ("title", "slug", "program__title")


@admin.register(MentorProfile)
class MentorProfileAdmin(admin.ModelAdmin):
    list_display = ("user",)
    search_fields = ("user__username", "user__email", "user__first_name", "user__last_name")
    filter_horizontal = ("assigned_programs",)


@admin.register(InternshipEnrollment)
class InternshipEnrollmentAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "program",
        "plan",
        "status",
        "snapshot_price",
        "snapshot_duration_days",
        "assigned_mentor",
        "created_at",
    )
    list_filter = ("status", "program", "plan")
    search_fields = ("student__username", "student__email", "program__title")
    autocomplete_fields = ("student", "assigned_mentor")
    readonly_fields = (
        "student",
        "program",
        "plan",
        "status",
        "snapshot_price",
        "snapshot_currency",
        "snapshot_duration_days",
        "course_completion_verified",
        "payment_verified_at",
        "starts_at",
        "ends_at",
        "active_student_program_key",
        "created_at",
        "updated_at",
    )


class ReadOnlyRecordAdmin(admin.ModelAdmin):
    def get_readonly_fields(self, request, obj=None):
        return tuple(field.name for field in self.model._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(InternshipPayment)
class InternshipPaymentAdmin(ReadOnlyRecordAdmin):
    list_display = ("enrollment", "amount", "currency", "status", "provider", "verified_at")
    list_filter = ("status", "provider", "currency")
    search_fields = ("enrollment__student__username", "provider_payment_id")


@admin.register(AssignmentSubmission)
class AssignmentSubmissionAdmin(admin.ModelAdmin):
    list_display = ("assignment", "enrollment", "attempt_number", "status", "submitted_at")
    list_filter = ("status", "assignment__module__program")
    search_fields = ("assignment__title", "enrollment__student__username")
    readonly_fields = ("status", "attempt_number", "submitted_at", "updated_at")


@admin.register(ProjectSubmission)
class ProjectSubmissionAdmin(admin.ModelAdmin):
    list_display = ("project", "enrollment", "attempt_number", "status", "submitted_at")
    list_filter = ("status", "project__program")
    search_fields = ("project__title", "enrollment__student__username")
    readonly_fields = ("status", "attempt_number", "submitted_at", "updated_at")


@admin.register(MentorEvaluation)
class MentorEvaluationAdmin(ReadOnlyRecordAdmin):
    list_display = ("mentor", "score", "decision", "reviewed_at")
    list_filter = ("decision", "reviewed_at")
    search_fields = ("mentor__username", "feedback")


@admin.register(InternshipCompletion)
class InternshipCompletionAdmin(ReadOnlyRecordAdmin):
    list_display = ("enrollment", "mentor", "eligibility_verified_at", "mentor_approved_at")
    search_fields = ("enrollment__student__username", "mentor__username")

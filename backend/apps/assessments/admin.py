from django.contrib import admin

from .models import Assessment, AssessmentAttempt, AssessmentResponse, MCQOption, MCQQuestion


class MCQOptionInline(admin.TabularInline):
    model = MCQOption
    extra = 2
    fields = ("option_text", "is_correct", "display_order")


@admin.register(MCQQuestion)
class MCQQuestionAdmin(admin.ModelAdmin):
    list_display = ("question_text", "assessment", "difficulty", "marks", "is_active")
    list_filter = ("difficulty", "is_active", "assessment")
    search_fields = ("question_text", "code_snippet")
    ordering = ("assessment", "display_order", "id")
    autocomplete_fields = ("assessment",)
    inlines = [MCQOptionInline]
    readonly_fields = ("created_at", "updated_at")


class MCQQuestionInline(admin.TabularInline):
    model = MCQQuestion
    extra = 0
    fields = ("question_text", "marks", "display_order", "is_active")


@admin.register(Assessment)
class AssessmentAdmin(admin.ModelAdmin):
    list_display = ("title", "topic", "passing_percentage", "is_required", "is_published")
    list_filter = ("is_required", "is_published", "passing_percentage")
    search_fields = ("title", "topic__title")
    ordering = ("topic", "display_order", "id")
    autocomplete_fields = ("topic",)
    inlines = [MCQQuestionInline]
    readonly_fields = ("created_at", "updated_at")


@admin.register(AssessmentAttempt)
class AssessmentAttemptAdmin(admin.ModelAdmin):
    list_display = ("student", "assessment", "attempt_number", "status", "percentage", "is_passed")
    list_filter = ("status", "is_passed", "assessment")
    search_fields = ("student__username", "student__email", "assessment__title")
    ordering = ("-started_at",)
    readonly_fields = (
        "student", "assessment", "attempt_number", "status", "total_questions",
        "answered_questions", "correct_answers", "incorrect_answers", "total_marks",
        "obtained_marks", "percentage", "passing_percentage_snapshot",
        "question_snapshot", "is_passed", "started_at", "submitted_at",
        "created_at", "updated_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser or request.user.is_staff and request.method == "GET"


@admin.register(AssessmentResponse)
class AssessmentResponseAdmin(admin.ModelAdmin):
    list_display = ("attempt", "question_snapshot_reference", "is_correct", "marks_awarded")
    list_filter = ("is_correct",)
    search_fields = ("attempt__student__username", "question_snapshot_reference")
    readonly_fields = (
        "attempt", "question_snapshot_reference", "selected_option_snapshot_reference",
        "is_correct", "marks_awarded", "answered_at", "created_at", "updated_at",
    )

    def has_add_permission(self, request):
        return False

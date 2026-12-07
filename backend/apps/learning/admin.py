from django.contrib import admin

from .models import Bookmark, Enrollment, TopicProgress


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ("student", "course", "status", "enrolled_at", "completed_at")
    list_filter = ("status", "course")
    search_fields = ("student__username", "student__email", "course__title")
    readonly_fields = ("enrolled_at", "created_at", "updated_at")


@admin.register(TopicProgress)
class TopicProgressAdmin(admin.ModelAdmin):
    list_display = ("student", "topic", "status", "assessment_passed", "completed_at")
    list_filter = ("status", "assessment_passed")
    search_fields = ("student__username", "student__email", "topic__title")
    readonly_fields = (
        "assessment_passed", "completed_at", "first_accessed_at",
        "last_accessed_at", "created_at", "updated_at",
    )


@admin.register(Bookmark)
class BookmarkAdmin(admin.ModelAdmin):
    list_display = ("student", "topic", "created_at")
    search_fields = ("student__username", "student__email", "topic__title")
    readonly_fields = ("created_at",)

from django.contrib import admin

from .models import MiniProject


@admin.register(MiniProject)
class MiniProjectAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "topic", "difficulty", "display_order", "is_published")
    list_filter = ("difficulty", "is_published", "course")
    search_fields = ("title", "slug", "problem_statement")
    ordering = ("course", "display_order", "id")
    autocomplete_fields = ("course", "topic")
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("created_at", "updated_at")

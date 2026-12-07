from django.contrib import admin

from .models import (
    Category,
    CodeExample,
    ContentBlock,
    Course,
    InterviewQuestion,
    Module,
    PracticeExercise,
    StudyMaterial,
    Topic,
)


class ModuleInline(admin.TabularInline):
    model = Module
    extra = 0
    fields = ("title", "slug", "display_order", "is_published")
    prepopulated_fields = {"slug": ("title",)}


class TopicInline(admin.TabularInline):
    model = Topic
    extra = 0
    fields = ("title", "slug", "display_order", "requires_assessment", "is_published")
    prepopulated_fields = {"slug": ("title",)}


class ContentBlockInline(admin.TabularInline):
    model = ContentBlock
    extra = 0
    fields = ("block_type", "heading", "display_order", "is_published")


class CodeExampleInline(admin.TabularInline):
    model = CodeExample
    extra = 0
    fields = ("title", "programming_language", "difficulty", "display_order", "is_published")


@admin.register(ContentBlock)
class ContentBlockAdmin(admin.ModelAdmin):
    list_display = ("topic", "block_type", "heading", "display_order", "is_published")
    list_filter = ("block_type", "is_published", "topic")
    search_fields = ("heading", "body", "topic__title")
    ordering = ("topic", "display_order", "id")
    autocomplete_fields = ("topic", "created_by")
    readonly_fields = ("created_at", "updated_at")


@admin.register(CodeExample)
class CodeExampleAdmin(admin.ModelAdmin):
    list_display = ("title", "topic", "programming_language", "difficulty", "display_order", "is_published")
    list_filter = ("programming_language", "difficulty", "is_published")
    search_fields = ("title", "description", "topic__title")
    ordering = ("topic", "display_order", "id")
    autocomplete_fields = ("topic",)


@admin.register(InterviewQuestion)
class InterviewQuestionAdmin(admin.ModelAdmin):
    list_display = ("question", "topic", "difficulty", "question_type", "is_important", "is_published")
    list_filter = ("difficulty", "question_type", "programming_language", "is_important", "is_published")
    search_fields = ("question", "short_answer", "tags")
    ordering = ("topic", "display_order", "id")
    autocomplete_fields = ("topic", "created_by")
    readonly_fields = ("created_at", "updated_at")


@admin.register(PracticeExercise)
class PracticeExerciseAdmin(admin.ModelAdmin):
    list_display = ("title", "topic", "difficulty", "programming_language", "is_published")
    list_filter = ("difficulty", "programming_language", "is_published")
    search_fields = ("title", "problem_statement", "topic__title")
    autocomplete_fields = ("topic",)
    ordering = ("topic", "display_order", "id")


@admin.register(StudyMaterial)
class StudyMaterialAdmin(admin.ModelAdmin):
    list_display = ("title", "topic", "resource_type", "display_order", "is_published")
    list_filter = ("resource_type", "is_published")
    search_fields = ("title", "description", "topic__title")
    autocomplete_fields = ("topic",)
    ordering = ("topic", "display_order", "id")


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "display_order", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "slug")
    ordering = ("display_order", "id")
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("created_at", "updated_at")


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "status", "difficulty", "is_free", "display_order")
    list_filter = ("category", "status", "difficulty", "is_free")
    search_fields = ("title", "slug", "short_description")
    ordering = ("display_order", "id")
    prepopulated_fields = {"slug": ("title",)}
    autocomplete_fields = ("category", "created_by")
    inlines = [ModuleInline]
    readonly_fields = ("published_at", "created_at", "updated_at")
    fieldsets = (
        ("Course", {"fields": ("category", "title", "slug", "short_description", "description")}),
        ("Presentation", {"fields": ("thumbnail", "difficulty", "language", "display_order")}),
        ("Learning", {"fields": ("prerequisites", "learning_outcomes", "estimated_duration_minutes", "is_free", "sequential_learning_enabled")}),
        ("Publication", {"fields": ("status", "published_at", "created_by")}),
        ("Timestamps", {"fields": ("created_at", "updated_at")}),
    )


@admin.register(Module)
class ModuleAdmin(admin.ModelAdmin):
    list_display = ("title", "course", "display_order", "is_published")
    list_filter = ("course", "is_published")
    search_fields = ("title", "slug", "course__title")
    ordering = ("course", "display_order", "id")
    prepopulated_fields = {"slug": ("title",)}
    autocomplete_fields = ("course",)
    inlines = [TopicInline]
    readonly_fields = ("created_at", "updated_at")


@admin.register(Topic)
class TopicAdmin(admin.ModelAdmin):
    list_display = ("title", "module", "display_order", "requires_assessment", "is_published")
    list_filter = ("module", "requires_assessment", "is_published")
    search_fields = ("title", "slug", "module__title")
    ordering = ("module", "display_order", "id")
    prepopulated_fields = {"slug": ("title",)}
    autocomplete_fields = ("module",)
    readonly_fields = ("created_at", "updated_at")
    inlines = [ContentBlockInline, CodeExampleInline]

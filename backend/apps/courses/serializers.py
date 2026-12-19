from rest_framework import serializers

from .models import (
    Category, CodeExample, ContentBlock, Course, InterviewQuestion,
    PracticeExercise, StudyMaterial, Module, Topic,
)


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ("id", "name", "slug", "description", "icon", "display_order")


class CourseListSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    published_module_count = serializers.IntegerField(read_only=True)
    published_topic_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Course
        fields = (
            "id", "title", "slug", "category", "thumbnail", "short_description",
            "difficulty", "estimated_duration_minutes", "is_free", "status",
            "published_module_count", "published_topic_count",
        )


class TopicSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Topic
        fields = ("id", "title", "slug", "display_order", "estimated_read_time_minutes", "requires_assessment")


class ModuleSerializer(serializers.ModelSerializer):
    topics = TopicSummarySerializer(many=True, read_only=True)

    class Meta:
        model = Module
        fields = ("id", "title", "slug", "description", "display_order", "topics")


class CourseDetailSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)

    class Meta:
        model = Course
        fields = (
            "id", "title", "slug", "category", "thumbnail", "short_description",
            "description", "difficulty", "language", "prerequisites",
            "learning_outcomes", "estimated_duration_minutes", "is_free",
            "sequential_learning_enabled", "status",
        )


class ContentBlockSerializer(serializers.ModelSerializer):
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = ContentBlock
        fields = (
            "id", "block_type", "heading", "body", "programming_language",
            "source_code", "expected_output", "image_url", "image_alt_text",
            "structured_data", "display_order",
        )

    def get_image_url(self, obj):
        request = self.context.get("request")
        return request.build_absolute_uri(obj.image.url) if obj.image and request else None


class CodeExampleSerializer(serializers.ModelSerializer):
    class Meta:
        model = CodeExample
        fields = (
            "id", "title", "description", "programming_language", "source_code",
            "sample_input", "expected_output", "explanation", "difficulty", "display_order",
        )


class InterviewQuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = InterviewQuestion
        fields = (
            "id", "question", "short_answer", "detailed_answer", "difficulty",
            "question_type", "programming_language", "code_example",
            "expected_output", "explanation", "tags", "is_important", "display_order",
        )


class PracticeExerciseSerializer(serializers.ModelSerializer):
    class Meta:
        model = PracticeExercise
        fields = (
            "id", "title", "problem_statement", "requirements", "difficulty",
            "programming_language", "sample_input", "expected_output", "hints",
            "solution_code", "solution_explanation", "display_order",
        )


class StudyMaterialSerializer(serializers.ModelSerializer):
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = StudyMaterial
        fields = ("id", "title", "description", "resource_type", "external_url", "download_url", "display_order")

    def get_download_url(self, obj):
        if obj.file:
            return f"/api/v1/materials/{obj.id}/download/"
        return obj.external_url or None

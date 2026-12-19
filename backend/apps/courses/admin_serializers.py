from copy import copy

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Max, Q
from django.urls import reverse
from django.utils.text import slugify
from rest_framework import serializers

from apps.core.models import AdminAuditLog
from apps.core.html_safety import sanitize_rich_text
from apps.assessments.models import Assessment, MCQOption, MCQQuestion
from apps.projects.models import MiniProject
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


def clean_model(instance):
    try:
        instance.full_clean()
    except DjangoValidationError as error:
        raise serializers.ValidationError(error.message_dict or error.messages) from error


class ModelValidationMixin:
    def create(self, validated_data):
        instance = self.Meta.model(**validated_data)
        clean_model(instance)
        instance.save()
        return instance

    def update(self, instance, validated_data):
        candidate = copy(instance)
        for field, value in validated_data.items():
            setattr(candidate, field, value)
        clean_model(candidate)
        return super().update(instance, validated_data)


class PublicationHistorySerializerMixin:
    def get_ever_published(self, obj):
        if isinstance(obj, MCQQuestion):
            obj = obj.assessment
        if getattr(obj, "is_published", False):
            return True
        return AdminAuditLog.objects.filter(
            entity_type=obj.__class__.__name__,
            entity_id=str(obj.pk),
        ).filter(
            Q(action=AdminAuditLog.Action.PUBLISH)
            | Q(action=AdminAuditLog.Action.UPDATE, metadata__operation="unpublish")
        ).exists()


class AdminCategorySerializer(ModelValidationMixin, serializers.ModelSerializer):
    course_count = serializers.IntegerField(source="courses.count", read_only=True)

    class Meta:
        model = Category
        fields = ("id", "name", "slug", "description", "icon", "display_order", "is_active", "course_count")
        extra_kwargs = {"slug": {"required": False, "allow_blank": True}}

    def validate_slug(self, value):
        if not value:
            raise serializers.ValidationError("A slug is required.")
        return value


class AdminCourseSerializer(ModelValidationMixin, serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    thumbnail_url = serializers.SerializerMethodField()
    ever_published = serializers.SerializerMethodField()
    module_count = serializers.IntegerField(source="modules.count", read_only=True)
    topic_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Course
        fields = (
            "id", "title", "slug", "category", "category_name", "thumbnail",
            "thumbnail_url", "ever_published", "short_description", "description", "difficulty",
            "language", "prerequisites", "learning_outcomes",
            "estimated_duration_minutes", "is_free", "sequential_learning_enabled",
            "status", "display_order", "published_at", "created_at", "updated_at",
            "module_count", "topic_count",
        )
        read_only_fields = ("status", "published_at", "created_at", "updated_at")
        extra_kwargs = {"slug": {"required": False, "allow_blank": True}}

    def get_thumbnail_url(self, obj):
        request = self.context.get("request")
        return request.build_absolute_uri(obj.thumbnail.url) if obj.thumbnail and request else None

    def get_ever_published(self, obj):
        if obj.status == Course.Status.PUBLISHED:
            return True
        if hasattr(obj, "ever_published"):
            return obj.ever_published
        return AdminAuditLog.objects.filter(
            entity_type="Course",
            entity_id=str(obj.pk),
        ).filter(
            Q(action=AdminAuditLog.Action.PUBLISH)
            | Q(action=AdminAuditLog.Action.UPDATE, metadata__operation="unpublish")
            | Q(action=AdminAuditLog.Action.ARCHIVE, metadata__was_published=True)
        ).exists()

    def validate(self, attrs):
        title = attrs.get("title", getattr(self.instance, "title", ""))
        slug = attrs.get("slug", getattr(self.instance, "slug", ""))
        if not slug:
            slug = slugify(title)
            attrs["slug"] = slug
        if not slug:
            raise serializers.ValidationError({"slug": "Enter a slug or a title that can generate one."})
        existing = Course.objects.filter(slug=slug)
        if self.instance:
            existing = existing.exclude(pk=self.instance.pk)
        if existing.exists():
            raise serializers.ValidationError({"slug": "A course with this slug already exists."})
        return attrs


class AdminModuleSerializer(PublicationHistorySerializerMixin, ModelValidationMixin, serializers.ModelSerializer):
    ever_published = serializers.SerializerMethodField()
    topic_count = serializers.IntegerField(source="topics.count", read_only=True)

    class Meta:
        model = Module
        fields = ("id", "course", "title", "slug", "description", "display_order", "is_published", "ever_published", "topic_count")
        extra_kwargs = {"slug": {"required": False, "allow_blank": True}}
        validators = []

    def validate(self, attrs):
        title = attrs.get("title", getattr(self.instance, "title", ""))
        slug = attrs.get("slug", getattr(self.instance, "slug", ""))
        if not slug:
            slug = slugify(title)
            attrs["slug"] = slug
        course = attrs.get("course", getattr(self.instance, "course", None))
        existing = Module.objects.filter(course=course, slug=slug)
        if self.instance:
            existing = existing.exclude(pk=self.instance.pk)
        if existing.exists():
            raise serializers.ValidationError({"slug": "A module with this slug already exists in this course."})
        return attrs


class AdminTopicSerializer(PublicationHistorySerializerMixin, ModelValidationMixin, serializers.ModelSerializer):
    ever_published = serializers.SerializerMethodField()
    has_content = serializers.SerializerMethodField()
    course_display_order = serializers.IntegerField(read_only=True)

    class Meta:
        model = Topic
        fields = (
            "id", "module", "title", "slug", "introduction", "learning_objectives",
            "estimated_read_time_minutes", "display_order", "course_display_order", "requires_assessment",
            "is_published", "ever_published", "has_content",
        )
        extra_kwargs = {"slug": {"required": False, "allow_blank": True}}
        validators = []

    def validate(self, attrs):
        title = attrs.get("title", getattr(self.instance, "title", ""))
        slug = attrs.get("slug", getattr(self.instance, "slug", ""))
        if not slug:
            slug = slugify(title)
            attrs["slug"] = slug
        module = attrs.get("module", getattr(self.instance, "module", None))
        existing = Topic.objects.filter(module=module, slug=slug)
        if self.instance:
            existing = existing.exclude(pk=self.instance.pk)
        if existing.exists():
            raise serializers.ValidationError({"slug": "A topic with this slug already exists in this module."})
        return attrs

    def create(self, validated_data):
        module = validated_data["module"]
        if not validated_data.get("course_display_order"):
            topics = Topic.objects.filter(module__course_id=module.course_id)
            maximum = topics.aggregate(value=Max("course_display_order"))["value"] or 0
            validated_data["course_display_order"] = max(maximum, topics.count()) + 1
        return super().create(validated_data)

    def get_has_content(self, obj):
        if hasattr(obj, "has_content"):
            return obj.has_content
        return any(queryset.exists() for queryset in (
            obj.content_blocks,
            obj.code_examples,
            obj.interview_questions,
            obj.practice_exercises,
            obj.study_materials,
            obj.assessments,
        ))


class AdminContentBlockSerializer(PublicationHistorySerializerMixin, ModelValidationMixin, serializers.ModelSerializer):
    ever_published = serializers.SerializerMethodField()
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = ContentBlock
        fields = (
            "id", "topic", "block_type", "heading", "body", "programming_language",
            "source_code", "expected_output", "image", "image_url", "image_alt_text",
            "structured_data", "display_order", "is_published", "ever_published",
        )

    def get_image_url(self, obj):
        request = self.context.get("request")
        return request.build_absolute_uri(obj.image.url) if obj.image and request else None

    def create(self, validated_data):
        validated_data["created_by"] = self.context["request"].user
        instance = super().create(validated_data)
        clean_model(instance)
        return instance

    def validate(self, attrs):
        block_type = attrs.get("block_type", getattr(self.instance, "block_type", None))
        if block_type == ContentBlock.BlockType.RICH_TEXT and "body" in attrs:
            attrs["body"] = sanitize_rich_text(attrs["body"])
        return attrs


class AdminCodeExampleSerializer(PublicationHistorySerializerMixin, ModelValidationMixin, serializers.ModelSerializer):
    ever_published = serializers.SerializerMethodField()

    class Meta:
        model = CodeExample
        fields = (
            "id", "topic", "title", "description", "programming_language",
            "source_code", "sample_input", "expected_output", "explanation",
            "difficulty", "display_order", "is_published", "ever_published",
        )


class AdminInterviewQuestionSerializer(PublicationHistorySerializerMixin, ModelValidationMixin, serializers.ModelSerializer):
    ever_published = serializers.SerializerMethodField()

    class Meta:
        model = InterviewQuestion
        fields = (
            "id", "topic", "question", "short_answer", "detailed_answer",
            "difficulty", "question_type", "programming_language", "code_example",
            "expected_output", "explanation", "tags", "is_important",
            "display_order", "is_published", "ever_published",
        )

    def create(self, validated_data):
        validated_data["created_by"] = self.context["request"].user
        return super().create(validated_data)


class AdminPracticeExerciseSerializer(PublicationHistorySerializerMixin, ModelValidationMixin, serializers.ModelSerializer):
    ever_published = serializers.SerializerMethodField()

    class Meta:
        model = PracticeExercise
        fields = (
            "id", "topic", "title", "problem_statement", "requirements",
            "difficulty", "programming_language", "sample_input",
            "expected_output", "hints", "solution_code", "solution_explanation",
            "display_order", "is_published", "ever_published",
        )


class AdminStudyMaterialSerializer(PublicationHistorySerializerMixin, ModelValidationMixin, serializers.ModelSerializer):
    ever_published = serializers.SerializerMethodField()
    file_name = serializers.CharField(source="file.name", read_only=True)

    class Meta:
        model = StudyMaterial
        fields = (
            "id", "topic", "title", "description", "resource_type", "file",
            "file_name", "external_url", "display_order", "is_published", "ever_published",
        )


class AdminMCQOptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = MCQOption
        fields = ("id", "option_text", "is_correct", "display_order")


class AdminMCQQuestionSerializer(PublicationHistorySerializerMixin, serializers.ModelSerializer):
    ever_published = serializers.SerializerMethodField()
    options = AdminMCQOptionSerializer(many=True)

    class Meta:
        model = MCQQuestion
        fields = (
            "id", "assessment", "question_text", "question_type", "difficulty",
            "programming_language", "code_snippet", "explanation", "marks",
            "display_order", "is_active", "ever_published", "options",
        )

    def validate(self, attrs):
        options = attrs.get("options")
        if options is not None:
            if len(options) != 4:
                raise serializers.ValidationError({"options": "A question requires exactly four options."})
            if sum(bool(option.get("is_correct", False)) for option in options) != 1:
                raise serializers.ValidationError({"options": "Exactly one option must be marked correct."})
            if len({option.get("option_text", "").strip() for option in options}) != 4:
                raise serializers.ValidationError({"options": "Option text must be unique."})
        return attrs

    def create(self, validated_data):
        options = validated_data.pop("options", [])
        question = super().create(validated_data)
        MCQOption.objects.bulk_create([MCQOption(question=question, **option) for option in options])
        return question

    def update(self, instance, validated_data):
        options = validated_data.pop("options", None)
        instance = super().update(instance, validated_data)
        if options is not None:
            existing = {option.id: option for option in instance.options.all()}
            retained = set()
            for option_data in options:
                option_data = option_data.copy()
                option_id = option_data.pop("id", None)
                if option_id and option_id in existing:
                    option = existing[option_id]
                    for field, value in option_data.items():
                        setattr(option, field, value)
                    option.save()
                    retained.add(option_id)
                else:
                    option = MCQOption.objects.create(question=instance, **option_data)
                    retained.add(option.id)
            instance.options.exclude(id__in=retained).delete()
        return instance


class AdminAssessmentSerializer(PublicationHistorySerializerMixin, ModelValidationMixin, serializers.ModelSerializer):
    ever_published = serializers.SerializerMethodField()
    questions = AdminMCQQuestionSerializer(many=True, read_only=True)

    class Meta:
        model = Assessment
        fields = (
            "id", "topic", "title", "description", "passing_percentage",
            "time_limit_minutes", "max_attempts", "is_required",
            "shuffle_questions", "shuffle_options", "display_order",
            "is_published", "ever_published", "questions",
        )


class AdminMiniProjectSerializer(PublicationHistorySerializerMixin, ModelValidationMixin, serializers.ModelSerializer):
    ever_published = serializers.SerializerMethodField()
    thumbnail_url = serializers.SerializerMethodField()
    draft_thumbnail_url = serializers.SerializerMethodField()
    has_draft_changes = serializers.SerializerMethodField()
    slug = serializers.SlugField(required=False, allow_blank=True)
    draft_content = serializers.JSONField(read_only=True)

    def get_thumbnail_url(self, obj):
        return self._file_url(obj, "thumbnail")

    def get_draft_thumbnail_url(self, obj):
        return self._file_url(obj, "draft_thumbnail")

    def _file_url(self, obj, field_name):
        if not getattr(obj, field_name):
            return ""
        url = reverse("admin-project-thumbnail", kwargs={"pk": obj.pk})
        if field_name == "draft_thumbnail":
            url = f"{url}?draft=1"
        request = self.context.get("request")
        return request.build_absolute_uri(url) if request else url

    def get_has_draft_changes(self, obj):
        return bool(obj.draft_content or obj.draft_thumbnail)

    def validate_screenshots(self, value):
        return self._validate_assets(value, "caption")

    def validate_attachments(self, value):
        return self._validate_assets(value, "title")

    def _validate_assets(self, value, label_field):
        if not isinstance(value, list):
            raise serializers.ValidationError("Provide a JSON list.")
        for index, asset in enumerate(value):
            if not isinstance(asset, dict):
                raise serializers.ValidationError(f"Item {index + 1} must be an object.")
            label = asset.get(label_field, "")
            url = asset.get("url", "")
            if not isinstance(label, str) or not isinstance(url, str):
                raise serializers.ValidationError(f"Item {index + 1} must have text labels and a URL.")
            if not url.startswith(("https://", "http://")):
                raise serializers.ValidationError(f"Item {index + 1} must use an HTTP or HTTPS URL.")
        return value

    def validate(self, attrs):
        instance = self.instance or MiniProject()
        for field, value in attrs.items():
            setattr(instance, field, value)
        if not instance.slug:
            instance.slug = slugify(instance.title)
            attrs["slug"] = instance.slug
        if not instance.slug:
            raise serializers.ValidationError({"slug": "Enter a slug or a title that can generate one."})
        clean_model(instance)
        return attrs

    class Meta:
        model = MiniProject
        fields = (
            "id", "course", "topic", "title", "slug", "description", "overview",
            "problem_statement", "requirements", "technologies",
            "skills_required", "learning_objectives", "instructions", "source_code",
            "expected_result", "screenshots", "attachments", "sample_solution",
            "additional_challenges", "difficulty", "estimated_duration", "thumbnail",
            "thumbnail_url", "draft_thumbnail_url", "draft_content",
            "has_draft_changes", "starter_file", "display_order",
            "is_published", "ever_published",
        )
        read_only_fields = ("is_published",)
        extra_kwargs = {"slug": {"required": False, "allow_blank": True}}
        validators = []

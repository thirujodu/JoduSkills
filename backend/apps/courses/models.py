from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Max
from django.core.validators import URLValidator
from django.utils.html import strip_tags
from django.utils import timezone

from apps.core.models import TimestampedModel


class Category(TimestampedModel):
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=100, blank=True)
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["display_order", "id"]
        indexes = [models.Index(fields=["is_active", "display_order"])]

    def clean(self):
        super().clean()
        if not self.name.strip():
            raise ValidationError({"name": "Category name cannot be blank."})

    def __str__(self):
        return self.name


class CourseQuerySet(models.QuerySet):
    def publicly_visible(self):
        return self.filter(
            category__is_active=True,
            status=Course.Status.PUBLISHED,
            published_at__isnull=False,
        )

    def publicly_listed(self):
        return self.filter(category__is_active=True).filter(
            models.Q(
                status=Course.Status.PUBLISHED,
                published_at__isnull=False,
            )
            | models.Q(status=Course.Status.COMING_SOON)
        )


class Course(TimestampedModel):
    class Difficulty(models.TextChoices):
        BEGINNER = "BEGINNER", "Beginner"
        INTERMEDIATE = "INTERMEDIATE", "Intermediate"
        ADVANCED = "ADVANCED", "Advanced"
        ALL_LEVELS = "ALL_LEVELS", "All levels"

    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        COMING_SOON = "COMING_SOON", "Coming soon"
        PUBLISHED = "PUBLISHED", "Published"
        ARCHIVED = "ARCHIVED", "Archived"

    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="courses")
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True)
    short_description = models.CharField(max_length=300)
    description = models.TextField(blank=True)
    thumbnail = models.ImageField(upload_to="course_thumbnails/", blank=True, null=True)
    difficulty = models.CharField(max_length=20, choices=Difficulty.choices, default=Difficulty.BEGINNER)
    language = models.CharField(max_length=100, default="English")
    prerequisites = models.TextField(blank=True)
    learning_outcomes = models.TextField(blank=True)
    estimated_duration_minutes = models.PositiveIntegerField(default=0)
    is_free = models.BooleanField(default=True)
    sequential_learning_enabled = models.BooleanField(default=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    display_order = models.PositiveIntegerField(default=0)
    published_at = models.DateTimeField(blank=True, null=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_courses",
    )

    objects = CourseQuerySet.as_manager()

    class Meta:
        ordering = ["display_order", "id"]
        indexes = [
            models.Index(fields=["category", "status"]),
            models.Index(fields=["status", "display_order"]),
        ]

    def clean(self):
        super().clean()
        if self.status == self.Status.PUBLISHED:
            missing = []
            if not self.title.strip():
                missing.append("title")
            if not self.short_description.strip():
                missing.append("short description")
            if not self.description.strip():
                missing.append("description")
            if missing:
                raise ValidationError({"status": "Cannot publish without: " + ", ".join(missing)})
        if self.thumbnail:
            if getattr(self.thumbnail, "size", 0) > 5 * 1024 * 1024:
                raise ValidationError({"thumbnail": "Course thumbnails must not exceed 5 MB."})

    def save(self, *args, **kwargs):
        if self.status == self.Status.PUBLISHED:
            if self.published_at is None:
                self.published_at = timezone.now()
        elif self.published_at is not None:
            self.published_at = None
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class Module(TimestampedModel):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="modules")
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220)
    description = models.TextField(blank=True)
    display_order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=False)

    class Meta:
        ordering = ["display_order", "id"]
        constraints = [
            models.UniqueConstraint(fields=["course", "slug"], name="unique_module_slug_per_course"),
        ]
        indexes = [models.Index(fields=["course", "is_published", "display_order"])]

    def __str__(self):
        return f"{self.course.title} / {self.title}"

    def is_publicly_visible(self):
        return (
            self.is_published
            and self.course.status == Course.Status.PUBLISHED
            and self.course.category.is_active
            and self.course.published_at is not None
        )


class Topic(TimestampedModel):
    module = models.ForeignKey(Module, on_delete=models.CASCADE, related_name="topics")
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220)
    introduction = models.TextField(blank=True)
    learning_objectives = models.TextField(blank=True)
    estimated_read_time_minutes = models.PositiveIntegerField(default=0)
    display_order = models.PositiveIntegerField(default=0)
    course_display_order = models.PositiveIntegerField(default=0, editable=False)
    requires_assessment = models.BooleanField(default=True)
    is_published = models.BooleanField(default=False)

    class Meta:
        ordering = ["course_display_order", "module__display_order", "display_order", "id"]
        constraints = [
            models.UniqueConstraint(fields=["module", "slug"], name="unique_topic_slug_per_module"),
        ]
        indexes = [models.Index(fields=["module", "is_published", "display_order"])]

    def __str__(self):
        return f"{self.module.title} / {self.title}"

    def is_publicly_visible(self):
        course = self.module.course
        return (
            self.is_published
            and course.status == Course.Status.PUBLISHED
            and course.category.is_active
            and course.published_at is not None
        )

    def save(self, *args, **kwargs):
        if not self.course_display_order and self.module_id:
            siblings = Topic.objects.filter(module__course_id=self.module.course_id)
            maximum = siblings.aggregate(value=Max("course_display_order"))["value"] or 0
            self.course_display_order = max(maximum, siblings.count()) + 1
        super().save(*args, **kwargs)


class ContentBlock(TimestampedModel):
    class BlockType(models.TextChoices):
        HEADING = "HEADING", "Heading"
        PARAGRAPH = "PARAGRAPH", "Paragraph"
        RICH_TEXT = "RICH_TEXT", "Rich text"
        DEFINITION = "DEFINITION", "Definition"
        SYNTAX = "SYNTAX", "Syntax"
        CODE = "CODE", "Code"
        OUTPUT = "OUTPUT", "Output"
        IMAGE = "IMAGE", "Image"
        TABLE = "TABLE", "Table"
        BULLET_LIST = "BULLET_LIST", "Bullet list"
        NUMBERED_LIST = "NUMBERED_LIST", "Numbered list"
        NOTE = "NOTE", "Note"
        TIP = "TIP", "Tip"
        WARNING = "WARNING", "Warning"
        REAL_WORLD_EXAMPLE = "REAL_WORLD_EXAMPLE", "Real-world example"
        COMMON_MISTAKE = "COMMON_MISTAKE", "Common mistake"
        SUMMARY = "SUMMARY", "Summary"

    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name="content_blocks")
    block_type = models.CharField(max_length=30, choices=BlockType.choices)
    heading = models.CharField(max_length=200, blank=True)
    body = models.TextField(blank=True)
    programming_language = models.CharField(max_length=40, blank=True)
    source_code = models.TextField(blank=True)
    expected_output = models.TextField(blank=True)
    image = models.ImageField(upload_to="content_images/", blank=True, null=True)
    image_alt_text = models.CharField(max_length=300, blank=True)
    structured_data = models.JSONField(default=dict, blank=True)
    display_order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_content_blocks",
    )

    class Meta:
        ordering = ["display_order", "id"]
        indexes = [models.Index(fields=["topic", "is_published", "display_order"])]

    def clean(self):
        super().clean()
        if self.block_type in {self.BlockType.PARAGRAPH, self.BlockType.RICH_TEXT} and not strip_tags(self.body).strip():
            raise ValidationError({"body": "This content block requires body text."})
        if (
            self.block_type == self.BlockType.RICH_TEXT
            and isinstance(self.structured_data, dict)
            and self.structured_data.get("editor_type") == "attachment"
        ):
            attachment_url = self.structured_data.get("url")
            if not attachment_url:
                raise ValidationError({"structured_data": "Attachment blocks require an HTTP(S) URL."})
            try:
                URLValidator(schemes=["http", "https"])(attachment_url)
            except ValidationError as error:
                raise ValidationError({"structured_data": "Attachment URLs must use HTTP or HTTPS."}) from error
        if self.block_type == self.BlockType.CODE and not self.source_code.strip():
            raise ValidationError({"source_code": "Code blocks require source code."})
        if self.block_type == self.BlockType.IMAGE:
            external_url = (
                self.structured_data.get("url")
                if isinstance(self.structured_data, dict)
                else None
            )
            if not self.image and not external_url:
                raise ValidationError({"image": "Image blocks require an upload or an HTTP(S) URL."})
            if not self.image and external_url:
                try:
                    URLValidator(schemes=["http", "https"])(external_url)
                except ValidationError as error:
                    raise ValidationError({"structured_data": "Image URLs must use HTTP or HTTPS."}) from error
            if not self.image_alt_text.strip():
                raise ValidationError({"image_alt_text": "Image blocks require alternative text."})
        if self.block_type == self.BlockType.TABLE:
            table = self.structured_data
            if not isinstance(table, dict) or not table.get("headers") or not isinstance(table.get("rows"), list):
                raise ValidationError({"structured_data": "Table data requires headers and rows."})

    def __str__(self):
        return f"{self.topic.title}: {self.block_type}"


class CodeExample(TimestampedModel):
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name="code_examples")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    programming_language = models.CharField(max_length=40, default="Python")
    source_code = models.TextField()
    sample_input = models.TextField(blank=True)
    expected_output = models.TextField(blank=True)
    explanation = models.TextField(blank=True)
    difficulty = models.CharField(
        max_length=20,
        choices=[("BEGINNER", "Beginner"), ("INTERMEDIATE", "Intermediate"), ("ADVANCED", "Advanced")],
        default="BEGINNER",
    )
    display_order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=False)

    class Meta:
        ordering = ["display_order", "id"]
        indexes = [models.Index(fields=["topic", "is_published", "display_order"])]

    def clean(self):
        super().clean()
        if not self.source_code.strip():
            raise ValidationError({"source_code": "A code example requires source code."})

    def __str__(self):
        return f"{self.topic.title}: {self.title}"


class InterviewQuestion(TimestampedModel):
    class Difficulty(models.TextChoices):
        BEGINNER = "BEGINNER", "Beginner"
        INTERMEDIATE = "INTERMEDIATE", "Intermediate"
        ADVANCED = "ADVANCED", "Advanced"

    class QuestionType(models.TextChoices):
        CONCEPTUAL = "CONCEPTUAL", "Conceptual"
        PRACTICAL = "PRACTICAL", "Practical"
        CODING = "CODING", "Coding"
        SCENARIO_BASED = "SCENARIO_BASED", "Scenario based"
        OUTPUT_BASED = "OUTPUT_BASED", "Output based"
        DEBUGGING = "DEBUGGING", "Debugging"
        COMPARISON = "COMPARISON", "Comparison"

    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name="interview_questions")
    question = models.CharField(max_length=500)
    short_answer = models.TextField()
    detailed_answer = models.TextField(blank=True)
    difficulty = models.CharField(max_length=20, choices=Difficulty.choices, default=Difficulty.BEGINNER)
    question_type = models.CharField(max_length=30, choices=QuestionType.choices, default=QuestionType.CONCEPTUAL)
    programming_language = models.CharField(max_length=40, blank=True, default="Python")
    code_example = models.TextField(blank=True)
    expected_output = models.TextField(blank=True)
    explanation = models.TextField(blank=True)
    tags = models.JSONField(default=list, blank=True)
    is_important = models.BooleanField(default=False)
    display_order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_interview_questions",
    )

    class Meta:
        ordering = ["display_order", "id"]
        indexes = [
            models.Index(fields=["topic", "difficulty", "is_published"]),
            models.Index(fields=["topic", "question_type", "is_published"]),
        ]

    def clean(self):
        super().clean()
        if not isinstance(self.tags, list):
            raise ValidationError({"tags": "Tags must be a JSON list."})

    def __str__(self):
        return f"{self.topic.title}: {self.question[:80]}"


class PracticeExercise(TimestampedModel):
    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name="practice_exercises")
    title = models.CharField(max_length=200)
    problem_statement = models.TextField()
    requirements = models.JSONField(default=list, blank=True)
    difficulty = models.CharField(
        max_length=20,
        choices=[("BEGINNER", "Beginner"), ("INTERMEDIATE", "Intermediate"), ("ADVANCED", "Advanced")],
        default="BEGINNER",
    )
    programming_language = models.CharField(max_length=40, default="Python")
    sample_input = models.TextField(blank=True)
    expected_output = models.TextField(blank=True)
    hints = models.JSONField(default=list, blank=True)
    solution_code = models.TextField(blank=True)
    solution_explanation = models.TextField(blank=True)
    display_order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=False)

    class Meta:
        ordering = ["display_order", "id"]
        indexes = [models.Index(fields=["topic", "is_published", "display_order"])]

    def clean(self):
        super().clean()
        if not isinstance(self.requirements, list):
            raise ValidationError({"requirements": "Requirements must be a JSON list."})
        if not isinstance(self.hints, list):
            raise ValidationError({"hints": "Hints must be a JSON list."})


class StudyMaterial(TimestampedModel):
    class ResourceType(models.TextChoices):
        PDF = "PDF", "PDF"
        DOCUMENT = "DOCUMENT", "Document"
        PRESENTATION = "PRESENTATION", "Presentation"
        CHEAT_SHEET = "CHEAT_SHEET", "Cheat sheet"
        SOURCE_CODE = "SOURCE_CODE", "Source code"
        EXTERNAL_LINK = "EXTERNAL_LINK", "External link"

    topic = models.ForeignKey(Topic, on_delete=models.CASCADE, related_name="study_materials")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    resource_type = models.CharField(max_length=30, choices=ResourceType.choices)
    file = models.FileField(upload_to="study_materials/", blank=True, null=True)
    external_url = models.URLField(blank=True)
    display_order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=False)

    class Meta:
        ordering = ["display_order", "id"]
        indexes = [models.Index(fields=["topic", "is_published", "display_order"])]

    def clean(self):
        super().clean()
        if self.resource_type == self.ResourceType.EXTERNAL_LINK:
            if not self.external_url:
                raise ValidationError({"external_url": "External links require a URL."})
            if self.file:
                raise ValidationError({"file": "External links cannot also include an uploaded file."})
        elif not self.file:
            raise ValidationError({"file": "This resource type requires an uploaded file."})
        if self.file:
            name = str(self.file.name).lower()
            allowed = {".pdf", ".doc", ".docx", ".ppt", ".pptx", ".txt", ".zip", ".py", ".js", ".html", ".css", ".sql"}
            if not any(name.endswith(ext) for ext in allowed):
                raise ValidationError({"file": "Unsupported study material file extension."})
            if getattr(self.file, "size", 0) > 20 * 1024 * 1024:
                raise ValidationError({"file": "Study materials must not exceed 20 MB."})

import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q

from apps.core.models import TimestampedModel


class Assessment(TimestampedModel):
    topic = models.ForeignKey(
        "courses.Topic",
        on_delete=models.CASCADE,
        related_name="assessments",
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    passing_percentage = models.PositiveSmallIntegerField(
        default=80,
        validators=[MinValueValidator(1), MaxValueValidator(100)],
    )
    time_limit_minutes = models.PositiveIntegerField(blank=True, null=True)
    max_attempts = models.PositiveIntegerField(blank=True, null=True)
    is_required = models.BooleanField(default=True)
    shuffle_questions = models.BooleanField(default=False)
    shuffle_options = models.BooleanField(default=False)
    display_order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=False)

    class Meta:
        ordering = ["display_order", "id"]
        indexes = [models.Index(fields=["topic", "is_published", "display_order"])]

    def has_valid_questions(self):
        active_questions = self.questions.filter(is_active=True)
        if not active_questions.exists():
            return False
        return all(
            question.options.count() >= 2
            and question.options.filter(is_correct=True).count() == 1
            for question in active_questions
        )

    def clean(self):
        super().clean()
        if self.is_published and not self.pk:
            raise ValidationError({"is_published": "Save the assessment before publishing it."})
        if self.is_published and not self.has_valid_questions():
            raise ValidationError(
                {"is_published": "A published assessment needs valid questions with exactly one correct option."}
            )

    def __str__(self):
        return f"{self.topic.title}: {self.title}"


class MCQQuestion(TimestampedModel):
    class QuestionType(models.TextChoices):
        SINGLE_CORRECT = "SINGLE_CORRECT", "Single correct answer"

    class Difficulty(models.TextChoices):
        BEGINNER = "BEGINNER", "Beginner"
        INTERMEDIATE = "INTERMEDIATE", "Intermediate"
        ADVANCED = "ADVANCED", "Advanced"

    assessment = models.ForeignKey(Assessment, on_delete=models.CASCADE, related_name="questions")
    question_text = models.TextField()
    question_type = models.CharField(
        max_length=30,
        choices=QuestionType.choices,
        default=QuestionType.SINGLE_CORRECT,
    )
    difficulty = models.CharField(max_length=20, choices=Difficulty.choices, default=Difficulty.BEGINNER)
    programming_language = models.CharField(max_length=40, blank=True)
    code_snippet = models.TextField(blank=True)
    explanation = models.TextField(blank=True)
    marks = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    display_order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["display_order", "id"]
        indexes = [models.Index(fields=["assessment", "is_active", "display_order"])]

    def clean(self):
        super().clean()
        if self.marks < 1:
            raise ValidationError({"marks": "Marks must be positive."})
        if self.pk and self.is_active:
            options = self.options.all()
            if options.count() > 0 and (
                options.count() < 2 or options.filter(is_correct=True).count() != 1
            ):
                raise ValidationError({"is_active": "An active question needs at least two options and exactly one correct answer."})

    def __str__(self):
        return self.question_text[:100]


class MCQOption(TimestampedModel):
    question = models.ForeignKey(MCQQuestion, on_delete=models.CASCADE, related_name="options")
    option_text = models.CharField(max_length=500)
    is_correct = models.BooleanField(default=False)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["display_order", "id"]
        constraints = [
            models.CheckConstraint(
                condition=~Q(option_text=""),
                name="mcq_option_text_not_empty",
            )
        ]

    def clean(self):
        super().clean()
        if not self.option_text.strip():
            raise ValidationError({"option_text": "Option text cannot be blank."})
        if self.pk is None and self.is_correct:
            return

    def __str__(self):
        return self.option_text


class AssessmentAttempt(TimestampedModel):
    class Status(models.TextChoices):
        IN_PROGRESS = "IN_PROGRESS", "In progress"
        SUBMITTED = "SUBMITTED", "Submitted"
        EXPIRED = "EXPIRED", "Expired"

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="assessment_attempts",
    )
    assessment = models.ForeignKey(Assessment, on_delete=models.PROTECT, related_name="attempts")
    attempt_number = models.PositiveIntegerField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.IN_PROGRESS)
    total_questions = models.PositiveIntegerField(default=0)
    answered_questions = models.PositiveIntegerField(default=0)
    correct_answers = models.PositiveIntegerField(default=0)
    incorrect_answers = models.PositiveIntegerField(default=0)
    total_marks = models.PositiveIntegerField(default=0)
    obtained_marks = models.PositiveIntegerField(default=0)
    percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    passing_percentage_snapshot = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(100)]
    )
    question_snapshot = models.JSONField(default=dict)
    is_passed = models.BooleanField(default=False)
    started_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["student", "assessment", "attempt_number"],
                name="unique_assessment_attempt_number",
            )
        ]
        ordering = ["-started_at", "-attempt_number"]


class AssessmentResponse(TimestampedModel):
    attempt = models.ForeignKey(AssessmentAttempt, on_delete=models.CASCADE, related_name="responses")
    question_snapshot_reference = models.CharField(max_length=64)
    selected_option_snapshot_reference = models.CharField(max_length=64, blank=True)
    is_correct = models.BooleanField(default=False)
    marks_awarded = models.PositiveIntegerField(default=0)
    answered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["attempt", "question_snapshot_reference"],
                name="unique_attempt_question_response",
            )
        ]


class GuestAssessmentAttempt(TimestampedModel):
    class Status(models.TextChoices):
        IN_PROGRESS = "IN_PROGRESS", "In progress"
        SUBMITTED = "SUBMITTED", "Submitted"
        EXPIRED = "EXPIRED", "Expired"

    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    assessment = models.ForeignKey(
        Assessment,
        on_delete=models.PROTECT,
        related_name="guest_attempts",
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.IN_PROGRESS)
    total_questions = models.PositiveIntegerField(default=0)
    answered_questions = models.PositiveIntegerField(default=0)
    correct_answers = models.PositiveIntegerField(default=0)
    incorrect_answers = models.PositiveIntegerField(default=0)
    total_marks = models.PositiveIntegerField(default=0)
    obtained_marks = models.PositiveIntegerField(default=0)
    percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    passing_percentage_snapshot = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(100)]
    )
    question_snapshot = models.JSONField(default=dict)
    is_passed = models.BooleanField(default=False)
    started_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(blank=True, null=True)
    expires_at = models.DateTimeField()

    class Meta:
        ordering = ["-started_at"]
        indexes = [
            models.Index(
                fields=["token", "status", "expires_at"],
                name="assessments_token_s_77c8db_idx",
            ),
            models.Index(
                fields=["expires_at"],
                name="assessments_expires_4fb391_idx",
            ),
        ]

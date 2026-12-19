from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.db import models

from apps.core.models import TimestampedModel


class MiniProject(TimestampedModel):
    class Difficulty(models.TextChoices):
        BEGINNER = "BEGINNER", "Beginner"
        INTERMEDIATE = "INTERMEDIATE", "Intermediate"
        ADVANCED = "ADVANCED", "Advanced"

    course = models.ForeignKey(
        "courses.Course",
        on_delete=models.CASCADE,
        related_name="mini_projects",
    )
    topic = models.ForeignKey(
        "courses.Topic",
        on_delete=models.PROTECT,
        related_name="mini_projects",
        blank=True,
        null=True,
    )
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220)
    description = models.TextField(blank=True)
    overview = models.TextField(blank=True)
    problem_statement = models.TextField(blank=True)
    requirements = models.JSONField(default=list, blank=True)
    technologies = models.JSONField(default=list, blank=True)
    skills_required = models.JSONField(default=list, blank=True)
    learning_objectives = models.JSONField(default=list, blank=True)
    instructions = models.TextField(blank=True)
    source_code = models.TextField(blank=True)
    expected_result = models.TextField(blank=True)
    screenshots = models.JSONField(default=list, blank=True)
    attachments = models.JSONField(default=list, blank=True)
    sample_solution = models.TextField(blank=True)
    additional_challenges = models.JSONField(default=list, blank=True)
    difficulty = models.CharField(max_length=20, choices=Difficulty.choices, default=Difficulty.BEGINNER)
    estimated_duration = models.PositiveIntegerField(default=0)
    thumbnail = models.ImageField(upload_to="mini_projects/thumbnails/", blank=True, null=True)
    starter_file = models.FileField(upload_to="project_starters/", blank=True, null=True)
    draft_content = models.JSONField(default=dict, blank=True)
    draft_thumbnail = models.ImageField(upload_to="mini_projects/draft_thumbnails/", blank=True, null=True)
    display_order = models.PositiveIntegerField(default=0)
    is_published = models.BooleanField(default=False)

    class Meta:
        ordering = ["display_order", "id"]
        constraints = [
            models.UniqueConstraint(fields=["course", "slug"], name="unique_project_slug_per_course"),
        ]

    def clean(self):
        super().clean()
        if self.topic_id and self.topic.module.course_id != self.course_id:
            raise ValidationError({"topic": "The topic must belong to the selected course."})
        for field in (
            "requirements",
            "technologies",
            "skills_required",
            "learning_objectives",
            "screenshots",
            "attachments",
            "additional_challenges",
        ):
            if not isinstance(getattr(self, field), list):
                raise ValidationError({field: f"{field.replace('_', ' ').capitalize()} must be a JSON list."})
        url_validator = URLValidator(schemes=("http", "https"))
        for field, label_field in (("screenshots", "caption"), ("attachments", "title")):
            for index, asset in enumerate(getattr(self, field)):
                if not isinstance(asset, dict):
                    raise ValidationError({field: f"Item {index + 1} must be an object."})
                label = asset.get(label_field, "")
                url = asset.get("url", "")
                if not isinstance(label, str) or not isinstance(url, str):
                    raise ValidationError({field: f"Item {index + 1} must have text labels and a URL."})
                try:
                    url_validator(url)
                except ValidationError as error:
                    raise ValidationError({field: f"Item {index + 1} must use a valid HTTP or HTTPS URL."}) from error
        if not isinstance(self.draft_content, dict):
            raise ValidationError({"draft_content": "Draft content must be a JSON object."})

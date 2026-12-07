from django.core.exceptions import ValidationError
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
        on_delete=models.SET_NULL,
        related_name="mini_projects",
        blank=True,
        null=True,
    )
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220)
    description = models.TextField(blank=True)
    problem_statement = models.TextField()
    requirements = models.JSONField(default=list, blank=True)
    technologies = models.JSONField(default=list, blank=True)
    instructions = models.TextField(blank=True)
    expected_result = models.TextField(blank=True)
    difficulty = models.CharField(max_length=20, choices=Difficulty.choices, default=Difficulty.BEGINNER)
    estimated_duration = models.PositiveIntegerField(default=0)
    starter_file = models.FileField(upload_to="project_starters/", blank=True, null=True)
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
        if not isinstance(self.requirements, list):
            raise ValidationError({"requirements": "Requirements must be a JSON list."})
        if not isinstance(self.technologies, list):
            raise ValidationError({"technologies": "Technologies must be a JSON list."})

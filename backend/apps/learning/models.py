from django.conf import settings
from django.db import models

from apps.core.models import TimestampedModel


class Enrollment(TimestampedModel):
    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="enrollments",
    )
    course = models.ForeignKey(
        "courses.Course",
        on_delete=models.CASCADE,
        related_name="enrollments",
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    enrolled_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["student", "course"], name="unique_student_course_enrollment"),
        ]


class TopicProgress(TimestampedModel):
    class Status(models.TextChoices):
        NOT_STARTED = "NOT_STARTED", "Not started"
        IN_PROGRESS = "IN_PROGRESS", "In progress"
        ASSESSMENT_PENDING = "ASSESSMENT_PENDING", "Assessment pending"
        RETRY_REQUIRED = "RETRY_REQUIRED", "Retry required"
        COMPLETED = "COMPLETED", "Completed"

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="topic_progress",
    )
    topic = models.ForeignKey(
        "courses.Topic",
        on_delete=models.CASCADE,
        related_name="student_progress",
    )
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.NOT_STARTED)
    assessment_passed = models.BooleanField(default=False)
    first_accessed_at = models.DateTimeField(blank=True, null=True)
    last_accessed_at = models.DateTimeField(blank=True, null=True)
    completed_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["student", "topic"], name="unique_student_topic_progress"),
        ]

    def save(self, *args, **kwargs):
        if self.completed_at is not None and not self.assessment_passed:
            self.completed_at = None
        super().save(*args, **kwargs)


class Bookmark(TimestampedModel):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="topic_bookmarks",
    )
    topic = models.ForeignKey(
        "courses.Topic",
        on_delete=models.CASCADE,
        related_name="bookmarks",
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["student", "topic"], name="unique_student_topic_bookmark"),
        ]

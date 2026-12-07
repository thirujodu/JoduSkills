from datetime import datetime

from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models

from apps.core.models import TimestampedModel


def graduation_year_validator(value):
    current_year = datetime.now().year
    if value < 1950 or value > current_year + 8:
        raise ValidationError("Enter a plausible graduation year.")


class User(AbstractUser, TimestampedModel):
    class Role(models.TextChoices):
        STUDENT = "STUDENT", "Student"
        MENTOR = "MENTOR", "Mentor"
        CONTENT_MANAGER = "CONTENT_MANAGER", "Content Manager"
        ADMIN = "ADMIN", "Admin"

    email = models.EmailField("email address", unique=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STUDENT)

    class Meta:
        indexes = [models.Index(fields=["role"])]

    def clean(self):
        super().clean()
        if self.email:
            self.email = self.__class__.objects.normalize_email(self.email)


class StudentProfile(TimestampedModel):
    phone_regex = RegexValidator(
        regex=r"^\+?[0-9]{7,15}$",
        message="Enter a valid phone number with 7 to 15 digits.",
    )

    user = models.OneToOneField(
        "accounts.User",
        on_delete=models.CASCADE,
        related_name="student_profile",
    )
    phone_number = models.CharField(max_length=20, blank=True, validators=[phone_regex])
    qualification = models.CharField(max_length=200, blank=True)
    graduation_year = models.PositiveIntegerField(
        blank=True,
        null=True,
        validators=[graduation_year_validator],
    )
    college_name = models.CharField(max_length=200, blank=True)
    profile_image = models.ImageField(upload_to="profile_images/", blank=True, null=True)
    bio = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True)

    def clean(self):
        super().clean()
        if self.profile_image:
            if getattr(self.profile_image, "size", 0) > 5 * 1024 * 1024:
                raise ValidationError({"profile_image": "Profile images must not exceed 5 MB."})

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} profile"

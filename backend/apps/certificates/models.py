import secrets
import uuid

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from apps.core.models import TimestampedModel


def certificate_number():
    return f"JDS-{timezone.now():%Y}-{uuid.uuid4().hex[:20].upper()}"


def verification_token():
    return secrets.token_urlsafe(32)


class InternshipCertificate(TimestampedModel):
    enrollment = models.OneToOneField(
        "internships.InternshipEnrollment",
        on_delete=models.PROTECT,
        related_name="certificate",
    )
    certificate_number = models.CharField(max_length=32, unique=True, default=certificate_number)
    verification_token = models.CharField(
        max_length=64,
        unique=True,
        default=verification_token,
        editable=False,
    )
    student_name = models.CharField(max_length=200)
    program_name = models.CharField(max_length=200)
    duration_days = models.PositiveSmallIntegerField()
    starts_at = models.DateTimeField()
    completion_date = models.DateField()
    issued_at = models.DateTimeField(default=timezone.now)
    revoked_at = models.DateTimeField(blank=True, null=True)
    revocation_reason = models.TextField(blank=True)

    class Meta:
        ordering = ["-issued_at", "-id"]

    def clean(self):
        super().clean()
        if self.revoked_at and self.revoked_at < self.issued_at:
            raise ValidationError({"revoked_at": "Revocation cannot predate certificate issuance."})

    def __str__(self):
        return self.certificate_number

from django.db import models
from django.utils import timezone

from apps.core.models import TimestampedModel


class RazorpayWebhookEvent(TimestampedModel):
    event_id = models.CharField(max_length=160, unique=True)
    payment = models.ForeignKey(
        "internships.InternshipPayment",
        on_delete=models.PROTECT,
        related_name="webhook_events",
    )
    event_type = models.CharField(max_length=80)
    payload_sha256 = models.CharField(max_length=64)
    processed_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-processed_at", "-id"]

    def __str__(self):
        return f"{self.event_type}: {self.event_id}"

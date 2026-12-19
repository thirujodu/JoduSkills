from django.db import models
from django.conf import settings


class TimestampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class AdminAuditLog(TimestampedModel):
    class Action(models.TextChoices):
        CREATE = "CREATE", "Create"
        UPDATE = "UPDATE", "Update"
        DELETE = "DELETE", "Delete"
        ARCHIVE = "ARCHIVE", "Archive"
        PUBLISH = "PUBLISH", "Publish"
        IMPORT = "IMPORT", "Import"
        EXPORT = "EXPORT", "Export"
        DUPLICATE = "DUPLICATE", "Duplicate"

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="admin_audit_logs",
    )
    action = models.CharField(max_length=20, choices=Action.choices)
    entity_type = models.CharField(max_length=80)
    entity_id = models.CharField(max_length=80, blank=True)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["entity_type", "entity_id"], name="core_admina_entity__3b796d_idx"),
            models.Index(fields=["actor", "created_at"], name="core_admina_actor_i_ffc3f5_idx"),
        ]

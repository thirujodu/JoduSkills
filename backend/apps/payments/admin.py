from django.contrib import admin

from .models import RazorpayWebhookEvent


@admin.register(RazorpayWebhookEvent)
class RazorpayWebhookEventAdmin(admin.ModelAdmin):
    list_display = ("event_id", "event_type", "payment", "processed_at")
    list_filter = ("event_type", "processed_at")
    search_fields = ("event_id", "payment__provider_order_id", "payment__provider_payment_id")
    readonly_fields = ("event_id", "payment", "event_type", "payload_sha256", "processed_at")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

from django.contrib import admin

from .models import InternshipCertificate


@admin.register(InternshipCertificate)
class InternshipCertificateAdmin(admin.ModelAdmin):
    list_display = (
        "certificate_number",
        "student_name",
        "program_name",
        "issued_at",
        "revoked_at",
    )
    list_filter = ("revoked_at", "issued_at")
    search_fields = (
        "certificate_number",
        "student_name",
        "enrollment__student__username",
        "enrollment__student__email",
    )
    readonly_fields = (
        "enrollment",
        "certificate_number",
        "verification_token",
        "student_name",
        "program_name",
        "duration_days",
        "starts_at",
        "completion_date",
        "issued_at",
    )
    fields = readonly_fields + ("revoked_at", "revocation_reason")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

from django.urls import path

from .views import PublicCertificateVerificationView, StudentCertificateDownloadView

urlpatterns = [
    path(
        "certificates/verify/<slug:token>/",
        PublicCertificateVerificationView.as_view(),
        name="certificate-verify",
    ),
    path(
        "certificates/me/<int:certificate_id>/download/",
        StudentCertificateDownloadView.as_view(),
        name="certificate-download",
    ),
]

from django.conf import settings
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.internships.permissions import IsStudent

from .models import InternshipCertificate
from .services import generate_certificate_pdf


class PublicCertificateVerificationView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, token):
        certificate = InternshipCertificate.objects.filter(verification_token=token).first()
        if certificate is None:
            return Response({"status": "invalid"})
        if certificate.revoked_at:
            return Response({
                "status": "revoked",
                "certificate_number": certificate.certificate_number,
                "revoked_at": certificate.revoked_at,
            })
        return Response({
            "status": "valid",
            "certificate_number": certificate.certificate_number,
            "program_name": certificate.program_name,
            "duration_days": certificate.duration_days,
            "completion_date": certificate.completion_date,
            "issued_at": certificate.issued_at,
        })


class StudentCertificateDownloadView(APIView):
    permission_classes = [IsStudent]

    def get(self, request, certificate_id):
        if not settings.DEBUG or not settings.ENABLE_CERTIFICATE_ISSUANCE:
            return Response({"detail": "Certificate downloads are not enabled."}, status=404)
        certificate = get_object_or_404(
            InternshipCertificate,
            pk=certificate_id,
            enrollment__student=request.user,
            revoked_at__isnull=True,
        )
        return FileResponse(
            generate_certificate_pdf(certificate),
            as_attachment=True,
            filename=f"{certificate.certificate_number}.pdf",
            content_type="application/pdf",
        )

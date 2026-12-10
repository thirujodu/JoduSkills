from io import BytesIO

import qrcode
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone
from PIL import Image
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

from apps.internships.models import InternshipCompletion, InternshipEnrollment
from apps.internships.services import completion_eligibility

from .models import InternshipCertificate


def certificate_eligibility(enrollment):
    result = completion_eligibility(enrollment)
    reasons = [
        reason for reason in result["reasons"]
        if not (enrollment.status == InternshipEnrollment.Status.COMPLETED and reason == "Enrollment must be active.")
    ]
    if enrollment.status != InternshipEnrollment.Status.COMPLETED:
        reasons.append("Internship must be marked complete by the assigned mentor.")
    completion = InternshipCompletion.objects.select_related("mentor").filter(enrollment=enrollment).first()
    if completion is None:
        reasons.append("A final mentor completion recommendation is required.")
    elif (
        not enrollment.assigned_mentor_id
        or completion.mentor_id != enrollment.assigned_mentor.user_id
        or completion.mentor.role != completion.mentor.Role.MENTOR
    ):
        reasons.append("The final completion recommendation must come from the assigned mentor.")
    return {
        "eligible": not reasons,
        "reasons": reasons,
        "checked_at": result["checked_at"],
        "issuance_enabled": settings.DEBUG and settings.ENABLE_CERTIFICATE_ISSUANCE,
    }


@transaction.atomic
def issue_certificate(enrollment):
    if not settings.DEBUG or not settings.ENABLE_CERTIFICATE_ISSUANCE:
        return None
    enrollment = (
        InternshipEnrollment.objects.select_for_update()
        .select_related("student", "program", "plan")
        .get(pk=enrollment.pk)
    )
    eligibility = certificate_eligibility(enrollment)
    if not eligibility["eligible"]:
        raise ValidationError({"certificate": eligibility["reasons"]})
    completion = InternshipCompletion.objects.get(enrollment=enrollment)
    certificate, created = InternshipCertificate.objects.get_or_create(
        enrollment=enrollment,
        defaults={
            "student_name": enrollment.student.get_full_name() or enrollment.student.username,
            "program_name": enrollment.program.title,
            "duration_days": enrollment.snapshot_duration_days,
            "starts_at": enrollment.starts_at,
            "completion_date": completion.mentor_approved_at.date(),
            "issued_at": completion.mentor_approved_at,
        },
    )
    if created:
        from apps.core.notifications import send_user_notification

        transaction.on_commit(lambda: send_user_notification(
            enrollment.student,
            "Your JoduSkills internship certificate is available",
            (
                f"Your certificate for {certificate.program_name} is available in your "
                "student internship dashboard. Certificate number: "
                f"{certificate.certificate_number}."
            ),
            "certificate_available",
        ))
    return certificate


def verification_url(certificate):
    base_url = getattr(settings, "PUBLIC_APP_URL", "http://127.0.0.1:5173").rstrip("/")
    return f"{base_url}/certificate-verification/{certificate.verification_token}"


def _logo_image():
    candidates = (
        settings.BASE_DIR / "frontend-build" / "brand-assets" / "logo.webp.png",
        settings.BASE_DIR.parent / "frontend" / "public" / "brand-assets" / "logo.webp.png",
        settings.BASE_DIR.parent / "brand-assets" / "logo.webp.png",
    )
    logo_path = next((path for path in candidates if path.is_file()), None)
    if logo_path is None:
        raise FileNotFoundError("The JoduSkills certificate logo was not found in the application assets.")
    image = Image.open(logo_path).convert("RGBA")
    output = BytesIO()
    image.save(output, format="PNG")
    output.seek(0)
    return ImageReader(output)


def _draw_fitted_centered(pdf, text, x, y, font, max_size, max_width):
    size = max_size
    while size > 10 and stringWidth(text, font, size) > max_width:
        size -= 1
    pdf.setFont(font, size)
    pdf.drawCentredString(x, y, text)


def generate_certificate_pdf(certificate):
    buffer = BytesIO()
    page_width, page_height = landscape(A4)
    pdf = canvas.Canvas(buffer, pagesize=(page_width, page_height), pageCompression=1)
    pdf.setTitle(f"JoduSkills Certificate {certificate.certificate_number}")
    pdf.setAuthor("JoduSkills")

    navy = colors.HexColor("#102544")
    blue = colors.HexColor("#0866E9")
    orange = colors.HexColor("#F39A24")
    muted = colors.HexColor("#5E6B7E")
    pdf.setFillColor(colors.white)
    pdf.rect(0, 0, page_width, page_height, fill=1, stroke=0)
    pdf.setStrokeColor(navy)
    pdf.setLineWidth(2)
    pdf.roundRect(24, 24, page_width - 48, page_height - 48, 12, fill=0, stroke=1)
    pdf.setFillColor(blue)
    pdf.rect(24, page_height - 34, page_width - 48, 10, fill=1, stroke=0)
    pdf.setFillColor(orange)
    pdf.rect(24, page_height - 37, page_width - 48, 3, fill=1, stroke=0)
    pdf.drawImage(_logo_image(), 65, page_height - 147, width=76, height=76, preserveAspectRatio=True, mask="auto")

    if settings.DEBUG:
        pdf.setFillColor(colors.HexColor("#FFF2D6"))
        pdf.roundRect(page_width / 2 - 122, page_height - 86, 244, 18, 8, fill=1, stroke=0)
        pdf.setFillColor(colors.HexColor("#8B4F00"))
        pdf.setFont("Helvetica-Bold", 8)
        pdf.drawCentredString(page_width / 2, page_height - 80, "TEST / SAMPLE - NOT A VALID CREDENTIAL")

    pdf.setFillColor(navy)
    pdf.setFont("Helvetica-Bold", 27)
    pdf.drawCentredString(page_width / 2, page_height - 103, "CERTIFICATE OF COMPLETION")
    pdf.setFillColor(muted)
    pdf.setFont("Helvetica", 12)
    pdf.drawCentredString(page_width / 2, page_height - 133, "This certificate is awarded to")
    pdf.setFillColor(navy)
    _draw_fitted_centered(
        pdf,
        certificate.student_name,
        page_width / 2,
        page_height - 177,
        "Helvetica-Bold",
        25,
        page_width - 200,
    )
    pdf.setStrokeColor(orange)
    pdf.setLineWidth(1.5)
    pdf.line(page_width / 2 - 150, page_height - 187, page_width / 2 + 150, page_height - 187)

    pdf.setFillColor(muted)
    pdf.setFont("Helvetica", 12)
    pdf.drawCentredString(page_width / 2, page_height - 218, "for successfully completing the")
    pdf.setFillColor(blue)
    _draw_fitted_centered(
        pdf,
        certificate.program_name,
        page_width / 2,
        page_height - 247,
        "Helvetica-Bold",
        19,
        page_width - 200,
    )
    pdf.setFillColor(navy)
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawCentredString(page_width / 2, page_height - 271, f"{certificate.duration_days}-day internship")

    start_date = timezone.localtime(certificate.starts_at).strftime("%d %B %Y")
    completion_date = certificate.completion_date.strftime("%d %B %Y")
    issued_date = timezone.localtime(certificate.issued_at).strftime("%d %B %Y")
    pdf.setFillColor(muted)
    pdf.setFont("Helvetica", 10)
    pdf.drawCentredString(page_width / 2, page_height - 303, f"Internship period: {start_date} – {completion_date}")
    pdf.drawCentredString(page_width / 2, page_height - 320, f"Issued: {issued_date}")

    pdf.setStrokeColor(navy)
    pdf.setLineWidth(0.8)
    pdf.line(85, 109, 270, 109)
    pdf.setFillColor(navy)
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawCentredString(177, 91, "Authorized Signature")
    pdf.setFillColor(muted)
    pdf.setFont("Helvetica", 8)
    pdf.drawCentredString(177, 77, "JoduSkills Internship Program")

    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=5, border=2)
    verify_url = verification_url(certificate)
    qr.add_data(verify_url)
    qr.make(fit=True)
    qr_image = qr.make_image(fill_color="#102544", back_color="white")
    qr_buffer = BytesIO()
    qr_image.save(qr_buffer, format="PNG")
    qr_buffer.seek(0)
    pdf.drawImage(ImageReader(qr_buffer), page_width - 163, 62, width=82, height=82, mask="auto")
    pdf.setFillColor(muted)
    pdf.setFont("Helvetica", 7)
    pdf.drawRightString(page_width - 65, 53, f"Verify: {certificate.certificate_number}")
    pdf.setFillColor(navy)
    pdf.setFont("Helvetica-Bold", 8)
    pdf.drawString(65, 53, f"Certificate No. {certificate.certificate_number}")
    pdf.showPage()
    pdf.save()
    buffer.seek(0)
    return buffer

import base64
import binascii
from datetime import timedelta
from decimal import Decimal
import re
import zlib
from unittest.mock import patch

import qrcode
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core import mail
from django.test import RequestFactory, TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.courses.models import Category, Course
from apps.internships.models import (
    AssignmentSubmission,
    InternshipAssignment,
    InternshipCompletion,
    InternshipEnrollment,
    InternshipModule,
    InternshipPayment,
    InternshipPlan,
    InternshipProgram,
    InternshipProject,
    MentorEvaluation,
    MentorProfile,
    ProjectSubmission,
)

from .models import InternshipCertificate
from .services import certificate_eligibility, generate_certificate_pdf, issue_certificate, verification_url

User = get_user_model()
TEST_CERTIFICATE_LABEL = b"TEST / SAMPLE - NOT A VALID CREDENTIAL"


def _pdf_content_streams(pdf_data):
    content = []
    normalized = pdf_data.replace(b"\r\n", b"\n")
    for segment in re.split(rb"(?<!end)stream\n", normalized)[1:]:
        stream = segment.split(b"endstream", 1)[0].rstrip(b"\r\n")
        if stream.endswith(b"~>"):
            stream = stream[:-2]
        try:
            decoded = base64.a85decode(stream)
            content.append(zlib.decompress(decoded))
        except (binascii.Error, ValueError, zlib.error):
            continue
    return b"".join(content)


@override_settings(
    DEBUG=True,
    ENABLE_CERTIFICATE_ISSUANCE=True,
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
)
class InternshipCertificateTests(TestCase):
    def setUp(self):
        mail.outbox.clear()
        self.admin_user = User.objects.create_user(
            username="certificate-admin",
            email="certificate-admin@example.com",
            password="test-password",
            role=User.Role.ADMIN,
        )
        self.student = User.objects.create_user(
            username="certificate-student",
            email="certificate-student@example.com",
            first_name="Asha",
            last_name="Learner",
            password="test-password",
            role=User.Role.STUDENT,
        )
        self.other_student = User.objects.create_user(
            username="certificate-other",
            email="certificate-other@example.com",
            password="test-password",
            role=User.Role.STUDENT,
        )
        self.mentor = User.objects.create_user(
            username="certificate-mentor",
            email="certificate-mentor@example.com",
            password="test-password",
            role=User.Role.MENTOR,
        )
        category = Category.objects.create(name="Certificate Programming", slug="certificate-programming")
        course = Course.objects.create(
            category=category,
            title="Certificate Course",
            slug="certificate-course",
            short_description="Test course.",
            description="Used for certificate tests.",
            created_by=self.admin_user,
        )
        self.plan = InternshipPlan.objects.create(
            slug="certificate-plan",
            name="One Month",
            duration_days=30,
            price=Decimal("299.00"),
            description="Plan for isolated certificate tests.",
        )
        self.program = InternshipProgram.objects.create(
            course=course,
            slug="certificate-program",
            title="Python Internship",
            description="A test internship program.",
        )
        self.program.plans.add(self.plan)
        self.mentor_profile = MentorProfile.objects.create(user=self.mentor)
        self.program.mentors.add(self.mentor_profile)
        self.module = InternshipModule.objects.create(
            program=self.program,
            plan=self.plan,
            week_number=1,
            title="Test module",
            learning_objectives="Practice.",
            lesson_content="Existing isolated test data.",
            is_published=True,
        )
        self.assignment = InternshipAssignment.objects.create(
            module=self.module,
            slug="required-assignment",
            title="Required assignment",
            instructions="Submit the completed work.",
            is_published=True,
        )
        self.project = InternshipProject.objects.create(
            program=self.program,
            plan=self.plan,
            slug="required-project",
            title="Required project",
            problem_statement="Build a project.",
            instructions="Submit the project.",
            due_after_days=20,
            is_published=True,
        )
        now = timezone.now()
        self.enrollment = InternshipEnrollment.objects.create(
            student=self.student,
            program=self.program,
            plan=self.plan,
            assigned_mentor=self.mentor_profile,
            status=InternshipEnrollment.Status.ACTIVE,
            snapshot_price=Decimal("299.00"),
            snapshot_currency="INR",
            snapshot_duration_days=30,
            payment_verified_at=now - timedelta(days=31),
            starts_at=now - timedelta(days=31),
            ends_at=now - timedelta(days=1),
        )
        self.payment = InternshipPayment.objects.create(
            enrollment=self.enrollment,
            amount=Decimal("299.00"),
            currency="INR",
            provider=InternshipPayment.Provider.RAZORPAY,
            status=InternshipPayment.Status.VERIFIED,
            provider_order_id="order_certificate",
            provider_payment_id="pay_certificate",
            verified_at=now - timedelta(days=31),
        )
        self.api = APIClient()

    def approve_required_work(self):
        assignment_submission = AssignmentSubmission.objects.create(
            enrollment=self.enrollment,
            assignment=self.assignment,
            attempt_number=1,
            response_text="Completed assignment.",
            status=AssignmentSubmission.Status.APPROVED,
        )
        project_submission = ProjectSubmission.objects.create(
            enrollment=self.enrollment,
            project=self.project,
            attempt_number=1,
            response_text="Completed project.",
            status=ProjectSubmission.Status.APPROVED,
        )
        for submission_field, submission in (
            ("assignment_submission", assignment_submission),
            ("project_submission", project_submission),
        ):
            MentorEvaluation.objects.create(
                mentor=self.mentor,
                **{submission_field: submission},
                score=Decimal("90.00"),
                feedback="Approved by the assigned mentor.",
                decision=MentorEvaluation.Decision.APPROVED,
            )
        return assignment_submission, project_submission

    def complete_enrollment(self):
        self.approve_required_work()
        now = timezone.now()
        self.enrollment.status = InternshipEnrollment.Status.COMPLETED
        self.enrollment.save(update_fields=["status", "active_student_program_key", "updated_at"])
        InternshipCompletion.objects.create(
            enrollment=self.enrollment,
            mentor=self.mentor,
            final_feedback="All required work completed.",
            eligibility_verified_at=now,
            mentor_approved_at=now,
        )

    def test_eligibility_requires_payment_duration_required_work_and_mentor_evaluations(self):
        blocked = certificate_eligibility(self.enrollment)
        self.assertFalse(blocked["eligible"])
        self.assertTrue(any("Required assignment not approved" in reason for reason in blocked["reasons"]))
        self.assertTrue(any("Required project not approved" in reason for reason in blocked["reasons"]))

        self.complete_enrollment()
        allowed = certificate_eligibility(self.enrollment)
        self.assertTrue(allowed["eligible"], allowed["reasons"])

        MentorEvaluation.objects.all().delete()
        missing_evaluations = certificate_eligibility(self.enrollment)
        self.assertFalse(missing_evaluations["eligible"])
        self.assertTrue(any("lacks an approved mentor evaluation" in reason for reason in missing_evaluations["reasons"]))

    def test_issue_certificate_and_generate_branded_pdf(self):
        self.complete_enrollment()
        with self.captureOnCommitCallbacks(execute=True):
            certificate = issue_certificate(self.enrollment)

        self.assertEqual(certificate.student_name, "Asha Learner")
        self.assertEqual(certificate.program_name, "Python Internship")
        self.assertEqual(certificate.duration_days, 30)
        self.assertTrue(certificate.certificate_number.startswith("JDS-"))
        self.assertEqual(issue_certificate(self.enrollment).pk, certificate.pk)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].subject, "Your JoduSkills internship certificate is available")
        self.assertEqual(certificate.completion_date, certificate.issued_at.date())
        pdf = generate_certificate_pdf(certificate)
        pdf_data = pdf.read()
        self.assertTrue(pdf_data.startswith(b"%PDF-"))
        self.assertIn(TEST_CERTIFICATE_LABEL, _pdf_content_streams(pdf_data))
        self.assertGreaterEqual(pdf_data.count(b"/Subtype /Image"), 2)

        qr_data = []
        original_add_data = qrcode.QRCode.add_data

        def capture_qr_data(instance, data, *args, **kwargs):
            qr_data.append(data)
            return original_add_data(instance, data, *args, **kwargs)

        with patch("qrcode.main.QRCode.add_data", new=capture_qr_data):
            generate_certificate_pdf(certificate)
        self.assertEqual(qr_data, [verification_url(certificate)])

        with override_settings(DEBUG=False):
            production_pdf = generate_certificate_pdf(certificate).read()
        self.assertNotIn(TEST_CERTIFICATE_LABEL, _pdf_content_streams(production_pdf))

    def test_issuance_cannot_be_enabled_outside_debug(self):
        self.complete_enrollment()
        with override_settings(DEBUG=False, ENABLE_CERTIFICATE_ISSUANCE=True):
            self.assertIsNone(issue_certificate(self.enrollment))
            self.assertFalse(certificate_eligibility(self.enrollment)["issuance_enabled"])

    def test_public_verification_is_minimal_and_reports_invalid_and_revoked(self):
        self.complete_enrollment()
        certificate = issue_certificate(self.enrollment)
        valid = self.api.get(f"/api/v1/certificates/verify/{certificate.verification_token}/")
        self.assertEqual(valid.status_code, 200)
        self.assertEqual(valid.data["status"], "valid")
        self.assertNotIn("student_name", valid.data)
        self.assertNotIn("email", valid.data)

        invalid = self.api.get("/api/v1/certificates/verify/not-a-real-certificate/")
        self.assertEqual(invalid.data["status"], "invalid")
        certificate.revoked_at = timezone.now()
        certificate.revocation_reason = "Administrative revocation."
        certificate.save(update_fields=["revoked_at", "revocation_reason", "updated_at"])
        revoked = self.api.get(f"/api/v1/certificates/verify/{certificate.verification_token}/")
        self.assertEqual(revoked.data["status"], "revoked")
        self.assertNotIn("revocation_reason", revoked.data)

    def test_certificate_download_requires_owner_and_non_revoked_certificate(self):
        self.complete_enrollment()
        certificate = issue_certificate(self.enrollment)
        path = f"/api/v1/certificates/me/{certificate.id}/download/"

        self.api.force_authenticate(self.other_student)
        denied = self.api.get(path)
        self.assertEqual(denied.status_code, 404)

        self.api.force_authenticate(self.student)
        allowed = self.api.get(path)
        self.assertEqual(allowed.status_code, 200)
        self.assertEqual(allowed["Content-Type"], "application/pdf")
        pdf_data = b"".join(allowed.streaming_content)
        self.assertTrue(pdf_data.startswith(b"%PDF-"))
        self.assertIn(TEST_CERTIFICATE_LABEL, _pdf_content_streams(pdf_data))

    def test_revoked_certificate_cannot_be_downloaded(self):
        self.complete_enrollment()
        certificate = issue_certificate(self.enrollment)
        certificate.revoked_at = timezone.now()
        certificate.save(update_fields=["revoked_at", "updated_at"])
        self.api.force_authenticate(self.student)
        path = f"/api/v1/certificates/me/{certificate.id}/download/"
        revoked = self.api.get(path)
        self.assertEqual(revoked.status_code, 404)

    def test_admin_can_revoke_but_cannot_create_or_delete_issued_certificates(self):
        model_admin = admin.site._registry[InternshipCertificate]
        request = RequestFactory().get("/")
        self.assertFalse(model_admin.has_add_permission(request))
        self.assertFalse(model_admin.has_delete_permission(request))
        self.assertIn("revoked_at", model_admin.fields)

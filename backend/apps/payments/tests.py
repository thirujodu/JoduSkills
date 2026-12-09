import hashlib
import hmac
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from apps.courses.models import Category, Course
from apps.internships.models import (
    InternshipEnrollment,
    InternshipPayment,
    InternshipPlan,
    InternshipProgram,
)

from .models import RazorpayWebhookEvent
from .services import (
    cancel_razorpay_payment,
    create_razorpay_order,
    process_razorpay_webhook,
    record_captured_payment,
    verify_and_record_razorpay_failure,
    verify_and_record_razorpay_payment,
)

User = get_user_model()


@override_settings(
    DEBUG=True,
    RAZORPAY_TEST_MODE=True,
    ENABLE_LIVE_PAYMENTS=False,
    ENABLE_PAID_INTERNSHIP_ENROLLMENT=True,
    RAZORPAY_TEST_KEY_ID="rzp_test_id",
    RAZORPAY_TEST_KEY_SECRET="test-secret",
    RAZORPAY_TEST_WEBHOOK_SECRET="webhook-secret",
)
class RazorpayIntegrationTests(TestCase):
    def setUp(self):
        self.student = User.objects.create_user(
            username="payment-student",
            email="payment-student@example.com",
            password="test-password",
            role=User.Role.STUDENT,
        )
        self.other_student = User.objects.create_user(
            username="other-payment-student",
            email="other-payment-student@example.com",
            password="test-password",
            role=User.Role.STUDENT,
        )
        category = Category.objects.create(name="Programming", slug="payment-programming")
        course = Course.objects.create(
            category=category,
            title="Payment Test Course",
            slug="payment-test-course",
            short_description="Test course.",
            description="Used for isolated payment tests.",
            created_by=self.student,
        )
        self.plan = InternshipPlan.objects.create(
            slug="test-payment-plan",
            name="Test plan",
            duration_days=30,
            price=Decimal("299.00"),
            description="Test plan.",
        )
        self.program = InternshipProgram.objects.create(
            course=course,
            slug="test-payment-program",
            title="Test internship",
            description="Test internship.",
        )
        self.program.plans.add(self.plan)
        self.enrollment = InternshipEnrollment.objects.create(
            student=self.student,
            program=self.program,
            plan=self.plan,
            snapshot_price=Decimal("299.00"),
            snapshot_currency="INR",
            snapshot_duration_days=30,
        )
        self.payment = InternshipPayment.objects.create(
            enrollment=self.enrollment,
            amount=Decimal("299.00"),
            currency="INR",
            provider=InternshipPayment.Provider.RAZORPAY,
        )
        self.api = APIClient()

    @staticmethod
    def fake_client(order=None, payment=None):
        return SimpleNamespace(
            order=SimpleNamespace(create=Mock(return_value=order)),
            payment=SimpleNamespace(fetch=Mock(return_value=payment)),
        )

    def test_order_uses_server_price_and_reuses_provider_order(self):
        provider_order = {"id": "order_test_1", "amount": 29900, "currency": "INR"}
        client = self.fake_client(order=provider_order)
        first = create_razorpay_order(self.enrollment, client=client)
        second = create_razorpay_order(self.enrollment, client=client)

        self.assertEqual(first.id, second.id)
        self.assertEqual(first.provider_order_id, "order_test_1")
        self.assertEqual(first.amount, Decimal("299.00"))
        client.order.create.assert_called_once()
        self.assertEqual(client.order.create.call_args.kwargs["data"]["amount"], 29900)

    def test_invalid_signature_is_rejected_before_provider_fetch(self):
        self.payment.provider_order_id = "order_test_1"
        self.payment.save(update_fields=["provider_order_id", "updated_at"])
        self.api.force_authenticate(self.student)
        response = self.api.post(
            "/api/v1/internships/payments/verify/",
            {
                "payment_id": self.payment.id,
                "razorpay_order_id": "order_test_1",
                "razorpay_payment_id": "pay_test_1",
                "razorpay_signature": "0" * 64,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["code"], "invalid_signature")
        self.api.force_authenticate(self.other_student)
        denied = self.api.post(
            "/api/v1/internships/payments/verify/",
            {
                "payment_id": self.payment.id,
                "razorpay_order_id": "order_test_1",
                "razorpay_payment_id": "pay_test_1",
                "razorpay_signature": "0" * 64,
            },
            format="json",
        )
        self.assertEqual(denied.status_code, 404)

    def test_invalid_webhook_signature_is_rejected(self):
        response = self.api.post(
            "/api/v1/internships/payments/webhook/razorpay/",
            data='{"event":"payment.captured"}',
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE="0" * 64,
            HTTP_X_RAZORPAY_EVENT_ID="event_invalid",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["code"], "invalid_signature")
        self.assertFalse(RazorpayWebhookEvent.objects.exists())

    def test_captured_payment_is_provider_verified_before_activation(self):
        self.payment.provider_order_id = "order_test_1"
        self.payment.save(update_fields=["provider_order_id", "updated_at"])
        message = b"order_test_1|pay_test_1"
        signature = hmac.new(b"test-secret", message, hashlib.sha256).hexdigest()
        provider_payment = {
            "id": "pay_test_1",
            "order_id": "order_test_1",
            "status": "captured",
            "amount": 29900,
            "currency": "INR",
        }
        client = self.fake_client(payment=provider_payment)

        verified = verify_and_record_razorpay_payment(
            self.payment,
            "order_test_1",
            "pay_test_1",
            signature,
            client=client,
        )
        duplicate = verify_and_record_razorpay_payment(
            verified,
            "order_test_1",
            "pay_test_1",
            signature,
            client=client,
        )

        self.enrollment.refresh_from_db()
        self.assertEqual(duplicate.status, InternshipPayment.Status.VERIFIED)
        self.assertEqual(self.enrollment.status, InternshipEnrollment.Status.ACTIVE)
        self.assertEqual(self.enrollment.payment_verified_at, verified.verified_at)
        self.assertEqual((self.enrollment.ends_at - self.enrollment.starts_at).days, 30)

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_verified_payment_sends_confirmation_and_activation_emails_once(self):
        mail.outbox.clear()
        self.payment.provider_order_id = "order_test_email"
        self.payment.save(update_fields=["provider_order_id", "updated_at"])

        with self.captureOnCommitCallbacks(execute=True):
            record_captured_payment(
                self.payment,
                "order_test_email",
                "pay_test_email",
                29900,
                "INR",
            )
        with self.captureOnCommitCallbacks(execute=True):
            record_captured_payment(
                self.payment,
                "order_test_email",
                "pay_test_email",
                29900,
                "INR",
            )

        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual(
            {message.subject for message in mail.outbox},
            {"Internship payment confirmed", "Your internship is now active"},
        )

    def test_provider_amount_mismatch_never_activates_enrollment(self):
        self.payment.provider_order_id = "order_test_1"
        self.payment.save(update_fields=["provider_order_id", "updated_at"])
        signature = hmac.new(
            b"test-secret",
            b"order_test_1|pay_test_1",
            hashlib.sha256,
        ).hexdigest()
        client = self.fake_client(payment={
            "id": "pay_test_1",
            "order_id": "order_test_1",
            "status": "captured",
            "amount": 79900,
            "currency": "INR",
        })
        with self.assertRaises(ValidationError):
            verify_and_record_razorpay_payment(
                self.payment,
                "order_test_1",
                "pay_test_1",
                signature,
                client=client,
            )
        self.enrollment.refresh_from_db()
        self.assertEqual(self.enrollment.status, InternshipEnrollment.Status.PAYMENT_PENDING)
        self.assertEqual(self.payment.status, InternshipPayment.Status.PENDING)

    def test_failed_attempt_is_marked_only_after_provider_confirmation(self):
        self.payment.provider_order_id = "order_test_1"
        self.payment.save(update_fields=["provider_order_id", "updated_at"])
        client = self.fake_client(payment={
            "id": "pay_test_failed",
            "order_id": "order_test_1",
            "status": "failed",
            "amount": 29900,
            "currency": "INR",
        })
        failed = verify_and_record_razorpay_failure(
            self.payment,
            "pay_test_failed",
            client=client,
        )
        self.enrollment.refresh_from_db()
        self.assertEqual(failed.status, InternshipPayment.Status.FAILED)
        self.assertEqual(self.enrollment.status, InternshipEnrollment.Status.PAYMENT_PENDING)

    def test_webhook_replay_is_idempotent_and_rejects_reused_event_id(self):
        self.payment.provider_order_id = "order_test_1"
        self.payment.save(update_fields=["provider_order_id", "updated_at"])
        payload = {
            "event": "payment.captured",
            "payload": {
                "payment": {
                    "entity": {
                        "id": "pay_test_1",
                        "order_id": "order_test_1",
                        "status": "captured",
                        "amount": 29900,
                        "currency": "INR",
                    },
                },
            },
        }
        first, created = process_razorpay_webhook("event_1", payload)
        duplicate, duplicate_created = process_razorpay_webhook("event_1", payload)
        self.assertTrue(created)
        self.assertFalse(duplicate_created)
        self.assertEqual(first.pk, duplicate.pk)
        self.assertEqual(RazorpayWebhookEvent.objects.count(), 1)

        altered = {
            **payload,
            "payload": {
                "payment": {
                    "entity": {
                        **payload["payload"]["payment"]["entity"],
                        "amount": 79800,
                    },
                },
            },
        }
        with self.assertRaises(ValidationError):
            process_razorpay_webhook("event_1", altered)

    def test_cancellation_allows_a_fresh_payment_attempt(self):
        cancelled = cancel_razorpay_payment(self.payment)
        self.assertEqual(cancelled.status, InternshipPayment.Status.CANCELLED)
        provider_order = {"id": "order_test_2", "amount": 29900, "currency": "INR"}
        next_payment = create_razorpay_order(
            self.enrollment,
            client=self.fake_client(order=provider_order),
        )
        self.assertNotEqual(next_payment.id, self.payment.id)
        self.assertEqual(next_payment.provider_order_id, "order_test_2")

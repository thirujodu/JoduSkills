import hashlib
import hmac
import json
from datetime import timedelta
from decimal import Decimal

import razorpay
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone
from requests import RequestException

from apps.internships.models import InternshipEnrollment, InternshipPayment

from .models import RazorpayWebhookEvent


class PaymentIntegrationDisabled(Exception):
    pass


class PaymentProviderUnavailable(Exception):
    pass


class InvalidPaymentSignature(Exception):
    pass


def payment_checkout_enabled():
    return bool(
        settings.DEBUG
        and settings.RAZORPAY_TEST_MODE
        and not settings.ENABLE_LIVE_PAYMENTS
        and settings.ENABLE_PAID_INTERNSHIP_ENROLLMENT
        and settings.RAZORPAY_TEST_KEY_ID
        and settings.RAZORPAY_TEST_KEY_SECRET
        and settings.RAZORPAY_TEST_WEBHOOK_SECRET
    )


def get_razorpay_client():
    if not payment_checkout_enabled():
        raise PaymentIntegrationDisabled
    return razorpay.Client(
        auth=(settings.RAZORPAY_TEST_KEY_ID, settings.RAZORPAY_TEST_KEY_SECRET),
    )


def _minor_units(amount):
    return int(Decimal(amount) * 100)


def _provider_error_types():
    return (
        razorpay.errors.BadRequestError,
        razorpay.errors.GatewayError,
        razorpay.errors.ServerError,
        RequestException,
    )


@transaction.atomic
def create_razorpay_order(enrollment, client=None):
    enrollment = InternshipEnrollment.objects.select_for_update().get(pk=enrollment.pk)
    if enrollment.status != InternshipEnrollment.Status.PAYMENT_PENDING:
        raise ValidationError("Only payment-pending enrollments can start checkout.")
    if enrollment.snapshot_currency != "INR":
        raise ValidationError("Razorpay checkout is configured for INR plans only.")

    payment = (
        InternshipPayment.objects.select_for_update()
        .filter(enrollment=enrollment)
        .order_by("-created_at", "-id")
        .first()
    )
    if payment and payment.status == InternshipPayment.Status.VERIFIED:
        raise ValidationError("This enrollment already has a verified payment.")
    if payment and payment.status in {
        InternshipPayment.Status.FAILED,
        InternshipPayment.Status.CANCELLED,
    }:
        payment = None
    if payment is None:
        payment = InternshipPayment.objects.create(
            enrollment=enrollment,
            amount=enrollment.snapshot_price,
            currency=enrollment.snapshot_currency,
            provider=InternshipPayment.Provider.RAZORPAY,
        )
    if payment.provider_order_id:
        return payment
    if payment.amount != enrollment.snapshot_price or payment.currency != enrollment.snapshot_currency:
        raise ValidationError("Payment amount does not match the enrollment price snapshot.")

    client = client or get_razorpay_client()
    order_data = {
        "amount": _minor_units(enrollment.snapshot_price),
        "currency": enrollment.snapshot_currency,
        "receipt": f"jds-internship-{payment.pk}",
        "notes": {
            "internship_enrollment_id": str(enrollment.pk),
            "payment_record_id": str(payment.pk),
        },
    }
    try:
        order = client.order.create(data=order_data)
    except _provider_error_types() as exc:
        raise PaymentProviderUnavailable from exc
    order_id = order.get("id")
    if (
        not order_id
        or order.get("amount") != order_data["amount"]
        or order.get("currency") != order_data["currency"]
    ):
        raise PaymentProviderUnavailable("Razorpay returned an order that did not match the requested amount.")

    payment.provider = InternshipPayment.Provider.RAZORPAY
    payment.provider_order_id = order_id
    payment.save(update_fields=["provider", "provider_order_id", "updated_at"])
    return payment


def payment_order_response(payment):
    return {
        "payment_id": payment.id,
        "order_id": payment.provider_order_id,
        "key_id": settings.RAZORPAY_TEST_KEY_ID,
        "amount": _minor_units(payment.amount),
        "currency": payment.currency,
        "status": payment.status,
    }


def _payment_signature_is_valid(order_id, payment_id, signature, secret):
    message = f"{order_id}|{payment_id}".encode()
    expected = hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def verify_razorpay_payment_signature(order_id, payment_id, signature):
    if not payment_checkout_enabled():
        raise PaymentIntegrationDisabled
    if not _payment_signature_is_valid(
        order_id,
        payment_id,
        signature,
        settings.RAZORPAY_TEST_KEY_SECRET,
    ):
        raise InvalidPaymentSignature


@transaction.atomic
def record_captured_payment(payment, provider_order_id, provider_payment_id, amount, currency):
    payment = InternshipPayment.objects.select_for_update().select_related(
        "enrollment__student",
        "enrollment__program",
    ).get(pk=payment.pk)
    enrollment = InternshipEnrollment.objects.select_for_update().select_related(
        "student",
        "program",
    ).get(pk=payment.enrollment_id)
    if payment.provider != InternshipPayment.Provider.RAZORPAY:
        raise ValidationError("This payment was not created for Razorpay checkout.")
    if not provider_order_id or provider_order_id != payment.provider_order_id:
        raise ValidationError("The captured payment does not match the stored order.")
    if payment.status == InternshipPayment.Status.VERIFIED:
        if payment.provider_payment_id == provider_payment_id:
            return payment
        raise ValidationError("This order was already verified with a different payment reference.")
    if payment.status == InternshipPayment.Status.REFUNDED:
        raise ValidationError("Refunded payments cannot activate an internship.")
    if payment.provider_payment_id and payment.provider_payment_id != provider_payment_id:
        raise ValidationError("The payment reference does not match this transaction.")
    if amount != _minor_units(enrollment.snapshot_price) or currency != enrollment.snapshot_currency:
        raise ValidationError("Captured amount does not match the enrollment price snapshot.")
    if payment.amount != enrollment.snapshot_price or payment.currency != enrollment.snapshot_currency:
        raise ValidationError("Payment record does not match the enrollment price snapshot.")

    now = timezone.now()
    payment.status = InternshipPayment.Status.VERIFIED
    payment.provider_payment_id = provider_payment_id
    payment.verified_at = now
    payment.save(update_fields=["status", "provider_payment_id", "verified_at", "updated_at"])

    was_payment_pending = enrollment.status == InternshipEnrollment.Status.PAYMENT_PENDING
    if was_payment_pending:
        enrollment.status = InternshipEnrollment.Status.ACTIVE
        enrollment.payment_verified_at = now
        enrollment.starts_at = now
        enrollment.ends_at = now + timedelta(days=enrollment.snapshot_duration_days)
        enrollment.save(update_fields=[
            "status",
            "payment_verified_at",
            "starts_at",
            "ends_at",
            "active_student_program_key",
            "updated_at",
        ])
    elif enrollment.status not in {
        InternshipEnrollment.Status.ACTIVE,
        InternshipEnrollment.Status.COMPLETED,
    }:
        raise ValidationError("This enrollment is not eligible for activation.")
    payment.enrollment.status = enrollment.status
    from apps.core.notifications import send_user_notification

    transaction.on_commit(lambda: send_user_notification(
        enrollment.student,
        "Internship payment confirmed",
        (
            f"Your payment of {payment.currency} {payment.amount} for "
            f"{enrollment.program.title} was verified successfully."
        ),
        "payment_confirmed",
    ))
    if was_payment_pending:
        transaction.on_commit(lambda: send_user_notification(
            enrollment.student,
            "Your internship is now active",
            (
                f"Your enrollment in {enrollment.program.title} is active. "
                f"Your internship begins {enrollment.starts_at:%Y-%m-%d} and ends "
                f"{enrollment.ends_at:%Y-%m-%d}."
            ),
            "internship_enrollment",
        ))
    return payment


def verify_and_record_razorpay_payment(payment, order_id, payment_id, signature, client=None):
    verify_razorpay_payment_signature(order_id, payment_id, signature)
    if order_id != payment.provider_order_id:
        raise InvalidPaymentSignature
    client = client or get_razorpay_client()
    try:
        provider_payment = client.payment.fetch(payment_id)
    except _provider_error_types() as exc:
        raise PaymentProviderUnavailable from exc
    if (
        provider_payment.get("id") != payment_id
        or provider_payment.get("order_id") != order_id
        or provider_payment.get("status") != "captured"
    ):
        raise ValidationError("Razorpay has not confirmed a captured payment for this order.")
    return record_captured_payment(
        payment,
        order_id,
        payment_id,
        provider_payment.get("amount"),
        provider_payment.get("currency"),
    )


@transaction.atomic
def record_failed_payment(payment, provider_order_id, provider_payment_id, amount, currency):
    payment = InternshipPayment.objects.select_for_update().select_related("enrollment").get(pk=payment.pk)
    if payment.provider != InternshipPayment.Provider.RAZORPAY:
        raise ValidationError("This payment was not created for Razorpay checkout.")
    if provider_order_id != payment.provider_order_id:
        raise ValidationError("The failed payment does not match the stored order.")
    if amount != _minor_units(payment.enrollment.snapshot_price) or currency != payment.enrollment.snapshot_currency:
        raise ValidationError("Failed payment details do not match the enrollment price snapshot.")
    if payment.status == InternshipPayment.Status.VERIFIED:
        raise ValidationError("A verified payment cannot be marked as failed.")
    if payment.status == InternshipPayment.Status.FAILED:
        if payment.provider_payment_id == provider_payment_id:
            return payment
        raise ValidationError("This payment attempt was already marked as failed.")
    if payment.status != InternshipPayment.Status.PENDING:
        raise ValidationError("Only pending payment attempts can be marked as failed.")
    payment.status = InternshipPayment.Status.FAILED
    payment.provider_payment_id = provider_payment_id
    payment.save(update_fields=["status", "provider_payment_id", "updated_at"])
    return payment


def verify_and_record_razorpay_failure(payment, payment_id, client=None):
    if not payment_checkout_enabled():
        raise PaymentIntegrationDisabled
    client = client or get_razorpay_client()
    try:
        provider_payment = client.payment.fetch(payment_id)
    except _provider_error_types() as exc:
        raise PaymentProviderUnavailable from exc
    if provider_payment.get("id") != payment_id or provider_payment.get("status") != "failed":
        raise ValidationError("Razorpay has not confirmed a failed payment for this attempt.")
    return record_failed_payment(
        payment,
        provider_payment.get("order_id"),
        payment_id,
        provider_payment.get("amount"),
        provider_payment.get("currency"),
    )


def verify_razorpay_webhook_signature(raw_body, signature):
    secret = settings.RAZORPAY_TEST_WEBHOOK_SECRET
    if (
        not settings.DEBUG
        or not settings.RAZORPAY_TEST_MODE
        or settings.ENABLE_LIVE_PAYMENTS
        or not secret
    ):
        raise PaymentIntegrationDisabled
    expected = hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature or ""):
        raise InvalidPaymentSignature


@transaction.atomic
def process_razorpay_webhook(event_id, payload):
    event_type = payload.get("event")
    if event_type not in {"payment.captured", "payment.failed"}:
        return None, False
    entity = payload.get("payload", {}).get("payment", {}).get("entity", {})
    order_id = entity.get("order_id")
    payment_id = entity.get("id")
    if not order_id or not payment_id:
        raise ValidationError("Webhook payment payload is incomplete.")

    payment = (
        InternshipPayment.objects.select_for_update()
        .filter(provider=InternshipPayment.Provider.RAZORPAY, provider_order_id=order_id)
        .first()
    )
    if payment is None:
        raise ValidationError("No matching internship payment exists for this webhook order.")

    payload_hash = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
    try:
        event, created = RazorpayWebhookEvent.objects.get_or_create(
            event_id=event_id,
            defaults={
                "payment": payment,
                "event_type": event_type,
                "payload_sha256": payload_hash,
            },
        )
    except IntegrityError:
        event = RazorpayWebhookEvent.objects.get(event_id=event_id)
        created = False
    if not created:
        if event.payload_sha256 != payload_hash:
            raise ValidationError("Webhook event id was reused with a different payload.")
        return event.payment, False

    if event_type == "payment.captured":
        if entity.get("status") != "captured":
            raise ValidationError("Webhook does not represent a captured payment.")
        record_captured_payment(
            payment,
            order_id,
            payment_id,
            entity.get("amount"),
            entity.get("currency"),
        )
    else:
        if entity.get("status") != "failed":
            raise ValidationError("Webhook does not represent a failed payment.")
        record_failed_payment(
            payment,
            order_id,
            payment_id,
            entity.get("amount"),
            entity.get("currency"),
        )
    return payment, True


@transaction.atomic
def cancel_razorpay_payment(payment):
    payment = InternshipPayment.objects.select_for_update().get(pk=payment.pk)
    if payment.status == InternshipPayment.Status.PENDING:
        payment.status = InternshipPayment.Status.CANCELLED
        payment.save(update_fields=["status", "updated_at"])
    return payment

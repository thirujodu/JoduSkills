import json

from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.internships.models import InternshipEnrollment, InternshipPayment
from apps.internships.permissions import IsStudent

from .serializers import PaymentCancellationSerializer, PaymentFailureSerializer, PaymentVerificationSerializer
from .services import (
    InvalidPaymentSignature,
    PaymentIntegrationDisabled,
    PaymentProviderUnavailable,
    cancel_razorpay_payment,
    create_razorpay_order,
    payment_checkout_enabled,
    payment_order_response,
    process_razorpay_webhook,
    verify_and_record_razorpay_payment,
    verify_and_record_razorpay_failure,
    verify_razorpay_webhook_signature,
)


def validation_detail(error):
    if getattr(error, "message_dict", None):
        return error.message_dict
    messages = getattr(error, "messages", None)
    return messages if messages else str(error)


def provider_error_response(error):
    if isinstance(error, PaymentIntegrationDisabled):
        return Response(
            {"detail": "Razorpay test checkout is not enabled.", "code": "payments_disabled"},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    if isinstance(error, InvalidPaymentSignature):
        return Response(
            {"detail": "Payment signature is invalid.", "code": "invalid_signature"},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if isinstance(error, PaymentProviderUnavailable):
        return Response(
            {
                "detail": "Razorpay could not verify the transaction. Please retry shortly.",
                "code": "provider_unavailable",
            },
            status=status.HTTP_502_BAD_GATEWAY,
        )
    if isinstance(error, DjangoValidationError):
        return Response({"detail": validation_detail(error)}, status=status.HTTP_400_BAD_REQUEST)
    raise error


class RazorpayOrderCreateView(APIView):
    permission_classes = [IsStudent]

    def post(self, request, enrollment_id):
        if not payment_checkout_enabled():
            return provider_error_response(PaymentIntegrationDisabled())
        enrollment = get_object_or_404(
            InternshipEnrollment.objects.select_related("plan"),
            pk=enrollment_id,
            student=request.user,
        )
        try:
            payment = create_razorpay_order(enrollment)
        except (PaymentIntegrationDisabled, PaymentProviderUnavailable, DjangoValidationError) as error:
            return provider_error_response(error)
        return Response(payment_order_response(payment), status=status.HTTP_200_OK)


class RazorpayPaymentVerifyView(APIView):
    permission_classes = [IsStudent]

    def post(self, request):
        serializer = PaymentVerificationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        payment = get_object_or_404(
            InternshipPayment.objects.select_related("enrollment"),
            pk=data["payment_id"],
            enrollment__student=request.user,
        )
        try:
            verified = verify_and_record_razorpay_payment(
                payment,
                data["razorpay_order_id"],
                data["razorpay_payment_id"],
                data["razorpay_signature"],
            )
        except (
            InvalidPaymentSignature,
            PaymentIntegrationDisabled,
            PaymentProviderUnavailable,
            DjangoValidationError,
        ) as error:
            return provider_error_response(error)
        return Response({
            "payment_id": verified.id,
            "status": verified.status,
            "enrollment_status": verified.enrollment.status,
        })


class RazorpayPaymentCancelView(APIView):
    permission_classes = [IsStudent]

    def post(self, request):
        if not payment_checkout_enabled():
            return provider_error_response(PaymentIntegrationDisabled())
        serializer = PaymentCancellationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payment = get_object_or_404(
            InternshipPayment.objects.select_related("enrollment"),
            pk=serializer.validated_data["payment_id"],
            enrollment__student=request.user,
        )
        if payment.provider != InternshipPayment.Provider.RAZORPAY:
            return Response({"detail": "Only Razorpay checkout attempts can be cancelled."}, status=400)
        cancelled = cancel_razorpay_payment(payment)
        return Response({"payment_id": cancelled.id, "status": cancelled.status})


class RazorpayPaymentFailureView(APIView):
    permission_classes = [IsStudent]

    def post(self, request):
        serializer = PaymentFailureSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payment = get_object_or_404(
            InternshipPayment.objects.select_related("enrollment"),
            pk=serializer.validated_data["payment_id"],
            enrollment__student=request.user,
        )
        if payment.provider != InternshipPayment.Provider.RAZORPAY:
            return Response({"detail": "Only Razorpay checkout attempts can be failed."}, status=400)
        try:
            failed = verify_and_record_razorpay_failure(
                payment,
                serializer.validated_data["razorpay_payment_id"],
            )
        except (
            PaymentIntegrationDisabled,
            PaymentProviderUnavailable,
            DjangoValidationError,
        ) as error:
            return provider_error_response(error)
        return Response({"payment_id": failed.id, "status": failed.status})


class RazorpayWebhookView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        signature = request.headers.get("X-Razorpay-Signature", "")
        event_id = request.headers.get("X-Razorpay-Event-Id", "")
        try:
            verify_razorpay_webhook_signature(request.body, signature)
        except (PaymentIntegrationDisabled, InvalidPaymentSignature) as error:
            return provider_error_response(error)
        if not event_id:
            return Response({"detail": "Razorpay event id is required."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            payload = json.loads(request.body)
        except (json.JSONDecodeError, UnicodeDecodeError):
            return Response({"detail": "Webhook body must be valid JSON."}, status=status.HTTP_400_BAD_REQUEST)
        if not isinstance(payload, dict):
            return Response({"detail": "Webhook body must be a JSON object."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            payment, created = process_razorpay_webhook(event_id, payload)
        except DjangoValidationError as error:
            return Response({"detail": validation_detail(error)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({
            "status": "processed" if created else "duplicate" if payment else "ignored",
        })

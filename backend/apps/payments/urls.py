from django.urls import path

from .views import (
    RazorpayOrderCreateView,
    RazorpayPaymentCancelView,
    RazorpayPaymentFailureView,
    RazorpayPaymentVerifyView,
    RazorpayWebhookView,
)

urlpatterns = [
    path(
        "internships/me/enrollments/<int:enrollment_id>/payment-order/",
        RazorpayOrderCreateView.as_view(),
        name="internship-payment-order",
    ),
    path("internships/payments/verify/", RazorpayPaymentVerifyView.as_view(), name="internship-payment-verify"),
    path("internships/payments/failure/", RazorpayPaymentFailureView.as_view(), name="internship-payment-failure"),
    path("internships/payments/cancel/", RazorpayPaymentCancelView.as_view(), name="internship-payment-cancel"),
    path("internships/payments/webhook/razorpay/", RazorpayWebhookView.as_view(), name="razorpay-webhook"),
]

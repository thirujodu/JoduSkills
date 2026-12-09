from django.contrib.auth import get_user_model
from django.db.models import Count, Q, Sum
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.certificates.models import InternshipCertificate
from apps.internships.models import InternshipEnrollment, InternshipPayment
from apps.accounts.permissions import IsContentManager


class AdminDashboardView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    def get(self, request):
        User = get_user_model()
        enrollments = InternshipEnrollment.objects.aggregate(
            total=Count("id"),
            active=Count("id", filter=Q(status=InternshipEnrollment.Status.ACTIVE)),
            completed=Count("id", filter=Q(status=InternshipEnrollment.Status.COMPLETED)),
            awaiting_payment=Count(
                "id",
                filter=Q(status=InternshipEnrollment.Status.PAYMENT_PENDING),
            ),
        )
        payments = InternshipPayment.objects.aggregate(
            total=Count("id"),
            verified=Count("id", filter=Q(status=InternshipPayment.Status.VERIFIED)),
            pending=Count("id", filter=Q(status=InternshipPayment.Status.PENDING)),
            verified_amount=Sum(
                "amount",
                filter=Q(status=InternshipPayment.Status.VERIFIED),
            ),
        )
        certificates = InternshipCertificate.objects.aggregate(
            total=Count("id"),
            revoked=Count("id", filter=Q(revoked_at__isnull=False)),
            valid=Count("id", filter=Q(revoked_at__isnull=True)),
        )
        return Response({
            "students": User.objects.filter(role=User.Role.STUDENT).count(),
            "enrollments": enrollments,
            "payments": payments,
            "certificates": certificates,
        })

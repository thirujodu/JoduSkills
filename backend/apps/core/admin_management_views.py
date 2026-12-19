from django.contrib.auth import get_user_model
from django.db.models import Q
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsContentManager
from apps.certificates.models import InternshipCertificate
from apps.core.models import AdminAuditLog
from apps.internships.models import InternshipEnrollment, InternshipPayment, InternshipPlan, InternshipProgram, MentorProfile


class AdminAuditListView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    def get(self, request):
        logs = AdminAuditLog.objects.select_related("actor")[:100]
        return Response([{
            "id": item.id,
            "actor": item.actor.get_full_name() or item.actor.username,
            "action": item.action,
            "entity_type": item.entity_type,
            "entity_id": item.entity_id,
            "metadata": item.metadata,
            "created_at": item.created_at,
        } for item in logs])


class AdminStudentListView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    def get(self, request):
        query = request.query_params.get("search", "").strip()
        students = get_user_model().objects.filter(role="STUDENT").select_related("student_profile")
        if query:
            students = students.filter(Q(username__icontains=query) | Q(email__icontains=query) | Q(first_name__icontains=query) | Q(last_name__icontains=query))
        return Response([{
            "id": item.id,
            "username": item.username,
            "name": item.get_full_name(),
            "email": item.email,
            "is_active": item.is_active,
            "date_joined": item.date_joined,
            "qualification": getattr(item.student_profile, "qualification", ""),
        } for item in students.order_by("-date_joined")[:200]])


class AdminStudentDetailView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    def patch(self, request, user_id):
        user = get_user_model().objects.filter(pk=user_id, role="STUDENT").first()
        if not user:
            return Response({"detail": "Student not found."}, status=status.HTTP_404_NOT_FOUND)
        if "is_active" not in request.data:
            return Response({"detail": "Only account status can be changed."}, status=status.HTTP_400_BAD_REQUEST)
        user.is_active = bool(request.data["is_active"])
        user.save(update_fields=["is_active"])
        AdminAuditLog.objects.create(actor=request.user, action=AdminAuditLog.Action.UPDATE, entity_type="Student", entity_id=user.pk, metadata={"is_active": user.is_active})
        return Response({"id": user.id, "is_active": user.is_active})


class AdminInternshipListView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    def get(self, request):
        programs = InternshipProgram.objects.select_related("course").prefetch_related("plans").all()
        plans = InternshipPlan.objects.all()
        return Response({
            "programs": [{
                "id": item.id,
                "slug": item.slug,
                "title": item.title,
                "status": item.status,
                "course": item.course.title,
                "plans": [{"id": plan.id, "name": plan.name, "duration_days": plan.duration_days, "price": str(plan.price), "is_published": plan.is_published} for plan in item.plans.all()],
            } for item in programs],
            "plans": [{
                "id": item.id,
                "slug": item.slug,
                "name": item.name,
                "duration_days": item.duration_days,
                "price": str(item.price),
                "is_published": item.is_published,
            } for item in plans],
        })


class AdminEnrollmentListView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    def get(self, request):
        enrollments = InternshipEnrollment.objects.select_related("student", "program", "plan", "assigned_mentor__user").all()[:200]
        return Response([{
            "id": item.id,
            "student": item.student.get_full_name() or item.student.username,
            "program": item.program.title,
            "plan": item.plan.name,
            "status": item.status,
            "mentor": item.assigned_mentor.user.get_full_name() or item.assigned_mentor.user.username if item.assigned_mentor else "",
            "created_at": item.created_at,
        } for item in enrollments])


class AdminPaymentListView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    def get(self, request):
        payments = InternshipPayment.objects.select_related("enrollment__student", "enrollment__program").all()[:200]
        return Response([{
            "id": item.id,
            "student": item.enrollment.student.get_full_name() or item.enrollment.student.username,
            "program": item.enrollment.program.title,
            "amount": str(item.amount),
            "status": item.status,
            "provider": item.provider,
            "provider_payment_id": item.provider_payment_id,
            "created_at": item.created_at,
        } for item in payments])


class AdminMentorListView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    def get(self, request):
        mentors = MentorProfile.objects.select_related("user").prefetch_related("assigned_programs").all()
        return Response([{
            "id": item.id,
            "name": item.user.get_full_name() or item.user.username,
            "email": item.user.email,
            "expertise": item.expertise,
            "programs": [program.title for program in item.assigned_programs.all()],
        } for item in mentors])


class AdminCertificateListView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    def get(self, request):
        certificates = InternshipCertificate.objects.select_related("enrollment__student", "enrollment__program").all()[:200]
        return Response([{
            "id": item.id,
            "student": item.enrollment.student.get_full_name() or item.enrollment.student.username,
            "program": item.enrollment.program.title,
            "certificate_number": item.certificate_number,
            "status": "revoked" if item.revoked_at else "valid",
            "issued_at": item.issued_at,
        } for item in certificates])

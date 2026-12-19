from django.contrib.auth import get_user_model
from django.db.models import Count, Q, Sum
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.certificates.models import InternshipCertificate
from apps.internships.models import InternshipEnrollment, InternshipPayment
from apps.courses.models import Course, Module, Topic, ContentBlock
from apps.assessments.models import Assessment
from apps.accounts.permissions import IsContentManager
from apps.accounts.models import StudentProfile
from apps.core.models import AdminAuditLog
from apps.internships.models import MentorProfile
from apps.courses.services import (
    CoursePublicationValidationError,
    build_course_publication_set,
    validate_course_draft_readiness,
)


class AdminDashboardView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    def get(self, request):
        User = get_user_model()
        topic_parent_visible = Q(
            module__course__status=Course.Status.PUBLISHED,
            module__course__published_at__isnull=False,
            module__course__category__is_active=True,
        )
        topic_counts = Topic.objects.aggregate(
            total=Count("id"),
            published=Count("id", filter=Q(is_published=True)),
            draft=Count("id", filter=Q(is_published=False)),
            visible=Count("id", filter=Q(is_published=True) & topic_parent_visible),
            hidden_by_parent=Count(
                "id",
                filter=Q(is_published=True) & ~topic_parent_visible,
            ),
        )
        course_summaries = []
        courses = Course.objects.select_related("category").annotate(
            total_topics=Count("modules__topics", distinct=True),
            visible_topics=Count(
                "modules__topics",
                filter=(
                    Q(status=Course.Status.PUBLISHED)
                    & Q(published_at__isnull=False)
                    & Q(category__is_active=True)
                    & Q(modules__topics__is_published=True)
                ),
                distinct=True,
            ),
            draft_topics=Count(
                "modules__topics",
                filter=Q(modules__topics__is_published=False),
                distinct=True,
            ),
        )
        for course in courses:
            try:
                publication_set = build_course_publication_set(
                    course,
                    include_unpublished=True,
                )
                validate_course_draft_readiness(course, publication_set)
                readiness = "READY"
            except CoursePublicationValidationError:
                readiness = "NEEDS_REVIEW"
            course_summaries.append({
                "id": course.pk,
                "name": course.title,
                "status": course.status,
                "total_topics": course.total_topics,
                "visible_topics": course.visible_topics,
                "draft_topics": course.draft_topics,
                "content_readiness": readiness,
            })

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
            "course_publication": course_summaries,
            "courses": {
                "total": Course.objects.count(),
                "published": Course.objects.filter(status=Course.Status.PUBLISHED).count(),
                "draft": Course.objects.filter(status=Course.Status.DRAFT).count(),
                "coming_soon": Course.objects.filter(status=Course.Status.COMING_SOON).count(),
            },
            "content": {
                "modules": Module.objects.count(),
                "topics": topic_counts["total"],
                "published_topics": topic_counts["published"],
                "draft_topics": topic_counts["draft"],
                "visible_topics": topic_counts["visible"],
                "hidden_by_parent": topic_counts["hidden_by_parent"],
                "topic_counting_rules": {
                    "total": "All Topic database rows.",
                    "published_and_draft": "Based only on Topic.is_published; these two counts sum to total.",
                    "visible": "Published topics in an active category and a published course with a publication timestamp.",
                    "hidden_by_parent": "Published topics failing the parent course/category visibility rule; this is a subset of published, not an additional total.",
                    "module": "Module publication does not gate the flat student topic list.",
                },
                "content_blocks": ContentBlock.objects.count(),
                "assessments": Assessment.objects.count(),
            },
        })

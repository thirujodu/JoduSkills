from django.db import transaction
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.courses.models import Course, Topic
from apps.courses.serializers import CourseListSerializer
from apps.assessments.models import AssessmentAttempt
from apps.projects.models import MiniProject
from .models import Bookmark, Enrollment, TopicProgress
from .services import TopicAccessService


class EnrollmentCreateView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request):
        course_slug = request.data.get("course_slug")
        course = Course.objects.publicly_visible().filter(slug=course_slug).first()
        if not course:
            return Response({"detail": "Course is not available for enrollment."}, status=status.HTTP_404_NOT_FOUND)
        if not course.is_free:
            return Response(
                {
                    "code": "PAYMENT_REQUIRED",
                    "detail": "Paid course enrollment is available only through the supported payment workflow.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )
        enrollment, created = Enrollment.objects.get_or_create(
            student=request.user,
            course=course,
            defaults={"status": Enrollment.Status.ACTIVE},
        )
        if not created and enrollment.status != Enrollment.Status.ACTIVE:
            enrollment.status = Enrollment.Status.ACTIVE
            enrollment.save(update_fields=["status", "updated_at"])
        first_topic = TopicAccessService(request.user).published_ordered_topics(course)
        return Response({
            "id": enrollment.id,
            "course": course.slug,
            "status": enrollment.status,
            "created": created,
            "first_topic": {
                "id": first_topic[0].id,
                "title": first_topic[0].title,
                "slug": first_topic[0].slug,
            } if first_topic else None,
        }, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class MyEnrollmentsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        enrollments = Enrollment.objects.filter(student=request.user).select_related("course")
        return Response([{
            "id": enrollment.id,
            "course_slug": enrollment.course.slug,
            "course_title": enrollment.course.title,
            "status": enrollment.status,
            "enrolled_at": enrollment.enrolled_at,
            "completed_at": enrollment.completed_at,
        } for enrollment in enrollments])


class TopicStartView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, topic_id):
        topic = Topic.objects.select_related("module__course").filter(pk=topic_id).first()
        if not topic:
            return Response({"detail": "Topic not found."}, status=status.HTTP_404_NOT_FOUND)
        denied = TopicAccessService(request.user).require_access(topic)
        if isinstance(denied, Response):
            return denied
        progress, _ = TopicProgress.objects.get_or_create(student=request.user, topic=topic)
        now = timezone.now()
        if progress.first_accessed_at is None:
            progress.first_accessed_at = now
        progress.last_accessed_at = now
        if progress.status == TopicProgress.Status.NOT_STARTED:
            progress.status = TopicProgress.Status.IN_PROGRESS
        progress.save()
        return Response({
            "topic_id": topic.id,
            "status": progress.status,
            "first_accessed_at": progress.first_accessed_at,
            "last_accessed_at": progress.last_accessed_at,
        })


class MyTopicProgressView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        progress = TopicProgress.objects.filter(student=request.user).select_related("topic")
        return Response([{
            "topic_id": item.topic_id,
            "topic_title": item.topic.title,
            "status": item.status,
            "assessment_passed": item.assessment_passed,
            "first_accessed_at": item.first_accessed_at,
            "last_accessed_at": item.last_accessed_at,
            "completed_at": item.completed_at,
        } for item in progress])


class CourseProgressView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, course_slug):
        course = Course.objects.publicly_visible().filter(slug=course_slug).first()
        if not course:
            return Response({"detail": "Course not found."}, status=status.HTTP_404_NOT_FOUND)
        if not Enrollment.objects.filter(
            student=request.user,
            course=course,
            status=Enrollment.Status.ACTIVE,
        ).exists():
            return Response({"code": "ENROLLMENT_REQUIRED"}, status=status.HTTP_403_FORBIDDEN)
        service = TopicAccessService(request.user)
        topics = service.published_ordered_topics(course)
        completed = sum(
            TopicProgress.objects.filter(
                student=request.user,
                topic=topic,
                status=TopicProgress.Status.COMPLETED,
            ).exists()
            for topic in topics
        )
        return Response({
            "course_slug": course.slug,
            "completed": completed,
            "total": len(topics),
            "percentage": round(completed * 100 / len(topics), 2) if topics else 0,
        })


class ContinueLearningView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        enrollments = Enrollment.objects.filter(
            student=request.user,
            status=Enrollment.Status.ACTIVE,
        ).select_related("course")
        items = []
        for enrollment in enrollments:
            service = TopicAccessService(request.user)
            topics = service.published_ordered_topics(enrollment.course)
            for topic in topics:
                state = service.topic_state(topic, topics)
                if state["is_accessible"] and not state["is_completed"]:
                    items.append({
                        "course_slug": enrollment.course.slug,
                        "course_title": enrollment.course.title,
                        "topic_id": topic.id,
                        "topic_title": topic.title,
                        "topic_slug": topic.slug,
                    })
                    break
        return Response({"items": items})


class BookmarkView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        bookmarks = Bookmark.objects.filter(student=request.user).select_related("topic")
        return Response([{
            "id": item.id,
            "topic_id": item.topic_id,
            "topic_title": item.topic.title,
            "created_at": item.created_at,
        } for item in bookmarks])

    def post(self, request):
        topic_id = request.data.get("topic_id")
        topic = Topic.objects.select_related("module__course").filter(pk=topic_id).first()
        if not topic:
            return Response({"detail": "Topic not found."}, status=status.HTTP_404_NOT_FOUND)
        denied = TopicAccessService(request.user).require_access(topic)
        if isinstance(denied, Response):
            return denied
        bookmark, created = Bookmark.objects.get_or_create(student=request.user, topic=topic)
        return Response({"id": bookmark.id, "topic_id": topic.id, "created": created}, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class BookmarkDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, bookmark_id):
        bookmark = Bookmark.objects.filter(pk=bookmark_id, student=request.user).first()
        if not bookmark:
            return Response({"detail": "Bookmark not found."}, status=status.HTTP_404_NOT_FOUND)
        bookmark.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class DashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = getattr(request.user, "student_profile", None)
        enrollments = (
            Enrollment.objects.filter(student=request.user)
            .select_related("course")
            .order_by("enrolled_at", "pk")[:1]
        )
        completed_topic_count = TopicProgress.objects.filter(
            student=request.user,
            status=TopicProgress.Status.COMPLETED,
        ).count()
        bookmarks = Bookmark.objects.filter(student=request.user).select_related("topic")[:10]
        attempts = AssessmentAttempt.objects.filter(student=request.user).select_related("assessment", "assessment__topic").order_by("-started_at")[:10]
        return Response({
            "profile": {
                "username": request.user.username,
                "first_name": request.user.first_name,
                "last_name": request.user.last_name,
                "qualification": profile.qualification if profile else "",
                "college_name": profile.college_name if profile else "",
            },
            "completed_topic_count": completed_topic_count,
            "enrolled_courses": [{
                "course_slug": item.course.slug,
                "title": item.course.title,
                "status": item.status,
            } for item in enrollments],
            "recent_assessment_attempts": [{
                "id": item.id,
                "assessment": item.assessment.title,
                "percentage": item.percentage,
                "is_passed": item.is_passed,
                "status": item.status,
            } for item in attempts],
            "saved_bookmarks": [{
                "id": item.id,
                "topic_id": item.topic_id,
                "topic_title": item.topic.title,
            } for item in bookmarks],
        })

import mimetypes

from django.http import FileResponse
from django.urls import reverse
from django.db.models import Q
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.throttles import PublicLearningRateThrottle
from apps.courses.models import Course
from apps.learning.services import TopicAccessService
from apps.learning.models import Enrollment
from .models import MiniProject


def project_thumbnail_url(request, project):
    if not project.thumbnail:
        return ""
    return request.build_absolute_uri(reverse("project-thumbnail", kwargs={"project_id": project.pk}))


def project_summary(request, project):
    return {
        "id": project.id,
        "title": project.title,
        "slug": project.slug,
        "description": project.description,
        "difficulty": project.difficulty,
        "estimated_duration": project.estimated_duration,
        "thumbnail_url": project_thumbnail_url(request, project),
        "display_order": project.display_order,
        "course": {
            "id": project.course_id,
            "title": project.course.title,
            "slug": project.course.slug,
        },
        "prerequisite_topic": {
            "id": project.topic_id,
            "title": project.topic.title,
        } if project.topic_id else None,
    }


class MiniProjectListView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [PublicLearningRateThrottle]

    def get(self, request):
        projects = MiniProject.objects.select_related(
            "course",
            "course__category",
            "topic",
        ).filter(
            is_published=True,
            course__status=Course.Status.PUBLISHED,
            course__published_at__isnull=False,
            course__category__is_active=True,
        ).filter(
            Q(topic__isnull=True) | Q(topic__is_published=True)
        )

        if request.user.is_authenticated:
            enrolled_courses = Enrollment.objects.filter(
                student=request.user,
                status=Enrollment.Status.ACTIVE,
            ).values("course_id")
            projects = projects.filter(
                Q(course__is_free=True) | Q(course_id__in=enrolled_courses)
            )
        else:
            projects = projects.filter(course__is_free=True)

        course_slug = request.query_params.get("course")
        if course_slug:
            projects = projects.filter(course__slug=course_slug)

        difficulty = request.query_params.get("difficulty", "").strip().upper()
        if difficulty:
            if difficulty not in MiniProject.Difficulty.values:
                return Response(
                    {"detail": "Choose a valid project difficulty."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            projects = projects.filter(difficulty=difficulty)

        projects = projects.order_by("display_order", "id")
        limit = request.query_params.get("limit")
        if limit:
            try:
                limit = int(limit)
            except ValueError:
                return Response(
                    {"detail": "Limit must be an integer between 1 and 12."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if not 1 <= limit <= 12:
                return Response(
                    {"detail": "Limit must be an integer between 1 and 12."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            projects = projects[:limit]

        return Response([project_summary(request, project) for project in projects])


class CourseProjectListView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [PublicLearningRateThrottle]

    def get(self, request, course_slug):
        course = Course.objects.publicly_visible().filter(slug=course_slug).first()
        if not course:
            return Response({"detail": "Course not found."}, status=status.HTTP_404_NOT_FOUND)
        if not course.is_free and not (
            request.user.is_authenticated
            and Enrollment.objects.filter(
                student=request.user,
                course=course,
                status=Enrollment.Status.ACTIVE,
            ).exists()
        ):
            return Response({"code": "ENROLLMENT_REQUIRED"}, status=status.HTTP_403_FORBIDDEN)
        projects = MiniProject.objects.filter(
            course=course,
            is_published=True,
        ).filter(
            Q(topic__isnull=True)
            | Q(topic__is_published=True)
        )
        return Response([
            project_summary(request, project)
            for project in projects.select_related("course", "topic").order_by("display_order", "id")
        ])


class MiniProjectDetailView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [PublicLearningRateThrottle]

    def get(self, request, project_id):
        project = MiniProject.objects.select_related("course", "topic__module").filter(
            pk=project_id,
            is_published=True,
            course__status=Course.Status.PUBLISHED,
            course__published_at__isnull=False,
            course__category__is_active=True,
        ).first()
        if not project:
            return Response({"detail": "Project not found."}, status=status.HTTP_404_NOT_FOUND)
        if project.topic_id and not project.topic.is_published:
            return Response({"detail": "Project not found."}, status=status.HTTP_404_NOT_FOUND)
        if not project.course.is_free:
            if not request.user.is_authenticated:
                return Response({"detail": "Authentication is required."}, status=status.HTTP_401_UNAUTHORIZED)
            if not Enrollment.objects.filter(
                student=request.user,
                course=project.course,
                status=Enrollment.Status.ACTIVE,
            ).exists():
                return Response({"code": "ENROLLMENT_REQUIRED"}, status=status.HTTP_403_FORBIDDEN)
        if project.topic and request.user.is_authenticated and not project.course.is_free:
            denied = TopicAccessService(request.user).require_access(project.topic)
            if isinstance(denied, Response):
                return denied
        return Response({
            "id": project.id,
            "course": {
                "id": project.course_id,
                "title": project.course.title,
                "slug": project.course.slug,
            },
            "title": project.title,
            "slug": project.slug,
            "description": project.description,
            "overview": project.overview or project.problem_statement,
            "problem_statement": project.problem_statement,
            "requirements": project.requirements,
            "technologies": project.technologies,
            "skills_required": project.skills_required,
            "learning_objectives": project.learning_objectives,
            "instructions": project.instructions,
            "source_code": project.source_code,
            "expected_result": project.expected_result,
            "screenshots": project.screenshots,
            "attachments": project.attachments,
            "sample_solution": project.sample_solution,
            "additional_challenges": project.additional_challenges,
            "difficulty": project.difficulty,
            "estimated_duration": project.estimated_duration,
            "thumbnail_url": project_thumbnail_url(request, project),
            "prerequisite_topic": {
                "id": project.topic_id,
                "title": project.topic.title,
            } if project.topic_id else None,
        })


class MiniProjectThumbnailView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [PublicLearningRateThrottle]

    def get(self, request, project_id):
        project = MiniProject.objects.select_related("course", "topic__module").filter(
            pk=project_id,
            is_published=True,
            course__status=Course.Status.PUBLISHED,
            course__published_at__isnull=False,
            course__category__is_active=True,
        ).filter(
            Q(topic__isnull=True) | Q(topic__is_published=True)
        ).first()
        if not project:
            return Response({"detail": "Project not found."}, status=status.HTTP_404_NOT_FOUND)
        if not project.course.is_free:
            if not request.user.is_authenticated:
                return Response({"detail": "Authentication is required."}, status=status.HTTP_401_UNAUTHORIZED)
            if not Enrollment.objects.filter(
                student=request.user,
                course=project.course,
                status=Enrollment.Status.ACTIVE,
            ).exists():
                return Response({"code": "ENROLLMENT_REQUIRED"}, status=status.HTTP_403_FORBIDDEN)
            if project.topic:
                denied = TopicAccessService(request.user).require_access(project.topic)
                if isinstance(denied, Response):
                    return denied
        if not project.thumbnail or not project.thumbnail.storage.exists(project.thumbnail.name):
            return Response({"detail": "Thumbnail not found."}, status=status.HTTP_404_NOT_FOUND)
        content_type, _ = mimetypes.guess_type(project.thumbnail.name)
        return FileResponse(project.thumbnail.open("rb"), content_type=content_type or "application/octet-stream")

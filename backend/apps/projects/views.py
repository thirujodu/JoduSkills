from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.courses.models import Course
from apps.learning.services import TopicAccessService
from apps.learning.models import Enrollment
from .models import MiniProject


class CourseProjectListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, course_slug):
        course = Course.objects.publicly_visible().filter(slug=course_slug).first()
        if not course:
            return Response({"detail": "Course not found."}, status=status.HTTP_404_NOT_FOUND)
        projects = MiniProject.objects.filter(course=course, is_published=True)
        return Response([{
            "id": project.id,
            "title": project.title,
            "slug": project.slug,
            "description": project.description,
            "difficulty": project.difficulty,
            "estimated_duration": project.estimated_duration,
            "display_order": project.display_order,
        } for project in projects.order_by("display_order", "id")])


class MiniProjectDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, project_id):
        project = MiniProject.objects.select_related("course", "topic").filter(
            pk=project_id,
            is_published=True,
            course__status=Course.Status.PUBLISHED,
        ).first()
        if not project:
            return Response({"detail": "Project not found."}, status=status.HTTP_404_NOT_FOUND)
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
        return Response({
            "id": project.id,
            "title": project.title,
            "slug": project.slug,
            "description": project.description,
            "problem_statement": project.problem_statement,
            "requirements": project.requirements,
            "technologies": project.technologies,
            "instructions": project.instructions,
            "expected_result": project.expected_result,
            "difficulty": project.difficulty,
            "estimated_duration": project.estimated_duration,
        })

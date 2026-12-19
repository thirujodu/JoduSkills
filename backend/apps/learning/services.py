from django.db.models import Q
from rest_framework.response import Response
from rest_framework import status

from apps.assessments.models import AssessmentAttempt
from apps.learning.models import Enrollment, TopicProgress
from apps.courses.models import Course


class TopicAccessService:
    def __init__(self, student):
        self.student = student

    def get_ordered_topics(self, course):
        from apps.courses.models import Topic
        return list(
            Topic.objects.filter(
                module__course=course,
                is_published=True,
            ).select_related("module").order_by(
                "course_display_order",
                "module__display_order",
                "module_id",
                "display_order",
                "id",
            )
        )

    def ordered_published_topics(self, course):
        from apps.courses.models import Topic
        return list(
            Topic.objects.filter(
                module__course=course,
                is_published=True,
            ).order_by(
                "course_display_order",
                "module__display_order",
                "module_id",
                "display_order",
                "id",
            ).values_list("pk", flat=True)
        )

    def enrollment_required(self, course):
        if not getattr(course, "category", None) or not course.category.is_active:
            return True
        if course.status != Course.Status.PUBLISHED or course.published_at is None:
            return True
        return not Enrollment.objects.filter(
            student=self.student,
            course=course,
            status=Enrollment.Status.ACTIVE,
        ).exists()

    def published_ordered_topics(self, course):
        from apps.courses.models import Topic
        return list(
            Topic.objects.filter(
                module__course=course,
                is_published=True,
            ).select_related("module").order_by(
                "course_display_order",
                "module__display_order",
                "module_id",
                "display_order",
                "id",
            )
        )

    def has_passed_required_assessments(self, topic):
        required = topic.assessments.filter(is_required=True, is_published=True)
        for assessment in required:
            if not AssessmentAttempt.objects.filter(
                student=self.student,
                assessment=assessment,
                status=AssessmentAttempt.Status.SUBMITTED,
                is_passed=True,
            ).exists():
                return False
        return True

    def topic_state(self, topic, ordered_topics=None):
        ordered_topics = ordered_topics or self.published_ordered_topics(topic.module.course)
        try:
            index = next(i for i, item in enumerate(ordered_topics) if item.id == topic.id)
        except StopIteration:
            return {
                "id": topic.id,
                "title": topic.title,
                "slug": topic.slug,
                "status": "LOCKED",
                "is_accessible": False,
                "is_completed": False,
            }

        progress, _ = TopicProgress.objects.get_or_create(student=self.student, topic=topic)
        if progress.status == TopicProgress.Status.COMPLETED or progress.assessment_passed:
            return self._state(topic, progress, ordered_topics, "COMPLETED", True, True)

        if index == 0:
            return self._state(topic, progress, ordered_topics, "AVAILABLE", True, False)

        prerequisite = ordered_topics[index - 1]
        prerequisite_progress = TopicProgress.objects.filter(
            student=self.student,
            topic=prerequisite,
            status=TopicProgress.Status.COMPLETED,
        ).exists()
        if prerequisite_progress or (
            not prerequisite.requires_assessment
            and prerequisite_progress
        ):
            return self._state(topic, progress, ordered_topics, "AVAILABLE", True, False)

        prerequisite_passed = self.has_passed_required_assessments(prerequisite)
        if prerequisite_passed:
            return self._state(topic, progress, ordered_topics, "AVAILABLE", True, False)
        return self._state(topic, progress, ordered_topics, "LOCKED", False, False, prerequisite)

    def _state(self, topic, progress, ordered_topics, state, accessible, completed, prerequisite=None):
        index = next((i for i, item in enumerate(ordered_topics) if item.id == topic.id), None)
        next_topic = ordered_topics[index + 1] if index is not None and index + 1 < len(ordered_topics) else None
        required_count = topic.assessments.filter(topic=topic, is_required=True, is_published=True).count()
        passed_count = 0
        for assessment in topic.assessments.filter(is_required=True, is_published=True):
            if AssessmentAttempt.objects.filter(
                student=self.student,
                assessment=assessment,
                status=AssessmentAttempt.Status.SUBMITTED,
                is_passed=True,
            ).exists():
                passed_count += 1
        return {
            "id": topic.id,
            "topic_id": topic.id,
            "title": topic.title,
            "slug": topic.slug,
            "display_order": topic.course_display_order or topic.display_order,
            "estimated_read_time": topic.estimated_read_time_minutes,
            "status": state,
            "is_accessible": accessible,
            "is_completed": completed,
            "requires_assessment": topic.requires_assessment,
            "prerequisite_topic": {
                "id": prerequisite.id,
                "title": prerequisite.title,
            } if prerequisite else None,
            "next_topic": {
                "id": next_topic.id,
                "title": next_topic.title,
                "slug": next_topic.slug,
            } if next_topic else None,
            "required_assessment_count": required_count,
            "passed_required_assessment_count": passed_count,
        }

    def require_access(self, topic):
        course = topic.module.course
        if self.enrollment_required(course):
            return Response(
                {"code": "ENROLLMENT_REQUIRED", "message": "Enroll in this course to access this topic."},
                status=status.HTTP_403_FORBIDDEN,
            )
        state = self.topic_state(topic)
        if not state["is_accessible"]:
            prerequisite = state.get("prerequisite_topic")
            return Response(
                {
                    "code": "TOPIC_LOCKED",
                    "message": "Complete the prerequisite topic and pass its required assessments.",
                    "prerequisite_topic": prerequisite,
                },
                status=status.HTTP_403_FORBIDDEN,
            )
        return state

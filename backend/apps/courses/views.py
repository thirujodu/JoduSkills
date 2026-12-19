from django.db.models import Count, FilteredRelation, Q
from django.http import FileResponse
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.throttles import PublicLearningRateThrottle
from apps.learning.models import Enrollment
from apps.learning.services import TopicAccessService
from .models import (
    Category, CodeExample, ContentBlock, Course, InterviewQuestion,
    PracticeExercise, StudyMaterial, Module, Topic,
)
from .serializers import (
    CategorySerializer, CodeExampleSerializer, ContentBlockSerializer,
    CourseDetailSerializer, CourseListSerializer, InterviewQuestionSerializer,
    PracticeExerciseSerializer, StudyMaterialSerializer,
)


def paid_course_access_error(request, course):
    if course.is_free or (
        request.user.is_authenticated
        and Enrollment.objects.filter(
            student=request.user,
            course=course,
            status=Enrollment.Status.ACTIVE,
        ).exists()
    ):
        return None
    return Response(
        {"code": "ENROLLMENT_REQUIRED", "message": "Enroll in this course to access its learning resources."},
        status=status.HTTP_403_FORBIDDEN,
    )


class CategoryListView(generics.ListAPIView):
    serializer_class = CategorySerializer
    permission_classes = [AllowAny]
    throttle_classes = [PublicLearningRateThrottle]

    def get_queryset(self):
        return Category.objects.filter(is_active=True).order_by("display_order", "id")


class CourseListView(generics.ListAPIView):
    serializer_class = CourseListSerializer
    permission_classes = [AllowAny]
    throttle_classes = [PublicLearningRateThrottle]

    def get_queryset(self):
        published_modules = FilteredRelation(
            "modules",
            condition=Q(
                modules__is_published=True,
                status=Course.Status.PUBLISHED,
            ),
        )
        queryset = Course.objects.publicly_listed().annotate(
            published_modules=published_modules,
            published_module_count=Count("published_modules", distinct=True),
            published_topic_count=Count(
                "modules__topics",
                filter=Q(
                    status=Course.Status.PUBLISHED,
                    modules__is_published=True,
                    modules__topics__is_published=True,
                ),
                distinct=True,
            ),
        ).select_related("category").order_by("display_order", "id")
        category = self.request.query_params.get("category")
        difficulty = self.request.query_params.get("difficulty")
        search = self.request.query_params.get("search")
        if category:
            queryset = queryset.filter(category__slug=category)
        if difficulty:
            queryset = queryset.filter(difficulty=difficulty.upper())
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search)
                | Q(short_description__icontains=search)
                | Q(description__icontains=search)
            )
        return queryset


class CourseDetailView(generics.RetrieveAPIView):
    serializer_class = CourseDetailSerializer
    permission_classes = [AllowAny]
    throttle_classes = [PublicLearningRateThrottle]
    lookup_field = "slug"
    lookup_url_kwarg = "course_slug"

    def get_queryset(self):
        return Course.objects.publicly_listed().select_related("category")


class CurriculumView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [PublicLearningRateThrottle]

    def get(self, request, course_slug):
        course = Course.objects.publicly_visible().filter(slug=course_slug).first()
        if not course:
            return Response({"detail": "Course not found."}, status=status.HTTP_404_NOT_FOUND)

        modules = Module.objects.filter(
            course=course,
            is_published=True,
        ).prefetch_related(
            "topics",
        ).order_by("display_order", "id")
        ordered_topics = list(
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

        def topic_summary(topic):
            return {
                "id": topic.id,
                "topic_id": topic.id,
                "title": topic.title,
                "slug": topic.slug,
                "display_order": topic.course_display_order or topic.display_order,
                "estimated_read_time": topic.estimated_read_time_minutes,
                "estimated_read_time_minutes": topic.estimated_read_time_minutes,
                "requires_assessment": topic.requires_assessment,
            }

        flat_topics = [topic_summary(topic) for topic in ordered_topics]

        if not request.user.is_authenticated:
            module_data = [
                {
                    "id": module.id,
                    "title": module.title,
                    "slug": module.slug,
                    "display_order": module.display_order,
                    "topics": [
                        {
                            "id": topic.id,
                            "title": topic.title,
                            "slug": topic.slug,
                            "display_order": topic.display_order,
                            "estimated_read_time": topic.estimated_read_time_minutes,
                            "requires_assessment": topic.requires_assessment,
                        }
                        for topic in module.topics.filter(is_published=True).order_by("display_order", "id")
                    ],
                }
                for module in modules
            ]
            return Response({
                "course": course.title,
                "modules": module_data,
                "topics": flat_topics,
                "authenticated": False,
                "enrolled": False,
            })

        enrollment = Enrollment.objects.filter(
            student=request.user,
            course=course,
            status=Enrollment.Status.ACTIVE,
        ).first()
        if not enrollment:
            module_data = [
                {
                    "id": module.id,
                    "title": module.title,
                    "slug": module.slug,
                    "display_order": module.display_order,
                    "topics": [
                        {
                            "id": topic.id,
                            "title": topic.title,
                            "slug": topic.slug,
                            "display_order": topic.display_order,
                            "estimated_read_time": topic.estimated_read_time_minutes,
                            "requires_assessment": topic.requires_assessment,
                        }
                        for topic in module.topics.filter(is_published=True).order_by("display_order", "id")
                    ],
                }
                for module in modules
            ]
            return Response({
                "course": course.title,
                "modules": module_data,
                "topics": flat_topics,
                "authenticated": True,
                "enrolled": False,
            })

        access = TopicAccessService(request.user)
        topic_states = {}
        for topic in ordered_topics:
            state = access.topic_state(topic, ordered_topics)
            state["estimated_read_time_minutes"] = topic.estimated_read_time_minutes
            topic_states[topic.id] = state
        module_data = []
        for module in modules:
            topic_data = []
            for topic in module.topics.filter(is_published=True).order_by("display_order", "id"):
                state = topic_states.get(topic.id)
                if state:
                    topic_data.append(state)
            module_data.append({
                "id": module.id,
                "title": module.title,
                "slug": module.slug,
                "display_order": module.display_order,
                "topics": topic_data,
            })
        enrolled_topics = [topic_states[topic.id] for topic in ordered_topics]
        completed_count = sum(1 for topic in enrolled_topics if topic["is_completed"])
        total = len(ordered_topics)
        return Response({
            "course": course.title,
            "authenticated": True,
            "enrolled": True,
            "course_progress": {
                "completed": completed_count,
                "total": total,
                "percentage": round(completed_count * 100 / total, 2) if total else 0,
            },
            "modules": module_data,
            "topics": enrolled_topics,
        })


class ProtectedTopicMixin:
    def get_topic(self, topic_id):
        topic = Topic.objects.select_related("module__course__category").filter(pk=topic_id).first()
        if not topic:
            return None, Response({"detail": "Topic not found."}, status=status.HTTP_404_NOT_FOUND)
        course = topic.module.course
        if (
            not topic.is_published
            or course.status != Course.Status.PUBLISHED
            or not course.category.is_active
            or course.published_at is None
        ):
            return None, Response({"detail": "Topic is not published."}, status=status.HTTP_404_NOT_FOUND)
        return topic, None

    def require_access(self, request, topic):
        course = topic.module.course
        enrolled = request.user.is_authenticated and Enrollment.objects.filter(
            student=request.user,
            course=course,
            status=Enrollment.Status.ACTIVE,
        ).exists()
        if not enrolled:
            denied = paid_course_access_error(request, course)
            if denied:
                return denied
        if not enrolled:
            return None
        service = TopicAccessService(request.user)
        state = service.require_access(topic)
        if isinstance(state, Response):
            return state
        return None


class TopicDetailView(ProtectedTopicMixin, APIView):
    permission_classes = [AllowAny]
    throttle_classes = [PublicLearningRateThrottle]

    def get(self, request, topic_id):
        topic, error = self.get_topic(topic_id)
        if error:
            return error
        denied = self.require_access(request, topic)
        if denied:
            return denied
        from .serializers import TopicSummarySerializer
        return Response(TopicSummarySerializer(topic).data)


class TopicResourceListView(ProtectedTopicMixin, APIView):
    permission_classes = [AllowAny]
    throttle_classes = [PublicLearningRateThrottle]
    resource_type = None
    serializer_class = None

    def get(self, request, topic_id):
        topic, error = self.get_topic(topic_id)
        if error:
            return error
        denied = self.require_access(request, topic)
        if denied:
            return denied
        queryset = getattr(topic, self.resource_type).filter(is_published=True).order_by("display_order", "id")
        serializer = self.serializer_class(queryset, many=True, context={"request": request})
        return Response(serializer.data)


class TopicContentView(TopicResourceListView):
    resource_type = "content_blocks"
    serializer_class = ContentBlockSerializer


class TopicExamplesView(TopicResourceListView):
    resource_type = "code_examples"
    serializer_class = CodeExampleSerializer


class TopicInterviewView(TopicResourceListView):
    resource_type = "interview_questions"
    serializer_class = InterviewQuestionSerializer


class TopicExercisesView(TopicResourceListView):
    resource_type = "practice_exercises"
    serializer_class = PracticeExerciseSerializer


class TopicMaterialsView(TopicResourceListView):
    resource_type = "study_materials"
    serializer_class = StudyMaterialSerializer


class TopicAssessmentsView(ProtectedTopicMixin, APIView):
    permission_classes = [AllowAny]
    throttle_classes = [PublicLearningRateThrottle]

    def get(self, request, topic_id):
        topic, error = self.get_topic(topic_id)
        if error:
            return error
        denied = self.require_access(request, topic)
        if denied:
            return denied
        assessments = topic.assessments.filter(is_published=True).order_by("display_order", "id")
        return Response([{
            "id": assessment.id,
            "title": assessment.title,
            "description": assessment.description,
            "passing_percentage": assessment.passing_percentage,
            "time_limit_minutes": assessment.time_limit_minutes,
            "max_attempts": assessment.max_attempts,
            "is_required": assessment.is_required,
        } for assessment in assessments])


class StudyMaterialDownloadView(ProtectedTopicMixin, APIView):
    permission_classes = [AllowAny]
    throttle_classes = [PublicLearningRateThrottle]

    def get(self, request, material_id):
        material = StudyMaterial.objects.select_related("topic__module__course__category").filter(
            pk=material_id,
            is_published=True,
        ).first()
        if not material or not material.file:
            return Response({"detail": "Study material not found."}, status=status.HTTP_404_NOT_FOUND)
        topic = material.topic
        course = topic.module.course
        if (
            not topic.is_published
            or course.status != Course.Status.PUBLISHED
            or not course.category.is_active
            or course.published_at is None
        ):
            return Response({"detail": "Study material is not published."}, status=status.HTTP_404_NOT_FOUND)
        denied = self.require_access(request, topic)
        if denied:
            return denied
        if not material.file.storage.exists(material.file.name):
            return Response({"detail": "File unavailable."}, status=status.HTTP_404_NOT_FOUND)
        return FileResponse(material.file.open("rb"), as_attachment=True, filename=material.file.name.rsplit("/", 1)[-1])


class CourseInterviewView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [PublicLearningRateThrottle]

    def get(self, request, course_slug):
        course = Course.objects.publicly_visible().filter(slug=course_slug).first()
        if not course:
            return Response({"detail": "Course not found."}, status=status.HTTP_404_NOT_FOUND)
        denied = paid_course_access_error(request, course)
        if denied:
            return denied
        queryset = InterviewQuestion.objects.filter(
            topic__module__course=course,
            topic__is_published=True,
            is_published=True,
        ).select_related("topic")
        search = request.query_params.get("search")
        difficulty = request.query_params.get("difficulty")
        question_type = request.query_params.get("question_type")
        important = request.query_params.get("important")
        if search:
            queryset = queryset.filter(Q(question__icontains=search) | Q(short_answer__icontains=search) | Q(detailed_answer__icontains=search))
        if difficulty:
            queryset = queryset.filter(difficulty=difficulty.upper())
        if question_type:
            queryset = queryset.filter(question_type=question_type.upper())
        if important in {"true", "false"}:
            queryset = queryset.filter(is_important=(important == "true"))

        queryset = queryset.order_by(
            "topic__course_display_order",
            "topic__module__display_order",
            "topic__display_order",
            "display_order",
            "id",
        )
        return Response(InterviewQuestionSerializer(queryset, many=True).data)

import json
import mimetypes
import re
from uuid import uuid4
from pathlib import Path

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.db.models import BigIntegerField, Count, Exists, Max, OuterRef, Q
from django.db.models.deletion import ProtectedError
from django.db.models.functions import Cast
from django.http import FileResponse, JsonResponse
from django.utils.text import slugify
from rest_framework import generics, status
from rest_framework.exceptions import ValidationError as ApiValidationError
from rest_framework.parsers import JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdministrator, IsContentManager
from apps.assessments.models import (
    Assessment,
    AssessmentAttempt,
    GuestAssessmentAttempt,
    MCQOption,
    MCQQuestion,
)
from apps.certificates.models import InternshipCertificate
from apps.core.models import AdminAuditLog
from apps.internships.models import InternshipEnrollment, InternshipPayment, InternshipProgram
from apps.learning.models import Bookmark, Enrollment, TopicProgress
from apps.projects.models import MiniProject
from .admin_serializers import (
    AdminAssessmentSerializer,
    AdminCategorySerializer,
    AdminCodeExampleSerializer,
    AdminContentBlockSerializer,
    AdminCourseSerializer,
    AdminInterviewQuestionSerializer,
    AdminMCQQuestionSerializer,
    AdminMiniProjectSerializer,
    AdminModuleSerializer,
    AdminPracticeExerciseSerializer,
    AdminStudyMaterialSerializer,
    AdminTopicSerializer,
)
from .models import (
    Category,
    CodeExample,
    ContentBlock,
    Course,
    InterviewQuestion,
    Module,
    PracticeExercise,
    StudyMaterial,
    Topic,
)
from .services import (
    build_course_publication_set,
    publish_course_publication_set,
    validate_course_draft_readiness,
)


def audit(request, action, entity_type, entity_id="", metadata=None):
    AdminAuditLog.objects.create(
        actor=request.user,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        metadata=metadata or {},
    )


def course_publication_audit():
    return AdminAuditLog.objects.annotate(
        course_entity_id=Cast("entity_id", output_field=BigIntegerField())
    ).filter(
        entity_type="Course",
        course_entity_id=OuterRef("pk"),
    ).filter(
        Q(action=AdminAuditLog.Action.PUBLISH)
        | Q(action=AdminAuditLog.Action.UPDATE, metadata__operation="unpublish")
        | Q(action=AdminAuditLog.Action.ARCHIVE, metadata__was_published=True)
    )


def course_was_published(course):
    if course.status == Course.Status.PUBLISHED:
        return True
    return AdminAuditLog.objects.filter(
        entity_type="Course",
        entity_id=str(course.pk),
    ).filter(
        Q(action=AdminAuditLog.Action.PUBLISH)
        | Q(action=AdminAuditLog.Action.UPDATE, metadata__operation="unpublish")
        | Q(action=AdminAuditLog.Action.ARCHIVE, metadata__was_published=True)
    ).exists()


def has_learner_history(topics):
    return (
        TopicProgress.objects.filter(topic__in=topics).exists()
        or Bookmark.objects.filter(topic__in=topics).exists()
        or AssessmentAttempt.objects.filter(assessment__topic__in=topics).exists()
        or GuestAssessmentAttempt.objects.filter(assessment__topic__in=topics).exists()
    )


def exclude_soft_deleted(queryset, model):
    archived_ids = AdminAuditLog.objects.filter(
        entity_type=model.__name__,
        action=AdminAuditLog.Action.ARCHIVE,
        metadata__soft_deleted=True,
    ).values_list("entity_id", flat=True)
    return queryset.exclude(pk__in=archived_ids)


def selected_course_topic_ids(request, course, *, required=False):
    raw_ids = request.data.get("topic_ids")
    if raw_ids is None:
        if required:
            return None, Response(
                {"topic_ids": "Select the topics to publish."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return None, None
    if not isinstance(raw_ids, list):
        return None, Response(
            {"topic_ids": "Provide a list of topic IDs."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    topic_ids = []
    for value in raw_ids:
        if isinstance(value, bool) or not isinstance(value, (int, str)):
            return None, Response(
                {"topic_ids": "Topic IDs must be positive integers."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        text = str(value).strip()
        if (
            not text.isdigit()
            or len(text) > 19
            or int(text) < 1
            or int(text) > 9223372036854775807
        ):
            return None, Response(
                {"topic_ids": "Topic IDs must be positive integers."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        topic_ids.append(int(text))
    if len(topic_ids) != len(set(topic_ids)):
        return None, Response(
            {"topic_ids": "Provide each topic ID only once."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    matching_ids = set(
        exclude_soft_deleted(
            Topic.objects.filter(module__course=course),
            Topic,
        ).filter(pk__in=topic_ids).values_list("pk", flat=True)
    )
    if matching_ids != set(topic_ids):
        return None, Response(
            {"topic_ids": "One or more selected topics do not belong to this course or are archived."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    return topic_ids, None


def normalize_sibling_orders(instance, parent_field, parent_id):
    siblings = exclude_soft_deleted(
        instance.__class__.objects.select_for_update().filter(
            **{parent_field: parent_id}
        ),
        instance.__class__,
    ).order_by("display_order", "pk")
    for order, sibling in enumerate(siblings, start=1):
        if sibling.display_order != order:
            instance.__class__.objects.filter(pk=sibling.pk).update(
                display_order=order
            )


def normalize_course_topic_orders(course, lock=False):
    queryset = exclude_soft_deleted(
        Topic.objects.select_related("module").filter(module__course=course),
        Topic,
    )
    if lock:
        queryset = queryset.select_for_update()
    topics = list(
        queryset.order_by(
            "course_display_order",
            "module__display_order",
            "module_id",
            "display_order",
            "pk",
        )
    )
    for order, topic in enumerate(topics, start=1):
        if topic.course_display_order != order:
            Topic.objects.filter(pk=topic.pk).update(course_display_order=order)
            topic.course_display_order = order
    return topics


def get_or_create_internal_topic_module(course):
    active_modules = exclude_soft_deleted(Module.objects.filter(course=course), Module)
    module = active_modules.order_by("display_order", "pk").first()
    if module:
        return module, False

    existing_slugs = set(Module.objects.filter(course=course).values_list("slug", flat=True))
    base_slug = "course-topics"
    slug = base_slug
    suffix = 2
    while slug in existing_slugs:
        slug = f"{base_slug}-{suffix}"
        suffix += 1
    module = Module.objects.create(
        course=course,
        title="Course Topics",
        slug=slug,
        display_order=(Module.objects.filter(course=course).aggregate(value=Max("display_order"))["value"] or 0) + 1,
        is_published=False,
    )
    return module, True


def course_deletion_summary(course):
    topics = Topic.objects.filter(module__course=course)
    assessments = Assessment.objects.filter(topic__module__course=course)
    programs = InternshipProgram.objects.filter(course=course)
    internship_enrollments = InternshipEnrollment.objects.filter(program__course=course)
    mini_project_count = MiniProject.objects.filter(course=course).count()
    counts = {
        "modules": course.modules.count(),
        "topics": topics.count(),
        "assessments": assessments.count(),
        "resources": (
            ContentBlock.objects.filter(topic__module__course=course).count()
            + CodeExample.objects.filter(topic__module__course=course).count()
            + InterviewQuestion.objects.filter(topic__module__course=course).count()
            + PracticeExercise.objects.filter(topic__module__course=course).count()
            + StudyMaterial.objects.filter(topic__module__course=course).count()
            + MiniProject.objects.filter(course=course).count()
        ),
        "mini_projects": mini_project_count,
        "enrollments": Enrollment.objects.filter(course=course).count(),
        "internship_programs": programs.count(),
        "internship_enrollments": internship_enrollments.count(),
        "payments": InternshipPayment.objects.filter(enrollment__program__course=course).count(),
        "certificates": InternshipCertificate.objects.filter(
            enrollment__program__course=course
        ).count(),
        "topic_progress": TopicProgress.objects.filter(topic__module__course=course).count(),
        "bookmarks": Bookmark.objects.filter(topic__module__course=course).count(),
        "assessment_attempts": AssessmentAttempt.objects.filter(
            assessment__topic__module__course=course
        ).count(),
        "guest_assessment_attempts": GuestAssessmentAttempt.objects.filter(
            assessment__topic__module__course=course
        ).count(),
    }
    blockers = []
    if counts["enrollments"]:
        blockers.append("Student course enrollments are linked to this course.")
    if counts["topic_progress"] or counts["bookmarks"]:
        blockers.append("Student progress or bookmarks are linked to this course.")
    if counts["assessment_attempts"] or counts["guest_assessment_attempts"]:
        blockers.append("Assessment attempt history is linked to this course.")
    if counts["internship_programs"]:
        blockers.append("An internship program is linked to this course.")
    if counts["internship_enrollments"]:
        blockers.append("Internship enrollments are linked to this course.")
    if counts["payments"]:
        blockers.append("Payment records are linked to this course's internship program.")
    if counts["certificates"]:
        blockers.append("Certificates are linked to this course's internship program.")
    if counts["mini_projects"]:
        blockers.append("Mini projects are linked to this course.")
    return {
        "course_id": course.pk,
        "title": course.title,
        "status": course.status,
        "ever_published": course_was_published(course),
        "counts": counts,
        "blocking_reasons": blockers,
        "can_delete": not blockers,
        "archive_allowed": course.status != Course.Status.ARCHIVED,
    }


def validation_detail(error):
    if isinstance(error, DjangoValidationError):
        return error.message_dict if hasattr(error, "message_dict") else error.messages
    return str(error)


def unique_copy_slug(model, base_slug, parent=None, parent_field="course"):
    candidate = f"{base_slug}-copy"
    suffix = 2
    while model.objects.filter(slug=candidate, **({parent_field: parent} if parent else {})).exists():
        candidate = f"{base_slug}-copy-{suffix}"
        suffix += 1
    return candidate


MAX_IMPORT_BYTES = 50 * 1024 * 1024
MAX_IMPORT_TOPICS = 150
MAX_IMPORT_RESOURCES = 5000
MINI_PROJECT_JSON_FIELDS = (
    "title",
    "slug",
    "description",
    "overview",
    "problem_statement",
    "requirements",
    "technologies",
    "skills_required",
    "learning_objectives",
    "instructions",
    "source_code",
    "expected_result",
    "screenshots",
    "attachments",
    "sample_solution",
    "additional_challenges",
    "difficulty",
    "estimated_duration",
    "display_order",
)


def mini_project_json_data(project):
    return {field: getattr(project, field) for field in MINI_PROJECT_JSON_FIELDS}


def copy_mini_project(project, course, topic=None):
    fields = {
        field: getattr(project, field)
        for field in MINI_PROJECT_JSON_FIELDS
        if field not in {"slug", "display_order"}
    }
    return MiniProject.objects.create(
        course=course,
        topic=topic,
        slug=unique_copy_slug(MiniProject, project.slug, course),
        display_order=project.display_order,
        is_published=False,
        thumbnail=project.thumbnail,
        starter_file=project.starter_file,
        **fields,
    )


def import_payload_summary(payload):
    errors = []
    warnings = []
    counts = {
        "modules": 0,
        "topics": 0,
        "blocks": 0,
        "examples": 0,
        "interviews": 0,
        "exercises": 0,
        "materials": 0,
        "projects": 0,
        "assessments": 0,
        "questions": 0,
    }
    if not isinstance(payload, dict):
        return counts, ["The upload must contain a JSON object."], warnings
    course_data = payload.get("course")
    modules = payload.get("modules")
    if not isinstance(course_data, dict):
        errors.append("The course object is required.")
    if not isinstance(modules, list):
        errors.append("The modules field must be a list.")
        return counts, errors, warnings
    required_course = ("title", "slug", "category", "short_description")
    if isinstance(course_data, dict):
        for field in required_course:
            if not str(course_data.get(field, "")).strip():
                errors.append(f"Course '{field}' is required.")
        if Course.objects.filter(slug=course_data.get("slug")).exists():
            errors.append(f"Course slug '{course_data.get('slug')}' already exists.")
        if not Category.objects.filter(slug=course_data.get("category")).exists():
            errors.append(f"Category slug '{course_data.get('category')}' does not exist.")
    seen_module_slugs = set()
    seen_topic_slugs = set()
    seen_project_slugs = set()
    for module_index, module_data in enumerate(modules):
        if not isinstance(module_data, dict):
            errors.append(f"Module {module_index + 1} must be an object.")
            continue
        counts["modules"] += 1
        module_slug = module_data.get("slug") or slugify(module_data.get("title", ""))
        if not module_slug or module_slug in seen_module_slugs:
            errors.append(f"Module {module_index + 1} has a missing or duplicate slug.")
        seen_module_slugs.add(module_slug)
        topics = module_data.get("topics", [])
        if not isinstance(topics, list):
            errors.append(f"Module '{module_data.get('title', module_index + 1)}' topics must be a list.")
            continue
        for topic_index, topic_data in enumerate(topics):
            if not isinstance(topic_data, dict):
                errors.append(f"Topic {topic_index + 1} in module {module_index + 1} must be an object.")
                continue
            counts["topics"] += 1
            topic_slug = topic_data.get("slug") or slugify(topic_data.get("title", ""))
            key = (module_slug, topic_slug)
            if not topic_slug or key in seen_topic_slugs:
                errors.append(f"Topic {topic_index + 1} in module {module_index + 1} has a missing or duplicate slug.")
            seen_topic_slugs.add(key)
            counts["blocks"] += len(topic_data.get("content_blocks", []))
            counts["examples"] += len(topic_data.get("code_examples", []))
            counts["interviews"] += len(topic_data.get("interview_questions", []))
            counts["exercises"] += len(topic_data.get("practice_exercises", []))
            counts["materials"] += len(topic_data.get("study_materials", []))
            project_entries = topic_data.get("projects", [])
            if not isinstance(project_entries, list):
                errors.append(f"Topic '{topic_data.get('title', topic_index + 1)}' projects must be a list.")
                project_entries = []
            for project_index, project_data in enumerate(project_entries):
                counts["projects"] += 1
                if not isinstance(project_data, dict):
                    errors.append(f"Project {project_index + 1} in topic '{topic_data.get('title', topic_index + 1)}' must be an object.")
                    continue
                project_slug = project_data.get("slug") or slugify(project_data.get("title", ""))
                if not project_data.get("title") or not project_slug or project_slug in seen_project_slugs:
                    errors.append(f"Project {project_index + 1} in topic '{topic_data.get('title', topic_index + 1)}' has a missing title or duplicate slug.")
                seen_project_slugs.add(project_slug)
            for assessment in topic_data.get("assessments", []):
                counts["assessments"] += 1
                counts["questions"] += len(assessment.get("questions", []))
    course_projects = payload.get("mini_projects", [])
    if not isinstance(course_projects, list):
        errors.append("The mini_projects field must be a list.")
        course_projects = []
    for project_index, project_data in enumerate(course_projects):
        counts["projects"] += 1
        if not isinstance(project_data, dict):
            errors.append(f"Course mini project {project_index + 1} must be an object.")
            continue
        project_slug = project_data.get("slug") or slugify(project_data.get("title", ""))
        if not project_data.get("title") or not project_slug or project_slug in seen_project_slugs:
            errors.append(f"Course mini project {project_index + 1} has a missing title or duplicate slug.")
        seen_project_slugs.add(project_slug)
    if counts["topics"] > MAX_IMPORT_TOPICS:
        errors.append(f"Imports are limited to {MAX_IMPORT_TOPICS} topics.")
    resource_total = sum(value for key, value in counts.items() if key not in {"modules", "topics"})
    if resource_total > MAX_IMPORT_RESOURCES:
        errors.append(f"Imports are limited to {MAX_IMPORT_RESOURCES} resources.")
    if counts["topics"] > 100:
        warnings.append("Large imports are processed synchronously; keep this tab open until completion.")
    return counts, errors, warnings


def import_topic_resources(topic, course, topic_data, user, counts):
    def draft_fields(item):
        if not isinstance(item, dict):
            raise TypeError("Each imported resource must be a JSON object.")
        return {
            key: value
            for key, value in item.items()
            if key not in {"id", "ever_published", "is_published", "created_by"}
        }

    for block_data in topic_data.get("content_blocks", []):
        block = ContentBlock.objects.create(
            topic=topic,
            created_by=user,
            **{
                key: value
                for key, value in block_data.items()
                if key in {
                    "block_type", "heading", "body", "programming_language", "source_code",
                    "expected_output", "image_alt_text", "structured_data", "display_order",
                }
            },
        )
        block.full_clean()
        counts["blocks"] += 1
    for item in topic_data.get("code_examples", []):
        example = CodeExample.objects.create(topic=topic, **draft_fields(item))
        example.full_clean()
        counts["examples"] += 1
    for item in topic_data.get("interview_questions", []):
        interview = InterviewQuestion.objects.create(topic=topic, created_by=user, **draft_fields(item))
        interview.full_clean()
        counts["interviews"] += 1
    for item in topic_data.get("practice_exercises", []):
        exercise = PracticeExercise.objects.create(topic=topic, **draft_fields(item))
        exercise.full_clean()
        counts["exercises"] += 1
    for item in topic_data.get("study_materials", []):
        material = StudyMaterial.objects.create(topic=topic, **draft_fields(item))
        material.full_clean()
        counts["materials"] += 1
    for item in topic_data.get("projects", []):
        import_mini_project(course, item, topic)
        counts["projects"] += 1
    for assessment_data in topic_data.get("assessments", []):
        assessment = Assessment.objects.create(
            topic=topic,
            title=assessment_data["title"],
            description=assessment_data.get("description", ""),
            passing_percentage=assessment_data.get("passing_percentage", 80),
            time_limit_minutes=assessment_data.get("time_limit_minutes"),
            max_attempts=assessment_data.get("max_attempts"),
            is_required=assessment_data.get("is_required", True),
            shuffle_questions=assessment_data.get("shuffle_questions", False),
            shuffle_options=assessment_data.get("shuffle_options", False),
            display_order=assessment_data.get("display_order", 0),
        )
        counts["assessments"] += 1
        for question_data in assessment_data.get("questions", []):
            options = question_data.get("options", [])
            if len(options) != 4 or sum(bool(option.get("is_correct")) for option in options) != 1:
                raise DjangoValidationError({"questions": "Each question requires four options and exactly one correct answer."})
            question = MCQQuestion.objects.create(
                assessment=assessment,
                question_text=question_data["question_text"],
                question_type=question_data.get("question_type", "SINGLE_CORRECT"),
                difficulty=question_data.get("difficulty", "BEGINNER"),
                programming_language=question_data.get("programming_language", ""),
                code_snippet=question_data.get("code_snippet", ""),
                explanation=question_data.get("explanation", ""),
                marks=question_data.get("marks", 1),
                display_order=question_data.get("display_order", 0),
                is_active=question_data.get("is_active", True),
            )
            counts["questions"] += 1
            option_objects = [MCQOption(question=question, **option) for option in options]
            for option in option_objects:
                option.full_clean()
            MCQOption.objects.bulk_create(option_objects)
            question.full_clean()
        assessment.full_clean()


def import_mini_project(course, item, topic=None):
    if not isinstance(item, dict):
        raise TypeError("Each imported mini project must be a JSON object.")
    project_data = {
        field: item[field]
        for field in MINI_PROJECT_JSON_FIELDS
        if field in item and field not in {"slug", "display_order"}
    }
    slug = item.get("slug") or slugify(item.get("title", ""))
    if not slug:
        raise DjangoValidationError({"title": "A project title is required to generate a slug."})
    project = MiniProject.objects.create(
        course=course,
        topic=topic,
        slug=slug,
        display_order=item.get("display_order", 0),
        **project_data,
    )
    project.full_clean()
    return project


def import_module_tree(course, module_data, user, counts):
    module = Module.objects.create(
        course=course,
        title=module_data["title"],
        slug=module_data.get("slug") or slugify(module_data["title"]),
        description=module_data.get("description", ""),
        display_order=module_data.get("display_order", 0),
    )
    counts["modules"] += 1
    for topic_data in module_data.get("topics", []):
        topic = Topic.objects.create(
            module=module,
            title=topic_data["title"],
            slug=topic_data.get("slug") or slugify(topic_data["title"]),
            introduction=topic_data.get("introduction", ""),
            learning_objectives=topic_data.get("learning_objectives", ""),
            estimated_read_time_minutes=topic_data.get("estimated_read_time_minutes", 0),
            display_order=topic_data.get("display_order", 0),
            requires_assessment=topic_data.get("requires_assessment", True),
        )
        counts["topics"] += 1
        import_topic_resources(topic, course, topic_data, user, counts)
    normalize_course_topic_orders(course)
    return module


class AdminModelMixin:
    permission_classes = [IsAuthenticated, IsContentManager]
    parser_classes = [JSONParser, MultiPartParser]

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        archive_result = self.perform_destroy(instance)
        if archive_result:
            return Response(archive_result, status=status.HTTP_200_OK)
        return Response(status=status.HTTP_204_NO_CONTENT)

    @staticmethod
    def _course_from_related_values(values):
        course = values.get("course")
        if isinstance(course, Course):
            return course
        module = values.get("module")
        if isinstance(module, Module):
            return module.course
        topic = values.get("topic")
        if isinstance(topic, Topic):
            return topic.module.course
        assessment = values.get("assessment")
        if isinstance(assessment, Assessment):
            return assessment.topic.module.course
        question = values.get("question")
        if isinstance(question, MCQQuestion):
            return question.assessment.topic.module.course
        return None

    @classmethod
    def _course_for_instance(cls, instance):
        if isinstance(instance, Course):
            return instance
        return cls._course_from_related_values({
            "course": getattr(instance, "course", None),
            "module": getattr(instance, "module", None),
            "topic": getattr(instance, "topic", None),
            "assessment": getattr(instance, "assessment", None),
            "question": getattr(instance, "question", None),
        })

    def perform_create(self, serializer):
        course = self._course_from_related_values(serializer.validated_data)
        if course and course.status == Course.Status.ARCHIVED:
            raise DjangoValidationError({"detail": "Restore the archived course before adding curriculum."})
        save_kwargs = {"is_published": False} if "is_published" in serializer.fields else {}
        instance = serializer.save(**save_kwargs)
        audit(self.request, AdminAuditLog.Action.CREATE, instance.__class__.__name__, instance.pk)

    @transaction.atomic
    def perform_update(self, serializer):
        instance = serializer.instance
        course = self._course_for_instance(instance)
        if course and course.status == Course.Status.ARCHIVED:
            raise DjangoValidationError({"detail": "Restore the archived course before editing its curriculum."})
        for field in ("course", "module", "topic", "assessment", "question"):
            if field in serializer.validated_data and hasattr(instance, f"{field}_id"):
                new_parent = serializer.validated_data[field]
                if isinstance(instance, MiniProject) and field == "topic":
                    new_course_id = new_parent.module.course_id if new_parent else instance.course_id
                    if new_course_id == instance.course_id:
                        continue
                if getattr(instance, f"{field}_id") != getattr(new_parent, "pk", new_parent):
                    raise DjangoValidationError({"detail": "Curriculum resources cannot be moved between courses or topics."})
        if serializer.validated_data.get("is_published") is True and not getattr(instance, "is_published", False):
            raise DjangoValidationError({"detail": "New curriculum remains draft until the course is validated and published."})
        instance = serializer.save()
        audit(
            self.request,
            AdminAuditLog.Action.UPDATE,
            instance.__class__.__name__,
            instance.pk,
            {"fields": sorted(serializer.validated_data)},
        )

    @transaction.atomic
    def perform_destroy(self, instance):
        course = self._course_for_instance(instance)
        if course and not isinstance(instance, Course) and course.status == Course.Status.ARCHIVED:
            raise DjangoValidationError({"detail": "Restore the archived course before deleting its curriculum."})
        if instance.__class__.__name__ == "Category" and instance.courses.exists():
            raise DjangoValidationError({"detail": "Categories containing courses cannot be deleted."})

        topics = Topic.objects.none()
        if isinstance(instance, Module):
            topics = Topic.objects.filter(module=instance)
        elif isinstance(instance, Topic):
            topics = Topic.objects.filter(pk=instance.pk)
        if topics.exists() and has_learner_history(topics):
            instance.is_published = False
            instance.save(update_fields=["is_published", "updated_at"])
            if isinstance(instance, Module):
                topics.update(is_published=False)
            audit(
                self.request,
                AdminAuditLog.Action.ARCHIVE,
                instance.__class__.__name__,
                instance.pk,
                {"soft_deleted": True, "reason": "learner_history"},
            )
            if isinstance(instance, Topic):
                normalize_course_topic_orders(course, lock=True)
            return {
                "archived": True,
                "detail": "Hidden from learners and archived to preserve learner history.",
            }

        if isinstance(instance, Assessment):
            if (
                AssessmentAttempt.objects.filter(assessment=instance).exists()
                or GuestAssessmentAttempt.objects.filter(assessment=instance).exists()
            ):
                instance.is_published = False
                instance.save(update_fields=["is_published", "updated_at"])
                audit(
                    self.request,
                    AdminAuditLog.Action.ARCHIVE,
                    "Assessment",
                    instance.pk,
                    {"soft_deleted": True, "reason": "assessment_attempts"},
                )
                return {
                    "archived": True,
                    "detail": "Hidden from learners and archived to preserve assessment attempts.",
                }

        order_parent_fields = {
            Module: "course_id",
            Topic: "module_id",
            ContentBlock: "topic_id",
            CodeExample: "topic_id",
            InterviewQuestion: "topic_id",
            PracticeExercise: "topic_id",
            StudyMaterial: "topic_id",
            Assessment: "topic_id",
            MiniProject: "course_id",
            MCQQuestion: "assessment_id",
            MCQOption: "question_id",
        }
        parent_field = order_parent_fields.get(instance.__class__)
        parent_id = getattr(instance, parent_field) if parent_field else None
        with transaction.atomic():
            audit(self.request, AdminAuditLog.Action.DELETE, instance.__class__.__name__, instance.pk)
            try:
                instance.delete()
            except ProtectedError as error:
                raise DjangoValidationError({
                    "detail": "This record is a prerequisite for a mini project and cannot be deleted."
                }) from error
            if isinstance(instance, Topic):
                normalize_course_topic_orders(course, lock=True)
            elif isinstance(instance, Module) and course:
                normalize_course_topic_orders(course, lock=True)
            elif parent_field:
                normalize_sibling_orders(instance, parent_field, parent_id)


class AdminCategoryListCreate(AdminModelMixin, generics.ListCreateAPIView):
    queryset = Category.objects.all().annotate(course_count=Count("courses")).order_by(
        "display_order", "id"
    )
    serializer_class = AdminCategorySerializer


class AdminCategoryDetail(AdminModelMixin, generics.RetrieveUpdateDestroyAPIView):
    queryset = Category.objects.all()
    serializer_class = AdminCategorySerializer


class AdminCourseListCreate(AdminModelMixin, generics.ListCreateAPIView):
    queryset = Course.objects.select_related("category").annotate(
        topic_count=Count("modules__topics", distinct=True),
        ever_published=Exists(course_publication_audit()),
    ).order_by("display_order", "id")
    serializer_class = AdminCourseSerializer

    def perform_create(self, serializer):
        instance = serializer.save(created_by=self.request.user)
        audit(self.request, AdminAuditLog.Action.CREATE, "Course", instance.pk)


class AdminCourseDetail(AdminModelMixin, generics.RetrieveUpdateDestroyAPIView):
    queryset = Course.objects.select_related("category").annotate(
        ever_published=Exists(course_publication_audit()),
    )
    serializer_class = AdminCourseSerializer

    def get_permissions(self):
        if self.request.method == "DELETE":
            return [IsAuthenticated(), IsAdministrator()]
        return super().get_permissions()

    @transaction.atomic
    def perform_destroy(self, instance):
        course = Course.objects.select_for_update().get(pk=instance.pk)
        list(Module.objects.select_for_update().filter(course=course).values_list("pk", flat=True))
        list(Topic.objects.select_for_update().filter(module__course=course).values_list("pk", flat=True))
        list(Assessment.objects.select_for_update().filter(topic__module__course=course).values_list("pk", flat=True))
        summary = course_deletion_summary(course)
        if summary["blocking_reasons"]:
            raise ApiValidationError({
                "detail": "This course cannot be permanently deleted. Archive it instead.",
                "blocking_reasons": summary["blocking_reasons"],
                "archive_allowed": summary["archive_allowed"],
            })
        confirmation = self.request.data.get("confirmation", "")
        if not isinstance(confirmation, str) or confirmation.strip() != course.title.strip():
            raise ApiValidationError({
                "confirmation": "Enter the exact course title to permanently delete it."
            })
        audit(
            self.request,
            AdminAuditLog.Action.DELETE,
            "Course",
            course.pk,
            {"title": course.title, "status": course.status, "counts": summary["counts"]},
        )
        try:
            course.delete()
        except ProtectedError as error:
            raise ApiValidationError({
                "detail": "A protected record is linked to this course. Archive it instead."
            }) from error
        except IntegrityError as error:
            raise ApiValidationError({
                "detail": "The course could not be deleted because linked records changed. Archive it instead."
            }) from error


class AdminCourseDeletePreviewView(APIView):
    permission_classes = [IsAuthenticated, IsAdministrator]

    def get(self, request, course_id):
        course = Course.objects.get(pk=course_id)
        return Response(course_deletion_summary(course))


class AdminModuleListCreate(AdminModelMixin, generics.ListCreateAPIView):
    queryset = Module.objects.select_related("course")
    serializer_class = AdminModuleSerializer

    def get_queryset(self):
        queryset = exclude_soft_deleted(super().get_queryset(), Module)
        course = self.request.query_params.get("course")
        return queryset.filter(course_id=course) if course else queryset


class AdminBulkModuleCreateView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    @transaction.atomic
    def post(self, request, course_id):
        course = Course.objects.select_for_update().filter(pk=course_id).first()
        if course is None:
            return Response({"detail": "Course not found."}, status=status.HTTP_404_NOT_FOUND)
        if course.status == Course.Status.ARCHIVED:
            return Response(
                {"detail": "Restore the archived course before adding modules."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        titles = request.data.get("titles")
        if not isinstance(titles, list) or not titles or len(titles) > 50:
            return Response(
                {"titles": "Provide between 1 and 50 module names."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        clean_titles = []
        errors = []
        seen_slugs = set()
        existing_slugs = set(
            Module.objects.filter(course=course).values_list("slug", flat=True)
        )
        for index, value in enumerate(titles, start=1):
            if not isinstance(value, str) or not value.strip() or len(value.strip()) > 200:
                errors.append(f"Module {index} must have a title from 1 to 200 characters.")
                continue
            title = value.strip()
            slug = slugify(title)
            if not slug:
                errors.append(f"Module {index} title must contain letters or numbers.")
            elif slug in existing_slugs or slug in seen_slugs:
                errors.append(f"Module '{title}' duplicates an existing or submitted module.")
            seen_slugs.add(slug)
            clean_titles.append((title, slug))
        if errors:
            return Response(
                {"detail": errors, "code": "MODULE_CONFLICT"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        display_order = Module.objects.filter(course=course).order_by("-display_order").values_list(
            "display_order", flat=True
        ).first() or 0
        modules = []
        for offset, (title, slug) in enumerate(clean_titles, start=1):
            module = Module.objects.create(
                course=course,
                title=title,
                slug=slug,
                display_order=display_order + offset,
                is_published=False,
            )
            audit(request, AdminAuditLog.Action.CREATE, "Module", module.pk, {"source": "bulk"})
            modules.append(module)

        return Response(
            {
                "count": len(modules),
                "modules": AdminModuleSerializer(
                    modules,
                    many=True,
                    context={"request": request},
                ).data,
            },
            status=status.HTTP_201_CREATED,
        )


def normalize_bulk_topic_title(value):
    title = value.strip()
    title = re.sub(r"^\d+[.)]\s+", "", title, count=1)
    return re.sub(r"\s+", " ", title).strip()


def classify_bulk_topic_titles(course, titles):
    existing_topics = Topic.objects.filter(module__course=course).values(
        "id", "title", "slug"
    )
    existing_by_title = {}
    existing_by_slug = {}
    for topic in existing_topics:
        title_key = " ".join(topic["title"].split()).casefold()
        existing_by_title.setdefault(title_key, topic)
        existing_by_slug.setdefault(topic["slug"], topic)

    seen_titles = set()
    seen_slugs = set()
    entries = []
    for index, value in enumerate(titles, start=1):
        if not isinstance(value, str):
            entries.append({
                "line": index,
                "input": value,
                "title": "",
                "slug": "",
                "status": "invalid",
                "reason": "Topic name must be text.",
            })
            continue

        title = normalize_bulk_topic_title(value)
        slug = slugify(title)
        title_key = " ".join(title.split()).casefold()
        reason = ""
        if not title:
            reason = "Topic name cannot be empty."
        elif len(title) > 200:
            reason = "Topic name must be 200 characters or fewer."
        elif not slug:
            reason = "Topic name must contain letters or numbers."

        if reason:
            entries.append({
                "line": index,
                "input": value,
                "title": title,
                "slug": slug,
                "status": "invalid",
                "reason": reason,
            })
            continue

        if title_key in seen_titles or slug in seen_slugs:
            entry_status = "repeated"
            existing_topic = None
        else:
            existing_topic = existing_by_title.get(title_key) or existing_by_slug.get(slug)
            entry_status = "existing" if existing_topic else "new"

        seen_titles.add(title_key)
        seen_slugs.add(slug)
        entries.append({
            "line": index,
            "input": value,
            "title": title,
            "slug": slug,
            "status": entry_status,
            "reason": "",
            "existing_topic": existing_topic,
        })

    counts = {
        category: sum(entry["status"] == category for entry in entries)
        for category in ("new", "existing", "repeated", "invalid")
    }
    return entries, counts


class AdminBulkTopicPreviewView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    @transaction.atomic
    def post(self, request, course_id, module_id=None):
        course = Course.objects.select_for_update().filter(pk=course_id).first()
        if course is None:
            return Response({"detail": "Course not found."}, status=status.HTTP_404_NOT_FOUND)
        if course.status == Course.Status.ARCHIVED:
            return Response(
                {"detail": "Restore the archived course before adding topics."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        titles = request.data.get("titles")
        if not isinstance(titles, list) or not titles or len(titles) > 50:
            return Response(
                {"titles": "Provide between 1 and 50 topic names."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if module_id is not None and not Module.objects.select_for_update().filter(
            pk=module_id,
            course=course,
        ).exists():
            return Response(
                {"detail": "Module not found in this course."},
                status=status.HTTP_404_NOT_FOUND,
            )

        entries, counts = classify_bulk_topic_titles(course, titles)
        return Response({"entries": entries, "counts": counts})


class AdminBulkTopicCreateView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    @transaction.atomic
    def post(self, request, course_id, module_id=None):
        course = Course.objects.select_for_update().filter(pk=course_id).first()
        if course is None:
            return Response({"detail": "Course not found."}, status=status.HTTP_404_NOT_FOUND)
        if course.status == Course.Status.ARCHIVED:
            return Response(
                {"detail": "Restore the archived course before adding topics."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        titles = request.data.get("titles")
        if not isinstance(titles, list) or not titles or len(titles) > 50:
            return Response(
                {"titles": "Provide between 1 and 50 topic names."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if module_id is not None:
            module = Module.objects.select_for_update().filter(
                pk=module_id,
                course=course,
            ).first()
            if module is None:
                return Response({"detail": "Module not found in this course."}, status=status.HTTP_404_NOT_FOUND)
            module_created = False

        entries, counts = classify_bulk_topic_titles(course, titles)
        new_entries = [entry for entry in entries if entry["status"] == "new"]
        skipped_count = counts["existing"] + counts["repeated"]
        failed_count = counts["invalid"]
        if not new_entries:
            return Response({
                "count": 0,
                "created_count": 0,
                "skipped_count": skipped_count,
                "failed_count": failed_count,
                "counts": counts,
                "entries": entries,
                "topics": [],
            })

        if module_id is None:
            module, module_created = get_or_create_internal_topic_module(course)
        if module_created:
            audit(
                request,
                AdminAuditLog.Action.CREATE,
                "Module",
                module.pk,
                {"source": "internal_topic_container"},
            )

        existing_topics = normalize_course_topic_orders(course, lock=True)
        display_order = (
            Topic.objects.filter(module=module).aggregate(value=Max("display_order"))["value"] or 0
        )
        topics = []
        for offset, entry in enumerate(new_entries, start=1):
            topic = Topic.objects.create(
                module=module,
                title=entry["title"],
                slug=entry["slug"],
                display_order=display_order + offset,
                course_display_order=len(existing_topics) + offset,
                is_published=False,
            )
            audit(request, AdminAuditLog.Action.CREATE, "Topic", topic.pk, {"source": "bulk"})
            topics.append(topic)

        return Response(
            {
                "count": len(topics),
                "created_count": len(topics),
                "skipped_count": skipped_count,
                "failed_count": failed_count,
                "counts": counts,
                "entries": entries,
                "topics": AdminTopicSerializer(
                    topics,
                    many=True,
                    context={"request": request},
                ).data,
            },
            status=status.HTTP_201_CREATED,
        )


class AdminCourseTopicsListCreate(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    def get(self, request, course_id):
        course = Course.objects.filter(pk=course_id).first()
        if course is None:
            return Response({"detail": "Course not found."}, status=status.HTTP_404_NOT_FOUND)
        queryset = AdminTopicListCreate.queryset.filter(module__course=course)
        queryset = exclude_soft_deleted(queryset, Topic).order_by(
            "course_display_order",
            "module__display_order",
            "module_id",
            "display_order",
            "pk",
        )
        return Response(AdminTopicSerializer(queryset, many=True, context={"request": request}).data)

    @transaction.atomic
    def post(self, request, course_id):
        course = Course.objects.select_for_update().filter(pk=course_id).first()
        if course is None:
            return Response({"detail": "Course not found."}, status=status.HTTP_404_NOT_FOUND)
        if course.status == Course.Status.ARCHIVED:
            return Response(
                {"detail": "Restore the archived course before adding topics."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        module, module_created = get_or_create_internal_topic_module(course)
        topic_data = request.data.copy()
        topic_data["module"] = module.pk
        serializer = AdminTopicSerializer(data=topic_data, context={"request": request})
        if not serializer.is_valid():
            transaction.set_rollback(True)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        slug = serializer.validated_data["slug"]
        if Topic.objects.filter(module__course=course, slug=slug).exists():
            transaction.set_rollback(True)
            return Response(
                {"slug": "A topic with this title already exists in this course."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        existing_topics = normalize_course_topic_orders(course, lock=True)
        if module_created:
            audit(
                request,
                AdminAuditLog.Action.CREATE,
                "Module",
                module.pk,
                {"source": "internal_topic_container"},
            )
        display_order = (
            Topic.objects.filter(module=module).aggregate(value=Max("display_order"))["value"] or 0
        ) + 1
        topic = serializer.save(
            module=module,
            display_order=display_order,
            course_display_order=len(existing_topics) + 1,
            is_published=False,
        )
        audit(request, AdminAuditLog.Action.CREATE, "Topic", topic.pk)
        return Response(
            AdminTopicSerializer(topic, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class AdminModuleDetail(AdminModelMixin, generics.RetrieveUpdateDestroyAPIView):
    queryset = Module.objects.select_related("course")
    serializer_class = AdminModuleSerializer

    def get_queryset(self):
        return exclude_soft_deleted(super().get_queryset(), Module)


class AdminTopicListCreate(AdminModelMixin, generics.ListCreateAPIView):
    queryset = Topic.objects.select_related("module__course").annotate(
        has_content=(
            Exists(ContentBlock.objects.filter(topic=OuterRef("pk")))
            | Exists(CodeExample.objects.filter(topic=OuterRef("pk")))
            | Exists(InterviewQuestion.objects.filter(topic=OuterRef("pk")))
            | Exists(PracticeExercise.objects.filter(topic=OuterRef("pk")))
            | Exists(StudyMaterial.objects.filter(topic=OuterRef("pk")))
            | Exists(Assessment.objects.filter(topic=OuterRef("pk")))
        )
    )
    serializer_class = AdminTopicSerializer

    def get_queryset(self):
        queryset = exclude_soft_deleted(super().get_queryset(), Topic)
        module = self.request.query_params.get("module")
        course = self.request.query_params.get("course")
        if module:
            return queryset.filter(module_id=module)
        if course:
            return queryset.filter(module__course_id=course).order_by(
                "course_display_order",
                "module__display_order",
                "module_id",
                "display_order",
                "pk",
            )
        return queryset


class AdminTopicDetail(AdminModelMixin, generics.RetrieveUpdateDestroyAPIView):
    queryset = Topic.objects.select_related("module__course")
    serializer_class = AdminTopicSerializer

    def get_queryset(self):
        return exclude_soft_deleted(super().get_queryset(), Topic)


class AdminResourceListCreate(AdminModelMixin, generics.ListCreateAPIView):
    model = None
    serializer_class = None

    def get_queryset(self):
        queryset = exclude_soft_deleted(self.model.objects.all(), self.model)
        topic = self.request.query_params.get("topic")
        return queryset.filter(topic_id=topic) if topic else queryset


class AdminResourceDetail(AdminModelMixin, generics.RetrieveUpdateDestroyAPIView):
    model = None
    serializer_class = None

    def get_queryset(self):
        return exclude_soft_deleted(self.model.objects.all(), self.model)


class AdminContentBlockListCreate(AdminResourceListCreate):
    model = ContentBlock
    serializer_class = AdminContentBlockSerializer


class AdminContentBlockDetail(AdminResourceDetail):
    model = ContentBlock
    serializer_class = AdminContentBlockSerializer


class AdminCodeExampleListCreate(AdminResourceListCreate):
    model = CodeExample
    serializer_class = AdminCodeExampleSerializer


class AdminCodeExampleDetail(AdminResourceDetail):
    model = CodeExample
    serializer_class = AdminCodeExampleSerializer


class AdminInterviewQuestionListCreate(AdminResourceListCreate):
    model = InterviewQuestion
    serializer_class = AdminInterviewQuestionSerializer


class AdminInterviewQuestionDetail(AdminResourceDetail):
    model = InterviewQuestion
    serializer_class = AdminInterviewQuestionSerializer


class AdminPracticeExerciseListCreate(AdminResourceListCreate):
    model = PracticeExercise
    serializer_class = AdminPracticeExerciseSerializer


class AdminPracticeExerciseDetail(AdminResourceDetail):
    model = PracticeExercise
    serializer_class = AdminPracticeExerciseSerializer


class AdminStudyMaterialListCreate(AdminResourceListCreate):
    model = StudyMaterial
    serializer_class = AdminStudyMaterialSerializer


class AdminStudyMaterialDetail(AdminResourceDetail):
    model = StudyMaterial
    serializer_class = AdminStudyMaterialSerializer


class AdminAssessmentListCreate(AdminResourceListCreate):
    model = Assessment
    serializer_class = AdminAssessmentSerializer


class AdminAssessmentDetail(AdminResourceDetail):
    model = Assessment
    serializer_class = AdminAssessmentSerializer


class AdminAssessmentDuplicateView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    @transaction.atomic
    def post(self, request, assessment_id):
        source = Assessment.objects.select_related("topic").prefetch_related("questions__options").get(pk=assessment_id)
        if source.topic.module.course.status != Course.Status.DRAFT:
            return Response({"detail": "Unpublish the course before revising an assessment."}, status=status.HTTP_400_BAD_REQUEST)
        assessment = Assessment.objects.create(
            topic=source.topic,
            title=f"{source.title} (Copy)",
            description=source.description,
            passing_percentage=source.passing_percentage,
            time_limit_minutes=source.time_limit_minutes,
            max_attempts=source.max_attempts,
            is_required=False,
            shuffle_questions=source.shuffle_questions,
            shuffle_options=source.shuffle_options,
            display_order=source.display_order,
            is_published=False,
        )
        for question in source.questions.all():
            copied_question = MCQQuestion.objects.create(
                assessment=assessment,
                question_text=question.question_text,
                question_type=question.question_type,
                difficulty=question.difficulty,
                programming_language=question.programming_language,
                code_snippet=question.code_snippet,
                explanation=question.explanation,
                marks=question.marks,
                display_order=question.display_order,
                is_active=question.is_active,
            )
            MCQOption.objects.bulk_create([
                MCQOption(
                    question=copied_question,
                    option_text=option.option_text,
                    is_correct=option.is_correct,
                    display_order=option.display_order,
                )
                for option in question.options.all()
            ])
        audit(request, AdminAuditLog.Action.DUPLICATE, "Assessment", assessment.pk, {"source": source.pk})
        return Response(AdminAssessmentSerializer(assessment, context={"request": request}).data, status=status.HTTP_201_CREATED)


class AdminMCQQuestionListCreate(AdminModelMixin, generics.ListCreateAPIView):
    serializer_class = AdminMCQQuestionSerializer

    def get_queryset(self):
        queryset = exclude_soft_deleted(
            MCQQuestion.objects.prefetch_related("options"),
            MCQQuestion,
        )
        assessment = self.request.query_params.get("assessment")
        return queryset.filter(assessment_id=assessment) if assessment else queryset


class AdminMCQQuestionDetail(AdminModelMixin, generics.RetrieveUpdateDestroyAPIView):
    queryset = MCQQuestion.objects.prefetch_related("options")
    serializer_class = AdminMCQQuestionSerializer

    def get_queryset(self):
        return exclude_soft_deleted(super().get_queryset(), MCQQuestion)


class AdminMiniProjectListCreate(AdminResourceListCreate):
    model = MiniProject
    serializer_class = AdminMiniProjectSerializer

    def get_queryset(self):
        queryset = exclude_soft_deleted(
            self.model.objects.select_related("course", "topic"),
            self.model,
        )
        course = self.request.query_params.get("course")
        topic = self.request.query_params.get("topic")
        if course:
            queryset = queryset.filter(course_id=course)
        if topic:
            queryset = queryset.filter(topic_id=topic)
        return queryset


class AdminMiniProjectDetail(AdminResourceDetail):
    model = MiniProject
    serializer_class = AdminMiniProjectSerializer

    @transaction.atomic
    def perform_update(self, serializer):
        instance = serializer.instance
        course = self._course_for_instance(instance)
        if course and course.status == Course.Status.ARCHIVED:
            raise DjangoValidationError({"detail": "Restore the archived course before editing its curriculum."})
        if "course" in serializer.validated_data and serializer.validated_data["course"].pk != instance.course_id:
            raise DjangoValidationError({"detail": "Mini projects cannot be moved between courses."})
        if not instance.is_published:
            return super().perform_update(serializer)

        changes = {}
        draft_thumbnail = None
        for field, value in serializer.validated_data.items():
            if field == "course":
                continue
            if field == "thumbnail":
                draft_thumbnail = value
            elif field == "topic":
                changes[field] = value.pk if value else None
            else:
                changes[field] = value
        instance.draft_content = {**(instance.draft_content or {}), **changes}
        update_fields = ["draft_content", "updated_at"]
        if draft_thumbnail is not None:
            instance.draft_thumbnail = draft_thumbnail
            update_fields.append("draft_thumbnail")
        instance.save(update_fields=update_fields)
        audit(
            self.request,
            AdminAuditLog.Action.UPDATE,
            "MiniProject",
            instance.pk,
            {"fields": sorted(serializer.validated_data), "staged": True},
        )


class AdminMiniProjectThumbnailView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    def get(self, request, pk):
        project = MiniProject.objects.filter(pk=pk).first()
        if project is None:
            return Response({"detail": "Mini project not found."}, status=status.HTTP_404_NOT_FOUND)
        field = project.draft_thumbnail if request.query_params.get("draft") == "1" else project.thumbnail
        if not field or not field.storage.exists(field.name):
            return Response({"detail": "Thumbnail not found."}, status=status.HTTP_404_NOT_FOUND)
        content_type, _ = mimetypes.guess_type(field.name)
        return FileResponse(field.open("rb"), content_type=content_type or "application/octet-stream")


class AdminResourcePublicationView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    RESOURCE_MODELS = {
        "modules": Module,
        "topics": Topic,
        "content-blocks": ContentBlock,
        "code-examples": CodeExample,
        "interview-questions": InterviewQuestion,
        "practice-exercises": PracticeExercise,
        "study-materials": StudyMaterial,
        "assessments": Assessment,
        "projects": MiniProject,
    }

    @transaction.atomic
    def post(self, request, resource, resource_id, operation):
        model = self.RESOURCE_MODELS.get(resource)
        if model is None or operation not in {"publish", "unpublish"}:
            return Response({"detail": "Unsupported curriculum publication action."}, status=status.HTTP_404_NOT_FOUND)

        instance = model.objects.select_for_update().filter(pk=resource_id).first()
        if instance is None:
            return Response({"detail": "Curriculum resource not found."}, status=status.HTTP_404_NOT_FOUND)
        if not hasattr(instance, "is_published"):
            return Response({"detail": "This resource cannot be published individually."}, status=status.HTTP_400_BAD_REQUEST)

        if operation == "unpublish":
            if not instance.is_published:
                return Response({"detail": "This resource is already a draft."}, status=status.HTTP_400_BAD_REQUEST)
            update_fields = ["is_published", "updated_at"]
            if isinstance(instance, MiniProject):
                update_fields.extend(self._apply_project_draft(instance))
            instance.is_published = False
            instance.save(update_fields=list(dict.fromkeys(update_fields)))
            audit(
                request,
                AdminAuditLog.Action.UPDATE,
                instance.__class__.__name__,
                instance.pk,
                {"operation": "unpublish", "was_published": True},
            )
            return Response({"detail": "Resource unpublished.", "is_published": False})

        course = AdminModelMixin._course_for_instance(instance)
        if (
            not course
            or course.status == Course.Status.ARCHIVED
            or not course.category.is_active
        ):
            return Response(
                {"detail": "Restore the course and activate its category before publishing curriculum."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if isinstance(instance, (ContentBlock, CodeExample, InterviewQuestion, PracticeExercise, StudyMaterial, Assessment)):
            if not instance.topic.is_published:
                return Response(
                    {"detail": "Publish the parent topic before publishing this resource."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        if isinstance(instance, MiniProject):
            prerequisite_id = (instance.draft_content or {}).get("topic", instance.topic_id)
            prerequisite = (
                Topic.objects.filter(pk=prerequisite_id, module__course_id=instance.course_id).first()
                if prerequisite_id
                else None
            )
            if prerequisite_id and (prerequisite is None or not prerequisite.is_published):
                return Response(
                    {"detail": "Publish the prerequisite topic before publishing this project."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        if isinstance(instance, Topic):
            try:
                publication_set = build_course_publication_set(
                    course,
                    topic_ids=[instance.pk],
                )
                validate_course_draft_readiness(course, publication_set)
            except DjangoValidationError as error:
                return Response(
                    {
                        "detail": validation_detail(error),
                        "issues": getattr(error, "issues", []),
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

        update_fields = ["is_published", "updated_at"]
        if isinstance(instance, MiniProject) and (instance.draft_content or instance.draft_thumbnail):
            update_fields.extend(self._apply_project_draft(instance))
        instance.is_published = True
        try:
            if isinstance(instance, Assessment):
                from apps.assessments.services import validate_assessment_publication
                validate_assessment_publication(instance)
            instance.full_clean()
        except (DjangoValidationError, ApiValidationError) as error:
            return Response({"detail": validation_detail(error)}, status=status.HTTP_400_BAD_REQUEST)
        instance.save(update_fields=list(dict.fromkeys(update_fields)))
        audit(request, AdminAuditLog.Action.PUBLISH, instance.__class__.__name__, instance.pk)
        return Response({"detail": "Resource published.", "is_published": True})

    @staticmethod
    def _apply_project_draft(project):
        update_fields = []
        for field, value in (project.draft_content or {}).items():
            if field == "topic":
                value = Topic.objects.filter(pk=value, module__course_id=project.course_id).first() if value else None
                if project.draft_content["topic"] and value is None:
                    raise ApiValidationError({"topic": "The prerequisite topic no longer exists in this course."})
            setattr(project, field, value)
            update_fields.append(field)
        if project.draft_thumbnail:
            project.thumbnail = project.draft_thumbnail.name
            update_fields.append("thumbnail")
        project.draft_content = {}
        project.draft_thumbnail = None
        update_fields.extend(["draft_content", "draft_thumbnail"])
        return update_fields


class AdminCourseListingStatusView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    @transaction.atomic
    def post(self, request, course_id, operation):
        course = Course.objects.select_for_update().get(pk=course_id)
        if operation == "coming-soon":
            if course.status != Course.Status.DRAFT:
                return Response(
                    {"detail": "Only draft courses can be listed as coming soon."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            missing = []
            if not course.title.strip():
                missing.append("title")
            if not course.slug.strip():
                missing.append("slug")
            if not course.short_description.strip():
                missing.append("short description")
            if not course.category.is_active:
                missing.append("active category")
            if missing:
                return Response(
                    {"detail": "Add the following before listing this course: " + ", ".join(missing) + "."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            course.status = Course.Status.COMING_SOON
        elif operation == "draft":
            if course.status != Course.Status.COMING_SOON:
                return Response(
                    {"detail": "Only coming-soon courses can be returned to draft."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            course.status = Course.Status.DRAFT
        else:
            return Response({"detail": "Unsupported course listing status."}, status=status.HTTP_404_NOT_FOUND)

        course.save(update_fields=["status", "published_at", "updated_at"])
        audit(
            request,
            AdminAuditLog.Action.UPDATE,
            "Course",
            course.pk,
            {"operation": operation, "status": course.status},
        )
        return Response({"detail": "Course listing status updated.", "status": course.status})


class AdminCoursePublishView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    @transaction.atomic
    def post(self, request, course_id):
        course = Course.objects.select_for_update().get(pk=course_id)
        if course.status not in {Course.Status.DRAFT, Course.Status.COMING_SOON}:
            return Response(
                {"detail": "Only draft or coming-soon courses can be published. Restore or unpublish the course first."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        topic_ids, selection_error = selected_course_topic_ids(
            request,
            course,
            required=True,
        )
        if selection_error:
            return selection_error
        publication_set = build_course_publication_set(
            course,
            lock=True,
            topic_ids=topic_ids,
        )
        try:
            validate_course_draft_readiness(course, publication_set)
        except DjangoValidationError as error:
            return Response(
                {
                    "detail": validation_detail(error),
                    "issues": getattr(error, "issues", []),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        publish_course_publication_set(course, publication_set)
        audit(request, AdminAuditLog.Action.PUBLISH, "Course", course.pk)
        return Response({"detail": "Course published.", "status": course.status})


class AdminCourseValidateView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    def post(self, request, course_id):
        course = Course.objects.get(pk=course_id)
        topic_ids, selection_error = selected_course_topic_ids(request, course)
        if selection_error:
            return selection_error
        publication_set = (
            build_course_publication_set(course, topic_ids=topic_ids)
            if topic_ids is not None
            else None
        )
        try:
            validate_course_draft_readiness(course, publication_set)
        except DjangoValidationError as error:
            return Response(
                {
                    "valid": False,
                    "errors": validation_detail(error),
                    "issues": getattr(error, "issues", []),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({"valid": True, "errors": [], "issues": []})


class AdminCourseArchiveView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    @transaction.atomic
    def post(self, request, course_id):
        course = Course.objects.select_for_update().get(pk=course_id)
        was_published = course_was_published(course)
        course.status = Course.Status.ARCHIVED
        course.save(update_fields=["status", "published_at", "updated_at"])
        audit(
            request,
            AdminAuditLog.Action.ARCHIVE,
            "Course",
            course.pk,
            {"was_published": was_published},
        )
        return Response({"detail": "Course archived.", "status": course.status})


class AdminCourseUnpublishView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    @transaction.atomic
    def post(self, request, course_id):
        course = Course.objects.select_for_update().get(pk=course_id)
        if course.status != Course.Status.PUBLISHED:
            return Response(
                {"detail": "Only published courses can be unpublished."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        course.status = Course.Status.DRAFT
        course.save(update_fields=["status", "published_at", "updated_at"])
        audit(
            request,
            AdminAuditLog.Action.UPDATE,
            "Course",
            course.pk,
            {"operation": "unpublish", "status": course.status},
        )
        return Response({"detail": "Course unpublished.", "status": course.status})


class AdminCourseRestoreView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    @transaction.atomic
    def post(self, request, course_id):
        course = Course.objects.select_for_update().get(pk=course_id)
        if course.status != Course.Status.ARCHIVED:
            return Response(
                {"detail": "Only archived courses can be restored."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        course.status = Course.Status.DRAFT
        course.save(update_fields=["status", "published_at", "updated_at"])
        audit(
            request,
            AdminAuditLog.Action.UPDATE,
            "Course",
            course.pk,
            {"operation": "restore", "status": course.status},
        )
        return Response({"detail": "Course restored as a draft.", "status": course.status})


class AdminCourseDuplicateView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    @transaction.atomic
    def post(self, request, course_id):
        source = Course.objects.get(pk=course_id)
        candidate = unique_copy_slug(Course, source.slug)
        course = Course.objects.create(
            category=source.category,
            title=f"{source.title} (Copy)",
            slug=candidate,
            short_description=source.short_description,
            description=source.description,
            difficulty=source.difficulty,
            language=source.language,
            prerequisites=source.prerequisites,
            learning_outcomes=source.learning_outcomes,
            estimated_duration_minutes=source.estimated_duration_minutes,
            is_free=source.is_free,
            sequential_learning_enabled=source.sequential_learning_enabled,
            display_order=source.display_order,
            status=Course.Status.DRAFT,
            created_by=request.user,
        )
        for module in source.modules.all():
            module_slug = unique_copy_slug(Module, module.slug, course)
            copied_module = Module.objects.create(
                course=course,
                title=module.title,
                slug=module_slug,
                description=module.description,
                display_order=module.display_order,
            )
            for topic in module.topics.all():
                topic_slug = unique_copy_slug(Topic, topic.slug, copied_module, "module")
                copied_topic = Topic.objects.create(
                    module=copied_module,
                    title=topic.title,
                    slug=topic_slug,
                    introduction=topic.introduction,
                    learning_objectives=topic.learning_objectives,
                    estimated_read_time_minutes=topic.estimated_read_time_minutes,
                    display_order=topic.display_order,
                    requires_assessment=topic.requires_assessment,
                )
                for block in topic.content_blocks.all():
                    ContentBlock.objects.create(
                        topic=copied_topic,
                        block_type=block.block_type,
                        heading=block.heading,
                        body=block.body,
                        programming_language=block.programming_language,
                        source_code=block.source_code,
                        expected_output=block.expected_output,
                        image=block.image,
                        image_alt_text=block.image_alt_text,
                        structured_data=block.structured_data,
                        display_order=block.display_order,
                        created_by=request.user,
                    )
                for item in topic.code_examples.all():
                    CodeExample.objects.create(
                        topic=copied_topic,
                        title=item.title,
                        description=item.description,
                        programming_language=item.programming_language,
                        source_code=item.source_code,
                        sample_input=item.sample_input,
                        expected_output=item.expected_output,
                        explanation=item.explanation,
                        difficulty=item.difficulty,
                        display_order=item.display_order,
                    )
                for item in topic.interview_questions.all():
                    InterviewQuestion.objects.create(
                        topic=copied_topic,
                        question=item.question,
                        short_answer=item.short_answer,
                        detailed_answer=item.detailed_answer,
                        difficulty=item.difficulty,
                        question_type=item.question_type,
                        programming_language=item.programming_language,
                        code_example=item.code_example,
                        expected_output=item.expected_output,
                        explanation=item.explanation,
                        tags=item.tags,
                        is_important=item.is_important,
                        display_order=item.display_order,
                        created_by=request.user,
                    )
                for item in topic.practice_exercises.all():
                    PracticeExercise.objects.create(
                        topic=copied_topic,
                        title=item.title,
                        problem_statement=item.problem_statement,
                        requirements=item.requirements,
                        difficulty=item.difficulty,
                        programming_language=item.programming_language,
                        sample_input=item.sample_input,
                        expected_output=item.expected_output,
                        hints=item.hints,
                        solution_code=item.solution_code,
                        solution_explanation=item.solution_explanation,
                        display_order=item.display_order,
                    )
                for item in topic.study_materials.all():
                    StudyMaterial.objects.create(
                        topic=copied_topic,
                        title=item.title,
                        description=item.description,
                        resource_type=item.resource_type,
                        file=item.file,
                        external_url=item.external_url,
                        display_order=item.display_order,
                    )
                for item in topic.mini_projects.all():
                    copy_mini_project(item, course, copied_topic)
                for assessment in topic.assessments.all():
                    copied_assessment = Assessment.objects.create(
                        topic=copied_topic,
                        title=assessment.title,
                        description=assessment.description,
                        passing_percentage=assessment.passing_percentage,
                        time_limit_minutes=assessment.time_limit_minutes,
                        max_attempts=assessment.max_attempts,
                        is_required=assessment.is_required,
                        shuffle_questions=assessment.shuffle_questions,
                        shuffle_options=assessment.shuffle_options,
                        display_order=assessment.display_order,
                    )
                    for question in assessment.questions.all():
                        copied_question = MCQQuestion.objects.create(
                            assessment=copied_assessment,
                            question_text=question.question_text,
                            question_type=question.question_type,
                            difficulty=question.difficulty,
                            programming_language=question.programming_language,
                            code_snippet=question.code_snippet,
                            explanation=question.explanation,
                            marks=question.marks,
                            display_order=question.display_order,
                            is_active=question.is_active,
                        )
                        MCQOption.objects.bulk_create([
                            MCQOption(
                                question=copied_question,
                                option_text=option.option_text,
                                is_correct=option.is_correct,
                                display_order=option.display_order,
                            )
                            for option in question.options.all()
                        ])
        for project in source.mini_projects.filter(topic__isnull=True):
            copy_mini_project(project, course)
        normalize_course_topic_orders(course)
        audit(request, AdminAuditLog.Action.DUPLICATE, "Course", course.pk, {"source": source.pk})
        return Response(AdminCourseSerializer(course, context={"request": request}).data, status=status.HTTP_201_CREATED)


class AdminCourseExportView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    def get(self, request, course_id, *, record_audit=True):
        course = Course.objects.select_related("category").get(pk=course_id)
        modules = []
        for module in course.modules.all().prefetch_related("topics"):
            topics = []
            for topic in module.topics.all():
                topics.append({
                    "title": topic.title,
                    "slug": topic.slug,
                    "introduction": topic.introduction,
                    "learning_objectives": topic.learning_objectives,
                    "estimated_read_time_minutes": topic.estimated_read_time_minutes,
                    "display_order": topic.display_order,
                    "requires_assessment": topic.requires_assessment,
                    "content_blocks": [
                        {
                            "block_type": item.block_type,
                            "heading": item.heading,
                            "body": item.body,
                            "programming_language": item.programming_language,
                            "source_code": item.source_code,
                            "expected_output": item.expected_output,
                            "image_alt_text": item.image_alt_text,
                            "structured_data": item.structured_data,
                            "display_order": item.display_order,
                        }
                        for item in topic.content_blocks.all()
                    ],
                    "code_examples": [
                        {field: getattr(item, field) for field in ("title", "description", "programming_language", "source_code", "sample_input", "expected_output", "explanation", "difficulty", "display_order")}
                        for item in topic.code_examples.all()
                    ],
                    "interview_questions": [
                        {field: getattr(item, field) for field in ("question", "short_answer", "detailed_answer", "difficulty", "question_type", "programming_language", "code_example", "expected_output", "explanation", "tags", "is_important", "display_order")}
                        for item in topic.interview_questions.all()
                    ],
                    "practice_exercises": [
                        {field: getattr(item, field) for field in ("title", "problem_statement", "requirements", "difficulty", "programming_language", "sample_input", "expected_output", "hints", "solution_code", "solution_explanation", "display_order")}
                        for item in topic.practice_exercises.all()
                    ],
                    "projects": [
                        mini_project_json_data(item)
                        for item in topic.mini_projects.all()
                    ],
                    "study_materials": [
                        {field: getattr(item, field) for field in ("title", "description", "resource_type", "external_url", "display_order")}
                        for item in topic.study_materials.all()
                    ],
                    "assessments": [
                        {
                            "title": assessment.title,
                            "description": assessment.description,
                            "passing_percentage": assessment.passing_percentage,
                            "time_limit_minutes": assessment.time_limit_minutes,
                            "max_attempts": assessment.max_attempts,
                            "is_required": assessment.is_required,
                            "shuffle_questions": assessment.shuffle_questions,
                            "shuffle_options": assessment.shuffle_options,
                            "display_order": assessment.display_order,
                            "questions": [
                                {
                                    "question_text": question.question_text,
                                    "question_type": question.question_type,
                                    "difficulty": question.difficulty,
                                    "programming_language": question.programming_language,
                                    "code_snippet": question.code_snippet,
                                    "explanation": question.explanation,
                                    "marks": question.marks,
                                    "display_order": question.display_order,
                                    "options": [
                                        {"option_text": option.option_text, "is_correct": option.is_correct, "display_order": option.display_order}
                                        for option in question.options.all()
                                    ],
                                }
                                for question in assessment.questions.all()
                            ],
                        }
                        for assessment in topic.assessments.all()
                    ],
                })
            modules.append({"title": module.title, "slug": module.slug, "description": module.description, "display_order": module.display_order, "topics": topics})
        payload = {
            "format_version": 1,
            "course": {
                "title": course.title,
                "slug": course.slug,
                "category": course.category.slug,
                "short_description": course.short_description,
                "description": course.description,
                "difficulty": course.difficulty,
                "language": course.language,
                "prerequisites": course.prerequisites,
                "learning_outcomes": course.learning_outcomes,
                "estimated_duration_minutes": course.estimated_duration_minutes,
                "is_free": course.is_free,
                "sequential_learning_enabled": course.sequential_learning_enabled,
                "display_order": course.display_order,
            },
            "modules": modules,
            "mini_projects": [
                mini_project_json_data(project)
                for project in course.mini_projects.filter(topic__isnull=True)
            ],
        }
        if record_audit:
            audit(request, AdminAuditLog.Action.EXPORT, "Course", course.pk)
        response = JsonResponse(payload, json_dumps_params={"indent": 2})
        response["Content-Disposition"] = f'attachment; filename="{course.slug}-curriculum.json"'
        return response


def read_nested_import_payload(request):
    upload = request.FILES.get("file")
    if upload and upload.size > MAX_IMPORT_BYTES:
        return None, Response(
            {"detail": f"Curriculum imports must not exceed {MAX_IMPORT_BYTES // (1024 * 1024)} MB."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    try:
        payload = json.loads(upload.read().decode("utf-8-sig")) if upload else request.data
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        return None, Response({"detail": f"Invalid JSON: {error}"}, status=status.HTTP_400_BAD_REQUEST)
    if not isinstance(payload, dict):
        return None, Response({"detail": "Expected a JSON object."}, status=status.HTTP_400_BAD_REQUEST)
    return payload, None


def validate_nested_module_import(course, module_data):
    if not isinstance(module_data, dict):
        return {}, ["The module object is required."], []
    module_slug = module_data.get("slug") or slugify(module_data.get("title", ""))
    errors = []
    if Module.objects.filter(course=course, slug=module_slug).exists():
        errors.append(f"A module with slug '{module_slug}' already exists in this course.")
    synthetic_course = {
        "title": course.title,
        "slug": f"studio-validation-{uuid4().hex}",
        "category": course.category.slug,
        "short_description": course.short_description or course.title,
    }
    counts, structural_errors, warnings = import_payload_summary({
        "course": synthetic_course,
        "modules": [module_data],
    })
    errors.extend(structural_errors)
    existing_project_slugs = set(course.mini_projects.values_list("slug", flat=True))
    for topic_data in module_data.get("topics", []) if isinstance(module_data.get("topics", []), list) else []:
        if not isinstance(topic_data, dict):
            continue
        for project_data in topic_data.get("projects", []) if isinstance(topic_data.get("projects", []), list) else []:
            if isinstance(project_data, dict):
                project_slug = project_data.get("slug") or slugify(project_data.get("title", ""))
                if project_slug in existing_project_slugs:
                    errors.append(f"A project with slug '{project_slug}' already exists in this course.")
                existing_project_slugs.add(project_slug)
    return counts, errors, warnings


class AdminCourseModuleImportPreviewView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]
    parser_classes = [JSONParser, MultiPartParser]

    def post(self, request, course_id):
        course = Course.objects.select_related("category").filter(pk=course_id).first()
        if course is None:
            return Response({"detail": "Course not found."}, status=status.HTTP_404_NOT_FOUND)
        payload, error_response = read_nested_import_payload(request)
        if error_response:
            return error_response
        module_data = payload.get("module", payload)
        try:
            counts, errors, warnings = validate_nested_module_import(course, module_data)
        except (AttributeError, TypeError) as error:
            return Response({"detail": f"Invalid module structure: {error}"}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"valid": not errors, "counts": counts, "errors": errors, "warnings": warnings})


class AdminCourseModuleImportView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]
    parser_classes = [JSONParser, MultiPartParser]

    @transaction.atomic
    def post(self, request, course_id):
        course = Course.objects.select_for_update().select_related("category").filter(pk=course_id).first()
        if course is None:
            return Response({"detail": "Course not found."}, status=status.HTTP_404_NOT_FOUND)
        if course.status == Course.Status.ARCHIVED:
            return Response({"detail": "Restore the archived course before importing modules."}, status=status.HTTP_400_BAD_REQUEST)
        payload, error_response = read_nested_import_payload(request)
        if error_response:
            return error_response
        module_data = payload.get("module", payload)
        try:
            counts, errors, warnings = validate_nested_module_import(course, module_data)
        except (AttributeError, TypeError) as error:
            return Response({"detail": f"Invalid module structure: {error}"}, status=status.HTTP_400_BAD_REQUEST)
        if errors:
            return Response({"detail": errors, "counts": counts, "warnings": warnings}, status=status.HTTP_400_BAD_REQUEST)

        import_counts = {
            "modules": 0, "topics": 0, "blocks": 0, "examples": 0, "interviews": 0,
            "exercises": 0, "materials": 0, "projects": 0, "assessments": 0, "questions": 0,
        }
        try:
            module = import_module_tree(course, module_data, request.user, import_counts)
        except (KeyError, TypeError, DjangoValidationError, IntegrityError) as error:
            transaction.set_rollback(True)
            return Response({"detail": validation_detail(error)}, status=status.HTTP_400_BAD_REQUEST)
        audit(request, AdminAuditLog.Action.IMPORT, "Module", module.pk, {"counts": import_counts})
        return Response({
            "module": AdminModuleSerializer(module, context={"request": request}).data,
            "counts": import_counts,
            "warnings": warnings,
        }, status=status.HTTP_201_CREATED)


class AdminCourseModuleExportView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    def get(self, request, course_id, module_id):
        module = Module.objects.select_related("course").filter(pk=module_id, course_id=course_id).first()
        if module is None:
            return Response({"detail": "Module not found in this course."}, status=status.HTTP_404_NOT_FOUND)
        exported_course = AdminCourseExportView().get(request, course_id, record_audit=False)
        payload = json.loads(exported_course.content.decode("utf-8"))
        module_data = next(
            (item for item in payload["modules"] if item["slug"] == module.slug),
            None,
        )
        if module_data is None:
            return Response({"detail": "Module export could not be generated."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        audit(request, AdminAuditLog.Action.EXPORT, "Module", module.pk)
        response = JsonResponse({"format_version": 1, "module": module_data}, json_dumps_params={"indent": 2})
        response["Content-Disposition"] = f'attachment; filename="{module.slug}-module.json"'
        return response


def validate_nested_topic_import(course, topic, topic_data):
    if not isinstance(topic_data, dict):
        return {}, ["The topic object is required."], []
    import_topic = {
        **topic_data,
        "title": topic_data.get("title") or topic.title,
        "slug": topic_data.get("slug") or topic.slug,
    }
    synthetic_course = {
        "title": course.title,
        "slug": f"studio-validation-{uuid4().hex}",
        "category": course.category.slug,
        "short_description": course.short_description or course.title,
    }
    synthetic_module = {
        "title": "Topic resource import",
        "slug": f"topic-validation-{uuid4().hex}",
        "topics": [import_topic],
    }
    counts, errors, warnings = import_payload_summary({
        "course": synthetic_course,
        "modules": [synthetic_module],
    })
    existing_project_slugs = set(course.mini_projects.values_list("slug", flat=True))
    for project_data in topic_data.get("projects", []) if isinstance(topic_data.get("projects", []), list) else []:
        if isinstance(project_data, dict):
            project_slug = project_data.get("slug") or slugify(project_data.get("title", ""))
            if project_slug in existing_project_slugs:
                errors.append(f"A project with slug '{project_slug}' already exists in this course.")
            existing_project_slugs.add(project_slug)
    return counts, errors, warnings


class AdminTopicContentImportPreviewView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]
    parser_classes = [JSONParser, MultiPartParser]

    def post(self, request, course_id, module_id, topic_id):
        topic = Topic.objects.select_related("module__course__category").filter(
            pk=topic_id, module_id=module_id, module__course_id=course_id,
        ).first()
        if topic is None:
            return Response({"detail": "Topic not found in this course and module."}, status=status.HTTP_404_NOT_FOUND)
        payload, error_response = read_nested_import_payload(request)
        if error_response:
            return error_response
        topic_data = payload.get("topic", payload)
        try:
            counts, errors, warnings = validate_nested_topic_import(topic.module.course, topic, topic_data)
        except (AttributeError, TypeError) as error:
            return Response({"detail": f"Invalid topic structure: {error}"}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"valid": not errors, "counts": counts, "errors": errors, "warnings": warnings})


class AdminTopicContentImportView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]
    parser_classes = [JSONParser, MultiPartParser]

    @transaction.atomic
    def post(self, request, course_id, module_id, topic_id):
        topic = Topic.objects.select_for_update().select_related(
            "module__course__category",
        ).filter(pk=topic_id, module_id=module_id, module__course_id=course_id).first()
        if topic is None:
            return Response({"detail": "Topic not found in this course and module."}, status=status.HTTP_404_NOT_FOUND)
        course = topic.module.course
        if course.status == Course.Status.ARCHIVED:
            return Response({"detail": "Restore the archived course before importing topic content."}, status=status.HTTP_400_BAD_REQUEST)
        payload, error_response = read_nested_import_payload(request)
        if error_response:
            return error_response
        topic_data = payload.get("topic", payload)
        try:
            counts, errors, warnings = validate_nested_topic_import(course, topic, topic_data)
        except (AttributeError, TypeError) as error:
            return Response({"detail": f"Invalid topic structure: {error}"}, status=status.HTTP_400_BAD_REQUEST)
        if errors:
            return Response({"detail": errors, "counts": counts, "warnings": warnings}, status=status.HTTP_400_BAD_REQUEST)

        import_counts = {
            "modules": 0, "topics": 0, "blocks": 0, "examples": 0, "interviews": 0,
            "exercises": 0, "materials": 0, "projects": 0, "assessments": 0, "questions": 0,
        }
        try:
            import_topic_resources(topic, course, topic_data, request.user, import_counts)
        except (KeyError, TypeError, DjangoValidationError, IntegrityError) as error:
            transaction.set_rollback(True)
            return Response({"detail": validation_detail(error)}, status=status.HTTP_400_BAD_REQUEST)
        audit(request, AdminAuditLog.Action.IMPORT, "Topic", topic.pk, {"counts": import_counts})
        return Response({"topic": AdminTopicSerializer(topic, context={"request": request}).data, "counts": import_counts, "warnings": warnings}, status=status.HTTP_201_CREATED)


class AdminCoursePreviewView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    def get(self, request, course_id):
        course = Course.objects.select_related("category").get(pk=course_id)
        modules = list(
            exclude_soft_deleted(
                course.modules.all().prefetch_related("topics"),
                Module,
            )
        )
        active_topic_order = list(
            exclude_soft_deleted(
                Topic.objects.filter(module_id__in=[module.pk for module in modules]),
                Topic,
            ).order_by(
                "course_display_order",
                "module__display_order",
                "module_id",
                "display_order",
                "pk",
            ).values_list("pk", flat=True)
        )
        active_topic_ids = set(active_topic_order)
        module_data = []
        for module in modules:
            topics = []
            for topic in module.topics.all():
                if topic.pk not in active_topic_ids:
                    continue
                topics.append({
                    "id": topic.id,
                    "title": topic.title,
                    "slug": topic.slug,
                    "introduction": topic.introduction,
                    "estimated_read_time_minutes": topic.estimated_read_time_minutes,
                    "display_order": topic.display_order,
                    "course_display_order": topic.course_display_order,
                    "content_blocks": [
                        {
                            "id": item.id,
                            "block_type": item.block_type,
                            "heading": item.heading,
                            "body": item.body,
                            "programming_language": item.programming_language,
                            "source_code": item.source_code,
                            "expected_output": item.expected_output,
                            "image_url": request.build_absolute_uri(item.image.url) if item.image else None,
                            "image_alt_text": item.image_alt_text,
                            "structured_data": item.structured_data,
                            "display_order": item.display_order,
                        }
                        for item in topic.content_blocks.all()
                    ],
                    "code_examples": [
                        {
                            "id": item.id, "title": item.title, "description": item.description,
                            "programming_language": item.programming_language, "source_code": item.source_code,
                            "sample_input": item.sample_input, "expected_output": item.expected_output,
                            "explanation": item.explanation, "difficulty": item.difficulty,
                        }
                        for item in topic.code_examples.all()
                    ],
                    "interviews": [
                        {
                            "id": item.id, "question": item.question, "short_answer": item.short_answer,
                            "detailed_answer": item.detailed_answer, "difficulty": item.difficulty,
                            "question_type": item.question_type, "code_example": item.code_example,
                            "expected_output": item.expected_output, "explanation": item.explanation,
                            "is_important": item.is_important,
                        }
                        for item in topic.interview_questions.all()
                    ],
                    "exercises": [
                        {
                            "id": item.id, "title": item.title, "problem_statement": item.problem_statement,
                            "requirements": item.requirements, "difficulty": item.difficulty,
                            "programming_language": item.programming_language, "sample_input": item.sample_input,
                            "expected_output": item.expected_output, "hints": item.hints,
                            "solution_code": item.solution_code, "solution_explanation": item.solution_explanation,
                        }
                        for item in topic.practice_exercises.all()
                    ],
                    "materials": [
                        {
                            "id": item.id, "title": item.title, "description": item.description,
                            "resource_type": item.resource_type,
                            "external_url": item.external_url,
                            "download_url": request.build_absolute_uri(item.file.url) if item.file else None,
                        }
                        for item in topic.study_materials.all()
                    ],
                    "assessments": [
                        {
                            "id": item.id, "title": item.title, "description": item.description,
                            "passing_percentage": item.passing_percentage,
                            "questions": [
                                {
                                    "id": question.id,
                                    "question_text": question.question_text,
                                    "code_snippet": question.code_snippet,
                                    "difficulty": question.difficulty,
                                    "marks": question.marks,
                                    "options": [
                                        {"id": option.id, "option_text": option.option_text}
                                        for option in question.options.all()
                                    ],
                                }
                                for question in item.questions.filter(is_active=True)
                            ],
                        }
                        for item in topic.assessments.all()
                    ],
                })
            module_data.append({"id": module.id, "title": module.title, "slug": module.slug, "description": module.description, "display_order": module.display_order, "topics": topics})
        return Response({
            "course": {
                "id": course.id,
                "title": course.title,
                "slug": course.slug,
                "short_description": course.short_description,
                "description": course.description,
                "difficulty": course.difficulty,
                "language": course.language,
            },
            "modules": module_data,
            "topic_order": active_topic_order,
        })


class AdminCourseImportView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]
    parser_classes = [JSONParser, MultiPartParser]

    @transaction.atomic
    def post(self, request):
        upload = request.FILES.get("file")
        try:
            payload = json.loads(upload.read().decode("utf-8-sig")) if upload else request.data
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            return Response({"detail": f"Invalid JSON: {error}"}, status=status.HTTP_400_BAD_REQUEST)
        if not isinstance(payload, dict) or not isinstance(payload.get("course"), dict) or not isinstance(payload.get("modules"), list):
            return Response({"detail": "Expected course and modules fields."}, status=status.HTTP_400_BAD_REQUEST)
        if upload and upload.size > MAX_IMPORT_BYTES:
            return Response({"detail": f"Curriculum imports must not exceed {MAX_IMPORT_BYTES // (1024 * 1024)} MB."}, status=status.HTTP_400_BAD_REQUEST)
        course_data = payload.get("course") if isinstance(payload, dict) else {}
        counts, errors, warnings = import_payload_summary(payload)
        if errors:
            duplicate_slug = bool(course_data.get("slug")) and Course.objects.filter(slug=course_data.get("slug")).exists()
            return Response(
                {"detail": errors, "code": "DUPLICATE_SLUG" if duplicate_slug else "IMPORT_VALIDATION_FAILED", "counts": counts},
                status=status.HTTP_409_CONFLICT if duplicate_slug else status.HTTP_400_BAD_REQUEST,
            )
        slug = course_data.get("slug") or slugify(course_data.get("title", ""))
        if Course.objects.filter(slug=slug).exists():
            return Response({"detail": "A course with this slug already exists.", "code": "DUPLICATE_SLUG"}, status=status.HTTP_409_CONFLICT)
        category = Category.objects.filter(slug=course_data.get("category")).first()
        if not category:
            return Response({"detail": "The category slug does not exist."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            course = Course.objects.create(
                category=category,
                created_by=request.user,
                title=course_data["title"],
                slug=slug,
                short_description=course_data["short_description"],
                description=course_data.get("description", ""),
                difficulty=course_data.get("difficulty", Course.Difficulty.BEGINNER),
                language=course_data.get("language", "English"),
                prerequisites=course_data.get("prerequisites", ""),
                learning_outcomes=course_data.get("learning_outcomes", ""),
                estimated_duration_minutes=course_data.get("estimated_duration_minutes", 0),
                is_free=course_data.get("is_free", True),
                sequential_learning_enabled=course_data.get("sequential_learning_enabled", True),
                display_order=course_data.get("display_order", 0),
            )
            counts = {"modules": 0, "topics": 0, "blocks": 0, "examples": 0, "interviews": 0, "exercises": 0, "materials": 0, "projects": 0, "assessments": 0, "questions": 0}
            for module_data in payload["modules"]:
                import_module_tree(course, module_data, request.user, counts)
            for project_data in payload.get("mini_projects", []):
                import_mini_project(course, project_data)
                counts["projects"] += 1
            audit(request, AdminAuditLog.Action.IMPORT, "Course", course.pk, {"counts": counts})
            return Response({"course": AdminCourseSerializer(course, context={"request": request}).data, "counts": counts, "warnings": warnings}, status=status.HTTP_201_CREATED)
        except (KeyError, TypeError, DjangoValidationError) as error:
            transaction.set_rollback(True)
            return Response({"detail": validation_detail(error)}, status=status.HTTP_400_BAD_REQUEST)


class AdminCourseImportPreviewView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]
    parser_classes = [JSONParser, MultiPartParser]

    def post(self, request):
        upload = request.FILES.get("file")
        try:
            payload = json.loads(upload.read().decode("utf-8-sig")) if upload else request.data
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            return Response({"detail": f"Invalid JSON: {error}"}, status=status.HTTP_400_BAD_REQUEST)
        if upload and upload.size > MAX_IMPORT_BYTES:
            return Response({"detail": f"Curriculum imports must not exceed {MAX_IMPORT_BYTES // (1024 * 1024)} MB."}, status=status.HTTP_400_BAD_REQUEST)
        counts, errors, warnings = import_payload_summary(payload)
        return Response({"valid": not errors, "counts": counts, "errors": errors, "warnings": warnings}, status=status.HTTP_200_OK)


class AdminReorderView(APIView):
    permission_classes = [IsAuthenticated, IsContentManager]

    MODELS = {
        "modules": (Module, "course_id"),
        "topics": (Topic, "module_id"),
        "blocks": (ContentBlock, "topic_id"),
        "examples": (CodeExample, "topic_id"),
        "interviews": (InterviewQuestion, "topic_id"),
        "exercises": (PracticeExercise, "topic_id"),
        "materials": (StudyMaterial, "topic_id"),
        "assessments": (Assessment, "topic_id"),
        "projects": (MiniProject, "course_id"),
        "questions": (MCQQuestion, "assessment_id"),
    }

    @transaction.atomic
    def post(self, request, kind):
        if kind not in self.MODELS:
            return Response({"detail": "Unknown ordering resource."}, status=status.HTTP_404_NOT_FOUND)
        model, parent_field = self.MODELS[kind]
        course_topic_order = kind == "topics" and request.data.get("parent_type") == "course"
        ids = request.data.get("ids")
        parent_id = request.data.get("parent_id")
        if (
            not isinstance(ids, list)
            or not ids
            or len(ids) != len(set(ids))
            or not isinstance(parent_id, int)
        ):
            return Response({"detail": "ids and parent_id are required."}, status=status.HTTP_400_BAD_REQUEST)
        if course_topic_order:
            queryset = model.objects.select_for_update().filter(module__course_id=parent_id)
        else:
            queryset = model.objects.select_for_update().filter(**{parent_field: parent_id})
        queryset = exclude_soft_deleted(queryset, model)
        items = list(
            queryset.order_by(
                *(
                    ("course_display_order", "module__display_order", "module_id", "display_order", "id")
                    if course_topic_order
                    else ("display_order", "id")
                )
            )
        )
        if set(ids) != {item.pk for item in items}:
            return Response({"detail": "The ordering must include every item in this parent."}, status=status.HTTP_400_BAD_REQUEST)
        course = AdminModelMixin._course_for_instance(items[0]) if items else None
        if course and course.status == Course.Status.ARCHIVED:
            return Response({"detail": "Restore the archived course before reordering curriculum."}, status=status.HTTP_400_BAD_REQUEST)

        if kind == "topics" and not course_topic_order:
            course_topics = list(
                exclude_soft_deleted(
                    Topic.objects.select_for_update().filter(module__course=course),
                    Topic,
                ).order_by(
                    "course_display_order",
                    "module__display_order",
                    "module_id",
                    "display_order",
                    "pk",
                )
            )
            reordered_module_ids = iter(ids)
            course_order_ids = [
                next(reordered_module_ids) if topic.module_id == parent_id else topic.pk
                for topic in course_topics
            ]
            for course_order, object_id in enumerate(course_order_ids, start=1):
                Topic.objects.filter(pk=object_id).update(course_display_order=course_order)

        for display_order, object_id in enumerate(ids, start=1):
            if course_topic_order:
                model.objects.filter(pk=object_id, module__course_id=parent_id).update(
                    course_display_order=display_order
                )
            else:
                model.objects.filter(pk=object_id, **{parent_field: parent_id}).update(
                    display_order=display_order
                )
        audit(request, AdminAuditLog.Action.UPDATE, kind, parent_id, {"ids": ids})
        return Response({"detail": "Order saved.", "ids": ids})

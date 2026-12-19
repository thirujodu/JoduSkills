from collections import defaultdict
from dataclasses import dataclass, field

from django.core.exceptions import ValidationError
from django.db.models import Q
from django.utils import timezone
from rest_framework.exceptions import ValidationError as DRFValidationError

from apps.assessments.models import Assessment
from apps.assessments.services import validate_assessment_publication
from apps.core.models import AdminAuditLog
from apps.courses.models import (
    CodeExample,
    ContentBlock,
    Course,
    InterviewQuestion,
    Module,
    PracticeExercise,
    StudyMaterial,
    Topic,
)
from apps.projects.models import MiniProject


class CoursePublicationValidationError(ValidationError):
    def __init__(self, issues):
        self.issues = issues
        super().__init__([issue["message"] for issue in issues])


@dataclass
class CoursePublicationSet:
    modules: list = field(default_factory=list)
    topics: list = field(default_factory=list)
    content_blocks: list = field(default_factory=list)
    code_examples: list = field(default_factory=list)
    interview_questions: list = field(default_factory=list)
    practice_exercises: list = field(default_factory=list)
    assessments: list = field(default_factory=list)
    study_materials: list = field(default_factory=list)
    mini_projects: list = field(default_factory=list)
    errors: list = field(default_factory=list)


def _course_has_publication_history(course):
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


def _query_rows(manager, lock=False):
    query = (manager.all() if hasattr(manager, "all") else manager).order_by(
        "display_order", "id"
    )
    if lock:
        query = query.select_for_update()
    return list(query)


def _exclude_soft_deleted(queryset, model):
    archived_ids = AdminAuditLog.objects.filter(
        entity_type=model.__name__,
        action=AdminAuditLog.Action.ARCHIVE,
        metadata__soft_deleted=True,
    ).values_list("entity_id", flat=True)
    return queryset.exclude(pk__in=[int(value) for value in archived_ids if str(value).isdigit()])


def _approved_rows(rows, revision):
    return [row for row in rows if row.is_published] if revision else rows


def _add_issue(issues, course, message, module=None, topic=None, resource=None):
    if topic is not None:
        href = f"/admin-dashboard/courses/{course.pk}/topics/{topic.pk}"
        location = f"Open topic: {topic.title}"
    elif module is not None:
        href = f"/admin-dashboard/courses/{course.pk}"
        location = f"Open topics in {course.title}"
    else:
        href = f"/admin-dashboard/courses/{course.pk}"
        location = f"Open course: {course.title}"

    issue = {"message": message, "href": href, "location": location}
    if resource is not None:
        issue["resource_type"] = resource.__class__.__name__
        issue["resource_id"] = resource.pk
    issues.append(issue)


def build_course_publication_set(
    course,
    lock=False,
    topic_ids=None,
    include_unpublished=False,
):
    publication_set = CoursePublicationSet()
    revision = _course_has_publication_history(course) and not include_unpublished
    all_modules = _query_rows(
        _exclude_soft_deleted(course.modules.all(), Module), lock
    )
    all_course_topics = _query_rows(
        _exclude_soft_deleted(Topic.objects.filter(module__in=all_modules), Topic),
        lock,
    )
    if topic_ids is None:
        publication_set.modules = _approved_rows(all_modules, revision)
        publication_set.topics = _approved_rows(all_course_topics, revision)
    else:
        selected_topic_ids = set(topic_ids)
        publication_set.topics = [
            topic for topic in all_course_topics if topic.pk in selected_topic_ids
        ]
        selected_module_ids = {topic.module_id for topic in publication_set.topics}
        publication_set.modules = [
            module for module in all_modules if module.pk in selected_module_ids
        ]
    selected_topic_ids = {topic.pk for topic in publication_set.topics}

    resource_models = (
        ("content_blocks", ContentBlock),
        ("code_examples", CodeExample),
        ("interview_questions", InterviewQuestion),
        ("practice_exercises", PracticeExercise),
        ("assessments", Assessment),
        ("study_materials", StudyMaterial),
    )
    for attribute, model in resource_models:
        rows = _query_rows(
            _exclude_soft_deleted(
                model.objects.filter(topic__in=publication_set.topics), model
            ),
            lock,
        )
        setattr(publication_set, attribute, _approved_rows(rows, revision))
        for resource in _query_rows(
            _exclude_soft_deleted(
                model.objects.filter(topic__in=all_course_topics), model
            ),
            lock,
        ):
            if (
                resource.is_published
                and resource.topic_id not in selected_topic_ids
                and (topic_ids is None or not resource.topic.is_published)
            ):
                publication_set.errors.append(
                    f"Published {model._meta.verbose_name} '{resource}' has an unpublished parent topic."
                )

    all_projects = _query_rows(
        _exclude_soft_deleted(course.mini_projects.all(), MiniProject), lock
    )
    if topic_ids is not None:
        all_projects = [
            project for project in all_projects
            if project.topic_id is None or project.topic_id in selected_topic_ids
        ]
    publication_set.mini_projects = _approved_rows(all_projects, revision)
    for project in publication_set.mini_projects:
        if (
            project.is_published
            and project.topic_id
            and project.topic_id not in selected_topic_ids
            and (topic_ids is None or not project.topic.is_published)
        ):
            publication_set.errors.append(
                f"Published mini project '{project.title}' has an unpublished prerequisite topic."
            )

    return publication_set


def _exception_messages(exception):
    if isinstance(exception, ValidationError):
        return exception.messages
    detail = exception.detail
    if isinstance(detail, dict):
        return [f"{key}: {value}" for key, value in detail.items()]
    if isinstance(detail, (list, tuple)):
        return [str(item) for item in detail]
    return [str(detail)]


def _add_validation_error(errors, issues, course, message, module=None, topic=None, resource=None):
    errors.append(message)
    _add_issue(issues, course, message, module=module, topic=topic, resource=resource)


def _validate_assessment(course, assessment, errors, issues):
    try:
        validate_assessment_publication(assessment)
    except (ValidationError, DRFValidationError) as exc:
        for message in _exception_messages(exc):
            _add_validation_error(
                errors,
                issues,
                course,
                f"{assessment.title}: {message}",
                topic=assessment.topic,
                resource=assessment,
            )


def _validate_display_orders(course, resources, label, parent_key, errors, issues):
    def location(resource):
        if isinstance(resource, Module):
            return resource, None
        if isinstance(resource, Topic):
            return resource.module, resource
        topic = getattr(resource, "topic", None)
        return (topic.module, topic) if topic else (None, None)

    grouped = defaultdict(list)
    for resource in resources:
        is_topic = isinstance(resource, Topic)
        order = resource.course_display_order if is_topic else resource.display_order
        parent = resource.module.course_id if is_topic else getattr(resource, parent_key)
        grouped[parent].append(resource)
        if order < 1:
            module, topic = location(resource)
            _add_validation_error(
                errors,
                issues,
                course,
                f"{label} '{resource}' must have a positive display order.",
                module=module,
                topic=topic,
                resource=resource,
            )

    for siblings in grouped.values():
        orders = [
            resource.course_display_order if isinstance(resource, Topic) else resource.display_order
            for resource in siblings
        ]
        if len(orders) != len(set(orders)):
            module, topic = location(siblings[0])
            if isinstance(siblings[0], Topic):
                parent_label = f" in course '{course.title}'"
            elif topic:
                parent_label = f" in topic '{topic.title}'"
            else:
                parent_label = ""
            _add_validation_error(
                errors,
                issues,
                course,
                f"{label} display orders{parent_label} must be unique.",
                module=module,
                topic=topic,
                resource=siblings[0],
            )


def _validate_resource_model(course, resources, label, errors, issues):
    for resource in resources:
        try:
            resource.full_clean()
        except ValidationError as exc:
            topic = getattr(resource, "topic", None)
            for message in exc.messages:
                _add_validation_error(
                    errors,
                    issues,
                    course,
                    f"{label} '{resource}': {message}",
                    module=topic.module if topic else None,
                    topic=topic,
                    resource=resource,
                )


def _validate_generic_content(course, publication_set, errors, issues):
    topics = publication_set.topics
    blocks_by_topic = defaultdict(list)
    assessments_by_topic = defaultdict(list)
    for block in publication_set.content_blocks:
        blocks_by_topic[block.topic_id].append(block)
    for assessment in publication_set.assessments:
        assessments_by_topic[assessment.topic_id].append(assessment)

    _validate_display_orders(course, topics, "Topic", "module_id", errors, issues)
    for attribute, label in (
        ("content_blocks", "Lesson content block"),
        ("code_examples", "Code example"),
        ("interview_questions", "Interview question"),
        ("practice_exercises", "Practice exercise"),
        ("assessments", "Assessment"),
        ("study_materials", "Study material"),
    ):
        _validate_display_orders(
            course, getattr(publication_set, attribute), label, "topic_id", errors, issues
        )
    _validate_display_orders(
        course, publication_set.mini_projects, "Mini project", "course_id", errors, issues
    )
    for model, resources, label in (
        (Topic, topics, "Topic"),
        (ContentBlock, publication_set.content_blocks, "Lesson content block"),
        (CodeExample, publication_set.code_examples, "Code example"),
        (InterviewQuestion, publication_set.interview_questions, "Interview question"),
        (PracticeExercise, publication_set.practice_exercises, "Practice exercise"),
        (StudyMaterial, publication_set.study_materials, "Study material"),
        (MiniProject, publication_set.mini_projects, "Mini project"),
    ):
        _validate_resource_model(course, resources, label, errors, issues)

    for topic in topics:
        if not (
            (topic.introduction or "").strip()
            or (topic.learning_objectives or "").strip()
            or blocks_by_topic[topic.pk]
        ):
            _add_validation_error(
                errors,
                issues,
                course,
                f"Topic '{topic.title}' has no lesson content.",
                module=topic.module,
                topic=topic,
            )
        if topic.requires_assessment and not any(
            assessment.is_required for assessment in assessments_by_topic[topic.pk]
        ):
            _add_validation_error(
                errors,
                issues,
                course,
                f"Topic '{topic.title}' is missing a required assessment.",
                module=topic.module,
                topic=topic,
            )

    for assessment in publication_set.assessments:
        _validate_assessment(course, assessment, errors, issues)

def validate_course_draft_readiness(course, publication_set=None):
    publication_set = publication_set or build_course_publication_set(course)
    errors = list(publication_set.errors)
    issues = []
    for message in publication_set.errors:
        _add_issue(issues, course, message)

    if not course.category_id or not course.category.is_active:
        _add_validation_error(
            errors, issues, course, "The course must belong to an active category."
        )
    if not course.title.strip() or not course.slug.strip():
        _add_validation_error(errors, issues, course, "Course title and slug are required.")
    if not course.short_description.strip() or not course.description.strip():
        _add_validation_error(
            errors, issues, course, "Course short description and description are required."
        )
    if course.status == Course.Status.DRAFT and course.published_at is not None:
        _add_validation_error(
            errors, issues, course, "A draft course cannot have a publication timestamp."
        )
    if not publication_set.topics:
        _add_validation_error(errors, issues, course, "The course must contain at least one topic.")

    _validate_generic_content(course, publication_set, errors, issues)
    if errors:
        raise CoursePublicationValidationError(issues)
    publication_set.issues = issues
    return publication_set


def validate_published_course_hierarchy(course, publication_set=None):
    publication_set = publication_set or build_course_publication_set(course)
    errors = []
    issues = []
    try:
        validate_course_draft_readiness(course, publication_set)
    except CoursePublicationValidationError as exc:
        errors.extend(exc.messages)
        issues.extend(exc.issues)

    def add(message, module=None, topic=None, resource=None):
        errors.append(message)
        _add_issue(issues, course, message, module=module, topic=topic, resource=resource)

    if course.status != Course.Status.PUBLISHED:
        add("Course status must be PUBLISHED.")
    if not course.published_at:
        add("Published course must have a publication timestamp.")
    if not course.category_id or not course.category.is_active:
        add("Published course must belong to an active category.")
    if not Course.objects.publicly_visible().filter(pk=course.pk).exists():
        add("Published course is not publicly visible.")

    for topic in publication_set.topics:
        if not topic.is_published or not topic.is_publicly_visible():
            add(
                f"Topic '{topic.title}' is not publicly visible.",
                module=topic.module,
                topic=topic,
            )

    published_resources = (
        ("lesson content block", publication_set.content_blocks),
        ("code example", publication_set.code_examples),
        ("interview question", publication_set.interview_questions),
        ("practice exercise", publication_set.practice_exercises),
        ("assessment", publication_set.assessments),
        ("study material", publication_set.study_materials),
        ("mini project", publication_set.mini_projects),
    )
    for resource_type, resources in published_resources:
        for resource in resources:
            if not resource.is_published:
                topic = getattr(resource, "topic", None)
                add(
                    f"Approved {resource_type} '{resource}' is not published.",
                    module=topic.module if topic else None,
                    topic=topic,
                    resource=resource,
                )

    if errors:
        raise CoursePublicationValidationError(issues)
    return publication_set


def publish_course_publication_set(course, publication_set):
    for resources in (
        publication_set.content_blocks,
        publication_set.code_examples,
        publication_set.interview_questions,
        publication_set.practice_exercises,
        publication_set.study_materials,
        publication_set.mini_projects,
        publication_set.assessments,
        publication_set.topics,
        publication_set.modules,
    ):
        for resource in resources:
            if not resource.is_published:
                resource.is_published = True
                resource.save(update_fields=["is_published", "updated_at"])

    course.status = Course.Status.PUBLISHED
    course.published_at = timezone.now()
    course.save(update_fields=["status", "published_at", "updated_at"])

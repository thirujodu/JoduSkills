from dataclasses import dataclass, field

from django.core.exceptions import ValidationError
from django.db.models import Q
from django.utils import timezone
from rest_framework.exceptions import ValidationError as DRFValidationError

from apps.assessments.models import Assessment
from apps.assessments.services import validate_assessment_publication
from apps.courses.models import (
    CodeExample,
    ContentBlock,
    Course,
    InterviewQuestion,
    PracticeExercise,
    StudyMaterial,
    Topic,
)
from apps.courses.python_curriculum import PROJECTS
from apps.projects.models import MiniProject


PYTHON_MODULES = (
    ("python-basics", (
        "welcome-to-python",
        "first-python-program",
        "variables-and-values",
        "working-with-strings",
    )),
    ("python-control-flow", (
        "numbers-and-operators",
        "decisions-with-if",
    )),
    ("python-reusable-code", ("loops", "functions", "collections")),
)

PYTHON_BLOCK_ORDERS = tuple(range(1, 12))
PYTHON_EXAMPLE_ORDERS = (1, 2, 3)
PYTHON_INTERVIEW_ORDERS = tuple(range(1, 16))
PYTHON_EXERCISE_ORDERS = (1, 2, 3)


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


def _query_rows(manager, lock):
    query = manager.all().order_by("display_order", "id")
    if lock:
        query = query.select_for_update()
    return list(query)


def _select_python_resources(manager, expected_orders, label, publication_set, lock):
    rows = _query_rows(manager, lock)
    selected = []
    for order in expected_orders:
        matches = [row for row in rows if row.display_order == order]
        if len(matches) != 1:
            publication_set.errors.append(
                f"{label}: expected exactly one resource at display order {order}; found {len(matches)}."
            )
        else:
            selected.append(matches[0])

    selected_ids = {row.pk for row in selected}
    selected.extend(
        row for row in rows
        if row.is_published and row.pk not in selected_ids
    )
    return selected


def build_course_publication_set(course, lock=False):
    publication_set = CoursePublicationSet()

    if course.slug != "python-programming":
        publication_set.modules = _query_rows(course.modules, lock)
        publication_set.topics = _query_rows(
            Topic.objects.filter(module__in=publication_set.modules), lock
        )
        topics = publication_set.topics
        publication_set.content_blocks = _query_rows(
            ContentBlock.objects.filter(topic__in=topics), lock
        )
        publication_set.code_examples = _query_rows(
            CodeExample.objects.filter(topic__in=topics), lock
        )
        publication_set.interview_questions = _query_rows(
            InterviewQuestion.objects.filter(topic__in=topics), lock
        )
        publication_set.practice_exercises = _query_rows(
            PracticeExercise.objects.filter(topic__in=topics), lock
        )
        publication_set.assessments = _query_rows(
            Assessment.objects.filter(topic__in=topics).filter(
                Q(is_required=True) | Q(is_published=True)
            ),
            lock,
        )
        publication_set.study_materials = _query_rows(
            StudyMaterial.objects.filter(topic__in=topics), lock
        )
        publication_set.mini_projects = _query_rows(course.mini_projects, lock)
        return publication_set

    all_modules = _query_rows(course.modules, lock)
    module_by_slug = {}
    for module in all_modules:
        module_by_slug.setdefault(module.slug, []).append(module)

    for order, (module_slug, topic_slugs) in enumerate(PYTHON_MODULES, start=1):
        matching_modules = module_by_slug.get(module_slug, [])
        if len(matching_modules) != 1:
            publication_set.errors.append(
                f"Expected exactly one Python module '{module_slug}'; found {len(matching_modules)}."
            )
            continue
        module = matching_modules[0]
        publication_set.modules.append(module)
        if module.display_order != order:
            publication_set.errors.append(
                f"Module '{module_slug}' must have display order {order}."
            )

        module_topics = _query_rows(module.topics, lock)
        topics_by_slug = {}
        for topic in module_topics:
            topics_by_slug.setdefault(topic.slug, []).append(topic)

        for topic_order, topic_slug in enumerate(topic_slugs, start=1):
            matching_topics = topics_by_slug.get(topic_slug, [])
            if len(matching_topics) != 1:
                publication_set.errors.append(
                    f"Expected exactly one Python topic '{topic_slug}'; "
                    f"found {len(matching_topics)}."
                )
                continue
            topic = matching_topics[0]
            publication_set.topics.append(topic)
            if topic.display_order != topic_order:
                publication_set.errors.append(
                    f"Topic '{topic_slug}' must have display order {topic_order}."
                )
            if not topic.requires_assessment:
                publication_set.errors.append(
                    f"Topic '{topic_slug}' must require its reviewed assessment."
                )

            publication_set.content_blocks.extend(_select_python_resources(
                topic.content_blocks,
                PYTHON_BLOCK_ORDERS,
                f"{topic_slug} lesson blocks",
                publication_set,
                lock,
            ))
            publication_set.code_examples.extend(_select_python_resources(
                topic.code_examples,
                PYTHON_EXAMPLE_ORDERS,
                f"{topic_slug} code examples",
                publication_set,
                lock,
            ))
            publication_set.interview_questions.extend(_select_python_resources(
                topic.interview_questions,
                PYTHON_INTERVIEW_ORDERS,
                f"{topic_slug} interview questions",
                publication_set,
                lock,
            ))
            publication_set.practice_exercises.extend(_select_python_resources(
                topic.practice_exercises,
                PYTHON_EXERCISE_ORDERS,
                f"{topic_slug} practice exercises",
                publication_set,
                lock,
            ))

            assessments = _query_rows(topic.assessments, lock)
            required_assessments = [
                assessment for assessment in assessments if assessment.is_required
            ]
            selected_required = [
                assessment for assessment in required_assessments
                if assessment.display_order == 1
            ]
            if len(required_assessments) != 1 or len(selected_required) != 1:
                publication_set.errors.append(
                    f"{topic_slug}: expected exactly one required assessment at display order 1."
                )
            publication_set.assessments.extend(
                selected_required + [
                    assessment for assessment in assessments
                    if assessment.is_published and not assessment.is_required
                ]
            )
            publication_set.study_materials.extend(
                material for material in _query_rows(topic.study_materials, lock)
                if material.is_published
            )

    selected_module_ids = {module.pk for module in publication_set.modules}
    for module in all_modules:
        if module.pk not in selected_module_ids and module.is_published:
            publication_set.errors.append(
                f"Unreviewed Python module '{module.slug}' is already marked published."
            )

    selected_topic_ids = {topic.pk for topic in publication_set.topics}
    unselected_topics = Topic.objects.filter(module__in=all_modules).exclude(
        pk__in=selected_topic_ids
    )
    if lock:
        unselected_topics = unselected_topics.select_for_update()
    for topic in unselected_topics:
        if topic.is_published:
            publication_set.errors.append(
                f"Unreviewed Python topic '{topic.slug}' is already marked published."
            )

    for project_data in PROJECTS:
        matches = [
            project for project in _query_rows(course.mini_projects, lock)
            if project.title == project_data["title"]
        ]
        if len(matches) != 1:
            publication_set.errors.append(
                f"Expected exactly one reviewed Python project '{project_data['title']}'; "
                f"found {len(matches)}."
            )
        else:
            publication_set.mini_projects.append(matches[0])

    selected_project_ids = {project.pk for project in publication_set.mini_projects}
    publication_set.mini_projects.extend(
        project for project in _query_rows(course.mini_projects, lock)
        if project.is_published and project.pk not in selected_project_ids
    )
    return publication_set


def _python_rows_for_topic(rows, topic):
    return [row for row in rows if row.topic_id == topic.pk]


def _exception_messages(exception):
    if isinstance(exception, ValidationError):
        return exception.messages
    detail = exception.detail
    if isinstance(detail, dict):
        return [f"{key}: {value}" for key, value in detail.items()]
    if isinstance(detail, (list, tuple)):
        return [str(item) for item in detail]
    return [str(detail)]


def _validate_assessment(assessment, errors):
    try:
        validate_assessment_publication(assessment)
    except (ValidationError, DRFValidationError) as exc:
        errors.extend(
            f"{assessment.title}: {message}"
            for message in _exception_messages(exc)
        )


def _validate_generic_content(publication_set, errors):
    topics = publication_set.topics
    blocks_by_topic = {
        topic.pk: _python_rows_for_topic(publication_set.content_blocks, topic)
        for topic in topics
    }

    if not publication_set.modules:
        errors.append("The course must contain at least one module.")
    if not topics:
        errors.append("The course must contain at least one topic.")

    for module in publication_set.modules:
        if module.display_order < 1:
            errors.append(f"Module '{module.title}' must have a positive display order.")
    module_orders = [module.display_order for module in publication_set.modules]
    if len(module_orders) != len(set(module_orders)):
        errors.append("Module display orders must be unique.")

    for topic in topics:
        if topic.display_order < 1:
            errors.append(f"Topic '{topic.title}' must have a positive display order.")
        if not (
            (topic.introduction or "").strip()
            or (topic.learning_objectives or "").strip()
            or blocks_by_topic[topic.pk]
        ):
            errors.append(f"Topic '{topic.title}' has no lesson content.")
        topic_orders = [
            row.display_order for row in topics
            if row.module_id == topic.module_id
        ]
        if len(topic_orders) != len(set(topic_orders)):
            errors.append(f"Topic display orders in module '{topic.module.title}' must be unique.")

    for block in publication_set.content_blocks:
        if block.block_type == ContentBlock.BlockType.CODE and not block.source_code.strip():
            errors.append(f"Lesson block {block.pk} is missing code.")
        elif block.block_type in {
            ContentBlock.BlockType.PARAGRAPH,
            ContentBlock.BlockType.RICH_TEXT,
        } and not block.body.strip():
            errors.append(f"Lesson block {block.pk} is missing its text.")
        elif block.block_type == ContentBlock.BlockType.IMAGE and (
            not block.image or not block.image_alt_text.strip()
        ):
            errors.append(f"Lesson block {block.pk} is missing its image or alt text.")

    for example in publication_set.code_examples:
        if not example.title.strip() or not example.source_code.strip():
            errors.append(f"Code example {example.pk} is missing a title or source code.")
    for question in publication_set.interview_questions:
        if not question.question.strip() or not question.short_answer.strip():
            errors.append(f"Interview question {question.pk} is missing a question or answer.")
    for exercise in publication_set.practice_exercises:
        if not exercise.title.strip() or not exercise.problem_statement.strip():
            errors.append(f"Practice exercise {exercise.pk} is incomplete.")

    assessments_by_topic = {}
    for assessment in publication_set.assessments:
        assessments_by_topic.setdefault(assessment.topic_id, []).append(assessment)
        _validate_assessment(assessment, errors)
    for topic in topics:
        if topic.requires_assessment and not any(
            assessment.is_required
            for assessment in assessments_by_topic.get(topic.pk, [])
        ):
            errors.append(f"Topic '{topic.title}' is missing a required assessment.")

    for material in publication_set.study_materials:
        try:
            material.full_clean()
        except ValidationError as exc:
            errors.extend(
                f"Study material '{material.title}': {message}"
                for message in exc.messages
            )

    for project in publication_set.mini_projects:
        if not project.title.strip() or not project.problem_statement.strip():
            errors.append(f"Mini project {project.pk} is incomplete.")


def validate_python_course_content(course, publication_set=None):
    publication_set = publication_set or build_course_publication_set(course)
    errors = []
    topics_by_slug = {topic.slug: topic for topic in publication_set.topics}
    for module_slug, topic_slugs in PYTHON_MODULES:
        for topic_slug in topic_slugs:
            topic = topics_by_slug.get(topic_slug)
            if topic is None:
                continue
            if not (topic.introduction or "").strip():
                errors.append(f"{topic_slug}: introduction is missing.")
            if not (topic.learning_objectives or "").strip():
                errors.append(f"{topic_slug}: learning objectives are missing.")

            blocks = _python_rows_for_topic(publication_set.content_blocks, topic)
            if len(blocks) < len(PYTHON_BLOCK_ORDERS):
                errors.append(f"{topic_slug}: expected eleven lesson content blocks.")
            if len({block.display_order for block in blocks}) != len(blocks):
                errors.append(f"{topic_slug}: lesson content block ordering is ambiguous.")

            examples = _python_rows_for_topic(publication_set.code_examples, topic)
            if len(examples) < len(PYTHON_EXAMPLE_ORDERS):
                errors.append(f"{topic_slug}: expected three code examples.")
            if any(
                not example.title.strip()
                or not example.source_code.strip()
                or not example.expected_output.strip()
                or len(example.explanation.strip()) < 20
                for example in examples
            ):
                errors.append(f"{topic_slug}: a code example or expected output is incomplete.")

            interviews = _python_rows_for_topic(
                publication_set.interview_questions, topic
            )
            if len(interviews) < len(PYTHON_INTERVIEW_ORDERS):
                errors.append(f"{topic_slug}: expected fifteen interview questions.")
            if len({item.question.strip().casefold() for item in interviews}) != len(interviews):
                errors.append(f"{topic_slug}: interview questions must be distinct.")
            if any(
                len(item.question.strip()) < 12
                or len(item.short_answer.strip()) < 2
                or len(item.detailed_answer.strip()) < 20
                for item in interviews
            ):
                errors.append(f"{topic_slug}: an interview answer is incomplete.")

            exercises = _python_rows_for_topic(
                publication_set.practice_exercises, topic
            )
            if len(exercises) < len(PYTHON_EXERCISE_ORDERS):
                errors.append(f"{topic_slug}: expected three practice exercises.")
            if any(
                len(item.problem_statement.strip()) < 40
                or len(item.requirements or []) < 2
                or not item.expected_output.strip()
                for item in exercises
            ):
                errors.append(f"{topic_slug}: a practice exercise is incomplete.")

            required_assessments = [
                assessment for assessment in publication_set.assessments
                if assessment.topic_id == topic.pk and assessment.is_required
            ]
            if len(required_assessments) != 1:
                errors.append(f"{topic_slug}: expected exactly one required assessment.")
                continue

            assessment = required_assessments[0]
            questions = list(
                assessment.questions.filter(is_active=True).prefetch_related("options")
            )
            if len(questions) != 10:
                errors.append(f"{topic_slug}: expected exactly ten active MCQs.")
            if sorted(question.display_order for question in questions) != list(range(1, 11)):
                errors.append(f"{topic_slug}: MCQ display orders must be 1 through 10.")

            correct_positions = set()
            for question in questions:
                options = list(question.options.all())
                correct_options = [option for option in options if option.is_correct]
                if len(options) != 4 or len(correct_options) != 1:
                    errors.append(
                        f"{topic_slug}: each MCQ must have four options and exactly one correct answer."
                    )
                elif sorted(option.display_order for option in options) != [1, 2, 3, 4]:
                    errors.append(f"{topic_slug}: MCQ option display orders must be 1 through 4.")
                else:
                    correct_positions.add(correct_options[0].display_order)
                option_texts = [option.option_text.strip() for option in options]
                if any(not text for text in option_texts) or len(set(option_texts)) != 4:
                    errors.append(
                        f"{topic_slug}: MCQ options must be four distinct, non-empty choices."
                    )
                if len(question.question_text.strip()) < 15 or len(
                    question.explanation.strip()
                ) < 20:
                    errors.append(f"{topic_slug}: an MCQ question or explanation is incomplete.")
            if len(correct_positions) != 4:
                errors.append(
                    f"{topic_slug}: correct answers must be distributed across all four option positions."
                )

    if len(publication_set.mini_projects) < len(PROJECTS):
        errors.append("Expected all three reviewed Python mini projects.")
    for project in publication_set.mini_projects:
        if (
            len(project.problem_statement.strip()) < 80
            or len(project.requirements or []) < 3
            or len(project.expected_result.strip()) < 30
            or not project.instructions.strip()
        ):
            errors.append(f"Mini project '{project.title}' is incomplete.")
    return errors


def validate_course_draft_readiness(course, publication_set=None):
    publication_set = publication_set or build_course_publication_set(course)
    errors = list(publication_set.errors)

    if not course.category_id or not course.category.is_active:
        errors.append("The course must belong to an active category.")
    if not course.title.strip() or not course.slug.strip():
        errors.append("Course title and slug are required.")
    if not course.short_description.strip() or not course.description.strip():
        errors.append("Course short description and description are required.")
    if course.status == Course.Status.DRAFT and course.published_at is not None:
        errors.append("A draft course cannot have a publication timestamp.")
    if not publication_set.modules:
        errors.append("The course must contain at least one module.")
    if not publication_set.topics:
        errors.append("The course must contain at least one topic.")

    _validate_generic_content(publication_set, errors)
    if course.slug == "python-programming":
        errors.extend(validate_python_course_content(course, publication_set))

    if errors:
        raise ValidationError(errors)
    return publication_set


def validate_published_course_hierarchy(course, publication_set=None):
    publication_set = publication_set or build_course_publication_set(course)
    errors = []
    try:
        validate_course_draft_readiness(course, publication_set)
    except ValidationError as exc:
        errors.extend(exc.messages)

    if course.status != Course.Status.PUBLISHED:
        errors.append("Course status must be PUBLISHED.")
    if not course.published_at:
        errors.append("Published course must have a publication timestamp.")
    if not course.category_id or not course.category.is_active:
        errors.append("Published course must belong to an active category.")
    if not Course.objects.publicly_visible().filter(pk=course.pk).exists():
        errors.append("Published course is not publicly visible.")

    for module in publication_set.modules:
        if not module.is_published or not module.is_publicly_visible():
            errors.append(f"Module '{module.title}' is not publicly visible.")
    for topic in publication_set.topics:
        if not topic.is_published or not topic.is_publicly_visible():
            errors.append(f"Topic '{topic.title}' is not publicly visible.")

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
                errors.append(
                    f"Approved {resource_type} '{resource}' is not published."
                )

    if errors:
        raise ValidationError(errors)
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

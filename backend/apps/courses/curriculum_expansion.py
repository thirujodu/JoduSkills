"""Generic, transactional infrastructure for safely expanding a course's
curriculum with new, additive, unpublished modules and topics.

This extends the authoring schema established by
`apps.courses.python_curriculum.TOPICS` (introduction, objectives, syntax,
real_world, common_mistake, note, summary, examples, interviews, exercises,
mcqs) with two additional required fields, `definition` and `best_practices`,
mapped onto the existing `ContentBlock.BlockType.DEFINITION` and `.TIP` block
types, so every topic also carries an explicit definition and a best-practices
block alongside the original fields. The same editorial rigor applies to
every newly authored module.

Safety properties:
  - Additive only: a module/topic/resource is created only if nothing exists
    yet at its stable identity (course+module slug, module+topic slug, and a
    fixed per-topic resource display order). An existing row is never edited
    or deleted.
  - Published content is never touched. A module, topic, or resource that is
    already published is left exactly as-is and reported as a conflict so an
    operator can review it; its children are skipped entirely.
  - Administrator edits are protected. If a row already exists at an expected
    identity but its content differs from the authored data, it is reported
    as a conflict and left untouched rather than overwritten.
  - New rows are always created unpublished (`is_published=False`). This
    module never publishes anything; publication remains a separate,
    explicit, reviewed action (see `validate_publication`).
  - Transactional: `run_expansion` wraps every read and write in a single
    `transaction.atomic()` block. Any unexpected error rolls back every
    change made during that run. `validate-only` and `preview` modes perform
    the same real database operations as `apply` (so identity/conflict
    checks are exact) but always roll back before returning, leaving zero
    persisted changes.
  - Idempotent: re-running `apply` with the same authored data reports the
    previously created rows as already present and creates nothing new.
"""

import ast
from dataclasses import dataclass, field

from django.core.management.base import CommandError
from django.db import transaction
from django.db.models import Max

from apps.assessments.models import Assessment, MCQOption, MCQQuestion
from apps.courses.models import CodeExample, ContentBlock, Course, InterviewQuestion, Module, PracticeExercise, Topic
from apps.projects.models import MiniProject

REQUIRED_TOPIC_TEXT_FIELDS = (
    "introduction", "definition", "syntax", "real_world", "common_mistake",
    "best_practices", "note", "summary",
)
VALID_TIERS = {"BEGINNER", "INTERMEDIATE", "ADVANCED"}

# Fixed lesson-block headings/orders created for every authored topic. Orders
# 12+ hold the second and third worked examples, matching the thirteen-block-
# per-topic outline (eleven fixed blocks plus two extra worked examples).
CONTENT_BLOCK_HEADINGS = (
    "Learning objectives", "Introduction", "Definition", "Syntax", "Practical example",
    "Expected output", "Real-world application", "Common mistake", "Best practices",
    "Important note", "Summary",
)

# Rotates which of the four options is correct across a topic's ten
# questions, so the correct answer is not always in the same position.
CORRECT_OPTION_POSITIONS = (0, 1, 2, 3, 0, 1, 2, 3, 0, 1)

INTERVIEW_QUESTION_TYPES = ("CONCEPTUAL", "PRACTICAL", "CODING", "OUTPUT_BASED", "DEBUGGING")


@dataclass
class ExpansionReport:
    created: list = field(default_factory=list)
    already: list = field(default_factory=list)
    conflicts: list = field(default_factory=list)


def validate_expansion_modules(modules):
    """Validate authored module/topic data before anything is written.

    Collects every problem instead of stopping at the first one, and raises
    a single `CommandError` describing all of them.
    """
    errors = []
    if not modules:
        errors.append("At least one authored module is required.")

    seen_module_slugs = set()
    for module in modules:
        module_slug = module.get("slug")
        if not module_slug or not module.get("title"):
            errors.append(f"{module_slug or '<missing slug>'}: module is missing a slug or title.")
            continue
        if module_slug in seen_module_slugs:
            errors.append(f"{module_slug}: duplicate module slug in authored data.")
        seen_module_slugs.add(module_slug)

        if module.get("tier") not in VALID_TIERS:
            errors.append(f"{module_slug}: tier must be one of {sorted(VALID_TIERS)}.")

        topics = module.get("topics")
        if not topics:
            errors.append(f"{module_slug}: at least one authored topic is required.")
            continue

        for topic_slug, topic in topics.items():
            errors.extend(_topic_errors(module_slug, topic_slug, topic))

    if errors:
        raise CommandError("Authored expansion data is invalid:\n- " + "\n- ".join(errors))


def _topic_errors(module_slug, topic_slug, topic):
    errors = []
    label = f"{module_slug}/{topic_slug}"

    for text_field in REQUIRED_TOPIC_TEXT_FIELDS:
        if not (topic.get(text_field) or "").strip():
            errors.append(f"{label}: '{text_field}' is required.")

    objectives = topic.get("objectives") or []
    if len(objectives) < 3:
        errors.append(f"{label}: expected at least three learning objectives.")

    examples = topic.get("examples") or []
    if len(examples) != 3:
        errors.append(f"{label}: expected exactly three worked examples.")
    else:
        for title, source, output, explanation in examples:
            if not title or not output.strip() or len(explanation.strip()) < 20:
                errors.append(f"{label}: an authored example is incomplete.")
            try:
                ast.parse(source)
            except SyntaxError as exc:
                errors.append(f"{label}: an authored example has invalid Python syntax ({exc}).")

    interviews = topic.get("interviews") or []
    if len(interviews) != 15 or len({question.strip().casefold() for question, _, _ in interviews}) != 15:
        errors.append(f"{label}: expected fifteen distinct interview items.")
    else:
        for question, answer, detail in interviews:
            if len(question) < 12 or len(answer) < 2 or len(detail) < 20:
                errors.append(f"{label}: an interview question or answer is too brief.")

    exercises = topic.get("exercises") or []
    if len(exercises) != 3:
        errors.append(f"{label}: expected exactly three practice exercises.")
    else:
        for _, problem, requirements, expected_output, source in exercises:
            if len(problem) < 40 or len(requirements) < 2 or not expected_output.strip():
                errors.append(f"{label}: an authored exercise is incomplete.")
            try:
                ast.parse(source)
            except SyntaxError as exc:
                errors.append(f"{label}: an authored exercise has invalid Python syntax ({exc}).")

    mcqs = topic.get("mcqs") or []
    if len(mcqs) != 10:
        errors.append(f"{label}: expected exactly ten assessment questions.")
    else:
        for question, _snippet, correct, distractors, explanation in mcqs:
            options = [correct, *distractors]
            if (
                len(question) < 15 or len(distractors) != 3
                or len({option.strip() for option in options}) != 4
                or len(explanation) < 20
            ):
                errors.append(f"{label}: an assessment question or its four options are invalid.")
    return errors


def run_expansion(course_slug, modules, mode):
    """Validate and apply authored module/topic data for one course.

    `mode` is one of "validate-only", "preview", or "apply". Only "apply"
    persists changes; the other two modes perform the same database
    operations and then roll back, so every identity/conflict check is exact
    without ever leaving a trace.
    """
    validate_expansion_modules(modules)

    with transaction.atomic():
        course = Course.objects.select_for_update().filter(slug=course_slug).first()
        if course is None:
            raise CommandError(f"Course '{course_slug}' was not found.")
        if course.status == Course.Status.ARCHIVED:
            raise CommandError("Cannot expand an archived course.")

        report = ExpansionReport()
        for module_data in modules:
            _apply_module(course, module_data, report)

        if mode != "apply":
            transaction.set_rollback(True)

    return report


def _plan_row(model_cls, queryset, identity, desired, compare_fields, label, report):
    """Create a row if absent, confirm an exact match, or report a conflict.

    Returns the resulting row, or None if a conflict left nothing usable.
    """
    matches = list(queryset.filter(**identity))
    if len(matches) > 1:
        report.conflicts.append(f"{label}: ambiguous ({len(matches)} existing rows); skipped.")
        return None
    if matches:
        row = matches[0]
        if any(getattr(row, compare_field) != desired.get(compare_field) for compare_field in compare_fields):
            report.conflicts.append(f"{label}: an existing row differs from the authored data; left untouched.")
            return None
        report.already.append(label)
        return row
    row = model_cls.objects.create(**desired)
    report.created.append(label)
    return row


def _apply_module(course, module_data, report):
    slug = module_data["slug"]
    desired_title = module_data["title"]
    existing = Module.objects.select_for_update().filter(course=course, slug=slug)
    if existing.count() > 1:
        report.conflicts.append(f"module '{slug}': ambiguous ({existing.count()} existing rows); skipped.")
        return

    module = existing.first()
    if module is not None:
        if module.is_published:
            report.conflicts.append(f"module '{slug}': already published; skipped.")
            return
        if module.title != desired_title:
            report.conflicts.append(f"module '{slug}': existing title differs from authored data; skipped.")
            return
        report.already.append(f"module '{slug}'")
    else:
        next_order = (Module.objects.filter(course=course).aggregate(Max("display_order"))["display_order__max"] or 0) + 1
        module = Module.objects.create(
            course=course, slug=slug, title=desired_title,
            description=module_data.get("description", ""),
            display_order=next_order, is_published=False,
        )
        report.created.append(f"module '{slug}'")

    for topic_slug, topic_data in module_data["topics"].items():
        _apply_topic(module, topic_slug, topic_data, module_data["tier"], course.created_by, report)

    _apply_projects(course, module_data, report)


def _apply_topic(module, slug, topic_data, tier, created_by, report):
    existing = Topic.objects.select_for_update().filter(module=module, slug=slug)
    if existing.count() > 1:
        report.conflicts.append(f"topic '{slug}': ambiguous ({existing.count()} existing rows); skipped.")
        return

    desired_title = topic_data.get("title") or slug.replace("-", " ").title()
    topic = existing.first()
    if topic is not None:
        if topic.is_published:
            report.conflicts.append(f"topic '{slug}': already published; skipped.")
            return
        if topic.title != desired_title:
            report.conflicts.append(f"topic '{slug}': existing title differs from authored data; skipped.")
            return
        report.already.append(f"topic '{slug}'")
    else:
        next_order = (Topic.objects.filter(module=module).aggregate(Max("display_order"))["display_order__max"] or 0) + 1
        topic = Topic.objects.create(
            module=module, slug=slug, title=desired_title,
            introduction=topic_data["introduction"],
            learning_objectives="\n".join(topic_data["objectives"]),
            estimated_read_time_minutes=topic_data.get("estimated_read_time_minutes", 15),
            display_order=next_order, requires_assessment=True, is_published=False,
        )
        report.created.append(f"topic '{slug}'")

    _apply_topic_content(topic, topic_data, tier, created_by, report)


def _apply_topic_content(topic, topic_data, tier, created_by, report):
    objectives = topic_data["objectives"]
    first_title, first_source, first_output, first_explanation = topic_data["examples"][0]

    blocks_qs = topic.content_blocks.select_for_update()
    block_specs = (
        ("Learning objectives", "NUMBERED_LIST", "", {"items": objectives}, "", ""),
        ("Introduction", "PARAGRAPH", topic_data["introduction"], {}, "", ""),
        ("Definition", "DEFINITION", topic_data["definition"], {}, "", ""),
        ("Syntax", "SYNTAX", topic_data["syntax"], {}, "", ""),
        ("Practical example", "CODE", first_explanation, {}, first_source, first_output),
        ("Expected output", "OUTPUT", "", {}, "", first_output),
        ("Real-world application", "REAL_WORLD_EXAMPLE", topic_data["real_world"], {}, "", ""),
        ("Common mistake", "COMMON_MISTAKE", topic_data["common_mistake"], {}, "", ""),
        ("Best practices", "TIP", topic_data["best_practices"], {}, "", ""),
        ("Important note", "NOTE", topic_data["note"], {}, "", ""),
        ("Summary", "SUMMARY", topic_data["summary"], {}, "", ""),
    )
    for order, (heading, block_type, body, structured_data, source_code, expected_output) in enumerate(block_specs, start=1):
        desired = {
            "topic": topic, "block_type": block_type, "heading": heading, "body": body,
            "source_code": source_code, "expected_output": expected_output,
            "programming_language": "Python", "structured_data": structured_data,
            "display_order": order, "is_published": False, "created_by": created_by,
        }
        _plan_row(
            ContentBlock, blocks_qs, {"topic": topic, "display_order": order}, desired,
            ("block_type", "heading", "body", "source_code", "expected_output"),
            f"{topic.slug}: content block '{heading}'", report,
        )

    for index, (title, source, output, explanation) in enumerate(topic_data["examples"][1:], start=2):
        order = len(block_specs) + index - 1
        heading = f"Worked example {index}: {title}"
        desired = {
            "topic": topic, "block_type": "CODE", "heading": heading, "body": explanation,
            "source_code": source, "expected_output": output, "programming_language": "Python",
            "structured_data": {}, "display_order": order, "is_published": False, "created_by": created_by,
        }
        _plan_row(
            ContentBlock, blocks_qs, {"topic": topic, "display_order": order}, desired,
            ("block_type", "heading", "body", "source_code", "expected_output"),
            f"{topic.slug}: content block '{heading}'", report,
        )

    examples_qs = topic.code_examples.select_for_update()
    for index, (title, source, output, explanation) in enumerate(topic_data["examples"], start=1):
        desired = {
            "topic": topic, "title": f"{topic.title}: {title}",
            "description": f"Worked Python example: {title.lower()}.",
            "programming_language": "Python", "source_code": source, "sample_input": "",
            "expected_output": output, "explanation": explanation, "difficulty": tier,
            "display_order": index, "is_published": False,
        }
        _plan_row(
            CodeExample, examples_qs, {"topic": topic, "display_order": index}, desired,
            ("title", "source_code", "expected_output", "explanation"),
            f"{topic.slug}: code example {index}", report,
        )

    interviews_qs = topic.interview_questions.select_for_update()
    for number, (question, answer, detail) in enumerate(topic_data["interviews"], start=1):
        desired = {
            "topic": topic, "question": question, "short_answer": answer, "detailed_answer": detail,
            "difficulty": tier, "question_type": INTERVIEW_QUESTION_TYPES[number % len(INTERVIEW_QUESTION_TYPES)],
            "programming_language": "Python", "code_example": "", "expected_output": "",
            "explanation": answer, "tags": ["python", topic.slug], "is_important": number <= 5,
            "display_order": number, "is_published": False, "created_by": created_by,
        }
        _plan_row(
            InterviewQuestion, interviews_qs, {"topic": topic, "display_order": number}, desired,
            ("question", "short_answer", "detailed_answer"),
            f"{topic.slug}: interview question {number}", report,
        )

    exercises_qs = topic.practice_exercises.select_for_update()
    for number, (title, problem, requirements, expected_output, solution) in enumerate(topic_data["exercises"], start=1):
        desired = {
            "topic": topic, "title": f"{topic.title}: {title}", "problem_statement": problem,
            "requirements": requirements, "difficulty": tier, "programming_language": "Python",
            "sample_input": "", "expected_output": expected_output,
            "hints": ["Trace one small input by hand.", "Run the solution and compare each output line."],
            "solution_code": solution,
            "solution_explanation": "The solution meets the stated requirements and produces the expected output.",
            "display_order": number, "is_published": False,
        }
        _plan_row(
            PracticeExercise, exercises_qs, {"topic": topic, "display_order": number}, desired,
            ("title", "problem_statement", "solution_code", "expected_output"),
            f"{topic.slug}: practice exercise {number}", report,
        )

    _apply_assessment(topic, topic_data, tier, report)


def _apply_assessment(topic, topic_data, tier, report):
    desired = {
        "topic": topic, "title": f"{topic.title}: knowledge check",
        "description": f"Check understanding of {topic.title} with ten topic-specific questions.",
        "passing_percentage": 80, "time_limit_minutes": 20, "max_attempts": None,
        "is_required": True, "shuffle_questions": True, "shuffle_options": True,
        "display_order": 1, "is_published": False,
    }
    assessment = _plan_row(
        Assessment, topic.assessments.select_for_update(), {"topic": topic, "display_order": 1},
        desired, ("title", "is_required"), f"{topic.slug}: assessment", report,
    )
    if assessment is None:
        return

    questions_qs = assessment.questions.select_for_update()
    for number, (question_text, snippet, correct, distractors, rationale) in enumerate(topic_data["mcqs"], start=1):
        correct_position = CORRECT_OPTION_POSITIONS[(number - 1) % len(CORRECT_OPTION_POSITIONS)]
        option_texts = list(distractors)
        option_texts.insert(correct_position, correct)

        desired_question = {
            "assessment": assessment, "question_text": question_text, "question_type": "SINGLE_CORRECT",
            "difficulty": tier, "programming_language": "Python", "code_snippet": snippet,
            "explanation": rationale, "marks": 1, "display_order": number, "is_active": True,
        }
        question = _plan_row(
            MCQQuestion, questions_qs, {"assessment": assessment, "display_order": number},
            desired_question, ("question_text", "explanation"), f"{topic.slug}: assessment question {number}", report,
        )
        if question is None:
            continue

        options_qs = question.options.select_for_update()
        for option_order, option_text in enumerate(option_texts):
            desired_option = {
                "question": question, "option_text": option_text,
                "is_correct": option_order == correct_position, "display_order": option_order,
            }
            _plan_row(
                MCQOption, options_qs, {"question": question, "display_order": option_order},
                desired_option, ("option_text", "is_correct"),
                f"{topic.slug}: assessment question {number} option {option_order + 1}", report,
            )


def _apply_projects(course, module_data, report):
    projects = module_data.get("projects") or []
    if not projects:
        return

    projects_qs = course.mini_projects.select_for_update()
    next_order = (course.mini_projects.aggregate(Max("display_order"))["display_order__max"] or 0) + 1
    for project in projects:
        slug = project["title"].lower().replace(" ", "-")
        desired = {
            "course": course, "topic": None, "title": project["title"], "slug": slug,
            "description": project.get("description", ""), "problem_statement": project["problem_statement"],
            "requirements": project.get("requirements", []), "technologies": project.get("technologies", ["Python"]),
            "instructions": project.get("instructions", ""), "expected_result": project.get("expected_result", ""),
            "difficulty": module_data["tier"], "estimated_duration": project.get("estimated_duration", 90),
            "display_order": next_order, "is_published": False,
        }
        row = _plan_row(
            MiniProject, projects_qs, {"course": course, "slug": slug}, desired,
            ("title", "problem_statement", "expected_result"), f"project '{project['title']}'", report,
        )
        if row is not None:
            next_order += 1

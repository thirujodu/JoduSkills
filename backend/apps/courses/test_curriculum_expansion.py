import copy
import subprocess
import sys
from io import StringIO
from unittest.mock import patch

from django.core.management import CommandError, call_command
from django.test import SimpleTestCase, TestCase

from apps.assessments.models import Assessment, MCQOption, MCQQuestion
from apps.courses.curriculum_expansion import run_expansion, validate_expansion_modules
from apps.courses.models import CodeExample, ContentBlock, Course, InterviewQuestion, Module, PracticeExercise, Topic
from apps.courses.python_curriculum_v1_1 import NEW_MODULES
from apps.projects.models import MiniProject


def _published_baseline():
    """Seed, revise, and publish the existing Python course exactly as production does."""
    call_command("seed_initial_curriculum", stdout=StringIO())
    call_command("seed_learning_content", stdout=StringIO())
    call_command("revise_python_curriculum", apply=True, stdout=StringIO())
    call_command("validate_publication", "python-programming", publish=True, stdout=StringIO())


def _resource_counts():
    return {
        "modules": Module.objects.count(),
        "topics": Topic.objects.count(),
        "content_blocks": ContentBlock.objects.count(),
        "code_examples": CodeExample.objects.count(),
        "interviews": InterviewQuestion.objects.count(),
        "exercises": PracticeExercise.objects.count(),
        "assessments": Assessment.objects.count(),
        "questions": MCQQuestion.objects.count(),
        "options": MCQOption.objects.count(),
        "projects": MiniProject.objects.count(),
    }


class AuthoredExpansionExampleTests(SimpleTestCase):
    """Every authored V1.1 example and exercise solution runs and matches its stored output."""

    def test_authored_examples_and_solutions_match_their_expected_output(self):
        sources = []
        for module in NEW_MODULES:
            for topic in module["topics"].values():
                sources.extend((item[0], item[1], item[2]) for item in topic["examples"])
                sources.extend((item[0], item[4], item[3]) for item in topic["exercises"])

        for label, source, expected_output in sources:
            with self.subTest(label=label):
                result = subprocess.run(
                    [sys.executable, "-I", "-c", source],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=5,
                    check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.rstrip("\r\n"), expected_output)
                self.assertEqual(result.stderr, "")


class CurriculumExpansionValidationTests(SimpleTestCase):
    def test_authored_pilot_data_is_valid(self):
        validate_expansion_modules(NEW_MODULES)

    def test_rejects_too_few_objectives(self):
        modules = copy.deepcopy(NEW_MODULES)
        topic = modules[0]["topics"]["handling-exceptions"]
        topic["objectives"] = topic["objectives"][:2]
        with self.assertRaises(CommandError):
            validate_expansion_modules(modules)

    def test_rejects_invalid_python_syntax_in_example(self):
        modules = copy.deepcopy(NEW_MODULES)
        topic = modules[0]["topics"]["handling-exceptions"]
        title, _source, output, explanation = topic["examples"][0]
        topic["examples"][0] = (title, "def broken(:\n    pass", output, explanation)
        with self.assertRaises(CommandError):
            validate_expansion_modules(modules)

    def test_rejects_duplicate_interview_questions(self):
        modules = copy.deepcopy(NEW_MODULES)
        topic = modules[0]["topics"]["handling-exceptions"]
        topic["interviews"][1] = topic["interviews"][0]
        with self.assertRaises(CommandError):
            validate_expansion_modules(modules)

    def test_rejects_invalid_tier(self):
        modules = copy.deepcopy(NEW_MODULES)
        modules[0]["tier"] = "EXPERT"
        with self.assertRaises(CommandError):
            validate_expansion_modules(modules)

    def test_rejects_duplicate_module_slug(self):
        modules = copy.deepcopy(NEW_MODULES) * 2
        with self.assertRaises(CommandError):
            validate_expansion_modules(modules)

    def test_rejects_mcq_with_fewer_than_four_distinct_options(self):
        modules = copy.deepcopy(NEW_MODULES)
        topic = modules[0]["topics"]["handling-exceptions"]
        question, snippet, correct, distractors, explanation = topic["mcqs"][0]
        topic["mcqs"][0] = (question, snippet, correct, [correct, distractors[1], distractors[2]], explanation)
        with self.assertRaises(CommandError):
            validate_expansion_modules(modules)

    def test_rejects_empty_module_list(self):
        with self.assertRaises(CommandError):
            validate_expansion_modules([])


class CurriculumExpansionApplyTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        _published_baseline()

    def setUp(self):
        self.course = Course.objects.get(slug="python-programming")

    def _existing_rows_snapshot(self):
        return {
            "course": (self.course.pk, self.course.status, self.course.published_at),
            "modules": list(
                Module.objects.filter(course=self.course)
                .order_by("id")
                .values_list("id", "slug", "title", "is_published", "display_order")
            ),
            "topics": list(
                Topic.objects.filter(module__course=self.course)
                .order_by("id")
                .values_list("id", "slug", "title", "is_published", "display_order")
            ),
            "counts": _resource_counts(),
        }

    def test_validate_only_and_preview_make_no_database_changes(self):
        before = _resource_counts()

        call_command("expand_python_curriculum", validate_only=True, stdout=StringIO())
        call_command("expand_python_curriculum", preview=True, stdout=StringIO())

        self.assertEqual(before, _resource_counts())
        self.course.refresh_from_db()
        self.assertEqual(self.course.status, Course.Status.PUBLISHED)

    def test_apply_adds_new_unpublished_content_without_touching_existing_course(self):
        before = self._existing_rows_snapshot()

        report = run_expansion("python-programming", NEW_MODULES, "apply")

        self.assertGreater(len(report.created), 0)
        self.assertEqual(report.conflicts, [])

        self.course.refresh_from_db()
        after = self._existing_rows_snapshot()
        self.assertEqual(before["course"], after["course"])
        # Every pre-existing module/topic row is untouched; `after` additionally
        # contains the newly created, unpublished module/topics.
        for row in before["modules"]:
            self.assertIn(row, after["modules"])
        for row in before["topics"]:
            self.assertIn(row, after["topics"])
        self.assertEqual(self.course.status, Course.Status.PUBLISHED)

        expected_module_slugs = [module_data["slug"] for module_data in NEW_MODULES]
        expected_topic_slugs = sorted(
            topic_slug for module_data in NEW_MODULES for topic_slug in module_data["topics"]
        )
        new_modules = Module.objects.filter(
            course=self.course, slug__in=expected_module_slugs
        ).order_by("display_order")
        self.assertEqual(new_modules.count(), len(expected_module_slugs))
        self.assertEqual(
            list(new_modules.values_list("display_order", flat=True)),
            list(range(4, 4 + len(expected_module_slugs))),
        )

        all_new_topics = []
        for new_module in new_modules:
            self.assertFalse(new_module.is_published)
            all_new_topics.extend(Topic.objects.filter(module=new_module))

        self.assertEqual(sorted(topic.slug for topic in all_new_topics), expected_topic_slugs)

        for topic in all_new_topics:
            self.assertFalse(topic.is_published)
            self.assertEqual(topic.content_blocks.count(), 13)
            self.assertEqual(topic.code_examples.count(), 3)
            self.assertEqual(topic.interview_questions.count(), 15)
            self.assertEqual(topic.practice_exercises.count(), 3)
            self.assertFalse(topic.content_blocks.filter(is_published=True).exists())
            self.assertFalse(topic.code_examples.filter(is_published=True).exists())
            self.assertFalse(topic.interview_questions.filter(is_published=True).exists())
            self.assertFalse(topic.practice_exercises.filter(is_published=True).exists())

            assessment = topic.assessments.get()
            self.assertFalse(assessment.is_published)
            self.assertTrue(assessment.is_required)
            questions = assessment.questions.order_by("display_order")
            self.assertEqual(questions.count(), 10)
            for question in questions:
                options = list(question.options.order_by("display_order"))
                self.assertEqual(len(options), 4)
                self.assertEqual(sum(option.is_correct for option in options), 1)
                self.assertEqual(len({option.option_text for option in options}), 4)

    def test_apply_is_idempotent(self):
        first_report = run_expansion("python-programming", NEW_MODULES, "apply")
        counts_after_first = _resource_counts()

        second_report = run_expansion("python-programming", NEW_MODULES, "apply")
        counts_after_second = _resource_counts()

        self.assertGreater(len(first_report.created), 0)
        self.assertEqual(second_report.created, [])
        self.assertEqual(second_report.conflicts, [])
        self.assertEqual(len(second_report.already), len(first_report.created))
        self.assertEqual(counts_after_first, counts_after_second)

    def test_command_line_interface_reports_summary_and_is_idempotent(self):
        out = StringIO()
        call_command("expand_python_curriculum", apply=True, stdout=out)
        self.assertIn("Summary: created=", out.getvalue())
        self.assertIn("Expansion applied.", out.getvalue())

        counts_after_first = _resource_counts()
        out_second = StringIO()
        call_command("expand_python_curriculum", apply=True, stdout=out_second)
        self.assertIn("Summary: created=0,", out_second.getvalue())
        self.assertEqual(counts_after_first, _resource_counts())

    def test_conflict_protects_an_existing_mismatched_module(self):
        Module.objects.create(
            course=self.course, slug="exception-handling",
            title="Administrator-renamed module", display_order=50, is_published=False,
        )

        report = run_expansion("python-programming", NEW_MODULES, "apply")

        self.assertEqual(len(report.conflicts), 1)
        self.assertIn("existing title differs", report.conflicts[0])
        module = Module.objects.get(course=self.course, slug="exception-handling")
        self.assertEqual(module.title, "Administrator-renamed module")
        self.assertFalse(Topic.objects.filter(module=module).exists())
        # The second, unrelated module is unaffected by the first module's conflict.
        self.assertTrue(Module.objects.filter(course=self.course, slug="file-handling").exists())

    def test_conflict_protects_an_already_published_module(self):
        Module.objects.create(
            course=self.course, slug="exception-handling",
            title="Exception Handling", display_order=50, is_published=True,
        )

        report = run_expansion("python-programming", NEW_MODULES, "apply")

        self.assertEqual(len(report.conflicts), 1)
        self.assertIn("already published", report.conflicts[0])
        self.assertFalse(Topic.objects.filter(module__slug="exception-handling").exists())

    def test_refuses_an_unknown_course(self):
        with self.assertRaises(CommandError):
            run_expansion("does-not-exist", NEW_MODULES, "apply")
        self.assertFalse(Module.objects.filter(slug="exception-handling").exists())

    def test_refuses_an_archived_course(self):
        self.course.status = Course.Status.ARCHIVED
        self.course.save(update_fields=["status"])

        with self.assertRaises(CommandError):
            run_expansion("python-programming", NEW_MODULES, "apply")
        self.assertFalse(Module.objects.filter(slug="exception-handling").exists())

    def test_apply_is_transactional_and_rolls_back_on_a_mid_run_failure(self):
        before = _resource_counts()
        before_module_exists = Module.objects.filter(
            course=self.course, slug__in=["exception-handling", "file-handling"]
        ).exists()
        self.assertFalse(before_module_exists)

        with patch(
            "apps.courses.curriculum_expansion.MCQOption.objects.create",
            side_effect=RuntimeError("simulated failure mid-expansion"),
        ):
            with self.assertRaises(RuntimeError):
                run_expansion("python-programming", NEW_MODULES, "apply")

        self.assertEqual(before, _resource_counts())
        self.assertFalse(
            Module.objects.filter(course=self.course, slug__in=["exception-handling", "file-handling"]).exists()
        )


class CurriculumExpansionProjectSupportTests(TestCase):
    """The optional per-module project path, not exercised by the current pilot data."""

    @classmethod
    def setUpTestData(cls):
        _published_baseline()

    def setUp(self):
        self.course = Course.objects.get(slug="python-programming")

    def test_apply_creates_an_optional_module_project(self):
        modules = copy.deepcopy(NEW_MODULES)
        modules[0]["projects"] = [{
            "title": "File-Backed Notes App",
            "description": "A small command-line notes app that persists entries to a text file.",
            "problem_statement": "Build a program that appends a note to a file and reprints every saved note.",
            "requirements": ["Persist notes between calls", "Handle a missing notes file"],
            "expected_result": "Every saved note is printed in the order it was added.",
        }]

        report = run_expansion("python-programming", modules, "apply")

        self.assertIn("project 'File-Backed Notes App'", report.created)
        project = MiniProject.objects.get(course=self.course, slug="file-backed-notes-app")
        self.assertFalse(project.is_published)
        self.assertEqual(project.difficulty, "INTERMEDIATE")

        second_report = run_expansion("python-programming", modules, "apply")
        self.assertNotIn("project 'File-Backed Notes App'", second_report.created)
        self.assertEqual(MiniProject.objects.filter(course=self.course, slug="file-backed-notes-app").count(), 1)

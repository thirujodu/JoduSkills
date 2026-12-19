import subprocess
import sys
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command, CommandError
from django.test import SimpleTestCase, TestCase

from apps.assessments.models import AssessmentAttempt, MCQOption, MCQQuestion
from apps.assessments.services import build_assessment_snapshot, takeable_attempt_payload
from apps.courses.models import (
    CodeExample,
    ContentBlock,
    Course,
    InterviewQuestion,
    PracticeExercise,
    Topic,
)
from apps.courses.python_curriculum import TOPICS
from apps.courses.services import validate_course_draft_readiness
from apps.projects.models import MiniProject


class AuthoredPythonExampleTests(SimpleTestCase):
    def test_authored_examples_and_solutions_match_their_expected_output(self):
        sources = []
        for topic in TOPICS.values():
            sources.extend((item[0], item[1], item[2]) for item in topic["examples"])
            sources.extend((item[0], item[4], item[3]) for item in topic["exercises"])

        for label, source, expected_output in sources:
            with self.subTest(label=label):
                result = subprocess.run(
                    [sys.executable, "-I", "-c", source],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=3,
                    check=False,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.rstrip("\r\n"), expected_output)
                self.assertEqual(result.stderr, "")


class PythonCurriculumRevisionTests(TestCase):
    def setUp(self):
        call_command("seed_initial_curriculum", stdout=StringIO())
        call_command("seed_learning_content", stdout=StringIO())
        self.course = Course.objects.get(slug="python-programming")
        self.topic = Topic.objects.get(slug="welcome-to-python")

    def test_validate_and_preview_are_read_only(self):
        original = {
            "blocks": ContentBlock.objects.count(),
            "examples": CodeExample.objects.count(),
            "interviews": InterviewQuestion.objects.count(),
            "exercises": PracticeExercise.objects.count(),
            "questions": MCQQuestion.objects.count(),
            "options": MCQOption.objects.count(),
            "projects": MiniProject.objects.count(),
        }

        call_command("revise_python_curriculum", validate_only=True, stdout=StringIO())
        call_command("revise_python_curriculum", preview=True, stdout=StringIO())

        self.assertEqual(original, {
            "blocks": ContentBlock.objects.count(),
            "examples": CodeExample.objects.count(),
            "interviews": InterviewQuestion.objects.count(),
            "exercises": PracticeExercise.objects.count(),
            "questions": MCQQuestion.objects.count(),
            "options": MCQOption.objects.count(),
            "projects": MiniProject.objects.count(),
        })

    def test_apply_preserves_ids_revises_content_and_is_idempotent(self):
        block = self.topic.content_blocks.get(heading="Learning objectives")
        example = self.topic.code_examples.get()
        interview = self.topic.interview_questions.get(display_order=1)
        exercise = self.topic.practice_exercises.get(display_order=1)
        assessment = self.topic.assessments.get()
        question_ids = list(assessment.questions.order_by("display_order").values_list("id", flat=True))
        option_ids = list(
            MCQOption.objects.filter(question__assessment=assessment)
            .order_by("question__display_order", "display_order")
            .values_list("id", flat=True)
        )
        project = self.course.mini_projects.get(title="Study Goal Tracker")

        call_command("revise_python_curriculum", apply=True, stdout=StringIO())

        block.refresh_from_db()
        example.refresh_from_db()
        interview.refresh_from_db()
        exercise.refresh_from_db()
        assessment.refresh_from_db()
        project.refresh_from_db()
        self.assertEqual(block.block_type, ContentBlock.BlockType.NUMBERED_LIST)
        self.assertEqual(example.pk, self.topic.code_examples.get(display_order=1).pk)
        self.assertNotIn("interview concept", interview.question)
        self.assertNotIn(": practice 1", exercise.title)
        self.assertTrue(assessment.shuffle_questions)
        self.assertTrue(assessment.shuffle_options)
        self.assertEqual(question_ids, list(assessment.questions.order_by("display_order").values_list("id", flat=True)))
        self.assertEqual(
            option_ids,
            list(
                MCQOption.objects.filter(question__assessment=assessment)
                .order_by("question__display_order", "display_order")
                .values_list("id", flat=True)
            ),
        )
        self.assertIn("weekly goal", project.problem_statement)
        self.assertEqual(self.course.status, Course.Status.DRAFT)
        self.assertEqual(self.topic.content_blocks.count(), 11)
        self.assertEqual(self.topic.code_examples.count(), 3)
        self.assertEqual(self.topic.interview_questions.count(), 15)
        self.assertEqual(self.topic.practice_exercises.count(), 3)
        self.assertFalse(self.topic.content_blocks.filter(is_published=True).exists())
        self.assertFalse(self.topic.code_examples.filter(is_published=True).exists())

        call_command("revise_python_curriculum", apply=True, stdout=StringIO())
        self.assertEqual(self.topic.content_blocks.count(), 11)
        self.assertEqual(self.topic.code_examples.count(), 3)
        self.assertEqual(self.topic.interview_questions.count(), 15)
        self.assertEqual(self.topic.practice_exercises.count(), 3)
        self.assertEqual(MCQQuestion.objects.filter(assessment=assessment).count(), 10)
        self.assertEqual(MCQOption.objects.filter(question__assessment=assessment).count(), 40)

    def test_admin_edits_and_attempt_history_are_preserved(self):
        interview = self.topic.interview_questions.get(display_order=1)
        interview.short_answer = "Administrator-authored answer remains unchanged."
        interview.save(update_fields=["short_answer", "updated_at"])
        assessment = self.topic.assessments.get()
        first_question = assessment.questions.get(display_order=1)
        snapshot = {"questions": [{"question_id": str(first_question.pk), "question_text": "Snapshot remains unchanged"}]}
        attempt = AssessmentAttempt.objects.create(
            student=get_user_model().objects.create_user(
                username="curriculum-history-student",
                email="curriculum-history@example.com",
                password="test-password",
            ),
            assessment=assessment,
            attempt_number=1,
            passing_percentage_snapshot=80,
            question_snapshot=snapshot,
        )
        assessment_before = (assessment.description, assessment.shuffle_options)
        question_before = first_question.question_text

        call_command("revise_python_curriculum", apply=True, stdout=StringIO(), stderr=StringIO())

        interview.refresh_from_db()
        assessment.refresh_from_db()
        attempt.refresh_from_db()
        first_question.refresh_from_db()
        self.assertEqual(interview.short_answer, "Administrator-authored answer remains unchanged.")
        self.assertEqual((assessment.description, assessment.shuffle_options), assessment_before)
        self.assertEqual(first_question.question_text, question_before)
        self.assertEqual(attempt.question_snapshot, snapshot)
        self.assertEqual(AssessmentAttempt.objects.filter(assessment=assessment).count(), 1)

    def test_shuffled_snapshot_keeps_correct_option_identity_private(self):
        call_command("revise_python_curriculum", apply=True, stdout=StringIO())
        assessment = self.topic.assessments.get()
        snapshot = build_assessment_snapshot(assessment)

        for item in snapshot["questions"]:
            question = MCQQuestion.objects.get(pk=item["question_id"])
            correct_option = question.options.get(is_correct=True)
            self.assertEqual(item["correct_option_id"], str(correct_option.pk))
            self.assertIn(
                {"option_id": str(correct_option.pk), "option_text": correct_option.option_text},
                item["options"],
            )

        student = get_user_model().objects.create_user(
            username="curriculum-snapshot-student",
            email="curriculum-snapshot@example.com",
            password="test-password",
        )
        attempt = AssessmentAttempt.objects.create(
            student=student,
            assessment=assessment,
            attempt_number=1,
            passing_percentage_snapshot=80,
            question_snapshot=snapshot,
        )
        payload = takeable_attempt_payload(attempt)
        serialized = str(payload)
        self.assertNotIn("correct_option_id", serialized)
        self.assertNotIn("is_correct", serialized)

    def test_generic_publication_validation_checks_assessment_integrity(self):
        call_command("revise_python_curriculum", apply=True, stdout=StringIO())
        self.assertTrue(validate_course_draft_readiness(self.course))

        assessment = self.topic.assessments.get()
        MCQOption.objects.filter(question__assessment=assessment).update(is_correct=False)
        for question in assessment.questions.all():
            question.options.filter(display_order=1).update(is_correct=True)

        self.assertTrue(validate_course_draft_readiness(self.course))

        question = assessment.questions.first()
        question.options.filter(display_order=1).update(is_correct=False)
        with self.assertRaises(ValidationError):
            validate_course_draft_readiness(self.course)

    def test_published_course_cannot_be_revised(self):
        self.course.status = Course.Status.PUBLISHED
        self.course.save(update_fields=["status", "published_at", "updated_at"])

        with self.assertRaises(CommandError):
            call_command("revise_python_curriculum", apply=True, stdout=StringIO())

        self.assertEqual(self.topic.content_blocks.count(), 9)

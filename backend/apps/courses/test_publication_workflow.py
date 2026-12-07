from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command, CommandError
from django.test import TestCase
from rest_framework.test import APIClient

from apps.assessments.models import Assessment, MCQOption
from apps.courses.models import (
    CodeExample,
    ContentBlock,
    Course,
    InterviewQuestion,
    PracticeExercise,
    StudyMaterial,
    Topic,
)
from apps.learning.models import Enrollment
from apps.projects.models import MiniProject


class PythonCoursePublicationWorkflowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_initial_curriculum", stdout=StringIO())
        call_command("seed_learning_content", stdout=StringIO())
        call_command("revise_python_curriculum", apply=True, stdout=StringIO())
        cls.student = get_user_model().objects.create_user(
            username="publication-workflow-student",
            email="publication-workflow-student@example.com",
            password="test-password",
        )

    def setUp(self):
        self.course = Course.objects.get(slug="python-programming")
        self.topics = Topic.objects.filter(module__course=self.course)

    def test_complete_unpublished_course_passes_draft_readiness(self):
        output = StringIO()

        call_command(
            "validate_publication",
            self.course.slug,
            stdout=output,
            stderr=StringIO(),
        )

        self.assertIn("Draft publication readiness passed.", output.getvalue())
        self.assertIn(
            "modules=3, topics=9, content_blocks=99, code_examples=27, "
            "interview_questions=135, practice_exercises=27, "
            "required_assessments=9, mcqs=90, options=360, "
            "study_materials=0, mini_projects=3",
            output.getvalue(),
        )
        self.assertEqual(self.course.status, Course.Status.DRAFT)
        self.assertIsNone(self.course.published_at)
        self.assertFalse(self.course.modules.filter(is_published=True).exists())
        self.assertFalse(self.topics.filter(is_published=True).exists())
        self.assertFalse(self.client.get("/api/v1/courses/").json()["results"])

    def test_dry_run_does_not_change_publication_flags(self):
        before = self.publication_flags()

        call_command(
            "validate_publication",
            self.course.slug,
            stdout=StringIO(),
            stderr=StringIO(),
        )

        self.assertEqual(before, self.publication_flags())
        self.course.refresh_from_db()
        self.assertEqual(self.course.status, Course.Status.DRAFT)
        self.assertIsNone(self.course.published_at)

    def test_invalid_draft_content_fails_without_publishing(self):
        assessment = Assessment.objects.filter(
            topic__in=self.topics,
            is_required=True,
        ).first()
        question = assessment.questions.filter(is_active=True).first()
        question.options.update(is_correct=False)

        with self.assertRaises(CommandError):
            call_command(
                "validate_publication",
                self.course.slug,
                stdout=StringIO(),
                stderr=StringIO(),
            )
        with self.assertRaises(CommandError):
            call_command(
                "validate_publication",
                self.course.slug,
                publish=True,
                stdout=StringIO(),
                stderr=StringIO(),
            )

        self.assertEqual(self.publication_flags(), {
            "course": Course.Status.DRAFT,
            "modules": 0,
            "topics": 0,
            "blocks": 0,
            "examples": 0,
            "interviews": 0,
            "exercises": 0,
            "assessments": 0,
            "materials": 0,
            "projects": 0,
        })

    def test_published_hierarchy_validation_rejects_unpublished_flags(self):
        from apps.courses.services import validate_published_course_hierarchy

        with self.assertRaises(ValidationError):
            validate_published_course_hierarchy(self.course)

    def test_publication_is_atomic_and_leaves_excluded_drafts_unpublished(self):
        topic = Topic.objects.get(slug="welcome-to-python")
        creator = self.course.created_by
        edited_example = topic.code_examples.get(display_order=1)
        edited_explanation = "Administrator-reviewed explanation preserved during publication."
        edited_example.explanation = edited_explanation
        edited_example.save(update_fields=["explanation", "updated_at"])
        excluded_block = ContentBlock.objects.create(
            topic=topic,
            block_type=ContentBlock.BlockType.PARAGRAPH,
            body="An intentionally excluded draft block.",
            display_order=99,
            created_by=creator,
        )
        excluded_example = CodeExample.objects.create(
            topic=topic,
            title="Excluded draft example",
            source_code="print('draft')",
            display_order=99,
        )
        excluded_interview = InterviewQuestion.objects.create(
            topic=topic,
            question="An intentionally excluded draft interview question?",
            short_answer="A draft answer.",
            display_order=99,
            created_by=creator,
        )
        excluded_exercise = PracticeExercise.objects.create(
            topic=topic,
            title="Excluded draft exercise",
            problem_statement="An intentionally excluded draft exercise.",
            display_order=99,
        )
        excluded_assessment = Assessment.objects.create(
            topic=topic,
            title="Excluded optional draft assessment",
            is_required=False,
            display_order=99,
        )
        excluded_material = StudyMaterial.objects.create(
            topic=topic,
            title="Optional material without a file",
            resource_type=StudyMaterial.ResourceType.PDF,
            display_order=99,
        )
        excluded_project = MiniProject.objects.create(
            course=self.course,
            title="Excluded draft project",
            slug="excluded-draft-project",
            problem_statement="An intentionally excluded draft project.",
            display_order=99,
        )

        call_command(
            "validate_publication",
            self.course.slug,
            publish=True,
            stdout=StringIO(),
            stderr=StringIO(),
        )

        self.course.refresh_from_db()
        self.assertEqual(self.course.status, Course.Status.PUBLISHED)
        self.assertIsNotNone(self.course.published_at)
        self.assertEqual(self.course.modules.filter(is_published=True).count(), 3)
        self.assertEqual(self.topics.filter(is_published=True).count(), 9)
        self.assertEqual(ContentBlock.objects.filter(topic__in=self.topics, is_published=True).count(), 99)
        self.assertEqual(CodeExample.objects.filter(topic__in=self.topics, is_published=True).count(), 27)
        self.assertEqual(InterviewQuestion.objects.filter(topic__in=self.topics, is_published=True).count(), 135)
        self.assertEqual(PracticeExercise.objects.filter(topic__in=self.topics, is_published=True).count(), 27)
        self.assertEqual(Assessment.objects.filter(topic__in=self.topics, is_published=True).count(), 9)
        self.assertEqual(self.course.mini_projects.filter(is_published=True).count(), 3)
        edited_example.refresh_from_db()
        self.assertEqual(edited_example.explanation, edited_explanation)
        self.assertFalse(excluded_block.is_published)
        self.assertFalse(excluded_example.is_published)
        self.assertFalse(excluded_interview.is_published)
        self.assertFalse(excluded_exercise.is_published)
        self.assertFalse(excluded_assessment.is_published)
        self.assertFalse(excluded_material.is_published)
        self.assertFalse(excluded_project.is_published)

        response = self.client.get("/api/v1/courses/")
        self.assertIn(
            self.course.slug,
            [course["slug"] for course in response.json()["results"]],
        )

        Enrollment.objects.create(student=self.student, course=self.course)
        client = APIClient()
        client.force_authenticate(self.student)
        locked_topic = Topic.objects.get(slug="first-python-program")
        response = client.get(f"/api/v1/topics/{locked_topic.pk}/content/")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "TOPIC_LOCKED")

    def test_failed_final_validation_rolls_back_the_publication(self):
        with patch(
            "apps.courses.management.commands.validate_publication."
            "validate_published_course_hierarchy",
            side_effect=ValidationError("Forced final hierarchy failure."),
        ):
            with self.assertRaises(CommandError):
                call_command(
                    "validate_publication",
                    self.course.slug,
                    publish=True,
                    stdout=StringIO(),
                    stderr=StringIO(),
                )

        self.assertEqual(self.publication_flags(), {
            "course": Course.Status.DRAFT,
            "modules": 0,
            "topics": 0,
            "blocks": 0,
            "examples": 0,
            "interviews": 0,
            "exercises": 0,
            "assessments": 0,
            "materials": 0,
            "projects": 0,
        })

    def publication_flags(self):
        return {
            "course": self.course.status,
            "modules": self.course.modules.filter(is_published=True).count(),
            "topics": self.topics.filter(is_published=True).count(),
            "blocks": ContentBlock.objects.filter(topic__in=self.topics, is_published=True).count(),
            "examples": CodeExample.objects.filter(topic__in=self.topics, is_published=True).count(),
            "interviews": InterviewQuestion.objects.filter(topic__in=self.topics, is_published=True).count(),
            "exercises": PracticeExercise.objects.filter(topic__in=self.topics, is_published=True).count(),
            "assessments": Assessment.objects.filter(topic__in=self.topics, is_published=True).count(),
            "materials": StudyMaterial.objects.filter(topic__in=self.topics, is_published=True).count(),
            "projects": self.course.mini_projects.filter(is_published=True).count(),
        }

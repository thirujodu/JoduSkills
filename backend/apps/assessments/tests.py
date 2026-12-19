from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from apps.assessments.models import (
    Assessment,
    AssessmentAttempt,
    AssessmentResponse,
    GuestAssessmentAttempt,
    MCQOption,
    MCQQuestion,
)
from apps.assessments.services import validate_assessment_publication
from apps.courses.models import (
    Category, CodeExample, ContentBlock, Course, InterviewQuestion, Module,
    PracticeExercise, StudyMaterial, Topic,
)


class AssessmentModelTests(TestCase):
    def setUp(self):
        self.student = get_user_model().objects.create_user(
            username="student",
            email="student@example.com",
            password="test-password",
        )
        category = Category.objects.create(name="Programming", slug="programming")
        course = Course.objects.create(
            category=category,
            title="Python",
            slug="python",
            short_description="Learn Python.",
            created_by=self.student,
        )
        module = Module.objects.create(course=course, title="Basics", slug="basics")
        topic = Topic.objects.create(module=module, title="Variables", slug="variables")
        self.assessment = Assessment.objects.create(topic=topic, title="Variables check")

    def test_passing_percentage_validation(self):
        self.assessment.passing_percentage = 101
        with self.assertRaises(ValidationError):
            self.assessment.full_clean()

    def test_positive_question_marks(self):
        question = MCQQuestion(
            assessment=self.assessment,
            question_text="What is a variable?",
            marks=0,
        )
        with self.assertRaises(ValidationError):
            question.full_clean()

    def test_option_integrity_requires_two_options_and_one_correct(self):
        question = MCQQuestion.objects.create(
            assessment=self.assessment,
            question_text="What is a variable?",
            marks=1,
        )
        MCQOption.objects.create(question=question, option_text="A name", is_correct=True)
        MCQOption.objects.create(question=question, option_text="A file", is_correct=False)
        self.assertTrue(validate_assessment_publication(self.assessment))

        question.options.filter(is_correct=True).update(is_correct=False)
        with self.assertRaises(Exception):
            validate_assessment_publication(self.assessment)

    def test_attempt_history_preserved_and_unique(self):
        attempt = AssessmentAttempt.objects.create(
            student=self.student,
            assessment=self.assessment,
            attempt_number=1,
            passing_percentage_snapshot=80,
            question_snapshot={"1": {"text": "Question"}},
        )
        AssessmentResponse.objects.create(
            attempt=attempt,
            question_snapshot_reference="1",
            selected_option_snapshot_reference="a",
            is_correct=True,
            marks_awarded=1,
        )
        with self.assertRaises(Exception):
            AssessmentAttempt.objects.create(
                student=self.student,
                assessment=self.assessment,
                attempt_number=1,
                passing_percentage_snapshot=80,
                question_snapshot={},
            )


class AssessmentApiTests(TransactionTestCase):
    def setUp(self):
        from rest_framework.test import APIClient

        self.client = APIClient()
        self.student = get_user_model().objects.create_user(
            username="assessment-user",
            email="assessment-user@example.com",
            password="test-password",
        )
        category = Category.objects.create(name="Programming", slug="programming-api", is_active=True)
        course = Course.objects.create(
            category=category,
            title="Python",
            slug="python-api",
            short_description="Learn Python.",
            description="A complete course.",
            status=Course.Status.PUBLISHED,
            created_by=self.student,
        )
        module = Module.objects.create(course=course, title="Basics", slug="basics", is_published=True)
        topic = Topic.objects.create(
            module=module,
            title="Variables",
            slug="variables",
            display_order=1,
            is_published=True,
        )
        next_module = Module.objects.create(
            course=course,
            title="Next module",
            slug="next-module",
            display_order=2,
            is_published=True,
        )
        self.next_topic = Topic.objects.create(
            module=next_module,
            title="Next topic",
            slug="next-topic",
            display_order=1,
            is_published=True,
        )
        self.topic = topic
        self.assessment = Assessment.objects.create(
            topic=topic,
            title="Variables check",
            passing_percentage=80,
            is_required=True,
            is_published=True,
        )
        self.question = MCQQuestion.objects.create(
            assessment=self.assessment,
            question_text="What is a variable?",
            marks=1,
            is_active=True,
        )
        self.correct = MCQOption.objects.create(
            question=self.question,
            option_text="A named value",
            is_correct=True,
        )
        self.incorrect = MCQOption.objects.create(
            question=self.question,
            option_text="A file",
            is_correct=False,
        )
        self.client.force_authenticate(self.student)

        from apps.learning.models import Enrollment
        Enrollment.objects.create(student=self.student, course=course)

    def test_guest_practice_attempt_is_rejected_for_paid_courses(self):
        paid_course = Course.objects.create(
            category=self.topic.module.course.category,
            title="Paid course",
            slug="paid-assessment-course",
            short_description="A paid course.",
            description="Published paid course.",
            status=Course.Status.PUBLISHED,
            is_free=False,
            created_by=self.student,
        )
        module = Module.objects.create(
            course=paid_course,
            title="Basics",
            slug="paid-assessment-module",
            is_published=True,
        )
        topic = Topic.objects.create(
            module=module,
            title="Variables",
            slug="paid-assessment-topic",
            is_published=True,
        )
        assessment = Assessment.objects.create(
            topic=topic,
            title="Paid practice",
            is_published=True,
        )

        response = self.client.post(
            f"/api/v1/guest/assessments/{assessment.id}/start/",
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "ENROLLMENT_REQUIRED")
        self.assertFalse(GuestAssessmentAttempt.objects.filter(assessment=assessment).exists())

    def test_attempt_start_and_passed_submission(self):
        started = self.client.post(
            f"/api/v1/assessments/{self.assessment.id}/start/",
            {},
            format="json",
        )
        self.assertEqual(started.status_code, 201)
        self.assertNotIn("correct_option_id", str(started.json()))
        attempt_id = started.json()["id"]

        submitted = self.client.post(
            f"/api/v1/assessment-attempts/{attempt_id}/submit/",
            {
                "answers": [{
                    "question_id": str(self.question.id),
                    "selected_option_id": str(self.correct.id),
                }]
            },
            format="json",
        )
        self.assertEqual(submitted.status_code, 200)
        self.assertTrue(submitted.json()["is_passed"])
        self.assertTrue(submitted.json()["topic_completed"])
        self.assertEqual(submitted.json()["next_topic"]["topic_id"], self.next_topic.id)

        result = self.client.get(
            f"/api/v1/assessment-attempts/{attempt_id}/result/"
        )
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["correct_answers"], 1)

    def test_incomplete_submission_is_rejected(self):
        started = self.client.post(
            f"/api/v1/assessments/{self.assessment.id}/start/",
            {},
            format="json",
        )
        attempt_id = started.json()["id"]
        submitted = self.client.post(
            f"/api/v1/assessment-attempts/{attempt_id}/submit/",
            {"answers": []},
            format="json",
        )
        self.assertEqual(submitted.status_code, 400)

    def test_forged_result_fields_and_failed_assessment_do_not_unlock_next_topic(self):
        started = self.client.post(
            f"/api/v1/assessments/{self.assessment.id}/start/",
            {},
            format="json",
        )
        attempt_id = started.json()["id"]
        submitted = self.client.post(
            f"/api/v1/assessment-attempts/{attempt_id}/submit/",
            {
                "answers": [{
                    "question_id": str(self.question.id),
                    "selected_option_id": str(self.incorrect.id),
                }],
                "obtained_marks": 999,
                "percentage": 100,
                "is_passed": True,
                "topic_completed": True,
            },
            format="json",
        )

        self.assertEqual(submitted.status_code, 200)
        self.assertFalse(submitted.json()["is_passed"])
        self.assertFalse(submitted.json()["topic_completed"])
        self.assertIsNone(submitted.json()["next_topic"])
        locked_content = self.client.get(
            f"/api/v1/topics/{self.next_topic.id}/content/"
        )
        self.assertEqual(locked_content.status_code, 403)
        self.assertEqual(locked_content.json()["code"], "TOPIC_LOCKED")

        duplicate = self.client.post(
            f"/api/v1/assessment-attempts/{attempt_id}/submit/",
            {"answers": []},
            format="json",
        )
        self.assertEqual(duplicate.status_code, 400)
        self.assertEqual(AssessmentResponse.objects.filter(attempt_id=attempt_id).count(), 1)

    def test_locked_topic_resources_require_sequential_access(self):
        resource_paths = [
            f"/api/v1/topics/{self.next_topic.id}/",
            f"/api/v1/topics/{self.next_topic.id}/content/",
            f"/api/v1/topics/{self.next_topic.id}/examples/",
            f"/api/v1/topics/{self.next_topic.id}/interview-questions/",
            f"/api/v1/topics/{self.next_topic.id}/exercises/",
            f"/api/v1/topics/{self.next_topic.id}/materials/",
            f"/api/v1/topics/{self.next_topic.id}/assessments/",
        ]

        for path in resource_paths:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 403)
                self.assertEqual(response.json()["code"], "TOPIC_LOCKED")

    def test_unpublished_learning_resources_are_not_exposed(self):
        ContentBlock.objects.create(
            topic=self.topic,
            block_type=ContentBlock.BlockType.PARAGRAPH,
            body="Draft lesson text.",
            created_by=self.student,
        )
        CodeExample.objects.create(
            topic=self.topic,
            title="Draft example",
            source_code="print('draft')",
        )
        InterviewQuestion.objects.create(
            topic=self.topic,
            question="Draft question?",
            short_answer="Draft answer.",
            created_by=self.student,
        )
        PracticeExercise.objects.create(
            topic=self.topic,
            title="Draft exercise",
            problem_statement="Draft exercise instructions.",
        )
        material = StudyMaterial.objects.create(
            topic=self.topic,
            title="Draft material",
            resource_type=StudyMaterial.ResourceType.PDF,
        )
        unpublished_assessment = Assessment.objects.create(
            topic=self.topic,
            title="Draft assessment",
            is_published=False,
        )

        for resource in ("content", "examples", "interview-questions", "exercises", "materials"):
            with self.subTest(resource=resource):
                response = self.client.get(f"/api/v1/topics/{self.topic.id}/{resource}/")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json(), [])

        assessments = self.client.get(f"/api/v1/topics/{self.topic.id}/assessments/")
        self.assertEqual(assessments.status_code, 200)
        self.assertEqual([item["id"] for item in assessments.json()], [self.assessment.id])
        self.assertNotIn(unpublished_assessment.id, [item["id"] for item in assessments.json()])

        download = self.client.get(f"/api/v1/materials/{material.id}/download/")
        self.assertEqual(download.status_code, 404)

    def test_duplicate_answers_and_invalid_options_are_rejected(self):
        started = self.client.post(
            f"/api/v1/assessments/{self.assessment.id}/start/",
            {},
            format="json",
        )
        attempt_id = started.json()["id"]
        answer = {
            "question_id": str(self.question.id),
            "selected_option_id": str(self.correct.id),
        }
        duplicate = self.client.post(
            f"/api/v1/assessment-attempts/{attempt_id}/submit/",
            {"answers": [answer, answer]},
            format="json",
        )
        self.assertEqual(duplicate.status_code, 400)
        self.assertEqual(duplicate.json()["code"], "DUPLICATE_ANSWER")

        invalid_option = self.client.post(
            f"/api/v1/assessment-attempts/{attempt_id}/submit/",
            {
                "answers": [{
                    "question_id": str(self.question.id),
                    "selected_option_id": "999999",
                }]
            },
            format="json",
        )
        self.assertEqual(invalid_option.status_code, 400)
        self.assertEqual(invalid_option.json()["code"], "INVALID_OPTION")

    def test_attempts_are_private_to_the_student(self):
        started = self.client.post(
            f"/api/v1/assessments/{self.assessment.id}/start/",
            {},
            format="json",
        )
        attempt_id = started.json()["id"]
        other_student = get_user_model().objects.create_user(
            username="other-assessment-user",
            email="other-assessment-user@example.com",
            password="test-password",
        )
        self.client.force_authenticate(other_student)

        detail = self.client.get(f"/api/v1/assessment-attempts/{attempt_id}/")
        result = self.client.get(f"/api/v1/assessment-attempts/{attempt_id}/result/")
        submitted = self.client.post(
            f"/api/v1/assessment-attempts/{attempt_id}/submit/",
            {"answers": []},
            format="json",
        )

        self.assertEqual(detail.status_code, 404)
        self.assertEqual(result.status_code, 404)
        self.assertEqual(submitted.status_code, 404)

    def test_all_required_assessments_must_be_passed(self):
        second_assessment = Assessment.objects.create(
            topic=self.topic,
            title="Second required check",
            passing_percentage=80,
            is_required=True,
            is_published=True,
        )
        second_question = MCQQuestion.objects.create(
            assessment=second_assessment,
            question_text="Which option is correct?",
            marks=1,
            is_active=True,
        )
        second_correct = MCQOption.objects.create(
            question=second_question,
            option_text="Correct",
            is_correct=True,
        )
        MCQOption.objects.create(
            question=second_question,
            option_text="Incorrect",
            is_correct=False,
        )

        first_attempt = self.client.post(
            f"/api/v1/assessments/{self.assessment.id}/start/",
            {},
            format="json",
        ).json()
        first_result = self.client.post(
            f"/api/v1/assessment-attempts/{first_attempt['id']}/submit/",
            {"answers": [{
                "question_id": str(self.question.id),
                "selected_option_id": str(self.correct.id),
            }]},
            format="json",
        )
        self.assertTrue(first_result.json()["is_passed"])
        self.assertFalse(first_result.json()["topic_completed"])

        second_attempt = self.client.post(
            f"/api/v1/assessments/{second_assessment.id}/start/",
            {},
            format="json",
        ).json()
        second_result = self.client.post(
            f"/api/v1/assessment-attempts/{second_attempt['id']}/submit/",
            {"answers": [{
                "question_id": str(second_question.id),
                "selected_option_id": str(second_correct.id),
            }]},
            format="json",
        )
        self.assertTrue(second_result.json()["is_passed"])
        self.assertTrue(second_result.json()["topic_completed"])

    def test_attempt_limit_and_expiration_are_enforced(self):
        self.assessment.max_attempts = 1
        self.assessment.time_limit_minutes = 1
        self.assessment.save(update_fields=["max_attempts", "time_limit_minutes", "updated_at"])
        started = self.client.post(
            f"/api/v1/assessments/{self.assessment.id}/start/",
            {},
            format="json",
        ).json()
        AssessmentAttempt.objects.filter(pk=started["id"]).update(
            started_at=timezone.now() - timedelta(minutes=2),
        )
        expired = self.client.post(
            f"/api/v1/assessment-attempts/{started['id']}/submit/",
            {"answers": [{
                "question_id": str(self.question.id),
                "selected_option_id": str(self.correct.id),
            }]},
            format="json",
        )
        self.assertEqual(expired.status_code, 400)
        self.assertEqual(expired.json()["code"], "ATTEMPT_EXPIRED")
        limited = self.client.post(
            f"/api/v1/assessments/{self.assessment.id}/start/",
            {},
            format="json",
        )
        self.assertEqual(limited.status_code, 409)

    def test_historical_result_uses_the_attempt_snapshot(self):
        started = self.client.post(
            f"/api/v1/assessments/{self.assessment.id}/start/",
            {},
            format="json",
        ).json()
        self.question.question_text = "Edited after the attempt started"
        self.question.explanation = "Edited explanation"
        self.question.save(update_fields=["question_text", "explanation", "updated_at"])
        submitted = self.client.post(
            f"/api/v1/assessment-attempts/{started['id']}/submit/",
            {"answers": [{
                "question_id": str(self.question.id),
                "selected_option_id": str(self.correct.id),
            }]},
            format="json",
        )
        self.assertEqual(submitted.status_code, 200)

        result = self.client.get(
            f"/api/v1/assessment-attempts/{started['id']}/result/"
        )
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["question_results"][0]["question_text"], "What is a variable?")
        self.assertNotEqual(result.json()["question_results"][0]["explanation"], "Edited explanation")

    def test_guest_practice_grades_server_side_without_creating_official_progress(self):
        from rest_framework.test import APIClient

        guest_client = APIClient()
        started = guest_client.post(
            f"/api/v1/guest/assessments/{self.assessment.id}/start/",
            {},
            format="json",
        )
        self.assertEqual(started.status_code, 201)
        self.assertNotIn("correct_option_id", str(started.json()))
        self.assertEqual(started.json()["practice_mode"], "guest")

        submitted = guest_client.post(
            f"/api/v1/guest/assessment-attempts/{started.json()['token']}/submit/",
            {
                "answers": [{
                    "question_id": str(self.question.id),
                    "selected_option_id": str(self.correct.id),
                }],
                "is_passed": False,
                "percentage": 0,
            },
            format="json",
        )
        self.assertEqual(submitted.status_code, 200)
        self.assertTrue(submitted.json()["is_passed"])
        self.assertFalse(submitted.json()["official_progress_updated"])
        self.assertEqual(submitted.json()["question_results"][0]["correct_option_id"], str(self.correct.id))
        self.assertEqual(AssessmentAttempt.objects.filter(student=self.student).count(), 0)
        self.assertEqual(GuestAssessmentAttempt.objects.count(), 1)

    def test_guest_practice_cannot_start_unpublished_assessment(self):
        from rest_framework.test import APIClient

        self.assessment.is_published = False
        self.assessment.save(update_fields=["is_published", "updated_at"])
        response = APIClient().post(
            f"/api/v1/guest/assessments/{self.assessment.id}/start/",
            {},
            format="json",
        )
        self.assertEqual(response.status_code, 404)

    def test_guest_practice_attempt_cannot_be_submitted_twice(self):
        from rest_framework.test import APIClient

        guest_client = APIClient()
        started = guest_client.post(
            f"/api/v1/guest/assessments/{self.assessment.id}/start/",
            {},
            format="json",
        ).json()
        answer = {
            "answers": [{
                "question_id": str(self.question.id),
                "selected_option_id": str(self.correct.id),
            }]
        }
        first = guest_client.post(
            f"/api/v1/guest/assessment-attempts/{started['token']}/submit/",
            answer,
            format="json",
        )
        second = guest_client.post(
            f"/api/v1/guest/assessment-attempts/{started['token']}/submit/",
            answer,
            format="json",
        )
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 400)
        self.assertEqual(second.json()["code"], "ATTEMPT_NOT_IN_PROGRESS")

    def test_guest_practice_rejects_malformed_answers(self):
        from rest_framework.test import APIClient

        guest_client = APIClient()
        started = guest_client.post(
            f"/api/v1/guest/assessments/{self.assessment.id}/start/",
            {},
            format="json",
        ).json()
        response = guest_client.post(
            f"/api/v1/guest/assessment-attempts/{started['token']}/submit/",
            {"answers": ["invalid"]},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["answers"], "Each answer must be an object.")

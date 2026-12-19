from django.contrib.auth import get_user_model
from django.core.management import call_command, CommandError
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.courses.models import Category, Course, Module, Topic


class HealthCheckTests(TestCase):
    def test_health_endpoint(self):
        response = self.client.get("/api/v1/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"status": "ok", "service": "JoduSkills API"},
        )


class CourseModelTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="creator",
            email="creator@example.com",
            password="test-password",
        )
        self.category = Category.objects.create(
            name="Programming Languages",
            slug="programming-languages",
        )

    def test_course_defaults_to_draft_and_sequential_learning(self):
        course = Course.objects.create(
            category=self.category,
            title="Python",
            slug="python",
            short_description="Learn Python.",
            created_by=self.user,
        )
        self.assertEqual(course.status, Course.Status.DRAFT)
        self.assertTrue(course.sequential_learning_enabled)
        self.assertTrue(course.is_free)

    def test_publication_requires_description(self):
        course = Course(
            category=self.category,
            title="Python",
            slug="python",
            short_description="Learn Python.",
            description="",
            status=Course.Status.PUBLISHED,
            created_by=self.user,
        )
        with self.assertRaises(ValidationError):
            course.full_clean()

    def test_module_slug_is_unique_per_course(self):
        course = Course.objects.create(
            category=self.category,
            title="Python",
            slug="python",
            short_description="Learn Python.",
            created_by=self.user,
        )
        Module.objects.create(course=course, title="Basics", slug="basics")
        with self.assertRaises(IntegrityError):
            Module.objects.create(course=course, title="Duplicate", slug="basics")

    def test_topic_slug_is_unique_per_module(self):
        course = Course.objects.create(
            category=self.category,
            title="Python",
            slug="python",
            short_description="Learn Python.",
            created_by=self.user,
        )
        module = Module.objects.create(course=course, title="Basics", slug="basics")
        Topic.objects.create(module=module, title="Variables", slug="variables")
        with self.assertRaises(IntegrityError):
            Topic.objects.create(module=module, title="Duplicate", slug="variables")

    def test_new_module_and_topic_are_unpublished(self):
        course = Course.objects.create(
            category=self.category,
            title="Python",
            slug="python",
            short_description="Learn Python.",
            created_by=self.user,
        )
        module = Module.objects.create(course=course, title="Basics", slug="basics")
        topic = Topic.objects.create(module=module, title="Variables", slug="variables")
        self.assertFalse(module.is_published)
        self.assertFalse(topic.is_published)

    def test_public_topic_visibility_does_not_depend_on_internal_module_publication(self):
        course = Course.objects.create(
            category=self.category,
            title="Python",
            slug="python",
            short_description="Learn Python.",
            description="Learn Python.",
            status=Course.Status.PUBLISHED,
            created_by=self.user,
        )
        module = Module.objects.create(
            course=course,
            title="Basics",
            slug="basics",
        )
        topic = Topic.objects.create(
            module=module,
            title="Variables",
            slug="variables",
            is_published=True,
        )
        self.assertTrue(course in Course.objects.publicly_visible())
        self.assertFalse(module.is_publicly_visible())
        self.assertTrue(topic.is_publicly_visible())


class SeedCurriculumTests(TestCase):
    def test_seed_is_idempotent_and_creates_existing_structure(self):
        call_command("seed_initial_curriculum")
        call_command("seed_initial_curriculum")

        self.assertTrue(Category.objects.filter(slug="programming-languages").exists())
        course = Course.objects.get(slug="python-programming")
        self.assertEqual(course.modules.count(), 3)
        self.assertEqual(
            sum(module.topics.count() for module in course.modules.all()),
            9,
        )


class ProductionSeedOwnershipTests(TestCase):
    @override_settings(REQUIRE_EXPLICIT_SEED_OWNER=True)
    def test_seed_requires_explicit_staff_owner_before_writing(self):
        with self.assertRaises(CommandError):
            call_command("seed_initial_curriculum")

        self.assertFalse(Category.objects.exists())


class LearningSeedTests(TestCase):
    def test_seed_content_is_created_and_idempotent(self):
        call_command("seed_initial_curriculum")
        call_command("seed_learning_content")

        course = Course.objects.get(slug="python-programming")
        topics = Topic.objects.filter(module__course=course)
        self.assertEqual(topics.count(), 9)
        self.assertEqual(
            sum(topic.content_blocks.count() for topic in topics),
            81,
        )
        self.assertEqual(
            sum(topic.interview_questions.count() for topic in topics),
            135,
        )
        self.assertEqual(
            sum(topic.assessments.count() for topic in topics),
            9,
        )

        call_command("seed_learning_content")
        self.assertEqual(
            sum(topic.interview_questions.count() for topic in topics),
            135,
        )


class CoursePublicationValidationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="publication-check",
            email="publication-check@example.com",
            password="test-password",
        )
        category = Category.objects.create(name="Programming", slug="publication-check")
        self.course = Course.objects.create(
            category=category,
            title="Publication Check",
            slug="publication-check",
            short_description="A publication validation course.",
            description="A complete publication validation course.",
            created_by=self.user,
        )
        self.module = Module.objects.create(
            course=self.course,
            title="Basics",
            slug="basics",
        )
        self.topic = Topic.objects.create(
            module=self.module,
            title="First topic",
            slug="first-topic",
            introduction="An introduction to the topic.",
        )

    def test_incomplete_draft_does_not_pass_readiness_validation(self):
        from apps.courses.services import validate_course_draft_readiness

        with self.assertRaises(ValidationError):
            validate_course_draft_readiness(self.course)

    def test_publish_command_leaves_incomplete_draft_unchanged(self):
        with self.assertRaises(CommandError):
            call_command("validate_publication", self.course.slug, publish=True)

        self.course.refresh_from_db()
        self.module.refresh_from_db()
        self.topic.refresh_from_db()
        self.assertEqual(self.course.status, Course.Status.DRAFT)
        self.assertFalse(self.module.is_published)
        self.assertFalse(self.topic.is_published)


class DynamicContentTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="content",
            email="content@example.com",
            password="test-password",
        )
        category = Category.objects.create(name="Programming", slug="programming")
        course = Course.objects.create(
            category=category,
            title="Python",
            slug="python",
            short_description="Learn Python.",
            created_by=self.user,
        )
        module = Module.objects.create(course=course, title="Basics", slug="basics")
        self.topic = Topic.objects.create(module=module, title="Variables", slug="variables")

    def test_content_block_validation(self):
        from apps.courses.models import ContentBlock

        block = ContentBlock(
            topic=self.topic,
            block_type=ContentBlock.BlockType.CODE,
            source_code="",
            created_by=self.user,
        )
        with self.assertRaises(ValidationError):
            block.full_clean()

    def test_interview_question_and_topic_relationship(self):
        from apps.courses.models import InterviewQuestion

        question = InterviewQuestion.objects.create(
            topic=self.topic,
            question="What is a variable?",
            short_answer="A named value.",
            created_by=self.user,
        )
        self.assertEqual(question.topic, self.topic)
        self.assertEqual(self.topic.interview_questions.count(), 1)

    def test_practice_exercise_multiple_per_topic(self):
        from apps.courses.models import PracticeExercise

        PracticeExercise.objects.create(
            topic=self.topic,
            title="Exercise one",
            problem_statement="Create a variable.",
        )
        PracticeExercise.objects.create(
            topic=self.topic,
            title="Exercise two",
            problem_statement="Update a variable.",
        )
        self.assertEqual(self.topic.practice_exercises.count(), 2)

    def test_import_dry_run_validates_without_creating(self):
        import tempfile
        from pathlib import Path
        from django.core.management import call_command
        from apps.courses.models import InterviewQuestion

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "interview.csv"
            path.write_text(
                "question,short_answer,difficulty,question_type,programming_language,display_order\n"
                "What is a variable?,A named value.,BEGINNER,CONCEPTUAL,Python,1\n",
                encoding="utf-8",
            )
            call_command(
                "import_learning_content",
                "interview",
                str(path),
                topic="variables",
                dry_run=True,
            )
        self.assertEqual(InterviewQuestion.objects.count(), 0)

    def test_learning_seed_is_idempotent(self):
        from django.core.management import call_command

        call_command("seed_learning_content")
        first_counts = {}
        from apps.courses.models import InterviewQuestion
        first_counts["interviews"] = InterviewQuestion.objects.count()
        call_command("seed_learning_content")
        self.assertEqual(InterviewQuestion.objects.count(), first_counts["interviews"])


class CourseApiTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="api",
            email="api@example.com",
            password="test-password",
        )
        self.category = Category.objects.create(name="Programming", slug="programming", is_active=True)
        self.course = Course.objects.create(
            category=self.category,
            title="Python",
            slug="python",
            short_description="Learn Python.",
            description="A course.",
            status=Course.Status.PUBLISHED,
            created_by=self.user,
        )
        self.module = Module.objects.create(
            course=self.course,
            title="Basics",
            slug="basics",
            is_published=True,
        )
        self.topic = Topic.objects.create(
            module=self.module,
            title="Variables",
            slug="variables",
            is_published=True,
        )

    def test_published_course_listing_excludes_draft_courses(self):
        Course.objects.create(
            category=self.category,
            title="Draft",
            slug="draft",
            short_description="Draft.",
            created_by=self.user,
        )
        response = self.client.get("/api/v1/courses/")
        self.assertEqual(response.status_code, 200)
        slugs = [item["slug"] for item in response.json()["results"]]
        self.assertIn("python", slugs)
        self.assertNotIn("draft", slugs)

    def test_published_course_detail_uses_the_course_slug_url_parameter(self):
        response = self.client.get("/api/v1/courses/python/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["slug"], self.course.slug)

    def test_unpublished_course_detail_returns_not_found(self):
        Course.objects.create(
            category=self.category,
            title="Draft",
            slug="draft",
            short_description="Draft.",
            created_by=self.user,
        )

        response = self.client.get("/api/v1/courses/draft/")

        self.assertEqual(response.status_code, 404)

    def test_coming_soon_course_is_listed_without_exposing_its_curriculum(self):
        coming_soon = Course.objects.create(
            category=self.category,
            title="Coming soon Python",
            slug="coming-soon-python",
            short_description="More lessons are on the way.",
            status=Course.Status.COMING_SOON,
            created_by=self.user,
        )
        Module.objects.create(
            course=coming_soon,
            title="Draft module",
            slug="coming-soon-draft-module",
            is_published=True,
        )

        listing = self.client.get("/api/v1/courses/")
        slugs = [item["slug"] for item in listing.json()["results"]]
        self.assertIn(coming_soon.slug, slugs)
        listed_course = next(item for item in listing.json()["results"] if item["slug"] == coming_soon.slug)
        self.assertEqual(listed_course["status"], Course.Status.COMING_SOON)
        self.assertEqual(listed_course["published_module_count"], 0)

        detail = self.client.get(f"/api/v1/courses/{coming_soon.slug}/")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["status"], Course.Status.COMING_SOON)
        curriculum = self.client.get(f"/api/v1/courses/{coming_soon.slug}/curriculum/")
        self.assertEqual(curriculum.status_code, 404)

    def test_authenticated_non_enrolled_student_gets_only_public_curriculum_preview(self):
        from rest_framework.test import APIClient

        client = APIClient()
        client.force_authenticate(self.user)
        response = client.get("/api/v1/courses/python/curriculum/")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["enrolled"])
        self.assertEqual(response.json()["modules"][0]["topics"][0]["title"], self.topic.title)
        self.assertNotIn("is_accessible", response.json()["modules"][0]["topics"][0])

    def test_anonymous_users_can_open_published_lesson_resources_and_solutions(self):
        from apps.courses.models import (
            CodeExample,
            ContentBlock,
            InterviewQuestion,
            PracticeExercise,
            StudyMaterial,
        )

        ContentBlock.objects.create(
            topic=self.topic,
            block_type=ContentBlock.BlockType.PARAGRAPH,
            body="Public lesson text.",
            is_published=True,
            created_by=self.user,
        )
        CodeExample.objects.create(
            topic=self.topic,
            title="Public example",
            source_code="print('public')",
            is_published=True,
        )
        InterviewQuestion.objects.create(
            topic=self.topic,
            question="What is a variable?",
            short_answer="A named value.",
            is_published=True,
            created_by=self.user,
        )
        PracticeExercise.objects.create(
            topic=self.topic,
            title="Public exercise",
            problem_statement="Create a variable.",
            solution_code="name = 'JoduSkills'",
            solution_explanation="Assign a value to a name.",
            is_published=True,
        )
        StudyMaterial.objects.create(
            topic=self.topic,
            title="Public material",
            resource_type=StudyMaterial.ResourceType.EXTERNAL_LINK,
            external_url="https://example.com/material",
            is_published=True,
        )

        paths = [
            f"/api/v1/topics/{self.topic.id}/",
            f"/api/v1/topics/{self.topic.id}/content/",
            f"/api/v1/topics/{self.topic.id}/examples/",
            f"/api/v1/topics/{self.topic.id}/interview-questions/",
            f"/api/v1/topics/{self.topic.id}/exercises/",
            f"/api/v1/topics/{self.topic.id}/materials/",
            f"/api/v1/courses/{self.course.slug}/interview-questions/",
        ]
        for path in paths:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)

        exercises = self.client.get(f"/api/v1/topics/{self.topic.id}/exercises/")
        self.assertEqual(exercises.json()[0]["solution_code"], "name = 'JoduSkills'")
        self.assertEqual(exercises.json()[0]["solution_explanation"], "Assign a value to a name.")

    def test_paid_course_topics_require_an_active_enrollment(self):
        paid_course = Course.objects.create(
            category=self.category,
            title="Paid Python",
            slug="paid-python",
            short_description="A paid course.",
            description="Published paid course.",
            status=Course.Status.PUBLISHED,
            is_free=False,
            created_by=self.user,
        )
        paid_module = Module.objects.create(
            course=paid_course,
            title="Basics",
            slug="paid-basics",
            is_published=True,
        )
        paid_topic = Topic.objects.create(
            module=paid_module,
            title="Variables",
            slug="paid-variables",
            is_published=True,
        )
        from apps.courses.models import InterviewQuestion

        InterviewQuestion.objects.create(
            topic=paid_topic,
            question="Paid interview question?",
            short_answer="A protected answer.",
            created_by=self.user,
            is_published=True,
        )
        path = f"/api/v1/topics/{paid_topic.id}/"

        anonymous_response = self.client.get(path)
        self.assertEqual(anonymous_response.status_code, 403)
        self.assertEqual(anonymous_response.json()["code"], "ENROLLMENT_REQUIRED")
        self.assertEqual(
            self.client.get(f"/api/v1/courses/{paid_course.slug}/interview-questions/").status_code,
            403,
        )

        from rest_framework.test import APIClient
        from apps.learning.models import Enrollment

        student_client = APIClient()
        student_client.force_authenticate(self.user)
        unenrolled_response = student_client.get(path)
        self.assertEqual(unenrolled_response.status_code, 403)
        self.assertFalse(Enrollment.objects.filter(student=self.user, course=paid_course).exists())

        Enrollment.objects.create(student=self.user, course=paid_course)
        enrolled_response = student_client.get(path)
        self.assertEqual(enrolled_response.status_code, 200)

    def test_unpublished_topic_resources_are_not_exposed_anonymously(self):
        self.topic.is_published = False
        self.topic.save(update_fields=["is_published", "updated_at"])

        for resource in ("", "content", "examples", "interview-questions", "exercises", "materials", "assessments"):
            path = f"/api/v1/topics/{self.topic.id}/{resource}"
            if resource:
                path += "/"
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 404)

    def test_private_student_endpoints_still_require_authentication(self):
        private_paths = [
            "/api/v1/me/dashboard/",
            "/api/v1/me/enrollments/",
            "/api/v1/me/topic-progress/",
            "/api/v1/me/bookmarks/",
            "/api/v1/me/assessment-attempts/",
        ]
        for path in private_paths:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 401)

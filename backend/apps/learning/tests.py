from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.courses.models import Category, Course, Module, Topic
from apps.learning.models import Bookmark, Enrollment, TopicProgress


class LearningProgressTests(TestCase):
    def setUp(self):
        self.student = get_user_model().objects.create_user(
            username="learner",
            email="learner@example.com",
            password="test-password",
        )
        category = Category.objects.create(name="Programming", slug="programming")
        self.course = Course.objects.create(
            category=category,
            title="Python",
            slug="python",
            short_description="Learn Python.",
            created_by=self.student,
        )
        module = Module.objects.create(course=self.course, title="Basics", slug="basics")
        self.topic = Topic.objects.create(module=module, title="Variables", slug="variables")

    def test_enrollment_uniqueness(self):
        Enrollment.objects.create(student=self.student, course=self.course)
        with self.assertRaises(IntegrityError):
            Enrollment.objects.create(student=self.student, course=self.course)

    def test_topic_progress_uniqueness(self):
        TopicProgress.objects.create(student=self.student, topic=self.topic)
        with self.assertRaises(IntegrityError):
            TopicProgress.objects.create(student=self.student, topic=self.topic)

    def test_bookmark_uniqueness(self):
        Bookmark.objects.create(student=self.student, topic=self.topic)
        with self.assertRaises(IntegrityError):
            Bookmark.objects.create(student=self.student, topic=self.topic)


class LearningOwnershipApiTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.student = user_model.objects.create_user(
            username="owner",
            email="owner@example.com",
            password="test-password",
        )
        self.other_student = user_model.objects.create_user(
            username="another-owner",
            email="another-owner@example.com",
            password="test-password",
        )
        category = Category.objects.create(name="Programming", slug="owned-programming")
        course = Course.objects.create(
            category=category,
            title="Owned Python",
            slug="owned-python",
            short_description="Learn Python.",
            description="A published course.",
            status=Course.Status.PUBLISHED,
            created_by=self.student,
        )
        module = Module.objects.create(
            course=course,
            title="Basics",
            slug="owned-basics",
            is_published=True,
        )
        self.topic = Topic.objects.create(
            module=module,
            title="Variables",
            slug="owned-variables",
            is_published=True,
        )
        Enrollment.objects.create(student=self.student, course=course)
        Enrollment.objects.create(student=self.other_student, course=course)
        TopicProgress.objects.create(
            student=self.student,
            topic=self.topic,
            status=TopicProgress.Status.COMPLETED,
            assessment_passed=True,
            completed_at=timezone.now(),
        )
        TopicProgress.objects.create(
            student=self.other_student,
            topic=self.topic,
            status=TopicProgress.Status.IN_PROGRESS,
        )
        self.bookmark = Bookmark.objects.create(student=self.student, topic=self.topic)
        self.other_bookmark = Bookmark.objects.create(
            student=self.other_student,
            topic=self.topic,
        )
        self.client = APIClient()
        self.client.force_authenticate(self.student)

    def test_progress_bookmarks_and_dashboard_are_scoped_to_current_student(self):
        progress = self.client.get("/api/v1/me/topic-progress/")
        bookmarks = self.client.get("/api/v1/me/bookmarks/")
        dashboard = self.client.get("/api/v1/me/dashboard/")

        self.assertEqual(progress.status_code, 200)
        self.assertEqual([item["topic_id"] for item in progress.json()], [self.topic.id])
        self.assertEqual(progress.json()[0]["status"], TopicProgress.Status.COMPLETED)
        self.assertEqual(bookmarks.status_code, 200)
        self.assertEqual([item["id"] for item in bookmarks.json()], [self.bookmark.id])
        self.assertEqual(dashboard.status_code, 200)
        self.assertEqual(dashboard.json()["completed_topic_count"], 1)
        self.assertEqual(
            [item["id"] for item in dashboard.json()["saved_bookmarks"]],
            [self.bookmark.id],
        )

    def test_dashboard_shows_only_the_first_enrolled_course(self):
        first_course = self.topic.module.course
        second_course = Course.objects.create(
            category=first_course.category,
            title="Owned Java",
            slug="owned-java",
            short_description="Learn Java.",
            created_by=self.student,
        )
        Enrollment.objects.filter(student=self.student, course=first_course).update(
            enrolled_at=timezone.now() - timedelta(days=1),
        )
        Enrollment.objects.create(student=self.student, course=second_course)

        response = self.client.get("/api/v1/me/dashboard/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [item["course_slug"] for item in response.json()["enrolled_courses"]],
            [first_course.slug],
        )

    def test_student_cannot_delete_another_students_bookmark(self):
        response = self.client.delete(
            f"/api/v1/me/bookmarks/{self.other_bookmark.id}/"
        )

        self.assertEqual(response.status_code, 404)
        self.assertTrue(Bookmark.objects.filter(pk=self.other_bookmark.id).exists())

    def test_paid_course_cannot_be_activated_through_free_enrollment_endpoint(self):
        paid_course = Course.objects.create(
            category=self.topic.module.course.category,
            title="Paid Java",
            slug="owned-paid-java",
            short_description="A paid course.",
            description="Published paid course.",
            status=Course.Status.PUBLISHED,
            is_free=False,
            created_by=self.student,
        )

        response = self.client.post(
            "/api/v1/enrollments/",
            {"course_slug": paid_course.slug},
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "PAYMENT_REQUIRED")
        self.assertFalse(Enrollment.objects.filter(student=self.student, course=paid_course).exists())

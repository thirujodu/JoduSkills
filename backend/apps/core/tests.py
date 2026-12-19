from unittest.mock import patch

from io import StringIO
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.db import OperationalError
from django.core.management import call_command, CommandError
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.core.management.commands.check_production_readiness import Command
from apps.courses.models import Category, Course, Module, Topic


class AdminDashboardTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.student = get_user_model().objects.create_user(
            username="dashboard-student",
            email="dashboard-student@example.com",
            password="test-password",
        )
        self.admin = get_user_model().objects.create_user(
            username="dashboard-admin",
            email="dashboard-admin@example.com",
            password="test-password",
            role="ADMIN",
        )

    def test_dashboard_requires_content_manager_permissions(self):
        self.client.force_authenticate(self.student)
        response = self.client.get("/api/v1/admin/dashboard/")
        self.assertEqual(response.status_code, 403)

    def test_dashboard_returns_aggregate_counts_for_admin(self):
        self.client.force_authenticate(self.admin)
        response = self.client.get("/api/v1/admin/dashboard/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["students"], 1)
        self.assertEqual(response.json()["enrollments"]["total"], 0)
        self.assertEqual(response.json()["payments"]["verified"], 0)
        self.assertEqual(response.json()["certificates"]["valid"], 0)

    def test_dashboard_topic_counts_are_disjoint_and_student_visibility_is_parent_aware(self):
        category = Category.objects.create(name="Dashboard", slug="dashboard")
        draft_course = Course.objects.create(
            category=category,
            title="Draft course",
            slug="dashboard-draft-course",
            short_description="Draft course.",
            created_by=self.admin,
        )
        draft_module = Module.objects.create(
            course=draft_course,
            title="Internal module",
            slug="internal-module",
            is_published=False,
        )
        hidden_topic = Topic.objects.create(
            module=draft_module,
            title="Hidden by course",
            slug="hidden-by-course",
            is_published=True,
        )
        draft_topic = Topic.objects.create(
            module=draft_module,
            title="Draft topic",
            slug="draft-topic",
        )

        published_course = Course.objects.create(
            category=category,
            title="Published course",
            slug="dashboard-published-course",
            short_description="Published course.",
            description="Published course description.",
            status=Course.Status.PUBLISHED,
            created_by=self.admin,
        )
        unpublished_module = Module.objects.create(
            course=published_course,
            title="Unpublished module",
            slug="unpublished-module",
            is_published=False,
        )
        visible_topic = Topic.objects.create(
            module=unpublished_module,
            title="Visible flat topic",
            slug="visible-flat-topic",
            is_published=True,
        )

        self.client.force_authenticate(self.admin)
        response = self.client.get("/api/v1/admin/dashboard/")

        self.assertEqual(response.status_code, 200)
        content = response.json()["content"]
        self.assertEqual(content["topics"], 3)
        self.assertEqual(content["published_topics"], 2)
        self.assertEqual(content["draft_topics"], 1)
        self.assertEqual(content["visible_topics"], 1)
        self.assertEqual(content["hidden_by_parent"], 1)
        self.assertEqual(content["published_topics"] + content["draft_topics"], content["topics"])
        self.assertEqual(
            content["topic_counting_rules"]["hidden_by_parent"],
            "Published topics failing the parent course/category visibility rule; this is a subset of published, not an additional total.",
        )
        summaries = {item["id"]: item for item in response.json()["course_publication"]}
        self.assertEqual(summaries[draft_course.pk]["total_topics"], 2)
        self.assertEqual(summaries[draft_course.pk]["visible_topics"], 0)
        self.assertEqual(summaries[draft_course.pk]["draft_topics"], 1)
        self.assertEqual(summaries[published_course.pk]["total_topics"], 1)
        self.assertEqual(summaries[published_course.pk]["visible_topics"], 1)
        self.assertEqual(summaries[published_course.pk]["draft_topics"], 0)
        self.assertTrue(hidden_topic.is_published)
        self.assertTrue(visible_topic.is_published)


class HealthCheckTests(TestCase):
    def test_health_check_reports_available_database(self):
        response = self.client.get("/api/v1/health/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    @patch("config.urls.connection.ensure_connection", side_effect=OperationalError)
    def test_health_check_reports_database_outage(self, _ensure_connection):
        with self.assertLogs("config.urls", level="ERROR"):
            response = self.client.get("/api/v1/health/")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"status": "unavailable"})


class ProductionReadinessTests(TestCase):
    def test_command_reports_missing_production_evidence_as_failure(self):
        output = StringIO()
        with self.assertRaises(CommandError):
            call_command("check_production_readiness", stdout=output)
        self.assertIn("FAIL", output.getvalue())
        self.assertIn("Recent database backup evidence recorded", output.getvalue())

    def test_backup_evidence_must_be_recent_and_timezone_aware(self):
        self.assertTrue(Command._recent_evidence(timezone.now().isoformat(), 30))
        self.assertFalse(Command._recent_evidence("2020-01-01T00:00:00+00:00", 30))
        self.assertFalse(Command._recent_evidence("2020-01-01T00:00:00", 30))

    def test_media_check_verifies_mount_and_writability_without_leaving_files(self):
        with tempfile.TemporaryDirectory() as media_root:
            with override_settings(
                MEDIA_ROOT=Path(media_root),
                MEDIA_VOLUME_MOUNT_PATH=media_root,
            ):
                with patch(
                    "apps.core.management.commands.check_production_readiness.os.path.ismount",
                    return_value=True,
                ):
                    self.assertTrue(Command._media_ready())
            self.assertEqual(list(Path(media_root).iterdir()), [])

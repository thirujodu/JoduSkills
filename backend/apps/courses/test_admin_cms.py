from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.certificates.models import InternshipCertificate
from apps.core.models import AdminAuditLog
from apps.assessments.models import Assessment, AssessmentAttempt, MCQOption, MCQQuestion
from apps.courses.models import (
    Category,
    CodeExample,
    ContentBlock,
    Course,
    InterviewQuestion,
    Module,
    PracticeExercise,
    StudyMaterial,
    Topic,
)
from apps.internships.models import (
    InternshipEnrollment,
    InternshipPayment,
    InternshipPlan,
    InternshipProgram,
)
from apps.learning.models import Bookmark, Enrollment, TopicProgress
from apps.projects.models import MiniProject


class AdminCmsApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = get_user_model().objects.create_user(
            username="cms-admin",
            email="cms-admin@example.com",
            password="test-password",
            role="ADMIN",
        )
        self.student = get_user_model().objects.create_user(
            username="cms-student",
            email="cms-student@example.com",
            password="test-password",
            role="STUDENT",
        )
        self.content_manager = get_user_model().objects.create_user(
            username="cms-content-manager",
            email="cms-content-manager@example.com",
            password="test-password",
            role="CONTENT_MANAGER",
        )
        self.category = Category.objects.create(name="Programming", slug="programming")

    def test_non_administrator_cannot_access_cms(self):
        self.client.force_authenticate(self.student)
        response = self.client.get("/api/v1/admin/cms/categories/")
        self.assertEqual(response.status_code, 403)

    def test_course_projects_support_optional_same_course_prerequisites_and_source_code(self):
        course = Course.objects.create(
            category=self.category,
            title="Projects course",
            slug="projects-course",
            short_description="Course with optional mini projects.",
            created_by=self.admin,
        )
        module = Module.objects.create(course=course, title="Basics", slug="projects-basics")
        prerequisite = Topic.objects.create(module=module, title="Variables", slug="project-variables")
        other_course = Course.objects.create(
            category=self.category,
            title="Other course",
            slug="other-projects-course",
            short_description="Another course.",
            created_by=self.admin,
        )
        other_module = Module.objects.create(course=other_course, title="Basics", slug="other-projects-basics")
        other_topic = Topic.objects.create(module=other_module, title="Variables", slug="other-project-variables")
        self.client.force_authenticate(self.content_manager)

        created = self.client.post("/api/v1/admin/cms/projects/", {
            "course": course.pk,
            "title": "Optional tracker",
            "description": "Build a small tracker.",
            "difficulty": "INTERMEDIATE",
            "requirements": ["Add records", "List records"],
            "instructions": "1. Define a record.\n2. Add a menu.",
            "source_code": "print('starter')",
            "expected_result": "A working tracker.",
        }, format="json")

        self.assertEqual(created.status_code, 201, created.content)
        project = MiniProject.objects.get(pk=created.json()["id"])
        self.assertEqual(project.slug, "optional-tracker")
        self.assertIsNone(project.topic_id)
        self.assertEqual(project.source_code, "print('starter')")
        self.assertFalse(project.is_published)

        updated = self.client.patch(
            f"/api/v1/admin/cms/projects/{project.pk}/",
            {"topic": prerequisite.pk},
            format="json",
        )
        self.assertEqual(updated.status_code, 200, updated.content)
        project.refresh_from_db()
        self.assertEqual(project.topic_id, prerequisite.pk)

        rejected = self.client.patch(
            f"/api/v1/admin/cms/projects/{project.pk}/",
            {"topic": other_topic.pk},
            format="json",
        )
        self.assertEqual(rejected.status_code, 400)
        project.refresh_from_db()
        self.assertEqual(project.topic_id, prerequisite.pk)

    def test_publishing_new_course_project_adds_it_to_public_project_list(self):
        course = Course.objects.create(
            category=self.category,
            title="Public project course",
            slug="public-project-course",
            short_description="A published course.",
            description="Published course description.",
            status=Course.Status.PUBLISHED,
            published_at=timezone.now(),
            created_by=self.admin,
        )
        self.client.force_authenticate(self.admin)
        created = self.client.post("/api/v1/admin/cms/projects/", {
            "course": course.pk,
            "title": "New published project",
            "description": "A project created through the CMS.",
            "difficulty": "BEGINNER",
            "requirements": ["Complete the project task."],
            "instructions": "Review the requirements.",
            "source_code": "print('ready')",
            "expected_result": "ready",
        }, format="json")

        self.assertEqual(created.status_code, 201, created.content)
        project_id = created.json()["id"]
        self.client.force_authenticate(user=None)
        self.assertFalse(any(
            item["id"] == project_id
            for item in self.client.get("/api/v1/projects/").json()
        ))

        self.client.force_authenticate(self.admin)
        published = self.client.post(f"/api/v1/admin/cms/projects/{project_id}/publish/")
        self.assertEqual(published.status_code, 200, published.content)
        self.client.force_authenticate(user=None)
        public_projects = self.client.get("/api/v1/projects/")

        self.assertEqual(public_projects.status_code, 200)
        self.assertTrue(any(item["id"] == project_id for item in public_projects.json()))

    def test_published_project_updates_are_draft_until_republished(self):
        course = Course.objects.create(
            category=self.category,
            title="Published project course",
            slug="published-project-course",
            short_description="Course with published project content.",
            description="Published course.",
            status=Course.Status.PUBLISHED,
            published_at=timezone.now(),
            created_by=self.admin,
        )
        module = Module.objects.create(course=course, title="Basics", slug="published-project-basics", is_published=True)
        topic = Topic.objects.create(module=module, title="Variables", slug="published-project-topic", is_published=True)
        project = MiniProject.objects.create(
            course=course,
            topic=topic,
            title="Original project",
            slug="original-project",
            description="Original public summary.",
            problem_statement="Original project instructions.",
            is_published=True,
        )
        self.client.force_authenticate(self.content_manager)

        updated = self.client.patch(
            f"/api/v1/admin/cms/projects/{project.pk}/",
            {
                "title": "Revised project",
                "overview": "Revised project overview.",
                "requirements": ["Keep a record", "Show the result"],
                "skills_required": ["Variables", "Functions"],
                "learning_objectives": ["Practice decomposition"],
                "screenshots": [{"caption": "Example", "url": "https://example.com/image.png"}],
                "attachments": [{"title": "Reference", "url": "https://example.com/reference.pdf"}],
                "sample_solution": "print('solution')",
                "additional_challenges": ["Add input validation"],
            },
            format="json",
        )

        self.assertEqual(updated.status_code, 200, updated.content)
        project.refresh_from_db()
        self.assertEqual(project.title, "Original project")
        self.assertTrue(project.is_published)
        self.assertTrue(updated.json()["has_draft_changes"])
        self.assertEqual(updated.json()["draft_content"]["title"], "Revised project")
        self.assertEqual(
            self.client.get(f"/api/v1/projects/{project.pk}/").json()["title"],
            "Original project",
        )

        published = self.client.post(f"/api/v1/admin/cms/projects/{project.pk}/publish/")
        self.assertEqual(published.status_code, 200, published.content)
        project.refresh_from_db()
        self.assertEqual(project.title, "Revised project")
        self.assertEqual(project.overview, "Revised project overview.")
        self.assertFalse(project.draft_content)
        self.assertTrue(project.is_published)
        public_detail = self.client.get(f"/api/v1/projects/{project.pk}/")
        self.assertEqual(public_detail.status_code, 200)
        self.assertEqual(public_detail.json()["sample_solution"], "print('solution')")
        self.assertEqual(public_detail.json()["additional_challenges"], ["Add input validation"])

        draft_topic = Topic.objects.create(module=module, title="Draft topic", slug="draft-project-prerequisite")
        staged_topic = self.client.patch(
            f"/api/v1/admin/cms/projects/{project.pk}/",
            {"topic": draft_topic.pk},
            format="json",
        )
        self.assertEqual(staged_topic.status_code, 200, staged_topic.content)
        rejected_publication = self.client.post(f"/api/v1/admin/cms/projects/{project.pk}/publish/")
        self.assertEqual(rejected_publication.status_code, 400)
        project.refresh_from_db()
        self.assertEqual(project.topic_id, topic.pk)
        self.assertEqual(project.draft_content["topic"], draft_topic.pk)

    def test_project_assets_require_http_urls_and_prerequisite_topics_are_protected(self):
        course = Course.objects.create(
            category=self.category,
            title="Protected project course",
            slug="protected-project-course",
            short_description="Course with a protected prerequisite.",
            created_by=self.admin,
        )
        module = Module.objects.create(course=course, title="Basics", slug="protected-project-basics")
        topic = Topic.objects.create(module=module, title="Variables", slug="protected-project-topic")
        project = MiniProject.objects.create(
            course=course,
            topic=topic,
            title="Protected project",
            slug="protected-project",
        )
        self.client.force_authenticate(self.content_manager)

        invalid_asset = self.client.patch(
            f"/api/v1/admin/cms/projects/{project.pk}/",
            {"attachments": [{"title": "Unsafe link", "url": "javascript:alert(1)"}]},
            format="json",
        )
        self.assertEqual(invalid_asset.status_code, 400)
        self.assertIn("attachments", invalid_asset.json())

        deleted = self.client.delete(f"/api/v1/admin/cms/topics/{topic.pk}/")
        self.assertEqual(deleted.status_code, 400)
        self.assertTrue(Topic.objects.filter(pk=topic.pk).exists())
        self.assertEqual(MiniProject.objects.get(pk=project.pk).topic_id, topic.pk)

    def test_course_delete_preview_protects_course_level_projects(self):
        course = Course.objects.create(
            category=self.category,
            title="Course with mini project",
            slug="course-with-mini-project",
            short_description="Keep its project record.",
            created_by=self.admin,
        )
        MiniProject.objects.create(
            course=course,
            title="Standalone project",
            slug="standalone-project",
        )
        self.client.force_authenticate(self.admin)

        preview = self.client.get(f"/api/v1/admin/cms/courses/{course.pk}/delete-preview/")

        self.assertEqual(preview.status_code, 200)
        self.assertFalse(preview.json()["can_delete"])
        self.assertEqual(preview.json()["counts"]["mini_projects"], 1)
        self.assertIn("Mini projects are linked to this course.", preview.json()["blocking_reasons"])

    def test_course_level_projects_round_trip_in_course_json_and_duplication(self):
        source = Course.objects.create(
            category=self.category,
            title="Project export source",
            slug="project-export-source",
            short_description="Course with a standalone mini project.",
            created_by=self.admin,
        )
        original = MiniProject.objects.create(
            course=source,
            title="Standalone tracker",
            slug="standalone-tracker",
            overview="Organize a small collection of items.",
            skills_required=["Lists", "Functions"],
            requirements=["Add an item", "Show all items"],
            sample_solution="print('sample')",
            additional_challenges=["Add a search option"],
        )
        self.client.force_authenticate(self.content_manager)

        exported = self.client.get(f"/api/v1/admin/cms/courses/{source.pk}/export/")
        self.assertEqual(exported.status_code, 200)
        project_json = exported.json()["mini_projects"][0]
        self.assertEqual(project_json["slug"], original.slug)
        self.assertEqual(project_json["overview"], original.overview)

        imported = self.client.post("/api/v1/admin/cms/courses/import/", {
            "course": {
                "title": "Project import target",
                "slug": "project-import-target",
                "category": self.category.slug,
                "short_description": "Imported course.",
            },
            "modules": [],
            "mini_projects": [project_json],
        }, format="json")
        self.assertEqual(imported.status_code, 201, imported.content)
        self.assertEqual(imported.json()["counts"]["projects"], 1)
        imported_course = Course.objects.get(slug="project-import-target")
        imported_project = imported_course.mini_projects.get()
        self.assertIsNone(imported_project.topic_id)
        self.assertFalse(imported_project.is_published)
        self.assertEqual(imported_project.sample_solution, original.sample_solution)

        duplicate = self.client.post(f"/api/v1/admin/cms/courses/{source.pk}/duplicate/")
        self.assertEqual(duplicate.status_code, 201, duplicate.content)
        duplicated_project = Course.objects.get(pk=duplicate.json()["id"]).mini_projects.get()
        self.assertNotEqual(duplicated_project.pk, original.pk)
        self.assertEqual(duplicated_project.title, original.title)
        self.assertFalse(duplicated_project.is_published)

    def test_staff_flag_does_not_grant_a_student_cms_permissions(self):
        self.student.is_staff = True
        self.student.save(update_fields=["is_staff"])
        self.client.force_authenticate(self.student)

        response = self.client.get("/api/v1/admin/cms/categories/")

        self.assertEqual(response.status_code, 403)

    def test_category_course_and_audit_log_lifecycle(self):
        self.client.force_authenticate(self.admin)
        category = self.client.post("/api/v1/admin/cms/categories/", {
            "name": "Data",
            "slug": "data",
            "description": "Data courses",
            "display_order": 1,
            "is_active": True,
        }, format="json")
        self.assertEqual(category.status_code, 201)

        course = self.client.post("/api/v1/admin/cms/courses/", {
            "title": "Data Foundations",
            "slug": "data-foundations",
            "category": category.json()["id"],
            "short_description": "Learn data foundations.",
            "description": "A complete draft course.",
            "difficulty": "BEGINNER",
            "language": "English",
            "estimated_duration_minutes": 60,
            "is_free": True,
            "sequential_learning_enabled": True,
            "display_order": 1,
            "status": "DRAFT",
        }, format="json")
        self.assertEqual(course.status_code, 201)
        self.assertTrue(AdminAuditLog.objects.filter(actor=self.admin, entity_type="Course").exists())

    def test_bulk_module_creation_is_ordered_draft_only_and_transactional(self):
        course = Course.objects.create(
            category=self.category,
            title="Bulk modules course",
            slug="bulk-modules-course",
            short_description="Course for bulk module creation.",
            created_by=self.admin,
        )
        existing = Module.objects.create(
            course=course,
            title="Existing module",
            slug="existing-module",
            display_order=4,
        )
        self.client.force_authenticate(self.content_manager)

        created = self.client.post(
            f"/api/v1/admin/cms/courses/{course.pk}/modules/bulk/",
            {"titles": ["Database basics", "Queries and filtering"]},
            format="json",
        )

        self.assertEqual(created.status_code, 201, created.content)
        self.assertEqual(created.json()["count"], 2)
        modules = list(Module.objects.filter(course=course).order_by("display_order"))
        self.assertEqual([module.display_order for module in modules], [4, 5, 6])
        self.assertEqual([module.slug for module in modules[1:]], ["database-basics", "queries-and-filtering"])
        self.assertTrue(all(not module.is_published for module in modules))
        self.assertEqual(
            AdminAuditLog.objects.filter(
                actor=self.content_manager,
                entity_type="Module",
                action=AdminAuditLog.Action.CREATE,
                metadata__source="bulk",
            ).count(),
            2,
        )

        duplicate = self.client.post(
            f"/api/v1/admin/cms/courses/{course.pk}/modules/bulk/",
            {"titles": ["New valid module", existing.title]},
            format="json",
        )

        self.assertEqual(duplicate.status_code, 400)
        self.assertEqual(Module.objects.filter(course=course).count(), 3)

    def test_bulk_module_creation_requires_content_manager_permissions(self):
        course = Course.objects.create(
            category=self.category,
            title="Restricted bulk modules course",
            slug="restricted-bulk-modules-course",
            short_description="Course for permission coverage.",
            created_by=self.admin,
        )
        self.client.force_authenticate(self.student)

        response = self.client.post(
            f"/api/v1/admin/cms/courses/{course.pk}/modules/bulk/",
            {"titles": ["Unauthorized module"]},
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        self.assertFalse(Module.objects.filter(course=course).exists())

    def test_bulk_topic_creation_skips_duplicates_and_keeps_new_topics_ordered_drafts(self):
        course = Course.objects.create(
            category=self.category,
            title="Bulk topics course",
            slug="bulk-topics-course",
            short_description="Course for bulk topic creation.",
            created_by=self.admin,
        )
        module = Module.objects.create(
            course=course,
            title="Existing module",
            slug="existing-module",
            display_order=3,
        )
        Topic.objects.create(
            module=module,
            title="Existing topic",
            slug="existing-topic",
            display_order=2,
        )
        self.client.force_authenticate(self.content_manager)

        created = self.client.post(
            f"/api/v1/admin/cms/courses/{course.pk}/modules/{module.pk}/topics/bulk/",
            {"titles": ["Database tables", "SQL queries"]},
            format="json",
        )

        self.assertEqual(created.status_code, 201, created.content)
        topics = list(Topic.objects.filter(module=module).order_by("display_order"))
        self.assertEqual([topic.display_order for topic in topics], [2, 3, 4])
        self.assertEqual([topic.slug for topic in topics[1:]], ["database-tables", "sql-queries"])
        self.assertTrue(all(not topic.is_published for topic in topics))
        self.assertEqual(created.json()["count"], 2)

        duplicate = self.client.post(
            f"/api/v1/admin/cms/courses/{course.pk}/modules/{module.pk}/topics/bulk/",
            {"titles": ["New valid topic", "Existing topic", "New valid topic"]},
            format="json",
        )

        self.assertEqual(duplicate.status_code, 201, duplicate.content)
        self.assertEqual(duplicate.json()["created_count"], 1)
        self.assertEqual(duplicate.json()["skipped_count"], 2)
        self.assertEqual(duplicate.json()["failed_count"], 0)
        self.assertEqual(Topic.objects.filter(module=module).count(), 4)
        self.assertTrue(
            Topic.objects.filter(module=module, slug="new-valid-topic", is_published=False).exists()
        )

    def test_bulk_topic_preview_classifies_numbered_existing_repeated_and_invalid_entries(self):
        course = Course.objects.create(
            category=self.category,
            title="Preview topics course",
            slug="preview-topics-course",
            short_description="Course for bulk topic previews.",
            created_by=self.admin,
        )
        module = Module.objects.create(
            course=course,
            title="Preview module",
            slug="preview-module",
            display_order=1,
        )
        existing = Topic.objects.create(
            module=module,
            title="Existing topic",
            slug="existing-topic",
            introduction="Keep this content unchanged.",
            display_order=1,
            is_published=True,
        )
        progress = TopicProgress.objects.create(
            student=self.student,
            topic=existing,
            status=TopicProgress.Status.IN_PROGRESS,
        )
        other_module = Module.objects.create(
            course=course,
            title="Another module",
            slug="another-module",
            display_order=2,
        )
        Topic.objects.create(
            module=other_module,
            title="Legacy course title",
            slug="cross-course-conflict",
            display_order=1,
        )
        titles = [
            "21.   Dictionaries",
            "22) Functions",
            "21) dictionaries",
            "Existing topic",
            "Cross course conflict",
            "!!!",
        ]
        self.client.force_authenticate(self.content_manager)

        preview = self.client.post(
            f"/api/v1/admin/cms/courses/{course.pk}/modules/{module.pk}/topics/bulk/preview/",
            {"titles": titles},
            format="json",
        )

        self.assertEqual(preview.status_code, 200, preview.content)
        self.assertEqual(
            preview.json()["counts"],
            {"new": 2, "existing": 2, "repeated": 1, "invalid": 1},
        )
        self.assertEqual(
            [entry["title"] for entry in preview.json()["entries"][:2]],
            ["Dictionaries", "Functions"],
        )
        self.assertEqual(
            [entry["status"] for entry in preview.json()["entries"]],
            ["new", "new", "repeated", "existing", "existing", "invalid"],
        )

        created = self.client.post(
            f"/api/v1/admin/cms/courses/{course.pk}/modules/{module.pk}/topics/bulk/",
            {"titles": titles},
            format="json",
        )

        self.assertEqual(created.status_code, 201, created.content)
        self.assertEqual(created.json()["created_count"], 2)
        self.assertEqual(created.json()["skipped_count"], 3)
        self.assertEqual(created.json()["failed_count"], 1)
        self.assertEqual(
            set(Topic.objects.filter(module=module).values_list("slug", flat=True)),
            {"existing-topic", "dictionaries", "functions"},
        )
        self.assertEqual(
            Topic.objects.filter(module=other_module, slug="cross-course-conflict").count(),
            1,
        )
        existing.refresh_from_db()
        progress.refresh_from_db()
        self.assertEqual(existing.introduction, "Keep this content unchanged.")
        self.assertTrue(existing.is_published)
        self.assertEqual(progress.topic_id, existing.pk)
        self.assertEqual(progress.status, TopicProgress.Status.IN_PROGRESS)

    def test_bulk_topic_creation_is_idempotent_for_repeated_and_duplicate_only_submissions(self):
        course = Course.objects.create(
            category=self.category,
            title="Idempotent topics course",
            slug="idempotent-topics-course",
            short_description="Course for repeated bulk submissions.",
            created_by=self.admin,
        )
        module = Module.objects.create(
            course=course,
            title="Idempotent module",
            slug="idempotent-module",
            display_order=1,
        )
        self.client.force_authenticate(self.content_manager)
        endpoint = f"/api/v1/admin/cms/courses/{course.pk}/modules/{module.pk}/topics/bulk/"
        titles = ["1. Safe repeat"]

        first = self.client.post(endpoint, {"titles": titles}, format="json")
        repeated_submission = self.client.post(endpoint, {"titles": titles}, format="json")
        duplicate_only = self.client.post(
            endpoint,
            {"titles": ["Safe repeat", "2. Safe repeat"]},
            format="json",
        )

        self.assertEqual(first.status_code, 201, first.content)
        self.assertEqual(first.json()["created_count"], 1)
        self.assertEqual(repeated_submission.status_code, 200, repeated_submission.content)
        self.assertEqual(repeated_submission.json()["created_count"], 0)
        self.assertEqual(repeated_submission.json()["skipped_count"], 1)
        self.assertEqual(duplicate_only.status_code, 200, duplicate_only.content)
        self.assertEqual(duplicate_only.json()["created_count"], 0)
        self.assertEqual(duplicate_only.json()["skipped_count"], 2)
        self.assertEqual(Topic.objects.filter(module=module).count(), 1)

    def test_bulk_topic_creation_rejects_module_from_another_course(self):
        course = Course.objects.create(
            category=self.category,
            title="Requested course",
            slug="requested-course",
            short_description="Parent ownership check.",
            created_by=self.admin,
        )
        other_course = Course.objects.create(
            category=self.category,
            title="Different course",
            slug="different-course",
            short_description="Other parent.",
            created_by=self.admin,
        )
        module = Module.objects.create(
            course=other_course,
            title="Foreign module",
            slug="foreign-module",
        )
        self.client.force_authenticate(self.admin)

        response = self.client.post(
            f"/api/v1/admin/cms/courses/{course.pk}/modules/{module.pk}/topics/bulk/",
            {"titles": ["Topic"]},
            format="json",
        )

        self.assertEqual(response.status_code, 404)
        self.assertFalse(Topic.objects.filter(module=module).exists())

    def test_topic_list_reports_whether_resources_exist(self):
        course = Course.objects.create(
            category=self.category,
            title="Topic content indicator",
            slug="topic-content-indicator",
            short_description="Topic content indicator.",
            created_by=self.admin,
        )
        module = Module.objects.create(course=course, title="Module", slug="module")
        topic = Topic.objects.create(module=module, title="Topic", slug="topic")
        self.client.force_authenticate(self.admin)

        empty_response = self.client.get(f"/api/v1/admin/cms/topics/?module={module.pk}")
        empty_rows = empty_response.json().get("results", empty_response.json())
        self.assertFalse(empty_rows[0]["has_content"])

        MiniProject.objects.create(
            course=course,
            topic=topic,
            title="Course project",
            slug="course-project",
            problem_statement="This is optional course-level work.",
        )
        project_only_response = self.client.get(f"/api/v1/admin/cms/topics/?module={module.pk}")
        project_only_rows = project_only_response.json().get("results", project_only_response.json())
        self.assertFalse(project_only_rows[0]["has_content"])

        CodeExample.objects.create(
            topic=topic,
            title="Example",
            source_code="print('ok')",
        )

        populated_response = self.client.get(f"/api/v1/admin/cms/topics/?module={module.pk}")
        populated_rows = populated_response.json().get("results", populated_response.json())
        self.assertTrue(populated_rows[0]["has_content"])

    def test_archived_course_curriculum_cannot_be_deleted_through_nested_editor(self):
        course = Course.objects.create(
            category=self.category,
            title="Archived curriculum",
            slug="archived-curriculum",
            short_description="Archived hierarchy.",
            created_by=self.admin,
            status=Course.Status.ARCHIVED,
        )
        module = Module.objects.create(course=course, title="Protected module", slug="protected-module")
        self.client.force_authenticate(self.admin)

        response = self.client.delete(f"/api/v1/admin/cms/modules/{module.pk}/")

        self.assertEqual(response.status_code, 400)
        self.assertTrue(Module.objects.filter(pk=module.pk).exists())
        self.assertTrue(Course.objects.filter(pk=course.pk).exists())

    def test_course_list_includes_publication_history(self):
        published = Course.objects.create(
            category=self.category,
            title="Published course",
            slug="listed-published-course",
            short_description="Published.",
            status=Course.Status.PUBLISHED,
            created_by=self.admin,
        )
        draft = Course.objects.create(
            category=self.category,
            title="Draft course",
            slug="listed-draft-course",
            short_description="Draft.",
            created_by=self.admin,
        )
        AdminAuditLog.objects.create(
            actor=self.admin,
            action=AdminAuditLog.Action.PUBLISH,
            entity_type="Course",
            entity_id=str(published.pk),
        )
        self.client.force_authenticate(self.admin)
        response = self.client.get("/api/v1/admin/cms/courses/")
        self.assertEqual(response.status_code, 200)
        results = {item["id"]: item for item in response.json()["results"]}
        self.assertTrue(results[published.pk]["ever_published"])
        self.assertFalse(results[draft.pk]["ever_published"])

    def test_course_can_be_listed_as_coming_soon_then_returned_to_draft(self):
        course = Course.objects.create(
            category=self.category,
            title="Coming soon course",
            slug="coming-soon-admin-course",
            short_description="More learning content is on the way.",
            created_by=self.admin,
        )
        self.client.force_authenticate(self.content_manager)

        listed = self.client.post(f"/api/v1/admin/cms/courses/{course.pk}/coming-soon/")
        self.assertEqual(listed.status_code, 200, listed.content)
        course.refresh_from_db()
        self.assertEqual(course.status, Course.Status.COMING_SOON)
        self.assertEqual(self.client.get("/api/v1/courses/coming-soon-admin-course/").status_code, 200)
        self.assertEqual(
            self.client.get("/api/v1/courses/coming-soon-admin-course/curriculum/").status_code,
            404,
        )

        returned_to_draft = self.client.post(f"/api/v1/admin/cms/courses/{course.pk}/draft/")
        self.assertEqual(returned_to_draft.status_code, 200, returned_to_draft.content)
        course.refresh_from_db()
        self.assertEqual(course.status, Course.Status.DRAFT)
        self.assertEqual(self.client.get("/api/v1/courses/coming-soon-admin-course/").status_code, 404)

    def test_individual_topic_publication_does_not_require_internal_module_publication(self):
        course = Course.objects.create(
            category=self.category,
            title="Individual publication course",
            slug="individual-publication-course",
            short_description="A course for resource publication.",
            description="Published course description.",
            status=Course.Status.PUBLISHED,
            created_by=self.admin,
        )
        module = Module.objects.create(
            course=course,
            title="Draft module",
            slug="individual-module",
        )
        topic = Topic.objects.create(
            module=module,
            title="Draft topic",
            slug="individual-topic",
            introduction="Reviewed topic introduction.",
            display_order=1,
            requires_assessment=False,
        )
        self.client.force_authenticate(self.content_manager)

        published_topic = self.client.post(f"/api/v1/admin/cms/topics/{topic.pk}/publish/")
        self.assertEqual(published_topic.status_code, 200, published_topic.content)

        block_response = self.client.post("/api/v1/admin/cms/content-blocks/", {
            "topic": topic.pk,
            "block_type": "PARAGRAPH",
            "body": "Lesson content.",
        }, format="json")
        self.assertEqual(block_response.status_code, 201, block_response.content)
        block = ContentBlock.objects.get(pk=block_response.json()["id"])
        self.assertFalse(block.is_published)
        published_block = self.client.post(f"/api/v1/admin/cms/content-blocks/{block.pk}/publish/")
        self.assertEqual(published_block.status_code, 200, published_block.content)

        unpublished_block = self.client.post(f"/api/v1/admin/cms/content-blocks/{block.pk}/unpublish/")
        self.assertEqual(unpublished_block.status_code, 200, unpublished_block.content)
        updated_block = self.client.patch(
            f"/api/v1/admin/cms/content-blocks/{block.pk}/",
            {"body": "Changed historical content."},
            format="json",
        )
        self.assertEqual(updated_block.status_code, 200, updated_block.content)
        block.refresh_from_db()
        self.assertEqual(block.body, "Changed historical content.")
        self.assertTrue(AdminAuditLog.objects.filter(
            entity_type="ContentBlock",
            entity_id=str(block.pk),
            action=AdminAuditLog.Action.PUBLISH,
        ).exists())

    def test_curriculum_delete_archives_referenced_history_and_hard_deletes_unused_records(self):
        course = Course.objects.create(
            category=self.category,
            title="Deletion protection course",
            slug="deletion-protection-course",
            short_description="A draft course.",
            created_by=self.admin,
        )
        module = Module.objects.create(course=course, title="Module", slug="delete-protection-module")
        historical_module = Module.objects.create(
            course=course,
            title="Previously published module",
            slug="previously-published-module",
        )
        AdminAuditLog.objects.create(
            actor=self.admin,
            action=AdminAuditLog.Action.PUBLISH,
            entity_type="Module",
            entity_id=str(historical_module.pk),
        )
        protected_topic = Topic.objects.create(module=module, title="In progress", slug="in-progress")
        unused_topic = Topic.objects.create(module=module, title="Unused", slug="unused")
        TopicProgress.objects.create(student=self.student, topic=protected_topic)
        self.client.force_authenticate(self.content_manager)

        historical_delete = self.client.delete(
            f"/api/v1/admin/cms/modules/{historical_module.pk}/"
        )
        self.assertEqual(historical_delete.status_code, 204)
        self.assertFalse(Module.objects.filter(pk=historical_module.pk).exists())

        blocked = self.client.delete(f"/api/v1/admin/cms/topics/{protected_topic.pk}/")
        self.assertEqual(blocked.status_code, 200)
        self.assertTrue(blocked.json()["archived"])
        self.assertTrue(Topic.objects.filter(pk=protected_topic.pk).exists())
        self.assertFalse(Topic.objects.get(pk=protected_topic.pk).is_published)
        self.assertTrue(TopicProgress.objects.filter(topic=protected_topic).exists())

        deleted = self.client.delete(f"/api/v1/admin/cms/topics/{unused_topic.pk}/")
        self.assertEqual(deleted.status_code, 204)
        self.assertFalse(Topic.objects.filter(pk=unused_topic.pk).exists())
        self.assertTrue(AdminAuditLog.objects.filter(
            actor=self.content_manager,
            entity_type="Topic",
            action=AdminAuditLog.Action.DELETE,
        ).exists())
    def test_course_creation_generates_slug_and_accepts_optional_thumbnail(self):
        from io import BytesIO
        from PIL import Image

        image_buffer = BytesIO()
        Image.new("RGB", (1, 1), "white").save(image_buffer, format="PNG")
        png = image_buffer.getvalue()
        self.client.force_authenticate(self.admin)
        response = self.client.post("/api/v1/admin/cms/courses/", {
            "title": "Generated Slug Course",
            "slug": "",
            "category": self.category.id,
            "thumbnail": SimpleUploadedFile("thumbnail.png", png, content_type="image/png"),
            "short_description": "Generated slug.",
            "description": "Course description.",
            "difficulty": "BEGINNER",
            "language": "English",
            "estimated_duration_minutes": 60,
            "is_free": True,
            "sequential_learning_enabled": True,
            "display_order": 1,
            "status": "DRAFT",
        }, format="multipart")

        self.assertEqual(response.status_code, 201)
        course = Course.objects.get(pk=response.json()["id"])
        self.assertEqual(course.slug, "generated-slug-course")
        self.assertTrue(course.thumbnail)

    def test_course_creation_generates_slug_when_omitted_without_thumbnail(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post("/api/v1/admin/cms/courses/", {
            "title": "Omitted Slug Course",
            "category": self.category.id,
            "short_description": "Generated without an uploaded thumbnail.",
        }, format="json")

        self.assertEqual(response.status_code, 201)
        course = Course.objects.get(pk=response.json()["id"])
        self.assertEqual(course.slug, "omitted-slug-course")
        self.assertFalse(course.thumbnail)

    def test_course_create_rejects_duplicate_slug_and_edit_does_not_require_thumbnail(self):
        course = Course.objects.create(
            category=self.category,
            title="Original course",
            slug="original-course",
            short_description="Original.",
            description="Original description.",
            created_by=self.admin,
        )
        self.client.force_authenticate(self.admin)
        duplicate = self.client.post("/api/v1/admin/cms/courses/", {
            "title": "Duplicate",
            "slug": "original-course",
            "category": self.category.id,
            "short_description": "Duplicate.",
            "description": "Duplicate description.",
            "difficulty": "BEGINNER",
            "language": "English",
            "status": "DRAFT",
        }, format="json")
        self.assertEqual(duplicate.status_code, 400)
        self.assertIn("slug", duplicate.json())

        edit = self.client.patch(
            f"/api/v1/admin/cms/courses/{course.id}/",
            {"title": "Edited course"},
            format="json",
        )
        self.assertEqual(edit.status_code, 200)
        course.refresh_from_db()
        self.assertEqual(course.title, "Edited course")
        self.assertEqual(course.slug, "original-course")

        other_course = Course.objects.create(
            category=self.category,
            title="Another course",
            slug="another-course",
            short_description="Another course.",
            created_by=self.admin,
        )
        duplicate_edit = self.client.patch(
            f"/api/v1/admin/cms/courses/{course.id}/",
            {"slug": other_course.slug},
            format="json",
        )
        self.assertEqual(duplicate_edit.status_code, 400)
        self.assertIn("slug", duplicate_edit.json())
        course.refresh_from_db()
        self.assertEqual(course.slug, "original-course")

    def test_course_edit_retains_thumbnail_and_updates_all_editable_fields(self):
        from io import BytesIO
        from pathlib import Path
        from PIL import Image

        def image_upload(name, color):
            image_buffer = BytesIO()
            Image.new("RGB", (2, 2), color).save(image_buffer, format="PNG")
            return SimpleUploadedFile(name, image_buffer.getvalue(), content_type="image/png")

        with TemporaryDirectory() as media_root, override_settings(MEDIA_ROOT=media_root):
            self.client.force_authenticate(self.admin)
            created = self.client.post("/api/v1/admin/cms/courses/", {
                "title": "Editable course",
                "slug": "editable-course",
                "category": self.category.id,
                "short_description": "Before edit.",
                "description": "Original description.",
                "difficulty": "BEGINNER",
                "language": "English",
                "thumbnail": image_upload("original.png", "white"),
                "status": "DRAFT",
            }, format="multipart")
            self.assertEqual(created.status_code, 201)
            course_id = created.json()["id"]
            detail = self.client.get(f"/api/v1/admin/cms/courses/{course_id}/")
            self.assertEqual(detail.status_code, 200)
            current_thumbnail = detail.json()["thumbnail"]
            self.assertTrue(current_thumbnail.startswith("http"))

            rejected_payload = detail.json()
            rejected = self.client.patch(
                f"/api/v1/admin/cms/courses/{course_id}/",
                rejected_payload,
                format="json",
            )
            self.assertEqual(rejected.status_code, 400)
            self.assertIn("thumbnail", rejected.json())

            update_payload = {
                "title": "Edited course",
                "slug": "editable-course",
                "category": self.category.id,
                "short_description": "Updated short description.",
                "description": "Updated detailed description.",
                "difficulty": "INTERMEDIATE",
                "language": "English",
                "prerequisites": "Basic programming.",
                "learning_outcomes": "Build an application.",
                "estimated_duration_minutes": 90,
                "is_free": False,
                "sequential_learning_enabled": False,
                "display_order": 4,
                "status": "DRAFT",
            }
            updated = self.client.patch(
                f"/api/v1/admin/cms/courses/{course_id}/",
                update_payload,
                format="json",
            )
            self.assertEqual(updated.status_code, 200)
            course = Course.objects.get(pk=course_id)
            original_thumbnail_name = course.thumbnail.name
            self.assertEqual(course.title, "Edited course")
            self.assertEqual(course.slug, "editable-course")
            self.assertEqual(course.short_description, "Updated short description.")
            self.assertEqual(course.description, "Updated detailed description.")
            self.assertEqual(course.difficulty, "INTERMEDIATE")
            self.assertEqual(course.prerequisites, "Basic programming.")
            self.assertEqual(course.learning_outcomes, "Build an application.")
            self.assertEqual(course.estimated_duration_minutes, 90)
            self.assertFalse(course.is_free)
            self.assertFalse(course.sequential_learning_enabled)
            self.assertEqual(course.display_order, 4)
            self.assertTrue(Path(course.thumbnail.path).is_file())

            replacement = self.client.patch(
                f"/api/v1/admin/cms/courses/{course_id}/",
                {**update_payload, "thumbnail": image_upload("replacement.png", "blue")},
                format="multipart",
            )
            self.assertEqual(replacement.status_code, 200)
            course.refresh_from_db()
            self.assertNotEqual(course.thumbnail.name, original_thumbnail_name)
            self.assertTrue(course.thumbnail.name.endswith("replacement.png"))
            self.assertTrue(Path(course.thumbnail.path).is_file())

    def test_course_validation_and_publication_return_actionable_errors(self):
        course = Course.objects.create(
            category=self.category,
            title="Publish course",
            slug="publish-course",
            short_description="Publish.",
            created_by=self.admin,
        )
        self.client.force_authenticate(self.admin)
        invalid = self.client.post(f"/api/v1/admin/cms/courses/{course.id}/validate/")
        self.assertEqual(invalid.status_code, 400)
        self.assertTrue(invalid.json()["errors"])
        self.assertEqual(
            invalid.json()["errors"].count("The course must contain at least one topic."),
            1,
        )

        course.description = "Complete description."
        course.save(update_fields=["description", "updated_at"])
        valid = self.client.post(f"/api/v1/admin/cms/courses/{course.id}/validate/")
        self.assertEqual(valid.status_code, 400)
        self.assertIn("topic", str(valid.json()["errors"]).lower())

        publish = self.client.post(
            f"/api/v1/admin/cms/courses/{course.id}/publish/",
            {"topic_ids": []},
            format="json",
        )
        self.assertEqual(publish.status_code, 400)
        self.assertEqual(
            publish.json()["detail"].count("The course must contain at least one topic."),
            1,
        )
        course.refresh_from_db()
        self.assertEqual(course.status, Course.Status.DRAFT)

        module = Module.objects.create(
            course=course,
            title="Module",
            slug="module",
            display_order=1,
            is_published=True,
        )
        topic = Topic.objects.create(
            module=module,
            title="Topic",
            slug="topic",
            introduction="Introduction.",
            display_order=1,
            requires_assessment=True,
            is_published=True,
        )
        from apps.courses.models import ContentBlock
        ContentBlock.objects.create(
            topic=topic,
            block_type=ContentBlock.BlockType.PARAGRAPH,
            body="Lesson.",
            display_order=1,
            is_published=True,
            created_by=self.admin,
        )
        assessment = Assessment.objects.create(
            topic=topic,
            title="Assessment",
            is_required=True,
            is_published=True,
            display_order=1,
        )
        question = MCQQuestion.objects.create(
            assessment=assessment,
            question_text="Question?",
            marks=1,
            display_order=1,
        )
        MCQOption.objects.create(question=question, option_text="Correct", is_correct=True, display_order=1)
        MCQOption.objects.create(question=question, option_text="Wrong", is_correct=False, display_order=2)
        valid = self.client.post(f"/api/v1/admin/cms/courses/{course.id}/validate/")
        self.assertEqual(valid.status_code, 200)
        publish = self.client.post(
            f"/api/v1/admin/cms/courses/{course.id}/publish/",
            {"topic_ids": [topic.pk]},
            format="json",
        )
        self.assertEqual(publish.status_code, 200)
        course.refresh_from_db()
        self.assertEqual(course.status, Course.Status.PUBLISHED)

    def test_course_publication_only_activates_selected_validated_topics(self):
        course = Course.objects.create(
            category=self.category,
            title="Selected topics course",
            slug="selected-topics-course",
            short_description="Course with reviewed and draft topics.",
            description="A complete course description.",
            created_by=self.admin,
        )
        module = Module.objects.create(
            course=course,
            title="Module",
            slug="selected-topics-module",
            display_order=1,
        )
        selected_topic = Topic.objects.create(
            module=module,
            title="Reviewed topic",
            slug="reviewed-topic",
            introduction="Reviewed lesson introduction.",
            display_order=1,
            requires_assessment=False,
        )
        draft_topic = Topic.objects.create(
            module=module,
            title="Unreviewed topic",
            slug="unreviewed-topic",
            display_order=2,
            requires_assessment=False,
        )
        self.client.force_authenticate(self.admin)

        missing_selection = self.client.post(
            f"/api/v1/admin/cms/courses/{course.pk}/publish/",
            {},
            format="json",
        )
        self.assertEqual(missing_selection.status_code, 400)
        self.assertIn("topic_ids", missing_selection.json())

        invalid_selection = self.client.post(
            f"/api/v1/admin/cms/courses/{course.pk}/publish/",
            {"topic_ids": [draft_topic.pk]},
            format="json",
        )
        self.assertEqual(invalid_selection.status_code, 400)
        self.assertIn("no lesson content", str(invalid_selection.json()).lower())
        course.refresh_from_db()
        self.assertEqual(course.status, Course.Status.DRAFT)
        self.assertFalse(selected_topic.is_published)
        self.assertFalse(draft_topic.is_published)

        published = self.client.post(
            f"/api/v1/admin/cms/courses/{course.pk}/publish/",
            {"topic_ids": [selected_topic.pk]},
            format="json",
        )

        self.assertEqual(published.status_code, 200, published.content)
        course.refresh_from_db()
        selected_topic.refresh_from_db()
        draft_topic.refresh_from_db()
        module.refresh_from_db()
        self.assertEqual(course.status, Course.Status.PUBLISHED)
        self.assertTrue(selected_topic.is_published)
        self.assertFalse(draft_topic.is_published)
        self.assertTrue(module.is_published)
        curriculum = self.client.get(f"/api/v1/courses/{course.slug}/curriculum/")
        self.assertEqual(
            [row["id"] for row in curriculum.json()["topics"]],
            [selected_topic.pk],
        )

    def test_category_with_courses_cannot_be_deleted(self):
        course = Course.objects.create(
            category=self.category,
            title="Protected course",
            slug="protected-course",
            short_description="Protected.",
            created_by=self.admin,
        )
        self.client.force_authenticate(self.admin)
        response = self.client.delete(f"/api/v1/admin/cms/categories/{self.category.id}/")
        self.assertEqual(response.status_code, 400)
        self.assertTrue(Course.objects.filter(pk=course.pk).exists())

    def test_published_course_can_be_edited_and_deleted_when_unused(self):
        course = Course.objects.create(
            category=self.category,
            title="Published course",
            slug="published-course",
            short_description="Published.",
            description="Published description.",
            status=Course.Status.PUBLISHED,
            created_by=self.admin,
        )
        self.client.force_authenticate(self.admin)
        response = self.client.patch(
            f"/api/v1/admin/cms/courses/{course.id}/",
            {"is_free": False, "difficulty": "ADVANCED"},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.content)
        course.refresh_from_db()
        self.assertFalse(course.is_free)
        self.assertEqual(course.difficulty, "ADVANCED")
        deletion_preview = self.client.get(
            f"/api/v1/admin/cms/courses/{course.id}/delete-preview/"
        )
        self.assertTrue(deletion_preview.json()["can_delete"])
        self.assertTrue(deletion_preview.json()["archive_allowed"])
        deletion = self.client.delete(
            f"/api/v1/admin/cms/courses/{course.id}/",
            {"confirmation": course.title},
            format="json",
        )
        self.assertEqual(deletion.status_code, 204, deletion.content)
        self.assertFalse(Course.objects.filter(pk=course.pk).exists())

    def test_published_course_allows_all_existing_metadata_updates(self):
        course = Course.objects.create(
            category=self.category,
            title="Published metadata course",
            slug="published-metadata-course",
            short_description="Original summary.",
            description="Original description.",
            status=Course.Status.PUBLISHED,
            created_by=self.admin,
        )
        self.client.force_authenticate(self.admin)

        response = self.client.patch(
            f"/api/v1/admin/cms/courses/{course.id}/",
            {
                "title": "Updated published course",
                "short_description": "Updated summary.",
                "language": "Hindi",
                "estimated_duration_minutes": 90,
                "sequential_learning_enabled": False,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200, response.content)
        course.refresh_from_db()
        self.assertEqual(course.title, "Updated published course")
        self.assertEqual(course.slug, "published-metadata-course")
        self.assertEqual(course.short_description, "Updated summary.")
        self.assertEqual(course.language, "Hindi")
        self.assertEqual(course.estimated_duration_minutes, 90)
        self.assertFalse(course.sequential_learning_enabled)
        refreshed = self.client.get(f"/api/v1/admin/cms/courses/{course.id}/")
        self.assertEqual(refreshed.status_code, 200)
        self.assertEqual(refreshed.json()["title"], "Updated published course")
        self.assertEqual(refreshed.json()["short_description"], "Updated summary.")
        self.assertEqual(refreshed.json()["language"], "Hindi")
        metadata_update = AdminAuditLog.objects.filter(
            actor=self.admin,
            action=AdminAuditLog.Action.UPDATE,
            entity_type="Course",
            entity_id=str(course.pk),
        ).latest("id")
        self.assertEqual(metadata_update.metadata["fields"], [
            "estimated_duration_minutes",
            "language",
            "sequential_learning_enabled",
            "short_description",
            "title",
        ])

    def test_invalid_course_update_does_not_persist(self):
        course = Course.objects.create(
            category=self.category,
            title="Valid draft",
            slug="valid-draft",
            short_description="A valid summary.",
            created_by=self.admin,
        )
        self.client.force_authenticate(self.admin)

        response = self.client.patch(
            f"/api/v1/admin/cms/courses/{course.pk}/",
            {"short_description": ""},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        course.refresh_from_db()
        self.assertEqual(course.short_description, "A valid summary.")

    def test_previously_published_unused_curriculum_can_be_edited_and_deleted(self):
        course = Course.objects.create(
            category=self.category,
            title="CRUD course",
            slug="crud-course",
            short_description="Course for published CRUD regression.",
            description="A complete description.",
            created_by=self.admin,
        )
        module = Module.objects.create(
            course=course,
            title="Original module",
            slug="original-module",
            is_published=False,
        )
        topic = Topic.objects.create(
            module=module,
            title="Original topic",
            slug="original-topic",
            introduction="Original introduction.",
            is_published=False,
        )
        block = ContentBlock.objects.create(
            topic=topic,
            block_type=ContentBlock.BlockType.PARAGRAPH,
            body="Original lesson.",
            created_by=self.admin,
        )
        code = CodeExample.objects.create(
            topic=topic,
            title="Original example",
            source_code="print('original')",
        )
        interview = InterviewQuestion.objects.create(
            topic=topic,
            question="Original question?",
            short_answer="Original answer.",
            created_by=self.admin,
        )
        exercise = PracticeExercise.objects.create(
            topic=topic,
            title="Original exercise",
            problem_statement="Original problem.",
        )
        material = StudyMaterial.objects.create(
            topic=topic,
            title="Original material",
            resource_type=StudyMaterial.ResourceType.EXTERNAL_LINK,
            external_url="https://example.com/original",
        )
        assessment = Assessment.objects.create(
            topic=topic,
            title="Original assessment",
        )
        question = MCQQuestion.objects.create(
            assessment=assessment,
            question_text="Original MCQ?",
            marks=1,
        )
        MCQOption.objects.bulk_create([
            MCQOption(
                question=question,
                option_text=f"Choice {index + 1}",
                is_correct=index == 0,
                display_order=index + 1,
            )
            for index in range(4)
        ])
        project = MiniProject.objects.create(
            course=course,
            topic=topic,
            title="Original project",
            slug="original-project",
            problem_statement="Original project problem.",
        )
        historical_records = [
            module,
            topic,
            block,
            code,
            interview,
            exercise,
            material,
            assessment,
            project,
        ]
        for record in historical_records:
            AdminAuditLog.objects.create(
                actor=self.admin,
                action=AdminAuditLog.Action.PUBLISH,
                entity_type=record.__class__.__name__,
                entity_id=str(record.pk),
            )
            AdminAuditLog.objects.create(
                actor=self.admin,
                action=AdminAuditLog.Action.UPDATE,
                entity_type=record.__class__.__name__,
                entity_id=str(record.pk),
                metadata={"operation": "unpublish"},
            )

        self.client.force_authenticate(self.admin)
        edits = [
            ("modules", module, {"description": "Updated module."}),
            ("topics", topic, {"introduction": "Updated introduction."}),
            ("content-blocks", block, {"body": "Updated lesson."}),
            ("code-examples", code, {"source_code": "print('updated')"}),
            ("interview-questions", interview, {"short_answer": "Updated answer."}),
            ("practice-exercises", exercise, {"problem_statement": "Updated problem."}),
            ("study-materials", material, {"description": "Updated material."}),
            ("assessments", assessment, {"title": "Updated assessment"}),
            ("mcq-questions", question, {"question_text": "Updated MCQ?"}),
            ("projects", project, {"description": "Updated project."}),
        ]
        for resource, record, payload in edits:
            with self.subTest(resource=resource):
                response = self.client.patch(
                    f"/api/v1/admin/cms/{resource}/{record.pk}/",
                    payload,
                    format="json",
                )
                self.assertEqual(response.status_code, 200, response.content)

        deletions = [
            ("mcq-questions", question),
            ("assessments", assessment),
            ("content-blocks", block),
            ("code-examples", code),
            ("interview-questions", interview),
            ("practice-exercises", exercise),
            ("study-materials", material),
            ("projects", project),
            ("topics", topic),
            ("modules", module),
        ]
        for resource, record in deletions:
            with self.subTest(delete=resource):
                response = self.client.delete(
                    f"/api/v1/admin/cms/{resource}/{record.pk}/"
                )
                self.assertEqual(response.status_code, 204, response.content)

    def test_referenced_curriculum_and_assessments_are_archived_without_losing_history(self):
        course = Course.objects.create(
            category=self.category,
            title="History course",
            slug="history-course",
            short_description="Course with learner history.",
            description="A complete description.",
            status=Course.Status.PUBLISHED,
            created_by=self.admin,
        )
        module = Module.objects.create(
            course=course,
            title="Referenced module",
            slug="referenced-module",
            is_published=True,
        )
        topic = Topic.objects.create(
            module=module,
            title="Referenced topic",
            slug="referenced-topic",
            is_published=True,
        )
        assessment = Assessment.objects.create(
            topic=topic,
            title="Referenced assessment",
            is_published=True,
        )
        progress = TopicProgress.objects.create(student=self.student, topic=topic)
        bookmark = Bookmark.objects.create(student=self.student, topic=topic)
        attempt = AssessmentAttempt.objects.create(
            student=self.student,
            assessment=assessment,
            attempt_number=1,
            passing_percentage_snapshot=80,
            question_snapshot={"questions": [{"question_text": "Historical question"}]},
        )
        self.client.force_authenticate(self.admin)

        topic_delete = self.client.delete(
            f"/api/v1/admin/cms/topics/{topic.pk}/"
        )
        self.assertEqual(topic_delete.status_code, 200, topic_delete.content)
        self.assertTrue(topic_delete.json()["archived"])
        self.assertFalse(Topic.objects.get(pk=topic.pk).is_published)
        self.assertTrue(TopicProgress.objects.filter(pk=progress.pk).exists())
        self.assertTrue(Bookmark.objects.filter(pk=bookmark.pk).exists())
        self.assertEqual(
            self.client.get(f"/api/v1/admin/cms/topics/{topic.pk}/").status_code,
            404,
        )

        assessment_delete = self.client.delete(
            f"/api/v1/admin/cms/assessments/{assessment.pk}/"
        )
        self.assertEqual(assessment_delete.status_code, 200, assessment_delete.content)
        self.assertTrue(assessment_delete.json()["archived"])
        self.assertFalse(Assessment.objects.get(pk=assessment.pk).is_published)
        attempt.refresh_from_db()
        self.assertEqual(
            attempt.question_snapshot,
            {"questions": [{"question_text": "Historical question"}]},
        )
        self.assertTrue(AssessmentAttempt.objects.filter(pk=attempt.pk).exists())
        self.assertEqual(
            self.client.get(f"/api/v1/admin/cms/assessments/?topic={topic.pk}").json()["results"],
            [],
        )

        module_delete = self.client.delete(
            f"/api/v1/admin/cms/modules/{module.pk}/"
        )
        self.assertEqual(module_delete.status_code, 200, module_delete.content)
        self.assertTrue(module_delete.json()["archived"])
        self.assertFalse(Module.objects.get(pk=module.pk).is_published)
        self.assertTrue(TopicProgress.objects.filter(pk=progress.pk).exists())

    def test_editing_or_deleting_current_mcq_preserves_attempt_snapshot_and_score(self):
        course = Course.objects.create(
            category=self.category,
            title="Snapshot course",
            slug="snapshot-course",
            short_description="Course for snapshot regression.",
            description="A complete description.",
            status=Course.Status.PUBLISHED,
            created_by=self.admin,
        )
        module = Module.objects.create(course=course, title="Snapshot module", slug="snapshot-module", is_published=True)
        topic = Topic.objects.create(module=module, title="Snapshot topic", slug="snapshot-topic", is_published=True)
        assessment = Assessment.objects.create(topic=topic, title="Snapshot assessment", is_published=True)
        question = MCQQuestion.objects.create(assessment=assessment, question_text="Original question?", marks=2)
        options = MCQOption.objects.bulk_create([
            MCQOption(
                question=question,
                option_text=f"Original choice {index + 1}",
                is_correct=index == 0,
                display_order=index + 1,
            )
            for index in range(4)
        ])
        options = list(question.options.order_by("display_order"))
        snapshot = {
            "assessment_id": assessment.pk,
            "passing_percentage": 80,
            "questions": [{
                "question_id": str(question.pk),
                "question_text": question.question_text,
                "correct_option_id": str(options[0].pk),
                "marks": question.marks,
                "options": [
                    {"option_id": str(option.pk), "option_text": option.option_text}
                    for option in options
                ],
            }],
        }
        attempt = AssessmentAttempt.objects.create(
            student=self.student,
            assessment=assessment,
            attempt_number=1,
            status=AssessmentAttempt.Status.SUBMITTED,
            total_questions=1,
            answered_questions=1,
            correct_answers=1,
            total_marks=2,
            obtained_marks=2,
            percentage=100,
            passing_percentage_snapshot=80,
            question_snapshot=snapshot,
            is_passed=True,
        )
        self.client.force_authenticate(self.admin)

        updated = self.client.patch(
            f"/api/v1/admin/cms/mcq-questions/{question.pk}/",
            {
                "question_text": "Revised current question?",
                "options": [
                    {"id": option.pk, "option_text": f"Revised choice {index + 1}", "is_correct": index == 1, "display_order": index + 1}
                    for index, option in enumerate(options)
                ],
            },
            format="json",
        )
        self.assertEqual(updated.status_code, 200, updated.content)
        attempt.refresh_from_db()
        self.assertEqual(attempt.question_snapshot, snapshot)
        self.assertEqual(attempt.obtained_marks, 2)
        self.assertTrue(attempt.is_passed)

        deleted = self.client.delete(f"/api/v1/admin/cms/mcq-questions/{question.pk}/")
        self.assertEqual(deleted.status_code, 204, deleted.content)
        self.assertFalse(MCQQuestion.objects.filter(pk=question.pk).exists())
        attempt.refresh_from_db()
        self.assertEqual(attempt.question_snapshot, snapshot)
        self.assertEqual(attempt.obtained_marks, 2)
        self.assertTrue(attempt.is_passed)

    def test_course_deletion_preview_and_delete_require_admin_and_title_confirmation(self):
        course = Course.objects.create(
            category=self.category,
            title="Safe draft",
            slug="safe-draft",
            short_description="Unused draft.",
            created_by=self.admin,
        )
        module = Module.objects.create(course=course, title="Module", slug="module")
        topic = Topic.objects.create(module=module, title="Topic", slug="topic")
        ContentBlock.objects.create(
            topic=topic,
            block_type=ContentBlock.BlockType.PARAGRAPH,
            body="Draft lesson.",
            created_by=self.admin,
        )
        assessment = Assessment.objects.create(topic=topic, title="Draft quiz")
        self.client.force_authenticate(self.content_manager)
        preview_denied = self.client.get(
            f"/api/v1/admin/cms/courses/{course.id}/delete-preview/"
        )
        delete_denied = self.client.delete(
            f"/api/v1/admin/cms/courses/{course.id}/",
            {"confirmation": course.title},
            format="json",
        )
        self.assertEqual(preview_denied.status_code, 403)
        self.assertEqual(delete_denied.status_code, 403)

        self.client.force_authenticate(self.admin)
        preview = self.client.get(f"/api/v1/admin/cms/courses/{course.id}/delete-preview/")
        self.assertEqual(preview.status_code, 200)
        self.assertTrue(preview.json()["can_delete"])
        counts = preview.json()["counts"]
        self.assertEqual(
            {key: counts[key] for key in ("modules", "topics", "assessments", "resources", "enrollments")},
            {"modules": 1, "topics": 1, "assessments": 1, "resources": 1, "enrollments": 0},
        )
        missing_confirmation = self.client.delete(
            f"/api/v1/admin/cms/courses/{course.id}/",
            {"confirmation": ""},
            format="json",
        )
        self.assertEqual(missing_confirmation.status_code, 400)
        self.assertIn("confirmation", missing_confirmation.json())
        self.assertTrue(Course.objects.filter(pk=course.pk).exists())

        deleted = self.client.delete(
            f"/api/v1/admin/cms/courses/{course.id}/",
            {"confirmation": course.title},
            format="json",
        )
        self.assertEqual(deleted.status_code, 204)
        self.assertFalse(Course.objects.filter(pk=course.pk).exists())
        self.assertFalse(Module.objects.filter(pk=module.pk).exists())
        self.assertFalse(Topic.objects.filter(pk=topic.pk).exists())
        self.assertFalse(Assessment.objects.filter(pk=assessment.pk).exists())
        deletion_log = AdminAuditLog.objects.get(
            action=AdminAuditLog.Action.DELETE,
            entity_type="Course",
            entity_id=str(course.pk),
        )
        self.assertEqual(deletion_log.metadata["title"], course.title)
        self.assertEqual(deletion_log.metadata["counts"]["resources"], 1)

        archived_course = Course.objects.create(
            category=self.category,
            title="Archived draft",
            slug="archived-draft",
            short_description="Unused archived course.",
            status=Course.Status.ARCHIVED,
            created_by=self.admin,
        )
        archived_delete = self.client.delete(
            f"/api/v1/admin/cms/courses/{archived_course.id}/",
            {"confirmation": archived_course.title},
            format="json",
        )
        self.assertEqual(archived_delete.status_code, 204)
        self.assertFalse(Course.objects.filter(pk=archived_course.pk).exists())

    def test_course_deletion_is_blocked_by_learner_and_internship_records(self):
        course = Course.objects.create(
            category=self.category,
            title="Protected draft",
            slug="protected-draft",
            short_description="Has learner history.",
            created_by=self.admin,
        )
        module = Module.objects.create(course=course, title="Module", slug="protected-module")
        topic = Topic.objects.create(module=module, title="Topic", slug="protected-topic")
        assessment = Assessment.objects.create(topic=topic, title="Quiz")
        Enrollment.objects.create(student=self.student, course=course)
        TopicProgress.objects.create(student=self.student, topic=topic)
        AssessmentAttempt.objects.create(
            student=self.student,
            assessment=assessment,
            attempt_number=1,
            passing_percentage_snapshot=80,
        )
        program = InternshipProgram.objects.create(
            course=course,
            slug="protected-internship",
            title="Protected internship",
            description="Linked program.",
        )
        plan = InternshipPlan.objects.create(
            slug="protected-plan",
            name="Protected plan",
            duration_days=30,
            price="299.00",
            description="Test plan.",
        )
        program.plans.add(plan)
        internship_enrollment = InternshipEnrollment.objects.create(
            student=self.student,
            program=program,
            plan=plan,
            snapshot_price="299.00",
            snapshot_duration_days=30,
        )
        InternshipPayment.objects.create(enrollment=internship_enrollment, amount="299.00")
        InternshipCertificate.objects.create(
            enrollment=internship_enrollment,
            student_name="Test student",
            program_name=program.title,
            duration_days=30,
            starts_at=timezone.now(),
            completion_date=timezone.localdate(),
        )

        self.client.force_authenticate(self.admin)
        preview = self.client.get(f"/api/v1/admin/cms/courses/{course.id}/delete-preview/")
        self.assertEqual(preview.status_code, 200)
        summary = preview.json()
        self.assertFalse(summary["can_delete"])
        self.assertEqual(summary["counts"]["enrollments"], 1)
        self.assertEqual(summary["counts"]["topic_progress"], 1)
        self.assertEqual(summary["counts"]["assessment_attempts"], 1)
        self.assertEqual(summary["counts"]["internship_programs"], 1)
        self.assertEqual(summary["counts"]["internship_enrollments"], 1)
        self.assertEqual(summary["counts"]["payments"], 1)
        self.assertEqual(summary["counts"]["certificates"], 1)
        self.assertTrue(summary["archive_allowed"])

        response = self.client.delete(
            f"/api/v1/admin/cms/courses/{course.id}/",
            {"confirmation": course.title},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("blocking_reasons", response.json())
        self.assertTrue(Course.objects.filter(pk=course.pk).exists())
        self.assertTrue(Enrollment.objects.filter(course=course).exists())
        self.assertTrue(TopicProgress.objects.filter(topic=topic).exists())
        self.assertTrue(AssessmentAttempt.objects.filter(assessment=assessment).exists())

    def test_unpublish_and_restore_preserve_immutable_published_history(self):
        course = Course.objects.create(
            category=self.category,
            title="Previously published",
            slug="previously-published",
            short_description="Published course.",
            description="Published course description.",
            status=Course.Status.PUBLISHED,
            created_by=self.admin,
        )
        AdminAuditLog.objects.create(
            actor=self.admin,
            action=AdminAuditLog.Action.PUBLISH,
            entity_type="Course",
            entity_id=str(course.pk),
        )
        self.client.force_authenticate(self.admin)
        unpublish = self.client.post(f"/api/v1/admin/cms/courses/{course.id}/unpublish/")
        self.assertEqual(unpublish.status_code, 200)
        course.refresh_from_db()
        self.assertEqual(course.status, Course.Status.DRAFT)
        detail = self.client.get(f"/api/v1/admin/cms/courses/{course.id}/")
        self.assertTrue(detail.json()["ever_published"])

        archive = self.client.post(f"/api/v1/admin/cms/courses/{course.id}/archive/")
        self.assertEqual(archive.status_code, 200)
        archived_edit = self.client.patch(
            f"/api/v1/admin/cms/courses/{course.id}/",
            {"title": "Archived edit"},
            format="json",
        )
        self.assertEqual(archived_edit.status_code, 400)
        restore = self.client.post(f"/api/v1/admin/cms/courses/{course.id}/restore/")
        self.assertEqual(restore.status_code, 200)

        curriculum_edit = self.client.patch(
            f"/api/v1/admin/cms/courses/{course.id}/",
            {"title": "Changed", "sequential_learning_enabled": False},
            format="json",
        )
        self.assertEqual(curriculum_edit.status_code, 200)
        course.refresh_from_db()
        self.assertEqual(course.title, "Changed")
        self.assertFalse(course.sequential_learning_enabled)
        self.assertTrue(self.client.get(f"/api/v1/admin/cms/courses/{course.id}/").json()["ever_published"])

        course.refresh_from_db()
        self.assertEqual(course.status, Course.Status.DRAFT)
        self.assertTrue(self.client.get(f"/api/v1/admin/cms/courses/{course.id}/").json()["ever_published"])

    def test_published_course_revisions_preserve_history_and_publish_new_drafts(self):
        course = Course.objects.create(
            category=self.category,
            title="Revision course",
            slug="revision-course",
            short_description="Course used to verify safe revisions.",
            description="A complete description for publication.",
            created_by=self.admin,
        )
        module = Module.objects.create(
            course=course,
            title="Original module",
            slug="original-module",
            display_order=1,
        )
        topic = Topic.objects.create(
            module=module,
            title="Original topic",
            slug="original-topic",
            introduction="Original introduction.",
            learning_objectives="Original learning objectives.",
            display_order=1,
            requires_assessment=True,
        )
        block = ContentBlock.objects.create(
            topic=topic,
            block_type=ContentBlock.BlockType.PARAGRAPH,
            body="Original published lesson.",
            display_order=1,
            created_by=self.admin,
        )
        assessment = Assessment.objects.create(
            topic=topic,
            title="Original assessment",
            is_required=True,
            display_order=1,
        )
        question = MCQQuestion.objects.create(
            assessment=assessment,
            question_text="Original question?",
            marks=2,
            display_order=1,
        )
        MCQOption.objects.bulk_create([
            MCQOption(question=question, option_text=f"Option {index + 1}", is_correct=index == 0, display_order=index + 1)
            for index in range(4)
        ])
        self.client.force_authenticate(self.admin)

        published = self.client.post(
            f"/api/v1/admin/cms/courses/{course.id}/publish/",
            {"topic_ids": [topic.pk]},
            format="json",
        )
        self.assertEqual(published.status_code, 200, published.content)
        course.refresh_from_db()
        module = Module.objects.select_related("course__category").get(pk=module.pk)
        topic = Topic.objects.select_related("module__course__category").get(pk=topic.pk)
        block.refresh_from_db()
        assessment.refresh_from_db()
        self.assertEqual(course.status, Course.Status.PUBLISHED)
        self.assertTrue(module.is_publicly_visible())
        self.assertTrue(topic.is_publicly_visible())
        self.assertTrue(block.is_published)
        self.assertTrue(assessment.is_published)

        blocked_module = self.client.post("/api/v1/admin/cms/modules/", {
            "course": course.pk,
            "title": "Draft while published",
            "slug": "draft-while-published",
            "display_order": 2,
        }, format="json")
        self.assertEqual(blocked_module.status_code, 201, blocked_module.content)
        published_course_module = Module.objects.get(pk=blocked_module.json()["id"])
        self.assertEqual(course.status, Course.Status.PUBLISHED)
        self.assertFalse(published_course_module.is_published)

        published_module = self.client.post(
            f"/api/v1/admin/cms/modules/{published_course_module.pk}/publish/"
        )
        self.assertEqual(published_module.status_code, 200, published_module.content)
        published_course_module.refresh_from_db()
        published_topic_response = self.client.post("/api/v1/admin/cms/topics/", {
            "module": published_course_module.pk,
            "title": "Draft topic in published course",
            "slug": "draft-topic-in-published-course",
            "introduction": "Draft topic introduction.",
            "display_order": 1,
            "requires_assessment": False,
        }, format="json")
        self.assertEqual(published_topic_response.status_code, 201, published_topic_response.content)
        published_course_topic = Topic.objects.get(pk=published_topic_response.json()["id"])
        self.assertFalse(published_course_topic.is_publicly_visible())

        published_topic = self.client.post(
            f"/api/v1/admin/cms/topics/{published_course_topic.pk}/publish/"
        )
        self.assertEqual(published_topic.status_code, 200, published_topic.content)
        published_course_topic.refresh_from_db()
        self.assertTrue(published_course_topic.is_publicly_visible())

        published_block_response = self.client.post("/api/v1/admin/cms/content-blocks/", {
            "topic": published_course_topic.pk,
            "block_type": "PARAGRAPH",
            "body": "A draft block for the published course.",
            "display_order": 1,
        }, format="json")
        self.assertEqual(published_block_response.status_code, 201, published_block_response.content)
        published_block = ContentBlock.objects.get(pk=published_block_response.json()["id"])
        self.assertFalse(published_block.is_published)
        published_block_status = self.client.post(
            f"/api/v1/admin/cms/content-blocks/{published_block.pk}/publish/"
        )
        self.assertEqual(published_block_status.status_code, 200, published_block_status.content)
        published_block.refresh_from_db()
        self.assertTrue(AdminAuditLog.objects.filter(
            actor=self.admin,
            action=AdminAuditLog.Action.PUBLISH,
            entity_type="ContentBlock",
            entity_id=str(published_block.pk),
        ).exists())

        enrollment = Enrollment.objects.create(student=self.student, course=course)
        progress = TopicProgress.objects.create(
            student=self.student,
            topic=topic,
            status=TopicProgress.Status.COMPLETED,
            assessment_passed=True,
        )
        bookmark = Bookmark.objects.create(student=self.student, topic=topic)
        snapshot = {
            "question-1": {
                "question_text": question.question_text,
                "options": [
                    {"id": option.pk, "text": option.option_text}
                    for option in question.options.order_by("display_order")
                ],
                "correct_option_id": question.options.get(is_correct=True).pk,
                "marks": question.marks,
            }
        }
        attempt = AssessmentAttempt.objects.create(
            student=self.student,
            assessment=assessment,
            attempt_number=1,
            status=AssessmentAttempt.Status.SUBMITTED,
            total_questions=1,
            answered_questions=1,
            correct_answers=1,
            total_marks=2,
            obtained_marks=2,
            percentage=100,
            passing_percentage_snapshot=80,
            question_snapshot=snapshot,
            is_passed=True,
        )
        original_ids = (course.pk, module.pk, topic.pk)

        unpublished = self.client.post(f"/api/v1/admin/cms/courses/{course.id}/unpublish/")
        self.assertEqual(unpublished.status_code, 200)
        course.refresh_from_db()
        topic = Topic.objects.select_related("module__course__category").get(pk=topic.pk)
        self.assertFalse(topic.is_publicly_visible())

        new_module_response = self.client.post("/api/v1/admin/cms/modules/", {
            "course": course.pk,
            "title": "New module",
            "display_order": 3,
            "is_published": True,
        }, format="json")
        self.assertEqual(new_module_response.status_code, 201, new_module_response.content)
        new_module = Module.objects.get(pk=new_module_response.json()["id"])
        self.assertEqual(new_module.slug, "new-module")
        self.assertFalse(new_module.is_published)
        duplicate_module_response = self.client.post("/api/v1/admin/cms/modules/", {
            "course": course.pk,
            "title": "New module",
            "display_order": 4,
        }, format="json")
        self.assertEqual(duplicate_module_response.status_code, 400)
        self.assertIn("slug", duplicate_module_response.json())
        new_topic_response = self.client.post("/api/v1/admin/cms/topics/", {
            "module": new_module.pk,
            "title": "New topic",
            "introduction": "New lesson introduction.",
            "learning_objectives": "New learning objectives.",
            "display_order": 1,
            "requires_assessment": False,
            "is_published": True,
        }, format="json")
        self.assertEqual(new_topic_response.status_code, 201, new_topic_response.content)
        new_topic = Topic.objects.get(pk=new_topic_response.json()["id"])
        self.assertEqual(new_topic.slug, "new-topic")
        self.assertFalse(new_topic.is_published)
        published_new_module = self.client.post(f"/api/v1/admin/cms/modules/{new_module.pk}/publish/")
        self.assertEqual(published_new_module.status_code, 200, published_new_module.content)
        published_new_topic = self.client.post(f"/api/v1/admin/cms/topics/{new_topic.pk}/publish/")
        self.assertEqual(published_new_topic.status_code, 200, published_new_topic.content)
        duplicate_topic_response = self.client.post("/api/v1/admin/cms/topics/", {
            "module": new_module.pk,
            "title": "New topic",
            "display_order": 2,
            "requires_assessment": False,
        }, format="json")
        self.assertEqual(duplicate_topic_response.status_code, 400)
        self.assertIn("slug", duplicate_topic_response.json())
        new_block_response = self.client.post("/api/v1/admin/cms/content-blocks/", {
            "topic": new_topic.pk,
            "block_type": "PARAGRAPH",
            "body": "Draft lesson content.",
            "display_order": 1,
            "is_published": True,
        }, format="json")
        self.assertEqual(new_block_response.status_code, 201, new_block_response.content)
        new_block = ContentBlock.objects.get(pk=new_block_response.json()["id"])
        self.assertFalse(new_block.is_published)
        code_response = self.client.post("/api/v1/admin/cms/code-examples/", {
            "topic": new_topic.pk,
            "title": "Draft example",
            "source_code": "print('draft')",
            "display_order": 1,
            "is_published": True,
        }, format="json")
        self.assertEqual(code_response.status_code, 201, code_response.content)
        code_example = CodeExample.objects.get(pk=code_response.json()["id"])
        self.assertFalse(code_example.is_published)
        interview_response = self.client.post("/api/v1/admin/cms/interview-questions/", {
            "topic": new_topic.pk,
            "question": "Draft interview question?",
            "short_answer": "Draft answer.",
            "display_order": 1,
            "is_published": True,
        }, format="json")
        self.assertEqual(interview_response.status_code, 201, interview_response.content)
        interview = InterviewQuestion.objects.get(pk=interview_response.json()["id"])
        self.assertFalse(interview.is_published)
        exercise_response = self.client.post("/api/v1/admin/cms/practice-exercises/", {
            "topic": new_topic.pk,
            "title": "Draft exercise",
            "problem_statement": "Complete this exercise.",
            "display_order": 1,
            "is_published": True,
        }, format="json")
        self.assertEqual(exercise_response.status_code, 201, exercise_response.content)
        exercise = PracticeExercise.objects.get(pk=exercise_response.json()["id"])
        self.assertFalse(exercise.is_published)
        material_response = self.client.post("/api/v1/admin/cms/study-materials/", {
            "topic": new_topic.pk,
            "title": "Draft reference",
            "resource_type": "EXTERNAL_LINK",
            "external_url": "https://example.com/reference",
            "display_order": 1,
            "is_published": True,
        }, format="json")
        self.assertEqual(material_response.status_code, 201, material_response.content)
        material = StudyMaterial.objects.get(pk=material_response.json()["id"])
        self.assertFalse(material.is_published)
        project_response = self.client.post("/api/v1/admin/cms/projects/", {
            "course": course.pk,
            "topic": new_topic.pk,
            "title": "Draft project",
            "slug": "draft-project",
            "problem_statement": "Build a small project.",
            "display_order": 1,
            "is_published": True,
        }, format="json")
        self.assertEqual(project_response.status_code, 201, project_response.content)
        project = MiniProject.objects.get(pk=project_response.json()["id"])
        self.assertFalse(project.is_published)
        self.assertFalse(new_topic.is_publicly_visible())

        published_block_edit = self.client.patch(
            f"/api/v1/admin/cms/content-blocks/{block.pk}/",
            {"body": "Changed in place."},
            format="json",
        )
        self.assertEqual(published_block_edit.status_code, 200, published_block_edit.content)
        protected_assessment_edit = self.client.patch(
            f"/api/v1/admin/cms/assessments/{assessment.pk}/",
            {"title": "Changed in place"},
            format="json",
        )
        self.assertEqual(protected_assessment_edit.status_code, 200, protected_assessment_edit.content)
        protected_question_edit = self.client.patch(
            f"/api/v1/admin/cms/mcq-questions/{question.pk}/",
            {"question_text": "Changed in place?"},
            format="json",
        )
        self.assertEqual(protected_question_edit.status_code, 200, protected_question_edit.content)

        duplicate = self.client.post(f"/api/v1/admin/cms/assessments/{assessment.pk}/duplicate/")
        self.assertEqual(duplicate.status_code, 201, duplicate.content)
        assessment_revision = Assessment.objects.get(pk=duplicate.json()["id"])
        self.assertFalse(assessment_revision.is_published)
        self.assertEqual(assessment_revision.questions.count(), 1)

        for resource, instance in (
            ("content-blocks", new_block),
            ("code-examples", code_example),
            ("interview-questions", interview),
            ("practice-exercises", exercise),
            ("study-materials", material),
            ("projects", project),
        ):
            approved = self.client.post(
                f"/api/v1/admin/cms/{resource}/{instance.pk}/publish/"
            )
            self.assertEqual(approved.status_code, 200, approved.content)

        validated = self.client.post(f"/api/v1/admin/cms/courses/{course.pk}/validate/")
        self.assertEqual(validated.status_code, 200, validated.content)
        republished = self.client.post(
            f"/api/v1/admin/cms/courses/{course.pk}/publish/",
            {"topic_ids": [topic.pk, new_topic.pk]},
            format="json",
        )
        self.assertEqual(republished.status_code, 200, republished.content)

        course.refresh_from_db()
        module.refresh_from_db()
        topic.refresh_from_db()
        new_module = Module.objects.select_related("course__category").get(pk=new_module.pk)
        new_topic = Topic.objects.select_related("module__course__category").get(pk=new_topic.pk)
        new_block.refresh_from_db()
        code_example.refresh_from_db()
        interview.refresh_from_db()
        exercise.refresh_from_db()
        material.refresh_from_db()
        project.refresh_from_db()
        assessment_revision.refresh_from_db()
        attempt.refresh_from_db()
        self.assertEqual((course.pk, module.pk, topic.pk), original_ids)
        self.assertEqual(course.status, Course.Status.PUBLISHED)
        self.assertTrue(new_module.is_publicly_visible())
        self.assertTrue(new_topic.is_publicly_visible())
        self.assertTrue(new_block.is_published)
        self.assertTrue(code_example.is_published)
        self.assertTrue(interview.is_published)
        self.assertTrue(exercise.is_published)
        self.assertTrue(material.is_published)
        self.assertTrue(project.is_published)
        self.assertFalse(assessment_revision.is_published)
        self.assertTrue(Enrollment.objects.filter(pk=enrollment.pk, course=course).exists())
        self.assertTrue(TopicProgress.objects.filter(pk=progress.pk, topic=topic).exists())
        self.assertTrue(Bookmark.objects.filter(pk=bookmark.pk, topic=topic).exists())
        self.assertEqual(attempt.question_snapshot, snapshot)
        self.assertEqual(attempt.obtained_marks, 2)
        self.assertTrue(attempt.is_passed)

    def test_course_duplicate_is_always_a_draft_and_audited(self):
        source = Course.objects.create(
            category=self.category,
            title="Published source",
            slug="published-source",
            short_description="Source course.",
            status=Course.Status.PUBLISHED,
            created_by=self.admin,
        )
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            f"/api/v1/admin/cms/courses/{source.id}/duplicate/"
        )
        self.assertEqual(response.status_code, 201)
        duplicate = Course.objects.get(pk=response.json()["id"])
        self.assertEqual(duplicate.status, Course.Status.DRAFT)
        self.assertIsNone(duplicate.published_at)
        self.assertTrue(AdminAuditLog.objects.filter(
            actor=self.admin,
            action=AdminAuditLog.Action.DUPLICATE,
            entity_type="Course",
            entity_id=str(duplicate.pk),
        ).exists())

    def test_import_is_transactional_and_draft_only(self):
        payload = {
            "format_version": 1,
            "course": {
                "title": "Imported Course",
                "slug": "imported-course",
                "category": "programming",
                "short_description": "Imported.",
                "description": "Complete imported course.",
                "difficulty": "BEGINNER",
                "language": "English",
                "is_free": True,
                "sequential_learning_enabled": True,
            },
            "modules": [{
                "title": "Module 1",
                "slug": "module-1",
                "display_order": 1,
                "topics": [{
                    "title": "Topic 1",
                    "slug": "topic-1",
                    "introduction": "Introduction.",
                    "learning_objectives": "Learn.",
                    "display_order": 1,
                    "content_blocks": [{
                        "block_type": "PARAGRAPH",
                        "body": "Lesson text.",
                        "display_order": 1,
                    }],
                    "practice_exercises": [{
                        "title": "Exercise",
                        "problem_statement": "Solve it.",
                        "requirements": ["Use Python"],
                        "difficulty": "BEGINNER",
                        "programming_language": "Python",
                        "hints": ["Start small"],
                        "solution_code": "print('ok')",
                        "display_order": 1,
                    }],
                    "study_materials": [{
                        "title": "External material",
                        "description": "Public reference.",
                        "resource_type": "EXTERNAL_LINK",
                        "external_url": "https://example.com/material",
                        "display_order": 1,
                    }],
                    "projects": [{
                        "title": "Project",
                        "slug": "project",
                        "description": "Project summary.",
                        "problem_statement": "Build it.",
                        "requirements": ["Use functions"],
                        "technologies": ["Python"],
                        "instructions": "Implement and test.",
                        "expected_result": "Working project.",
                        "difficulty": "BEGINNER",
                        "estimated_duration": 60,
                        "display_order": 1,
                    }],
                    "assessments": [{
                        "title": "Assessment",
                        "passing_percentage": 80,
                        "is_required": True,
                        "display_order": 1,
                        "questions": [{
                            "question_text": "Which option?",
                            "marks": 1,
                            "display_order": 1,
                            "options": [
                                {"option_text": "A", "is_correct": True, "display_order": 1},
                                {"option_text": "B", "is_correct": False, "display_order": 2},
                                {"option_text": "C", "is_correct": False, "display_order": 3},
                                {"option_text": "D", "is_correct": False, "display_order": 4},
                            ],
                        }],
                    }],
                }],
            }],
        }
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            "/api/v1/admin/cms/courses/import/",
            {"file": SimpleUploadedFile("course.json", __import__("json").dumps(payload).encode(), content_type="application/json")},
            format="multipart",
        )
        self.assertEqual(response.status_code, 201)
        course = Course.objects.get(slug="imported-course")
        self.assertEqual(course.status, Course.Status.DRAFT)
        self.assertEqual(course.modules.count(), 1)
        self.assertEqual(course.modules.get().topics.count(), 1)
        topic = course.modules.get().topics.get()
        self.assertEqual(topic.content_blocks.count(), 1)
        self.assertEqual(topic.practice_exercises.count(), 1)
        self.assertEqual(topic.study_materials.count(), 1)
        self.assertEqual(topic.mini_projects.count(), 1)
        self.assertEqual(topic.assessments.count(), 1)
        self.assertEqual(topic.assessments.get().questions.get().options.count(), 4)
        self.assertEqual(AdminAuditLog.objects.filter(action=AdminAuditLog.Action.IMPORT).count(), 1)

        duplicate = self.client.post(
            "/api/v1/admin/cms/courses/import/",
            {"file": SimpleUploadedFile("course.json", __import__("json").dumps(payload).encode(), content_type="application/json")},
            format="multipart",
        )
        self.assertEqual(duplicate.status_code, 409)
        self.assertEqual(Course.objects.filter(slug="imported-course").count(), 1)

    def test_import_rollback_on_invalid_resource(self):
        payload = {
            "course": {
                "title": "Rollback Course",
                "slug": "rollback-course",
                "category": "programming",
                "short_description": "Rollback.",
            },
            "modules": [{
                "title": "Module",
                "slug": "module",
                "topics": [{
                    "title": "Topic",
                    "slug": "topic",
                    "content_blocks": [{
                        "block_type": "CODE",
                        "source_code": "",
                    }],
                }],
            }],
        }
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            "/api/v1/admin/cms/courses/import/",
            {"file": SimpleUploadedFile("course.json", __import__("json").dumps(payload).encode(), content_type="application/json")},
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Course.objects.filter(slug="rollback-course").exists())

    def test_course_export_contains_reimportable_structure(self):
        course = Course.objects.create(
            category=self.category,
            title="Export Course",
            slug="export-course",
            short_description="Export.",
            description="Export description.",
            created_by=self.admin,
        )
        module = Module.objects.create(course=course, title="Module", slug="module", display_order=1)
        topic = Topic.objects.create(module=module, title="Topic", slug="topic", display_order=1)
        MiniProject.objects.create(
            course=course,
            topic=topic,
            title="Starter project",
            slug="starter-project",
            problem_statement="Build a small program.",
        )
        self.client.force_authenticate(self.admin)
        response = self.client.get(f"/api/v1/admin/cms/courses/{course.id}/export/")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["format_version"], 1)
        self.assertEqual(data["course"]["slug"], "export-course")
        self.assertEqual(data["modules"][0]["topics"][0]["slug"], "topic")
        self.assertEqual(
            data["modules"][0]["topics"][0]["projects"][0]["slug"],
            "starter-project",
        )

    def test_module_json_import_and_export_preserve_course_identity_as_drafts(self):
        course = Course.objects.create(
            category=self.category,
            title="Existing published course",
            slug="existing-published-course",
            short_description="Existing course identity.",
            created_by=self.admin,
            status=Course.Status.PUBLISHED,
        )
        original_module = Module.objects.create(course=course, title="Original module", slug="original-module")
        original_topic = Topic.objects.create(module=original_module, title="Original topic", slug="original-topic")
        payload = {
            "format_version": 1,
            "module": {
                "title": "Imported module",
                "slug": "imported-module",
                "description": "Imported as a draft.",
                "display_order": 2,
                "topics": [{
                    "title": "Imported topic",
                    "slug": "imported-topic",
                    "introduction": "Draft only.",
                    "display_order": 1,
                    "requires_assessment": False,
                    "content_blocks": [{
                        "block_type": "PARAGRAPH",
                        "heading": "Introduction",
                        "body": "Draft lesson text.",
                        "display_order": 1,
                    }],
                    "code_examples": [{
                        "title": "Example",
                        "source_code": "print('draft')",
                        "display_order": 1,
                        "is_published": True,
                    }],
                }],
            },
        }
        self.client.force_authenticate(self.content_manager)

        preview = self.client.post(
            f"/api/v1/admin/cms/courses/{course.pk}/modules/import/preview/",
            payload,
            format="json",
        )
        response = self.client.post(
            f"/api/v1/admin/cms/courses/{course.pk}/modules/import/",
            payload,
            format="json",
        )

        self.assertEqual(preview.status_code, 200, preview.content)
        self.assertTrue(preview.json()["valid"])
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()["module"]["course"], course.pk)
        self.assertEqual(Course.objects.get(pk=course.pk).slug, "existing-published-course")
        self.assertTrue(Module.objects.get(pk=original_module.pk))
        self.assertTrue(Topic.objects.get(pk=original_topic.pk))
        imported_module = Module.objects.get(course=course, slug="imported-module")
        imported_topic = Topic.objects.get(module=imported_module, slug="imported-topic")
        self.assertFalse(imported_module.is_published)
        self.assertFalse(imported_topic.is_published)
        self.assertFalse(imported_topic.content_blocks.get().is_published)
        self.assertFalse(imported_topic.code_examples.get().is_published)

        exported = self.client.get(
            f"/api/v1/admin/cms/courses/{course.pk}/modules/{imported_module.pk}/export/"
        )
        self.assertEqual(exported.status_code, 200)
        self.assertEqual(exported.json()["module"]["topics"][0]["slug"], "imported-topic")
        self.assertTrue(AdminAuditLog.objects.filter(entity_type="Module", action=AdminAuditLog.Action.IMPORT).exists())
        self.assertTrue(AdminAuditLog.objects.filter(entity_type="Module", action=AdminAuditLog.Action.EXPORT).exists())

    def test_module_import_rolls_back_invalid_assessment_content(self):
        course = Course.objects.create(
            category=self.category,
            title="Atomic module import",
            slug="atomic-module-import",
            short_description="Atomic import.",
            created_by=self.admin,
        )
        payload = {
            "module": {
                "title": "Rollback module",
                "slug": "rollback-module",
                "topics": [{
                    "title": "Rollback topic",
                    "slug": "rollback-topic",
                    "requires_assessment": False,
                    "assessments": [{
                        "title": "Invalid assessment",
                        "questions": [{
                            "question_text": "Invalid options",
                            "options": [{"option_text": "Only one", "is_correct": True}],
                        }],
                    }],
                }],
            },
        }
        self.client.force_authenticate(self.admin)

        response = self.client.post(
            f"/api/v1/admin/cms/courses/{course.pk}/modules/import/",
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(Module.objects.filter(course=course, slug="rollback-module").exists())

    def test_topic_content_json_import_adds_drafts_and_checks_parent_ownership(self):
        course = Course.objects.create(
            category=self.category,
            title="Topic content import",
            slug="topic-content-import",
            short_description="Topic import.",
            created_by=self.admin,
            status=Course.Status.PUBLISHED,
        )
        module = Module.objects.create(course=course, title="Module", slug="module")
        topic = Topic.objects.create(module=module, title="Topic", slug="topic")
        existing_block = ContentBlock.objects.create(
            topic=topic,
            created_by=self.admin,
            block_type="PARAGRAPH",
            heading="Existing",
            body="Preserve me.",
        )
        payload = {
            "topic": {
                "code_examples": [{
                    "title": "Added example",
                    "source_code": "print('added')",
                    "display_order": 1,
                    "is_published": True,
                }],
                "assessments": [{
                    "title": "Draft practice",
                    "is_required": False,
                    "questions": [{
                        "question_text": "Which option?",
                        "options": [
                            {"option_text": "A", "is_correct": True},
                            {"option_text": "B", "is_correct": False},
                            {"option_text": "C", "is_correct": False},
                            {"option_text": "D", "is_correct": False},
                        ],
                    }],
                }],
            },
        }
        self.client.force_authenticate(self.content_manager)

        preview = self.client.post(
            f"/api/v1/admin/cms/courses/{course.pk}/modules/{module.pk}/topics/{topic.pk}/import/preview/",
            payload,
            format="json",
        )
        response = self.client.post(
            f"/api/v1/admin/cms/courses/{course.pk}/modules/{module.pk}/topics/{topic.pk}/import/",
            payload,
            format="json",
        )

        self.assertEqual(preview.status_code, 200, preview.content)
        self.assertTrue(preview.json()["valid"])
        self.assertEqual(response.status_code, 201, response.content)
        self.assertTrue(ContentBlock.objects.filter(pk=existing_block.pk).exists())
        self.assertEqual(ContentBlock.objects.filter(topic=topic).count(), 1)
        self.assertFalse(topic.code_examples.get().is_published)
        imported_assessment = topic.assessments.get()
        self.assertFalse(imported_assessment.is_published)
        self.assertEqual(imported_assessment.questions.get().options.count(), 4)

        wrong_parent = self.client.post(
            f"/api/v1/admin/cms/courses/{course.pk}/modules/{module.pk}/topics/{topic.pk + 1000}/import/",
            payload,
            format="json",
        )
        self.assertEqual(wrong_parent.status_code, 404)

    def test_rich_text_is_sanitized_before_storage(self):
        topic = Topic.objects.create(
            module=Module.objects.create(
                course=Course.objects.create(
                    category=self.category,
                    title="Sanitized course",
                    slug="sanitized-course",
                    short_description="Sanitized.",
                    created_by=self.admin,
                ),
                title="Module",
                slug="module",
            ),
            title="Topic",
            slug="topic",
        )
        self.client.force_authenticate(self.admin)
        response = self.client.post("/api/v1/admin/cms/content-blocks/", {
            "topic": topic.id,
            "block_type": "RICH_TEXT",
            "heading": "Safe rich text",
            "body": '<p onclick="alert(1)">Safe <strong>text</strong></p><script>alert(1)</script>',
            "display_order": 1,
            "is_published": False,
        }, format="json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.json()["body"],
            "<p>Safe <strong>text</strong></p>alert(1)",
        )

    def test_mcq_requires_four_options_and_exactly_one_correct_answer(self):
        topic = Topic.objects.create(
            module=Module.objects.create(
                course=Course.objects.create(
                    category=self.category,
                    title="MCQ course",
                    slug="mcq-course",
                    short_description="MCQ.",
                    created_by=self.admin,
                ),
                title="Module",
                slug="module",
            ),
            title="Topic",
            slug="topic",
        )
        assessment = Assessment.objects.create(topic=topic, title="Assessment")
        self.client.force_authenticate(self.admin)
        response = self.client.post("/api/v1/admin/cms/mcq-questions/", {
            "assessment": assessment.id,
            "question_text": "Which answer is correct?",
            "marks": 1,
            "display_order": 1,
            "options": [
                {"option_text": "A", "is_correct": True, "display_order": 1},
                {"option_text": "B", "is_correct": True, "display_order": 2},
                {"option_text": "C", "is_correct": False, "display_order": 3},
                {"option_text": "D", "is_correct": False, "display_order": 4},
            ],
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertFalse(MCQQuestion.objects.filter(assessment=assessment).exists())

    def test_questions_cannot_be_added_to_a_previously_published_assessment(self):
        course = Course.objects.create(
            category=self.category,
            title="Published assessment course",
            slug="published-assessment-course",
            short_description="Published curriculum.",
            status=Course.Status.PUBLISHED,
            created_by=self.admin,
        )
        module = Module.objects.create(
            course=course,
            title="Published module",
            slug="published-module",
            is_published=True,
        )
        topic = Topic.objects.create(
            module=module,
            title="Published topic",
            slug="published-topic",
            is_published=True,
        )
        published_assessment = Assessment.objects.create(
            topic=topic,
            title="Published assessment",
            is_published=True,
        )
        draft_assessment = Assessment.objects.create(
            topic=topic,
            title="Draft assessment",
        )
        self.client.force_authenticate(self.content_manager)

        payload = {
            "question_text": "Which option is correct?",
            "marks": 1,
            "display_order": 1,
            "options": [
                {"option_text": "A", "is_correct": True, "display_order": 1},
                {"option_text": "B", "is_correct": False, "display_order": 2},
                {"option_text": "C", "is_correct": False, "display_order": 3},
                {"option_text": "D", "is_correct": False, "display_order": 4},
            ],
        }

        accepted_published = self.client.post(
            "/api/v1/admin/cms/mcq-questions/",
            {**payload, "assessment": published_assessment.pk},
            format="json",
        )
        self.assertEqual(accepted_published.status_code, 201, accepted_published.content)
        self.assertTrue(MCQQuestion.objects.filter(assessment=published_assessment).exists())

        accepted = self.client.post(
            "/api/v1/admin/cms/mcq-questions/",
            {**payload, "assessment": draft_assessment.pk},
            format="json",
        )
        self.assertEqual(accepted.status_code, 201, accepted.content)
        self.assertTrue(MCQQuestion.objects.filter(assessment=draft_assessment).exists())

    def test_assessment_duplicate_and_question_reordering_are_transactional(self):
        course = Course.objects.create(
            category=self.category,
            title="Assessment course",
            slug="assessment-course",
            short_description="Assessment.",
            created_by=self.admin,
        )
        module = Module.objects.create(course=course, title="Module", slug="module")
        topic = Topic.objects.create(module=module, title="Topic", slug="topic")
        assessment = Assessment.objects.create(topic=topic, title="Original")
        questions = []
        for index in range(2):
            question = MCQQuestion.objects.create(
                assessment=assessment,
                question_text=f"Question {index + 1}",
                marks=1,
                display_order=index + 1,
            )
            for option_index in range(4):
                MCQOption.objects.create(
                    question=question,
                    option_text=f"{index}-{option_index}",
                    is_correct=option_index == 0,
                    display_order=option_index + 1,
                )
            questions.append(question)
        self.client.force_authenticate(self.admin)
        duplicate = self.client.post(f"/api/v1/admin/cms/assessments/{assessment.id}/duplicate/")
        self.assertEqual(duplicate.status_code, 201)
        copied = Assessment.objects.get(pk=duplicate.json()["id"])
        self.assertEqual(copied.questions.count(), 2)
        self.assertEqual(sum(question.options.count() for question in copied.questions.all()), 8)

        reorder = self.client.post("/api/v1/admin/cms/reorder/questions/", {
            "parent_id": assessment.id,
            "ids": [questions[1].id, questions[0].id],
        }, format="json")
        self.assertEqual(reorder.status_code, 200)
        questions[0].refresh_from_db()
        questions[1].refresh_from_db()
        self.assertEqual(questions[1].display_order, 1)
        self.assertEqual(questions[0].display_order, 2)

    def test_draft_preview_exposes_resources_without_correct_answer_ids(self):
        course = Course.objects.create(
            category=self.category,
            title="Preview course",
            slug="preview-course",
            short_description="Preview.",
            created_by=self.admin,
        )
        module = Module.objects.create(course=course, title="Module", slug="module")
        topic = Topic.objects.create(module=module, title="Topic", slug="topic")
        assessment = Assessment.objects.create(topic=topic, title="Preview assessment")
        question = MCQQuestion.objects.create(assessment=assessment, question_text="Question", marks=1)
        MCQOption.objects.create(question=question, option_text="Correct", is_correct=True)
        MCQOption.objects.create(question=question, option_text="Wrong", is_correct=False)
        self.client.force_authenticate(self.admin)
        response = self.client.get(f"/api/v1/admin/cms/courses/{course.id}/preview/")
        self.assertEqual(response.status_code, 200)
        preview_question = response.json()["modules"][0]["topics"][0]["assessments"][0]["questions"][0]
        self.assertNotIn("is_correct", str(preview_question))
        self.assertEqual(len(preview_question["options"]), 2)

    def test_import_preview_reports_counts_and_conflicts(self):
        payload = {
            "course": {
                "title": "Preview import",
                "slug": "preview-import",
                "category": "programming",
                "short_description": "Preview.",
            },
            "modules": [{"title": "Module", "slug": "module", "topics": []}],
        }
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            "/api/v1/admin/cms/courses/import/preview/",
            {"file": SimpleUploadedFile("course.json", __import__("json").dumps(payload).encode(), content_type="application/json")},
            format="multipart",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["valid"])
        self.assertEqual(response.json()["counts"]["modules"], 1)

    def test_large_bounded_import_accepts_150_topics(self):
        payload = {
            "course": {
                "title": "Large import",
                "slug": "large-import",
                "category": "programming",
                "short_description": "Large bounded course.",
            },
            "modules": [{
                "title": "Module",
                "slug": "module",
                "topics": [
                    {
                        "title": f"Topic {index}",
                        "slug": f"topic-{index}",
                        "display_order": index,
                    }
                    for index in range(1, 151)
                ],
            }],
        }
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            "/api/v1/admin/cms/courses/import/",
            {"file": SimpleUploadedFile("course.json", __import__("json").dumps(payload).encode(), content_type="application/json")},
            format="multipart",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["counts"]["topics"], 150)
        self.assertEqual(Course.objects.get(slug="large-import").modules.get().topics.count(), 150)

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.courses.models import Category, Course, Module, Topic
from apps.projects.models import MiniProject


class MiniProjectTests(TestCase):
    def test_free_published_project_details_are_public_and_paid_project_details_are_gated(self):
        user = get_user_model().objects.create_user(
            username="project-preview",
            email="project-preview@example.com",
            password="test-password",
        )
        category = Category.objects.create(name="Preview Programming", slug="preview-programming")
        course = Course.objects.create(
            category=category,
            title="Python",
            slug="python-preview",
            short_description="Learn Python.",
            description="Published course.",
            status=Course.Status.PUBLISHED,
            created_by=user,
        )
        module = Module.objects.create(
            course=course,
            title="Basics",
            slug="basics-preview",
            is_published=True,
        )
        topic = Topic.objects.create(
            module=module,
            title="Functions",
            slug="functions-preview",
            is_published=True,
        )
        project = MiniProject.objects.create(
            course=course,
            topic=topic,
            title="Task tracker",
            slug="task-tracker-preview",
            description="A public summary.",
            overview="Organize a small collection of tasks.",
            problem_statement="Full project instructions are private until enrollment.",
            requirements=["Add a task", "List tasks"],
            skills_required=["Variables", "Functions"],
            learning_objectives=["Practice decomposition"],
            screenshots=[{"caption": "Example", "url": "https://example.com/image.png"}],
            attachments=[{"title": "Reference", "url": "https://example.com/reference.pdf"}],
            sample_solution="print('preview')",
            additional_challenges=["Add validation"],
            source_code="print('preview')",
            is_published=True,
        )
        draft_topic = Topic.objects.create(
            module=module,
            title="Draft topic",
            slug="draft-topic-preview",
        )
        draft_project = MiniProject.objects.create(
            course=course,
            topic=draft_topic,
            title="Draft project",
            slug="draft-project-preview",
            description="Not published with its topic.",
            problem_statement="Draft instructions.",
            is_published=True,
        )
        unpublished_project = MiniProject.objects.create(
            course=course,
            title="Unpublished project",
            slug="unpublished-project-preview",
            is_published=False,
        )
        draft_course = Course.objects.create(
            category=category,
            title="Draft Python",
            slug="draft-python-projects",
            short_description="A draft course.",
            created_by=user,
        )
        draft_course_project = MiniProject.objects.create(
            course=draft_course,
            title="Draft course project",
            slug="draft-course-project-preview",
            is_published=True,
        )

        response = self.client.get(f"/api/v1/courses/{course.slug}/projects/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()[0]["title"], project.title)
        self.assertEqual(response.json()[0]["prerequisite_topic"]["title"], topic.title)
        self.assertEqual(len(response.json()), 1)
        self.assertNotIn("problem_statement", response.json()[0])

        detail = self.client.get(f"/api/v1/projects/{project.id}/")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.json()["problem_statement"], project.problem_statement)
        self.assertEqual(detail.json()["overview"], project.overview)
        self.assertEqual(detail.json()["requirements"], project.requirements)
        self.assertEqual(detail.json()["skills_required"], project.skills_required)
        self.assertEqual(detail.json()["learning_objectives"], project.learning_objectives)
        self.assertEqual(detail.json()["screenshots"], project.screenshots)
        self.assertEqual(detail.json()["attachments"], project.attachments)
        self.assertEqual(detail.json()["sample_solution"], project.sample_solution)
        self.assertEqual(detail.json()["additional_challenges"], project.additional_challenges)
        self.assertEqual(detail.json()["source_code"], project.source_code)
        self.assertEqual(detail.json()["prerequisite_topic"]["id"], topic.pk)
        draft_detail = self.client.get(f"/api/v1/projects/{draft_project.id}/")
        self.assertEqual(draft_detail.status_code, 404)

        paid_course = Course.objects.create(
            category=category,
            title="Paid Python",
            slug="paid-python-projects",
            short_description="A paid course.",
            description="Published course.",
            status=Course.Status.PUBLISHED,
            is_free=False,
            created_by=user,
        )
        paid_project = MiniProject.objects.create(
            course=paid_course,
            title="Paid project",
            slug="paid-project",
            problem_statement="Only enrolled students may view these instructions.",
            is_published=True,
        )
        self.assertEqual(
            self.client.get(f"/api/v1/courses/{paid_course.slug}/projects/").status_code,
            403,
        )
        self.assertEqual(self.client.get(f"/api/v1/projects/{paid_project.id}/").status_code, 401)

        from rest_framework.test import APIClient

        student_client = APIClient()
        student_client.force_authenticate(user)
        self.assertEqual(
            student_client.get(f"/api/v1/courses/{paid_course.slug}/projects/").status_code,
            403,
        )
        self.assertEqual(student_client.get(f"/api/v1/projects/{paid_project.id}/").status_code, 403)

        all_projects = self.client.get("/api/v1/projects/")
        self.assertEqual(all_projects.status_code, 200)
        self.assertEqual([item["id"] for item in all_projects.json()], [project.pk])
        self.assertEqual(all_projects.json()[0]["course"]["slug"], course.slug)
        self.assertNotIn(unpublished_project.pk, [item["id"] for item in all_projects.json()])
        self.assertNotIn(draft_course_project.pk, [item["id"] for item in all_projects.json()])
        filtered_projects = self.client.get(
            "/api/v1/projects/",
            {"course": course.slug, "difficulty": "beginner"},
        )
        self.assertEqual([item["id"] for item in filtered_projects.json()], [project.pk])
        self.assertEqual(
            self.client.get("/api/v1/projects/", {"difficulty": "expert"}).status_code,
            400,
        )

    def test_topic_must_belong_to_selected_course(self):
        user = get_user_model().objects.create_user(
            username="creator",
            email="creator@example.com",
            password="test-password",
        )
        category = Category.objects.create(name="Programming", slug="programming")
        python = Course.objects.create(
            category=category,
            title="Python",
            slug="python",
            short_description="Learn Python.",
            created_by=user,
        )
        java = Course.objects.create(
            category=category,
            title="Java",
            slug="java",
            short_description="Learn Java.",
            created_by=user,
        )
        python_module = Module.objects.create(course=python, title="Basics", slug="basics")
        java_module = Module.objects.create(course=java, title="Basics", slug="basics")
        python_topic = Topic.objects.create(module=python_module, title="Variables", slug="variables")
        java_topic = Topic.objects.create(module=java_module, title="Variables", slug="variables")

        project = MiniProject(
            course=python,
            topic=java_topic,
            title="Tracker",
            slug="tracker",
            problem_statement="Track study goals.",
        )
        with self.assertRaises(ValidationError):
            project.full_clean()

        project.topic = python_topic
        project.full_clean()

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.courses.models import Category, Course, Module, Topic
from apps.projects.models import MiniProject


class MiniProjectTests(TestCase):
    def test_published_project_outline_is_public_but_project_details_stay_gated(self):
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
            problem_statement="Full project instructions are private until enrollment.",
            is_published=True,
        )
        response = self.client.get(f"/api/v1/courses/{course.slug}/projects/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()[0]["title"], project.title)
        self.assertNotIn("problem_statement", response.json()[0])

        detail = self.client.get(f"/api/v1/projects/{project.id}/")
        self.assertEqual(detail.status_code, 401)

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

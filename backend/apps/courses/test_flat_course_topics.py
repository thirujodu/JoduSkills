from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.courses.models import Category, ContentBlock, Course, Module, Topic
from apps.learning.models import TopicProgress


class FlatCourseTopicsTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = get_user_model().objects.create_user(
            username="flat-topics-admin",
            email="flat-topics-admin@example.com",
            password="test-password",
            role="ADMIN",
        )
        self.category = Category.objects.create(name="Programming", slug="flat-programming")

    def create_course(self, *, status=Course.Status.DRAFT, slug="flat-topics-course"):
        return Course.objects.create(
            category=self.category,
            title="Flat Topics Course",
            slug=slug,
            short_description="A course for flat topic workflow tests.",
            description="Course description.",
            status=status,
            created_by=self.admin,
        )

    def test_bulk_and_individual_creation_generate_internal_parent_slugs_and_course_order(self):
        course = self.create_course()
        self.client.force_authenticate(self.admin)

        preview_response = self.client.post(
            f"/api/v1/admin/cms/courses/{course.pk}/topics/bulk/preview/",
            {"titles": ["21. Python Basics", "22) Functions", "Python Basics"]},
            format="json",
        )

        self.assertEqual(preview_response.status_code, 200, preview_response.content)
        self.assertEqual(
            preview_response.json()["counts"],
            {"new": 2, "existing": 0, "repeated": 1, "invalid": 0},
        )

        bulk_response = self.client.post(
            f"/api/v1/admin/cms/courses/{course.pk}/topics/bulk/",
            {"titles": ["21. Python Basics", "22) Functions"]},
            format="json",
        )

        self.assertEqual(bulk_response.status_code, 201, bulk_response.content)
        self.assertEqual(
            [topic["slug"] for topic in bulk_response.json()["topics"]],
            ["python-basics", "functions"],
        )
        self.assertEqual(
            [topic["course_display_order"] for topic in bulk_response.json()["topics"]],
            [1, 2],
        )
        self.assertEqual(
            [topic["title"] for topic in bulk_response.json()["topics"]],
            ["Python Basics", "Functions"],
        )
        internal_modules = list(course.modules.all())
        self.assertEqual(len(internal_modules), 1)
        self.assertEqual(internal_modules[0].title, "Course Topics")
        self.assertFalse(internal_modules[0].is_published)

        single_response = self.client.post(
            f"/api/v1/admin/cms/courses/{course.pk}/topics/",
            {"title": "Loops", "requires_assessment": False},
            format="json",
        )

        self.assertEqual(single_response.status_code, 201, single_response.content)
        self.assertEqual(single_response.json()["slug"], "loops")
        self.assertEqual(single_response.json()["course_display_order"], 3)
        self.assertEqual(course.modules.count(), 1)

    def test_topics_publish_and_appear_flatly_even_when_their_internal_module_is_draft(self):
        course = self.create_course(status=Course.Status.PUBLISHED)
        module = Module.objects.create(
            course=course,
            title="Hidden legacy group",
            slug="hidden-legacy-group",
            display_order=1,
            is_published=False,
        )
        topic = Topic.objects.create(
            module=module,
            title="Visible topic",
            slug="visible-topic",
            introduction="A visible topic introduction.",
            display_order=1,
            course_display_order=1,
            requires_assessment=False,
        )
        draft_topic = Topic.objects.create(
            module=module,
            title="Draft topic",
            slug="draft-topic",
            display_order=2,
            course_display_order=2,
            requires_assessment=False,
        )
        self.client.force_authenticate(self.admin)

        published = self.client.post(f"/api/v1/admin/cms/topics/{topic.pk}/publish/")
        self.assertEqual(published.status_code, 200, published.content)

        curriculum = self.client.get(f"/api/v1/courses/{course.slug}/curriculum/")
        self.assertEqual(curriculum.status_code, 200, curriculum.content)
        self.assertEqual([item["id"] for item in curriculum.json()["topics"]], [topic.pk])
        self.assertEqual(curriculum.json()["modules"], [])
        self.client.force_authenticate(user=None)
        draft_content = self.client.get(f"/api/v1/topics/{draft_topic.pk}/content/")
        self.assertEqual(draft_content.status_code, 404, draft_content.content)

        resource = ContentBlock.objects.create(
            topic=topic,
            block_type=ContentBlock.BlockType.PARAGRAPH,
            body="Published without publishing the internal module.",
            display_order=1,
            is_published=True,
            created_by=self.admin,
        )
        self.client.force_authenticate(user=None)
        content = self.client.get(f"/api/v1/topics/{topic.pk}/content/")
        self.assertEqual(content.status_code, 200, content.content)
        self.assertEqual([item["id"] for item in content.json()], [resource.pk])

    def test_course_topic_reordering_spans_internal_modules(self):
        course = self.create_course()
        first_module = Module.objects.create(course=course, title="First", slug="first")
        second_module = Module.objects.create(course=course, title="Second", slug="second")
        first = Topic.objects.create(
            module=first_module,
            title="First topic",
            slug="first-topic",
            display_order=1,
            course_display_order=1,
        )
        second = Topic.objects.create(
            module=second_module,
            title="Second topic",
            slug="second-topic",
            display_order=1,
            course_display_order=2,
        )
        self.client.force_authenticate(self.admin)

        response = self.client.post(
            "/api/v1/admin/cms/reorder/topics/",
            {"parent_id": course.pk, "parent_type": "course", "ids": [second.pk, first.pk]},
            format="json",
        )

        self.assertEqual(response.status_code, 200, response.content)
        first.refresh_from_db()
        second.refresh_from_db()
        self.assertEqual(first.module_id, first_module.pk)
        self.assertEqual(second.module_id, second_module.pk)
        self.assertEqual(first.course_display_order, 2)
        self.assertEqual(second.course_display_order, 1)
        self.assertTrue(course.modules.filter(pk__in=[first_module.pk, second_module.pk]).count() == 2)

    def test_fifty_course_topics_are_complete_and_canonically_ordered_across_pages(self):
        course = self.create_course(status=Course.Status.PUBLISHED, slug="fifty-topics-course")
        modules = [
            Module.objects.create(
                course=course,
                title=f"Internal module {index}",
                slug=f"internal-module-{index}",
                display_order=index,
                is_published=True,
            )
            for index in range(1, 3)
        ]
        topics = []
        module_topic_counts = {module.pk: 0 for module in modules}
        for index in range(1, 51):
            module = modules[(index - 1) % len(modules)]
            module_topic_counts[module.pk] += 1
            topics.append(Topic.objects.create(
                module=module,
                title=f"Topic {index:02}",
                slug=f"topic-{index:02}",
                display_order=module_topic_counts[module.pk],
                course_display_order=index,
                is_published=index <= 45,
            ))
        student = get_user_model().objects.create_user(
            username="fifty-topics-student",
            email="fifty-topics-student@example.com",
            password="test-password",
            role="STUDENT",
        )
        history = TopicProgress.objects.create(
            student=student,
            topic=topics[19],
            status=TopicProgress.Status.IN_PROGRESS,
        )
        self.client.force_authenticate(self.admin)
        expected_course_order = [topic.pk for topic in topics]
        module_by_topic = {topic.pk: topic.module_id for topic in topics}

        paginated = self.client.get(
            "/api/v1/admin/cms/topics/",
            {"course": course.pk},
        )
        self.assertEqual(paginated.status_code, 200, paginated.content)
        self.assertEqual(paginated.json()["count"], 50)
        self.assertEqual(len(paginated.json()["results"]), 20)
        self.assertIsNotNone(paginated.json()["next"])

        module_page = self.client.get(
            "/api/v1/admin/cms/topics/",
            {"module": modules[0].pk},
        )
        self.assertEqual(module_page.status_code, 200, module_page.content)
        self.assertEqual(module_page.json()["count"], 25)
        self.assertEqual(len(module_page.json()["results"]), 20)
        self.assertIsNotNone(module_page.json()["next"])

        all_topics = self.client.get(f"/api/v1/admin/cms/courses/{course.pk}/topics/")
        self.assertEqual(all_topics.status_code, 200, all_topics.content)
        self.assertEqual([topic["id"] for topic in all_topics.json()], expected_course_order)

        expected_course_order[19], expected_course_order[20] = (
            expected_course_order[20],
            expected_course_order[19],
        )
        course_reorder = self.client.post(
            "/api/v1/admin/cms/reorder/topics/",
            {
                "parent_id": course.pk,
                "parent_type": "course",
                "ids": expected_course_order,
            },
            format="json",
        )
        self.assertEqual(course_reorder.status_code, 200, course_reorder.content)

        module_order = [
            topic_id
            for topic_id in expected_course_order
            if module_by_topic[topic_id] == modules[0].pk
        ]
        module_order[19], module_order[20] = module_order[20], module_order[19]
        module_reorder = self.client.post(
            "/api/v1/admin/cms/reorder/topics/",
            {"parent_id": modules[0].pk, "ids": module_order},
            format="json",
        )
        self.assertEqual(module_reorder.status_code, 200, module_reorder.content)
        reordered_module_ids = iter(module_order)
        expected_course_order = [
            next(reordered_module_ids)
            if module_by_topic[topic_id] == modules[0].pk
            else topic_id
            for topic_id in expected_course_order
        ]

        course_topics = self.client.get(f"/api/v1/admin/cms/courses/{course.pk}/topics/")
        self.assertEqual(
            [topic["id"] for topic in course_topics.json()],
            expected_course_order,
        )
        preview = self.client.get(f"/api/v1/admin/cms/courses/{course.pk}/preview/")
        preview_data = preview.json()
        nested_ids = [
            topic["id"]
            for module in preview_data["modules"]
            for topic in module["topics"]
        ]
        self.assertEqual(preview.status_code, 200, preview.content)
        self.assertEqual(preview_data["topic_order"], expected_course_order)
        self.assertEqual(set(nested_ids), set(expected_course_order))
        self.assertEqual(len(nested_ids), 50)

        self.client.force_authenticate(user=None)
        public = self.client.get(f"/api/v1/courses/{course.slug}/curriculum/")
        self.assertEqual(public.status_code, 200, public.content)
        public_ids = [topic["id"] for topic in public.json()["topics"]]
        self.assertEqual(
            public_ids,
            [topic_id for topic_id in expected_course_order if topic_id in {item.pk for item in topics[:45]}],
        )
        self.assertEqual(len(public_ids), 45)
        self.assertTrue(set(public_ids).isdisjoint({item.pk for item in topics[45:]}))
        history.refresh_from_db()
        self.assertEqual(history.topic_id, topics[19].pk)
        self.assertEqual(history.status, TopicProgress.Status.IN_PROGRESS)

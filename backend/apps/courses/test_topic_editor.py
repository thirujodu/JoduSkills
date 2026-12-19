from unittest import skipUnless

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase, TransactionTestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.assessments.models import (
    Assessment,
    AssessmentAttempt,
    MCQOption,
    MCQQuestion,
)
from apps.core.models import AdminAuditLog
from apps.courses.models import Category, ContentBlock, Course, Module, Topic
from apps.learning.models import Enrollment, TopicProgress


class TopicEditorApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = get_user_model().objects.create_user(
            username="topic-editor-admin",
            email="topic-editor-admin@example.test",
            password="test-password",
            role="ADMIN",
        )
        self.student = get_user_model().objects.create_user(
            username="topic-editor-student",
            email="topic-editor-student@example.test",
            password="test-password",
            role="STUDENT",
        )
        self.category = Category.objects.create(name="Programming", slug="topic-editor")
        self.course = Course.objects.create(
            category=self.category,
            title="Topic Editor Course",
            slug="topic-editor-course",
            short_description="A course for topic editor tests.",
            description="Course description.",
            created_by=self.admin,
        )
        self.module = Module.objects.create(
            course=self.course,
            title="Module",
            slug="topic-editor-module",
            display_order=1,
        )
        self.topic = Topic.objects.create(
            module=self.module,
            title="Topic",
            slug="topic-editor-topic",
            introduction="An introduction.",
            display_order=1,
            requires_assessment=False,
        )
        self.client.force_authenticate(self.admin)
        self.url = (
            f"/api/v1/admin/cms/courses/{self.course.pk}/modules/{self.module.pk}"
            f"/topics/{self.topic.pk}/editor/"
        )

    def document(self, **topic_fields):
        topic = {
            "id": self.topic.pk,
            "title": self.topic.title,
            "slug": self.topic.slug,
            "introduction": self.topic.introduction,
            "learning_objectives": self.topic.learning_objectives,
            "estimated_read_time_minutes": self.topic.estimated_read_time_minutes,
            "requires_assessment": self.topic.requires_assessment,
            "content_blocks": [],
            "code_examples": [],
            "interview_questions": [],
            "practice_exercises": [],
            "study_materials": [],
            "assessments": [],
            "projects": [],
        }
        topic.update(topic_fields)
        return {"format_version": 1, "topic": topic}

    def test_bulk_save_updates_ids_adds_resources_and_preserves_learner_history(self):
        block = ContentBlock.objects.create(
            topic=self.topic,
            block_type=ContentBlock.BlockType.PARAGRAPH,
            body="Existing block.",
            display_order=1,
            is_published=True,
            created_by=self.admin,
        )
        enrollment = Enrollment.objects.create(student=self.student, course=self.course)
        progress = TopicProgress.objects.create(
            student=self.student,
            topic=self.topic,
            status=TopicProgress.Status.IN_PROGRESS,
        )
        payload = self.document(
            content_blocks=[{
                "id": block.pk,
                "block_type": "PARAGRAPH",
                "body": "Edited in the topic workspace.",
                "display_order": 1,
                "structured_data": {},
            }],
            interview_questions=[{
                "question": "What is a transaction?",
                "short_answer": "An atomic unit of work.",
                "detailed_answer": "All changes succeed or roll back together.",
                "difficulty": "BEGINNER",
                "question_type": "CONCEPTUAL",
                "programming_language": "",
                "code_example": "",
                "expected_output": "",
                "explanation": "",
                "tags": ["database"],
                "is_important": False,
                "display_order": 1,
            }],
        )

        response = self.client.post(f"{self.url}save/", payload, format="json")

        self.assertEqual(response.status_code, 200, response.content)
        block.refresh_from_db()
        self.assertEqual(block.pk, payload["topic"]["content_blocks"][0]["id"])
        self.assertEqual(block.body, "Existing block.")
        self.assertTrue(block.is_published)
        saved_block = response.json()["topic"]["content_blocks"][0]
        self.assertEqual(saved_block["body"], "Edited in the topic workspace.")
        self.assertTrue(saved_block["has_draft_changes"])
        self.assertEqual(ContentBlock.objects.filter(topic=self.topic).count(), 1)
        self.assertEqual(self.topic.interview_questions.count(), 1)
        self.assertEqual(response.json()["topic"]["interview_questions"][0]["id"], self.topic.interview_questions.get().pk)
        self.assertTrue(Enrollment.objects.filter(pk=enrollment.pk).exists())
        self.assertEqual(TopicProgress.objects.get(pk=progress.pk).status, TopicProgress.Status.IN_PROGRESS)
        self.assertTrue(AdminAuditLog.objects.filter(
            entity_type="Topic",
            entity_id=str(self.topic.pk),
            metadata__operation="save",
        ).exists())

    def test_published_topic_and_content_remain_live_until_reviewed_publish(self):
        self.course.status = Course.Status.PUBLISHED
        self.course.published_at = timezone.now()
        self.course.short_description = "Published course."
        self.course.description = "Published description."
        self.course.save()
        self.module.is_published = True
        self.module.save(update_fields=["is_published"])
        self.topic.is_published = True
        self.topic.save(update_fields=["is_published"])
        block = ContentBlock.objects.create(
            topic=self.topic,
            block_type=ContentBlock.BlockType.PARAGRAPH,
            body="Published copy.",
            display_order=1,
            is_published=True,
            created_by=self.admin,
        )
        payload = self.document(
            title="Revised topic",
            introduction="Revised introduction.",
            content_blocks=[{
                "id": block.pk,
                "block_type": "PARAGRAPH",
                "body": "Revised lesson copy.",
                "display_order": 1,
                "structured_data": {},
            }],
        )

        saved = self.client.post(f"{self.url}save/", payload, format="json")

        self.assertEqual(saved.status_code, 200, saved.content)
        self.topic.refresh_from_db()
        block.refresh_from_db()
        self.assertTrue(self.topic.is_published)
        self.assertEqual(self.topic.title, "Topic")
        self.assertEqual(block.body, "Published copy.")
        self.assertTrue(block.is_published)
        draft = saved.json()["topic"]
        self.assertEqual(draft["title"], "Revised topic")
        self.assertTrue(draft["has_draft_changes"])
        self.assertEqual(draft["content_blocks"][0]["body"], "Revised lesson copy.")

        published = self.client.post(
            f"{self.url}publish/",
            {"reviewed": {"content_blocks": [block.pk]}},
            format="json",
        )

        self.assertEqual(published.status_code, 200, published.content)
        self.topic.refresh_from_db()
        block.refresh_from_db()
        self.assertTrue(self.topic.is_published)
        self.assertEqual(self.topic.title, "Revised topic")
        self.assertEqual(self.topic.introduction, "Revised introduction.")
        self.assertEqual(block.body, "Revised lesson copy.")
        self.assertTrue(block.is_published)

    def test_removed_published_blocks_stay_visible_until_reviewed_publish(self):
        self.course.status = Course.Status.PUBLISHED
        self.course.published_at = timezone.now()
        self.course.short_description = "Published course."
        self.course.description = "Published description."
        self.course.save()
        self.module.is_published = True
        self.module.save(update_fields=["is_published"])
        self.topic.is_published = True
        self.topic.save(update_fields=["is_published"])
        old_blocks = [
            ContentBlock.objects.create(
                topic=self.topic,
                block_type=ContentBlock.BlockType.PARAGRAPH,
                body=f"Published lesson {index}.",
                display_order=index,
                is_published=True,
                created_by=self.admin,
            )
            for index in (1, 2)
        ]
        payload = self.document(content_blocks=[{
            "block_type": "PARAGRAPH",
            "body": "Replacement lesson.",
            "display_order": 1,
            "structured_data": {},
        }])

        saved = self.client.post(f"{self.url}save/", payload, format="json")

        self.assertEqual(saved.status_code, 200, saved.content)
        self.assertEqual(
            set(saved.json()["topic"]["pending_deletions"]["content_blocks"]),
            {block.pk for block in old_blocks},
        )
        for block in old_blocks:
            block.refresh_from_db()
            self.assertTrue(block.is_published)

        new_block_id = saved.json()["topic"]["content_blocks"][0]["id"]
        published = self.client.post(
            f"{self.url}publish/",
            {"reviewed": {"content_blocks": [new_block_id, *(block.pk for block in old_blocks)]}},
            format="json",
        )

        self.assertEqual(published.status_code, 200, published.content)
        for block in old_blocks:
            block.refresh_from_db()
            self.assertFalse(block.is_published)
            self.assertTrue(AdminAuditLog.objects.filter(
                entity_type="ContentBlock",
                entity_id=str(block.pk),
                action=AdminAuditLog.Action.ARCHIVE,
                metadata__soft_deleted=True,
            ).exists())
        self.assertTrue(ContentBlock.objects.get(pk=new_block_id).is_published)

    def test_preview_rejects_unsupported_fields_without_writing(self):
        payload = self.document(
            content_blocks=[{
                "block_type": "PARAGRAPH",
                "body": "A block.",
                "display_order": 1,
                "discard_me": "unsupported",
            }],
        )

        response = self.client.post(f"{self.url}preview/", payload, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.json()["valid"])
        self.assertIn("Nothing was discarded", str(response.json()["errors"]))
        self.assertFalse(ContentBlock.objects.filter(topic=self.topic).exists())

    def test_save_is_atomic_when_mcq_options_are_invalid(self):
        payload = self.document(
            content_blocks=[{
                "block_type": "PARAGRAPH",
                "body": "Would otherwise be saved.",
                "display_order": 1,
            }],
            assessments=[{
                "title": "Invalid assessment",
                "description": "",
                "passing_percentage": 80,
                "time_limit_minutes": None,
                "max_attempts": None,
                "is_required": True,
                "shuffle_questions": False,
                "shuffle_options": False,
                "display_order": 1,
                "questions": [{
                    "question_text": "Choose one.",
                    "question_type": "SINGLE_CORRECT",
                    "difficulty": "BEGINNER",
                    "programming_language": "",
                    "code_snippet": "",
                    "explanation": "",
                    "marks": 1,
                    "display_order": 1,
                    "is_active": True,
                    "options": [
                        {"option_text": "A", "is_correct": False, "display_order": 1},
                        {"option_text": "B", "is_correct": False, "display_order": 2},
                        {"option_text": "C", "is_correct": False, "display_order": 3},
                        {"option_text": "D", "is_correct": False, "display_order": 4},
                    ],
                }],
            }],
        )

        response = self.client.post(f"{self.url}save/", payload, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertFalse(ContentBlock.objects.filter(topic=self.topic).exists())
        self.assertFalse(Assessment.objects.filter(topic=self.topic).exists())

    def test_bulk_save_accepts_new_assessment_with_question(self):
        payload = self.document(assessments=[{
            "title": "Python variables",
            "description": "",
            "passing_percentage": 80,
            "time_limit_minutes": None,
            "max_attempts": None,
            "is_required": True,
            "shuffle_questions": False,
            "shuffle_options": False,
            "display_order": 1,
            "questions": [{
                "question_text": "Which assignment is valid?",
                "question_type": "SINGLE_CORRECT",
                "difficulty": "BEGINNER",
                "programming_language": "Python",
                "code_snippet": "",
                "explanation": "Assignment uses a single equals sign.",
                "marks": 1,
                "display_order": 1,
                "is_active": True,
                "options": [
                    {"option_text": "answer = 42", "is_correct": True, "display_order": 1},
                    {"option_text": "42 = answer", "is_correct": False, "display_order": 2},
                    {"option_text": "answer == 42", "is_correct": False, "display_order": 3},
                    {"option_text": "set answer to 42", "is_correct": False, "display_order": 4},
                ],
            }],
        }])

        preview = self.client.post(f"{self.url}preview/", payload, format="json")

        self.assertEqual(preview.status_code, 200, preview.content)
        self.assertTrue(preview.json()["valid"])
        response = self.client.post(f"{self.url}save/", payload, format="json")

        self.assertEqual(response.status_code, 200, response.content)
        assessment = Assessment.objects.get(topic=self.topic)
        question = MCQQuestion.objects.get(assessment=assessment)
        self.assertEqual(question.options.count(), 4)
        self.assertEqual(question.options.filter(is_correct=True).get().option_text, "answer = 42")

    def test_historical_assessment_questions_cannot_be_changed_in_bulk(self):
        assessment = Assessment.objects.create(
            topic=self.topic,
            title="Historical assessment",
            is_required=False,
            display_order=1,
        )
        question = MCQQuestion.objects.create(
            assessment=assessment,
            question_text="Original question",
            marks=1,
            display_order=1,
        )
        options = [
            MCQOption.objects.create(
                question=question,
                option_text=f"Option {index}",
                is_correct=index == 1,
                display_order=index,
            )
            for index in range(1, 5)
        ]
        AssessmentAttempt.objects.create(
            student=self.student,
            assessment=assessment,
            attempt_number=1,
            passing_percentage_snapshot=80,
            question_snapshot={"questions": []},
        )
        payload = self.document(assessments=[{
            "id": assessment.pk,
            "title": assessment.title,
            "description": "",
            "passing_percentage": 80,
            "time_limit_minutes": None,
            "max_attempts": None,
            "is_required": False,
            "shuffle_questions": False,
            "shuffle_options": False,
            "display_order": 1,
            "questions": [{
                "id": question.pk,
                "question_text": "Changed question",
                "question_type": "SINGLE_CORRECT",
                "difficulty": "BEGINNER",
                "programming_language": "",
                "code_snippet": "",
                "explanation": "",
                "marks": 1,
                "display_order": 1,
                "is_active": True,
                "options": [
                    {
                        "id": option.pk,
                        "option_text": option.option_text,
                        "is_correct": option.is_correct,
                        "display_order": option.display_order,
                    }
                    for option in options
                ],
            }],
        }])

        response = self.client.post(f"{self.url}save/", payload, format="json")

        self.assertEqual(response.status_code, 400)
        question.refresh_from_db()
        self.assertEqual(question.question_text, "Original question")
        self.assertTrue(AssessmentAttempt.objects.filter(assessment=assessment).exists())

    def test_publish_updates_publishes_only_explicitly_reviewed_resources(self):
        self.course.status = Course.Status.PUBLISHED
        self.course.published_at = timezone.now()
        self.course.save(update_fields=["status", "published_at"])
        self.module.is_published = True
        self.module.save(update_fields=["is_published"])
        self.topic.is_published = True
        self.topic.save(update_fields=["is_published"])
        selected = ContentBlock.objects.create(
            topic=self.topic,
            block_type=ContentBlock.BlockType.PARAGRAPH,
            body="Reviewed content.",
            display_order=1,
            created_by=self.admin,
        )
        unrelated = ContentBlock.objects.create(
            topic=self.topic,
            block_type=ContentBlock.BlockType.PARAGRAPH,
            body="An unrelated draft.",
            display_order=2,
            created_by=self.admin,
        )

        response = self.client.post(
            f"{self.url}publish/",
            {"reviewed": {"content_blocks": [selected.pk]}},
            format="json",
        )

        self.assertEqual(response.status_code, 200, response.content)
        selected.refresh_from_db()
        unrelated.refresh_from_db()
        self.assertTrue(selected.is_published)
        self.assertFalse(unrelated.is_published)
        self.assertIn("available to learners", response.json()["detail"])

    def test_publish_updates_rejects_missing_required_assessment_without_partial_publication(self):
        self.course.status = Course.Status.PUBLISHED
        self.course.published_at = timezone.now()
        self.course.save(update_fields=["status", "published_at"])
        block = ContentBlock.objects.create(
            topic=self.topic,
            block_type=ContentBlock.BlockType.PARAGRAPH,
            body="Lesson content.",
            display_order=1,
            created_by=self.admin,
        )
        self.topic.requires_assessment = True
        self.topic.save(update_fields=["requires_assessment"])

        response = self.client.post(
            f"{self.url}publish/",
            {"reviewed": {"content_blocks": [block.pk]}},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(Module.objects.get(pk=self.module.pk).is_published)
        self.assertFalse(Topic.objects.get(pk=self.topic.pk).is_published)
        self.assertFalse(ContentBlock.objects.get(pk=block.pk).is_published)

    @override_settings(REST_FRAMEWORK={"EXCEPTION_HANDLER": "rest_framework.views.exception_handler"})
    def test_invalid_selected_assessment_returns_400_without_partial_publication(self):
        self.course.status = Course.Status.PUBLISHED
        self.course.published_at = timezone.now()
        self.course.save(update_fields=["status", "published_at"])
        self.module.is_published = True
        self.module.save(update_fields=["is_published"])
        self.topic.is_published = True
        self.topic.save(update_fields=["is_published"])
        block = ContentBlock.objects.create(
            topic=self.topic,
            block_type=ContentBlock.BlockType.PARAGRAPH,
            body="Reviewed tutorial.",
            display_order=1,
            created_by=self.admin,
        )
        optional_assessment = Assessment.objects.create(
            topic=self.topic,
            title="Optional unfinished assessment",
            is_required=False,
            display_order=1,
        )
        historical_assessment = Assessment.objects.create(
            topic=self.topic,
            title="Existing assessment history",
            is_required=False,
            display_order=2,
            is_published=True,
        )
        question = MCQQuestion.objects.create(
            assessment=historical_assessment,
            question_text="Existing question?",
            marks=1,
            display_order=1,
        )
        MCQOption.objects.create(question=question, option_text="Correct", is_correct=True, display_order=1)
        MCQOption.objects.create(question=question, option_text="Incorrect", is_correct=False, display_order=2)
        attempt = AssessmentAttempt.objects.create(
            student=self.student,
            assessment=historical_assessment,
            attempt_number=1,
            passing_percentage_snapshot=80,
            question_snapshot={"questions": []},
            status=AssessmentAttempt.Status.SUBMITTED,
        )
        progress = TopicProgress.objects.create(
            student=self.student,
            topic=self.topic,
            status=TopicProgress.Status.IN_PROGRESS,
        )
        self.client.raise_request_exception = False

        response = self.client.post(
            f"{self.url}publish/",
            {"reviewed": {"content_blocks": [block.pk], "assessments": [optional_assessment.pk]}},
            format="json",
            HTTP_HOST="localhost",
        )

        self.assertEqual(response.status_code, 400, response.content)
        self.assertIn("valid questions", str(response.json()))
        self.assertTrue(Module.objects.get(pk=self.module.pk).is_published)
        self.assertTrue(Topic.objects.get(pk=self.topic.pk).is_published)
        self.assertFalse(ContentBlock.objects.get(pk=block.pk).is_published)
        self.assertFalse(Assessment.objects.get(pk=optional_assessment.pk).is_published)
        self.assertTrue(Assessment.objects.get(pk=historical_assessment.pk).is_published)
        self.assertTrue(AssessmentAttempt.objects.filter(pk=attempt.pk).exists())
        self.assertEqual(TopicProgress.objects.get(pk=progress.pk).status, TopicProgress.Status.IN_PROGRESS)
        self.assertFalse(AdminAuditLog.objects.filter(
            entity_type="ContentBlock",
            entity_id=str(block.pk),
            action=AdminAuditLog.Action.PUBLISH,
        ).exists())

    def test_tutorial_publish_leaves_optional_incomplete_assessment_as_draft(self):
        self.course.status = Course.Status.PUBLISHED
        self.course.published_at = timezone.now()
        self.course.save(update_fields=["status", "published_at"])
        self.module.is_published = True
        self.module.save(update_fields=["is_published"])
        self.topic.is_published = True
        self.topic.save(update_fields=["is_published"])
        block = ContentBlock.objects.create(
            topic=self.topic,
            block_type=ContentBlock.BlockType.PARAGRAPH,
            body="Tutorial-only update.",
            display_order=1,
            created_by=self.admin,
        )
        optional_assessment = Assessment.objects.create(
            topic=self.topic,
            title="Optional unfinished assessment",
            is_required=False,
            display_order=1,
        )

        response = self.client.post(
            f"{self.url}publish/",
            {"reviewed": {"content_blocks": [block.pk]}},
            format="json",
        )

        self.assertEqual(response.status_code, 200, response.content)
        self.assertTrue(Topic.objects.get(pk=self.topic.pk).is_published)
        self.assertTrue(ContentBlock.objects.get(pk=block.pk).is_published)
        self.assertFalse(Assessment.objects.get(pk=optional_assessment.pk).is_published)

    def test_publish_rejects_malformed_reviewed_ids_without_server_error(self):
        response = self.client.post(
            f"{self.url}publish/",
            {"reviewed": {"content_blocks": [{"unexpected": "object"}]}},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("positive integers", str(response.json()))

    def test_bulk_save_sanitizes_rich_text_and_accepts_valid_external_image(self):
        payload = self.document(content_blocks=[
            {
                "block_type": "RICH_TEXT",
                "body": "<p>Safe text</p><script>alert(1)</script>",
                "structured_data": {"editor_type": "rich_text"},
                "display_order": 1,
            },
            {
                "block_type": "IMAGE",
                "image_alt_text": "Course diagram",
                "structured_data": {
                    "editor_type": "image",
                    "url": "https://example.test/course-diagram.png",
                },
                "display_order": 2,
            },
        ])

        response = self.client.post(f"{self.url}save/", payload, format="json")

        self.assertEqual(response.status_code, 200, response.content)
        rich_text = ContentBlock.objects.get(topic=self.topic, block_type="RICH_TEXT")
        image = ContentBlock.objects.get(topic=self.topic, block_type="IMAGE")
        self.assertNotIn("<script>", rich_text.body)
        self.assertEqual(image.structured_data["url"], "https://example.test/course-diagram.png")

    def test_preview_rejects_unsafe_attachment_url(self):
        payload = self.document(content_blocks=[{
            "block_type": "RICH_TEXT",
            "body": "Download the file.",
            "structured_data": {"editor_type": "attachment", "url": "javascript:alert(1)"},
            "display_order": 1,
        }])

        response = self.client.post(f"{self.url}preview/", payload, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertIn("HTTP or HTTPS", str(response.json()["errors"]))


class TopicEditorPreviewTransactionTests(TransactionTestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_user(
            username="topic-editor-preview-tx-admin",
            email="topic-editor-preview-tx-admin@example.test",
            password="test-password",
            role="ADMIN",
        )
        self.category = Category.objects.create(name="Programming", slug="preview-tx")
        self.course = Course.objects.create(
            category=self.category,
            title="Preview Transaction Course",
            slug="preview-transaction-course",
            short_description="A course for transaction-safe preview tests.",
            description="Course description.",
            created_by=self.admin,
        )
        self.module = Module.objects.create(
            course=self.course,
            title="Module",
            slug="preview-transaction-module",
            display_order=1,
        )
        self.topic = Topic.objects.create(
            module=self.module,
            title="Topic",
            slug="preview-transaction-topic",
            introduction="An introduction.",
            display_order=1,
            requires_assessment=False,
        )
        self.client = APIClient()
        self.client.force_authenticate(self.admin)
        self.url = (
            f"/api/v1/admin/cms/courses/{self.course.pk}/modules/{self.module.pk}"
            f"/topics/{self.topic.pk}/editor/preview/"
        )

    def document(self, content_blocks):
        return {
            "format_version": 1,
            "topic": {
                "id": self.topic.pk,
                "title": self.topic.title,
                "slug": self.topic.slug,
                "introduction": self.topic.introduction,
                "learning_objectives": "",
                "estimated_read_time_minutes": 5,
                "requires_assessment": False,
                "content_blocks": content_blocks,
                "code_examples": [],
                "interview_questions": [],
                "practice_exercises": [],
                "study_materials": [],
                "assessments": [],
                "projects": [],
            },
        }

    @skipUnless(connection.vendor == "mysql", "This regression requires MySQL.")
    def test_valid_preview_works_in_mysql_autocommit_without_writing(self):
        self.assertEqual(connection.vendor, "mysql")
        self.assertTrue(connection.get_autocommit())
        payload = self.document([{
            "block_type": "PARAGRAPH",
            "body": "A valid preview block.",
            "display_order": 1,
            "structured_data": {},
        }])

        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, 200, response.content)
        self.assertTrue(response.json()["valid"])
        self.assertFalse(ContentBlock.objects.filter(topic=self.topic).exists())
        self.assertFalse(AdminAuditLog.objects.filter(entity_type="ContentBlock").exists())

    @skipUnless(connection.vendor == "mysql", "This regression requires MySQL.")
    def test_invalid_preview_returns_400_in_mysql_autocommit_without_writing(self):
        self.assertEqual(connection.vendor, "mysql")
        self.assertTrue(connection.get_autocommit())
        payload = self.document([{
            "block_type": "PARAGRAPH",
            "body": "An invalid preview block.",
            "display_order": 1,
            "unsupported_field": "must be rejected",
        }])

        response = self.client.post(self.url, payload, format="json")

        self.assertEqual(response.status_code, 400, response.content)
        self.assertFalse(response.json()["valid"])
        self.assertFalse(ContentBlock.objects.filter(topic=self.topic).exists())
        self.assertFalse(AdminAuditLog.objects.filter(entity_type="ContentBlock").exists())

from datetime import timedelta
from decimal import Decimal
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.courses.models import Category, Course, Module, Topic
from apps.internships.models import (
    AssignmentSubmission,
    InternshipAssignment,
    InternshipEnrollment,
    InternshipModule,
    InternshipPayment,
    InternshipPlan,
    InternshipProgram,
    InternshipProject,
    MentorProfile,
    ProjectSubmission,
)
from apps.internships.services import (
    completion_eligibility,
    create_pending_enrollment,
    evaluate_submission,
    internship_progress,
    verify_payment_and_activate,
)
from apps.learning.models import Enrollment as CourseEnrollment, TopicProgress


User = get_user_model()


class InternshipWorkflowTests(TestCase):
    def setUp(self):
        self.creator = User.objects.create_user(
            username="internship-admin",
            email="internship-admin@example.com",
            password="test-password",
            role=User.Role.ADMIN,
        )
        self.student = User.objects.create_user(
            username="internship-student",
            email="internship-student@example.com",
            password="test-password",
            role=User.Role.STUDENT,
        )
        self.other_student = User.objects.create_user(
            username="other-student",
            email="other-student@example.com",
            password="test-password",
            role=User.Role.STUDENT,
        )
        self.mentor = User.objects.create_user(
            username="internship-mentor",
            email="internship-mentor@example.com",
            password="test-password",
            role=User.Role.MENTOR,
        )
        self.other_mentor = User.objects.create_user(
            username="other-mentor",
            email="other-mentor@example.com",
            password="test-password",
            role=User.Role.MENTOR,
        )
        self.category = Category.objects.create(name="Programming", slug="programming")
        self.course = Course.objects.create(
            category=self.category,
            title="Python Programming",
            slug="python-programming",
            short_description="Practical Python.",
            description="A published Python course.",
            status=Course.Status.PUBLISHED,
            created_by=self.creator,
        )
        source_module = Module.objects.create(
            course=self.course,
            title="Python Basics",
            slug="python-basics",
            is_published=True,
        )
        self.topic = Topic.objects.create(
            module=source_module,
            title="Functions",
            slug="functions",
            is_published=True,
            requires_assessment=True,
        )
        TopicProgress.objects.create(
            student=self.student,
            topic=self.topic,
            status=TopicProgress.Status.COMPLETED,
            assessment_passed=True,
        )
        CourseEnrollment.objects.create(student=self.student, course=self.course)
        self.plan = InternshipPlan.objects.create(
            slug="one-month",
            name="One Month Internship",
            duration_days=30,
            price=Decimal("299.00"),
            description="A 30-day Python internship.",
            is_published=True,
        )
        self.program = InternshipProgram.objects.create(
            course=self.course,
            slug="python-internship",
            title="Python Internship",
            description="Build practical Python projects.",
            status=InternshipProgram.Status.PUBLISHED,
        )
        self.program.plans.add(self.plan)
        self.module = InternshipModule.objects.create(
            program=self.program,
            plan=self.plan,
            week_number=1,
            title="Python foundations",
            learning_objectives="Practice functions and tests.",
            lesson_content="Build small functions and test normal and invalid cases.",
            is_published=True,
        )
        self.assignment = InternshipAssignment.objects.create(
            module=self.module,
            slug="expense-summary",
            title="Expense summary",
            instructions="Build a validated expense summary and test invalid amounts.",
            max_score=Decimal("100.00"),
            is_published=True,
        )
        self.project = InternshipProject.objects.create(
            program=self.program,
            plan=self.plan,
            slug="task-tracker",
            title="Task tracker",
            problem_statement="Build a task tracker that stores and filters practical work.",
            instructions="Implement a tested command-line task tracker.",
            requirements=["Create tasks", "Update tasks", "Validate dates"],
            technologies=["Python"],
            evaluation_criteria=["Correctness", "Tests", "Documentation"],
            due_after_days=30,
            is_published=True,
        )
        self.mentor_profile = MentorProfile.objects.create(user=self.mentor)
        self.mentor_profile.assigned_programs.add(self.program)
        self.other_mentor_profile = MentorProfile.objects.create(user=self.other_mentor)
        self.other_mentor_profile.assigned_programs.add(self.program)
        self.client = APIClient()

    def activate(self, enrollment, payment=None):
        payment = payment or enrollment.payments.get()
        active = verify_payment_and_activate(payment, f"verified-{payment.pk}")
        enrollment.refresh_from_db()
        return active

    @override_settings(ENABLE_PAID_INTERNSHIP_ENROLLMENT=True)
    def test_incomplete_course_blocks_enrollment(self):
        student = User.objects.create_user(
            username="incomplete-student",
            email="incomplete-student@example.com",
            password="test-password",
        )
        CourseEnrollment.objects.create(student=student, course=self.course)
        self.client.force_authenticate(student)
        response = self.client.post(
            "/api/v1/internships/enrollments/",
            {"program_slug": self.program.slug, "plan_slug": self.plan.slug},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(InternshipEnrollment.objects.filter(student=student).exists())

    @override_settings(ENABLE_PAID_INTERNSHIP_ENROLLMENT=True)
    def test_existing_pending_enrollment_blocks_duplicate_creation(self):
        create_pending_enrollment(self.student, self.program, self.plan)
        self.client.force_authenticate(self.student)
        response = self.client.post(
            "/api/v1/internships/enrollments/",
            {"program_slug": self.program.slug, "plan_slug": self.plan.slug},
            format="json",
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(InternshipEnrollment.objects.filter(student=self.student).count(), 1)

    def test_disabled_paid_enrollment_api_does_not_create_records(self):
        self.client.force_authenticate(self.student)
        response = self.client.post(
            "/api/v1/internships/enrollments/",
            {"program_slug": self.program.slug, "plan_slug": self.plan.slug},
            format="json",
        )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.data["code"], "feature_disabled")
        self.assertFalse(InternshipEnrollment.objects.filter(student=self.student).exists())
        self.assertFalse(InternshipPayment.objects.filter(enrollment__student=self.student).exists())

    def test_public_program_detail_hides_unpublished_curriculum(self):
        self.assignment.is_published = False
        self.assignment.save(update_fields=["is_published", "updated_at"])
        unpublished_module = InternshipModule.objects.create(
            program=self.program,
            plan=self.plan,
            week_number=2,
            title="Draft week",
            learning_objectives="Draft objectives.",
            lesson_content="This draft lesson is not public.",
            is_published=False,
        )
        InternshipAssignment.objects.create(
            module=unpublished_module,
            slug="draft-assignment",
            title="Draft assignment",
            instructions="This assignment is not published.",
            is_published=True,
        )
        response = self.client.get(
            f"/api/v1/internships/programs/{self.program.slug}/?plan={self.plan.slug}"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["modules"]), 1)
        self.assertEqual(response.data["modules"][0]["assignments"], [])

    @override_settings(ENABLE_PAID_INTERNSHIP_ENROLLMENT=False)
    def test_public_plan_curricula_are_available_while_enrollment_is_disabled(self):
        three_months = InternshipPlan.objects.create(
            slug="three-month",
            name="Three Months Internship",
            duration_days=90,
            price=Decimal("799.00"),
            description="A 90-day Python internship.",
            is_published=True,
        )
        self.program.plans.add(three_months)
        three_month_module = InternshipModule.objects.create(
            program=self.program,
            plan=three_months,
            week_number=1,
            title="Three-month curriculum week",
            learning_objectives="Practice longer-term planning.",
            lesson_content="Build an incremental project plan and validate each delivery.",
            is_published=True,
        )

        one_month_response = self.client.get(
            f"/api/v1/internships/programs/{self.program.slug}/?plan={self.plan.slug}"
        )
        three_month_response = self.client.get(
            f"/api/v1/internships/programs/{self.program.slug}/?plan={three_months.slug}"
        )

        self.assertEqual(one_month_response.status_code, 200)
        self.assertEqual(
            [module["id"] for module in one_month_response.data["modules"]],
            [self.module.id],
        )
        self.assertEqual(three_month_response.status_code, 200)
        self.assertEqual(
            [module["id"] for module in three_month_response.data["modules"]],
            [three_month_module.id],
        )

    def test_enrollment_snapshots_price_and_stays_payment_pending(self):
        enrollment, payment = create_pending_enrollment(self.student, self.program, self.plan)
        self.plan.price = Decimal("499.00")
        self.plan.save(update_fields=["price", "updated_at"])
        self.assertEqual(enrollment.snapshot_price, Decimal("299.00"))
        self.assertEqual(payment.amount, Decimal("299.00"))
        self.assertEqual(enrollment.status, InternshipEnrollment.Status.PAYMENT_PENDING)

        self.client.force_authenticate(self.student)
        detail = self.client.get(f"/api/v1/internships/me/enrollments/{enrollment.id}/")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.data["modules"], [])
        denied = self.client.post(
            f"/api/v1/internships/me/enrollments/{enrollment.id}/assignments/{self.assignment.id}/submissions/",
            {"response_text": "My work"},
            format="json",
        )
        self.assertEqual(denied.status_code, 400)
        self.assertEqual(AssignmentSubmission.objects.count(), 0)

    def test_student_cannot_read_or_submit_to_another_students_enrollment(self):
        enrollment, _ = create_pending_enrollment(self.student, self.program, self.plan)
        self.client.force_authenticate(self.other_student)
        response = self.client.get(f"/api/v1/internships/me/enrollments/{enrollment.id}/")
        self.assertEqual(response.status_code, 404)
        response = self.client.post(
            f"/api/v1/internships/me/enrollments/{enrollment.id}/assignments/{self.assignment.id}/submissions/",
            {"response_text": "Unauthorized work"},
            format="json",
        )
        self.assertEqual(response.status_code, 404)

    def test_assignment_submission_and_attempt_history_are_preserved(self):
        enrollment, _ = create_pending_enrollment(self.student, self.program, self.plan)
        self.activate(enrollment)
        self.client.force_authenticate(self.student)
        url = f"/api/v1/internships/me/enrollments/{enrollment.id}/assignments/{self.assignment.id}/submissions/"
        first = self.client.post(url, {"response_text": "First attempt"}, format="json")
        self.assertEqual(first.status_code, 201)
        duplicate = self.client.post(url, {"response_text": "Duplicate attempt"}, format="json")
        self.assertEqual(duplicate.status_code, 400)
        self.assertEqual(AssignmentSubmission.objects.filter(enrollment=enrollment).count(), 1)

    def test_submission_file_is_downloadable_only_by_its_student_or_assigned_mentor(self):
        enrollment, _ = create_pending_enrollment(self.student, self.program, self.plan)
        self.activate(enrollment)
        enrollment.assigned_mentor = self.mentor_profile
        enrollment.save(update_fields=["assigned_mentor", "updated_at"])
        with TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                upload = SimpleUploadedFile("work.txt", b"private assignment work", content_type="text/plain")
                submission = AssignmentSubmission.objects.create(
                    enrollment=enrollment,
                    assignment=self.assignment,
                    attempt_number=1,
                    response_text="Submitted",
                    attachment=upload,
                )
                self.client.force_authenticate(self.other_student)
                denied = self.client.get(
                    f"/api/v1/internships/submissions/assignments/{submission.id}/download/"
                )
                self.assertEqual(denied.status_code, 404)
                self.client.force_authenticate(self.mentor)
                allowed = self.client.get(
                    f"/api/v1/internships/submissions/assignments/{submission.id}/download/"
                )
                self.assertEqual(allowed.status_code, 200)
                self.assertIn("attachment", allowed["Content-Disposition"])
                allowed.close()

    def test_mentor_scope_score_validation_and_progress(self):
        enrollment, _ = create_pending_enrollment(self.student, self.program, self.plan)
        self.activate(enrollment)
        enrollment.assigned_mentor = self.mentor_profile
        enrollment.save(update_fields=["assigned_mentor", "updated_at"])
        submission = AssignmentSubmission.objects.create(
            enrollment=enrollment,
            assignment=self.assignment,
            attempt_number=1,
            response_text="A tested expense summary",
        )
        self.client.force_authenticate(self.other_mentor)
        denied = self.client.post(
            f"/api/v1/internships/mentor/assignments/{submission.id}/evaluate/",
            {"score": "90", "feedback": "Good work.", "decision": "APPROVED"},
            format="json",
        )
        self.assertEqual(denied.status_code, 404)
        self.client.force_authenticate(self.mentor)
        invalid_score = self.client.post(
            f"/api/v1/internships/mentor/assignments/{submission.id}/evaluate/",
            {"score": "101", "feedback": "Good work.", "decision": "APPROVED"},
            format="json",
        )
        self.assertEqual(invalid_score.status_code, 400)
        approved = evaluate_submission(
            submission,
            self.mentor,
            Decimal("92.00"),
            "Clear validation and useful tests.",
            "APPROVED",
        )
        self.assertEqual(approved.score, Decimal("92.00"))
        self.assertEqual(internship_progress(enrollment), {
            "completed_items": 1,
            "total_items": 2,
            "percentage": 50.0,
        })

    def test_project_submission_uses_configured_attempt_limit(self):
        self.project.max_attempts = 1
        self.project.save(update_fields=["max_attempts", "updated_at"])
        enrollment, _ = create_pending_enrollment(self.student, self.program, self.plan)
        self.activate(enrollment)
        self.client.force_authenticate(self.student)
        url = f"/api/v1/internships/me/enrollments/{enrollment.id}/projects/{self.project.id}/submissions/"
        response = self.client.post(url, {"response_text": "Project draft"}, format="json")
        self.assertEqual(response.status_code, 201)
        submission = ProjectSubmission.objects.get(enrollment=enrollment)
        submission.status = ProjectSubmission.Status.RESUBMISSION_REQUIRED
        submission.save(update_fields=["status", "updated_at"])
        response = self.client.post(url, {"response_text": "Project revision"}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(ProjectSubmission.objects.filter(enrollment=enrollment).count(), 1)

    def test_completion_requires_elapsed_duration_and_approved_work(self):
        enrollment, payment = create_pending_enrollment(self.student, self.program, self.plan)
        self.activate(enrollment, payment)
        enrollment.assigned_mentor = self.mentor_profile
        enrollment.ends_at = timezone.now() - timedelta(days=1)
        enrollment.save(update_fields=["assigned_mentor", "ends_at", "updated_at"])
        result = completion_eligibility(enrollment)
        self.assertFalse(result["eligible"])
        self.assertTrue(any("assignment" in reason.lower() for reason in result["reasons"]))
        self.assertTrue(any("project" in reason.lower() for reason in result["reasons"]))

    def test_mentor_can_recommend_completion_after_all_server_checks_pass(self):
        enrollment, _ = create_pending_enrollment(self.student, self.program, self.plan)
        self.activate(enrollment)
        enrollment.assigned_mentor = self.mentor_profile
        enrollment.ends_at = timezone.now() - timedelta(days=1)
        enrollment.save(update_fields=["assigned_mentor", "ends_at", "updated_at"])
        assignment_submission = AssignmentSubmission.objects.create(
            enrollment=enrollment,
            assignment=self.assignment,
            attempt_number=1,
            response_text="A tested implementation.",
        )
        project_submission = ProjectSubmission.objects.create(
            enrollment=enrollment,
            project=self.project,
            attempt_number=1,
            response_text="A documented task-tracker project.",
        )
        evaluate_submission(
            assignment_submission,
            self.mentor,
            Decimal("95.00"),
            "The assignment meets the requirements.",
            "APPROVED",
        )
        evaluate_submission(
            project_submission,
            self.mentor,
            Decimal("90.00"),
            "The project meets the evaluation criteria.",
            "APPROVED",
        )
        self.client.force_authenticate(self.mentor)
        response = self.client.post(
            f"/api/v1/internships/mentor/enrollments/{enrollment.id}/completion/",
            {"final_feedback": "The student completed the practical work successfully."},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        enrollment.refresh_from_db()
        self.assertEqual(enrollment.status, InternshipEnrollment.Status.COMPLETED)
        self.assertFalse(response.data["official_certificate_issued"])


class InternshipSeedTests(TestCase):
    def test_seed_creates_duration_specific_curricula_idempotently_without_publishing(self):
        creator = User.objects.create_user(
            username="seed-admin",
            email="seed-admin@example.com",
            password="test-password",
            role=User.Role.ADMIN,
        )
        category = Category.objects.create(name="Programming", slug="seed-programming")
        course = Course.objects.create(
            category=category,
            title="Python Programming",
            slug="python-programming",
            short_description="Practical Python.",
            description="Published course for internship seed test.",
            status=Course.Status.PUBLISHED,
            created_by=creator,
        )
        source_module = Module.objects.create(
            course=course,
            title="Python Basics",
            slug="seed-python-basics",
            is_published=True,
        )
        Topic.objects.create(
            module=source_module,
            title="Functions",
            slug="seed-functions",
            is_published=True,
        )
        call_command("seed_internships")
        one_month = InternshipPlan.objects.get(slug="one-month")
        one_month.price = Decimal("350.00")
        one_month.save(update_fields=["price", "updated_at"])
        call_command("seed_internships")

        program = InternshipProgram.objects.get(slug="python-programming")
        self.assertEqual(one_month.duration_days, 30)
        self.assertEqual(one_month.price, Decimal("350.00"))
        self.assertEqual(InternshipPlan.objects.get(slug="three-month").duration_days, 90)
        self.assertEqual(InternshipModule.objects.filter(program=program, plan=one_month).count(), 4)
        self.assertEqual(
            InternshipModule.objects.filter(program=program, plan__slug="three-month").count(),
            12,
        )
        self.assertEqual(InternshipAssignment.objects.filter(module__program=program).count(), 16)
        self.assertEqual(InternshipProject.objects.filter(program=program).count(), 2)
        self.assertEqual(program.status, InternshipProgram.Status.DRAFT)
        self.assertFalse(one_month.is_published)
        call_command("seed_internships", "--publish")
        program.refresh_from_db()
        one_month.refresh_from_db()
        self.assertEqual(program.status, InternshipProgram.Status.PUBLISHED)
        self.assertTrue(one_month.is_published)
        self.assertEqual(
            InternshipAssignment.objects.filter(module__program=program, is_published=True).count(),
            16,
        )

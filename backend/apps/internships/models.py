from math import ceil
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.db import models
from django.utils import timezone

from apps.core.models import TimestampedModel

submission_url_validator = URLValidator(schemes=["http", "https"])
submission_file_extensions = {".pdf", ".doc", ".docx", ".txt", ".zip", ".py", ".js", ".html", ".css"}


def validate_submission_file(value):
    extension = Path(value.name).suffix.lower()
    if extension not in submission_file_extensions:
        raise ValidationError("Upload a PDF, DOC/DOCX, TXT, ZIP, or source file.")
    if value.size > 10 * 1024 * 1024:
        raise ValidationError("Submission files must not exceed 10 MB.")


def validate_submission_fields(response_text, submission_url, attachment):
    if not (response_text or submission_url or attachment):
        raise ValidationError("Provide written work, a submission URL, or an attachment.")
    if submission_url:
        submission_url_validator(submission_url)
    if attachment:
        validate_submission_file(attachment)


class InternshipPlan(TimestampedModel):
    slug = models.SlugField(max_length=100, unique=True)
    name = models.CharField(max_length=160)
    duration_days = models.PositiveSmallIntegerField()
    price = models.DecimalField(max_digits=9, decimal_places=2)
    currency = models.CharField(max_length=3, default="INR")
    description = models.TextField()
    eligibility_requires_course_completion = models.BooleanField(default=True)
    display_order = models.PositiveSmallIntegerField(default=0)
    is_published = models.BooleanField(default=False)

    class Meta:
        ordering = ["display_order", "duration_days", "id"]

    def clean(self):
        super().clean()
        if self.duration_days < 1:
            raise ValidationError({"duration_days": "Plan duration must be at least one day."})
        if self.price < 0:
            raise ValidationError({"price": "Plan price cannot be negative."})
        if self.currency != "INR":
            raise ValidationError({"currency": "Only INR pricing is currently supported."})

    def __str__(self):
        return self.name


class InternshipProgram(TimestampedModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        PUBLISHED = "PUBLISHED", "Published"
        ARCHIVED = "ARCHIVED", "Archived"

    course = models.ForeignKey(
        "courses.Course",
        on_delete=models.PROTECT,
        related_name="internship_programs",
    )
    plans = models.ManyToManyField(InternshipPlan, related_name="programs")
    slug = models.SlugField(max_length=120, unique=True)
    title = models.CharField(max_length=200)
    description = models.TextField()
    eligibility_summary = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)
    published_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ["title", "id"]

    def clean(self):
        super().clean()
        if self.status == self.Status.PUBLISHED and self.course_id:
            course = self.course
            if (
                course.status != "PUBLISHED"
                or not course.category.is_active
                or course.published_at is None
            ):
                raise ValidationError({"status": "Publish the source course before publishing its internship."})

    def save(self, *args, **kwargs):
        if self.status == self.Status.PUBLISHED and self.published_at is None:
            self.published_at = timezone.now()
        elif self.status != self.Status.PUBLISHED:
            self.published_at = None
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class InternshipModule(TimestampedModel):
    program = models.ForeignKey(InternshipProgram, on_delete=models.CASCADE, related_name="modules")
    plan = models.ForeignKey(InternshipPlan, on_delete=models.PROTECT, related_name="modules")
    week_number = models.PositiveSmallIntegerField()
    title = models.CharField(max_length=200)
    learning_objectives = models.TextField()
    lesson_content = models.TextField()
    deliverables = models.TextField(blank=True)
    display_order = models.PositiveSmallIntegerField(default=0)
    is_published = models.BooleanField(default=False)

    class Meta:
        ordering = ["week_number", "display_order", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["program", "plan", "week_number"],
                name="unique_internship_week_per_plan",
            ),
        ]

    def clean(self):
        super().clean()
        if self.week_number < 1:
            raise ValidationError({"week_number": "Week number must be positive."})
        if self.plan_id and self.program_id:
            if self.week_number > ceil(self.plan.duration_days / 7):
                raise ValidationError({"week_number": "Week falls outside the plan duration."})
            if self.program.pk and not self.program.plans.filter(pk=self.plan_id).exists():
                raise ValidationError({"plan": "This plan is not available for the selected program."})

    def __str__(self):
        return f"{self.program.title} / {self.plan.name} / Week {self.week_number}"


class InternshipAssignment(TimestampedModel):
    module = models.ForeignKey(InternshipModule, on_delete=models.CASCADE, related_name="assignments")
    slug = models.SlugField(max_length=120)
    title = models.CharField(max_length=200)
    instructions = models.TextField()
    requirements = models.JSONField(default=list, blank=True)
    evaluation_criteria = models.JSONField(default=list, blank=True)
    due_after_days = models.PositiveSmallIntegerField(default=7)
    max_score = models.DecimalField(max_digits=6, decimal_places=2, default=100)
    max_attempts = models.PositiveSmallIntegerField(default=3)
    is_required = models.BooleanField(default=True)
    display_order = models.PositiveSmallIntegerField(default=0)
    is_published = models.BooleanField(default=False)

    class Meta:
        ordering = ["display_order", "id"]
        constraints = [
            models.UniqueConstraint(fields=["module", "slug"], name="unique_internship_assignment_slug"),
        ]

    def clean(self):
        super().clean()
        if not isinstance(self.requirements, list) or not isinstance(self.evaluation_criteria, list):
            raise ValidationError("Requirements and evaluation criteria must be lists.")
        if self.max_score <= 0:
            raise ValidationError({"max_score": "Maximum score must be positive."})
        if self.max_attempts < 1:
            raise ValidationError({"max_attempts": "At least one submission attempt is required."})
        if self.due_after_days < 1:
            raise ValidationError({"due_after_days": "Due date must be at least one day after activation."})

    def __str__(self):
        return self.title


class InternshipProject(TimestampedModel):
    program = models.ForeignKey(InternshipProgram, on_delete=models.CASCADE, related_name="projects")
    plan = models.ForeignKey(InternshipPlan, on_delete=models.PROTECT, related_name="projects")
    slug = models.SlugField(max_length=120)
    title = models.CharField(max_length=200)
    problem_statement = models.TextField()
    instructions = models.TextField()
    requirements = models.JSONField(default=list, blank=True)
    technologies = models.JSONField(default=list, blank=True)
    evaluation_criteria = models.JSONField(default=list, blank=True)
    due_after_days = models.PositiveSmallIntegerField()
    max_score = models.DecimalField(max_digits=6, decimal_places=2, default=100)
    max_attempts = models.PositiveSmallIntegerField(default=5)
    is_required = models.BooleanField(default=True)
    is_published = models.BooleanField(default=False)

    class Meta:
        ordering = ["plan__duration_days", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["program", "plan", "slug"],
                name="unique_internship_project_per_plan",
            ),
        ]

    def clean(self):
        super().clean()
        if not all(isinstance(value, list) for value in (self.requirements, self.technologies, self.evaluation_criteria)):
            raise ValidationError("Requirements, technologies, and evaluation criteria must be lists.")
        if self.due_after_days < 1 or self.due_after_days > self.plan.duration_days:
            raise ValidationError({"due_after_days": "Project deadline must fall within the plan duration."})
        if self.max_score <= 0:
            raise ValidationError({"max_score": "Maximum score must be positive."})
        if self.max_attempts < 1:
            raise ValidationError({"max_attempts": "At least one submission attempt is required."})
        if self.program_id and self.plan_id and self.program.pk:
            if not self.program.plans.filter(pk=self.plan_id).exists():
                raise ValidationError({"plan": "This plan is not available for the selected program."})

    def __str__(self):
        return self.title


class MentorProfile(TimestampedModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="mentor_profile",
    )
    bio = models.TextField(blank=True)
    expertise = models.JSONField(default=list, blank=True)
    assigned_programs = models.ManyToManyField(InternshipProgram, related_name="mentors", blank=True)

    def clean(self):
        super().clean()
        if self.user_id and self.user.role != self.user.Role.MENTOR:
            raise ValidationError({"user": "Mentor profiles require a mentor account."})
        if not isinstance(self.expertise, list):
            raise ValidationError({"expertise": "Expertise must be a list."})

    def __str__(self):
        return self.user.get_full_name() or self.user.username


class InternshipEnrollment(TimestampedModel):
    class Status(models.TextChoices):
        PAYMENT_PENDING = "PAYMENT_PENDING", "Payment pending"
        ACTIVE = "ACTIVE", "Active"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="internship_enrollments",
    )
    program = models.ForeignKey(InternshipProgram, on_delete=models.PROTECT, related_name="enrollments")
    plan = models.ForeignKey(InternshipPlan, on_delete=models.PROTECT, related_name="enrollments")
    assigned_mentor = models.ForeignKey(
        MentorProfile,
        on_delete=models.SET_NULL,
        related_name="assigned_enrollments",
        blank=True,
        null=True,
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PAYMENT_PENDING)
    snapshot_price = models.DecimalField(max_digits=9, decimal_places=2)
    snapshot_currency = models.CharField(max_length=3, default="INR")
    snapshot_duration_days = models.PositiveSmallIntegerField()
    course_completion_verified = models.BooleanField(default=False)
    payment_verified_at = models.DateTimeField(blank=True, null=True)
    starts_at = models.DateTimeField(blank=True, null=True)
    ends_at = models.DateTimeField(blank=True, null=True)
    active_student_program_key = models.CharField(max_length=80, unique=True, blank=True, null=True, editable=False)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["student", "status"]),
            models.Index(fields=["assigned_mentor", "status"]),
        ]

    def clean(self):
        super().clean()
        if self.student_id and self.student.role != self.student.Role.STUDENT:
            raise ValidationError({"student": "Internship enrollments require a student account."})
        if self.snapshot_price < 0:
            raise ValidationError({"snapshot_price": "Enrollment price cannot be negative."})
        if self.snapshot_duration_days < 1:
            raise ValidationError({"snapshot_duration_days": "Enrollment duration must be positive."})
        if self.status == self.Status.ACTIVE:
            if not self.payment_verified_at or not self.starts_at or not self.ends_at:
                raise ValidationError("Active enrollments require verified payment and server-calculated dates.")
        if self.program_id and self.plan_id and not self.program.plans.filter(pk=self.plan_id).exists():
            raise ValidationError({"plan": "This plan is not available for the selected program."})
        if self.assigned_mentor_id and self.program_id:
            if not self.program.mentors.filter(pk=self.assigned_mentor_id).exists():
                raise ValidationError({"assigned_mentor": "Mentor must be assigned to this internship program."})

    def save(self, *args, **kwargs):
        if self.status in {self.Status.PAYMENT_PENDING, self.Status.ACTIVE} and self.student_id and self.program_id:
            self.active_student_program_key = f"{self.student_id}:{self.program_id}"
        else:
            self.active_student_program_key = None
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student} / {self.program} / {self.plan}"


class InternshipPayment(TimestampedModel):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        VERIFIED = "VERIFIED", "Verified"
        FAILED = "FAILED", "Failed"
        CANCELLED = "CANCELLED", "Cancelled"
        REFUNDED = "REFUNDED", "Refunded"

    class Provider(models.TextChoices):
        MANUAL = "MANUAL", "Manual verification"
        RAZORPAY = "RAZORPAY", "Razorpay"

    enrollment = models.ForeignKey(InternshipEnrollment, on_delete=models.PROTECT, related_name="payments")
    amount = models.DecimalField(max_digits=9, decimal_places=2)
    currency = models.CharField(max_length=3, default="INR")
    provider = models.CharField(max_length=20, choices=Provider.choices, default=Provider.MANUAL)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    provider_order_id = models.CharField(max_length=160, blank=True, db_index=True)
    provider_payment_id = models.CharField(max_length=160, blank=True, null=True, unique=True)
    verified_at = models.DateTimeField(blank=True, null=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="verified_internship_payments",
        blank=True,
        null=True,
    )

    class Meta:
        ordering = ["-created_at", "-id"]

    def clean(self):
        super().clean()
        if self.amount < 0:
            raise ValidationError({"amount": "Payment amount cannot be negative."})
        if self.status == self.Status.VERIFIED and (not self.verified_at or not self.provider_payment_id):
            raise ValidationError("Verified payments require a provider reference and verification timestamp.")
        if self.enrollment_id and self.amount != self.enrollment.snapshot_price:
            raise ValidationError({"amount": "Payment must match the enrollment price snapshot."})
        if self.enrollment_id and self.currency != self.enrollment.snapshot_currency:
            raise ValidationError({"currency": "Payment currency must match the enrollment snapshot."})

    def __str__(self):
        return f"{self.enrollment_id}: {self.amount} {self.currency} ({self.status})"


class AssignmentSubmission(TimestampedModel):
    class Status(models.TextChoices):
        SUBMITTED = "SUBMITTED", "Submitted"
        RESUBMISSION_REQUIRED = "RESUBMISSION_REQUIRED", "Resubmission required"
        APPROVED = "APPROVED", "Approved"

    enrollment = models.ForeignKey(InternshipEnrollment, on_delete=models.PROTECT, related_name="assignment_submissions")
    assignment = models.ForeignKey(InternshipAssignment, on_delete=models.PROTECT, related_name="submissions")
    attempt_number = models.PositiveSmallIntegerField()
    response_text = models.TextField(blank=True)
    submission_url = models.URLField(blank=True, validators=[submission_url_validator])
    attachment = models.FileField(upload_to="internship_submissions/assignments/", blank=True, validators=[validate_submission_file])
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.SUBMITTED)
    submitted_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["assignment_id", "attempt_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["enrollment", "assignment", "attempt_number"],
                name="unique_internship_assignment_attempt",
            ),
        ]

    def clean(self):
        super().clean()
        if self.enrollment_id and self.assignment_id:
            if self.enrollment.program_id != self.assignment.module.program_id or self.enrollment.plan_id != self.assignment.module.plan_id:
                raise ValidationError({"assignment": "Assignment is not part of this enrolled plan."})
        validate_submission_fields(self.response_text, self.submission_url, self.attachment)

    def __str__(self):
        return f"{self.assignment.title} / attempt {self.attempt_number}"


class ProjectSubmission(TimestampedModel):
    class Status(models.TextChoices):
        SUBMITTED = "SUBMITTED", "Submitted"
        RESUBMISSION_REQUIRED = "RESUBMISSION_REQUIRED", "Resubmission required"
        APPROVED = "APPROVED", "Approved"

    enrollment = models.ForeignKey(InternshipEnrollment, on_delete=models.PROTECT, related_name="project_submissions")
    project = models.ForeignKey(InternshipProject, on_delete=models.PROTECT, related_name="submissions")
    attempt_number = models.PositiveSmallIntegerField()
    response_text = models.TextField(blank=True)
    submission_url = models.URLField(blank=True, validators=[submission_url_validator])
    attachment = models.FileField(upload_to="internship_submissions/projects/", blank=True, validators=[validate_submission_file])
    status = models.CharField(max_length=24, choices=Status.choices, default=Status.SUBMITTED)
    submitted_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["project_id", "attempt_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["enrollment", "project", "attempt_number"],
                name="unique_internship_project_attempt",
            ),
        ]

    def clean(self):
        super().clean()
        if self.enrollment_id and self.project_id:
            if self.enrollment.program_id != self.project.program_id or self.enrollment.plan_id != self.project.plan_id:
                raise ValidationError({"project": "Project is not part of this enrolled plan."})
        validate_submission_fields(self.response_text, self.submission_url, self.attachment)

    def __str__(self):
        return f"{self.project.title} / attempt {self.attempt_number}"


class MentorEvaluation(TimestampedModel):
    class Decision(models.TextChoices):
        APPROVED = "APPROVED", "Approved"
        RESUBMISSION_REQUIRED = "RESUBMISSION_REQUIRED", "Resubmission required"

    mentor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="internship_evaluations")
    assignment_submission = models.ForeignKey(
        AssignmentSubmission,
        on_delete=models.PROTECT,
        related_name="evaluations",
        blank=True,
        null=True,
    )
    project_submission = models.ForeignKey(
        ProjectSubmission,
        on_delete=models.PROTECT,
        related_name="evaluations",
        blank=True,
        null=True,
    )
    score = models.DecimalField(max_digits=6, decimal_places=2)
    feedback = models.TextField()
    decision = models.CharField(max_length=24, choices=Decision.choices)
    reviewed_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-reviewed_at", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(assignment_submission__isnull=False, project_submission__isnull=True)
                    | models.Q(assignment_submission__isnull=True, project_submission__isnull=False)
                ),
                name="mentor_evaluation_exactly_one_submission",
            ),
        ]

    def clean(self):
        super().clean()
        if bool(self.assignment_submission_id) == bool(self.project_submission_id):
            raise ValidationError("An evaluation must refer to exactly one submission.")
        submission = self.assignment_submission or self.project_submission
        maximum = (
            self.assignment_submission.assignment.max_score
            if self.assignment_submission_id
            else self.project_submission.project.max_score
        )
        if self.score < 0 or self.score > maximum:
            raise ValidationError({"score": f"Score must be between 0 and {maximum}."})
        if submission and submission.enrollment.assigned_mentor_id:
            if submission.enrollment.assigned_mentor.user_id != self.mentor_id:
                raise ValidationError({"mentor": "Only the assigned mentor can evaluate this submission."})

    def __str__(self):
        return f"{self.mentor} evaluation ({self.decision})"


class InternshipCompletion(TimestampedModel):
    enrollment = models.OneToOneField(
        InternshipEnrollment,
        on_delete=models.PROTECT,
        related_name="completion",
    )
    mentor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="internship_completions")
    final_feedback = models.TextField()
    eligibility_verified_at = models.DateTimeField()
    mentor_approved_at = models.DateTimeField(default=timezone.now)
    official_certificate_issued = models.BooleanField(default=False, editable=False)

    def clean(self):
        super().clean()
        if self.official_certificate_issued:
            raise ValidationError({"official_certificate_issued": "Official certificate issuance is not enabled."})

    def __str__(self):
        return f"Completion recommendation for enrollment {self.enrollment_id}"

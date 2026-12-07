from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.assessments.models import MCQOption
from apps.courses.models import Course
from apps.courses.services import (
    build_course_publication_set,
    publish_course_publication_set,
    validate_course_draft_readiness,
    validate_published_course_hierarchy,
)


class Command(BaseCommand):
    help = "Check course publication readiness or publish a validated course atomically"

    def add_arguments(self, parser):
        parser.add_argument("course_slug")
        parser.add_argument("--publish", action="store_true")

    def handle(self, *args, **options):
        try:
            if options["publish"]:
                publication_set = self.publish_course(options["course_slug"])
                self.write_counts(publication_set)
                self.stdout.write(self.style.SUCCESS("Published hierarchy validation passed."))
                return

            course = Course.objects.filter(slug=options["course_slug"]).first()
            if course is None:
                raise CommandError("Course not found.")
            if course.status == Course.Status.DRAFT:
                publication_set = validate_course_draft_readiness(course)
                self.stdout.write(self.style.SUCCESS("Draft publication readiness passed."))
            elif course.status == Course.Status.PUBLISHED:
                publication_set = validate_published_course_hierarchy(course)
                self.stdout.write(self.style.SUCCESS("Published hierarchy validation passed."))
            else:
                raise CommandError("Archived courses cannot be publication-validated.")
            self.write_counts(publication_set)
            self.stdout.write("Dry run only; no database records were changed.")
        except ValidationError as exc:
            self.stderr.write(self.style.ERROR("Publication validation failed:"))
            for error in exc.messages:
                self.stderr.write(f"- {error}")
            raise CommandError("No publication changes were made.")

    @transaction.atomic
    def publish_course(self, course_slug):
        course = (
            Course.objects.select_for_update()
            .filter(slug=course_slug)
            .first()
        )
        if course is None:
            raise CommandError("Course not found.")

        if course.status == Course.Status.PUBLISHED:
            return validate_published_course_hierarchy(course)
        if course.status != Course.Status.DRAFT:
            raise CommandError("Archived courses cannot be published.")
        if course.published_at is not None:
            raise ValidationError("A draft course cannot have a publication timestamp.")

        publication_set = build_course_publication_set(course, lock=True)
        validate_course_draft_readiness(course, publication_set)
        publish_course_publication_set(course, publication_set)

        published_course = Course.objects.select_related("category").get(pk=course.pk)
        published_set = build_course_publication_set(published_course, lock=True)
        validate_published_course_hierarchy(published_course, published_set)
        return published_set

    def write_counts(self, publication_set):
        assessments = publication_set.assessments
        questions = [
            question
            for assessment in assessments
            for question in assessment.questions.filter(is_active=True)
        ]
        option_count = MCQOption.objects.filter(question__in=questions).count()
        self.stdout.write(
            "Selected resources: "
            f"modules={len(publication_set.modules)}, "
            f"topics={len(publication_set.topics)}, "
            f"content_blocks={len(publication_set.content_blocks)}, "
            f"code_examples={len(publication_set.code_examples)}, "
            f"interview_questions={len(publication_set.interview_questions)}, "
            f"practice_exercises={len(publication_set.practice_exercises)}, "
            f"required_assessments={sum(item.is_required for item in assessments)}, "
            f"mcqs={len(questions)}, options={option_count}, "
            f"study_materials={len(publication_set.study_materials)}, "
            f"mini_projects={len(publication_set.mini_projects)}"
        )

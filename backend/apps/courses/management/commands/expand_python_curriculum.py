from django.core.management.base import BaseCommand, CommandError

from apps.courses.curriculum_expansion import run_expansion
from apps.courses.python_curriculum_v1_1 import NEW_MODULES


class Command(BaseCommand):
    help = (
        "Safely add new, unpublished V1.1 Beginner-to-Advanced modules and topics "
        "to an existing course without editing, publishing, or deleting any "
        "existing record. Safe to re-run; already-applied modules are reported, "
        "not duplicated."
    )

    def add_arguments(self, parser):
        modes = parser.add_mutually_exclusive_group(required=True)
        modes.add_argument("--validate-only", action="store_true", help="Validate authored data and check for conflicts only.")
        modes.add_argument("--preview", action="store_true", help="Run the full expansion and roll back; no changes are saved.")
        modes.add_argument("--apply", action="store_true", help="Run the full expansion and commit the changes.")
        parser.add_argument(
            "--course-slug", default="python-programming",
            help="Slug of the course to expand (defaults to python-programming).",
        )

    def handle(self, *args, **options):
        mode = "apply" if options["apply"] else "preview" if options["preview"] else "validate-only"
        report = run_expansion(options["course_slug"], NEW_MODULES, mode)

        for label in report.already:
            self.stdout.write(f"already present: {label}")
        for label in report.created:
            verb = "created" if mode == "apply" else "would create"
            self.stdout.write(f"{verb}: {label}")
        for message in report.conflicts:
            self.stdout.write(self.style.WARNING(f"conflict: {message}"))

        self.stdout.write(
            f"Summary: created={len(report.created)}, already={len(report.already)}, "
            f"conflicts={len(report.conflicts)}"
        )

        if report.conflicts and mode == "validate-only":
            raise CommandError("Validation found conflicts; no changes were made.")
        if mode == "preview":
            self.stdout.write("Preview only; no database changes were made.")
        elif mode == "validate-only":
            self.stdout.write(self.style.SUCCESS("Authored expansion data validated against the current database."))
        else:
            self.stdout.write(self.style.SUCCESS(
                "Expansion applied. New modules and topics remain unpublished and invisible to students "
                "until a separate, explicit publication review."
            ))

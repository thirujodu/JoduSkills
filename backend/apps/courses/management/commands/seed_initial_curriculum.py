from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.accounts.models import User
from apps.courses.models import Category, Course, Module, Topic


CURRICULUM = [
    (
        "python-basics",
        "Python Basics",
        [
            ("welcome-to-python", "Welcome to Python", "5"),
            ("first-python-program", "Your first Python program", "8"),
            ("variables-and-values", "Variables and values", "12"),
            ("working-with-strings", "Working with strings", "14"),
        ],
    ),
    (
        "python-control-flow",
        "Control Flow",
        [
            ("numbers-and-operators", "Numbers and operators", "12"),
            ("decisions-with-if", "Make decisions with if", "16"),
        ],
    ),
    (
        "python-reusable-code",
        "Reusable Code and Collections",
        [
            ("loops", "Repeat work with loops", "18"),
            ("functions", "Functions that do a job", "20"),
            ("collections", "Lists and dictionaries", "20"),
        ],
    ),
]


class Command(BaseCommand):
    help = "Seed the initial nine-topic Python demo curriculum"

    def add_arguments(self, parser):
        parser.add_argument(
            "--created-by",
            help="Username of the active staff user who will own the seeded course.",
        )

    def handle(self, *args, **options):
        created = existing = skipped = 0

        creator_username = options["created_by"]
        if settings.REQUIRE_EXPLICIT_SEED_OWNER and not creator_username:
            raise CommandError("Production seeding requires an explicit --created-by staff username.")
        if creator_username:
            creator = User.objects.filter(
                username=creator_username,
                is_staff=True,
                is_active=True,
            ).first()
            if creator is None:
                raise CommandError("--created-by must identify an active staff user.")
        else:
            creator = User.objects.filter(is_staff=True).first()
            if creator is None:
                creator, creator_created = User.objects.get_or_create(
                    username="joduskills-seeder",
                    defaults={
                        "email": "seeder@joduskills.local",
                        "role": User.Role.ADMIN,
                        "is_active": True,
                    },
                )
                if creator_created:
                    creator.set_unusable_password()
                    creator.save(update_fields=["password"])

        category, category_created = Category.objects.get_or_create(
            slug="programming-languages",
            defaults={
                "name": "Programming Languages",
                "description": "Programming language courses.",
                "display_order": 1,
                "is_active": True,
            },
        )
        if category_created:
            created += 1
        else:
            existing += 1

        course, course_created = Course.objects.get_or_create(
            slug="python-programming",
            defaults={
                "category": category,
                "title": "Python Programming",
                "short_description": "Build a strong foundation in Python with clear lessons, guided exercises, and practical mini projects.",
                "description": "A sequential Python learning curriculum.",
                "difficulty": Course.Difficulty.BEGINNER,
                "language": "English",
                "prerequisites": "No prior programming experience is required.",
                "learning_outcomes": "Write Python statements, use variables and control flow, and create reusable functions and collections.",
                "estimated_duration_minutes": 125,
                "is_free": True,
                "sequential_learning_enabled": True,
                "status": Course.Status.DRAFT,
                "display_order": 1,
                "created_by": creator,
            },
        )
        if course_created:
            created += 1
        else:
            existing += 1
            if course.category_id != category.id:
                skipped += 1

        for module_index, (module_slug, module_title, topics) in enumerate(CURRICULUM, start=1):
            module, module_created = Module.objects.get_or_create(
                course=course,
                slug=module_slug,
                defaults={
                    "title": module_title,
                    "description": "",
                    "display_order": module_index,
                    "is_published": False,
                },
            )
            if module_created:
                created += 1
            else:
                existing += 1

            for topic_index, (topic_slug, topic_title, read_time) in enumerate(topics, start=1):
                topic, topic_created = Topic.objects.get_or_create(
                    module=module,
                    slug=topic_slug,
                    defaults={
                        "title": topic_title,
                        "introduction": "",
                        "learning_objectives": "",
                        "estimated_read_time_minutes": int(read_time),
                        "display_order": topic_index,
                        "requires_assessment": True,
                        "is_published": False,
                    },
                )
                if topic_created:
                    created += 1
                else:
                    existing += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Seed summary: created={created}, existing={existing}, skipped={skipped}"
            )
        )

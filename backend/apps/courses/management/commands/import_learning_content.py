import csv
import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.assessments.models import Assessment, MCQOption, MCQQuestion
from apps.courses.models import ContentBlock, InterviewQuestion, Topic


class Command(BaseCommand):
    help = "Safely import content blocks, interview questions, or MCQ questions/options"

    def add_arguments(self, parser):
        parser.add_argument("kind", choices=["content", "interview", "mcq"])
        parser.add_argument("file", type=str)
        parser.add_argument("--topic", type=str, help="Target topic slug")
        parser.add_argument("--assessment", type=int, help="Target assessment ID")
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **options):
        path = Path(options["file"])
        if not path.exists():
            raise CommandError(f"Import file does not exist: {path}")
        if path.stat().st_size > 10 * 1024 * 1024:
            raise CommandError("Import files must not exceed 10 MB.")

        try:
            if path.suffix.lower() == ".json":
                rows = json.loads(path.read_text(encoding="utf-8-sig"))
                if not isinstance(rows, list):
                    raise CommandError("JSON import must contain a list of objects.")
            elif path.suffix.lower() == ".csv":
                with path.open("r", encoding="utf-8-sig", newline="") as handle:
                    rows = list(csv.DictReader(handle))
            else:
                raise CommandError("Only .json and .csv import files are supported.")
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise CommandError(f"Unable to read import file: {exc}")

        errors = []
        try:
            with transaction.atomic():
                for index, row in enumerate(rows, start=1):
                    try:
                        self.import_row(options, row)
                    except Exception as exc:
                        errors.append(f"Row {index}: {exc}")
                if errors:
                    raise CommandError("Import validation failed:\n" + "\n".join(errors))
                if options["dry_run"]:
                    raise transaction.TransactionManagementError("DRY_RUN")
        except transaction.TransactionManagementError as exc:
            if str(exc) == "DRY_RUN":
                pass
            else:
                raise

        if options["dry_run"]:
            self.stdout.write(self.style.SUCCESS(f"Dry-run passed: {len(rows)} rows validated"))
        else:
            self.stdout.write(self.style.SUCCESS(f"Import complete: {len(rows)} rows created"))

    def import_row(self, options, row):
        kind = options["kind"]
        if kind == "content":
            topic_slug = options["topic"]
            topic = Topic.objects.filter(slug=topic_slug).select_related("module").first()
            if not topic:
                raise CommandError(f"Unknown topic slug: {topic_slug}")
            block_type = str(row.get("block_type", "")).upper()
            if block_type not in ContentBlock.BlockType.values:
                raise CommandError(f"Invalid block_type: {block_type}")
            if block_type == "CODE" and not row.get("source_code"):
                raise CommandError("CODE blocks require source_code")
            if block_type == "PARAGRAPH" and not row.get("body"):
                raise CommandError("PARAGRAPH blocks require body")
            if not options["dry_run"]:
                ContentBlock.objects.create(
                    topic=topic,
                    block_type=block_type,
                    heading=row.get("heading", ""),
                    body=row.get("body", ""),
                    programming_language=row.get("programming_language", ""),
                    source_code=row.get("source_code", ""),
                    expected_output=row.get("expected_output", ""),
                    structured_data=json.loads(row["structured_data"]) if isinstance(row.get("structured_data"), str) and row.get("structured_data") else {},
                    display_order=int(row.get("display_order", 0)),
                    is_published=False,
                    created_by=Topic.objects.first().module.course.created_by,
                )
        elif kind == "interview":
            topic_slug = options["topic"]
            topic = Topic.objects.filter(slug=topic_slug).select_related("module").first()
            if not topic:
                raise CommandError(f"Unknown topic slug: {topic_slug}")
            difficulty = str(row.get("difficulty", "BEGINNER")).upper()
            question_type = str(row.get("question_type", "CONCEPTUAL")).upper()
            if difficulty not in InterviewQuestion.Difficulty.values:
                raise CommandError(f"Invalid difficulty: {difficulty}")
            if question_type not in InterviewQuestion.QuestionType.values:
                raise CommandError(f"Invalid question_type: {question_type}")
            if not row.get("question") or not row.get("short_answer"):
                raise CommandError("question and short_answer are required")
            if not options["dry_run"]:
                InterviewQuestion.objects.create(
                    topic=topic,
                    question=row["question"],
                    short_answer=row["short_answer"],
                    detailed_answer=row.get("detailed_answer", ""),
                    difficulty=difficulty,
                    question_type=question_type,
                    programming_language=row.get("programming_language", "Python"),
                    code_example=row.get("code_example", ""),
                    expected_output=row.get("expected_output", ""),
                    explanation=row.get("explanation", ""),
                    tags=self.parse_tags(row.get("tags")),
                    is_important=str(row.get("is_important", "")).lower() in {"true", "1", "yes"},
                    display_order=int(row.get("display_order", 0)),
                    is_published=False,
                    created_by=topic.module.course.created_by,
                )
        elif kind == "mcq":
            assessment_id = options["assessment"]
            assessment = Assessment.objects.filter(pk=assessment_id).first()
            if not assessment:
                raise CommandError(f"Unknown assessment ID: {assessment_id}")
            if not row.get("question_text"):
                raise CommandError("question_text is required")
            marks = int(row.get("marks", 1))
            if marks < 1:
                raise CommandError("marks must be positive")
            option_values = []
            for key in ("option_1", "option_2", "option_3", "option_4"):
                if row.get(key):
                    option_values.append(row[key])
            if len(option_values) < 2:
                raise CommandError("At least two options are required")
            correct_option = str(row.get("correct_option", "")).strip()
            if correct_option not in {str(index) for index in range(1, len(option_values) + 1)}:
                raise CommandError("correct_option must identify a valid option number")
            if not options["dry_run"]:
                question = MCQQuestion.objects.create(
                    assessment=assessment,
                    question_text=row["question_text"],
                    difficulty=str(row.get("difficulty", "BEGINNER")).upper(),
                    programming_language=row.get("programming_language", "Python"),
                    code_snippet=row.get("code_snippet", ""),
                    explanation=row.get("explanation", ""),
                    marks=marks,
                    display_order=int(row.get("display_order", 0)),
                    is_active=True,
                )
                for index, text in enumerate(option_values, start=1):
                    MCQOption.objects.create(
                        question=question,
                        option_text=text,
                        is_correct=str(index) == correct_option,
                        display_order=index,
                    )

    def parse_tags(self, value):
        if not value:
            return []
        if isinstance(value, list):
            return value
        try:
            parsed = json.loads(value)
            return parsed if isinstance(parsed, list) else [str(parsed)]
        except json.JSONDecodeError:
            return [tag.strip() for tag in str(value).split(",") if tag.strip()]

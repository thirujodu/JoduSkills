from django.core.management.base import BaseCommand

from apps.assessments.models import Assessment, MCQOption, MCQQuestion
from apps.courses.models import (
    CodeExample,
    ContentBlock,
    InterviewQuestion,
    PracticeExercise,
    Topic,
)
from apps.projects.models import MiniProject


TOPIC_EXPLANATIONS = {
    "welcome-to-python": ("Python is a programming language that executes readable instructions.", 'print("Hello, future!")', "Hello, future!", "Python displays text with print()."),
    "first-python-program": ("A Python program runs instructions in sequence.", 'message = "Learning by building"\nprint(message)', "Learning by building", "Assignment creates a name that refers to a value."),
    "variables-and-values": ("Variables name values so programs can reuse information.", 'learner = "Mina"\nlessons_done = 2\nprint(learner, lessons_done)', "Mina 2", "Use descriptive names and the assignment operator."),
    "working-with-strings": ("Strings store text and f-strings insert values into messages.", 'name = "Mina"\nprint(f"Welcome, {name}!")', "Welcome, Mina!", "Prefix formatted strings with f."),
    "numbers-and-operators": ("Python arithmetic operators calculate numeric values.", "hours = 1.5 * 4\nprint(hours)", "6.0", "Division and multiplication follow normal arithmetic rules."),
    "decisions-with-if": ("An if statement runs an indented block when a condition is true.", 'score = 3\nif score >= 3:\n    print("Ready")', "Ready", "Use a colon and consistent indentation."),
    "loops": ("Loops repeat instructions for a sequence or range.", 'topics = ["variables", "loops"]\nfor topic in topics:\n    print(topic)', "variables\nloops", "The loop variable receives one item at a time."),
    "functions": ("Functions name reusable blocks of instructions.", 'def welcome(name):\n    return f"Welcome, {name}!"\nprint(welcome("Mina"))', "Welcome, Mina!", "Call a function by name and use return for a result."),
    "collections": ("Lists preserve ordered items and dictionaries map keys to values.", 'course = {"name": "Python", "lessons": 10}\nprint(course["name"])', "Python", "Choose collections based on how data is accessed."),
}


class Command(BaseCommand):
    help = "Seed original Python learning content for the existing nine-topic curriculum"

    def handle(self, *args, **options):
        counts = {"created": 0, "existing": 0}

        for topic in Topic.objects.filter(
            module__course__slug="python-programming",
        ).select_related("module", "module__course").order_by("module__display_order", "display_order", "id"):
            explanation, code, output, summary = TOPIC_EXPLANATIONS.get(
                topic.slug,
                (f"Learn the core ideas of {topic.title}.", "print('Example')", "Example", "Use small, verified examples."),
            )

            blocks = [
                ("HEADING", "Learning objectives", topic.title),
                ("PARAGRAPH", "Introduction", explanation),
                ("SYNTAX", "Syntax", code),
                ("CODE", "Practical example", code),
                ("OUTPUT", "Expected output", output),
                ("REAL_WORLD_EXAMPLE", "Real-world application", "Use this concept in a small application or automation."),
                ("COMMON_MISTAKE", "Common mistake", "Check syntax, indentation, variable names, and quote matching."),
                ("NOTE", "Important note", "Read the example from top to bottom and verify every result."),
                ("SUMMARY", "Summary", summary),
            ]
            for index, (block_type, heading, body) in enumerate(blocks, start=1):
                defaults = {
                    "body": body,
                    "source_code": code if block_type == "CODE" else "",
                    "expected_output": output if block_type in {"CODE", "OUTPUT"} else "",
                    "programming_language": "Python",
                    "is_published": False,
                    "created_by": topic.module.course.created_by,
                }
                duplicates = list(ContentBlock.objects.filter(
                    topic=topic,
                    block_type=block_type,
                    heading=heading,
                    display_order=index,
                ).order_by("id"))
                if duplicates:
                    created = False
                    if len(duplicates) > 1:
                        ContentBlock.objects.filter(pk__in=[item.pk for item in duplicates[1:]]).delete()
                else:
                    ContentBlock.objects.create(
                        topic=topic,
                        block_type=block_type,
                        heading=heading,
                        display_order=index,
                        **defaults,
                    )
                    created = True
                counts["created" if created else "existing"] += 1

            code_title = f"{topic.title}: practical example"
            code_duplicates = list(CodeExample.objects.filter(topic=topic, title=code_title).order_by("id"))
            if code_duplicates:
                created = False
                if len(code_duplicates) > 1:
                    CodeExample.objects.filter(pk__in=[item.pk for item in code_duplicates[1:]]).delete()
            else:
                CodeExample.objects.create(
                    topic=topic,
                    title=code_title,
                    description=f"Hands-on example for {topic.title}.",
                    programming_language="Python",
                    source_code=code,
                    expected_output=output,
                    explanation=summary,
                    difficulty="BEGINNER",
                    display_order=1,
                    is_published=False,
                )
                created = True
            counts["created" if created else "existing"] += 1

            for number in range(1, 16):
                question_text = f"{topic.title}: interview concept {number}"
                short_answer = f"Explain concept {number} clearly and relate it to {topic.title}."
                duplicates = list(InterviewQuestion.objects.filter(topic=topic, question=question_text).order_by("id"))
                if duplicates:
                    created = False
                    if len(duplicates) > 1:
                        InterviewQuestion.objects.filter(pk__in=[item.pk for item in duplicates[1:]]).delete()
                else:
                    InterviewQuestion.objects.create(
                        topic=topic,
                        question=question_text,
                        short_answer=short_answer,
                        detailed_answer=f"In {topic.title}, concept {number} should be understood through the topic's syntax and verified example.",
                        difficulty="BEGINNER" if number <= 5 else "INTERMEDIATE" if number <= 12 else "ADVANCED",
                        question_type=["CONCEPTUAL", "PRACTICAL", "CODING", "OUTPUT_BASED", "DEBUGGING"][number % 5],
                        programming_language="Python",
                        code_example=code if number % 3 == 0 else "",
                        expected_output=output if number % 3 == 0 else "",
                        explanation=summary,
                        tags=["python", topic.slug],
                        is_important=number <= 5,
                        display_order=number,
                        is_published=False,
                        created_by=topic.module.course.created_by,
                    )
                    created = True
                counts["created" if created else "existing"] += 1

            for number in range(1, 4):
                exercise_title = f"{topic.title}: practice {number}"
                exercise_duplicates = list(PracticeExercise.objects.filter(topic=topic, title=exercise_title).order_by("id"))
                if exercise_duplicates:
                    created = False
                    if len(exercise_duplicates) > 1:
                        PracticeExercise.objects.filter(pk__in=[item.pk for item in exercise_duplicates[1:]]).delete()
                else:
                    PracticeExercise.objects.create(
                        topic=topic,
                        title=exercise_title,
                        problem_statement=f"Build a small verified Python example that demonstrates {topic.title.lower()}.",
                        requirements=[f"Use {topic.title.lower()} correctly", "Print a clear result", "Compare the result with the expected output"],
                        difficulty="BEGINNER",
                        programming_language="Python",
                        sample_input="No input" if number == 1 else "Learner input",
                        expected_output=output,
                        hints=["Start with the smallest working example", "Run the code after every change"],
                        solution_code=code,
                        solution_explanation=summary,
                        display_order=number,
                        is_published=False,
                    )
                    created = True
                counts["created" if created else "existing"] += 1

            assessment_title = f"{topic.title}: knowledge check"
            assessment_duplicates = list(
                Assessment.objects.filter(topic=topic, title=assessment_title).order_by("id")
            )
            if assessment_duplicates:
                assessment = assessment_duplicates[0]
                created = False
                if len(assessment_duplicates) > 1:
                    Assessment.objects.filter(
                        pk__in=[item.pk for item in assessment_duplicates[1:]],
                    ).delete()
            else:
                assessment = Assessment.objects.create(
                    topic=topic,
                    title=assessment_title,
                    description=f"Mandatory checkpoint for {topic.title}.",
                    passing_percentage=80,
                    time_limit_minutes=20,
                    max_attempts=None,
                    is_required=True,
                    shuffle_questions=False,
                    shuffle_options=False,
                    display_order=1,
                    is_published=False,
                )
                created = True
            counts["created" if created else "existing"] += 1

            for number in range(1, 11):
                question_text = f"{topic.title}: which result or statement is correct for question {number}?"
                duplicate_questions = list(
                    MCQQuestion.objects.filter(
                        assessment=assessment,
                        question_text=question_text,
                    ).order_by("id")
                )
                if duplicate_questions:
                    question = duplicate_questions[0]
                    question_created = False
                    if len(duplicate_questions) > 1:
                        MCQQuestion.objects.filter(
                            pk__in=[item.pk for item in duplicate_questions[1:]],
                        ).delete()
                        counts["existing"] += len(duplicate_questions) - 1
                else:
                    question = MCQQuestion.objects.create(
                        assessment=assessment,
                        question_text=question_text,
                        question_type="SINGLE_CORRECT",
                        difficulty="BEGINNER" if number <= 6 else "INTERMEDIATE",
                        programming_language="Python",
                        code_snippet=code if number % 4 == 0 else "",
                        explanation=summary,
                        marks=1,
                        display_order=number,
                        is_active=True,
                    )
                    question_created = True
                counts["created" if question_created else "existing"] += 1
                if question_created or not question.options.exists():
                    for option_number in range(1, 5):
                        text = (
                            f"{output}" if option_number == 1
                            else f"An incorrect result for option {option_number}"
                        )
                        MCQOption.objects.create(
                            question=question,
                            option_text=text,
                            is_correct=option_number == 1,
                            display_order=option_number,
                        )
                        counts["created"] += 1

        course = Topic.objects.filter(module__course__slug="python-programming").select_related("module__course").first()
        if course:
            course_record = course.module.course
            projects = [
                ("Study Goal Tracker", "Track and report a learner's weekly study goals."),
                ("Python Lesson Quiz", "Build a small quiz that scores a learner's answers."),
                ("Personal Learning Dashboard", "Summarize completed topics and recommended practice."),
            ]
            for index, (title, problem) in enumerate(projects, start=1):
                project_duplicates = list(
                    MiniProject.objects.filter(course=course_record, title=title).order_by("id")
                )
                if project_duplicates:
                    created = False
                    if len(project_duplicates) > 1:
                        MiniProject.objects.filter(
                            pk__in=[item.pk for item in project_duplicates[1:]],
                        ).delete()
                else:
                    MiniProject.objects.create(
                        course=course_record,
                        title=title,
                        slug=title.lower().replace(" ", "-"),
                        description=problem,
                        problem_statement=problem,
                        requirements=["Use Python fundamentals", "Keep the program user-readable", "Verify expected output"],
                        technologies=["Python"],
                        instructions="Plan the input, output, and program flow before implementation.",
                        expected_result="A working command-line Python project.",
                        difficulty="BEGINNER",
                        estimated_duration=120,
                        display_order=index,
                        is_published=False,
                    )
                    created = True
                counts["created" if created else "existing"] += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Seed learning content: created={counts['created']}, existing={counts['existing']}"
            )
        )

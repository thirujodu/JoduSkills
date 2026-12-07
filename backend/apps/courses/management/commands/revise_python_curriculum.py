import ast

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.assessments.models import Assessment, AssessmentAttempt, MCQOption, MCQQuestion
from apps.courses.management.commands.seed_learning_content import TOPIC_EXPLANATIONS
from apps.courses.models import (
    CodeExample,
    ContentBlock,
    Course,
    InterviewQuestion,
    PracticeExercise,
    Topic,
)
from apps.courses.python_curriculum import CORRECT_OPTION_POSITIONS, PROJECTS, TOPICS
from apps.projects.models import MiniProject


class Command(BaseCommand):
    help = "Safely preview or apply reviewed revisions to the existing Python course"

    def add_arguments(self, parser):
        modes = parser.add_mutually_exclusive_group(required=True)
        modes.add_argument("--validate-only", action="store_true")
        modes.add_argument("--preview", action="store_true")
        modes.add_argument("--apply", action="store_true")

    def handle(self, *args, **options):
        self.validate_authored_data()
        if options["apply"]:
            with transaction.atomic():
                course = Course.objects.select_for_update().filter(slug="python-programming").first()
                plan = self.build_plan(course, lock=True)
                self.apply_plan(plan)
        else:
            course = Course.objects.filter(slug="python-programming").first()
            plan = self.build_plan(course, lock=False)

        self.report(plan)
        if options["validate_only"] and plan["conflicts"]:
            raise CommandError("Validation found legacy conflicts; no changes were made.")
        if options["preview"]:
            self.stdout.write("Preview only; no database changes were made.")
        elif options["validate_only"]:
            self.stdout.write(self.style.SUCCESS("Legacy baseline and authored data validation passed."))
        else:
            self.stdout.write(self.style.SUCCESS(
                "Revision applied to eligible records; course and resources remain unpublished."
            ))

    @staticmethod
    def validate_authored_data():
        if set(TOPICS) != {
            "welcome-to-python", "first-python-program", "variables-and-values",
            "working-with-strings", "numbers-and-operators", "decisions-with-if",
            "loops", "functions", "collections",
        }:
            raise CommandError("Authored curriculum does not match the reviewed nine-topic scope.")
        for slug, topic in TOPICS.items():
            if not all(topic.get(field) for field in (
                "introduction", "objectives", "syntax", "real_world",
                "common_mistake", "note", "summary",
            )):
                raise CommandError(f"{slug}: lesson fields are incomplete.")
            if len(topic["objectives"]) < 3 or len(topic["examples"]) != 3:
                raise CommandError(f"{slug}: expected at least three objectives and exactly three examples.")
            for title, source, output, explanation in topic["examples"]:
                if not title or not output.strip() or len(explanation.strip()) < 20:
                    raise CommandError(f"{slug}: an authored example is incomplete.")
                ast.parse(source)
            if len(topic["interviews"]) != 15 or len({q.strip().casefold() for q, _, _ in topic["interviews"]}) != 15:
                raise CommandError(f"{slug}: expected fifteen distinct interview items.")
            if any(len(question) < 12 or len(answer) < 2 or len(detail) < 20 for question, answer, detail in topic["interviews"]):
                raise CommandError(f"{slug}: an interview question or answer is too brief.")
            if len(topic["exercises"]) != 3:
                raise CommandError(f"{slug}: expected three practice exercises.")
            for _, problem, requirements, expected_output, source in topic["exercises"]:
                if len(problem) < 40 or len(requirements) < 2 or not expected_output.strip():
                    raise CommandError(f"{slug}: an authored exercise is incomplete.")
                ast.parse(source)
            if len(topic["mcqs"]) != 10:
                raise CommandError(f"{slug}: expected ten assessment questions.")
            for question, snippet, correct, distractors, explanation in topic["mcqs"]:
                options = [correct, *distractors]
                if (
                    len(question) < 15 or len(distractors) != 3
                    or len({option.strip() for option in options}) != 4
                    or len(explanation) < 20
                ):
                    raise CommandError(f"{slug}: an assessment question or its four options are invalid.")
        if len(PROJECTS) != 3 or len(CORRECT_OPTION_POSITIONS) != 10 or len(set(CORRECT_OPTION_POSITIONS)) < 3:
            raise CommandError("Authored project or answer-position data is incomplete.")

    def build_plan(self, course, lock):
        if course is None:
            raise CommandError("Course python-programming was not found.")
        if course.status != Course.Status.DRAFT:
            raise CommandError("Refusing to revise a course that is not in DRAFT status.")

        plan = {"updates": [], "creates": [], "already": [], "conflicts": []}
        modules = self.rows(course.modules, lock)
        topics = []
        for module in modules:
            topics.extend(self.rows(module.topics, lock))
        topic_by_slug = {topic.slug: topic for topic in topics}

        if set(topic_by_slug) != set(TOPICS) or len(topics) != len(TOPICS):
            plan["conflicts"].append("Course hierarchy does not match the nine expected topic slugs; hierarchy was not changed.")

        for slug, authored in TOPICS.items():
            topic = topic_by_slug.get(slug)
            if topic is None:
                plan["conflicts"].append(f"{slug}: topic is missing; no hierarchy row was created.")
                continue
            if topic.is_published or topic.module.is_published:
                plan["conflicts"].append(f"{slug}: published topic/module is protected from revision.")
                continue
            self.plan_topic(plan, topic, authored, lock)

        self.plan_projects(plan, course, lock)
        return plan

    @staticmethod
    def rows(manager, lock):
        query = manager.all().order_by("display_order", "id")
        if lock:
            query = query.select_for_update()
        return list(query)

    @staticmethod
    def different_fields(instance, values):
        differences = []
        for field, expected in values.items():
            actual = getattr(instance, field)
            if field in {"image", "file", "starter_file"}:
                actual = bool(actual)
            if actual != expected:
                differences.append(field)
        return differences

    @classmethod
    def matches(cls, instance, values):
        return not cls.different_fields(instance, values)

    def plan_row(self, plan, instance, label, baseline, desired, update_values=None):
        if self.matches(instance, desired):
            plan["already"].append(label)
        elif self.matches(instance, baseline):
            plan["updates"].append((instance, update_values or desired, label))
        else:
            changed = sorted(set(self.different_fields(instance, baseline)) | set(self.different_fields(instance, desired)))
            plan["conflicts"].append(
                f"{label}: fields differ from baseline/revision ({', '.join(changed)}); skipped."
            )

    def plan_topic(self, plan, topic, authored, lock):
        topic_values = {
            "introduction": authored["introduction"],
            "learning_objectives": "\n".join(authored["objectives"]),
        }
        for field, desired in topic_values.items():
            current = getattr(topic, field)
            label = f"{topic.slug}: {field}"
            if current == desired:
                plan["already"].append(label)
            elif current == "":
                plan["updates"].append((topic, {field: desired}, label))
            else:
                plan["conflicts"].append(f"{topic.slug}: administrator-edited {field} was preserved.")

        self.plan_blocks(plan, topic, authored, lock)
        self.plan_examples(plan, topic, authored, lock)
        self.plan_interviews(plan, topic, authored, lock)
        self.plan_exercises(plan, topic, authored, lock)
        self.plan_assessment(plan, topic, authored, lock)

    def plan_blocks(self, plan, topic, authored, lock):
        explanation, code, output, summary = TOPIC_EXPLANATIONS[topic.slug]
        objectives = authored["objectives"]
        rows = self.rows(topic.content_blocks, lock)
        block_values = [
            ("Learning objectives", 1, {
                "block_type": "NUMBERED_LIST", "body": "", "structured_data": {"items": objectives},
                "source_code": "", "expected_output": "", "programming_language": "Python",
                "is_published": False, "created_by_id": topic.module.course.created_by_id,
                "image": False, "image_alt_text": "",
            }, {
                "block_type": "HEADING", "body": topic.title, "structured_data": {},
                "source_code": "", "expected_output": "", "programming_language": "Python",
                "is_published": False, "created_by_id": topic.module.course.created_by_id,
                "image": False, "image_alt_text": "",
            }),
            ("Introduction", 2, {
                "block_type": "PARAGRAPH", "body": authored["introduction"], "structured_data": {},
                "source_code": "", "expected_output": "", "programming_language": "Python",
                "is_published": False, "created_by_id": topic.module.course.created_by_id,
                "image": False, "image_alt_text": "",
            }, {
                "block_type": "PARAGRAPH", "body": explanation, "structured_data": {},
                "source_code": "", "expected_output": "", "programming_language": "Python",
                "is_published": False, "created_by_id": topic.module.course.created_by_id,
                "image": False, "image_alt_text": "",
            }),
            ("Syntax", 3, {
                "block_type": "SYNTAX", "body": authored["syntax"], "structured_data": {},
                "source_code": "", "expected_output": "", "programming_language": "Python",
                "is_published": False, "created_by_id": topic.module.course.created_by_id,
                "image": False, "image_alt_text": "",
            }, {
                "block_type": "SYNTAX", "body": code, "structured_data": {},
                "source_code": "", "expected_output": "", "programming_language": "Python",
                "is_published": False, "created_by_id": topic.module.course.created_by_id,
                "image": False, "image_alt_text": "",
            }),
            ("Practical example", 4, {
                "block_type": "CODE", "body": authored["examples"][0][3],
                "source_code": authored["examples"][0][1],
                "expected_output": authored["examples"][0][2], "structured_data": {},
                "programming_language": "Python", "is_published": False,
                "created_by_id": topic.module.course.created_by_id, "image": False, "image_alt_text": "",
            }, {
                "block_type": "CODE", "body": code, "source_code": code, "expected_output": output,
                "structured_data": {}, "programming_language": "Python", "is_published": False,
                "created_by_id": topic.module.course.created_by_id, "image": False, "image_alt_text": "",
            }),
            ("Expected output", 5, {
                "block_type": "OUTPUT", "body": "", "source_code": "",
                "expected_output": authored["examples"][0][2], "structured_data": {},
                "programming_language": "Python", "is_published": False,
                "created_by_id": topic.module.course.created_by_id, "image": False, "image_alt_text": "",
            }, {
                "block_type": "OUTPUT", "body": output, "source_code": "", "expected_output": output,
                "structured_data": {}, "programming_language": "Python", "is_published": False,
                "created_by_id": topic.module.course.created_by_id, "image": False, "image_alt_text": "",
            }),
            ("Real-world application", 6, {
                "block_type": "REAL_WORLD_EXAMPLE", "body": authored["real_world"],
                "source_code": "", "expected_output": "", "structured_data": {},
                "programming_language": "Python", "is_published": False,
                "created_by_id": topic.module.course.created_by_id, "image": False, "image_alt_text": "",
            }, {
                "block_type": "REAL_WORLD_EXAMPLE", "body": "Use this concept in a small application or automation.",
                "source_code": "", "expected_output": "", "structured_data": {},
                "programming_language": "Python", "is_published": False,
                "created_by_id": topic.module.course.created_by_id, "image": False, "image_alt_text": "",
            }),
            ("Common mistake", 7, {
                "block_type": "COMMON_MISTAKE", "body": authored["common_mistake"],
                "source_code": "", "expected_output": "", "structured_data": {},
                "programming_language": "Python", "is_published": False,
                "created_by_id": topic.module.course.created_by_id, "image": False, "image_alt_text": "",
            }, {
                "block_type": "COMMON_MISTAKE",
                "body": "Check syntax, indentation, variable names, and quote matching.",
                "source_code": "", "expected_output": "", "structured_data": {},
                "programming_language": "Python", "is_published": False,
                "created_by_id": topic.module.course.created_by_id, "image": False, "image_alt_text": "",
            }),
            ("Important note", 8, {
                "block_type": "NOTE", "body": authored["note"], "source_code": "",
                "expected_output": "", "structured_data": {}, "programming_language": "Python",
                "is_published": False, "created_by_id": topic.module.course.created_by_id,
                "image": False, "image_alt_text": "",
            }, {
                "block_type": "NOTE",
                "body": "Read the example from top to bottom and verify every result.",
                "source_code": "", "expected_output": "", "structured_data": {},
                "programming_language": "Python", "is_published": False,
                "created_by_id": topic.module.course.created_by_id, "image": False, "image_alt_text": "",
            }),
            ("Summary", 9, {
                "block_type": "SUMMARY", "body": authored["summary"], "source_code": "",
                "expected_output": "", "structured_data": {}, "programming_language": "Python",
                "is_published": False, "created_by_id": topic.module.course.created_by_id,
                "image": False, "image_alt_text": "",
            }, {
                "block_type": "SUMMARY", "body": summary, "source_code": "",
                "expected_output": "", "structured_data": {}, "programming_language": "Python",
                "is_published": False, "created_by_id": topic.module.course.created_by_id,
                "image": False, "image_alt_text": "",
            }),
        ]
        for heading, order, desired, baseline in block_values:
            matches = [row for row in rows if row.heading == heading and row.display_order == order]
            label = f"{topic.slug}: content block {heading}"
            if len(matches) != 1:
                plan["conflicts"].append(f"{label}: missing or duplicate identity; skipped.")
                continue
            row = matches[0]
            baseline.update({"heading": heading, "display_order": order, "topic_id": topic.id})
            desired.update({"heading": heading, "display_order": order, "topic_id": topic.id})
            self.plan_row(
                plan, row, label, baseline, desired,
                {key: value for key, value in desired.items() if key not in {"image", "topic_id"}},
            )

        for index, example in enumerate(authored["examples"][1:], start=2):
            title = f"Worked example {index}: {example[0]}"
            order = 8 + index
            desired = {
                "block_type": "CODE", "heading": title, "body": example[3],
                "source_code": example[1], "expected_output": example[2],
                "programming_language": "Python", "structured_data": {},
                "display_order": order, "is_published": False,
                "created_by_id": topic.module.course.created_by_id, "topic_id": topic.id,
            }
            matches = [row for row in rows if row.heading == title and row.display_order == order]
            if len(matches) > 1:
                plan["conflicts"].append(f"{topic.slug}: duplicate {title}; skipped.")
            elif matches:
                self.plan_row(plan, matches[0], f"{topic.slug}: {title}", desired, desired)
            else:
                plan["creates"].append((ContentBlock, {
                    "topic": topic, "block_type": "CODE", "heading": title,
                    "body": example[3], "source_code": example[1],
                    "expected_output": example[2], "programming_language": "Python",
                    "display_order": order, "is_published": False,
                    "created_by": topic.module.course.created_by,
                }, f"{topic.slug}: {title}"))

    def plan_examples(self, plan, topic, authored, lock):
        rows = self.rows(topic.code_examples, lock)
        for index, example in enumerate(authored["examples"], start=1):
            title, source, output, explanation = example
            description = f"Worked Python example: {title.lower()}."
            desired = {
                "title": f"{topic.title}: practical example" if index == 1 else f"{topic.title}: {title}",
                "description": description, "programming_language": "Python",
                "source_code": source, "expected_output": output, "explanation": explanation,
                "sample_input": "", "difficulty": "BEGINNER", "display_order": index,
                "is_published": False, "topic_id": topic.id,
            }
            if index == 1:
                desired["title"] = f"{topic.title}: practical example"
                baseline_source = TOPIC_EXPLANATIONS[topic.slug][1]
                baseline_output = TOPIC_EXPLANATIONS[topic.slug][2]
                baseline_summary = TOPIC_EXPLANATIONS[topic.slug][3]
                baseline = {
                    **desired,
                    "description": f"Hands-on example for {topic.title}.",
                    "source_code": baseline_source, "expected_output": baseline_output,
                    "explanation": baseline_summary,
                }
            else:
                baseline = desired
            matches = [row for row in rows if row.display_order == index]
            label = f"{topic.slug}: code example {index}"
            if len(matches) > 1:
                plan["conflicts"].append(f"{label}: duplicate display order; skipped.")
            elif matches:
                if index == 1:
                    self.plan_row(plan, matches[0], label, baseline, desired)
                else:
                    self.plan_row(plan, matches[0], label, desired, desired)
            else:
                if index == 1:
                    plan["conflicts"].append(f"{label}: legacy example is missing; skipped.")
                else:
                    values = {key: value for key, value in desired.items() if key != "topic_id"}
                    values["topic"] = topic
                    plan["creates"].append((CodeExample, values, label))

    def plan_interviews(self, plan, topic, authored, lock):
        rows = self.rows(topic.interview_questions, lock)
        explanation, code, output, summary = TOPIC_EXPLANATIONS[topic.slug]
        type_names = ("CONCEPTUAL", "PRACTICAL", "CODING", "OUTPUT_BASED", "DEBUGGING")
        for number, (question, answer, detail) in enumerate(authored["interviews"], start=1):
            desired = {
                "question": question, "short_answer": answer, "detailed_answer": detail,
                "difficulty": "BEGINNER" if number <= 5 else "INTERMEDIATE" if number <= 12 else "ADVANCED",
                "question_type": type_names[number % len(type_names)],
                "programming_language": "Python",
                "code_example": authored["examples"][number % 3][1] if number % 3 == 0 else "",
                "expected_output": authored["examples"][number % 3][2] if number % 3 == 0 else "",
                "explanation": answer, "tags": ["python", topic.slug],
                "is_important": number <= 5, "display_order": number,
                "is_published": False, "created_by_id": topic.module.course.created_by_id,
                "topic_id": topic.id,
            }
            baseline_question = f"{topic.title}: interview concept {number}"
            baseline = {
                **desired, "question": baseline_question,
                "short_answer": f"Explain concept {number} clearly and relate it to {topic.title}.",
                "detailed_answer": f"In {topic.title}, concept {number} should be understood through the topic's syntax and verified example.",
                "difficulty": "BEGINNER" if number <= 5 else "INTERMEDIATE" if number <= 12 else "ADVANCED",
                "question_type": type_names[number % len(type_names)],
                "code_example": code if number % 3 == 0 else "",
                "expected_output": output if number % 3 == 0 else "",
                "explanation": summary, "tags": ["python", topic.slug],
            }
            matches = [row for row in rows if row.display_order == number]
            label = f"{topic.slug}: interview {number}"
            if len(matches) != 1:
                plan["conflicts"].append(f"{label}: missing or duplicate display order; skipped.")
            else:
                self.plan_row(plan, matches[0], label, baseline, desired)

    def plan_exercises(self, plan, topic, authored, lock):
        rows = self.rows(topic.practice_exercises, lock)
        explanation, code, output, summary = TOPIC_EXPLANATIONS[topic.slug]
        for number, exercise in enumerate(authored["exercises"], start=1):
            title, problem, requirements, expected_output, solution = exercise
            desired = {
                "title": f"{topic.title}: {title}", "problem_statement": problem,
                "requirements": requirements, "difficulty": "BEGINNER",
                "programming_language": "Python", "sample_input": "",
                "expected_output": expected_output,
                "hints": ["Trace one small input by hand.", "Run the solution and compare each output line."],
                "solution_code": solution,
                "solution_explanation": f"The solution meets the requirements by using the topic's core idea and producing the stated output.",
                "display_order": number, "is_published": False, "topic_id": topic.id,
            }
            baseline = {
                **desired,
                "title": f"{topic.title}: practice {number}",
                "problem_statement": f"Build a small verified Python example that demonstrates {topic.title.lower()}.",
                "requirements": [f"Use {topic.title.lower()} correctly", "Print a clear result", "Compare the result with the expected output"],
                "sample_input": "No input" if number == 1 else "Learner input",
                "expected_output": output,
                "hints": ["Start with the smallest working example", "Run the code after every change"],
                "solution_code": code, "solution_explanation": summary,
            }
            matches = [row for row in rows if row.display_order == number]
            label = f"{topic.slug}: practice exercise {number}"
            if len(matches) != 1:
                plan["conflicts"].append(f"{label}: missing or duplicate display order; skipped.")
            else:
                self.plan_row(plan, matches[0], label, baseline, desired)

    def plan_assessment(self, plan, topic, authored, lock):
        assessments = self.rows(topic.assessments, lock)
        matches = [item for item in assessments if item.display_order == 1]
        if len(matches) != 1:
            plan["conflicts"].append(f"{topic.slug}: required assessment is missing or ambiguous; skipped.")
            return
        assessment = matches[0]
        if AssessmentAttempt.objects.filter(assessment=assessment).exists():
            plan["conflicts"].append(f"{topic.slug}: assessment has learner attempts; assessment and question history was preserved.")
            return

        old_description = f"Mandatory checkpoint for {topic.title}."
        desired = {
            "title": f"{topic.title}: knowledge check",
            "description": f"Check understanding of {topic.title} with ten topic-specific questions. Read each question carefully; options are presented in a randomized order.",
            "passing_percentage": 80, "time_limit_minutes": 20, "max_attempts": None,
            "is_required": True, "shuffle_questions": True, "shuffle_options": True,
            "display_order": 1, "is_published": False, "topic_id": topic.id,
        }
        baseline = {**desired, "description": old_description, "shuffle_questions": False, "shuffle_options": False}
        self.plan_row(plan, assessment, f"{topic.slug}: assessment", baseline, desired)

        questions = self.rows(assessment.questions, lock)
        expected = authored["mcqs"]
        if len(expected) != 10:
            plan["conflicts"].append(f"{topic.slug}: authored assessment does not contain ten questions.")
            return
        explanation, code, output, summary = TOPIC_EXPLANATIONS[topic.slug]
        for number, item in enumerate(expected, start=1):
            question_text, snippet, correct, distractors, rationale = item
            correct_position = CORRECT_OPTION_POSITIONS[(number - 1) % len(CORRECT_OPTION_POSITIONS)]
            option_texts = list(distractors)
            option_texts.insert(correct_position, correct)
            question_desired = {
                "question_text": question_text, "question_type": "SINGLE_CORRECT",
                "difficulty": "BEGINNER" if number <= 6 else "INTERMEDIATE",
                "programming_language": "Python", "code_snippet": snippet,
                "explanation": rationale, "marks": 1, "display_order": number,
                "is_active": True, "assessment_id": assessment.id,
            }
            question_baseline = {
                **question_desired,
                "question_text": f"{topic.title}: which result or statement is correct for question {number}?",
                "code_snippet": code if number % 4 == 0 else "",
                "explanation": summary,
            }
            q_matches = [row for row in questions if row.display_order == number]
            label = f"{topic.slug}: assessment question {number}"
            if len(q_matches) != 1:
                plan["conflicts"].append(f"{label}: missing or duplicate display order; skipped.")
                continue
            question = q_matches[0]
            options = self.rows(question.options, lock)
            old_options = [
                (output if index == 1 else f"An incorrect result for option {index}", index == 1, index)
                for index in range(1, 5)
            ]
            option_baseline_ok = [
                (option.option_text, option.is_correct, option.display_order)
                for option in options
            ] == old_options
            desired_options = [
                (text, index == correct_position + 1, index)
                for index, text in enumerate(option_texts, start=1)
            ]
            option_desired_ok = [
                (option.option_text, option.is_correct, option.display_order)
                for option in options
            ] == desired_options
            question_baseline_ok = self.matches(question, question_baseline)
            question_desired_ok = self.matches(question, question_desired)
            if len(options) != 4:
                plan["conflicts"].append(f"{label}: expected four options; skipped.")
            elif question_desired_ok and option_desired_ok:
                plan["already"].append(label)
            elif question_baseline_ok and option_baseline_ok:
                plan["updates"].append((question, {
                    key: value for key, value in question_desired.items()
                    if key not in {"assessment_id"}
                }, label))
                for option, (text, is_correct, order) in zip(options, desired_options):
                    plan["updates"].append((option, {
                        "option_text": text, "is_correct": is_correct, "display_order": order,
                    }, f"{label}: option {order}"))
            else:
                plan["conflicts"].append(f"{label}: question or options differ from baseline/revision; skipped.")

    def plan_projects(self, plan, course, lock):
        rows = self.rows(course.mini_projects, lock)
        old = [
            ("Study Goal Tracker", "Track and report a learner's weekly study goals."),
            ("Python Lesson Quiz", "Build a small quiz that scores a learner's answers."),
            ("Personal Learning Dashboard", "Summarize completed topics and recommended practice."),
        ]
        for index, project in enumerate(PROJECTS, start=1):
            matches = [row for row in rows if row.title == project["title"]]
            label = f"course project {project['title']}"
            if len(matches) != 1:
                plan["conflicts"].append(f"{label}: missing or duplicate record; skipped.")
                continue
            row = matches[0]
            desired = {
                **project, "problem_statement": project["problem_statement"],
                "slug": project["title"].lower().replace(" ", "-"),
                "display_order": index, "is_published": False,
                "course_id": course.id, "topic_id": None, "starter_file": False,
            }
            _, previous_description = old[index - 1]
            baseline = {
                **desired, "description": previous_description,
                "problem_statement": previous_description,
                "requirements": ["Use Python fundamentals", "Keep the program user-readable", "Verify expected output"],
                "technologies": ["Python"],
                "instructions": "Plan the input, output, and program flow before implementation.",
                "expected_result": "A working command-line Python project.",
                "estimated_duration": 120,
            }
            update_values = {
                key: value for key, value in desired.items()
                if key not in {"course_id", "topic_id", "starter_file", "slug", "is_published"}
            }
            self.plan_row(plan, row, label, baseline, desired, update_values)

    @staticmethod
    def apply_plan(plan):
        for instance, values, label in plan["updates"]:
            for field, value in values.items():
                setattr(instance, field, value)
            instance.save(update_fields=[*values.keys(), "updated_at"])
        for model, values, label in plan["creates"]:
            model.objects.create(**values)

    def report(self, plan):
        self.stdout.write(
            f"Planned updates: {len(plan['updates'])}; new records: {len(plan['creates'])}; "
            f"already revised: {len(plan['already'])}; conflicts/skips: {len(plan['conflicts'])}"
        )
        for conflict in plan["conflicts"]:
            self.stderr.write(self.style.WARNING(f"- {conflict}"))

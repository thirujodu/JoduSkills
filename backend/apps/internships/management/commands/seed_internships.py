from django.core.management.base import BaseCommand, CommandError
from django.core.exceptions import ValidationError
from django.db import transaction

from apps.courses.models import Course
from apps.internships.models import (
    InternshipAssignment,
    InternshipModule,
    InternshipPlan,
    InternshipProgram,
    InternshipProject,
)


ONE_MONTH_WEEKS = [
    {
        "title": "Project setup, Python fluency, and Git",
        "objectives": "Set up an isolated Python environment; use functions, collections, and exceptions; make small version-controlled changes.",
        "lesson": "Start with a repository, virtual environment, and repeatable run instructions. Practice turning a vague requirement into small functions, choosing lists and dictionaries for explicit data, and handling invalid input with useful exceptions. Add a README and use Git commits to make each change reviewable.",
        "deliverable": "A documented command-line utility in a Git repository, with setup steps and a short design note.",
        "assignment_title": "Build a resilient expense-summary CLI",
        "assignment_instructions": "Create a command-line tool that accepts expense records, validates amounts and dates, groups totals by category, and prints a readable summary. Separate parsing, validation, and aggregation into functions; include clear errors for malformed input.",
        "assignment_requirements": ["Use functions with focused responsibilities", "Reject invalid amounts and dates without crashing", "Include at least five test cases", "Document setup and example usage"],
        "criteria": ["Correct totals and category grouping", "Input validation and helpful errors", "Readable function and module design", "Useful tests and run instructions"],
    },
    {
        "title": "Data modeling, files, and automated tests",
        "objectives": "Model records with dataclasses; read and write structured files safely; test normal, boundary, and invalid cases.",
        "lesson": "Represent related values with a small dataclass instead of loosely coordinated dictionaries. Parse JSON and CSV at the boundary, validate data before it enters the domain layer, and keep file operations separate from business rules. Use unittest or pytest-style test cases to lock down behavior before extending the tool.",
        "deliverable": "A file-backed application with a documented data format and an automated test suite.",
        "assignment_title": "Create a validated reading-log importer",
        "assignment_instructions": "Build an importer for a CSV reading log. Normalize titles and dates, reject incomplete rows with row-specific messages, calculate monthly reading totals, and export a cleaned JSON file without changing the source.",
        "assignment_requirements": ["Define and document the expected CSV columns", "Report invalid row numbers and reasons", "Preserve the original input file", "Test empty files, malformed rows, and valid imports"],
        "criteria": ["Robust parsing and domain validation", "No source-file mutation", "Accurate monthly summaries", "Coverage of boundary and error behavior"],
    },
    {
        "title": "HTTP APIs, persistence, and application boundaries",
        "objectives": "Design resource-oriented HTTP endpoints; use a persistence layer; validate requests and return consistent status codes.",
        "lesson": "Separate transport, domain, and persistence responsibilities. Define resource URLs and request schemas, return appropriate HTTP status codes, and avoid exposing internal exceptions. Keep configuration outside source code and make development data setup reproducible. Add tests around both successful requests and invalid inputs.",
        "deliverable": "A small JSON API with a persistence adapter, request validation, and API-level tests.",
        "assignment_title": "Implement a book-lending JSON API",
        "assignment_instructions": "Create endpoints to list, add, and retrieve lending records. Validate required fields and dates, persist records through a small repository layer, and return predictable JSON errors for invalid input or missing records.",
        "assignment_requirements": ["Provide list, create, and detail operations", "Validate dates and required fields", "Keep persistence separate from request handling", "Test success, validation failure, and missing-record responses"],
        "criteria": ["Consistent resource and response design", "Correct validation and HTTP behavior", "Clear separation of concerns", "Reliable API tests"],
    },
    {
        "title": "Integration, code review, and delivery",
        "objectives": "Integrate modules into a usable application; run quality checks; prepare a clear handoff and demo.",
        "lesson": "Review the full user journey rather than isolated functions. Remove duplicated logic, check error paths, run the complete test suite, and verify setup from a clean environment. A useful delivery includes a concise architecture explanation, known limitations, and a demonstration based on realistic sample data.",
        "deliverable": "A tagged, tested release candidate with a short walkthrough and known-limitations list.",
        "assignment_title": "Prepare a maintainable release candidate",
        "assignment_instructions": "Choose one earlier utility or API and prepare it for handoff. Improve one genuine usability issue, add a regression test, run all checks, and write a short demo script that shows the feature and one handled error.",
        "assignment_requirements": ["Make one traceable improvement based on a user workflow", "Add a regression test for the improvement", "Run and report all relevant checks", "Include setup, demo, and known limitations"],
        "criteria": ["User-centered improvement", "Regression protection", "Verified quality checks", "Honest and complete handoff"],
    },
]


THREE_MONTH_WEEKS = [
    *ONE_MONTH_WEEKS[:3],
    {
        "title": "Relational data and schema evolution",
        "objectives": "Design relational entities and constraints; use migrations safely; prevent invalid states at persistence boundaries.",
        "lesson": "Translate domain rules into entities, relationships, and database constraints. Keep schema changes versioned and reversible where practical. Use transactions for multi-step writes and test that concurrent or repeated requests cannot create duplicate business records.",
        "deliverable": "A migrated relational schema with documented invariants and integration tests.",
        "assignment_title": "Model a clinic appointment register",
        "assignment_instructions": "Design a relational model for patients, clinicians, and appointments. Enforce valid appointment states and prevent duplicate clinician bookings for the same time slot; add migrations and tests for the constraints.",
        "assignment_requirements": ["Use explicit foreign keys and useful uniqueness constraints", "Document state transitions", "Use transactions for booking", "Test duplicate and invalid bookings"],
        "criteria": ["Sound entity and relationship design", "Database-enforced invariants", "Safe transactional behavior", "Migration and integration test quality"],
    },
    {
        "title": "Authentication and authorization boundaries",
        "objectives": "Distinguish authentication from authorization; enforce ownership in queries; test access-control failures.",
        "lesson": "A valid identity does not imply access to every object. Scope queries to the authenticated owner or assigned role, deny access by default, and avoid relying on hidden UI controls. Test anonymous access, wrong-role access, and cross-user object identifiers.",
        "deliverable": "A role-aware API with ownership checks and explicit permission tests.",
        "assignment_title": "Secure a personal habit-tracking API",
        "assignment_instructions": "Add authentication and owner-scoped operations to a habit API. Ensure users can only list, modify, or remove their own habits, and test attempts to access another user's identifiers.",
        "assignment_requirements": ["Scope all object operations to the authenticated user", "Return consistent denied/not-found behavior", "Test two independent user accounts", "Avoid returning secrets in API responses"],
        "criteria": ["No cross-owner access", "Correct role and authentication checks", "Safe response data", "Tests for denied and allowed flows"],
    },
    {
        "title": "Background work, observability, and reliability",
        "objectives": "Design idempotent background tasks; record actionable operational events; handle retries without duplicate effects.",
        "lesson": "Move slow, retryable work out of request handling when appropriate. Make task inputs explicit, use idempotency keys or unique records, and distinguish transient from permanent failures. Logs should support diagnosis while excluding credentials and private user data.",
        "deliverable": "A repeat-safe task workflow with structured operational events and retry tests.",
        "assignment_title": "Build an idempotent report-generation task",
        "assignment_instructions": "Implement a report request that can be processed asynchronously or simulated by a task runner. Repeated delivery of the same request must not create duplicate reports; track processing state and make failures visible without exposing private report data.",
        "assignment_requirements": ["Define request and task states", "Make repeated processing safe", "Separate transient and permanent failure handling", "Test duplicate delivery and retry behavior"],
        "criteria": ["Idempotency and state consistency", "Actionable failure reporting", "Privacy-aware observability", "Reliability tests"],
    },
    {
        "title": "API contracts and integration testing",
        "objectives": "Specify stable request and response contracts; test boundary behavior; avoid breaking existing clients.",
        "lesson": "Treat API schemas as contracts. Validate types and limits at the boundary, return errors with stable shapes, and use integration tests to exercise authentication, persistence, and permissions together. Review schema changes for compatibility before changing client behavior.",
        "deliverable": "A versioned API contract with representative integration tests and an upgrade note.",
        "assignment_title": "Add a versioned inventory endpoint",
        "assignment_instructions": "Extend an inventory API with filtering and pagination while preserving current clients. Define allowed query parameters, bounded page sizes, stable response fields, and tests for invalid filters and empty results.",
        "assignment_requirements": ["Keep current response fields compatible", "Validate and bound pagination inputs", "Document filter behavior", "Test valid and invalid contract cases"],
        "criteria": ["Backward-compatible contract", "Safe bounded query behavior", "Clear API documentation", "Integration-test coverage"],
    },
    {
        "title": "Performance profiling and query efficiency",
        "objectives": "Measure before optimizing; identify redundant database work; verify performance improvements with repeatable checks.",
        "lesson": "Use profiling and query inspection to locate the actual bottleneck before changing code. Fetch related records deliberately, paginate large results, and avoid hidden per-row database queries. Preserve correctness by comparing output and authorization behavior before and after the optimization.",
        "deliverable": "A measured optimization with a baseline, revised approach, and correctness tests.",
        "assignment_title": "Optimize a paginated activity feed",
        "assignment_instructions": "Profile a feed endpoint that includes related account and event data. Reduce unnecessary database queries and ensure results remain correctly ordered and limited to the authorized user.",
        "assignment_requirements": ["Record baseline query or timing evidence", "Use pagination and appropriate related loading", "Retain owner scoping and ordering", "Add regression tests for result equivalence"],
        "criteria": ["Evidence-based bottleneck identification", "Measurable query reduction", "Unchanged access control and ordering", "Repeatable correctness verification"],
    },
    {
        "title": "Secure configuration and dependency hygiene",
        "objectives": "Keep secrets out of source; validate configuration; review dependencies and input handling.",
        "lesson": "Load secrets from protected environment configuration and fail clearly when required values are missing. Review dependency versions and permissions, constrain file and URL inputs, and ensure user-provided data is never executed as code. Include safe development defaults without disguising production misconfiguration.",
        "deliverable": "A configuration checklist and tested security-oriented input boundaries.",
        "assignment_title": "Harden a document-submission endpoint",
        "assignment_instructions": "Review a document upload flow. Add explicit file size and extension checks, safe storage naming, configuration validation, and tests for disallowed and oversized files. Treat uploaded files as untrusted data.",
        "assignment_requirements": ["Reject unsupported and oversized uploads", "Never execute uploaded content", "Avoid logging document contents or credentials", "Test invalid and boundary-sized inputs"],
        "criteria": ["Correct file and configuration validation", "No unsafe execution or sensitive logging", "Clear error behavior", "Focused security tests"],
    },
    {
        "title": "Deployment, migrations, and operational readiness",
        "objectives": "Prepare repeatable deployment steps; verify migrations and health checks; document rollback and recovery limits.",
        "lesson": "A deployable service needs explicit settings, static and media handling, health checks, and an understood migration plan. Apply additive schema changes without destructive resets, verify startup in a production-like configuration, and document which failures require operator action.",
        "deliverable": "A deployment runbook with migration, health, backup, and recovery checks.",
        "assignment_title": "Write a safe deployment runbook",
        "assignment_instructions": "Prepare a runbook for a sample Django service. Include pre-deploy checks, additive migration commands, health verification, a rollback decision path, and the limitations of reversing data migrations.",
        "assignment_requirements": ["Use non-destructive migration practices", "Include health and configuration checks", "Describe backup and rollback limits", "Keep commands reproducible and environment-aware"],
        "criteria": ["Operational accuracy", "Data safety and rollback clarity", "Useful verification steps", "Reproducible instructions"],
    },
    {
        "title": "Capstone planning and incremental delivery",
        "objectives": "Break a product brief into deliverable slices; define data and permission invariants; plan tests before implementation.",
        "lesson": "Turn a broad problem into small vertical slices that each provide a verifiable user outcome. Define roles, data ownership, failure states, and dependencies early. Build a plan that starts with the smallest safe end-to-end path and leaves explicitly out-of-scope integrations disabled.",
        "deliverable": "A capstone backlog with a domain sketch, API contract, and acceptance criteria.",
        "assignment_title": "Plan a community equipment-lending service",
        "assignment_instructions": "Create an implementation plan for equipment listings, loan requests, approvals, and returns. Define actors and state transitions, sketch the data model, and write acceptance criteria for a first vertical slice.",
        "assignment_requirements": ["Identify student/member and administrator actions", "Define ownership and state transitions", "Specify first-slice API and data shape", "Include security and test acceptance criteria"],
        "criteria": ["Coherent domain and workflow", "Explicit access boundaries", "Small verifiable first slice", "Testable acceptance criteria"],
    },
    {
        "title": "Capstone implementation, evaluation, and handoff",
        "objectives": "Deliver and verify an end-to-end product slice; fix a measured defect; explain results and operational limits.",
        "lesson": "Implement the planned equipment-lending workflow with persistent listings, requests, and explicit approval transitions. Enforce ownership and role permissions on the server, then test authorized and denied paths with separate users. Run the relevant checks, fix one verified defect, and prepare a concise demo with evidence and known limitations.",
        "deliverable": "A tested capstone release candidate with a reproducible demo and honest handoff notes.",
        "assignment_title": "Implement and defend the equipment-lending capstone",
        "assignment_instructions": "Deliver the first equipment-lending slice: owner-managed listings, member requests, and owner approval or rejection. Persist each transition, prevent cross-user access, run the test suite, fix one verified defect, and prepare a demo showing both a successful workflow and a denied unauthorized request.",
        "assignment_requirements": ["Persist listing and request state", "Enforce owner/member permissions server-side", "Handle invalid transitions explicitly", "Add regression coverage and report actual check results", "Document setup, demo steps, and known limitations"],
        "criteria": ["End-to-end correctness", "Server-authoritative access and state transitions", "Regression-tested defect fix", "Evidence-backed professional handoff"],
    },
]


PROJECTS = {
    "one-month": {
        "slug": "python-task-tracker",
        "title": "Offline-first Python task tracker",
        "problem": "Create a dependable personal task tracker for a learner who needs to capture, prioritize, and review work without relying on a hosted service.",
        "instructions": "Build a Python command-line task tracker with a documented JSON data format. Support task creation, status changes, due dates, filtering, and a summary report. Validate every state transition and preserve existing data if a write fails.",
        "requirements": [
            "Separate domain logic, persistence, and command-line parsing",
            "Support create, list, update, and complete operations",
            "Validate dates, identifiers, and state transitions",
            "Write atomically and retain a backup or recovery strategy",
            "Include automated tests, sample data, and setup documentation",
        ],
        "technologies": ["Python", "JSON", "unittest or pytest", "Git"],
        "criteria": ["Correct task lifecycle and validation", "Reliable persistence behavior", "Maintainable module boundaries", "Test quality and documentation"],
    },
    "three-month": {
        "slug": "python-inventory-service",
        "title": "Inventory and replenishment service",
        "problem": "Design a small inventory service that helps a community workshop track stock, audit changes, and identify items that need replenishment.",
        "instructions": "Deliver a Python API and relational data model for items, stock movements, and low-stock thresholds. Include owner-scoped staff operations, validated adjustments, an audit trail, pagination, and a reproducible deployment runbook. Do not execute uploaded or submitted code.",
        "requirements": [
            "Model items and immutable stock-movement records",
            "Apply stock changes transactionally and reject negative quantities",
            "Enforce authenticated role and ownership boundaries",
            "Provide paginated item history and low-stock reporting",
            "Include migrations, API tests, configuration guidance, and runbook",
        ],
        "technologies": ["Python", "Django REST Framework", "Relational database", "Git"],
        "criteria": ["Domain invariants and transaction safety", "Server-side authorization", "API and migration quality", "Test coverage and operational handoff"],
    },
}


class Command(BaseCommand):
    help = "Create and validate database-backed Python internship plans and curricula"

    def add_arguments(self, parser):
        parser.add_argument("--publish", action="store_true", help="Publish only after curriculum validation succeeds.")

    @transaction.atomic
    def handle(self, *args, **options):
        course = Course.objects.filter(slug="python-programming").first()
        if course is None:
            raise CommandError("Course python-programming was not found; seed the course first.")

        one_month, _ = InternshipPlan.objects.get_or_create(
            slug="one-month",
            defaults={
                "name": "One Month Internship",
                "duration_days": 30,
                "price": "299.00",
                "currency": "INR",
                "description": "A focused 30-day Python internship with four weekly assignments and a practical task-tracker project.",
                "eligibility_requires_course_completion": True,
                "display_order": 1,
            },
        )
        three_months, _ = InternshipPlan.objects.get_or_create(
            slug="three-month",
            defaults={
                "name": "Three Months Internship",
                "duration_days": 90,
                "price": "799.00",
                "currency": "INR",
                "description": "A progressive 90-day Python internship with a twelve-week curriculum and an integrated inventory-service capstone.",
                "eligibility_requires_course_completion": True,
                "display_order": 2,
            },
        )
        program, _ = InternshipProgram.objects.get_or_create(
            slug="python-programming",
            defaults={
                "course": course,
                "title": "Python Programming Internship",
                "description": "Practice Python through progressively scoped software tasks, reviewed submissions, and a practical project.",
                "eligibility_summary": "Complete the published Python Programming course before enrolling.",
            },
        )
        if program.course_id != course.id:
            raise CommandError("The Python internship slug is already linked to a different course.")
        program.plans.add(one_month, three_months)

        self.seed_plan(program, one_month, ONE_MONTH_WEEKS, PROJECTS["one-month"])
        self.seed_plan(program, three_months, THREE_MONTH_WEEKS, PROJECTS["three-month"])
        self.validate_plan(program, one_month, expected_weeks=4)
        self.validate_plan(program, three_months, expected_weeks=12)

        if options["publish"]:
            if not Course.objects.publicly_visible().filter(pk=course.pk).exists():
                raise CommandError("The Python course must be publicly published before publishing internships.")
            for plan in (one_month, three_months):
                plan.is_published = True
                plan.save(update_fields=["is_published", "updated_at"])
                InternshipModule.objects.filter(program=program, plan=plan).update(is_published=True)
                InternshipAssignment.objects.filter(module__program=program, module__plan=plan).update(is_published=True)
                InternshipProject.objects.filter(program=program, plan=plan).update(is_published=True)
            program.status = InternshipProgram.Status.PUBLISHED
            program.full_clean()
            program.save()
            self.stdout.write(self.style.SUCCESS("Validated Python internship curricula and published the program."))
        else:
            self.stdout.write(self.style.SUCCESS("Validated Python internship curricula; content remains unpublished."))
        self.stdout.write(
            f"Plans: {one_month.name} ({one_month.duration_days} days, {one_month.currency} {one_month.price}); "
            f"{three_months.name} ({three_months.duration_days} days, {three_months.currency} {three_months.price})."
        )

    def seed_plan(self, program, plan, weeks, project_data):
        for index, content in enumerate(weeks, start=1):
            module, _ = InternshipModule.objects.get_or_create(
                program=program,
                plan=plan,
                week_number=index,
                defaults={
                    "title": content["title"],
                    "learning_objectives": content["objectives"],
                    "lesson_content": content["lesson"],
                    "deliverables": content["deliverable"],
                    "display_order": index,
                },
            )
            assignment, _ = InternshipAssignment.objects.get_or_create(
                module=module,
                slug=f"week-{index:02d}-practice",
                defaults={
                    "title": content["assignment_title"],
                    "instructions": content["assignment_instructions"],
                    "requirements": content["assignment_requirements"],
                    "evaluation_criteria": content["criteria"],
                    "due_after_days": min(index * 7, plan.duration_days),
                    "display_order": 1,
                },
            )
            for item in (module, assignment):
                try:
                    item.full_clean()
                except ValidationError as error:
                    raise CommandError(f"Invalid seed content for {plan.slug}, week {index}: {error}") from error

        project, _ = InternshipProject.objects.get_or_create(
            program=program,
            plan=plan,
            slug=project_data["slug"],
            defaults={
                "title": project_data["title"],
                "problem_statement": project_data["problem"],
                "instructions": project_data["instructions"],
                "requirements": project_data["requirements"],
                "technologies": project_data["technologies"],
                "evaluation_criteria": project_data["criteria"],
                "due_after_days": plan.duration_days,
                "max_attempts": 5,
            },
        )
        try:
            project.full_clean()
        except ValidationError as error:
            raise CommandError(f"Invalid seed project for {plan.slug}: {error}") from error

    def validate_plan(self, program, plan, expected_weeks):
        modules = list(
            InternshipModule.objects.filter(program=program, plan=plan)
            .prefetch_related("assignments")
            .order_by("week_number")
        )
        if len(modules) != expected_weeks or [module.week_number for module in modules] != list(range(1, expected_weeks + 1)):
            raise CommandError(f"{plan.name} must contain exactly {expected_weeks} sequential weekly modules.")
        assignment_titles = set()
        for module in modules:
            if len(module.lesson_content.strip()) < 160 or not module.learning_objectives.strip():
                raise CommandError(f"{plan.name}, week {module.week_number} needs substantive lesson content and objectives.")
            assignments = list(module.assignments.all())
            if not assignments:
                raise CommandError(f"{plan.name}, week {module.week_number} needs a practical assignment.")
            for assignment in assignments:
                if assignment.title in assignment_titles or len(assignment.instructions.strip()) < 100:
                    raise CommandError(f"{plan.name} contains repeated or incomplete assignment content.")
                assignment_titles.add(assignment.title)
        projects = InternshipProject.objects.filter(program=program, plan=plan)
        if not projects.exists():
            raise CommandError(f"{plan.name} needs a practical project.")
        for project in projects:
            if len(project.problem_statement.strip()) < 80 or len(project.requirements) < 3 or len(project.evaluation_criteria) < 3:
                raise CommandError(f"{plan.name} project needs a detailed brief, requirements, and evaluation criteria.")

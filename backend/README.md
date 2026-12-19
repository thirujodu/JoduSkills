# JoduSkills backend

Django 5.2 and Django REST Framework backend for authentication, course content, enrollment, sequential topic access, assessments, progress, bookmarks, and mini projects. MySQL is configured through environment variables in the local `.env`; keep secrets out of source control and reports.

## Local setup

The project expects Python dependencies from `requirements.txt` and a configured MySQL development database. From `backend` in PowerShell:

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Set `SECRET_KEY`, database connection values, `ALLOWED_HOSTS`, and the approved frontend origins in the private `.env`. The Vite origin for local development is `http://127.0.0.1:5173`.

Admin: `http://127.0.0.1:8000/admin/`  
Health: `http://127.0.0.1:8000/api/v1/health/`  
API docs: `http://127.0.0.1:8000/api/docs/` (development only)

## Tests and migrations

```powershell
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe manage.py test
```

The test runner creates Django's test database. Never run destructive automated tests against `joduskills_db`. The environment's MySQL test user needs privileges to create and drop the dedicated test database.

Latest verified results: Django `check` passed, migration consistency reported no changes, and `manage.py test` passed **64 tests** on the dedicated test database. No migrations were created for the publication workflow fix.

## Learning content and publication

`seed_initial_curriculum` and `seed_learning_content` create local development records; seeded learning records are not automatically published. Content can be edited through Django Admin and consumed through the APIs.

The reviewed Python curriculum is maintained separately from the legacy append-oriented seed command. Its revision command compares existing rows against the exact seed baseline, skips conflicts, preserves IDs and assessment history, and never publishes content:

```powershell
.\.venv\Scripts\python.exe manage.py revise_python_curriculum --validate-only
.\.venv\Scripts\python.exe manage.py revise_python_curriculum --preview
.\.venv\Scripts\python.exe manage.py revise_python_curriculum --apply
```

The current Python revision is applied in the local development database. The course remains a draft; lesson blocks provide protected in-course revision notes, and no downloadable study materials have been added. See `documentation/CONTENT_QUALITY_REPORT.md` for the pre-change audit and verified result.

Run a read-only publication readiness check:

```powershell
.\.venv\Scripts\python.exe manage.py validate_publication python-programming
```

For a draft Python course, the command validates the intended reviewed content independently of its current publication flags and does not change database records. It checks lesson, example/output, interview, exercise, required assessment/options, and project quality; missing optional study materials do not block readiness. Unrelated draft resources remain excluded.

The local Python readiness check passed with 3 modules, 9 topics, 99 lesson blocks, 27 examples, 135 interview questions, 27 exercises, 9 required assessments, 90 MCQs, 360 options, and 3 mini projects. The live database currently reports Python Programming as **DRAFT**. After a human completes the editorial review, publication can be performed explicitly:

```powershell
.\.venv\Scripts\python.exe manage.py validate_publication python-programming --publish
```

`--publish` validates the complete selected set before writing, publishes it transactionally, and performs strict published-hierarchy validation before commit. Any failure rolls back the full publication. This command was not run as part of the current fix.

## API and security

- Authentication issues short-lived access tokens and rotating refresh tokens. Refresh tokens are HttpOnly cookies; refresh is CSRF-protected.
- Public registration creates student-role accounts only.
- Registration, login, CSRF, refresh, and logout use the configured `auth` scoped throttle of 10 requests/minute, alongside the existing general anonymous/user throttles.
- Protected learning APIs enforce enrollment, publication, and sequential topic access.
- Django calculates assessment marks and completion. Client-submitted scores/completion flags are not authoritative.
- Bookmarks, progress, dashboard data, and assessment attempts are scoped to the authenticated student.
- Course/resource, enrollment, assessment, bookmark, and dashboard endpoints are listed in `documentation/API_REFERENCE.md`.

## Current milestone limits

Milestone 2E React/API integration is implemented. Final 2E.1 browser verification remains in progress: the full course journey, Admin-to-frontend workflow, and complete responsive matrix require valid published content. Internship development, payment integration, and certificate generation are deferred.

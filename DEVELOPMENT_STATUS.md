# JoduSkills Development Status

## Current milestone: V1.1 Python Beginner-to-Advanced curriculum (35-module blueprint + infrastructure)

**Status: in progress, local only, not committed, pushed, published, or deployed.** Work is on branch
`feature/v1.1-python-advanced-curriculum`, created from `main` at `47112fb` (production release V1.0.2) after
confirming a clean working tree. This milestone supersedes nothing below; the published `python-programming`
course and the production-readiness status it describes remain accurate and untouched. This replaces the
previous 11-module/25-topic version of this entry with the complete, required 35-module scope.

- Replaced [`PYTHON_CURRICULUM_V1_1_BLUEPRINT.md`](./backend/documentation/PYTHON_CURRICULUM_V1_1_BLUEPRINT.md)
  with the full, required 35-module curriculum (150 planned topics total, matching the requested ≥150-topic,
  ≥2,250-interview-question, ≥1,500-MCQ, ≥450-example, ≥450-exercise targets exactly at the per-topic schema
  level), arranged in a logical prerequisite-based learning order, with an explicit non-destructive mapping
  between the existing 3 published Beginner modules and the new 35-module taxonomy (new modules are created as
  their own unpublished rows that extend, not duplicate, existing content; nothing existing is renamed, merged,
  or reordered).
- Added [`PYTHON_CURRICULUM_V1_1_PROGRESS_MANIFEST.md`](./backend/documentation/PYTHON_CURRICULUM_V1_1_PROGRESS_MANIFEST.md):
  the authoritative, resumable per-module/topic status ledger (Planned/Authored/Code validated/Content
  reviewed/Ready for import/Imported as draft/Ready for publication) and the exact next task, so a future session
  can resume without repeating finished work or claiming unfinished work as done.
- Upgraded `apps/courses/curriculum_expansion.py`'s per-topic schema to add `definition` and `best_practices`
  fields (mapped to the existing `ContentBlock.BlockType.DEFINITION` and `.TIP` block types), covering the
  additional tutorial-content requirements (explicit definition and best-practices sections) beyond the original
  9-field schema. Every topic now yields 13 content blocks (was 11), 3 code examples, 15 interview questions, 3
  practice exercises, and 1 assessment with 10 MCQs/40 options. The engine's safety properties are unchanged:
  additive-only, never touches published rows, protects administrator edits as conflicts, always creates
  unpublished rows, and runs inside one `transaction.atomic()` block with exact, trace-free `validate-only`/
  `preview` modes (same real database operations, then rolled back).
- Restructured the pilot content: the former single `python-error-and-file-handling` module (2 topics) is split
  into two separate modules matching the new taxonomy's numbering — `exception-handling` (#13) and
  `file-handling` (#14) — with no compatibility risk, since neither was ever applied to any persistent database.
- Authored and verified 2 additional new topics in 2 further modules: `python-modules-and-packages` (#12,
  "Creating and Importing Modules") and `python-scope-and-namespaces` (#27, "Local, Global, and Nonlocal Scope").
  **Actual total so far: 4 authored topics across 4 modules, out of the 150-topic/35-module target (2.7%).**
  Every one of the 4 topics' 12 code examples and 12 practice-exercise solutions was executed in an isolated
  local subprocess (`python -I -c`, timeout-bounded) and its output verified to match the stored expected output
  exactly, using only `tempfile`-based local fixtures for file operations — no production service or credential
  was touched.
- Updated `apps/courses/test_curriculum_expansion.py` for the upgraded schema and the 2-module split, and made
  the additive-apply test generic over however many modules/topics are in `NEW_MODULES` (not hardcoded to 2),
  so it automatically covers all 4 current modules and any future ones without further test edits.
- **Test results:** `python manage.py test` — **103 tests passed** (84 pre-existing + 19 curriculum-expansion,
  unchanged in count from the prior milestone entry, now exercising 4 modules instead of 1). `python manage.py
  check` passed. `python manage.py makemigrations --check --dry-run` found no model changes (schema upgrade is
  data-shape only, no new Django model fields). Frontend was not touched, so no frontend lint/build was required.
- **Actual content counts (verified, not estimated):** 4 of 35 modules have any authored content; 4 of 150
  topics (2.7%); 52 content blocks; 12 code examples; 60 interview questions (of 2,250 target); 40 MCQs with 160
  options (of 1,500 MCQ target); 12 practice exercises; 0 of 35 mini projects; 0 of 10 real-world projects; 0
  study materials. None of the 4 authored topics have had a dedicated editorial content-quality review yet (all
  are at "Code validated" status, not "Content reviewed"), and **none have been imported into any real (non-test)
  database** — every verification above used Django's isolated, per-test-run database only.
- **Deliberately not done in this milestone:** authoring the remaining 146 planned topics across 31 modules, the
  35 mini projects, the 10 real-world projects, study materials, any publication of new content, any change to
  the existing Beginner tier, any frontend change (none is needed; new content stays invisible until published),
  and running `expand_python_curriculum --apply` against any real local development database (only Django's
  isolated test database has been used so far). The course is **not** complete; see the progress manifest for
  the exact resume point.
- **Next milestone:** continue authoring in batches per the manifest's resume point (Module 15 "Object-Oriented
  Programming" or Module 11 "Comprehensions" next), updating the manifest and this file with real counts after
  each batch, and running the full test suite each time.

## Current follow-up: Production readiness


**Status: The internship curriculum fix is deployed and verified.** A separate public-registration guard is local only and has not been committed, pushed, or deployed. The current status below supersedes archived Milestone 2E notes later in this file, which were written before the course was published.

### Production deployment record

- Added the Railway Docker deployment, production Django settings, Gunicorn startup, database-aware health check, same-origin React/Django routing, WhiteNoise static serving, private persistent-media configuration, and a release-only migration command. Production payment processing, paid internship enrollment, and certificate issuance default to disabled.
- Added [DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md) with private GitHub setup, Railway/MySQL configuration, reviewed course-content transfer, migration and superuser steps, domain/HTTPS checks, backup/restore, rollback, and future-release guidance.
- The production Python course and internship program are published. The course has 3 modules, 9 topics, 99 lesson blocks, 27 examples, 135 interview questions, 27 exercises, 9 assessments, 90 MCQs, 360 options, and 3 mini projects. No local learner accounts, progress, attempts, or private media were transferred.
- `python manage.py test` — **84 tests passed** on the isolated local test database. `python manage.py check` passed. `python manage.py makemigrations --check --dry-run` found no model changes.
- `python manage.py check --deploy` exited successfully with 46 advisory warnings: 44 existing drf-spectacular schema warnings and two HSTS subdomain/preload advisories that require a confirmed domain policy. A separate production-settings migration check could not verify MySQL connectivity using its dummy hostname; the local-settings migration consistency check passed.
- `collectstatic` copied 191 files and post-processed 176. Django client checks returned 200 for the SPA, course route, logo, fonts, JavaScript, and CSS; media and an unknown API route returned 404.
- `npm.cmd run lint` and `npm.cmd run build` passed. A clean `npm ci` and frontend checks passed in an isolated copy. The final same-origin production build used `/api/v1`; scanning its output found no `localhost:8000` or `127.0.0.1:8000` API references. The initial workspace `npm ci` encountered a Windows file lock, so the existing dependency tree was repaired without stopping the running process.
- Commit `7b894b3` fixed the curriculum request being gated by disabled paid enrollment and a plan-switch request race. A clean production browser load renders four weeks, switches to twelve weeks, and keeps enrollment Coming Soon. Homepage, health, course catalog, and internship APIs returned HTTP 200; anonymous requests to student enrollment, dashboard, topic content, interview, exercise, and assessment endpoints returned HTTP 401.
- Production home, course catalog/detail, internship, and registration pages were checked at 320, 375, 768, 1024, and 1440 CSS pixels with no horizontal overflow. Privacy and terms pages render and disclose that launch/legal details remain unresolved. The production Admin login page is available, but Admin CRUD was not tested.
- A production browser check found the registration form exposed despite unresolved legal/privacy details. A local default-off registration guard now closes both UI and API paths in production while keeping DEBUG/test registration available. The API regression test verifies HTTP 503 and no account creation; a local browser check confirms the Coming Soon notice and no account-creation button. This guard has not been deployed; avoid creating test accounts in production.
- Local smoke checks verified student login, refresh-cookie session restoration, profile retrieval, logout, and refresh-token invalidation. A synthetic administrator also authenticated into `/admin/`; both smoke-test accounts were created only in local transactions and rolled back. No production authentication writes were attempted.
- The production frontend build passed with `VITE_ENABLE_PUBLIC_REGISTRATION=false`. Dockerfile wiring was reviewed, but a full image build was not run because Docker CLI is unavailable in this workspace.
- Git is on `main` at `7b894b3` and tracks `origin/main`. The earlier first-commit secret-scan notes describe that release only; review current changes before committing or pushing.
- The site is live on Railway. Public registration must wait for the missing business identity, address, applicable privacy rules, retention/deletion process, hosting/data-location details, age policy, and legal review listed in the deployment guide.
- Railway's pre-deploy migration command and production MySQL settings are configured, and the health endpoint is healthy; the applied production migration state, actual media-volume attachment, backup schedule, and restore readiness were not inspected in Railway. No production writes or database changes were made.

### Current verification and remaining steps

- Review the local public-registration guard before committing or pushing. It has not been deployed.
- The full authenticated learner journey was not run against production. The backend suite covers registration/login, enrollment, assessment pass/fail and sequential unlocking, bookmarks, and student scoping, but staging browser verification is still needed for session restoration, tutorials, protected downloads, and end-to-end progress.
- Verify Django Admin CRUD, production migrations, the Railway media volume, and database/media backup restoration in a secured staging environment. Do not write test records to production.
- Keep live payments, paid internship enrollment, and official certificate issuance disabled.

## Previously completed product work

### Splash screen enhancement

- Refined the six-second splash into a restrained luxury-tech treatment: midnight background, soft blue-violet ambient light, thin metallic rings, glass-like logo/title sweeps, six subdued converging particles, silver typography, and a delicate underline. It retains the logo, sequential title, and exact tagline without extra scenes or dependencies.
- The normal intro lasts 6 seconds: logo entrance from 0–1.5s, letter animation from 1.5–3.5s, tagline/underline reveal from 3.5–4.8s, final brand pulse from 4.8–5.5s, and 500ms fade from 5.5–6s. It still waits for authentication restoration and the initial route module; if startup takes longer, the complete brand remains until the app is ready. Internal React Router navigation does not replay it.
- Reduced-motion preference displays the complete logo, title, and tagline without animation and skips the intro wait.
- Browser verification sampled all five stages, confirmed each title letter appears in order, the tagline and underline reveal left-to-right, and splash removal at approximately 6 seconds. At 320px and 1440px, all brand content stayed within the viewport. Reduced-motion emulation showed all branding without animation.
- `npm.cmd run lint` — passed without warnings. `npm.cmd run build` — passed.

### Completed implementation: milestone 2F

- Added the internship data model and migration for `InternshipPlan`, `InternshipProgram`, `InternshipModule`, `InternshipEnrollment`, `InternshipAssignment`, `AssignmentSubmission`, `InternshipProject`, `ProjectSubmission`, `MentorProfile`, `MentorEvaluation`, and `InternshipCompletion`.
- Implemented backend validation and services for eligibility, enrollment price/duration snapshots, payment-pending state, verified activation, assignment/project submissions, evaluation history, assigned-mentor scope, server-calculated progress, required duration, and completion eligibility.
- Added Django Admin management with financial state, official marks, and completion records protected from unauthorized edits.
- Added idempotent Python internship seed content with separate four-week and twelve-week curricula, weekly assignments, practical projects, and publication validation. The Python internship program is published. Initial database-backed plans are One Month (30 days, INR 299) and Three Months (90 days, INR 799); Django Admin remains authoritative for later price/content edits.
- Connected the frontend listing/details, plan selection, payment-pending path, student internship dashboard, weekly curriculum, assignment/project submission and history, feedback/progress, and mentor dashboard/evaluation paths to Django APIs.
- Live payment collection/webhooks and official certificate issuance were not enabled.

### API surface

All routes are under `/api/v1/`:

- `GET /internships/programs/` and `GET /internships/programs/<program_slug>/`
- `GET /internships/eligibility/`, `POST /internships/enrollments/`
- `GET /internships/me/enrollments/`, `GET /internships/me/enrollments/<id>/`
- `POST /internships/me/enrollments/<id>/assignments/<assignment_id>/submissions/`
- `POST /internships/me/enrollments/<id>/projects/<project_id>/submissions/`
- `GET /internships/submissions/<submission_kind>/<submission_id>/download/`
- `GET /internships/mentor/dashboard/`
- `POST /internships/mentor/<submission_kind>/<submission_id>/evaluate/`
- `POST /internships/mentor/enrollments/<id>/completion/`

### Course preview and browser verification

- Fixed authenticated non-enrolled course detail: published outline and project summary previews are visible, while lessons, topic resources, and project instructions remain gated. Added regression tests for preview shape and protected detail.
- On the published Python course, an isolated QA student registered/logged in, enrolled, opened lesson content and interview questions, passed the first topic's assessment (10/10), and saw the next topic unlock. The bookmark remained after a full refresh, as did server progress (1/9 topics; 11.11%). No credentials or student details are recorded.
- Internship listing, plan prices, curricula, and distinct duration-specific projects were confirmed in the browser in the prior verification pass.
- Responsive checks at 320/375/768/1024/1440px were attempted on course detail and learning pages. An authenticated-header overflow at 320/375px was traced to the duplicate desktop username label and fixed at the existing mobile breakpoint; the username remains in the student menu. Repeated browser navigations then hit configured 429 throttling and redirected the authenticated verification page, so the complete post-fix responsive matrix remains pending. Rate limits were not changed.

### Verification actually run

- `python manage.py test` — **82 tests passed** (latest deployment-preparation run).
- `python manage.py check` — passed.
- `python manage.py makemigrations --check --dry-run` — passed; no model changes detected.
- Targeted course/project regression suite — **22 tests passed**.
- `npm.cmd run lint` — passed with no warnings.
- `npm.cmd run build` — passed.
- Browser verified the published Python course enrollment, lesson/interview access, assessment scoring, sequential unlocking, bookmarks, and progress persistence as summarized above.

### Remaining limitations

- No live payment gateway/webhook is enabled. Enrollment remains payment-pending until a trusted verified-payment activation is supplied; do not activate unpaid students.
- Official certificates are not issued. Eligibility checks are preparatory only and must not be presented as a certificate.
- Finish browser verification of mentor submission/evaluation, Django Admin authoring, and the responsive matrix after the configured throttle window clears. Do not reduce throttling to complete QA.

### Startup commands

Backend, from `backend`:

```powershell
.\.venv\Scripts\Activate.ps1
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```

Frontend, from `frontend`:

```powershell
npm run dev -- --host 127.0.0.1
```

Local origins remain Django `http://127.0.0.1:8000` and Vite `http://127.0.0.1:5173`.

---

## Archived Milestone 2E.2 notes (pre-publication; superseded by current status)

## Implemented milestones

- **Milestone 1:** Responsive React learning UI, course navigation, tutorial resources, assessments UI, and interview-question UI.
- **Milestones 2A/2A.1:** Assessment and interview interfaces, demo progression, and original sequential-learning UI.
- **Milestone 2B:** Django project, custom user model, course hierarchy, Admin, MySQL configuration, health endpoint, and initial seed command.
- **Milestone 2C:** Dynamic learning-resource, assessment, enrollment, progress, bookmark, and project models; Admin registrations; import and seed commands.
- **Milestone 2D:** Registration/login, JWT refresh/logout, protected APIs, server-side assessment results, topic access, persistent progress, and publication validation.
- **Milestone 2E:** React integration for authentication, course discovery/details, enrollment, curriculum, topic resources, assessments, bookmarks, downloads, and dashboard.

## Milestone 2E.2 - Python curriculum audit and revision

- Captured the read-only, pre-change content audit in `backend/documentation/CONTENT_QUALITY_REPORT.md`. All 81 original blocks, 9 examples, 135 interviews, 27 exercises, 9 assessments, 90 questions, 360 options, and 3 mini projects matched the exact legacy seed baseline. No learner records or downloadable study materials existed.
- Added `revise_python_curriculum` with mutually exclusive `--validate-only`, `--preview`, and `--apply` modes. It checks full legacy fields, applies changes transactionally only to unchanged draft records, preserves existing IDs, skips conflicting/admin-edited records and assessments with attempts, creates no hierarchy rows, and never changes publication state. The original seed command was not repurposed.
- Applied the previewed revision in the local database: **732 existing-record updates, 36 additive lesson/example records, 0 conflicts**. Counts are now 11 protected lesson blocks, 3 examples, 15 distinct interview questions, 3 exercises, 1 required assessment with 10 MCQs/40 options per topic, and 3 revised mini projects. Existing database IDs were retained. No downloadable materials were added; topic revision notes are in the protected lesson content.
- MCQ correct answers are distributed across all four option positions per topic. Both question and option shuffling are enabled; correctness remains tied to option IDs in the attempt snapshot.
- Executed all 27 authored examples and 27 exercise solutions from the trusted source manifest in controlled local subprocess tests. Their stdout matched the authored expected output. No database-provided code was executed.
- Publication validation now separates draft content readiness from published-hierarchy visibility. The read-only dry-run validates selected Python content irrespective of its publication flags; final publication validation remains strict about course/module/topic/resource visibility. The live dry-run now passes while the course and selected resources remain unpublished. `--publish` is still an explicit, transactional action and was not run.
- Regression tests verify conflict preservation, repeated-apply idempotency, retained IDs, attempt/snapshot preservation, answer-key exclusion from shuffled attempt payloads, and rejection of uniform correct-option positions.
- Throttling investigation found the configured `auth: 10/minute` rate was unused. Authentication endpoints now apply that scoped throttle in addition to the unchanged `anon: 30/minute` and `user: 120/minute` limits. An endpoint test confirms the 11th auth-scoped request is throttled. The earlier browser 429 was observed during repeated page navigation; the exact throttling bucket was not captured.

## Stabilization changes completed

- Publication readiness is checked independently of publication flags. The `--publish` workflow validates the intended set first, publishes it inside a transaction, and runs strict published-hierarchy validation before commit; invalid content or final validation errors roll back the complete operation.
- Refresh credentials are issued only in HttpOnly cookies. Refresh is CSRF-protected; the frontend gets a CSRF token from Django and keeps access tokens in memory.
- Assessment submission now wraps row locking and evaluation in a transaction.
- The production learning JavaScript bundle contains no `is_correct`, `correct_option_id`, or `answer_key` fields; `correct_answers` is present only as the post-submission result count.
- Learning navigation prevents stale topic content from remaining visible, handles invalid topic IDs, and renders structured blocks without injecting HTML.
- Study-material downloads use authenticated API requests; course details request curriculum and projects dynamically.
- Fixed a course-detail lookup-parameter mismatch that caused HTTP 500 responses; published slugs now resolve and unpublished slugs return 404, with regression tests for both.
- Prevented authenticated mobile-header overflow by moving the logout action into the existing mobile navigation menu at widths up to 1110px.
- Added regression coverage for locked topic resources, unpublished resources, student-owned progress/bookmarks, and cross-student bookmark deletion.

## Historical course publication and content review (pre-publication)

- The live `python-programming` course remains **DRAFT**. The revision is applied, but no publication command with `--publish` was run.
- The live read-only publication dry-run passes with the selected set: **3 modules, 9 topics, 99 lesson blocks, 27 code examples, 135 interview questions, 27 exercises, 9 required assessments, 90 MCQs, 360 options, and 3 mini projects**. No downloadable study materials exist, and their absence does not block readiness.
- Regression tests verify read-only dry-run behavior, invalid-content rejection, atomic publication rollback, public course API visibility after publication, locked-topic authorization, and preservation of unrelated draft resources. No live `--publish` command was run; the course remains **DRAFT**.
- The baseline report documents the previous generic interviews/exercises/MCQs and first-option answer pattern. All content was revised; post-revision counts and answer-position distribution are recorded in `CONTENT_QUALITY_REPORT.md`.
- The baseline had no enrollments, progress, bookmarks, attempts, or study materials. The revision command did not alter learner records; tests cover preserving attempts and snapshots if they exist.
- No placeholder course was published and no administrator-edited records were overwritten.

## Verification actually run

### Backend

- `python manage.py check` - passed.
- `python manage.py makemigrations --check --dry-run` - passed; no model changes detected.
- `python manage.py test` - passed: **64 tests**, using Django's dedicated test database.
- Focused assessment and learning tests - passed: **19 tests**.
- Tests cover server-calculated results, incomplete/invalid/duplicate answers, limits/expiry, snapshot history, required assessments, attempt ownership, locked resource endpoints, unpublished resources, student data ownership, transactional curriculum revision, expected example outputs, content quality, and authentication throttling.
- The publication workflow tests additionally cover draft readiness, dry-run immutability, atomic rollback, public listing, sequential topic locking, and intentionally excluded draft resources.

### Frontend

- `npm.cmd run lint` - passed with no warnings.
- `npm.cmd run build` - passed.

### Local services and browser

- Django health endpoint at `http://127.0.0.1:8000/api/v1/health/` returned 200; Vite at `http://127.0.0.1:5173/courses` returned 200.
- The live course catalog API returns 200 with no published courses. Python course detail, curriculum, and projects endpoints now return 404 for the draft course.
- Vite and the API use `127.0.0.1` consistently. CORS preflight allowed the configured frontend origin with credentials and did not allow an untrusted origin.
- Browser verification created two isolated, non-privileged local QA students. Registration/login, duplicate-registration and invalid-login handling, authenticated dashboard session restoration after refresh, and non-exposure of refresh credentials to JavaScript were checked. No credentials, tokens, or cookie values are recorded here.
- The full published-course journey could not be run because the course remains unpublished. Enrollment, assessment retries/pass, persistent progress/bookmarks/history, and cross-module progression remain pending in browser.
- Direct-access and ownership checks are covered by automated backend tests; the complete browser/API authorization matrix is still pending.
- Browser responsive checks at 320, 375, 768, 1024, and 1440px found no horizontal overflow on the homepage, course catalog, registration, login, and authenticated dashboard. The mobile logout remains available in the opened navigation menu. The Python course detail route returns the expected 404 because it is unpublished; actual course-detail, learning, interview, assessment, and assessment-result layouts remain pending until valid course content is published.
- Repeated full-page browser navigation reached configured request throttling (429); protected-route checks after throttling are not counted as successful session tests.
- Admin-to-frontend content creation/edit/unpublish workflow and backend/network-failure UI scenarios remain unverified.

## Archived next actions (superseded by current status above)

1. Complete the human editorial review of the revised Python content. The readiness check passes, but the course must remain unpublished until that review and the authorized manual publication command.
2. After the owner manually publishes the course, compare database content with the API/browser and complete the learner journey, remaining browser access-control checks, Admin-to-frontend workflow, and course-detail/learning/assessment responsive checks using isolated test records.
3. Investigate the prior repeated-navigation 429 with request-level browser evidence; do not disable or loosen throttling to make verification pass.
4. Record actual browser results before marking Milestones 2E.1/2E.2 complete.

Do not begin internship development, payment integration, or certificate generation as part of this milestone.

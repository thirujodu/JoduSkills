# JoduSkills Development Status

## Current feature branch: Resend email integration

**Status: Implemented locally on `feature/resend-email-integration`, branched from the clean `main` checkout.** No production configuration or data was changed; no commit, push, or deployment was made.

- Added a Django email backend that sends through Resend's HTTPS API, supports text/HTML and attachments, uses environment-provided credentials and timeout, and logs only sanitized error status.
- Kept Django SMTP selectable. Production readiness now recognizes both backends, rejects test-only sender domains, and verifies Resend sender domains against the provider's domain list. Provider/API failures fail the readiness check without exposing credentials or response content.
- Added mocked tests for delivery payloads, sanitized provider errors, domain verification/readiness, and password-reset email delivery through the shared reset workflow.
- Added `RESEND_API_KEY` to environment examples and documented Railway setup, verified sender requirements, and SMTP fallback in [DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md).
- Targeted validation: `python manage.py test apps.core.test_email_backends apps.accounts.tests.PasswordResetResendTests` — **7 tests passed** using the isolated Django test database; `git diff --check` passed.
- No migration or frontend change is required. Registration, live payments, paid enrollment, certificate issuance, and Razorpay test mode remain disabled.

### Certificate end-to-end verification (2026-12-10)

- Used a separate SQLite database with synthetic TEST SAMPLE accounts, a verified test-payment record, 31 elapsed days, course completion, four mentor-approved assignments, and an approved project.
- In the local browser, the assigned mentor submitted final completion approval; Django confirmed eligibility and issued a certificate with a unique JDS number. The student certificate endpoint returned a branded PDF; its QR payload matched the public verification URL and its PDF displayed `TEST / SAMPLE - NOT A VALID CREDENTIAL`.
- Public verification displayed valid status, then revoked status after revoking only the synthetic certificate. Targeted tests confirmed unauthorized and revoked downloads are denied and certificate bytes are non-empty.
- `apps.certificates.tests` plus `apps.internships.tests`: **25 tests passed** on isolated SQLite. Frontend lint and production build passed. Fixed the student completion panel incorrectly saying it was still awaiting mentor approval after completion.
- No production database/settings, real student dates, commit, or deployment were changed.

### Authentication recovery fix (2026-12-09)

- Auth route changes now remount the form with fresh state. Login, registration, forgot-password, and reset-password success/error messages are separated; forgot-password remains generic, and “Password updated” appears only after a successful reset response.
- Targeted `python manage.py test apps.accounts.tests` — **20 tests passed**, covering console-email reset-link generation, URL/token validity, expiry and single use, plus stale or invalid refresh cookies returning HTTP 401 and being cleared. Final full backend run — **123 tests passed** with Django system checks clean, using an isolated SQLite test database.
- Final browser verification used a synthetic student in a separate SQLite database and Django’s console email backend. The actual generated link opened the reset form; the unmocked confirmation returned HTTP 200, the old password was rejected (401), the new password logged in successfully (200), and reusing the token was rejected (400). “Return to sign in” displayed the login form. The reset URL was captured in memory and was not included in output.
- Frontend lint and production build passed. The back-link/heading gap measured 32px. No migration, production data/flag change, commit, or deployment was made; delivery through a real email provider remains unverified.

### Final local workflow verification (2026-12-09)

- `python manage.py test` — **119 tests passed** on the isolated local test database; Django system checks passed. Coverage exercises registration/login, course enrollment and assessments, internship enrollment/submissions/resubmission, mocked Razorpay payment verification, mentor evaluation/completion eligibility, PDF and QR certificate flows, and student/Admin dashboard APIs.
- These are automated backend tests with isolated test data and mocked provider responses. No live Razorpay or Resend request was made. No production database, account, curriculum, or feature flag was changed.
- Frontend `npm.cmd run lint` and `npm.cmd run build` both passed.
- Browser check on the local Vite app: `/terms`, `/login`, `/register`, `/internships`, and `/certificate-verification` rendered at 320, 375, 768, 1024, and 1440 CSS pixels without horizontal overflow. Official certificate verification correctly showed Coming Soon while issuance is disabled.
- The earlier broad workflow browser check used only the local Vite app, so course/internship journeys and student/Admin dashboard layouts were not verified in-browser. Subsequent authentication browser verification with isolated Django/SQLite is recorded above. The live Resend sender and Razorpay checkout remain unverified.
- No defect was confirmed during that earlier broad workflow check; the authentication defects reproduced and fixed afterward are recorded above.
- Next verification requires starting a local Django instance against an isolated test database and using provider mocks/test credentials for interactive checkout; custom domain purchase and production sender verification remain postponed. Keep all production feature flags disabled.

## Existing internship management, payments, certificates and account operations

**Status: Existing implementation present in the clean `main` baseline used by this feature branch.** The test results and production observations below are from earlier work and are retained as historical context; this Resend task did not modify those features or production.

### Account recovery, notifications and dashboards

- Added throttled forgot-password and reset-confirmation APIs using Django's one-time password-reset tokens, generic account-enumeration-safe responses, configured token expiry, password validation, and refresh-token blacklisting after a successful reset. The React recovery pages now request and consume reset links.
- Added SMTP configuration through environment variables. Payment confirmation, paid enrollment activation, internship completion, and certificate availability emails are scheduled after database commit; delivery errors are logged without logging recipient addresses or rolling back financial/completion state.
- Expanded the student dashboard with internship progress, payment attempts, dates, certificate eligibility/status, and latest mentor feedback. Added a mobile-responsive Admin overview with aggregate-only student, enrollment, payment, and certificate metrics, while detailed record management remains in permission-controlled Django Admin.
- Added `python manage.py check_production_readiness` to check production security flags, HTTPS origins, SMTP or Resend email configuration, database/migration state, persistent media-volume mounting/writability, and operator-recorded backup/restore evidence. It does not create database backups or perform restores; media verification briefly creates and deletes a temporary file.
- No migration was needed for this batch. The existing payment/webhook and certificate migrations on the feature branch remain unreviewed for production release.
- Final validation: `python manage.py test` — **112 tests passed**; `python manage.py check` — passed; `python manage.py makemigrations --check --dry-run` — no changes; `npm.cmd run lint` — passed without warnings; `npm.cmd run build` — passed. New tests cover reset-link privacy/replay protection, refresh-token invalidation, notification idempotency, Admin permission scoping, and readiness checks.
- SMTP delivery, production volume attachment, actual Railway backup/restore evidence, and visual/browser verification of the newly added dashboard pages were not exercised. No production settings/data were modified. No commit, push, merge, or deployment was made.
- Required production configuration is listed in [DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md). Keep registration, live payments, paid enrollment, and certificate issuance disabled.

- Kept the existing Django-managed INR 299/799 plan prices and enrollment price snapshots authoritative. Added Razorpay test-order creation, checkout response data, server signature verification, provider-side captured/failed status checks, server-side amount/order/currency matching, cancellation handling, and deduplicated signed `payment.captured` / `payment.failed` webhooks. Test checkout requires `DEBUG`, `RAZORPAY_TEST_MODE`, `ENABLE_PAID_INTERNSHIP_ENROLLMENT`, all test credentials, and `ENABLE_LIVE_PAYMENTS=False`.
- Added React test checkout, payment-attempt history, verified activation refresh, and failure/cancel states. The frontend flag remains false in the production Docker build. Client-submitted prices and payment outcomes are never trusted.
- Added eligibility-gated certificate snapshots and branded PDF generation using the existing JoduSkills logo, brand colors, certificate number, period, issue date, signature placeholder, and QR verification URL. Issuance and student downloads are hard-gated to DEBUG plus `ENABLE_CERTIFICATE_ISSUANCE`; eligibility rechecks verified payment, elapsed duration, required approved assignments/projects, assigned-mentor evaluations, and the final assigned-mentor recommendation.
- Added minimal public valid/invalid/revoked verification, owner-only non-revoked PDF downloads, and Django Admin revocation. Public verification does not expose a student's name, email, or revocation reason.
- Added migrations: internship payment status/order indexing, webhook event records, and certificate records. Required production migration review and backup have not been performed.
- Added isolated provider-mocked regression tests for invalid payment/webhook signatures, mismatched amounts, captured/failed payments, duplicate/replayed webhooks, cancellation/retry, eligibility gates, PDF generation, privacy, unauthorized downloads, and revocation.
- The initial payment/certificate batch passed 103 tests; the consolidated account/operations batch subsequently passed the full 112-test suite. Both use Django's isolated test database; no production database, production curriculum, or learner data was changed.
- Browser check: the production-built verification route rendered a mocked valid-certificate response at 390px mobile width. Real Razorpay checkout, authenticated student checkout, Admin browser revocation, and live webhook delivery were not exercised; no provider credentials were used.
- Production flags remain `ENABLE_LIVE_PAYMENTS=False`, `ENABLE_PAID_INTERNSHIP_ENROLLMENT=False`, `ENABLE_CERTIFICATE_ISSUANCE=False`, and `RAZORPAY_TEST_MODE=False`. No commit, push, merge, or deployment was made.
- To test locally only, configure the test Razorpay credentials and flags described in [DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md); never set those flags or test secrets on the production service.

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
- Production remains deployed from `main` at `7b894b3`; local work is on `feature/complete-internship-management`. The earlier first-commit secret-scan notes describe that release only; review current changes before any future commit or push.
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

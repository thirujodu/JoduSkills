# JoduSkills Project Context

## Project objective
JoduSkills is an EdTech platform for students and graduates. The learning hierarchy is Category -> Course -> Module -> Topic -> Assessment. Internship training is managed through a separate Django-backed program, plan, weekly module, assignment, project, submission, mentor evaluation, and completion workflow.

## Current implementation
- Frontend: React 19, Vite, and React Router in `frontend`.
- Initial page loads show a 6-second JoduSkills intro with the existing logo, letter-by-letter title, and left-to-right tagline. It waits for auth restoration and the initial route, holds the complete brand while startup is delayed, respects reduced-motion preferences, and does not replay during internal route navigation.
- Backend: Django 5.2 and Django REST Framework in `backend`, configured for MySQL.
- Learning: Django is authoritative for authentication, course publication, enrollment, topic access, assessment evaluation, progress, bookmarks, and projects. Published Python Programming is available in the learner frontend.
- Internship: Database-backed plans, program curriculum, student enrollments, submissions, mentor evaluations, progress, and completion eligibility are implemented. The Python internship program is published. Prices and durations are managed in Django; enrollment snapshots preserve historical price and duration.
- Frontend internship routes include `/internships`, `/internships/:programSlug`, `/my-internship`, and `/mentor/internships`.
- Internship API routes are under `/api/v1/internships/`. Public program data, eligibility/enrollment, student enrollment and submission workflows, mentor dashboard/evaluation, and protected downloads are exposed by Django.
- Payment routes provide test-only order creation, verification, failure/cancellation, and a signed Razorpay webhook. Certificate routes provide public token verification and owner-only PDF downloads; these are implemented on the local feature branch and remain disabled for production issuance/payment.
- The two initial plans are One Month Internship (30 days, INR 299) and Three Months Internship (90 days, INR 799); Django Admin may manage the prices and program content.
- Local test-only Razorpay integration creates server-priced orders, validates checkout signatures and provider-captured status, verifies signed/idempotent payment webhooks, and handles failure/cancellation history. It requires `DEBUG=True`, `RAZORPAY_TEST_MODE=True`, `ENABLE_PAID_INTERNSHIP_ENROLLMENT=True`, test-only credentials, and `ENABLE_LIVE_PAYMENTS=False`. Production settings force the payment flow off.
- Certificate records and branded PDF generation are implemented behind DEBUG plus `ENABLE_CERTIFICATE_ISSUANCE`; issuance verifies payment, elapsed duration, required work, assigned-mentor evaluations, and the final assigned-mentor recommendation. Public verification exposes minimal valid/invalid/revoked status; downloads require the owning student and a non-revoked certificate.
- Account recovery uses throttled, one-time Django reset tokens and invalidates outstanding refresh tokens. SMTP settings and post-commit payment, enrollment, completion, and certificate notifications are environment-configured; automated tests use locmem email.
- Student dashboard includes internship status/progress, payment attempts, dates, mentor feedback, and certificate eligibility/status. `/admin-dashboard` is a responsive aggregate-only Admin overview; detailed student, enrollment, payment, submission, and certificate management remains in protected Django Admin. `/api/v1/admin/dashboard/` is permission-protected.
- `python manage.py check_production_readiness` checks production security configuration, SMTP settings, current migrations, a mounted/writable media volume, and time-bounded operator-entered backup/restore evidence. It does not create backups or prove a restore; actual Railway storage and backup state remain unverified.
- Local unreleased work on `feature/complete-internship-management` includes payment history, test checkout, student certificate status/download, and Admin revocation. Production `ENABLE_LIVE_PAYMENTS`, `ENABLE_PAID_INTERNSHIP_ENROLLMENT`, `ENABLE_CERTIFICATE_ISSUANCE`, and `RAZORPAY_TEST_MODE` remain false; no test keys are configured in production. The changes are uncommitted and undeployed.
- Latest local validation: 112 backend tests passed; Django checks and migration consistency passed; frontend lint (no warnings) and production build passed. A prior mocked certificate-verification browser check passed at mobile width; the new dashboards and live SMTP were not browser/provider tested. No curriculum or course content was generated.
- Idempotent Python internship seed content provides duration-specific four-week and twelve-week curricula, assignments, and projects. The command validates content before optional publication.

## Branding and responsive UI
- Preserve the original JoduSkills logo and wordmark, blue/orange branding, Inter and JetBrains Mono fonts, and current layouts.
- Do not redesign, recolor, stretch, or regenerate the logo. Make only targeted functional changes.
- Keep authenticated student navigation separate from public navigation. Preserve the existing course enrollment visibility rules.

## Architecture and security
- Routes: `frontend/src/App.jsx`; shared shell: `frontend/src/layouts/SiteLayout.jsx`; API client: `frontend/src/services/api.js`.
- Django owns authoritative learning and internship state. Never trust client-supplied scores, completion flags, payment status, marks, or certificate eligibility.
- Topic access remains sequential and protected on both frontend and backend. Public course outlines and project summaries are previews only; lesson resources and project details remain protected.
- Refresh credentials stay in HttpOnly cookies and refresh remains CSRF-protected. Access tokens stay in memory; do not copy credentials, tokens, or student records into logs or documentation.
- Mentor access is limited to assigned students. Student submissions are validated and are never executed on the server.
- Keep live payment processing, paid enrollment, and production certificate issuance disabled. Only the local DEBUG/test-mode payment and certificate paths may be enabled for isolated verification.
- Seed/demo UI data stays isolated from production Django-backed routes.

## Latest verified state: Production readiness verification
- Railway deployment files, production Django settings, Gunicorn startup, database health check, same-origin React/Django serving, private persistent-media configuration, and release-only migrations are prepared. See [DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md).
- The application is deployed on Railway. Git is on `main` at `7b894b3` (`Fix internship curriculum loading and plan switching`) and tracks `origin/main`. That fix is deployed and verified. A separate local change now gates public registration until launch requirements are met; it has not been committed or deployed.
- Python Programming and the Python internship program are published in production. The course has 3 modules, 9 topics, 99 lesson blocks, 27 examples, 135 interviews, 27 exercises, 9 assessments, 90 MCQs, 360 options, and 3 mini projects.
- Production homepage, health, catalog, and internship APIs return HTTP 200. A clean browser load displays four weeks for the one-month plan and twelve for the three-month plan; enrollment remains Coming Soon. Anonymous student-resource requests return HTTP 401.
- Latest full feature-branch backend suite: 112 tests passed. Django checks and migration consistency passed; frontend lint and production build passed. The previously recorded production `check --deploy` still reports 46 advisory warnings. Detailed readiness results are recorded in [DEVELOPMENT_STATUS.md](./DEVELOPMENT_STATUS.md).
- The production-mode same-origin frontend build uses `/api/v1` and contains no localhost API URLs. The clean dependency install and frontend checks also passed in an isolated copy after the workspace install encountered a Windows file lock.
- Django static collection copied 191 files and post-processed 176. Client checks verified the SPA, course route, logo, fonts, JavaScript, and CSS; private media and an unknown API route returned 404.
- Production privacy and terms pages still identify unconfirmed legal/privacy details. The production registration form remains exposed; a default-off frontend and Django API guard exists only in the local uncommitted changes. Do not register test accounts in production or release the guard without approval.
- SMTP variables and account/internship notifications are implemented locally but have not been configured or sent through a real provider. The new production readiness command is implemented and tested locally; it requires real Railway volume, SMTP, and backup/restore evidence before it can pass.
- The production Admin login page and protected-resource denial were checked, but Admin CRUD and the full authenticated learner browser journey were not. Production migration state, Railway persistent-media attachment, and backup/restore readiness also remain unverified in the Railway console.
- The initial first-commit audit findings apply to that release only, not current local changes. Review the current diff before committing or pushing. `.env` files, private media, generated output, dependencies, virtual environments, backups, logs, and credential/key files are excluded; `backend/start.sh` is LF-enforced through `.gitattributes`.

## Current limitations / next verification
- Review the local public-registration guard before committing or deploying it. No production database, payment, or certificate configuration changes have been made.
- Follow [DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md) for the established migration, backup, rollback, and future-release procedures.
- Before public registration, confirm the legal/business identity, address, applicable privacy rules, retention/deletion process, hosting/data-location details, age policy, and legal review.
- Complete staging browser checks for authentication/session restoration, course learning and assessment, sequential locking, dashboard, private downloads, and disabled commercial endpoints.
- Production payment collection, paid internship enrollment, and certificate issuance remain disabled. The local test-only integration must not be enabled on production; live-mode credentials, webhook operation, authenticated end-to-end validation, and deployment approval remain outstanding.
- Complete mentor assignment/evaluation, Django Admin authoring, and the remaining course-detail/learning responsive verification. Do not loosen rate limits to perform QA.

## Local startup
From `backend`, activate the existing virtual environment and run:

```powershell
.\.venv\Scripts\Activate.ps1
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```

In another terminal, from `frontend`:

```powershell
npm run dev -- --host 127.0.0.1
```

Local origins: Django `http://127.0.0.1:8000`; Vite `http://127.0.0.1:5173`.

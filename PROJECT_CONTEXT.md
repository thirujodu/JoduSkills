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
- The two initial plans are One Month Internship (30 days, INR 299) and Three Months Internship (90 days, INR 799); Django Admin may manage the prices and program content.
- Payments remain pending until an explicitly verified payment activation flow is used. Live payment processing/webhooks and official certificate issuance are intentionally disabled.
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
- Keep live payment processing and official certificate issuance disabled until secure provider/webhook and issuance workflows are completed.
- Seed/demo UI data stays isolated from production Django-backed routes.

## Latest verified state: Production deployment and internship curriculum fix
- Railway deployment files, production Django settings, Gunicorn startup, database health check, same-origin React/Django serving, private persistent-media configuration, and release-only migrations are prepared. See [DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md).
- The application is deployed on Railway. Git is on `main` at `695cec6` (`Initial production release - JoduSkills V1.0`) and tracks `origin/main`. The current internship curriculum-loading changes are local and uncommitted; they have not been pushed or deployed.
- Python Programming and the Python internship program are published in production. The course has 3 modules, 9 topics, 99 lesson blocks, 27 examples, 135 interviews, 27 exercises, 9 assessments, 90 MCQs, 360 options, and 3 mini projects.
- Latest backend suite: 82 tests passed. `manage.py check` and local-settings migration consistency passed. `check --deploy` exited successfully with 46 advisory warnings (44 schema-generation advisories and two HSTS policy advisories).
- Frontend lint and build passed. A production-mode same-origin build using `/api/v1` contains no localhost API URLs. The clean dependency install and frontend checks also passed in an isolated copy after the workspace install encountered a Windows file lock.
- Django static collection copied 191 files and post-processed 176. Client checks verified the SPA, course route, logo, fonts, JavaScript, and CSS; private media and an unknown API route returned 404.
- Production browser verification reproduces the internship curriculum loading state, while the public Django API returns four weekly modules for the one-month plan and twelve for the three-month plan. The cause was a frontend request gated on paid enrollment being enabled. The local fix loads public curriculum independently of that flag and derives plan selection from the URL; local browser verification rendered both durations and switched between plans. The internship backend suite passed 14 tests; frontend lint and production build passed. The deployed page remains unfixed until this change is reviewed and released.
- The initial first-commit audit findings apply to that release only, not the current uncommitted changes. Review the current diff before committing or pushing. `.env` files, private media, generated output, dependencies, virtual environments, backups, logs, and credential/key files are excluded; `backend/start.sh` is LF-enforced through `.gitattributes`.

## Current limitations / next verification
- Review the internship fix before committing, pushing, or deploying it. No production database changes or payment/certificate configuration changes are part of this fix.
- Follow [DEPLOYMENT_GUIDE.md](./DEPLOYMENT_GUIDE.md) for the established migration, backup, rollback, and future-release procedures.
- Before public registration, confirm the legal/business identity, address, applicable privacy rules, retention/deletion process, hosting/data-location details, age policy, and legal review.
- Complete staging browser checks for authentication/session restoration, course learning and assessment, sequential locking, dashboard, private downloads, and disabled commercial endpoints.
- Payment collection and payment-webhook activation remain disabled. Paid internship enrollment and official certificate issuance remain disabled and must stay inaccessible until their complete backend implementations are approved.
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

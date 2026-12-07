# JoduSkills Coding Agent Instructions

## Start here
- Read `PROJECT_CONTEXT.md` and `DEVELOPMENT_STATUS.md` before changing code.
- Continue the existing project; do not create a replacement project.
- Inspect current source and uncommitted changes before editing.
- Do not assume previous UI refinements or chat milestones are complete.

## Preserve the product
- Keep the existing JoduSkills logo and wordmark unchanged.
- Preserve the blue and orange branding, Inter font, JetBrains Mono font, and current working responsive design.
- Do not redesign or recolor the UI unless explicitly instructed.
- Reuse existing components and routing patterns.
- Do not delete or overwrite existing work without checking its purpose.

## Development rules
- Follow milestone-based development.
- Do not start a later milestone ahead of instruction.
- Never introduce mock educational content into production Django-backed routes.
- Keep any remaining demo data isolated and clearly identified; never present it as database-backed or authoritative.
- Do not use manual completion buttons.
- Preserve sequential topic access and direct URL protection.
- Keep `Category -> Course -> Module -> Topic -> Assessment` as the learning hierarchy.

## Security and integrity
- Treat Django as authoritative for authentication, assessments, progress, enrollment, payments, assignments, and certificates.
- Never trust a client-supplied completion flag or browser local-storage value.
- Compute and verify assessment results and topic access on the server.
- Protect private student data and require appropriate authentication and object permissions.
- Do not create or expose certificates unless payment, duration, assignments, and project evaluation are verified.
- Keep payment flows disabled until secure backend and webhook implementation are complete.

## Git and validation
- Do not run destructive Git commands or restore UI from earlier commits without explicit approval.
- Do not overwrite uncommitted work.
- Run the smallest relevant lint/build/test command after changes.
- Never claim tests passed unless they were actually executed.
- Report existing lint warnings and build failures explicitly.

## Documentation
- Update `DEVELOPMENT_STATUS.md` after each completed milestone.
- Record actual test results, verified browser behavior, limitations, and the next milestone.

## Current verified project state
- The application is deployed on Railway. Git is on `main` at `7b894b3` (`Fix internship curriculum loading and plan switching`) and tracks `origin/main`. The current local public-registration guard is uncommitted and unreleased; do not commit, push, or deploy it without owner approval.
- Python Programming and the Python internship program are published in production. The latest local backend suite passed 84 tests; Django checks, migration consistency, frontend lint, and frontend production build passed.
- `check --deploy` exited successfully with 46 advisory warnings: 44 schema-generation advisories and two HSTS subdomain/preload advisories. Do not claim a warning-free deployment check.
- Production verification confirms the public homepage, health, course catalog, and internship APIs respond successfully; the one-month and three-month internship pages render four and twelve weeks. Anonymous requests to student resources return 401. The production registration form is still exposed until the local guard is released.
- Production learner writes were not attempted. The full authenticated learner journey, Admin CRUD, applied production migration state, Railway media-volume attachment, and backup/restore readiness remain unverified. Consult `DEVELOPMENT_STATUS.md` before reporting completion.
- See `DEPLOYMENT_GUIDE.md` for deployment steps, migration, backup/restore, rollback, and public-launch business requirements. Public registration must remain closed until the required legal/privacy details are confirmed.
- Payment processing, paid internship enrollment, and official certificate issuance remain disabled. Never represent demo certificate previews as issued credentials.
- Any production database release must use a reviewed backup and migration plan; never run seed/reset operations on every restart or copy the local database wholesale.
- Local development origins remain `http://127.0.0.1:8000` (Django) and `http://127.0.0.1:5173` (Vite).
- Refresh tokens must remain HttpOnly cookies; refresh requires CSRF protection. Do not copy tokens or student data into logs, reports, or browser storage.
- Authentication endpoints enforce the configured 10/minute scoped rate; do not disable throttling. General anonymous/user limits remain 30/minute and 120/minute.

# JoduSkills V1.0 Deployment Guide

This guide documents the existing Railway deployment and safe future releases. The application is live; do not create a replacement project or transfer local database records.

## Current production state and blockers

- Railway is configured to build the root `Dockerfile`. The image builds the React app, collects Django and React static files, and runs Gunicorn.
- Railway runs `python manage.py migrate --noinput` as a pre-deploy release command. Migrations do not run on normal container restarts. Review and back up before every release that changes database schema.
- The production settings require a secret key, explicit HTTPS origins, and MySQL service credentials. Payment processing, paid internship enrollment, and certificate issuance default to disabled.
- Local Python course and internship curricula are reproducible from the reviewed source commands; no database dump, student, attempt, enrollment, or development account is part of this deployment process.
- GitHub `main` tracks `origin/main` at `7b894b3` (`Fix internship curriculum loading and plan switching`), which is deployed. The current local registration guard is not deployed. Actual Railway volume attachment, database backup schedule, and restore readiness require verification in the Railway console.
- Before enabling public registration, supply and review the business/privacy details listed in [Public launch information still needed](#public-launch-information-still-needed).

## 1. Existing private GitHub repository

The existing repository is `thirujodu/JoduSkills`; do not create a replacement repository. Before any future push, scan the current working tree and inspect staged paths. Do not stage `.env` files, media, database dumps, or credentials. This checkout has Git history, so review both the changes and repository history as appropriate.

From PowerShell:

```powershell
Set-Location D:\Jodu
git add .
git status --short
git diff --cached --name-only
git diff --cached --check
```

Review the staged paths and scan results. If anything sensitive is staged, unstage it, correct the ignore rule, and repeat the review. Then commit and push:

```powershell
git commit -m "Prepare JoduSkills V1.0 deployment"
git remote add origin https://github.com/<YOUR-ACCOUNT>/<PRIVATE-REPOSITORY>.git
git push -u origin main
```

Do not put a GitHub token in the remote URL. Use Git Credential Manager or GitHub's browser authentication.

## 2. Require CI before production changes

The `.github/workflows/ci.yml` workflow runs backend checks/tests against an isolated, ephemeral MySQL service and runs frontend lint/build. In GitHub repository settings:

1. Protect `main`.
2. Require pull requests and the `backend` and `frontend` status checks before merge.
3. Restrict direct pushes and require at least one trusted reviewer.
4. Connect Railway to this private repository and select `main`. Enable deployment only from the protected production branch; do not deploy unreviewed feature branches to production.

## 3. Create the Railway project and MySQL service

1. Create a Railway project and add a service from the private GitHub repository.
2. Set the service root to the repository root so Railway can find `Dockerfile` and `railway.toml`.
3. Add a Railway MySQL service to the same project.
4. Keep MySQL on Railway private networking. Do not enable a public TCP proxy for production access.
5. Add a Railway Volume to the application service and mount it at exactly:

   ```text
   /app/backend/media
   ```

   Uploaded media must live on this volume. It is not served by Django's public static-file middleware.

## 4. Configure production variables

Set these variables on the **application** service. Use Railway's private service-reference syntax in its variable editor to populate the MySQL values from the MySQL service; do not copy credentials into source files, commits, chat, or logs.

| Variable | Value |
| --- | --- |
| `DJANGO_SETTINGS_MODULE` | `config.settings_production` |
| `SECRET_KEY` | A fresh, random Django key, stored only in Railway variables |
| `DEBUG` | `False` |
| `PUBLIC_APP_URL` | The HTTPS origin assigned by Railway, with no path |
| `ALLOWED_HOSTS` | The Railway hostname, comma-separated with any later custom hostnames |
| `CSRF_TRUSTED_ORIGINS` | Exact HTTPS origins, comma-separated |
| `CORS_ALLOWED_ORIGINS` | Exact HTTPS origins, comma-separated; use only the website origin |
| `MYSQLDATABASE` | Railway MySQL service database variable |
| `MYSQLUSER` | Railway MySQL service user variable |
| `MYSQLPASSWORD` | Railway MySQL service password variable |
| `MYSQLHOST` | Railway private MySQL hostname/service variable |
| `MYSQLPORT` | Railway private MySQL port variable |
| `DB_CONN_MAX_AGE` | `60` |
| `MEDIA_ROOT` | `/app/backend/media` |
| `LOG_LEVEL` | `INFO` |
| `ENABLE_PUBLIC_REGISTRATION` | `False` until all public-launch legal/privacy requirements are confirmed |
| `ENABLE_LIVE_PAYMENTS` | `False` |
| `ENABLE_PAID_INTERNSHIP_ENROLLMENT` | `False` |
| `ENABLE_CERTIFICATE_ISSUANCE` | `False` |

The backend reads `ENABLE_PUBLIC_REGISTRATION` at runtime and defaults it to `False` in production. Set it explicitly to `False` on Railway. The frontend flag, `VITE_ENABLE_PUBLIC_REGISTRATION=false`, is compiled into the image by the root `Dockerfile`; it is not a Railway runtime variable. Keep both flags false until public-launch requirements are approved.

Generate a key locally and paste it directly into Railway's variable editor; do not save it in the repository:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

Set `PUBLIC_APP_URL`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, and `CORS_ALLOWED_ORIGINS` to the actual HTTPS hostname Railway assigns. Do not use localhost, `*`, or an HTTP origin. The production settings reject missing secrets, non-HTTPS origins, wildcard hosts, and loopback origins. Railway supplies `PORT`; do not hard-code it.

The safe template is [backend/.env.production.example](backend/.env.production.example). Never copy production credentials into that file.

## 5. Deploy and apply reviewed migrations

1. Confirm the MySQL service is healthy and the application can resolve it over Railway private networking.
2. Review migration files and the deployment diff. Take a database backup before the first release and before every schema-changing release.
3. Deploy the protected `main` branch. Railway builds the Docker image and runs the configured `preDeployCommand` (`python manage.py migrate --noinput`) once for that release. A failed migration must stop the release; do not work around it by disabling checks.
4. Confirm the release logs show the migration step completed before the new web process becomes healthy.
5. The startup command runs Gunicorn only. It does not migrate, seed, reset, or delete database records on restart.

For a reviewed release, the equivalent commands inside an authorized Railway service shell are:

```sh
python manage.py showmigrations
python manage.py migrate --plan
python manage.py migrate --noinput
```

Prefer the configured pre-deploy release command so the migration result is coupled to the deployment. Do not run `flush`, drop tables, or seed commands as a restart hook.

## 6. Reproduce the reviewed course and internship content

The content transfer is source-driven and excludes the local database. It does not copy user accounts, test learners, enrollments, attempts, JWTs, uploaded files, or development superusers. Do not restore or upload a full local database dump.

Run these commands from the Railway application service shell, after migrations and after securely creating a production staff account:

```sh
python manage.py seed_initial_curriculum --created-by <PRODUCTION-STAFF-USERNAME>
python manage.py revise_python_curriculum --validate-only
python manage.py revise_python_curriculum --preview
```

Review the revision report. It must report no baseline conflicts. The revision command refuses changed or published records, preserves existing IDs and assessment snapshots, and leaves the course unpublished. Only then apply the reviewed source revision:

```sh
python manage.py revise_python_curriculum --apply
python manage.py seed_internships
python manage.py validate_publication python-programming
```

`seed_internships` is repeatable and leaves program content unpublished unless explicitly asked to publish. After the course content has passed editorial review and the draft validation above, publish the course as a separate, explicit action:

```sh
python manage.py validate_publication python-programming --publish
```

If the approved internship program is also ready for public display, run its validation/publication command separately:

```sh
python manage.py seed_internships --publish
```

Paid internship enrollment remains unavailable even if the program listing is published. Do not turn on the enrollment, payment, or certificate flags until their secure implementations receive explicit approval. Never run the legacy seed command to revise edited content.

The authored Python curriculum, exact legacy baselines, and internship plans are maintained in source, but this deployment has not been rehearsed against a new staging database. First run the sequence in staging and compare its validation counts and browser-visible curriculum with the approved content before production.

## 7. Create a production administrator securely

Use the Railway service shell and enter a unique username, confirmed business email, and a generated password at the interactive prompts:

```sh
python manage.py createsuperuser
```

Do not pass a password on the command line or store it in a repository file. Enable MFA on the identity/account used to administer Railway and GitHub. Keep Django Admin access limited to trusted staff. Use the resulting active staff username for `--created-by` in the content setup steps.

## 8. Publish the site and connect its domain

1. Generate a Railway public domain in the application service's networking settings.
2. Set `PUBLIC_APP_URL`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, and `CORS_ALLOWED_ORIGINS` to that exact HTTPS origin, then redeploy.
3. Open the Railway-provided public URL and confirm the homepage, course catalog, login, and `/admin/` load.
4. To add a custom domain, enter it in Railway's domain settings and use the exact DNS records Railway provides. Do not guess the CNAME target or publish a database hostname.
5. Add the custom host to `ALLOWED_HOSTS`; add its `https://` origin to both CSRF and CORS lists. Redeploy after DNS has propagated.
6. Confirm Railway has issued a TLS certificate and redirects HTTP to HTTPS. Check browser certificate details and confirm registration/login/refresh cookies are Secure and the refresh cookie is HttpOnly.

The SPA fallback serves browser routes but excludes API, admin, health, media, and static paths. Private internship submission files remain behind the existing authenticated ownership checks. `/media/` is not configured as a public file server.

## 9. Production verification checklist

Run these read-only configuration commands in the deployed service shell:

```sh
python manage.py check
python manage.py check --deploy
python manage.py makemigrations --check --dry-run
```

Then verify in a staging environment before opening public registration:

- Health: `GET /api/v1/health/` returns 200 only while the database connection is available.
- Registration, login, CSRF-protected refresh, logout, and secure session restoration work over HTTPS.
- Published catalog, Python lesson content, interviews, MCQ evaluation, answer-key exclusion, sequential topic locking, dashboard, and progress persistence work.
- Authenticated student records remain isolated; a student cannot access another student's progress or protected internship downloads.
- A valid authenticated `POST /api/v1/internships/enrollments/` returns `503` with `feature_disabled` while the production flag is false and creates no enrollment/payment row.
- No payment checkout or certificate-issuance endpoint is enabled. Certificate preview and verification pages say Coming Soon; the preview is not an issued credential.
- `/media/` does not expose a stored file. Protected downloads return no file to anonymous or unauthorized users.
- Test the website at 320, 375, 768, 1024, and 1440 CSS pixels, including course detail, lesson, assessment, dashboard, and registration pages.

Use a staging-only test account and synthetic learner data. Do not include passwords, tokens, private student data, or full API payloads in logs or reports. Do not change throttling to make QA pass.

## 10. Public launch information still needed

Only the platform name **JoduSkills**, founder name **Jodu Thirupathaiah**, support address **hello@joduskills.com**, and location description **Online, India** are currently confirmed in project content. Before public registration opens, confirm:

- The legal name and type of the person or entity acting as the data controller/service provider, and its registered postal address.
- Which privacy law/jurisdiction applies, the contact for privacy requests/complaints, and any required grievance or data-protection contact.
- The hosting and email vendors, data-storage region, international-transfer arrangements, and the vendors' privacy terms.
- How long account, learning, assessment, internship, and uploaded-file data is retained; how users request export, correction, and deletion; and how verified requests are completed.
- The minimum age for accounts and any parental-consent process.
- The legal review of the Terms, privacy notice, and refund terms. No governing-law, liability, or refund claims have been invented in the interim pages.
- That `hello@joduskills.com` is monitored and suitable for support and privacy requests.

The deployed privacy and terms pages explicitly identify unresolved details. Keep live payments, paid internship enrollment, and official certificate issuance disabled until separately approved and implemented.

## 11. Backups, restoration, monitoring, and rollback

### Database and media backups

- Before a migration or content publication, create an encrypted MySQL backup using Railway's supported backup facility or a secure client. Use a password prompt (`-p`), not a password embedded in a command, URL, script, or log.
- Store database backups outside the repository and outside the app container, restrict access, and verify retention and encryption. Record the backup timestamp and target environment without recording credentials.
- Back up the Railway media volume separately. Database backups do not contain uploaded files.
- Test database and media restoration in a separate staging environment before relying on a backup. A restore replaces data in its target; verify the target and obtain explicit owner approval before any production restore.

Example interactive MySQL client pattern (run only from an authorized environment with private-network access):

```sh
mysqldump --single-transaction --routines --triggers \
  --host "$MYSQLHOST" --port "$MYSQLPORT" --user "$MYSQLUSER" -p \
  "$MYSQLDATABASE" > /secure/backup-location/joduskills.sql
```

Do not commit `/secure/backup-location/joduskills.sql`. For restoration, first restore into staging and validate the application and media paths. Use production restoration only as an approved recovery action.

### Monitoring and rollback

- Monitor Railway deploy, health-check, and Gunicorn logs; alert on repeated health failures, database connection failures, and elevated 5xx responses.
- Keep logs on stdout/stderr and do not add authorization headers, cookies, passwords, assessment answers, or student records to logs.
- If an application release fails, stop further releases and redeploy the last known-good image/commit. Do not automatically reverse database migrations; prefer a forward fix after backup and review.
- If a schema rollback is unavoidable, first restore a verified database backup in staging and document the expected data loss. Restore production only with explicit owner approval and a compatible media backup.

## 12. Future release procedure

1. Develop on a branch and open a pull request.
2. Require backend and frontend CI checks, human review, migration review, and a verified pre-release database/media backup.
3. Test migration and application behavior in a separate Railway staging project with a separate MySQL service, separate secrets, separate volume, and synthetic data.
4. Merge only after staging and security review. Railway builds the protected production branch from the Dockerfile and runs migrations as its pre-deploy step.
5. Verify health and critical learner paths after deployment. Never re-run content seeding automatically on startup.
6. Keep production database and media volumes when replacing the application image. Do not delete services, volumes, or student records as part of normal code deployment.


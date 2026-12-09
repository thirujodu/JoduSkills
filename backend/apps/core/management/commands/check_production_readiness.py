import os
import tempfile
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlsplit

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, connection
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from apps.core.email_backends import is_test_sender, resend_sender_is_verified


class Command(BaseCommand):
    help = "Check production security, migration, storage, email and backup evidence."

    def handle(self, *args, **options):
        checks = []
        checks.append(("DEBUG disabled", not settings.DEBUG))
        checks.append(("Public registration disabled", not settings.ENABLE_PUBLIC_REGISTRATION))
        checks.append(("Live payments disabled", not settings.ENABLE_LIVE_PAYMENTS))
        checks.append((
            "Paid internship enrollment disabled",
            not settings.ENABLE_PAID_INTERNSHIP_ENROLLMENT,
        ))
        checks.append(("Certificate issuance disabled", not settings.ENABLE_CERTIFICATE_ISSUANCE))
        checks.append((
            "Secure cookies and HTTPS redirect enabled",
            getattr(settings, "SESSION_COOKIE_SECURE", False)
            and getattr(settings, "SESSION_COOKIE_HTTPONLY", False)
            and getattr(settings, "CSRF_COOKIE_SECURE", False)
            and getattr(settings, "CSRF_COOKIE_HTTPONLY", False)
            and getattr(settings, "SECURE_SSL_REDIRECT", False),
        ))
        checks.append((
            "Explicit hosts and HTTPS origins configured",
            bool(settings.ALLOWED_HOSTS)
            and "*" not in settings.ALLOWED_HOSTS
            and bool(settings.CSRF_TRUSTED_ORIGINS)
            and bool(settings.CORS_ALLOWED_ORIGINS)
            and all(_is_https_origin(origin) for origin in settings.CSRF_TRUSTED_ORIGINS)
            and all(_is_https_origin(origin) for origin in settings.CORS_ALLOWED_ORIGINS),
        ))
        checks.append((
            "Browser security headers enabled",
            getattr(settings, "SECURE_HSTS_SECONDS", 0) > 0
            and getattr(settings, "SECURE_CONTENT_TYPE_NOSNIFF", False)
            and getattr(settings, "X_FRAME_OPTIONS", "") == "DENY",
        ))
        if settings.EMAIL_BACKEND == "django.core.mail.backends.smtp.EmailBackend":
            checks.append((
                "SMTP environment configured",
                bool(settings.EMAIL_HOST)
                and settings.EMAIL_PORT > 0
                and bool(settings.EMAIL_HOST_USER)
                and bool(settings.EMAIL_HOST_PASSWORD)
                and bool(settings.DEFAULT_FROM_EMAIL)
                and (settings.EMAIL_USE_TLS or settings.EMAIL_USE_SSL)
                and settings.EMAIL_USE_TLS != settings.EMAIL_USE_SSL,
            ))
            checks.append((
                "Production sender is not test-only",
                not is_test_sender(settings.DEFAULT_FROM_EMAIL),
            ))
        elif settings.EMAIL_BACKEND == "apps.core.email_backends.ResendEmailBackend":
            checks.append(("Resend API key configured", bool(settings.RESEND_API_KEY)))
            checks.append((
                "Resend sender is not test-only",
                not is_test_sender(settings.DEFAULT_FROM_EMAIL),
            ))
            checks.append((
                "Resend sender domain verified",
                not is_test_sender(settings.DEFAULT_FROM_EMAIL)
                and resend_sender_is_verified(
                    settings.RESEND_API_KEY,
                    settings.DEFAULT_FROM_EMAIL,
                    settings.EMAIL_TIMEOUT,
                ),
            ))
        else:
            checks.append(("Supported production email backend configured", False))
        checks.append(("Database reachable and migrations current", self._database_ready()))
        checks.append(("Persistent media volume mounted and writable", self._media_ready()))
        checks.append((
            "Recent database backup evidence recorded",
            self._recent_evidence(
                getattr(settings, "DATABASE_BACKUP_LAST_SUCCESS_AT", ""),
                getattr(settings, "DATABASE_BACKUP_MAX_AGE_DAYS", 30),
            ),
        ))
        checks.append((
            "Recent restore test evidence recorded",
            self._recent_evidence(
                getattr(settings, "DATABASE_RESTORE_LAST_TESTED_AT", ""),
                getattr(settings, "DATABASE_RESTORE_TEST_MAX_AGE_DAYS", 180),
            ),
        ))

        failed = []
        for label, passed in checks:
            status_label = self.style.SUCCESS("PASS") if passed else self.style.ERROR("FAIL")
            self.stdout.write(f"{status_label} {label}")
            if not passed:
                failed.append(label)
        if failed:
            raise CommandError(
                f"{len(failed)} production readiness check(s) failed; see results above."
            )
        self.stdout.write(self.style.SUCCESS("Production readiness checks passed."))

    @staticmethod
    def _database_ready():
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
            executor = MigrationExecutor(connection)
            return not executor.migration_plan(executor.loader.graph.leaf_nodes())
        except DatabaseError:
            return False

    @staticmethod
    def _media_ready():
        media_root = Path(settings.MEDIA_ROOT)
        mount_path = getattr(settings, "MEDIA_VOLUME_MOUNT_PATH", "")
        if (
            not media_root.is_absolute()
            or not mount_path
            or Path(mount_path).resolve() != media_root.resolve()
            or not media_root.is_dir()
            or not os.path.ismount(str(media_root))
        ):
            return False
        try:
            with tempfile.NamedTemporaryFile(
                prefix=".readiness-check-",
                dir=str(media_root),
                delete=True,
            ):
                return True
        except OSError:
            return False

    @staticmethod
    def _recent_evidence(value, max_age_days):
        checked_at = parse_datetime(value) if value else None
        if checked_at is None or timezone.is_naive(checked_at):
            return False
        age = timezone.now() - checked_at
        return timedelta(0) <= age <= timedelta(days=max_age_days)


def _is_https_origin(value):
    parsed = urlsplit(value)
    return (
        parsed.scheme == "https"
        and bool(parsed.hostname)
        and parsed.hostname != "*"
        and parsed.path in {"", "/"}
        and not parsed.username
        and not parsed.password
        and not parsed.query
        and not parsed.fragment
    )

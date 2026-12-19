import json
import logging
from io import BytesIO, StringIO
from unittest import TestCase
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError

from django.core.mail import EmailMessage
from django.core.management import call_command, CommandError
from django.test import override_settings

from apps.core.email_backends import (
    RESEND_DOMAINS_API_URL,
    RESEND_API_URL,
    ResendEmailBackend,
    ResendEmailBackendError,
    is_test_sender,
    resend_sender_is_verified,
)
from apps.core.management.commands.check_production_readiness import Command


class ResendEmailBackendTests(TestCase):
    def test_sends_email_over_https_with_expected_resend_payload(self):
        response = MagicMock()
        response.__enter__.return_value = response
        response.read.return_value = b'{"id":"message-id"}'
        message = EmailMessage(
            "Reset password",
            "Use the secure link.",
            "JoduSkills <no-reply@joduskills.com>",
            ["student@example.com"],
        )

        with patch("apps.core.email_backends.urlopen", return_value=response) as urlopen:
            sent = ResendEmailBackend(api_key="secret-key", timeout=7).send_messages([message])

        self.assertEqual(sent, 1)
        request = urlopen.call_args.args[0]
        self.assertEqual(request.get_full_url(), RESEND_API_URL)
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(request.get_header("Authorization"), "Bearer secret-key")
        self.assertEqual(urlopen.call_args.kwargs["timeout"], 7)
        self.assertEqual(
            json.loads(request.data),
            {
                "from": "JoduSkills <no-reply@joduskills.com>",
                "to": ["student@example.com"],
                "subject": "Reset password",
                "text": "Use the secure link.",
            },
        )

    def test_provider_errors_are_sanitized_and_fail_silently_is_respected(self):
        provider_error = HTTPError(
            RESEND_API_URL,
            401,
            "unauthorized",
            {},
            BytesIO(b"secret response content"),
        )
        message = EmailMessage("Subject", "Sensitive body", "sender@example.com", ["user@example.com"])
        backend = ResendEmailBackend(api_key="secret-key")

        with patch("apps.core.email_backends.urlopen", side_effect=provider_error):
            with self.assertLogs("apps.core.email_backends", level=logging.ERROR) as logs:
                with self.assertRaises(ResendEmailBackendError) as error:
                    backend.send_messages([message])
        output = " ".join(logs.output) + str(error.exception)
        self.assertIn("HTTP 401", output)
        self.assertNotIn("secret-key", output)
        self.assertNotIn("Sensitive body", output)
        self.assertNotIn("user@example.com", output)
        self.assertNotIn("secret response content", output)

        silent_backend = ResendEmailBackend(api_key="secret-key", fail_silently=True)
        with patch("apps.core.email_backends.urlopen", side_effect=provider_error):
            with self.assertLogs("apps.core.email_backends", level=logging.ERROR):
                self.assertEqual(silent_backend.send_messages([message]), 0)

    def test_sender_verification_requires_exact_verified_domain(self):
        response = MagicMock()
        response.__enter__.return_value = response
        response.read.return_value = json.dumps({
            "data": [
                {"name": "joduskills.com", "status": "verified"},
                {"name": "other.example", "status": "pending"},
            ],
        }).encode()

        with patch("apps.core.email_backends.urlopen", return_value=response) as urlopen:
            self.assertTrue(resend_sender_is_verified(
                "secret-key",
                "JoduSkills <no-reply@joduskills.com>",
            ))
        self.assertEqual(urlopen.call_args.args[0].get_full_url(), RESEND_DOMAINS_API_URL)
        self.assertEqual(urlopen.call_args.kwargs["timeout"], 10)

        self.assertTrue(is_test_sender("JoduSkills <onboarding@resend.dev>"))
        with patch("apps.core.email_backends.urlopen") as urlopen:
            self.assertFalse(resend_sender_is_verified("secret-key", "onboarding@resend.dev"))
        urlopen.assert_not_called()

    def test_domain_verification_fails_closed_without_logging_provider_details(self):
        with patch(
            "apps.core.email_backends.urlopen",
            side_effect=OSError("secret provider response"),
        ):
            with self.assertLogs("apps.core.email_backends", level=logging.ERROR) as logs:
                self.assertFalse(resend_sender_is_verified(
                    "secret-key",
                    "no-reply@joduskills.com",
                ))
        self.assertNotIn("secret-key", " ".join(logs.output))
        self.assertNotIn("secret provider response", " ".join(logs.output))


class ResendReadinessTests(TestCase):
    def _run_readiness(self, sender, verified):
        output = StringIO()
        with override_settings(
            DEBUG=False,
            ENABLE_PUBLIC_REGISTRATION=False,
            ENABLE_LIVE_PAYMENTS=False,
            ENABLE_PAID_INTERNSHIP_ENROLLMENT=False,
            ENABLE_CERTIFICATE_ISSUANCE=False,
            SESSION_COOKIE_SECURE=True,
            SESSION_COOKIE_HTTPONLY=True,
            CSRF_COOKIE_SECURE=True,
            CSRF_COOKIE_HTTPONLY=True,
            SECURE_SSL_REDIRECT=True,
            ALLOWED_HOSTS=["joduskills.com"],
            CSRF_TRUSTED_ORIGINS=["https://joduskills.com"],
            CORS_ALLOWED_ORIGINS=["https://joduskills.com"],
            SECURE_HSTS_SECONDS=1,
            SECURE_CONTENT_TYPE_NOSNIFF=True,
            X_FRAME_OPTIONS="DENY",
            EMAIL_BACKEND="apps.core.email_backends.ResendEmailBackend",
            RESEND_API_KEY="test-key",
            DEFAULT_FROM_EMAIL=sender,
        ):
            with (
                patch.object(Command, "_database_ready", return_value=True),
                patch.object(Command, "_media_ready", return_value=True),
                patch.object(Command, "_recent_evidence", return_value=True),
                patch(
                    "apps.core.management.commands.check_production_readiness.resend_sender_is_verified",
                    return_value=verified,
                ),
            ):
                if is_test_sender(sender) or not verified:
                    with self.assertRaises(CommandError):
                        call_command("check_production_readiness", stdout=output, no_color=True)
                else:
                    call_command("check_production_readiness", stdout=output, no_color=True)
        return output.getvalue()

    def test_test_sender_fails_readiness_even_if_provider_reports_verified(self):
        output = self._run_readiness("onboarding@resend.dev", verified=True)
        self.assertIn("FAIL Resend sender is not test-only", output)
        self.assertIn("FAIL Resend sender domain verified", output)

    def test_verified_production_sender_passes_resend_checks(self):
        output = self._run_readiness("no-reply@joduskills.com", verified=True)
        self.assertIn("PASS Resend sender is not test-only", output)
        self.assertIn("PASS Resend sender domain verified", output)

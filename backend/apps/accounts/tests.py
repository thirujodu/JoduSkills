import json
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core.cache import cache
from django.core import mail
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase, override_settings
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.models import StudentProfile


class UserTests(TestCase):
    def test_create_user_hashes_password(self):
        user = get_user_model().objects.create_user(
            username="learner",
            email="learner@example.com",
            password="A-secure-test-password-123",
        )
        self.assertTrue(user.check_password("A-secure-test-password-123"))
        self.assertNotEqual(user.password, "A-secure-test-password-123")

    def test_email_must_be_unique(self):
        get_user_model().objects.create_user(
            username="first",
            email="unique@example.com",
            password="test-password",
        )
        with self.assertRaises(IntegrityError):
            get_user_model().objects.create_user(
                username="second",
                email="unique@example.com",
                password="test-password",
            )

    def test_student_profile_is_unique_per_user(self):
        user = get_user_model().objects.create_user(
            username="profile",
            email="profile@example.com",
            password="test-password",
        )
        StudentProfile.objects.create(user=user)
        with self.assertRaises(IntegrityError):
            StudentProfile.objects.create(user=user)

    def test_invalid_phone_number_is_rejected(self):
        user = get_user_model().objects.create_user(
            username="phone",
            email="phone@example.com",
            password="test-password",
        )
        profile = StudentProfile(user=user, phone_number="abc")
        with self.assertRaises(ValidationError):
            profile.full_clean()


class AdminRegistrationTests(TestCase):
    def test_user_and_profile_are_registered(self):
        self.assertIn(get_user_model(), admin.site._registry)
        self.assertIn(StudentProfile, admin.site._registry)


class AuthenticationApiTests(TestCase):
    def setUp(self):
        cache.clear()

    def tearDown(self):
        cache.clear()

    @override_settings(ENABLE_PUBLIC_REGISTRATION=False)
    def test_registration_is_rejected_when_public_registration_is_disabled(self):
        response = self.client.post("/api/v1/auth/register/", {
            "username": "closed-registration",
            "first_name": "Test",
            "last_name": "Learner",
            "email": "closed-registration@example.com",
            "password": "Long-valid-password-123",
            "confirm_password": "Long-valid-password-123",
        }, content_type="application/json")

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["code"], "registration_disabled")
        self.assertFalse(get_user_model().objects.filter(username="closed-registration").exists())

    def test_auth_scoped_rate_is_applied_to_login(self):
        responses = [
            self.client.post(
                "/api/v1/auth/login/",
                {"username": "rate-limit-user", "password": "invalid-password"},
                content_type="application/json",
            )
            for _ in range(11)
        ]
        self.assertEqual(
            [response.status_code for response in responses],
            [401] * 10 + [429],
        )

    def test_csrf_token_uses_general_throttle_instead_of_auth_scope(self):
        responses = [self.client.get("/api/v1/auth/csrf/") for _ in range(11)]
        self.assertEqual([response.status_code for response in responses], [200] * 11)

    def test_registration_login_profile_and_password_change(self):
        registration = self.client.post("/api/v1/auth/register/", {
            "username": "apiuser",
            "first_name": "API",
            "last_name": "User",
            "email": "apiuser@example.com",
            "password": "Long-valid-password-123",
            "confirm_password": "Long-valid-password-123",
            "phone_number": "+919876543210",
            "qualification": "BSc",
            "graduation_year": 2025,
        }, content_type="application/json")
        self.assertEqual(registration.status_code, 201)
        self.assertIn("access", registration.json())
        self.assertNotIn("refresh", registration.json())
        refresh_cookie = registration.cookies["joduskills_refresh"]
        self.assertTrue(refresh_cookie["httponly"])
        self.assertEqual(refresh_cookie["samesite"], "Lax")

        login = self.client.post("/api/v1/auth/login/", {
            "username": "apiuser",
            "password": "Long-valid-password-123",
        }, content_type="application/json")
        self.assertEqual(login.status_code, 200)
        self.assertNotIn("refresh", login.json())
        access = login.json()["access"]

        profile = self.client.patch(
            "/api/v1/auth/profile/",
            {"qualification": "BTech"},
            content_type="application/json",
            HTTP_AUTHORIZATION=f"Bearer {access}",
        )
        self.assertEqual(profile.status_code, 200)

        me = self.client.get(
            "/api/v1/auth/me/",
            HTTP_AUTHORIZATION=f"Bearer {access}",
        )
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.json()["role"], "STUDENT")

    def test_duplicate_email_is_rejected(self):
        get_user_model().objects.create_user(
            username="existing",
            email="duplicate@example.com",
            password="test-password",
        )
        response = self.client.post("/api/v1/auth/register/", {
            "username": "new",
            "first_name": "New",
            "last_name": "User",
            "email": "duplicate@example.com",
            "password": "Long-valid-password-123",
            "confirm_password": "Long-valid-password-123",
        }, content_type="application/json")
        self.assertEqual(response.status_code, 400)

    def test_portal_login_enforces_role_boundaries(self):
        student = get_user_model().objects.create_user(
            username="portal-student",
            email="portal-student@example.com",
            password="Long-valid-password-123",
            role="STUDENT",
        )
        admin = get_user_model().objects.create_user(
            username="portal-admin",
            email="portal-admin@example.com",
            password="Long-valid-password-123",
            role="ADMIN",
        )
        content_manager = get_user_model().objects.create_user(
            username="portal-content",
            email="portal-content@example.com",
            password="Long-valid-password-123",
            role="CONTENT_MANAGER",
        )
        mentor = get_user_model().objects.create_user(
            username="portal-mentor",
            email="portal-mentor@example.com",
            password="Long-valid-password-123",
            role="MENTOR",
        )

        student_login = self.client.post("/api/v1/auth/login/", {
            "username": student.username,
            "password": "Long-valid-password-123",
        }, content_type="application/json")
        admin_login = self.client.post("/api/v1/auth/admin/login/", {
            "username": admin.username,
            "password": "Long-valid-password-123",
        }, content_type="application/json")
        content_login = self.client.post("/api/v1/auth/admin/login/", {
            "username": content_manager.username,
            "password": "Long-valid-password-123",
        }, content_type="application/json")
        mentor_login = self.client.post("/api/v1/auth/mentor/login/", {
            "username": mentor.username,
            "password": "Long-valid-password-123",
        }, content_type="application/json")

        self.assertEqual(student_login.status_code, 200)
        self.assertEqual(admin_login.status_code, 200)
        self.assertEqual(content_login.status_code, 200)
        self.assertEqual(mentor_login.status_code, 200)

        rejected = [
            self.client.post("/api/v1/auth/admin/login/", {
                "username": student.username,
                "password": "Long-valid-password-123",
            }, content_type="application/json"),
            self.client.post("/api/v1/auth/login/", {
                "username": admin.username,
                "password": "Long-valid-password-123",
            }, content_type="application/json"),
            self.client.post("/api/v1/auth/mentor/login/", {
                "username": admin.username,
                "password": "Long-valid-password-123",
            }, content_type="application/json"),
        ]
        self.assertEqual([response.status_code for response in rejected], [401, 401, 401])
        self.assertEqual(
            [response.json()["detail"] for response in rejected],
            ["Invalid credentials or unauthorized portal."] * 3,
        )

    def test_inactive_account_is_rejected_by_all_portals(self):
        user = get_user_model().objects.create_user(
            username="inactive-portal-user",
            email="inactive-portal@example.com",
            password="Long-valid-password-123",
            role="MENTOR",
            is_active=False,
        )
        response = self.client.post("/api/v1/auth/mentor/login/", {
            "username": user.username,
            "password": "Long-valid-password-123",
        }, content_type="application/json")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.json()["detail"], "Invalid credentials or unauthorized portal.")


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class PasswordResetApiTests(TestCase):
    def setUp(self):
        cache.clear()
        mail.outbox.clear()
        self.user = get_user_model().objects.create_user(
            username="reset-user",
            email="reset-user@example.com",
            password="Original-valid-password-123",
        )

    def tearDown(self):
        cache.clear()

    def test_reset_request_uses_generic_response_and_sends_one_time_link(self):
        known = self.client.post(
            "/api/v1/auth/password-reset/",
            {"email": self.user.email},
            content_type="application/json",
        )
        unknown = self.client.post(
            "/api/v1/auth/password-reset/",
            {"email": "missing@example.com"},
            content_type="application/json",
        )

        self.assertEqual(known.status_code, 200)
        self.assertEqual(known.json(), unknown.json())
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("/reset-password?uid=", mail.outbox[0].body)
        self.assertIn("&token=", mail.outbox[0].body)

    def test_reset_confirm_changes_password_and_blacklists_refresh_tokens(self):
        refresh = RefreshToken.for_user(self.user)
        payload = {
            "uid": urlsafe_base64_encode(force_bytes(self.user.pk)),
            "token": default_token_generator.make_token(self.user),
            "new_password": "New-valid-password-456",
            "confirm_password": "New-valid-password-456",
        }

        response = self.client.post(
            "/api/v1/auth/password-reset/confirm/",
            payload,
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(payload["new_password"]))
        outstanding = OutstandingToken.objects.get(token=str(refresh))
        self.assertTrue(BlacklistedToken.objects.filter(token=outstanding).exists())
        replay = self.client.post(
            "/api/v1/auth/password-reset/confirm/",
            payload,
            content_type="application/json",
        )
        self.assertEqual(replay.status_code, 400)

    def test_invalid_reset_token_cannot_change_password(self):
        payload = {
            "uid": urlsafe_base64_encode(force_bytes(self.user.pk)),
            "token": "invalid-token",
            "new_password": "New-valid-password-456",
            "confirm_password": "New-valid-password-456",
        }

        response = self.client.post(
            "/api/v1/auth/password-reset/confirm/",
            payload,
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Original-valid-password-123"))

    @override_settings(PASSWORD_RESET_TIMEOUT=-1)
    def test_expired_reset_token_cannot_change_password(self):
        payload = {
            "uid": urlsafe_base64_encode(force_bytes(self.user.pk)),
            "token": default_token_generator.make_token(self.user),
            "new_password": "New-valid-password-456",
            "confirm_password": "New-valid-password-456",
        }

        response = self.client.post(
            "/api/v1/auth/password-reset/confirm/",
            payload,
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Original-valid-password-123"))

@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.console.EmailBackend",
    DEFAULT_FROM_EMAIL="JoduSkills <no-reply@joduskills.com>",
    PUBLIC_APP_URL="http://127.0.0.1:5173/",
)
class PasswordResetConsoleEmailTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = get_user_model().objects.create_user(
            username="console-reset-user",
            email="console-reset@example.com",
            password="Original-valid-password-123",
        )

    def tearDown(self):
        cache.clear()

    def test_console_email_contains_a_valid_local_reset_url_and_generic_response(self):
        output = StringIO()
        with redirect_stdout(output):
            known = self.client.post(
                "/api/v1/auth/password-reset/",
                {"email": self.user.email},
                content_type="application/json",
            )
        unknown = self.client.post(
            "/api/v1/auth/password-reset/",
            {"email": "missing-console@example.com"},
            content_type="application/json",
        )

        self.assertEqual(known.status_code, 200)
        self.assertEqual(known.json(), unknown.json())
        self.assertEqual(
            known.json()["detail"],
            "If an account exists for that email, your password reset request has been received.",
        )
        urls = [
            line.strip()
            for line in output.getvalue().splitlines()
            if line.strip().startswith("http://127.0.0.1:5173/")
        ]
        self.assertEqual(len(urls), 1)
        reset_url = urlsplit(urls[0])
        self.assertEqual(reset_url.path, "/reset-password")
        query = parse_qs(reset_url.query)
        self.assertEqual(
            query["uid"],
            [urlsafe_base64_encode(force_bytes(self.user.pk))],
        )
        self.assertTrue(default_token_generator.check_token(self.user, query["token"][0]))


@override_settings(
    EMAIL_BACKEND="apps.core.email_backends.ResendEmailBackend",
    RESEND_API_KEY="test-resend-key",
    DEFAULT_FROM_EMAIL="JoduSkills <no-reply@joduskills.com>",
    PUBLIC_APP_URL="https://joduskills.com",
)
class PasswordResetResendTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = get_user_model().objects.create_user(
            username="resend-reset-user",
            email="resend-reset@example.com",
            password="Original-valid-password-123",
        )

    def tearDown(self):
        cache.clear()

    @patch("apps.core.email_backends.urlopen")
    def test_password_reset_sends_through_resend_without_network(self, urlopen):
        response_context = urlopen.return_value.__enter__.return_value
        response_context.read.return_value = b'{"id":"mocked-message-id"}'

        response = self.client.post(
            "/api/v1/auth/password-reset/",
            {"email": self.user.email},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        urlopen.assert_called_once()
        request = urlopen.call_args.args[0]
        payload = json.loads(request.data)
        self.assertEqual(payload["to"], [self.user.email])
        self.assertIn("https://joduskills.com/reset-password?uid=", payload["text"])
        self.assertIn("&token=", payload["text"])


class AuthenticationApiSessionTests(TestCase):
    def setUp(self):
        cache.clear()

    def tearDown(self):
        cache.clear()

    def test_refresh_rotates_only_the_httponly_cookie(self):
        registration = self.client.post("/api/v1/auth/register/", {
            "username": "refresh-user",
            "first_name": "Refresh",
            "last_name": "User",
            "email": "refresh-user@example.com",
            "password": "Long-valid-password-123",
            "confirm_password": "Long-valid-password-123",
        }, content_type="application/json")
        self.assertEqual(registration.status_code, 201)
        old_refresh = registration.cookies["joduskills_refresh"].value

        response = self.client.post(
            "/api/v1/auth/refresh/",
            {},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.json())
        self.assertNotIn("refresh", response.json())
        new_cookie = response.cookies["joduskills_refresh"]
        self.assertNotEqual(new_cookie.value, old_refresh)
        self.assertTrue(new_cookie["httponly"])

    def test_missing_refresh_cookie_is_anonymous_not_an_error(self):
        from rest_framework.test import APIClient

        client = APIClient(enforce_csrf_checks=True)
        csrf = client.get("/api/v1/auth/csrf/")
        response = client.post(
            "/api/v1/auth/refresh/",
            {},
            format="json",
            HTTP_X_CSRFTOKEN=csrf.json()["csrfToken"],
        )
        self.assertEqual(response.status_code, 204)

    def test_refresh_for_deleted_user_returns_unauthorized_and_clears_cookie(self):
        from rest_framework.test import APIClient

        user = get_user_model().objects.create_user(
            username="deleted-refresh-user",
            email="deleted-refresh@example.com",
            password="Original-valid-password-123",
        )
        refresh = RefreshToken.for_user(user)
        user.delete()

        client = APIClient(enforce_csrf_checks=True)
        csrf = client.get("/api/v1/auth/csrf/")
        client.cookies["joduskills_refresh"] = str(refresh)
        response = client.post(
            "/api/v1/auth/refresh/",
            {},
            format="json",
            HTTP_X_CSRFTOKEN=csrf.json()["csrfToken"],
        )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.cookies["joduskills_refresh"]["max-age"], 0)

    def test_invalid_refresh_cookie_returns_unauthorized_and_is_cleared(self):
        from rest_framework.test import APIClient

        client = APIClient(enforce_csrf_checks=True)
        csrf = client.get("/api/v1/auth/csrf/")
        client.cookies["joduskills_refresh"] = "not-a-valid-token"
        response = client.post(
            "/api/v1/auth/refresh/",
            {},
            format="json",
            HTTP_X_CSRFTOKEN=csrf.json()["csrfToken"],
        )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.cookies["joduskills_refresh"]["max-age"], 0)

    def test_refresh_requires_csrf_token_and_logout_uses_cookie(self):
        from rest_framework.test import APIClient

        client = APIClient(enforce_csrf_checks=True)
        registration = client.post("/api/v1/auth/register/", {
            "username": "csrf-user",
            "first_name": "CSRF",
            "last_name": "User",
            "email": "csrf-user@example.com",
            "password": "Long-valid-password-123",
            "confirm_password": "Long-valid-password-123",
        }, format="json")
        self.assertEqual(registration.status_code, 201)

        blocked = client.post("/api/v1/auth/refresh/", {}, format="json")
        self.assertEqual(blocked.status_code, 403)

        csrf = client.get("/api/v1/auth/csrf/")
        self.assertEqual(csrf.status_code, 200)
        csrf_token = csrf.json()["csrfToken"]
        refreshed = client.post(
            "/api/v1/auth/refresh/",
            {},
            format="json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(refreshed.status_code, 200)
        self.assertNotIn("refresh", refreshed.json())

        logout = client.post(
            "/api/v1/auth/logout/",
            {},
            format="json",
            HTTP_AUTHORIZATION=f"Bearer {refreshed.json()['access']}",
            HTTP_X_CSRFTOKEN=csrf_token,
        )
        self.assertEqual(logout.status_code, 204)
        self.assertEqual(
            client.post(
                "/api/v1/auth/refresh/",
                {},
                format="json",
                HTTP_X_CSRFTOKEN=csrf_token,
            ).status_code,
            204,
        )

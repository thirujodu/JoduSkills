from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase, override_settings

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

    def test_auth_scoped_rate_is_applied_to_authentication_endpoints(self):
        responses = [self.client.get("/api/v1/auth/csrf/") for _ in range(11)]
        self.assertEqual(
            [response.status_code for response in responses],
            [200] * 10 + [429],
        )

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

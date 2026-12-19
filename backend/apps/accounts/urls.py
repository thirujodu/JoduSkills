from django.urls import path
from .views import (
    AdminLoginView, ChangePasswordView, LoginView, LogoutView, MeView,
    MentorLoginView,
    ProfileView, RefreshView, RegisterView, CsrfTokenView,
    PasswordResetConfirmView, PasswordResetRequestView,
)

urlpatterns = [
    path("register/", RegisterView.as_view(), name="auth-register"),
    path("login/", LoginView.as_view(), name="auth-login"),
    path("admin/login/", AdminLoginView.as_view(), name="auth-admin-login"),
    path("mentor/login/", MentorLoginView.as_view(), name="auth-mentor-login"),
    path("csrf/", CsrfTokenView.as_view(), name="auth-csrf"),
    path("refresh/", RefreshView.as_view(), name="auth-refresh"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("me/", MeView.as_view(), name="auth-me"),
    path("profile/", ProfileView.as_view(), name="auth-profile"),
    path("change-password/", ChangePasswordView.as_view(), name="auth-change-password"),
    path("password-reset/", PasswordResetRequestView.as_view(), name="auth-password-reset"),
    path("password-reset/confirm/", PasswordResetConfirmView.as_view(), name="auth-password-reset-confirm"),
]

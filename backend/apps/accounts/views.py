from django.conf import settings
from django.contrib.auth import get_user_model, update_session_auth_hash
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.middleware.csrf import get_token
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, ScopedRateThrottle, UserRateThrottle
from rest_framework.views import APIView
from rest_framework import serializers
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import StudentProfile
from .serializers import (
    ChangePasswordSerializer,
    LoginSerializer,
    PortalLoginSerializer,
    MeSerializer,
    StudentProfileSerializer,
    StudentRegistrationSerializer,
)
from apps.core.notifications import send_user_notification

User = get_user_model()


class AuthScopedThrottleMixin:
    throttle_classes = [AnonRateThrottle, UserRateThrottle, ScopedRateThrottle]
    throttle_scope = "auth"


class RegisterView(AuthScopedThrottleMixin, generics.CreateAPIView):
    serializer_class = StudentRegistrationSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        if not settings.ENABLE_PUBLIC_REGISTRATION:
            return Response(
                {
                    "detail": "Public registration is not available yet.",
                    "code": "registration_disabled",
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        response = Response(
            {
                "user": MeSerializer(user).data,
                "access": str(refresh.access_token),
            },
            status=status.HTTP_201_CREATED,
        )
        response.set_cookie(
            "joduskills_refresh",
            str(refresh),
            httponly=True,
            secure=not settings.DEBUG,
            samesite="Lax",
            max_age=7 * 24 * 60 * 60,
        )
        return response


class LoginView(AuthScopedThrottleMixin, TokenObtainPairView):
    serializer_class = PortalLoginSerializer
    permission_classes = [AllowAny]
    allowed_roles = {User.Role.STUDENT}

    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        if response.status_code == 200:
            refresh = response.data.pop("refresh")
            response.set_cookie(
                "joduskills_refresh",
                refresh,
                httponly=True,
                secure=not settings.DEBUG,
                samesite="Lax",
                max_age=7 * 24 * 60 * 60,
            )
        return response


class AdminLoginView(LoginView):
    serializer_class = PortalLoginSerializer
    allowed_roles = {User.Role.ADMIN, User.Role.CONTENT_MANAGER}


class MentorLoginView(LoginView):
    serializer_class = PortalLoginSerializer
    allowed_roles = {User.Role.MENTOR}


class CsrfTokenView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response({"csrfToken": get_token(request)})


@method_decorator(csrf_protect, name="dispatch")
class RefreshView(AuthScopedThrottleMixin, APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        refresh_token = request.COOKIES.get("joduskills_refresh")
        if not refresh_token:
            response = Response(status=status.HTTP_204_NO_CONTENT)
            response.delete_cookie("joduskills_refresh")
            return response
        serializer = TokenRefreshSerializer(data={"refresh": refresh_token})
        try:
            serializer.is_valid(raise_exception=True)
        except (InvalidToken, TokenError, User.DoesNotExist):
            response = Response(status=status.HTTP_401_UNAUTHORIZED)
            response.delete_cookie("joduskills_refresh")
            return response
        data = serializer.validated_data.copy()
        rotated_refresh = data.pop("refresh", None)
        response = Response(data)
        if rotated_refresh:
            response.set_cookie(
                "joduskills_refresh",
                rotated_refresh,
                httponly=True,
                secure=not settings.DEBUG,
                samesite="Lax",
                max_age=7 * 24 * 60 * 60,
            )
        return response


class LogoutView(AuthScopedThrottleMixin, APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh = request.COOKIES.get("joduskills_refresh")
        if not refresh:
            return Response({"detail": "A refresh token is required."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            RefreshToken(refresh).blacklist()
        except TokenError:
            return Response({"detail": "Invalid or expired refresh token."}, status=status.HTTP_400_BAD_REQUEST)
        response = Response(status=status.HTTP_204_NO_CONTENT)
        response.delete_cookie("joduskills_refresh")
        return response


class MeView(generics.RetrieveUpdateAPIView):
    serializer_class = MeSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = StudentProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        profile, _ = StudentProfile.objects.get_or_create(user=self.request.user)
        return profile


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = request.user
        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])
        update_session_auth_hash(request, user)
        return Response({"detail": "Password changed successfully."})


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True, trim_whitespace=False)
    confirm_password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})
        user = self.context["user"]
        try:
            validate_password(attrs["new_password"], user)
        except DjangoValidationError as error:
            raise serializers.ValidationError({"new_password": error.messages}) from error
        return attrs


class PasswordResetRequestView(AuthScopedThrottleMixin, APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = User.objects.normalize_email(serializer.validated_data["email"])
        user = User.objects.filter(email__iexact=email, is_active=True).first()
        if user:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            reset_url = (
                f"{settings.PUBLIC_APP_URL.rstrip('/')}/reset-password"
                f"?uid={uid}&token={token}"
            )
            send_user_notification(
                user,
                "Reset your JoduSkills password",
                (
                    "We received a request to reset your JoduSkills password.\n\n"
                    f"Use this secure, one-time link within one hour:\n{reset_url}\n\n"
                    "If you did not request this, you can ignore this email."
                ),
                "password_reset",
            )
        return Response({
            "detail": "If an account exists for that email, your password reset request has been received.",
        })


class PasswordResetConfirmView(AuthScopedThrottleMixin, APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        raw_uid = request.data.get("uid", "")
        try:
            user_id = force_str(urlsafe_base64_decode(raw_uid))
            user = User.objects.get(pk=user_id, is_active=True)
        except (TypeError, ValueError, UnicodeDecodeError, User.DoesNotExist):
            return Response({"detail": "This password reset link is invalid or expired."}, status=400)

        token = request.data.get("token", "")
        if not isinstance(token, str):
            return Response({"detail": "This password reset link is invalid or expired."}, status=400)
        if not default_token_generator.check_token(user, token):
            return Response({"detail": "This password reset link is invalid or expired."}, status=400)
        serializer = PasswordResetConfirmSerializer(
            data=request.data,
            context={"user": user},
        )
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            user.set_password(serializer.validated_data["new_password"])
            user.save(update_fields=["password"])
            for outstanding in OutstandingToken.objects.filter(user=user):
                BlacklistedToken.objects.get_or_create(token=outstanding)
        return Response({"detail": "Your password has been reset. Please sign in with your new password."})

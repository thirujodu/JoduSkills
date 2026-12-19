from datetime import datetime

from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import StudentProfile, User


class StudentRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    confirm_password = serializers.CharField(write_only=True, trim_whitespace=False)
    phone_number = serializers.CharField(required=False, allow_blank=True)
    qualification = serializers.CharField(required=False, allow_blank=True)
    graduation_year = serializers.IntegerField(required=False, allow_null=True)
    college_name = serializers.CharField(required=False, allow_blank=True)

    class Meta:
        model = User
        fields = (
            "username", "first_name", "last_name", "email", "password",
            "confirm_password", "phone_number", "qualification",
            "graduation_year", "college_name",
        )

    def validate_email(self, value):
        email = User.objects.normalize_email(value)
        if User.objects.filter(email__iexact=email).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return email

    def validate_graduation_year(self, value):
        if value is not None and not 1950 <= value <= datetime.now().year + 8:
            raise serializers.ValidationError("Enter a plausible graduation year.")
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})
        validate_password(attrs["password"])
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        profile_fields = {
            "phone_number": validated_data.pop("phone_number", ""),
            "qualification": validated_data.pop("qualification", ""),
            "graduation_year": validated_data.pop("graduation_year", None),
            "college_name": validated_data.pop("college_name", ""),
        }
        validated_data.pop("confirm_password")
        password = validated_data.pop("password")
        user = User.objects.create_user(
            role=User.Role.STUDENT,
            is_staff=False,
            is_superuser=False,
            password=password,
            **validated_data,
        )
        StudentProfile.objects.create(user=user, **profile_fields)
        return user


class LoginSerializer(TokenObtainPairSerializer):
    username_field = "username"


class PortalLoginSerializer(LoginSerializer):
    def validate(self, attrs):
        allowed_roles = getattr(self.context.get("view"), "allowed_roles", set())
        try:
            data = super().validate(attrs)
        except AuthenticationFailed:
            raise AuthenticationFailed("Invalid credentials or unauthorized portal.") from None
        if not self.user.is_active or self.user.role not in allowed_roles:
            raise AuthenticationFailed("Invalid credentials or unauthorized portal.")
        return data


class StudentProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentProfile
        fields = (
            "phone_number", "qualification", "graduation_year",
            "college_name", "profile_image", "bio", "city", "state", "country",
        )


class MeSerializer(serializers.ModelSerializer):
    profile = StudentProfileSerializer(source="student_profile", required=False)

    class Meta:
        model = User
        fields = (
            "id", "username", "first_name", "last_name", "email",
            "role", "date_joined", "profile",
        )
        read_only_fields = ("id", "username", "email", "role", "date_joined")

    @transaction.atomic
    def update(self, instance, validated_data):
        profile_data = validated_data.pop("student_profile", None)
        instance = super().update(instance, validated_data)
        if profile_data is not None:
            profile, _ = StudentProfile.objects.get_or_create(user=instance)
            for field, value in profile_data.items():
                setattr(profile, field, value)
            profile.full_clean()
            profile.save()
        return instance


class ChangePasswordSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        user = self.context["request"].user
        if not user.check_password(attrs["current_password"]):
            raise serializers.ValidationError({"current_password": "Current password is incorrect."})
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})
        validate_password(attrs["new_password"], user)
        return attrs

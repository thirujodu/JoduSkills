from rest_framework.permissions import BasePermission, IsAuthenticated

from apps.accounts.models import User


class IsStudent(IsAuthenticated):
    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.user.role == User.Role.STUDENT


class IsMentor(IsAuthenticated):
    def has_permission(self, request, view):
        return (
            super().has_permission(request, view)
            and request.user.role == User.Role.MENTOR
            and hasattr(request.user, "mentor_profile")
        )

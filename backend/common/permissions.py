
from rest_framework.permissions import BasePermission

from accounts.models import HospitalMembership


class IsPlatformAdmin(BasePermission):
    """
    Only Django superusers can access platform-wide resources.
    """

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_superuser
        )


class IsHospitalMember(BasePermission):
    """
    Allows users who have an active hospital membership.
    """

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        if request.user.is_superuser:
            return True

        return HospitalMembership.objects.filter(
            user=request.user,
            status=HospitalMembership.Status.ACTIVE
        ).exists()


class IsHospitalAdminOrReadOnly(BasePermission):
    """
    Allows read access to any active hospital member,
    but write access only to Platform Admin or Hospital Admin.
    """

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_superuser:
            return True
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return HospitalMembership.objects.filter(
                user=request.user,
                status=HospitalMembership.Status.ACTIVE,
            ).exists()
        return HospitalMembership.objects.filter(
            user=request.user,
            role=HospitalMembership.Role.HOSPITAL_ADMIN,
            status=HospitalMembership.Status.ACTIVE,
        ).exists()

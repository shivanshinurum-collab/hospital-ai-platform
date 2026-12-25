
from rest_framework.exceptions import PermissionDenied

from accounts.models import HospitalMembership


def get_user_hospital_ids(user):
    """
    Return hospital IDs accessible to the authenticated user.
    """

    if not user or not user.is_authenticated:
        raise PermissionDenied("Authentication required.")

    if user.is_superuser:
        return None  # Platform Admin can access all hospitals.

    return HospitalMembership.objects.filter(
        user=user,
        status=HospitalMembership.Status.ACTIVE
    ).values_list("hospital_id", flat=True)


def get_hospital_queryset(user, queryset):
    """
    Filter a hospital-related queryset based on user access.
    """

    hospital_ids = get_user_hospital_ids(user)

    if hospital_ids is None:
        return queryset

    if "hospital_id" not in [f.attname for f in queryset.model._meta.fields]:
        raise ValueError(
            f"{queryset.model.__name__} does not have a hospital_id field."
        )

    return queryset.filter(hospital_id__in=hospital_ids)


def check_hospital_access(user, hospital_id):
    """
    Verify whether a user can access a particular hospital.
    """

    hospital_ids = get_user_hospital_ids(user)

    if hospital_ids is None:
        return True

    if not HospitalMembership.objects.filter(
        user=user,
        hospital_id=hospital_id,
        status=HospitalMembership.Status.ACTIVE
    ).exists():
        raise PermissionDenied("You cannot access this hospital.")

    return True

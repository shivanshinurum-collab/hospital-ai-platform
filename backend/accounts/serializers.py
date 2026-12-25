from django.contrib.auth import get_user_model
from rest_framework import serializers

from .models import HospitalMembership

User = get_user_model()


class HospitalMembershipSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True)
    hospital_name = serializers.CharField(source="hospital.name", read_only=True)

    class Meta:
        model = HospitalMembership
        fields = [
            "id",
            "user",
            "user_email",
            "hospital",
            "hospital_name",
            "role",
            "status",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class UserMeSerializer(serializers.ModelSerializer):
    memberships = HospitalMembershipSerializer(
        source="hospital_memberships", many=True, read_only=True
    )

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "first_name",
            "last_name",
            "is_superuser",
            "is_active",
            "memberships",
        ]
        read_only_fields = fields

from rest_framework import serializers

from .models import Branch, Hospital, HospitalFAQ, HospitalService


class BranchSerializer(serializers.ModelSerializer):
    hospital_name = serializers.CharField(source="hospital.name", read_only=True)

    class Meta:
        model = Branch
        fields = [
            "id",
            "hospital",
            "hospital_name",
            "name",
            "address",
            "city",
            "state",
            "pincode",
            "contact_number",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class HospitalServiceSerializer(serializers.ModelSerializer):
    branch_name = serializers.CharField(source="branch.name", read_only=True, default=None)

    class Meta:
        model = HospitalService
        fields = [
            "id",
            "hospital",
            "branch",
            "branch_name",
            "name",
            "department",
            "description",
            "price",
            "is_available",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class HospitalFAQSerializer(serializers.ModelSerializer):
    class Meta:
        model = HospitalFAQ
        fields = ["id", "hospital", "category", "question", "answer", "is_active", "created_at"]
        read_only_fields = ["id", "created_at"]


class HospitalSerializer(serializers.ModelSerializer):
    branches = BranchSerializer(many=True, read_only=True)

    class Meta:
        model = Hospital
        fields = [
            "id",
            "name",
            "slug",
            "registration_number",
            "contact_email",
            "timezone",
            "status",
            "branches",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class HospitalServiceSerializer(serializers.ModelSerializer):
    branch_name = serializers.CharField(source="branch.name", read_only=True, default=None)

    class Meta:
        model = HospitalService
        fields = [
            "id",
            "hospital",
            "branch",
            "branch_name",
            "name",
            "department",
            "description",
            "price",
            "is_available",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]


class HospitalFAQSerializer(serializers.ModelSerializer):
    class Meta:
        model = HospitalFAQ
        fields = ["id", "hospital", "category", "question", "answer", "is_active", "created_at"]
        read_only_fields = ["id", "created_at"]

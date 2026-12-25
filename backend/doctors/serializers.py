from rest_framework import serializers

from tenants.models import Branch

from .models import Doctor, DoctorBranch, DoctorLeave, DoctorSchedule, Specialization


class SpecializationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Specialization
        fields = ["id", "name", "description", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]


class DoctorBranchSerializer(serializers.ModelSerializer):
    branch_name = serializers.CharField(source="branch.name", read_only=True)

    class Meta:
        model = DoctorBranch
        fields = ["id", "branch", "branch_name", "is_active", "created_at"]
        read_only_fields = ["id", "created_at"]


class DoctorScheduleSerializer(serializers.ModelSerializer):
    branch_name = serializers.CharField(source="branch.name", read_only=True)
    day_name = serializers.CharField(source="get_day_of_week_display", read_only=True)

    class Meta:
        model = DoctorSchedule
        fields = [
            "id",
            "doctor",
            "branch",
            "branch_name",
            "day_of_week",
            "day_name",
            "start_time",
            "end_time",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "doctor", "created_at", "updated_at"]

    def validate(self, attrs):
        start_time = attrs.get("start_time")
        end_time = attrs.get("end_time")
        if start_time and end_time and start_time >= end_time:
            raise serializers.ValidationError("end_time must be after start_time.")
        return attrs


class DoctorLeaveSerializer(serializers.ModelSerializer):
    branch_name = serializers.CharField(source="branch.name", read_only=True, default=None)

    class Meta:
        model = DoctorLeave
        fields = [
            "id",
            "doctor",
            "branch",
            "branch_name",
            "start_date",
            "end_date",
            "reason",
            "created_at",
        ]
        read_only_fields = ["id", "doctor", "created_at"]

    def validate(self, attrs):
        start_date = attrs.get("start_date")
        end_date = attrs.get("end_date")
        if start_date and end_date and start_date > end_date:
            raise serializers.ValidationError("end_date must be on or after start_date.")
        return attrs


class DoctorSerializer(serializers.ModelSerializer):
    specialization_name = serializers.CharField(source="specialization.name", read_only=True)
    hospital_name = serializers.CharField(source="hospital.name", read_only=True)
    branches = DoctorBranchSerializer(source="doctor_branches", many=True, read_only=True)

    class Meta:
        model = Doctor
        fields = [
            "id",
            "hospital",
            "hospital_name",
            "full_name",
            "qualification",
            "specialization",
            "specialization_name",
            "experience_years",
            "consultation_fee",
            "appointment_duration",
            "bio",
            "profile_image",
            "contact_number",
            "email",
            "is_active",
            "branches",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class AssignBranchesSerializer(serializers.Serializer):
    branch_ids = serializers.ListField(
        child=serializers.UUIDField(),
        allow_empty=False,
    )

    def validate_branch_ids(self, value):
        doctor = self.context["doctor"]
        branches = Branch.objects.filter(id__in=value, hospital=doctor.hospital)
        if branches.count() != len(set(value)):
            raise serializers.ValidationError(
                "One or more branches do not exist or do not belong to this doctor's hospital."
            )
        return value

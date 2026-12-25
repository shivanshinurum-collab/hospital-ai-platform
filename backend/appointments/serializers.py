from zoneinfo import ZoneInfo

from rest_framework import serializers

from .models import Appointment


class AppointmentSerializer(serializers.ModelSerializer):
    doctor_name = serializers.CharField(source="doctor.full_name", read_only=True)
    patient_name = serializers.CharField(source="patient.full_name", read_only=True)
    patient_phone = serializers.CharField(source="patient.phone_number", read_only=True)
    branch_name = serializers.CharField(source="branch.name", read_only=True)
    hospital_name = serializers.CharField(source="hospital.name", read_only=True)
    local_start_time = serializers.SerializerMethodField()
    local_end_time = serializers.SerializerMethodField()

    class Meta:
        model = Appointment
        fields = [
            "id",
            "hospital",
            "hospital_name",
            "branch",
            "branch_name",
            "doctor",
            "doctor_name",
            "patient",
            "patient_name",
            "patient_phone",
            "start_time",
            "end_time",
            "local_start_time",
            "local_end_time",
            "status",
            "booking_source",
            "reason",
            "cancellation_reason",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "end_time", "status", "cancellation_reason", "created_at", "updated_at"]

    def get_local_start_time(self, obj):
        tz = ZoneInfo(obj.hospital.timezone or "Asia/Kolkata")
        return obj.start_time.astimezone(tz).isoformat()

    def get_local_end_time(self, obj):
        tz = ZoneInfo(obj.hospital.timezone or "Asia/Kolkata")
        return obj.end_time.astimezone(tz).isoformat()


class CancelAppointmentSerializer(serializers.Serializer):
    cancellation_reason = serializers.CharField(required=False, allow_blank=True, default="")


class RescheduleAppointmentSerializer(serializers.Serializer):
    start_time = serializers.DateTimeField()

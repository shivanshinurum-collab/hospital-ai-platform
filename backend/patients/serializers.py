from rest_framework import serializers

from .models import Patient, PatientMedicalProfile, normalize_phone_number


class PatientMedicalProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = PatientMedicalProfile
        fields = ["id", "blood_group", "allergies", "chronic_conditions", "notes", "updated_at"]
        read_only_fields = ["id", "updated_at"]


class PatientSerializer(serializers.ModelSerializer):
    medical_profile = PatientMedicalProfileSerializer(read_only=True)
    hospital_name = serializers.CharField(source="hospital.name", read_only=True)

    class Meta:
        model = Patient
        fields = [
            "id",
            "hospital",
            "hospital_name",
            "full_name",
            "phone_number",
            "normalized_phone_number",
            "date_of_birth",
            "gender",
            "email",
            "address",
            "medical_profile",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "normalized_phone_number", "created_at", "updated_at"]

    def validate(self, attrs):
        hospital = attrs.get("hospital") or (self.instance.hospital if self.instance else None)
        phone = attrs.get("phone_number") or (self.instance.phone_number if self.instance else None)
        if hospital and phone:
            normalized = normalize_phone_number(phone)
            qs = Patient.objects.filter(hospital=hospital, normalized_phone_number=normalized)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    {"phone_number": "A patient with this phone number already exists in this hospital."}
                )
        return attrs

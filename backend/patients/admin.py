from django.contrib import admin

from .models import Patient, PatientMedicalProfile


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ("full_name", "hospital", "phone_number", "normalized_phone_number", "created_at")
    list_filter = ("hospital", "gender")
    search_fields = ("full_name", "phone_number", "normalized_phone_number", "email")


@admin.register(PatientMedicalProfile)
class PatientMedicalProfileAdmin(admin.ModelAdmin):
    list_display = ("patient", "blood_group", "updated_at")

from django.contrib import admin

from .models import Doctor, DoctorBranch, DoctorLeave, DoctorSchedule, Specialization


@admin.register(Specialization)
class SpecializationAdmin(admin.ModelAdmin):
    list_display = ("name", "created_at")
    search_fields = ("name",)


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ("full_name", "hospital", "specialization", "consultation_fee", "is_active")
    list_filter = ("hospital", "specialization", "is_active")
    search_fields = ("full_name", "email", "contact_number")


@admin.register(DoctorBranch)
class DoctorBranchAdmin(admin.ModelAdmin):
    list_display = ("doctor", "branch", "is_active")
    list_filter = ("is_active", "branch__hospital")


@admin.register(DoctorSchedule)
class DoctorScheduleAdmin(admin.ModelAdmin):
    list_display = ("doctor", "branch", "day_of_week", "start_time", "end_time", "is_active")
    list_filter = ("day_of_week", "is_active")


@admin.register(DoctorLeave)
class DoctorLeaveAdmin(admin.ModelAdmin):
    list_display = ("doctor", "branch", "start_date", "end_date", "reason")
    list_filter = ("start_date",)

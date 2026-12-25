from django.contrib import admin

from .models import Appointment


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ("patient", "doctor", "branch", "start_time", "status", "booking_source")
    list_filter = ("hospital", "status", "booking_source", "start_time")
    search_fields = ("patient__full_name", "doctor__full_name")

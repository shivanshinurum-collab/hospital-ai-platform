import uuid

from django.db import models
from django.db.models import Q

from doctors.models import Doctor
from patients.models import Patient
from tenants.models import Branch, Hospital


class AppointmentStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    CONFIRMED = "confirmed", "Confirmed"
    CANCELLED = "cancelled", "Cancelled"
    COMPLETED = "completed", "Completed"
    NO_SHOW = "no_show", "No Show"


class BookingSource(models.TextChoices):
    AI_VOICE = "ai_voice", "AI Voice"
    RECEPTIONIST = "receptionist", "Receptionist"
    DASHBOARD = "dashboard", "Dashboard"


class Appointment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    hospital = models.ForeignKey(
        Hospital,
        on_delete=models.CASCADE,
        related_name="appointments",
    )
    branch = models.ForeignKey(
        Branch,
        on_delete=models.CASCADE,
        related_name="appointments",
    )
    doctor = models.ForeignKey(
        Doctor,
        on_delete=models.CASCADE,
        related_name="appointments",
    )
    patient = models.ForeignKey(
        Patient,
        on_delete=models.CASCADE,
        related_name="appointments",
    )
    start_time = models.DateTimeField(db_index=True)
    end_time = models.DateTimeField()
    status = models.CharField(
        max_length=20,
        choices=AppointmentStatus.choices,
        default=AppointmentStatus.CONFIRMED,
    )
    booking_source = models.CharField(
        max_length=20,
        choices=BookingSource.choices,
        default=BookingSource.DASHBOARD,
    )
    reason = models.TextField(blank=True)
    cancellation_reason = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["start_time"]
        constraints = [
            models.UniqueConstraint(
                fields=["doctor", "start_time"],
                condition=Q(status__in=[AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED]),
                name="unique_active_doctor_slot",
            )
        ]

    def __str__(self):
        return f"{self.patient.full_name} with {self.doctor.full_name} at {self.start_time}"

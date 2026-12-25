from datetime import datetime, timedelta, timezone as dt_timezone
from zoneinfo import ZoneInfo

from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from doctors.models import Doctor, DoctorLeave, DoctorSchedule

from .models import Appointment, AppointmentStatus


def get_available_slots(doctor: Doctor, branch, target_date):
    """
    Generate available appointment slots for a doctor at a branch on target_date.
    Timestamps are returned in UTC and local hospital timezone.
    """
    if not doctor.is_active:
        return []

    # Check if doctor is on leave
    on_leave = DoctorLeave.objects.filter(
        doctor=doctor,
        start_date__lte=target_date,
        end_date__gte=target_date,
    ).filter(Q(branch__isnull=True) | Q(branch=branch)).exists()
    if on_leave:
        return []

    schedules = DoctorSchedule.objects.filter(
        doctor=doctor,
        branch=branch,
        day_of_week=target_date.weekday(),
        is_active=True,
    )
    if not schedules.exists():
        return []

    tz = ZoneInfo(doctor.hospital.timezone or "Asia/Kolkata")
    duration = timedelta(minutes=doctor.appointment_duration or 15)

    # Fetch existing active appointments for the day (broad UTC window)
    day_start_local = datetime.combine(target_date, datetime.min.time(), tzinfo=tz)
    day_end_local = datetime.combine(target_date, datetime.max.time(), tzinfo=tz)
    existing = list(
        Appointment.objects.filter(
            doctor=doctor,
            status__in=[AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED],
            start_time__lt=day_end_local.astimezone(dt_timezone.utc),
            end_time__gt=day_start_local.astimezone(dt_timezone.utc),
        ).values_list("start_time", "end_time")
    )

    slots = []
    for sched in schedules:
        current_local = datetime.combine(target_date, sched.start_time, tzinfo=tz)
        end_local = datetime.combine(target_date, sched.end_time, tzinfo=tz)

        while current_local + duration <= end_local:
            slot_start_utc = current_local.astimezone(dt_timezone.utc)
            slot_end_utc = (current_local + duration).astimezone(dt_timezone.utc)

            overlaps = any(
                ex_start < slot_end_utc and ex_end > slot_start_utc
                for ex_start, ex_end in existing
            )
            if not overlaps:
                slots.append({
                    "start_time_utc": slot_start_utc.isoformat(),
                    "end_time_utc": slot_end_utc.isoformat(),
                    "start_time_local": current_local.strftime("%H:%M"),
                    "end_time_local": (current_local + duration).strftime("%H:%M"),
                })
            current_local += duration

    return slots


def book_appointment_safely(*, hospital, branch, doctor, patient, start_time, booking_source, reason=""):
    """
    Book an appointment inside an atomic transaction with row-level locking
    on the doctor to prevent concurrent double-booking.
    """
    if start_time < timezone.now():
        raise ValidationError("Cannot book an appointment in the past.")
    if branch.hospital_id != hospital.id:
        raise ValidationError("Branch does not belong to the specified hospital.")
    if doctor.hospital_id != hospital.id:
        raise ValidationError("Doctor does not belong to the specified hospital.")
    if patient.hospital_id != hospital.id:
        raise ValidationError("Patient does not belong to the specified hospital.")

    duration = timedelta(minutes=doctor.appointment_duration or 15)
    end_time = start_time + duration

    with transaction.atomic():
        # Lock doctor row to serialize concurrent bookings for the same doctor
        Doctor.objects.select_for_update().get(pk=doctor.pk)

        conflict = Appointment.objects.filter(
            doctor=doctor,
            status__in=[AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED],
            start_time__lt=end_time,
            end_time__gt=start_time,
        ).exists()
        if conflict:
            raise ValidationError("This time slot is already booked.")

        return Appointment.objects.create(
            hospital=hospital,
            branch=branch,
            doctor=doctor,
            patient=patient,
            start_time=start_time,
            end_time=end_time,
            status=AppointmentStatus.CONFIRMED,
            booking_source=booking_source,
            reason=reason,
        )

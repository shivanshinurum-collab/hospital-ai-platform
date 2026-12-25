from datetime import date, time

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import HospitalMembership
from doctors.models import Doctor, DoctorSchedule, Specialization
from patients.models import Patient
from tenants.models import Branch, Hospital

User = get_user_model()


class AppointmentAPITests(APITestCase):
    def setUp(self):
        self.hospital = Hospital.objects.create(
            name="Apollo Hospital",
            slug="apollo",
            timezone="Asia/Kolkata",
        )
        self.branch = Branch.objects.create(
            hospital=self.hospital,
            name="Main Branch",
            address="123 MG Road",
            city="Delhi",
            state="Delhi",
            pincode="110001",
        )
        self.admin = User.objects.create_user(email="admin@apollo.com", password="password123")
        HospitalMembership.objects.create(
            user=self.admin,
            hospital=self.hospital,
            role=HospitalMembership.Role.HOSPITAL_ADMIN,
        )
        self.spec = Specialization.objects.create(name="General Medicine")
        self.doctor = Doctor.objects.create(
            hospital=self.hospital,
            full_name="Dr. Neha Gupta",
            specialization=self.spec,
            appointment_duration=30,
        )
        # Monday = 0 (2026-12-28 is a Monday)
        DoctorSchedule.objects.create(
            doctor=self.doctor,
            branch=self.branch,
            day_of_week=0,
            start_time=time(10, 0),
            end_time=time(11, 0),
        )
        self.patient = Patient.objects.create(
            hospital=self.hospital,
            full_name="Anil Kapoor",
            phone_number="9876543210",
        )

    def test_slots_booking_double_booking_reschedule_and_cancel(self):
        self.client.force_authenticate(user=self.admin)

        # 1. Check available slots for Monday 2026-12-28 (10:00-11:00, 30 min -> 2 slots)
        slots_resp = self.client.get(
            f"/api/v1/appointments/available-slots/?doctor={self.doctor.id}&branch={self.branch.id}&date=2026-12-28"
        )
        self.assertEqual(slots_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(slots_resp.data["slots"]), 2)
        slot_1 = slots_resp.data["slots"][0]
        slot_2 = slots_resp.data["slots"][1]

        # 2. Book slot 1
        book_resp = self.client.post(
            "/api/v1/appointments/",
            {
                "hospital": str(self.hospital.id),
                "branch": str(self.branch.id),
                "doctor": str(self.doctor.id),
                "patient": str(self.patient.id),
                "start_time": slot_1["start_time_utc"],
                "booking_source": "ai_voice",
                "reason": "Fever",
            },
            format="json",
        )
        self.assertEqual(book_resp.status_code, status.HTTP_201_CREATED)
        appt_id = book_resp.data["id"]

        # 3. Double-booking slot 1 must fail
        dup_resp = self.client.post(
            "/api/v1/appointments/",
            {
                "hospital": str(self.hospital.id),
                "branch": str(self.branch.id),
                "doctor": str(self.doctor.id),
                "patient": str(self.patient.id),
                "start_time": slot_1["start_time_utc"],
            },
            format="json",
        )
        self.assertEqual(dup_resp.status_code, status.HTTP_400_BAD_REQUEST)

        # 4. Reschedule to slot 2
        resched_resp = self.client.post(
            f"/api/v1/appointments/{appt_id}/reschedule/",
            {"start_time": slot_2["start_time_utc"]},
            format="json",
        )
        self.assertEqual(resched_resp.status_code, status.HTTP_200_OK)

        # 5. Cancel appointment
        cancel_resp = self.client.post(
            f"/api/v1/appointments/{appt_id}/cancel/",
            {"cancellation_reason": "Patient unavailable"},
            format="json",
        )
        self.assertEqual(cancel_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(cancel_resp.data["status"], "cancelled")

        # 6. Both slots are available again
        slots_after = self.client.get(
            f"/api/v1/appointments/available-slots/?doctor={self.doctor.id}&branch={self.branch.id}&date=2026-12-28"
        )
        self.assertEqual(len(slots_after.data["slots"]), 2)

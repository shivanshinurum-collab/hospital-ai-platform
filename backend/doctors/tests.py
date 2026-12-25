from datetime import date, time

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import HospitalMembership
from tenants.models import Branch, Hospital

from .models import Doctor, Specialization

User = get_user_model()


class DoctorAPITests(APITestCase):
    def setUp(self):
        self.hospital_a = Hospital.objects.create(name="Apollo Hospital", slug="apollo")
        self.hospital_b = Hospital.objects.create(name="Fortis Hospital", slug="fortis")

        self.branch_a1 = Branch.objects.create(
            hospital=self.hospital_a,
            name="Main Branch",
            address="123 MG Road",
            city="Delhi",
            state="Delhi",
            pincode="110001",
        )
        self.branch_b1 = Branch.objects.create(
            hospital=self.hospital_b,
            name="South Branch",
            address="456 Ring Road",
            city="Mumbai",
            state="Maharashtra",
            pincode="400001",
        )

        self.admin_a = User.objects.create_user(email="admin_a@apollo.com", password="password123")
        HospitalMembership.objects.create(
            user=self.admin_a,
            hospital=self.hospital_a,
            role=HospitalMembership.Role.HOSPITAL_ADMIN,
        )

        self.spec_cardio = Specialization.objects.create(name="Cardiology")
        self.spec_ortho = Specialization.objects.create(name="Orthopedics")

        self.doctor_b = Doctor.objects.create(
            hospital=self.hospital_b,
            full_name="Dr. Vikram Rao",
            specialization=self.spec_ortho,
            consultation_fee=800,
        )

    def test_doctor_crud_and_tenant_isolation(self):
        self.client.force_authenticate(user=self.admin_a)

        # Create doctor in Hospital A
        resp = self.client.post(
            "/api/v1/doctors/",
            {
                "hospital": str(self.hospital_a.id),
                "full_name": "Dr. Amit Sharma",
                "qualification": "MD, DM Cardiology",
                "specialization": str(self.spec_cardio.id),
                "experience_years": 12,
                "consultation_fee": "1000.00",
                "appointment_duration": 15,
            },
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        doctor_a_id = resp.data["id"]

        # List doctors: should only see Hospital A's doctor
        list_resp = self.client.get("/api/v1/doctors/")
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_resp.data), 1)
        self.assertEqual(list_resp.data[0]["id"], doctor_a_id)

        # Cannot retrieve Hospital B's doctor
        other_resp = self.client.get(f"/api/v1/doctors/{self.doctor_b.id}/")
        self.assertEqual(other_resp.status_code, status.HTTP_404_NOT_FOUND)

        # Assign branch A1 to doctor A
        assign_resp = self.client.post(
            f"/api/v1/doctors/{doctor_a_id}/assign-branches/",
            {"branch_ids": [str(self.branch_a1.id)]},
            format="json",
        )
        self.assertEqual(assign_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(assign_resp.data["branches"]), 1)

        # Reject assigning branch B1 to doctor A
        bad_assign = self.client.post(
            f"/api/v1/doctors/{doctor_a_id}/assign-branches/",
            {"branch_ids": [str(self.branch_b1.id)]},
            format="json",
        )
        self.assertEqual(bad_assign.status_code, status.HTTP_400_BAD_REQUEST)

        # Add schedule
        sched_resp = self.client.post(
            f"/api/v1/doctors/{doctor_a_id}/schedules/",
            {
                "branch": str(self.branch_a1.id),
                "day_of_week": 0,
                "start_time": "09:00:00",
                "end_time": "13:00:00",
            },
            format="json",
        )
        self.assertEqual(sched_resp.status_code, status.HTTP_201_CREATED)

        # Add leave
        leave_resp = self.client.post(
            f"/api/v1/doctors/{doctor_a_id}/leaves/",
            {
                "start_date": str(date(2026, 12, 30)),
                "end_date": str(date(2026, 12, 31)),
                "reason": "Year-end leave",
            },
            format="json",
        )
        self.assertEqual(leave_resp.status_code, status.HTTP_201_CREATED)

        # Search by name
        search_resp = self.client.get("/api/v1/doctors/?search=Amit")
        self.assertEqual(len(search_resp.data), 1)

        # Soft-deactivate doctor
        del_resp = self.client.delete(f"/api/v1/doctors/{doctor_a_id}/")
        self.assertEqual(del_resp.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Doctor.objects.get(id=doctor_a_id).is_active)

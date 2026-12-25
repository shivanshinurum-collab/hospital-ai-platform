from datetime import time

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import HospitalMembership
from appointments.models import Appointment
from doctors.models import Doctor, Specialization
from patients.models import Patient
from telephony.models import Call, PhoneNumber
from tenants.models import Branch, Hospital

User = get_user_model()


class EndToEndAndSecurityTests(APITestCase):
    def setUp(self):
        self.platform_admin = User.objects.create_superuser(
            email="super@platform.com", password="superpassword123"
        )
        self.hospital_b = Hospital.objects.create(name="Fortis Hospital", slug="fortis")
        self.branch_b1 = Branch.objects.create(
            hospital=self.hospital_b,
            name="Fortis Main",
            address="100 Ring Road",
            city="Mumbai",
            state="MH",
            pincode="400001",
        )
        self.user_b = User.objects.create_user(email="admin@fortis.com", password="password123")
        HospitalMembership.objects.create(
            user=self.user_b,
            hospital=self.hospital_b,
            role=HospitalMembership.Role.HOSPITAL_ADMIN,
        )
        self.pn_b = PhoneNumber.objects.create(
            hospital=self.hospital_b, branch=self.branch_b1, did_number="+911122334455"
        )
        self.call_b = Call.objects.create(
            hospital=self.hospital_b,
            branch=self.branch_b1,
            phone_number=self.pn_b,
            caller_number="+919999999999",
            called_did="+911122334455",
        )

    def test_unauthenticated_rejected(self):
        self.assertEqual(self.client.get("/api/v1/hospitals/").status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.client.get("/api/v1/doctors/").status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.client.get("/api/v1/patients/").status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.client.get("/api/v1/appointments/").status_code, status.HTTP_401_UNAUTHORIZED)

    def test_swagger_docs_accessible(self):
        self.assertEqual(self.client.get("/api/schema/").status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get("/api/docs/").status_code, status.HTTP_200_OK)

    def test_complete_20_step_e2e_workflow_and_tenant_isolation(self):
        # 1. Platform Admin creates Hospital A
        self.client.force_authenticate(user=self.platform_admin)
        h_resp = self.client.post(
            "/api/v1/hospitals/",
            {"name": "Apollo Hospital", "slug": "apollo", "timezone": "Asia/Kolkata"},
            format="json",
        )
        self.assertEqual(h_resp.status_code, status.HTTP_201_CREATED)
        hospital_a_id = h_resp.data["id"]

        # 2. Create Branch A1
        b_resp = self.client.post(
            "/api/v1/branches/",
            {
                "hospital": hospital_a_id,
                "name": "Apollo Delhi",
                "address": "Sarita Vihar",
                "city": "New Delhi",
                "state": "Delhi",
                "pincode": "110076",
            },
            format="json",
        )
        self.assertEqual(b_resp.status_code, status.HTTP_201_CREATED)
        branch_a1_id = b_resp.data["id"]

        # 3 & 4. Create Hospital Admin and Receptionist for Hospital A
        admin_a = User.objects.create_user(email="admin@apollo.com", password="password123")
        HospitalMembership.objects.create(
            user=admin_a, hospital_id=hospital_a_id, role=HospitalMembership.Role.HOSPITAL_ADMIN
        )
        recep_a = User.objects.create_user(email="recep@apollo.com", password="password123")
        HospitalMembership.objects.create(
            user=recep_a, hospital_id=hospital_a_id, role=HospitalMembership.Role.RECEPTIONIST
        )

        # Verify JWT login + /auth/me/
        self.client.force_authenticate(user=None)
        login_resp = self.client.post(
            "/api/v1/auth/login/",
            {"email": "admin@apollo.com", "password": "password123"},
            format="json",
        )
        self.assertEqual(login_resp.status_code, status.HTTP_200_OK)
        token = login_resp.data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

        me_resp = self.client.get("/api/v1/auth/me/")
        self.assertEqual(me_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(me_resp.data["email"], "admin@apollo.com")

        # Tenant isolation: Admin A cannot see Hospital B's branch or telephony call
        self.assertEqual(
            self.client.get(f"/api/v1/branches/{self.branch_b1.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.get(f"/api/v1/telephony/calls/{self.call_b.id}/").status_code,
            status.HTTP_404_NOT_FOUND,
        )

        # 5. Create specialization
        spec_resp = self.client.post(
            "/api/v1/specializations/", {"name": "Pediatrics"}, format="json"
        )
        self.assertEqual(spec_resp.status_code, status.HTTP_201_CREATED)
        spec_id = spec_resp.data["id"]

        # 6. Create doctor
        doc_resp = self.client.post(
            "/api/v1/doctors/",
            {
                "hospital": hospital_a_id,
                "full_name": "Dr. Priya Singh",
                "specialization": spec_id,
                "appointment_duration": 30,
                "consultation_fee": "700.00",
            },
            format="json",
        )
        self.assertEqual(doc_resp.status_code, status.HTTP_201_CREATED)
        doctor_id = doc_resp.data["id"]

        # 7. Assign doctor to Branch A1
        self.assertEqual(
            self.client.post(
                f"/api/v1/doctors/{doctor_id}/assign-branches/",
                {"branch_ids": [branch_a1_id]},
                format="json",
            ).status_code,
            status.HTTP_200_OK,
        )

        # 8. Configure weekly schedule (Monday = 0)
        self.assertEqual(
            self.client.post(
                f"/api/v1/doctors/{doctor_id}/schedules/",
                {
                    "branch": branch_a1_id,
                    "day_of_week": 0,
                    "start_time": "10:00:00",
                    "end_time": "11:00:00",
                },
                format="json",
            ).status_code,
            status.HTTP_201_CREATED,
        )

        # Switch to Receptionist A: verify RBAC blocks creating branches
        self.client.credentials()
        self.client.force_authenticate(user=recep_a)
        self.assertEqual(
            self.client.post(
                "/api/v1/branches/",
                {"hospital": hospital_a_id, "name": "Unauthorized", "address": "x", "city": "x", "state": "x", "pincode": "1"},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # 9. Create patient
        pat_resp = self.client.post(
            "/api/v1/patients/",
            {"hospital": hospital_a_id, "full_name": "Rahul Sharma", "phone_number": "9811122233"},
            format="json",
        )
        self.assertEqual(pat_resp.status_code, status.HTTP_201_CREATED)
        patient_id = pat_resp.data["id"]

        # 10. Request available slots for Monday 2026-12-28
        slots_resp = self.client.get(
            f"/api/v1/appointments/available-slots/?doctor={doctor_id}&branch={branch_a1_id}&date=2026-12-28"
        )
        self.assertEqual(slots_resp.status_code, status.HTTP_200_OK)
        slot_1, slot_2 = slots_resp.data["slots"][0], slots_resp.data["slots"][1]

        # Past-date booking prevention
        past_resp = self.client.post(
            "/api/v1/appointments/",
            {
                "hospital": hospital_a_id,
                "branch": branch_a1_id,
                "doctor": doctor_id,
                "patient": patient_id,
                "start_time": "2020-01-01T10:00:00Z",
            },
            format="json",
        )
        self.assertEqual(past_resp.status_code, status.HTTP_400_BAD_REQUEST)

        # 11 & 12. Book appointment & verify in DB
        book_resp = self.client.post(
            "/api/v1/appointments/",
            {
                "hospital": hospital_a_id,
                "branch": branch_a1_id,
                "doctor": doctor_id,
                "patient": patient_id,
                "start_time": slot_1["start_time_utc"],
                "booking_source": "receptionist",
            },
            format="json",
        )
        self.assertEqual(book_resp.status_code, status.HTTP_201_CREATED)
        appt_1_id = book_resp.data["id"]
        self.assertTrue(Appointment.objects.filter(id=appt_1_id, status="confirmed").exists())

        # 13. Retrieve appointment details
        self.assertEqual(
            self.client.get(f"/api/v1/appointments/{appt_1_id}/").status_code, status.HTTP_200_OK
        )

        # 14 & 15. Cancel appointment & verify
        self.assertEqual(
            self.client.post(f"/api/v1/appointments/{appt_1_id}/cancel/", {}, format="json").status_code,
            status.HTTP_200_OK,
        )
        self.assertEqual(Appointment.objects.get(id=appt_1_id).status, "cancelled")

        # 16. Book another appointment
        book_2 = self.client.post(
            "/api/v1/appointments/",
            {
                "hospital": hospital_a_id,
                "branch": branch_a1_id,
                "doctor": doctor_id,
                "patient": patient_id,
                "start_time": slot_1["start_time_utc"],
            },
            format="json",
        )
        self.assertEqual(book_2.status_code, status.HTTP_201_CREATED)
        appt_2_id = book_2.data["id"]

        # 17 & 18. Reschedule appointment & verify
        resched = self.client.post(
            f"/api/v1/appointments/{appt_2_id}/reschedule/",
            {"start_time": slot_2["start_time_utc"]},
            format="json",
        )
        self.assertEqual(resched.status_code, status.HTTP_200_OK)

        # 19 & 20. Attempt duplicate booking on slot 2 -> rejected
        dup = self.client.post(
            "/api/v1/appointments/",
            {
                "hospital": hospital_a_id,
                "branch": branch_a1_id,
                "doctor": doctor_id,
                "patient": patient_id,
                "start_time": slot_2["start_time_utc"],
            },
            format="json",
        )
        self.assertEqual(dup.status_code, status.HTTP_400_BAD_REQUEST)

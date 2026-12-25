from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from accounts.models import HospitalMembership
from tenants.models import Hospital

from .models import Patient

User = get_user_model()


class PatientAPITests(APITestCase):
    def setUp(self):
        self.hospital_a = Hospital.objects.create(name="Apollo Hospital", slug="apollo")
        self.hospital_b = Hospital.objects.create(name="Fortis Hospital", slug="fortis")

        self.admin_a = User.objects.create_user(email="admin_a@apollo.com", password="password123")
        HospitalMembership.objects.create(
            user=self.admin_a,
            hospital=self.hospital_a,
            role=HospitalMembership.Role.HOSPITAL_ADMIN,
        )

        self.patient_b = Patient.objects.create(
            hospital=self.hospital_b,
            full_name="Rohan Verma",
            phone_number="+91 9876543210",
        )

    def test_patient_registration_duplicate_prevention_and_isolation(self):
        self.client.force_authenticate(user=self.admin_a)

        # Same phone number allowed in Hospital A even though it exists in Hospital B
        resp = self.client.post(
            "/api/v1/patients/",
            {
                "hospital": str(self.hospital_a.id),
                "full_name": "Suresh Kumar",
                "phone_number": "9876543210",
                "gender": "male",
            },
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data["normalized_phone_number"], "9876543210")

        # Duplicate normalized phone in same hospital is rejected
        dup_resp = self.client.post(
            "/api/v1/patients/",
            {
                "hospital": str(self.hospital_a.id),
                "full_name": "Suresh Duplicate",
                "phone_number": "+91-98765-43210",
            },
            format="json",
        )
        self.assertEqual(dup_resp.status_code, status.HTTP_400_BAD_REQUEST)

        # Search by phone
        search_resp = self.client.get("/api/v1/patients/by-phone/?phone=+91 9876543210")
        self.assertEqual(search_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(search_resp.data), 1)
        self.assertEqual(search_resp.data[0]["full_name"], "Suresh Kumar")

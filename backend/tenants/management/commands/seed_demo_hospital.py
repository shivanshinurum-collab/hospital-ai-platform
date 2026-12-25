from datetime import date, datetime, time, timedelta, timezone as dt_timezone
from zoneinfo import ZoneInfo

from django.core.management.base import BaseCommand
from django.utils import timezone

from appointments.models import Appointment, AppointmentStatus, BookingSource
from doctors.models import Doctor, DoctorBranch, DoctorSchedule, Specialization
from patients.models import Patient
from tenants.models import Branch, Hospital


DEMO_HOSPITAL_SLUG = "aarogya-hospital"

DEMO_DOCTORS = [
    ("Dr. Rajesh Kulkarni", "General Physician", "MBBS, MD (Medicine)", 12, 400, 0),
    ("Dr. Sneha Deshmukh", "Cardiologist", "MBBS, MD, DM (Cardiology)", 15, 800, 0),
    ("Dr. Ananya Joshi", "Dermatologist", "MBBS, MD (Dermatology)", 8, 600, 1),
    ("Dr. Amit Sharma", "Orthopedic", "MBBS, MS (Orthopedics)", 14, 500, 0),
    ("Dr. Priya Verma", "Pediatrician", "MBBS, MD (Pediatrics)", 10, 500, 1),
    ("Dr. Kavita Nair", "Gynecologist", "MBBS, MS (OBG)", 11, 600, 0),
    ("Dr. Rohan Mehta", "Dentist", "BDS, MDS", 7, 400, 1),
    ("Dr. Vikramaditya Rao", "Neurologist", "MBBS, MD, DM (Neurology)", 16, 900, 0),
]

DEMO_PATIENTS = [
    ("Aarav Patel", "9800000001", "male", date(1992, 4, 12)),
    ("Diya Sharma", "9800000002", "female", date(1995, 8, 23)),
    ("Kabir Verma", "9800000003", "male", date(1988, 1, 15)),
    ("Meera Joshi", "9800000004", "female", date(1990, 11, 3)),
    ("Vivaan Gupta", "9800000005", "male", date(2001, 6, 19)),
    ("Anika Tiwari", "9800000006", "female", date(1985, 9, 27)),
    ("Arjun Malhotra", "9800000007", "male", date(1979, 3, 8)),
    ("Saanvi Kulkarni", "9800000008", "female", date(1998, 12, 1)),
    ("IshaanDubey", "9800000009", "male", date(1994, 7, 14)),
    ("Naina Rathore", "9800000010", "female", date(1987, 5, 22)),
]


class Command(BaseCommand):
    help = "Idempotently seed Aarogya Multispeciality Hospital demo data."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset-demo",
            action="store_true",
            help="Delete only Aarogya Multispeciality Hospital demo data before seeding.",
        )

    def handle(self, *args, **options):
        if options["reset_demo"]:
            deleted, _ = Hospital.objects.filter(slug=DEMO_HOSPITAL_SLUG).delete()
            self.stdout.write(self.style.WARNING(f"Reset demo hospital records (deleted={deleted})."))

        hospital, h_created = Hospital.objects.get_or_create(
            slug=DEMO_HOSPITAL_SLUG,
            defaults={
                "name": "Aarogya Multispeciality Hospital",
                "contact_email": "care@aarogyahospital.demo",
                "timezone": "Asia/Kolkata",
                "status": Hospital.Status.ACTIVE,
            },
        )

        branch_vn, _ = Branch.objects.get_or_create(
            hospital=hospital,
            name="Vijay Nagar, Indore",
            defaults={
                "address": "Plot 45, Scheme 54, Vijay Nagar",
                "city": "Indore",
                "state": "Madhya Pradesh",
                "pincode": "452010",
                "contact_number": "+91-731-4001001",
            },
        )
        branch_bk, _ = Branch.objects.get_or_create(
            hospital=hospital,
            name="Bhawarkua, Indore",
            defaults={
                "address": "12 AB Road, Bhawarkua Square",
                "city": "Indore",
                "state": "Madhya Pradesh",
                "pincode": "452001",
                "contact_number": "+91-731-4001002",
            },
        )
        branches = [branch_vn, branch_bk]

        doc_count = 0
        for full_name, spec_name, qual, exp, fee, primary_idx in DEMO_DOCTORS:
            spec, _ = Specialization.objects.get_or_create(name=spec_name)
            doc, created = Doctor.objects.get_or_create(
                hospital=hospital,
                full_name=full_name,
                defaults={
                    "specialization": spec,
                    "qualification": qual,
                    "experience_years": exp,
                    "consultation_fee": fee,
                    "appointment_duration": 30,
                    "is_active": True,
                },
            )
            if created:
                doc_count += 1

            primary_branch = branches[primary_idx]
            DoctorBranch.objects.get_or_create(doctor=doc, branch=primary_branch)

            # Working hours 9 AM - 8 PM (Mon-Sat)
            for day in range(6):
                DoctorSchedule.objects.get_or_create(
                    doctor=doc,
                    branch=primary_branch,
                    day_of_week=day,
                    start_time=time(9, 0),
                    end_time=time(20, 0),
                )

        pat_count = 0
        for name, phone, gender, dob in DEMO_PATIENTS:
            _, created = Patient.objects.get_or_create(
                hospital=hospital,
                normalized_phone_number=phone,
                defaults={
                    "full_name": name,
                    "phone_number": phone,
                    "gender": gender,
                    "date_of_birth": dob,
                    "email": f"{phone}@demo.patient",
                },
            )
            if created:
                pat_count += 1

        # Seed a few sample booked appointments over next 14 days
        tz = ZoneInfo("Asia/Kolkata")
        tomorrow = timezone.localdate() + timedelta(days=1)
        first_doc = Doctor.objects.filter(hospital=hospital).first()
        first_pat = Patient.objects.filter(hospital=hospital).first()
        appt_count = 0
        if first_doc and first_pat:
            first_branch = first_doc.doctor_branches.first().branch
            for offset in (1, 2, 3):
                target_day = tomorrow + timedelta(days=offset)
                if target_day.weekday() == 6:
                    continue
                start_utc = datetime.combine(target_day, time(10, 0), tzinfo=tz).astimezone(dt_timezone.utc)
                _, created = Appointment.objects.get_or_create(
                    doctor=first_doc,
                    start_time=start_utc,
                    defaults={
                        "hospital": hospital,
                        "branch": first_branch,
                        "patient": first_pat,
                        "end_time": start_utc + timedelta(minutes=30),
                        "status": AppointmentStatus.CONFIRMED,
                        "booking_source": BookingSource.DASHBOARD,
                        "reason": "Routine checkup",
                    },
                )
                if created:
                    appt_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Demo seed complete: hospital={'created' if h_created else 'exists'}, "
                f"branches=2, doctors_created={doc_count}, patients_created={pat_count}, "
                f"sample_appointments_created={appt_count}"
            )
        )

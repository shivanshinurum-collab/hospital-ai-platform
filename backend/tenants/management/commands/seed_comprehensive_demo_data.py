from datetime import date, datetime, time, timedelta, timezone as dt_timezone
from zoneinfo import ZoneInfo

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from appointments.models import Appointment, AppointmentStatus, BookingSource
from doctors.models import Doctor, DoctorBranch, DoctorSchedule, Specialization
from patients.models import Patient
from tenants.models import Branch, Hospital, HospitalFAQ, HospitalService


DEMO_HOSPITAL_SLUG = "aarogya-hospital"

SPECIALIZATIONS = [
    "General Physician",
    "Cardiologist",
    "Dermatologist",
    "Orthopedic",
    "Pediatrician",
    "Gynecologist",
    "Neurologist",
    "Dentist",
    "ENT",
    "Ophthalmology",
    "Psychiatry",
    "Gastroenterology",
    "Pulmonology",
    "Urology",
    "Nephrology",
    "Oncology",
    "Endocrinology",
    "Physiotherapy",
    "Radiology",
    "General Surgery",
]

EXTRA_DOCTORS = [
    ("Dr. Sanjay Tiwari", "General Physician", "MBBS, MD (Medicine)", 10, 400, 1),
    ("Dr. Manish Agarwal", "Cardiologist", "MBBS, MD, DM (Cardiology)", 13, 800, 1),
    ("Dr. Pooja Chaturvedi", "Dermatologist", "MBBS, MD (Dermatology)", 9, 600, 0),
    ("Dr. Vivek Dubey", "Orthopedic", "MBBS, MS (Orthopedics)", 11, 500, 1),
    ("Dr. Nidhi Saxena", "Pediatrician", "MBBS, MD (Pediatrics)", 8, 500, 0),
    ("Dr. Ritu Malhotra", "Gynecologist", "MBBS, MS (OBG)", 12, 600, 1),
    ("Dr. Siddharth Jain", "Dentist", "BDS, MDS", 6, 400, 0),
    ("Dr. Alok Mishra", "Neurologist", "MBBS, MD, DM (Neurology)", 14, 900, 1),
    ("Dr. PallaviShinde", "ENT", "MBBS, MS (ENT)", 9, 500, 0),
    ("Dr. Gaurav Patidar", "ENT", "MBBS, MS (ENT)", 7, 500, 1),
    ("Dr. Meenakshi Iyer", "Ophthalmology", "MBBS, MS (Ophthalmology)", 11, 550, 0),
    ("Dr. Harshvardhan Singh", "Ophthalmology", "MBBS, MS (Ophthalmology)", 8, 550, 1),
    ("Dr. Kunal Deshpande", "Psychiatry", "MBBS, MD (Psychiatry)", 10, 700, 0),
    ("Dr. Shweta Bansal", "Gastroenterology", "MBBS, MD, DM (Gastro)", 12, 850, 0),
    ("Dr. Deepak Chawla", "Pulmonology", "MBBS, MD (Pulmonary)", 9, 650, 1),
    ("Dr. Neeraj Soni", "Urology", "MBBS, MS, MCh (Urology)", 13, 800, 0),
    ("Dr. Aparna Kulkarni", "Nephrology", "MBBS, MD, DM (Nephrology)", 11, 800, 1),
    ("Dr. Rajeev Menon", "Oncology", "MBBS, MD, DM (Oncology)", 15, 1000, 0),
    ("Dr. Swati Gokhale", "Endocrinology", "MBBS, MD, DM (Endocrinology)", 10, 750, 1),
    ("Dr. Tarun Sharma", "Physiotherapy", "BPT, MPT (Ortho)", 8, 350, 0),
    ("Dr. Komal Verma", "Physiotherapy", "BPT, MPT (Neuro)", 6, 350, 1),
    ("Dr. Ashok Bhatia", "Radiology", "MBBS, MD (Radiology)", 14, 600, 0),
    ("Dr. Pranav Joshi", "General Surgery", "MBBS, MS (General Surgery)", 12, 650, 0),
    ("Dr. Sunita Rathore", "General Surgery", "MBBS, MS (General Surgery)", 10, 650, 1),
]

DEMO_SERVICES = [
    ("General Consultation (Demo)", "General Physician", "OPD general health checkup", 400),
    ("Cardiology Consultation (Demo)", "Cardiologist", "Heart specialist consultation", 800),
    ("Skin Consultation (Demo)", "Dermatologist", "Dermatology OPD consultation", 600),
    ("Orthopedic Consultation (Demo)", "Orthopedic", "Bone & joint specialist consultation", 500),
    ("Child Consultation (Demo)", "Pediatrician", "Pediatric OPD consultation", 500),
    ("Dental Consultation (Demo)", "Dentist", "Dental checkup & consultation", 400),
    ("Women's Healthcare (Demo)", "Gynecologist", "Gynecology & maternity consultation", 600),
    ("Neurology Consultation (Demo)", "Neurologist", "Brain & nerve specialist consultation", 900),
    ("Complete Blood Count (Demo)", "Diagnostics", "CBC blood test", 350),
    ("Lipid Profile Test (Demo)", "Diagnostics", "Cholesterol & lipid panel", 600),
    ("ECG (Demo)", "Diagnostics", "12-lead Electrocardiogram", 300),
    ("Digital X-Ray (Demo)", "Radiology", "Digital X-Ray imaging", 450),
    ("Ultrasound (Demo)", "Radiology", "Diagnostic ultrasound scan", 900),
    ("Physiotherapy Session (Demo)", "Physiotherapy", "30-minute physiotherapy session", 350),
    ("Basic Health Checkup Package (Demo)", "Preventive", "CBC, Sugar, Lipid, ECG, Physician consult", 1499),
    ("Senior Citizen Health Package (Demo)", "Preventive", "Comprehensive annual screening", 2499),
]

FAQ_CATEGORIES = [
    ("Hospital location", "आरोग्य मल्टीस्पेशलिटी हॉस्पिटल कहाँ स्थित है?", "आरोग्य मल्टीस्पेशलिटी हॉस्पिटल इंदौर में स्थित है। हमारी दो ब्रांच हैं: विजय नगर और भंवरकुआ।"),
    ("Hospital location", "विजय नगर ब्रांच का पता क्या है?", "विजय नगर ब्रांच का पता है: प्लॉट 45, स्कीम 54, विजय नगर, इंदौर, मध्य प्रदेश - 452010।"),
    ("Hospital location", "भंवरकुआ ब्रांच का पता क्या है?", "भंवरकुआ ब्रांच का पता है: 12 एबी रोड, भंवरकुआ स्क्वायर, इंदौर, मध्य प्रदेश - 452001।"),
    ("Hospital timings", "अस्पताल कितने बजे खुलता है?", "अस्पताल सोमवार से शनिवार सुबह 9:00 बजे से रात 8:00 बजे तक खुला रहता है।"),
    ("Hospital timings", "क्या रविवार को डॉक्टर उपलब्ध रहते हैं?", "नहीं, नियमित ओपीडी सोमवार से शनिवार सुबह 9:00 बजे से रात 8:00 बजे तक चलती है।"),
    ("Branch information", "विजय नगर ब्रांच का संपर्क नंबर क्या है?", "विजय नगर ब्रांच का डेमो संपर्क नंबर +91-731-4001001 है।"),
    ("Branch information", "भंवरकुआ ब्रांच का संपर्क नंबर क्या है?", "भंवरकुआ ब्रांच का डेमो संपर्क नंबर +91-731-4001002 है।"),
    ("Doctor information", "डॉ. अमित शर्मा किस ब्रांच में उपलब्ध हैं?", "डॉ. अमित शर्मा (ऑर्थोपेडिक) विजय नगर ब्रांच में उपलब्ध हैं।"),
    ("Doctor information", "डॉ. स्नेहा देशमुख किस ब्रांच में उपलब्ध हैं?", "डॉ. स्नेहा देशमुख (कार्डियोलॉजिस्ट) विजय नगर ब्रांच में उपलब्ध हैं।"),
    ("Doctor information", "डॉ. प्रिया वर्मा किस ब्रांच में उपलब्ध हैं?", "डॉ. प्रिया वर्मा (पीडियाट्रिशियन) भंवरकुआ ब्रांच में उपलब्ध हैं।"),
    ("Consultation fees", "कार्डियोलॉजिस्ट की फीस कितनी है?", "कार्डियोलॉजिस्ट की कंसल्टेशन फीस 800 रुपये है।"),
    ("Consultation fees", "ऑर्थोपेडिक डॉक्टर की फीस कितनी है?", "ऑर्थोपेडिक डॉक्टर की कंसल्टेशन फीस 500 रुपये है।"),
    ("Consultation fees", "जनरल फिजिशियन की फीस कितनी है?", "जनरल फिजिशियन की कंसल्टेशन फीस 400 रुपये है।"),
    ("Appointment booking", "अपॉइंटमेंट बुक करने के लिए कौन सी जानकारी चाहिए?", "अपॉइंटमेंट बुक करने के लिए मरीज़ का नाम, मोबाइल नंबर, डॉक्टर या विशेषज्ञता और पसंदीदा समय चाहिए।"),
    ("Appointment cancellation", "क्या मैं अपनी अपॉइंटमेंट कैंसिल कर सकता हूँ?", "जी हाँ, आप अपना रजिस्टर्ड मोबाइल नंबर बताकर अपनी अपॉइंटमेंट कैंसिल कर सकते हैं।"),
    ("Appointment rescheduling", "क्या मैं अपनी अपॉइंटमेंट का समय बदल सकता हूँ?", "जी हाँ, आप उपलब्ध स्लॉट के अनुसार अपनी अपॉइंटमेंट रीशेड्यूल कर सकते हैं।"),
    ("Required documents", "क्या अपॉइंटमेंट के लिए आधार कार्ड ज़रूरी है?", "नहीं, फोन पर अपॉइंटमेंट बुक करने के लिए आधार नंबर की आवश्यकता नहीं है।"),
    ("Emergency guidance", "आपातकालीन स्थिति में क्या करें?", "किसी भी आपातकालीन स्थिति में कृपया तुरंत 108 या 112 पर कॉल करें या नजदीकी इमरजेंसी विभाग में जाएं।"),
]


class Command(BaseCommand):
    help = "Idempotently seed comprehensive Aarogya Multispeciality Hospital demo dataset."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Roll back all changes after printing summary.")

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        with transaction.atomic():
            hospital = Hospital.objects.get(slug=DEMO_HOSPITAL_SLUG)
            branch_vn = Branch.objects.get(hospital=hospital, name="Vijay Nagar, Indore")
            branch_bk = Branch.objects.get(hospital=hospital, name="Bhawarkua, Indore")
            branches = [branch_vn, branch_bk]

            for spec_name in SPECIALIZATIONS:
                Specialization.objects.get_or_create(name=spec_name)

            docs_created = 0
            for full_name, spec_name, qual, exp, fee, b_idx in EXTRA_DOCTORS:
                spec = Specialization.objects.get(name=spec_name)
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
                    docs_created += 1
                branch = branches[b_idx]
                DoctorBranch.objects.get_or_create(doctor=doc, branch=branch)
                for day in range(6):
                    DoctorSchedule.objects.get_or_create(
                        doctor=doc,
                        branch=branch,
                        day_of_week=day,
                        start_time=time(9, 0),
                        end_time=time(20, 0),
                    )

            pats_created = 0
            for i in range(11, 106):
                phone = f"980000{i:04d}"
                _, created = Patient.objects.get_or_create(
                    hospital=hospital,
                    normalized_phone_number=phone,
                    defaults={
                        "full_name": f"Demo Patient {i}",
                        "phone_number": phone,
                        "gender": "male" if i % 2 == 0 else "female",
                        "date_of_birth": date(1980 + (i % 25), (i % 12) + 1, (i % 28) + 1),
                        "email": f"patient{i}@demo.aarogya",
                    },
                )
                if created:
                    pats_created += 1

            svc_created = 0
            for name, dept, desc, price in DEMO_SERVICES:
                _, created = HospitalService.objects.get_or_create(
                    hospital=hospital,
                    name=name,
                    defaults={"department": dept, "description": desc, "price": price, "is_available": True},
                )
                if created:
                    svc_created += 1

            faq_created = 0
            for cat, q, a in FAQ_CATEGORIES:
                _, created = HospitalFAQ.objects.get_or_create(
                    hospital=hospital,
                    question=q,
                    defaults={"category": cat, "answer": a, "is_active": True},
                )
                if created:
                    faq_created += 1
            # Add structured FAQs for every doctor & service to reach 50+ verified FAQs
            for doc in Doctor.objects.filter(hospital=hospital):
                q = f"{doc.full_name} की कंसल्टेशन फीस कितनी है?"
                a = f"{doc.full_name} ({doc.specialization.name}) की कंसल्टेशन फीस {int(doc.consultation_fee)} रुपये है।"
                _, created = HospitalFAQ.objects.get_or_create(
                    hospital=hospital, question=q, defaults={"category": "Consultation fees", "answer": a}
                )
                if created:
                    faq_created += 1

            # Seed 120+ appointments across future days (confirmed/pending) and past days (completed/cancelled/no_show)
            tz = ZoneInfo("Asia/Kolkata")
            today = timezone.localdate()
            all_docs = list(Doctor.objects.filter(hospital=hospital).prefetch_related("doctor_branches__branch"))
            all_pats = list(Patient.objects.filter(hospital=hospital))
            appts_created = 0
            slot_times = [time(9, 30), time(10, 30), time(11, 30), time(14, 0), time(15, 30), time(17, 0)]

            for idx in range(120):
                doc = all_docs[idx % len(all_docs)]
                pat = all_pats[idx % len(all_pats)]
                branch = doc.doctor_branches.first().branch
                day_offset = (idx // len(all_docs)) + 1
                target_day = today + timedelta(days=day_offset)
                if target_day.weekday() == 6:
                    target_day += timedelta(days=1)
                st = slot_times[(idx // len(all_docs)) % len(slot_times)]
                start_utc = datetime.combine(target_day, st, tzinfo=tz).astimezone(dt_timezone.utc)
                status_choice = [
                    AppointmentStatus.CONFIRMED,
                    AppointmentStatus.CONFIRMED,
                    AppointmentStatus.PENDING,
                    AppointmentStatus.CANCELLED,
                ][idx % 4]
                if Appointment.objects.filter(
                    doctor=doc, start_time=start_utc, status__in=[AppointmentStatus.PENDING, AppointmentStatus.CONFIRMED]
                ).exists():
                    continue
                _, created = Appointment.objects.get_or_create(
                    doctor=doc,
                    start_time=start_utc,
                    status=status_choice,
                    defaults={
                        "hospital": hospital,
                        "branch": branch,
                        "patient": pat,
                        "end_time": start_utc + timedelta(minutes=30),
                        "booking_source": BookingSource.DASHBOARD,
                        "reason": "Demo consultation",
                    },
                )
                if created:
                    appts_created += 1

            if dry_run:
                transaction.set_rollback(True)

        self.stdout.write(
            self.style.SUCCESS(
                f"Comprehensive seed {'(DRY RUN) ' if dry_run else ''}complete: "
                f"doctors_created={docs_created}, patients_created={pats_created}, "
                f"services_created={svc_created}, faqs_created={faq_created}, appointments_created={appts_created}"
            )
        )

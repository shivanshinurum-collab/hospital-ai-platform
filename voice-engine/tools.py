import httpx

from config import settings


class BackendAPIClient:
    """Authenticated HTTP client for Django internal APIs."""

    def __init__(self):
        self.base_url = settings.django_api_base_url.rstrip("/")
        self._access_token: str | None = None

    async def _ensure_token(self, client: httpx.AsyncClient):
        if not self._access_token and settings.service_email and settings.service_password:
            resp = await client.post(
                f"{self.base_url}/auth/login/",
                json={"email": settings.service_email, "password": settings.service_password},
            )
            resp.raise_for_status()
            self._access_token = resp.json()["access"]

    async def request(self, method: str, path: str, **kwargs):
        async with httpx.AsyncClient(timeout=15.0) as client:
            await self._ensure_token(client)
            headers = kwargs.pop("headers", {})
            if self._access_token:
                headers["Authorization"] = f"Bearer {self._access_token}"
            resp = await client.request(method, f"{self.base_url}{path}", headers=headers, **kwargs)
            if resp.status_code == 401 and settings.service_email:
                self._access_token = None
                await self._ensure_token(client)
                headers["Authorization"] = f"Bearer {self._access_token}"
                resp = await client.request(method, f"{self.base_url}{path}", headers=headers, **kwargs)
            resp.raise_for_status()
            return resp.json()


api = BackendAPIClient()


async def get_hospital_info(hospital_id: str):
    return await api.request("GET", f"/hospitals/{hospital_id}/")


async def get_branches(hospital_id: str):
    return await api.request("GET", "/branches/", params={"hospital": hospital_id, "is_active": "true"})


async def search_specializations(query: str = ""):
    return await api.request("GET", "/specializations/", params={"search": query})


async def search_doctors(hospital_id: str, branch_id: str = "", specialization_id: str = "", name: str = ""):
    params = {"hospital": hospital_id, "is_active": "true"}
    if branch_id:
        params["doctor_branches__branch"] = branch_id
    if specialization_id:
        params["specialization"] = specialization_id
    if name:
        params["search"] = name
    return await api.request("GET", "/doctors/", params=params)


async def get_doctor_details(doctor_id: str):
    return await api.request("GET", f"/doctors/{doctor_id}/")


async def get_available_slots(doctor_id: str, branch_id: str, date: str):
    return await api.request(
        "GET",
        "/appointments/available-slots/",
        params={"doctor": doctor_id, "branch": branch_id, "date": date},
    )


async def find_patient(phone: str):
    return await api.request("GET", "/patients/by-phone/", params={"phone": phone})


async def register_patient(hospital_id: str, full_name: str, phone_number: str, gender: str = ""):
    payload = {"hospital": hospital_id, "full_name": full_name, "phone_number": phone_number}
    if gender:
        payload["gender"] = gender
    return await api.request("POST", "/patients/", json=payload)


async def book_appointment(
    hospital_id: str, branch_id: str, doctor_id: str, patient_id: str, start_time: str, reason: str = ""
):
    return await api.request(
        "POST",
        "/appointments/",
        json={
            "hospital": hospital_id,
            "branch": branch_id,
            "doctor": doctor_id,
            "patient": patient_id,
            "start_time": start_time,
            "booking_source": "ai_voice",
            "reason": reason,
        },
    )


async def get_patient_appointments(patient_id: str):
    return await api.request("GET", "/appointments/", params={"patient": patient_id})


async def cancel_appointment(appointment_id: str, reason: str = ""):
    return await api.request(
        "POST",
        f"/appointments/{appointment_id}/cancel/",
        json={"cancellation_reason": reason},
    )


async def reschedule_appointment(appointment_id: str, new_start_time: str):
    return await api.request(
        "POST",
        f"/appointments/{appointment_id}/reschedule/",
        json={"start_time": new_start_time},
    )


async def transfer_to_human(call_id: str, reason: str = "Patient requested human receptionist"):
    return {"action": "transfer_to_human", "call_id": call_id, "reason": reason}


async def end_call(call_id: str):
    return {"action": "end_call", "call_id": call_id}


async def get_services(hospital_id: str, department: str = ""):
    params = {"hospital": hospital_id, "is_available": "true"}
    if department:
        params["department"] = department
    return await api.request("GET", "/services/", params=params)


async def get_faqs(hospital_id: str, category: str = ""):
    params = {"hospital": hospital_id, "is_active": "true"}
    if category:
        params["category"] = category
    return await api.request("GET", "/faqs/", params=params)


async def resolve_hospital_by_did(did: str):
    return await api.request("GET", "/telephony/phone-numbers/lookup/", params={"did": did})


TOOL_REGISTRY = {
    "get_hospital_info": get_hospital_info,
    "get_branches": get_branches,
    "search_specializations": search_specializations,
    "search_doctors": search_doctors,
    "get_doctor_details": get_doctor_details,
    "get_available_slots": get_available_slots,
    "find_patient": find_patient,
    "register_patient": register_patient,
    "book_appointment": book_appointment,
    "get_patient_appointments": get_patient_appointments,
    "cancel_appointment": cancel_appointment,
    "reschedule_appointment": reschedule_appointment,
    "transfer_to_human": transfer_to_human,
    "end_call": end_call,
    "get_services": get_services,
    "get_faqs": get_faqs,
}

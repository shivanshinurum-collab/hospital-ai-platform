from datetime import date, timedelta
import logging
import re
import time

from agent import run_agent_turn
from state_machine import CallSession
from tools import book_appointment, find_patient, get_available_slots, get_faqs, get_services, search_doctors

logger = logging.getLogger(__name__)


from rapidfuzz import fuzz, process

BASE_HINDI_VOCAB = {
    "अस्पताल", "डॉक्टर", "डॉक्टर्स", "अपॉइंटमेंट", "बुक", "कैंसिल", "रीशेड्यूल",
    "फीस", "समय", "ब्रांच", "विजय", "नगर", "भंवरकुआ", "इंदौर", "मोबाइल", "नंबर",
    "रविवार", "सोमवार", "शनिवार", "सुबह", "शाम", "इमरजेंसी", "पता", "टेस्ट",
}


def autocorrect_input(text: str, base_context: dict) -> str:
    """Word-by-word fuzzy autocorrection using dynamic DB vocabulary + Hindi vocab."""
    vocab = set(BASE_HINDI_VOCAB)
    for d in base_context.get("doctors", []):
        vocab.update(d.get("name", "").split())
        vocab.update(d.get("specialization", "").split())
    for s in base_context.get("services", []):
        vocab.update(s.get("name", "").split())
    for b in base_context.get("branches", []):
        vocab.update(b.split())

    corrected = []
    for word in text.split():
        if len(word) <= 2 or word.isdigit():
            corrected.append(word)
            continue
        match = process.extractOne(word, vocab, scorer=fuzz.ratio, score_cutoff=65)
        corrected.append(match[0] if match else word)
    return " ".join(corrected)

def retrieve_relevant_context(query: str, base_context: dict) -> dict:
    """RAG + RapidFuzz fuzzy matching for complete Hindi/Hinglish hospital & doctor retrieval."""
    q = query.lower()

    def score(text: str) -> float:
        return fuzz.partial_ratio(q, text.lower())

    faqs = sorted(base_context.get("faqs", []), key=lambda x: score(x["q"] + " " + x["a"]), reverse=True)[:4]
    services = sorted(base_context.get("services", []), key=lambda x: score(x["name"]), reverse=True)[:4]
    doctors = sorted(
        base_context.get("doctors", []),
        key=lambda x: score(x["name"] + " " + x["specialization"]),
        reverse=True,
    )[:5]

    return {
        "hospital": base_context.get("hospital", ""),
        "branches": base_context.get("branches", []),
        "doctors": doctors,
        "services": services,
        "faqs": faqs,
    }


def detect_intent(text: str) -> str:
    t = text.lower()
    if re.search(r"\b\d{10}\b", t):
        return "PATIENT_LOOKUP"
    if any(k in t for k in ("अपॉइंटमेंट", "अपॉट्मेंट", "अपोइंट", "बुक", "book", "appointment", "स्लॉट", "slot")):
        return "BOOK_APPOINTMENT"
    if any(k in t for k in ("फीस", "डॉक्टर", "डोक्तर", "डॉक्तर", "दोक्त", "doctor", "fee", "ऑर्थो", "कार्डियो", "स्किन", "बच्चों")):
        return "DOCTOR_SEARCH"
    if any(k in t for k in ("टेस्ट", "ब्लड", "एक्स-रे", "अल्ट्रासाउंड", "सर्विस", "पैकेज", "ecg")):
        return "SERVICE_LOOKUP"
    if any(k in t for k in ("पता", "कहाँ", "ब्रांच", "समय", "खुलता", "रविवार", "इमरजेंसी")):
        return "FAQ_LOOKUP"
    return "GENERAL"


async def process_user_utterance(session: CallSession, user_text: str, base_context: dict) -> dict:
    """
    Tool-first conversation manager:
    1. Detects intent
    2. Calls authenticated Django APIs
    3. Passes verified data to local Ollama LLM
    4. Returns reply + debug telemetry
    """
    t0 = time.perf_counter()
    user_text = autocorrect_input(user_text, base_context)
    intent = detect_intent(user_text)
    session.context["current_intent"] = intent
    selected_tool = "rag_retriever"
    tool_status = "ok"
    live_ctx = retrieve_relevant_context(user_text, base_context)

    try:
        if intent == "PATIENT_LOOKUP":
            phone = re.search(r"\b\d{10}\b", user_text).group(0)
            selected_tool = "find_patient"
            res = await find_patient(phone)
            p_list = res.get("results", res) if isinstance(res, dict) else res
            if p_list:
                patient = p_list[0]
                session.context["patient_id"] = patient["id"]
                if session.context.get("selected_doctor_id") and session.context.get("selected_slot"):
                    selected_tool = "book_appointment"
                    booked = await book_appointment(
                        hospital_id=session.hospital_id,
                        branch_id=session.context["selected_branch_id"],
                        doctor_id=session.context["selected_doctor_id"],
                        patient_id=patient["id"],
                        start_time=session.context["selected_slot"],
                    )
                    reply = f"जी {patient['full_name']} जी, आपकी अपॉइंटमेंट {session.context.get('selected_doctor_name', 'डॉक्टर')} के साथ कन्फर्म हो गई है। आपका अपॉइंटमेंट ID {booked['id'][:8]} है।"
                    return {"reply": reply, "intent": "BOOK_CONFIRMED", "tool": selected_tool, "tool_status": "ok", "llm_latency": 0.0, "total_latency": round(time.perf_counter() - t0, 3)}
                reply = f"धन्यवाद {patient['full_name']} जी, आपका रिकॉर्ड मिल गया है। आप किस डॉक्टर से अपॉइंटमेंट बुक करना चाहेंगे?"
                return {"reply": reply, "intent": intent, "tool": selected_tool, "tool_status": "ok", "llm_latency": 0.0, "total_latency": round(time.perf_counter() - t0, 3)}
            live_ctx["matched_patient"] = res
            tool_status = "ok"
        elif intent == "BOOK_APPOINTMENT" and session.hospital_id:
            selected_tool = "get_available_slots"
            docs_res = await search_doctors(session.hospital_id)
            docs = docs_res.get("results", docs_res) if isinstance(docs_res, dict) else docs_res
            matched_doc = next(
                (d for d in docs if d["full_name"].lower().replace("dr. ", "") in user_text.lower()),
                None,
            )
            if not matched_doc:
                reply = "जी बिल्कुल! आप किस डॉक्टर या विशेषज्ञ से मिलना चाहते हैं?"
                return {"reply": reply, "intent": intent, "tool": "search_doctors", "tool_status": "ok", "llm_latency": 0.0, "total_latency": round(time.perf_counter() - t0, 3)}
            if matched_doc.get("branches"):
                doc_id = matched_doc["id"]
                branch_id = matched_doc["branches"][0]["branch"]
                session.context["selected_doctor_id"] = doc_id
                session.context["selected_doctor_name"] = matched_doc["full_name"]
                session.context["selected_branch_id"] = branch_id
                tomorrow = (date.today() + timedelta(days=1)).isoformat()
                slots_res = await get_available_slots(doc_id, branch_id, tomorrow)
                slots = slots_res.get("slots", [])[:3]
                if slots:
                    session.context["selected_slot"] = slots[0]["start_time_utc"]
                    slot_times = ", ".join(s["start_time_local"] for s in slots)
                    reply = f"{matched_doc['full_name']} के लिए कल के उपलब्ध समय {slot_times} हैं। अपॉइंटमेंट बुक करने के लिए कृपया अपना 10 अंकों का मोबाइल नंबर बताइए।"
                else:
                    reply = f"माफ़ कीजिए, {matched_doc['full_name']} के लिए कल कोई स्लॉट उपलब्ध नहीं है।"
                return {"reply": reply, "intent": intent, "tool": selected_tool, "tool_status": "ok", "llm_latency": 0.0, "total_latency": round(time.perf_counter() - t0, 3)}
        elif intent == "BOOK_APPOINTMENT" and session.hospital_id:
            selected_tool = "get_available_slots"
            res = await search_doctors(session.hospital_id)
            docs = res.get("results", res) if isinstance(res, dict) else res
            # Match doctor by name if mentioned
            matched_doc = next(
                (d for d in docs if any(part.lower() in user_text.lower() for part in d["full_name"].split() if len(part) > 3)),
                docs[0] if docs else None,
            )
            if matched_doc and matched_doc.get("branches"):
                doc_id = matched_doc["id"]
                branch_id = matched_doc["branches"][0]["branch"]
                tomorrow = (datetime.now(ZoneInfo("Asia/Kolkata")).date() + timedelta(days=1)).isoformat()
                slots_res = await get_available_slots(doc_id, branch_id, tomorrow)
                session.context["selected_doctor"] = matched_doc["full_name"]
                session.context["selected_doctor_id"] = doc_id
                session.context["selected_branch_id"] = branch_id
                live_ctx["booking_candidate"] = {
                    "doctor": matched_doc["full_name"],
                    "specialization": matched_doc["specialization_name"],
                    "fee": matched_doc["consultation_fee"],
                    "date": tomorrow,
                    "available_slots": slots_res.get("slots", [])[:5],
                    "instruction": "मरीज़ को उपलब्ध स्लॉट बताएं और उनका मोबाइल नंबर व समय पूछें।",
                }
                tool_status = "ok"
        elif intent == "DOCTOR_SEARCH" and session.hospital_id:
            selected_tool = "search_doctors"
            res = await search_doctors(session.hospital_id)
            docs = res.get("results", res) if isinstance(res, dict) else res
            if any(k in user_text.lower() for k in ("कितने", "नाम", "लिस्ट", "बताओ", "available", "अवेलेबल")):
                top_names = ", ".join(f"{d['full_name']} ({d['specialization_name']})" for d in docs[:5])
                reply = f"हमारे अस्पताल में कुल {len(docs)} विशेषज्ञ डॉक्टर उपलब्ध हैं, जैसे {top_names}। आप किस डॉक्टर या विशेषज्ञ से मिलना चाहेंगे?"
                return {"reply": reply, "intent": intent, "tool": selected_tool, "tool_status": "ok", "llm_latency": 0.0, "total_latency": round(time.perf_counter() - t0, 3)}
            matched_docs = [
                d for d in docs
                if any(part in user_text.lower() for part in d["full_name"].lower().replace("dr. ", "").split() if len(part) > 2)
            ]
            target_docs = matched_docs if matched_docs else docs[:15]
            live_ctx["doctors"] = [
                {"name": d["full_name"], "specialization": d["specialization_name"], "fee": d["consultation_fee"]}
                for d in target_docs
            ]
            tool_status = "ok"
        elif intent == "SERVICE_LOOKUP" and session.hospital_id:
            selected_tool = "get_services"
            res = await get_services(session.hospital_id)
            svcs = res.get("results", res) if isinstance(res, dict) else res
            live_ctx["services"] = [{"name": s["name"], "price": s["price"]} for s in svcs[:10]]
            tool_status = "ok"
        elif intent == "FAQ_LOOKUP" and session.hospital_id:
            selected_tool = "get_faqs"
            res = await get_faqs(session.hospital_id)
            faqs = res.get("results", res) if isinstance(res, dict) else res
            live_ctx["faqs"] = [{"q": f["question"], "a": f["answer"]} for f in faqs[:10]]
            tool_status = "ok"
    except Exception as exc:
        logger.warning("Tool %s failed: %s", selected_tool, exc)
        tool_status = "error"

    llm_start = time.perf_counter()
    reply = await run_agent_turn(session, user_text, backend_context=live_ctx)
    llm_latency = round(time.perf_counter() - llm_start, 3)

    return {
        "reply": reply,
        "intent": intent,
        "tool": selected_tool,
        "tool_status": tool_status,
        "llm_latency": llm_latency,
        "total_latency": round(time.perf_counter() - t0, 3),
    }

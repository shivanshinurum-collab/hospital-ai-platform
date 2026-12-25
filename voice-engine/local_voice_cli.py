import asyncio
from collections import deque
import os
import subprocess
import tempfile
import time

import numpy as np

from conversation_manager import process_user_utterance
from state_machine import CallSession, ConversationState
from stt import stt_engine
from tools import api, find_patient, get_faqs, get_services
from tts import tts_engine

SAMPLE_RATE = 16000
CHANNELS = 1
CHUNK_DURATION = 0.1  # 100ms chunks
CHUNK_SAMPLES = int(SAMPLE_RATE * CHUNK_DURATION)

SILENCE_THRESHOLD = 450.0  # RMS threshold for 16-bit PCM
SILENCE_DURATION_SEC = 1.2
MIN_SPEECH_SEC = 0.4
MAX_UTTERANCE_SEC = 20.0
PRE_SPEECH_CHUNKS = 3  # 300ms pre-buffer

GOODBYE_KEYWORDS = ("alvida", "bye", "goodbye", "rakhta hoon", "rakhti hoon", "अलविदा", "बाय")


def play_hindi_text(text: str):
    """Synthesize Hindi text with Lekha and play via macOS afplay (half-duplex)."""
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        wav_path = tmp.name
    try:
        res = tts_engine.synthesize_to_file(text, wav_path)
        if res["ok"]:
            subprocess.run(["afplay", wav_path], check=False)
    finally:
        if os.path.exists(wav_path):
            os.remove(wav_path)


def listen_with_vad(
    sample_rate: int = SAMPLE_RATE,
    silence_threshold: float = SILENCE_THRESHOLD,
    silence_duration: float = SILENCE_DURATION_SEC,
    min_speech: float = MIN_SPEECH_SEC,
    max_utterance: float = MAX_UTTERANCE_SEC,
) -> bytes:
    """
    Continuously listen to the microphone using energy-based VAD.
    Automatically starts recording on speech and stops after `silence_duration` of silence.
    """
    import sounddevice as sd

    print("\n[LISTENING] बोलिए...")
    pre_buffer = deque(maxlen=PRE_SPEECH_CHUNKS)
    speech_chunks = []
    speaking = False
    silence_chunks = 0
    max_chunks = int(max_utterance / CHUNK_DURATION)
    silence_limit = int(silence_duration / CHUNK_DURATION)
    min_speech_chunks = int(min_speech / CHUNK_DURATION)

    try:
        with sd.InputStream(samplerate=sample_rate, channels=CHANNELS, dtype="int16", blocksize=CHUNK_SAMPLES) as stream:
            for _ in range(max_chunks):
                data, _ = stream.read(CHUNK_SAMPLES)
                rms = float(np.sqrt(np.mean(data.astype(np.float32) ** 2)))

                if rms > silence_threshold:
                    if not speaking:
                        speaking = True
                        speech_chunks.extend(pre_buffer)
                    speech_chunks.append(data.copy())
                    silence_chunks = 0
                else:
                    if speaking:
                        speech_chunks.append(data.copy())
                        silence_chunks += 1
                        if silence_chunks >= silence_limit:
                            break
                    else:
                        pre_buffer.append(data.copy())
    except Exception as exc:
        print(f"[WARN] Microphone stream error ({exc}), retrying...")
        time.sleep(0.5)
        return b""

    if len(speech_chunks) < min_speech_chunks:
        return b""
    return np.concatenate(speech_chunks, axis=0).tobytes()


async def load_hospital_context() -> dict:
    """Fetch verified hospital, branches, and doctors from Django APIs."""
    try:
        hospitals = await api.request("GET", "/hospitals/")
        h_list = hospitals.get("results", hospitals) if isinstance(hospitals, dict) else hospitals
        if not h_list:
            return {}
        hosp = next((h for h in h_list if h.get("slug") == "aarogya-hospital"), h_list[0])
        hid = hosp["id"]
        doctors = await api.request("GET", "/doctors/", params={"hospital": hid, "is_active": "true"})
        d_list = doctors.get("results", doctors) if isinstance(doctors, dict) else doctors
        services = await get_services(hid)
        s_list = services.get("results", services) if isinstance(services, dict) else services
        faqs = await get_faqs(hid)
        f_list = faqs.get("results", faqs) if isinstance(faqs, dict) else faqs
        return {
            "hospital_id": hid,
            "hospital": hosp["name"],
            "branches": [b["name"] for b in hosp.get("branches", [])],
            "doctors": [
                {"name": d["full_name"], "specialization": d["specialization_name"], "fee": d["consultation_fee"]}
                for d in d_list
            ],
            "services": [{"name": s["name"], "price": s["price"]} for s in s_list],
            "faqs": [{"q": f["question"], "a": f["answer"]} for f in f_list],
        }
    except Exception as exc:
        print(f"[WARN] Could not load Django API context (ensure Django is running & SERVICE_EMAIL/SERVICE_PASSWORD are set): {exc}")
        return {}


async def main():
    print("=== Aarogya Multispeciality Hospital — AI Hindi Voice Receptionist ===")
    print("Loading TTS model... Please wait.")
    tts_engine.load_model()
    print("Press Ctrl+C anytime to exit.\n")
    session = CallSession(call_id="local-cli-1", hospital_id="aarogya-hospital")
    backend_context = await load_hospital_context()
    if backend_context.get("hospital_id"):
        session.hospital_id = backend_context["hospital_id"]

    greeting = "नमस्ते! आरोग्य मल्टीस्पेशलिटी हॉस्पिटल में आपका स्वागत है। जी बताइए, मैं आपकी क्या मदद कर सकती हूँ?"
    print(f"[AI] {greeting}")
    play_hindi_text(greeting)

    try:
        while session.state != ConversationState.END_CALL:
            try:
                pcm_bytes = await asyncio.to_thread(listen_with_vad)
            except Exception as mic_err:
                print(f"[WARN] Microphone read error: {mic_err}. Retrying...")
                await asyncio.sleep(0.5)
                continue
            if not pcm_bytes:
                no_input_msg = session.handle_no_input()
                if no_input_msg:
                    print(f"[AI] {no_input_msg}")
                    play_hindi_text(no_input_msg)
                continue

            stt_res = stt_engine.transcribe_pcm(pcm_bytes, sample_rate=SAMPLE_RATE, language="hi")
            user_text = stt_res["text"]

            if not user_text:
                repeat_msg = "क्षमा करें, मैं ठीक से सुन नहीं पाई। कृपया दोबारा बोलें।"
                print(f"[AI] {repeat_msg}")
                play_hindi_text(repeat_msg)
                continue

            print(f"[USER] {user_text}")
            if any(kw in user_text.lower() for kw in GOODBYE_KEYWORDS):
                bye_msg = "धन्यवाद! आपका दिन शुभ हो। नमस्ते।"
                print(f"[AI] {bye_msg}")
                play_hindi_text(bye_msg)
                session.state = ConversationState.END_CALL
                break

            turn = await process_user_utterance(session, user_text, backend_context)
            reply = turn["reply"]
            print(f"[DEBUG] intent={turn['intent']} tool={turn['tool']} ({turn['tool_status']}) llm={turn['llm_latency']}s")
            print(f"[AI] {reply}")
            play_hindi_text(reply)
    except (KeyboardInterrupt, asyncio.CancelledError):
        print("\n[EXIT] Call ended by user.")


if __name__ == "__main__":
    asyncio.run(main())

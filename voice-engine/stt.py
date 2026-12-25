import io
import logging
import time
import wave

import numpy as np

from config import settings

logger = logging.getLogger(__name__)

HINDI_HOSPITAL_PROMPT = (
    "नमस्ते, आरोग्य मल्टीस्पेशलिटी हॉस्पिटल, इंदौर, विजय नगर, भंवरकुआ, "
    "डॉक्टर, अपॉइंटमेंट बुक, कैंसिल, रीशेड्यूल, स्लॉट, फीस, ऑर्थोपेडिक, कार्डियोलॉजिस्ट।"
)


HINDI_AUTO_CORRECTIONS = {
    "दोक्तर्स": "डॉक्टर्स",
    "दोक्तर": "डॉक्टर",
    "डोक्तर्स": "डॉक्टर्स",
    "डोक्तर": "डॉक्टर",
    "अपॉट्मेंट": "अपॉइंटमेंट",
    "अपोइंट": "अपॉइंटमेंट",
    "विजेनागल": "विजय नगर",
    "भवरकुआ": "भंवरकुआ",
    "हस्पीटल": "अस्पताल",
    "हुस्पिटल": "अस्पताल",
    "अस्पिटल": "अस्पताल",
}


def auto_correct_hindi_stt(text: str) -> str:
    for wrong, right in HINDI_AUTO_CORRECTIONS.items():
        text = text.replace(wrong, right)
    return text


class HindiSTTEngine:
    """Modular, singleton-cached Faster-Whisper STT engine for Hindi & Hinglish."""

    def __init__(self, model_size: str | None = None, device: str | None = None, compute_type: str = "int8"):
        self.model_size = model_size or settings.whisper_model
        self.device = device or settings.whisper_device
        self.compute_type = compute_type
        self._model = None

    def load_model(self):
        if self._model is None:
            from faster_whisper import WhisperModel

            self._model = WhisperModel(
                self.model_size,
                device=self.device,
                compute_type=self.compute_type,
            )
        return self._model

    @staticmethod
    def preprocess_pcm(pcm_bytes: bytes) -> np.ndarray:
        """Convert 16-bit PCM to float32, remove DC offset, and normalize gently without clipping."""
        audio = np.frombuffer(pcm_bytes, dtype=np.int16).astype(np.float32) / 32768.0
        audio = audio - np.mean(audio)
        peak = float(np.max(np.abs(audio)))
        if peak > 0.01:
            target_peak = 0.7
            if peak < 0.3:
                audio = np.clip(audio * (target_peak / peak), -1.0, 1.0)
        return audio

    def transcribe_pcm(
        self,
        pcm_bytes: bytes,
        sample_rate: int = 16000,
        language: str | None = "hi",
        beam_size: int = 5,
    ) -> dict:
        """Transcribe raw 16-bit PCM bytes. Returns text, detected language, duration_seconds, and error."""
        start = time.perf_counter()
        if not pcm_bytes or len(pcm_bytes) < 320:
            return {
                "text": "",
                "language": language or "hi",
                "duration_seconds": round(time.perf_counter() - start, 4),
                "error": "Empty or too short audio",
            }

        try:
            audio = self.preprocess_pcm(pcm_bytes)
        except Exception as exc:
            return {
                "text": "",
                "language": language or "hi",
                "duration_seconds": round(time.perf_counter() - start, 4),
                "error": f"Invalid PCM audio: {exc}",
            }

        try:
            model = self.load_model()
            segments, info = model.transcribe(
                audio,
                language=language,
                task="transcribe",
                beam_size=beam_size,
                vad_filter=True,
                condition_on_previous_text=False,
                no_speech_threshold=0.7,
                compression_ratio_threshold=1.8,
                log_prob_threshold=-1.0,
                temperature=0.0,
            )
            seg_list = [s for s in segments if getattr(s, "avg_logprob", 0.0) > -0.8]
            text = " ".join(seg.text.strip() for seg in seg_list).strip()
            text = auto_correct_hindi_stt(text)
            # Filter out Whisper repetition hallucinations (e.g. "अपने अपने अपने...")
            words = text.split()
            if len(words) >= 4 and len(set(words)) <= max(2, len(words) // 3):
                text = ""
            detected_lang = getattr(info, "language", language) or "hi"
            return {
                "text": text,
                "language": detected_lang,
                "duration_seconds": round(time.perf_counter() - start, 4),
                "error": None,
            }
        except Exception as exc:
            logger.exception("STT transcription failed")
            return {
                "text": "",
                "language": language or "hi",
                "duration_seconds": round(time.perf_counter() - start, 4),
                "error": str(exc),
            }

    def transcribe_wav(self, wav_source: str | bytes, language: str | None = "hi") -> dict:
        """Transcribe a WAV file path or WAV bytes."""
        start = time.perf_counter()
        try:
            wf_ctx = wave.open(wav_source, "rb") if isinstance(wav_source, str) else wave.open(io.BytesIO(wav_source), "rb")
            with wf_ctx as wf:
                sample_rate = wf.getframerate()
                pcm_bytes = wf.readframes(wf.getnframes())
        except Exception as exc:
            return {
                "text": "",
                "language": language or "hi",
                "duration_seconds": round(time.perf_counter() - start, 4),
                "error": f"Invalid WAV audio: {exc}",
            }

        return self.transcribe_pcm(pcm_bytes, sample_rate=sample_rate, language=language)


stt_engine = HindiSTTEngine()

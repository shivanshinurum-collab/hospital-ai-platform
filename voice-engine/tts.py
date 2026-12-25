import logging
import os
import shutil
import subprocess
import tempfile
import time

logger = logging.getLogger(__name__)

PRONUNCIATION_MAP = {
    "Dr.": "डॉक्टर ",
    "डॉ.": "डॉक्टर ",
    "₹": "रुपये ",
    "ECG": "ई सी जी",
    "CBC": "सी बी सी",
}


def normalize_for_tts(text: str) -> str:
    for src, dst in PRONUNCIATION_MAP.items():
        text = text.replace(src, dst)
    return text


class HindiTTSEngine:
    """Instant (~0.5s) local Hindi TTS using macOS native 'say -v Lekha' and 'afconvert'."""

    def __init__(self, voice: str = "Lekha", sample_rate: int = 8000, timeout: float = 15.0):
        self.voice = voice
        self.sample_rate = sample_rate
        self.timeout = timeout

    def is_available(self) -> bool:
        return shutil.which("say") is not None and shutil.which("afconvert") is not None

    def load_model(self):
        pass

    def unload_model(self):
        pass

    def synthesize_to_file(self, text: str, output_path: str) -> dict:
        start = time.perf_counter()
        if not text or not text.strip():
            return {"ok": False, "output_path": output_path, "duration_seconds": 0.0, "error": "Empty text"}

        if not self.is_available():
            return {"ok": False, "output_path": output_path, "duration_seconds": 0.0, "error": "macOS say/afconvert not available"}

        tmp_aiff = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".aiff", delete=False) as f:
                tmp_aiff = f.name

            subprocess.run(
                ["say", "-v", self.voice, "-r", "165", "-o", tmp_aiff, normalize_for_tts(text.strip())],
                check=True,
                timeout=self.timeout,
                capture_output=True,
            )

            subprocess.run(
                [
                    "afconvert",
                    "-f", "WAVE",
                    "-d", f"LEI16@{self.sample_rate}",
                    "-c", "1",
                    tmp_aiff,
                    output_path,
                ],
                check=True,
                timeout=self.timeout,
                capture_output=True,
            )

            return {
                "ok": True,
                "output_path": output_path,
                "duration_seconds": round(time.perf_counter() - start, 4),
                "error": None,
            }
        except subprocess.TimeoutExpired:
            return {"ok": False, "output_path": output_path, "duration_seconds": round(time.perf_counter() - start, 4), "error": "TTS subprocess timed out"}
        except Exception as exc:
            logger.exception("TTS synthesis failed")
            return {"ok": False, "output_path": output_path, "duration_seconds": round(time.perf_counter() - start, 4), "error": str(exc)}
        finally:
            if tmp_aiff and os.path.exists(tmp_aiff):
                os.remove(tmp_aiff)

    def synthesize(self, text: str) -> bytes:
        tmp_wav = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                tmp_wav = f.name
            res = self.synthesize_to_file(text, tmp_wav)
            if not res["ok"]:
                return b""
            with open(tmp_wav, "rb") as f:
                return f.read()
        finally:
            if tmp_wav and os.path.exists(tmp_wav):
                os.remove(tmp_wav)


tts_engine = HindiTTSEngine()

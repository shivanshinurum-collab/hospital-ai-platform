import io
import resource
import subprocess
import tempfile
import unittest
import wave

from stt import HindiSTTEngine, stt_engine


def make_silent_wav(duration_sec: float = 1.0, sample_rate: int = 16000) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(b"\x00\x00" * int(duration_sec * sample_rate))
    return buf.getvalue()


class STTTests(unittest.TestCase):
    def test_empty_audio(self):
        res = stt_engine.transcribe_pcm(b"")
        self.assertEqual(res["text"], "")
        self.assertIsNotNone(res["error"])

    def test_invalid_wav_audio(self):
        res = stt_engine.transcribe_wav(b"not-a-valid-wav-file")
        self.assertEqual(res["text"], "")
        self.assertIn("Invalid WAV", res["error"])

    def test_missing_model_handling(self):
        bad_engine = HindiSTTEngine(model_size="nonexistent-whisper-model-xyz")
        res = bad_engine.transcribe_wav(make_silent_wav(0.5))
        self.assertEqual(res["text"], "")
        self.assertIsNotNone(res["error"])

    def test_real_small_int8_english_and_hindi_benchmark(self):
        # Generate a real English WAV using macOS `say`
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=True) as tmp:
            subprocess.run(
                ["say", "-o", tmp.name, "--data-format=LEI16@16000", "Hello, I want to book an appointment."],
                check=True,
            )
            res_en = stt_engine.transcribe_wav(tmp.name, language="en")
            self.assertIsNone(res_en["error"])
            self.assertIn("appointment", res_en["text"].lower())
            print(f"\n[EN Speech] text='{res_en['text']}' lang={res_en['language']} latency={res_en['duration_seconds']}s")

        # Silent/noise WAV with Hindi language setting
        res_hi_silent = stt_engine.transcribe_wav(make_silent_wav(1.0), language="hi")
        self.assertIsNone(res_hi_silent["error"])
        self.assertEqual(res_hi_silent["text"], "")

        max_rss_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024 * 1024)
        print(f"[Benchmark] Max RSS RAM: {max_rss_mb:.1f} MB | Silent HI latency: {res_hi_silent['duration_seconds']}s")


if __name__ == "__main__":
    unittest.main()

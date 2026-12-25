import io
import os
import tempfile
import unittest
import wave

from tts import HindiTTSEngine, tts_engine


class TTSTests(unittest.TestCase):
    def test_is_available(self):
        self.assertTrue(tts_engine.is_available())

    def test_empty_input(self):
        res = tts_engine.synthesize_to_file("", "/tmp/unused.wav")
        self.assertFalse(res["ok"])
        self.assertEqual(tts_engine.synthesize("   "), b"")

    def test_invalid_output_path(self):
        res = tts_engine.synthesize_to_file("नमस्ते", "/nonexistent_dir_xyz/out.wav")
        self.assertFalse(res["ok"])
        self.assertIsNotNone(res["error"])

    def test_hindi_and_hinglish_synthesis_and_wav_format(self):
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            out_path = tmp.name
        try:
            res = tts_engine.synthesize_to_file("नमस्ते! आपका स्वागत है।", out_path)
            self.assertTrue(res["ok"], res.get("error"))
            self.assertTrue(os.path.exists(out_path))

            with wave.open(out_path, "rb") as wf:
                self.assertEqual(wf.getnchannels(), 1)
                self.assertEqual(wf.getframerate(), 8000)
                self.assertEqual(wf.getsampwidth(), 2)  # 16-bit PCM
                self.assertGreater(wf.getnframes(), 0)

            wav_bytes = tts_engine.synthesize("Aapka appointment kal subah 10 baje confirm ho gaya hai.")
            self.assertGreater(len(wav_bytes), 44)
            print(f"\n[TTS] 8000Hz Mono 16-bit WAV generated in {res['duration_seconds']}s")
        finally:
            if os.path.exists(out_path):
                os.remove(out_path)


if __name__ == "__main__":
    unittest.main()

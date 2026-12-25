import os
import tempfile
import unittest
import wave

from tts import tts_engine

TEST_SENTENCES = [
    "नमस्ते! आरोग्य मल्टीस्पेशलिटी हॉस्पिटल में आपका स्वागत है।",
    "मैं आपकी अपॉइंटमेंट बुक करने में मदद कर सकती हूँ।",
    "हमारे अस्पताल में आठ विशेषज्ञ डॉक्टर उपलब्ध हैं।",
    "डॉ. अमित शर्मा की कंसल्टेशन फीस पाँच सौ रुपये है।",
    "आपकी अपॉइंटमेंट सफलतापूर्वक बुक हो गई है।",
]


class TTSPronunciationTests(unittest.TestCase):
    def test_all_5_hindi_sentences_with_lekha(self):
        for idx, sentence in enumerate(TEST_SENTENCES, 1):
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                out_path = tmp.name
            try:
                res = tts_engine.synthesize_to_file(sentence, out_path)
                self.assertTrue(res["ok"], res.get("error"))
                with wave.open(out_path, "rb") as wf:
                    self.assertEqual(wf.getnchannels(), 1)
                    self.assertEqual(wf.getframerate(), 8000)
                    self.assertEqual(wf.getsampwidth(), 2)
                print(f"[TTS {idx}/5] {res['duration_seconds']}s | {sentence}")
            finally:
                if os.path.exists(out_path):
                    os.remove(out_path)


if __name__ == "__main__":
    unittest.main()

import asyncio
import unittest

from agent import run_agent_turn
from ollama_client import FALLBACK_HINDI_ERROR, OllamaClient
from state_machine import CallSession, ConversationState
from stt import stt_engine
from test_stt import make_silent_wav
from tts import tts_engine


class VoicePipelineTests(unittest.TestCase):
    def test_empty_audio_not_sent_to_llm(self):
        session = CallSession(call_id="pipe-1", hospital_id="aarogya-hospital")
        stt_res = stt_engine.transcribe_wav(make_silent_wav(0.5), language="hi")
        self.assertEqual(stt_res["text"], "")
        msg = session.handle_no_input()
        self.assertIsNotNone(msg)
        self.assertEqual(len(session.history), 0)

    def test_ollama_timeout_returns_polite_hindi_error(self):
        session = CallSession(call_id="pipe-2", hospital_id="aarogya-hospital")
        bad_client = OllamaClient(base_url="http://127.0.0.1:19999", timeout=1.0)
        reply = asyncio.run(run_agent_turn(session, "नमस्ते", ollama=bad_client))
        self.assertEqual(reply, FALLBACK_HINDI_ERROR)
        wav = tts_engine.synthesize(reply)
        self.assertGreater(len(wav), 44)


if __name__ == "__main__":
    unittest.main()

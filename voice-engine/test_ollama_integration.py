import asyncio
import unittest

from agent import run_agent_turn
from ollama_client import FALLBACK_HINDI_ERROR, OllamaClient
from state_machine import CallSession


class OllamaIntegrationTests(unittest.TestCase):
    def test_live_ollama_hindi_response(self):
        session = CallSession(call_id="live-1", hospital_id="hosp-1")
        reply = asyncio.run(run_agent_turn(session, "नमस्ते, मुझे डॉक्टर से अपॉइंटमेंट बुक करना है।"))
        self.assertTrue(len(reply) > 0)
        self.assertNotEqual(reply, FALLBACK_HINDI_ERROR)

    def test_missing_ollama_service_graceful_fallback(self):
        bad_client = OllamaClient(base_url="http://127.0.0.1:19999", timeout=2.0)
        session = CallSession(call_id="err-1", hospital_id="hosp-1")
        reply = asyncio.run(run_agent_turn(session, "नमस्ते", ollama=bad_client))
        self.assertEqual(reply, FALLBACK_HINDI_ERROR)

    def test_invalid_model_graceful_fallback(self):
        bad_model_client = OllamaClient(model="nonexistent-model:99b", timeout=5.0)
        session = CallSession(call_id="err-2", hospital_id="hosp-1")
        reply = asyncio.run(run_agent_turn(session, "नमस्ते", ollama=bad_model_client))
        self.assertEqual(reply, FALLBACK_HINDI_ERROR)


if __name__ == "__main__":
    unittest.main()

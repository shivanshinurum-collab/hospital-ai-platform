import asyncio
import unittest

from agent import run_agent_turn
from state_machine import CallSession, ConversationState
from stt import stt_engine
from test_stt import make_silent_wav
from tts import tts_engine


class E2EVoicePipelineTests(unittest.TestCase):
    def test_silence_triggers_no_input_and_end_call(self):
        session = CallSession(call_id="e2e-silence", hospital_id="h1")
        for _ in range(3):
            stt_res = stt_engine.transcribe_wav(make_silent_wav(0.5), language="hi")
            self.assertEqual(stt_res["text"], "")
            msg = session.handle_no_input()
            self.assertIsNotNone(msg)
        self.assertEqual(session.state, ConversationState.END_CALL)

    def test_agent_to_tts_pipeline_with_verified_context(self):
        session = CallSession(call_id="e2e-1", hospital_id="h1")
        verified_ctx = {
            "doctors": [{"name": "Dr. Amit Sharma", "specialization": "Cardiology", "fee": 1000}],
            "note": "No booking made yet.",
        }
        reply = asyncio.run(
            run_agent_turn(
                session,
                "क्या कार्डियोलॉजी के डॉक्टर उपलब्ध हैं?",
                backend_context=verified_ctx,
            )
        )
        self.assertTrue(len(reply) > 0)
        wav_bytes = tts_engine.synthesize(reply)
        self.assertGreater(len(wav_bytes), 44)


if __name__ == "__main__":
    unittest.main()

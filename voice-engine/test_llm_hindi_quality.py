import asyncio
import time
import unittest

from agent import LEAKAGE_MARKERS, run_agent_turn
from state_machine import CallSession


class LLMHindiQualityTests(unittest.TestCase):
    def test_hindi_responses_and_no_prompt_leakage(self):
        session = CallSession(call_id="llm-test-1", hospital_id="aarogya-hospital")
        verified_ctx = {
            "hospital": "Aarogya Multispeciality Hospital",
            "branches": ["Vijay Nagar, Indore", "Bhawarkua, Indore"],
            "doctors": [
                {"name": "Dr. Amit Sharma", "specialization": "Orthopedic", "fee": 500, "branch": "Vijay Nagar, Indore"}
            ],
        }
        prompts = [
            "नमस्ते, मुझे हड्डियों के डॉक्टर से मिलना है।",
            "डॉक्टर अमित शर्मा की फीस कितनी है?",
        ]
        for p in prompts:
            t0 = time.perf_counter()
            reply = asyncio.run(run_agent_turn(session, p, backend_context=verified_ctx))
            latency = round(time.perf_counter() - t0, 3)
            print(f"\n[LLM] Q: {p}\n[LLM] A ({latency}s): {reply}")
            self.assertTrue(len(reply) > 0)
            for marker in LEAKAGE_MARKERS:
                self.assertNotIn(marker, reply)


if __name__ == "__main__":
    unittest.main()

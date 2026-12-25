import unittest

from state_machine import CallSession, ConversationState
from tools import TOOL_REGISTRY


class VoiceEngineUnitTests(unittest.TestCase):
    def test_state_machine_barge_in_and_no_input(self):
        session = CallSession(call_id="c1", hospital_id="h1")
        self.assertEqual(session.state, ConversationState.GREETING)

        session.is_speaking = True
        session.handle_barge_in()
        self.assertFalse(session.is_speaking)

        # 3 no-inputs -> END_CALL
        self.assertIsNotNone(session.handle_no_input())
        self.assertIsNotNone(session.handle_no_input())
        final_msg = session.handle_no_input()
        self.assertIsNotNone(final_msg)
        self.assertEqual(session.state, ConversationState.END_CALL)

    def test_all_14_tools_registered(self):
        expected = {
            "get_hospital_info",
            "get_branches",
            "search_specializations",
            "search_doctors",
            "get_doctor_details",
            "get_available_slots",
            "find_patient",
            "register_patient",
            "book_appointment",
            "get_patient_appointments",
            "cancel_appointment",
            "reschedule_appointment",
            "transfer_to_human",
            "end_call",
            "get_services",
            "get_faqs",
        }
        self.assertEqual(set(TOOL_REGISTRY.keys()), expected)


if __name__ == "__main__":
    unittest.main()

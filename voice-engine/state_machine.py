from enum import Enum


class ConversationState(str, Enum):
    GREETING = "GREETING"
    IDENTIFY_INTENT = "IDENTIFY_INTENT"
    SELECT_BRANCH = "SELECT_BRANCH"
    SELECT_SPECIALIZATION = "SELECT_SPECIALIZATION"
    SELECT_DOCTOR = "SELECT_DOCTOR"
    CHECK_AVAILABILITY = "CHECK_AVAILABILITY"
    SELECT_SLOT = "SELECT_SLOT"
    PATIENT_IDENTIFICATION = "PATIENT_IDENTIFICATION"
    PATIENT_DETAILS = "PATIENT_DETAILS"
    FINAL_CONFIRMATION = "FINAL_CONFIRMATION"
    BOOK_APPOINTMENT = "BOOK_APPOINTMENT"
    CONFIRM_SUCCESS = "CONFIRM_SUCCESS"
    END_CALL = "END_CALL"


class CallSession:
    """Tracks state, barge-in, no-input retries, and collected booking context for a call."""

    def __init__(self, call_id: str, hospital_id: str, branch_id: str | None = None):
        self.call_id = call_id
        self.hospital_id = hospital_id
        self.branch_id = branch_id
        self.state = ConversationState.GREETING
        self.no_input_count = 0
        self.max_no_input = 3
        self.is_speaking = False
        self.context: dict = {}
        self.history: list[dict] = []

    def handle_barge_in(self):
        """Stop current TTS playback when patient starts speaking."""
        if self.is_speaking:
            self.is_speaking = False

    def handle_no_input(self) -> str | None:
        self.no_input_count += 1
        if self.no_input_count >= self.max_no_input:
            self.state = ConversationState.END_CALL
            return "क्षमा करें, आपकी आवाज़ नहीं आ रही है। कृपया थोड़ी देर बाद पुनः कॉल करें। धन्यवाद।"
        return "क्षमा करें, मैं सुन नहीं पाई। कृपया फिर से बोलें।"

    def reset_no_input(self):
        self.no_input_count = 0

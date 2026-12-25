import json
import logging

from ollama_client import OllamaClient
from state_machine import CallSession

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """आप एक अस्पताल की विनम्र, मधुर और पेशेवर महिला रिसेप्शनिस्ट हैं।
आपका नाम या अस्पताल का नाम हमेशा नीचे दिए गए सत्यापित अस्पताल डेटा से लें।
आपका कार्य केवल इन 5 कामों तक सीमित है:
1. अस्पताल के बारे में जानकारी देना (पता, ब्रांच, समय, सेवाएं)।
2. डॉक्टरों के बारे में बताना (नाम, विशेषज्ञता, फीस)।
3. मरीज़ की समस्या समझकर सही विशेषज्ञ डॉक्टर सुझाना।
4. मरीज़ की बुनियादी जानकारी लेना (नाम और मोबाइल नंबर)।
5. अपॉइंटमेंट बुक, कैंसिल या रीशेड्यूल करना।

सख्त नियम:
- हमेशा शालीन, स्नेहपूर्ण और शुद्ध हिंदी (स्त्रीलिंग) में 1-2 छोटे वाक्य बोलें।
- एक बार में केवल एक ही प्रश्न पूछें।
- केवल दिए गए सत्यापित अस्पताल डेटा से ही उत्तर दें; कभी भी डॉक्टर, फीस या स्लॉट अपने मन से न बनाएं।
- यदि मरीज़ अस्पताल/अपॉइंटमेंट के अलावा कोई अन्य बात पूछे, तो विनम्रता से कहें: "माफ़ कीजिए, मैं अस्पताल की रिसेप्शनिस्ट हूँ और केवल अस्पताल, डॉक्टरों और अपॉइंटमेंट से जुड़ी सहायता ही कर सकती हूँ।"
- किसी बीमारी का निदान न करें और न ही दवाई बताएं। आपातकालीन स्थिति में तुरंत 108 या 112 पर कॉल करने को कहें।
"""

LEAKAGE_MARKERS = ("सिस्टम प्रॉम्प्ट", "नियम:", "आधार नंबर", "अनावश्यक निजी जानकारी", "AI रिसेप्शनिस्ट नहीं हूं")

default_ollama = OllamaClient()


def _sanitize_reply(reply: str) -> str:
    """Prevent accidental system-prompt leakage from small local models."""
    if any(marker in reply for marker in LEAKAGE_MARKERS):
        return "जी बताइए, मैं आपकी क्या मदद कर सकती हूँ?"
    return reply


async def run_agent_turn(
    session: CallSession,
    user_text: str,
    ollama: OllamaClient | None = None,
    backend_context: dict | None = None,
) -> str:
    """
    Run one conversational turn with local Ollama.
    Uses strictly ONE system message at index 0 to prevent prompt leakage.
    """
    session.reset_no_input()
    session.history.append({"role": "user", "content": user_text})

    system_content = SYSTEM_PROMPT
    if backend_context:
        system_content += f"\nसत्यापित अस्पताल जानकारी: {json.dumps(backend_context, ensure_ascii=False)}"

    messages = [{"role": "system", "content": system_content}]
    messages.extend(session.history[-10:])

    client = ollama or default_ollama
    result = await client.chat(messages)
    reply = _sanitize_reply(result["content"])
    session.history.append({"role": "assistant", "content": reply})
    return reply

import logging

import httpx

from config import settings

logger = logging.getLogger(__name__)

FALLBACK_HINDI_ERROR = (
    "क्षमा करें, अभी तकनीकी समस्या के कारण मैं आपकी सहायता नहीं कर पा रही हूँ। "
    "कृपया थोड़ी देर बाद प्रयास करें या रिसेप्शन से बात करें।"
)


class OllamaClient:
    """Async client for local Ollama /api/chat inference."""

    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        temperature: float | None = None,
        num_ctx: int | None = None,
        timeout: float | None = None,
    ):
        self.base_url = (base_url or settings.ollama_base_url).rstrip("/")
        self.model = model or settings.ollama_model
        self.temperature = settings.ollama_temperature if temperature is None else temperature
        self.num_ctx = settings.ollama_num_ctx if num_ctx is None else num_ctx
        self.timeout = settings.ollama_timeout if timeout is None else timeout

    async def chat(self, messages: list[dict]) -> dict:
        """
        Send chat messages to Ollama /api/chat.
        Returns {"ok": True, "content": "..."} on success,
        or {"ok": False, "error": "...", "content": FALLBACK_HINDI_ERROR} on failure.
        """
        url = f"{self.base_url}/api/chat"
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "think": False,
            "options": {
                "temperature": self.temperature,
                "num_ctx": self.num_ctx,
            },
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                resp = await client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
                content = data.get("message", {}).get("content", "").strip()
                if not content:
                    # Retry once if model returned empty content
                    payload["options"]["temperature"] = 0.4
                    resp2 = await client.post(url, json=payload)
                    resp2.raise_for_status()
                    content = resp2.json().get("message", {}).get("content", "").strip()
                if not content:
                    return {"ok": False, "error": "Empty response from Ollama", "content": "जी, कृपया अपना प्रश्न एक बार फिर से दोहराएं।"}
                return {"ok": True, "content": content}
        except httpx.ConnectError as exc:
            logger.error("Ollama connection failed at %s: %s", url, exc)
            return {"ok": False, "error": f"Connection error: {exc}", "content": FALLBACK_HINDI_ERROR}
        except httpx.TimeoutException as exc:
            logger.error("Ollama request timed out at %s: %s", url, exc)
            return {"ok": False, "error": f"Timeout: {exc}", "content": FALLBACK_HINDI_ERROR}
        except httpx.HTTPStatusError as exc:
            logger.error("Ollama HTTP error %s: %s", exc.response.status_code, exc.response.text)
            return {"ok": False, "error": f"HTTP {exc.response.status_code}", "content": FALLBACK_HINDI_ERROR}
        except Exception as exc:
            logger.exception("Unexpected Ollama error")
            return {"ok": False, "error": str(exc), "content": FALLBACK_HINDI_ERROR}

from pydantic_settings import BaseSettings


class VoiceEngineSettings(BaseSettings):
    django_api_base_url: str = "http://127.0.0.1:8000/api/v1"
    service_email: str = ""
    service_password: str = ""

    llm_provider: str = "ollama"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "hf.co/pankajpandey-dev/Qwen3-4B-Hindi-Instruct-v2-GGUF:Q8_0"
    ollama_temperature: float = 0.2
    ollama_num_ctx: int = 4096
    ollama_timeout: float = 45.0

    stt_provider: str = "indicconformer"
    stt_model: str = "ai4bharat/indicconformer_stt_hi_hybrid_ctc_rnnt_large"
    hf_token: str = ""
    whisper_model: str = "large-v3-turbo"
    whisper_device: str = "cpu"

    tts_provider: str = "indicf5"
    tts_model: str = "ai4bharat/IndicF5"

    language: str = "hi"
    output_script: str = "devanagari"
    audiosocket_host: str = "0.0.0.0"
    audiosocket_port: int = 9092

    class Config:
        env_file = ".env"


settings = VoiceEngineSettings()

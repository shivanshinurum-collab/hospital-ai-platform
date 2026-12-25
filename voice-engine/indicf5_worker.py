import json
import os
import sys
import time
import torch
import torchaudio
import soundfile as sf
from transformers import AutoModel


def _sf_load(path, *args, **kwargs):
    data, sr = sf.read(path, dtype="float32")
    t = torch.from_numpy(data)
    return (t.unsqueeze(0) if t.ndim == 1 else t.T), sr


torchaudio.load = _sf_load


def main():
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    if os.path.exists(env_path):
        with open(env_path) as f:
            for line in f:
                if "=" in line and not line.strip().startswith("#"):
                    k, v = line.strip().split("=", 1)
                    os.environ.setdefault(k, v)

    tts_model = os.environ.get("TTS_MODEL", "ai4bharat/IndicF5")
    hf_token = os.environ.get("HF_TOKEN")
    ref_wav = os.path.join(os.path.dirname(__file__), "assets", "ref_hindi_female.wav")
    ref_text = "नमस्ते, मैं आरोग्य अस्पताल की रिसेप्शनिस्ट हूँ।"

    t0 = time.perf_counter()
    model = AutoModel.from_pretrained(
        tts_model,
        trust_remote_code=True,
        token=hf_token,
        low_cpu_mem_usage=False,
    )
    if torch.backends.mps.is_available():
        try:
            model = model.to("mps")
        except Exception:
            pass
    print(json.dumps({"ready": True, "load_seconds": round(time.perf_counter() - t0, 2)}), flush=True)

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            if req.get("cmd") == "quit":
                break
            text = req["text"]
            out_path = req["output_path"]
            t1 = time.perf_counter()
            audio = model(text, ref_audio_path=ref_wav, ref_text=ref_text)
            sf.write(out_path, audio, samplerate=24000)
            print(
                json.dumps({
                    "ok": True,
                    "output_path": out_path,
                    "duration_seconds": round(time.perf_counter() - t1, 4),
                    "error": None,
                }),
                flush=True,
            )
        except Exception as exc:
            print(json.dumps({"ok": False, "output_path": "", "duration_seconds": 0.0, "error": str(exc)}), flush=True)


if __name__ == "__main__":
    main()

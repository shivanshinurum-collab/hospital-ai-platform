import json
import os
import resource
import unittest

from stt import stt_engine

BENCHMARK_DIR = os.path.join(os.path.dirname(__file__), "hindi_benchmark")


def word_error_rate(ref: str, hyp: str) -> float:
    r = ref.split()
    h = hyp.split()
    if not r:
        return 0.0
    d = [[0] * (len(h) + 1) for _ in range(len(r) + 1)]
    for i in range(len(r) + 1):
        d[i][0] = i
    for j in range(len(h) + 1):
        d[0][j] = j
    for i in range(1, len(r) + 1):
        for j in range(1, len(h) + 1):
            cost = 0 if r[i - 1] == h[j - 1] else 1
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost)
    return round(d[len(r)][len(h)] / len(r), 3)


class STTAccuracyBenchmarkTests(unittest.TestCase):
    def test_hindi_benchmark_recordings(self):
        ref_path = os.path.join(BENCHMARK_DIR, "references.json")
        with open(ref_path, "r", encoding="utf-8") as f:
            items = json.load(f)

        tested = 0
        for item in items:
            wav_path = os.path.join(BENCHMARK_DIR, item["file"])
            if not os.path.exists(wav_path):
                continue
            res = stt_engine.transcribe_wav(wav_path, language="hi")
            wer = word_error_rate(item["reference"], res["text"])
            print(
                f"\n[STT] {item['file']} | ref='{item['reference']}' | "
                f"hyp='{res['text']}' | WER={wer} | latency={res['duration_seconds']}s"
            )
            tested += 1

        max_rss_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024 * 1024)
        print(f"\n[STT Benchmark] Real recordings found: {tested}/8 | Max RSS: {max_rss_mb:.1f} MB")


if __name__ == "__main__":
    unittest.main()

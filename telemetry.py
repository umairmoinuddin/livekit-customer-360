"""Aggregate only numeric measurements. Never retain audio or transcript content."""

from collections import deque
from math import ceil, isfinite


class Window:
    keys = (
        "lookup_ms",
        "classification_ms",
        "transcription_delay",
        "end_of_turn_delay",
        "llm_node_ttft",
        "tts_node_ttfb",
        "playback_latency",
    )

    def __init__(self):
        self.values = {key: deque(maxlen=1000) for key in self.keys}
        self.rejections = 0

    def add(self, metrics):
        for key, x in metrics.items():
            if (
                key in self.values
                and type(x) in (int, float)
                and isfinite(x)
                and x >= 0
            ):
                self.values[key].append(x)

    def report(self):
        rows = {}
        for key, samples in self.values.items():
            if samples:
                a = sorted(samples)
                rows[key] = dict(
                    samples=len(a),
                    **{
                        f"p{p}": round(a[ceil(len(a) * p / 100) - 1], 4)
                        for p in (50, 95, 99)
                    },
                )
        return dict(latency_ms=rows, rejected_classifications=self.rejections)

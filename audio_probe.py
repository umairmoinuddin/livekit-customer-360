"""Local macOS speech synthesis into a LiveKit RTC queue without a remote listener."""

import asyncio
import json
import subprocess
import tempfile
import time
import wave
from pathlib import Path

from customer import authorized, local_rows, retrieve


def speech(text, target):
    subprocess.run(
        [
            "say",
            "-o",
            str(target),
            "--file-format=WAVE",
            "--data-format=LEI16@24000",
            text,
        ],
        check=True,
    )
    with wave.open(str(target), "rb") as f:
        if (f.getnchannels(), f.getsampwidth(), f.getframerate()) != (1, 2, 24000):
            raise ValueError("Expected mono PCM16")
        return f.readframes(f.getnframes())


async def run():
    from livekit import rtc

    logs = []
    record = authorized("demo-east", local_rows())
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(20):
            source = rtc.AudioSource(24000, 1, queue_size_ms=500)
            try:
                started = time.perf_counter()
                intent, text = retrieve(record, "where is my package")
                pcm = speech(text, Path(tmp) / f"{i}.wav")
                if len(pcm) < 9600:
                    raise ValueError("Too short")
                for j in range(0, 9600, 960):
                    await source.capture_frame(
                        rtc.AudioFrame(pcm[j : j + 960], 24000, 1, 480)
                    )
                    if not j:
                        first = time.perf_counter()
                before = source.queued_duration
                interrupt = time.perf_counter()
                source.clear_queue()
                await asyncio.wait_for(source.wait_for_playout(), timeout=1)
                stop = time.perf_counter()
                after = source.queued_duration
                logs.append(
                    {
                        "intent": intent,
                        "first_queued_ms": round(1000 * (first - started), 3),
                        "before_ms": round(1000 * before, 3),
                        "clear_ms": round(1000 * (stop - interrupt), 3),
                        "after_ms": round(1000 * after, 3),
                    }
                )
            finally:
                await source.aclose()
    return logs


if __name__ == "__main__":
    print(json.dumps(asyncio.run(run()), indent=2))

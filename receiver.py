"""Two synthetic participants on a disposable local LiveKit server."""

import asyncio
import json
import math
import time
from array import array
from uuid import uuid4
from livekit import api, rtc


async def main():
    room = "lab-" + uuid4().hex

    def token(name):
        return (
            api.AccessToken("devkey", "secret")
            .with_identity(name)
            .with_grants(api.VideoGrants(room_join=True, room=room))
            .to_jwt()
        )

    sender, listener = rtc.Room(), rtc.Room()
    source = rtc.AudioSource(24000, 1, queue_size_ms=300)
    subscribed = asyncio.Event()
    frames = []
    tasks = set()

    async def receive(track):
        async for event in rtc.AudioStream(track, sample_rate=24000, num_channels=1):
            samples = event.frame.data
            if max(map(abs, samples)) > 800:
                frames.append(time.monotonic())

    @listener.on("track_subscribed")
    def subscribed_track(track, *_):
        tasks.add(asyncio.create_task(receive(track)))
        subscribed.set()

    pulse = rtc.AudioFrame(
        array(
            "h",
            [int(9000 * math.sin(i * 2 * math.pi * 440 / 24000)) for i in range(480)],
        ).tobytes(),
        24000,
        1,
        480,
    )
    silence = rtc.AudioFrame(bytes(960), 24000, 1, 480)
    results = []
    try:
        for client, name in [(listener, "receiver"), (sender, "sender")]:
            await client.connect("ws://127.0.0.1:7880", token(name))
        track = rtc.LocalAudioTrack.create_audio_track("test", source)
        await sender.local_participant.publish_track(track)
        await asyncio.wait_for(subscribed.wait(), 10)
        for _ in range(20):
            frames.clear()
            start = time.monotonic()
            for _ in range(30):
                await source.capture_frame(pulse)
            interrupt = time.monotonic()
            source.clear_queue()
            for _ in range(35):
                await source.capture_frame(silence)
            await source.wait_for_playout()
            await asyncio.sleep(0.15)
            if not frames or frames[-1] > interrupt + 0.7:
                raise RuntimeError("Missing signal or censored end")
            results.append(
                dict(
                    first_ms=round(1000 * (frames[0] - start), 2),
                    tail_ms=round(1000 * max(0, frames[-1] - interrupt), 2),
                    late_frames=sum(x > interrupt for x in frames),
                )
            )
        for key in ["first_ms", "tail_ms"]:
            print(key, "p95", sorted(x[key] for x in results)[18])
        print(json.dumps(results))
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        await sender.disconnect()
        await listener.disconnect()
        await source.aclose()


if __name__ == "__main__":
    asyncio.run(main())

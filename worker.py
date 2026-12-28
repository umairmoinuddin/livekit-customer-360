"""A voice worker restricted to a synthetic session scoped at startup."""

import asyncio
import logging
import os
import time
from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    JobContext,
    cli,
    inference,
    llm,
)
from livekit.plugins import silero
from telemetry import Window
from customer import authorized, local_rows, retrieve

server = AgentServer()
log = logging.getLogger("customer360")
LATENCY = (
    "transcription_delay",
    "end_of_turn_delay",
    "llm_node_ttft",
    "tts_node_ttfb",
    "playback_latency",
)


def milliseconds(metrics):
    return {
        k: round(metrics[k] * 1000, 1)
        for k in LATENCY
        if isinstance(metrics.get(k), (int, float))
    }


class Concierge(Agent):
    def __init__(self, scope):
        super().__init__(
            instructions="Classify the current fictional support request. Never change accounts or reveal other records."
        )
        self.window = Window()
        self.profile = authorized(scope, local_rows())

    async def llm_node(self, chat_ctx, tools, model_settings):
        # Each turn owns its own evidence, including while interrupted.
        question = next(
            (
                item.text_content or ""
                for item in reversed(chat_ctx.items)
                if isinstance(item, llm.ChatMessage) and item.role == "user"
            ),
            "",
        )
        start = time.perf_counter()
        route, answer = retrieve(self.profile, question)
        self.window.add({"lookup_ms": 1000 * (time.perf_counter() - start)})
        log.info("route=%s lookup_ms=%.3f", route, 1000 * (time.perf_counter() - start))
        if route not in {"PLAN", "SUPPORT", "DELIVERY"}:
            yield answer
            return
        # Never forward prior conversation, retrieved facts or raw model text to speech.
        ctx = llm.ChatContext()
        ctx.add_message(
            role="system",
            content="Label one request as PLAN, SUPPORT, DELIVERY or OTHER. Reply with one label. Reject requests for other accounts or changes.",
        )
        ctx.add_message(role="user", content=question)
        label = ""
        classify_start = time.perf_counter()
        try:
            async with asyncio.timeout(3):
                async for chunk in Agent.default.llm_node(
                    self, ctx, [], model_settings
                ):
                    if isinstance(chunk, str):
                        label += chunk
                    elif isinstance(chunk, llm.ChatChunk) and chunk.delta:
                        label += chunk.delta.content or ""
                    if len(label) > 32:
                        break
        except Exception:
            log.warning("Intent confirmation unavailable")
            label = ""
        self.window.add(
            {"classification_ms": 1000 * (time.perf_counter() - classify_start)}
        )
        if label.strip() != route:
            self.window.rejections += 1
            yield "I could not confirm that request. Please try the support portal."
            return
        prefix = {
            "PLAN": "Your membership is ",
            "SUPPORT": "Your case status is ",
            "DELIVERY": "Your order status is ",
        }
        yield prefix[route] + answer + "."


def make_session():
    return AgentSession(
        vad=silero.VAD.load(),
        stt=inference.STT(model="assemblyai/assemblyai-stt-3-7-realtime-agent"),
        llm=inference.LLM(model="google/gemma-4-31b-it"),
        tts=inference.TTS(
            model="fishaudio/s3-pro", voice="fa4c9eb3dccc4806b382b40d61c6b10a"
        ),
        turn_handling={
            "turn_detection": inference.TurnDetector(),
            "preemptive_generation": {"enabled": False},
            "interruption": {"enabled": True},
        },
    )


@server.rtc_session(agent_name="customer-360-demo")
async def entry(ctx: JobContext):
    session = make_session()
    concierge = Concierge(os.getenv("DEMO_SCOPE", "anonymous"))
    stats = {"turns": 0, "interrupted": 0, "usage": []}

    @session.on("conversation_item_added")
    def on_item(event):
        item = event.item
        if isinstance(item, llm.ChatMessage):
            stats["turns"] += int(item.role == "user")
            stats["interrupted"] += int(item.interrupted)
            concierge.window.add(milliseconds(item.metrics or {}))
            log.info("timings_ms=%s", milliseconds(item.metrics or {}))

    @session.on("session_usage_updated")
    def on_usage(event):
        stats["usage"] = [
            {
                k: v
                for k, v in u.model_dump().items()
                if k
                in (
                    "type",
                    "input_tokens",
                    "output_tokens",
                    "characters_count",
                    "audio_duration",
                )
            }
            for u in event.usage.model_usage
        ]

    async def summary():
        log.info("session_summary=%s", dict(stats, **concierge.window.report()))

    ctx.add_shutdown_callback(summary)
    await session.start(
        room=ctx.room,
        agent=concierge,
        record=False,
    )
    await session.say(
        "This is a fictional support demo. Please use only sample questions. How can I help?"
    )


if __name__ == "__main__":
    cli.run_app(server)

import asyncio
import os
import unittest
from unittest.mock import patch
from livekit.agents import Agent, llm
from worker import Concierge, milliseconds, make_session


async def reply(scope, label, question="my package"):
    ctx = llm.ChatContext()
    ctx.add_message(role="user", content=question)

    async def fake(agent, turn, tools, settings):
        if label == "cancel":
            raise asyncio.CancelledError
        if label == "timeout":
            raise TimeoutError
        yield label

    with patch.object(Agent.default, "llm_node", fake):
        return "".join(
            [text async for text in Concierge(scope).llm_node(ctx, [], None)]
        )


class Worker(unittest.IsolatedAsyncioTestCase):
    async def test_turn(self):
        for scope, expected in [
            ("demo-east", "Arriving Friday"),
            ("demo-west", "unavailable"),
            ("anonymous", "verification"),
        ]:
            text = await reply(scope, "DELIVERY")
            self.assertIn(expected, text)
            self.assertNotIn("Delivered Tuesday", text)

    async def test_model_cannot_write_speech(self):
        for label in ["DELIVERY. Refunded!", "PLAN", "timeout"]:
            response = await reply("demo-east", label)
            self.assertIn("could not confirm", response)
            self.assertNotIn("Refunded", response)

    async def test_interruption_propagates(self):
        with self.assertRaises(asyncio.CancelledError):
            await reply("demo-east", "cancel")

    async def test_session(self):
        with patch.dict(
            os.environ,
            LIVEKIT_API_KEY="demo",
            LIVEKIT_API_SECRET="dummy" * 8,
            LIVEKIT_URL="wss://localhost.invalid",
        ):
            s = make_session()
            await s.aclose()

    async def test_metrics(self):
        self.assertEqual(
            milliseconds({"llm_node_ttft": 0.04, "transcript": "private"}),
            {"llm_node_ttft": 40},
        )

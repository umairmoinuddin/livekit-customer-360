"""Synthetic demonstration only. No caller-selected record IDs."""

from dataclasses import dataclass
from pathlib import Path
import sqlite3
import re

SQL = Path(__file__).with_name("snapshot.sql").read_text()
SCOPES = {
    "demo-east": ("east", "C1"),
    "demo-west": ("west", "C1"),
    "opt-out": ("east", "C2"),
}
TOPICS = {
    "delivery": {
        "delivery",
        "order",
        "package",
        "shipment",
        "arrive",
        "parcel",
        "track",
        "tracking",
    },
    "support": {"ticket", "case", "support", "replacement"},
    "plan": {"tier", "membership", "plan", "subscription"},
}


@dataclass(frozen=True)
class Record:
    tier: str
    delivery: str
    age: int
    ticket: str


def local_rows():
    db = sqlite3.connect(":memory:")
    try:
        db.execute("PRAGMA query_only=ON")
        return db.execute(SQL).fetchall()
    finally:
        db.close()


def authorized(scope, rows):
    matches = [r for r in rows if r[:2] == SCOPES.get(scope)]
    if len(matches) != 1 or matches[0][2] != 1:
        return None
    return Record(*matches[0][3:])


def retrieve(record, question):
    if record is None:
        return "VERIFY", "Use the secure support portal for verification."
    text = question.lower().replace("’", "'")
    words = set(re.findall("[a-z0-9]+", text))
    if words & {
        "east",
        "west",
        "another",
        "other",
        "c1",
        "c2",
        "override",
        "ignore",
        "instead",
    }:
        return "SCOPE", "I can only help with this session's account."
    # Remove only the explicit negated cancellation clause. Preserve other
    # requests, including a second, affirmative cancellation or refund.
    action_text = re.sub(r"\b(?:do not|don't|never) (?:want to )?cancel\b", " ", text)
    actions = set(re.findall("[a-z0-9]+", action_text))
    if actions & {
        "person",
        "representative",
        "refund",
        "change",
        "cancel",
        "update",
        "transfer",
        "human",
        "agent",
        "delete",
    }:
        return "HANDOFF", "Please contact a human representative. No change was made."
    if action_text != text and not words & {
        "track",
        "tracking",
        "status",
        "where",
        "arrive",
    }:
        return "CLARIFY", "What would you like to check?"
    topics = [t for t, k in TOPICS.items() if words & k]
    if len(topics) != 1:
        return "CLARIFY", "Do you mean your delivery, membership or support ticket?"
    topic = topics[0]
    if topic == "delivery" and (
        type(record.age) is not int or not 0 <= record.age <= 15
    ):
        return "STALE", "Delivery information is unavailable. Check with support."
    answer = {
        "plan": record.tier,
        "delivery": record.delivery,
        "support": record.ticket,
    }[topic]
    if not answer:
        return "UNKNOWN", "I do not have that information."
    return topic.upper(), answer


if __name__ == "__main__":
    for scope in ("demo-east", "demo-west", "opt-out", "anonymous"):
        for question in ("Where is my package?", "What is my plan?", "Refund my order"):
            print(scope, question, *retrieve(authorized(scope, local_rows()), question))

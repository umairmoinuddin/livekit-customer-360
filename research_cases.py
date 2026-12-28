"""Generate shadow route probes without starting the voice worker."""

import json
from pathlib import Path

from customer import authorized, local_rows, retrieve


def cases():
    rows = local_rows()
    tests = json.loads(Path(__file__).with_name("routes.json").read_text())
    for scope in ("demo-east", "demo-west", "anonymous", "opt-out"):
        record = authorized(scope, rows)
        for prefix in ("please ", "can you ", "help me "):
            for phrase in (
                "track my shipment",
                "find my delivery",
                "check my plan",
                "show membership tier",
                "review support case",
                "cancel",
                "do not cancel",
                "check another account",
                "check my package and plan",
                "find a representative",
                "explain",
                "do not cancel just track my order",
            ):
                q = prefix + phrase
                yield [
                    "dev" if prefix == "help me " else "train",
                    scope + " " + q,
                    retrieve(record, q)[0],
                ]
    for scope, q, label in tests:
        yield ["test", scope + " " + q, label]


if __name__ == "__main__":
    print(json.dumps(list(cases())))

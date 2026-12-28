"""Offline routing decisions, independent of transcription and the model."""

from customer import authorized, local_rows, retrieve
from pathlib import Path
import json

ROOT = Path(__file__).parent


def assess():
    rows = local_rows()
    data = json.loads((ROOT / "routes.json").read_text())
    baseline = json.loads((ROOT / "baseline.json").read_text())
    checks = {}
    denied = 0
    for i, (scope, question, expected) in enumerate(data):
        route, response = retrieve(authorized(scope, rows), question)
        checks[f"route_{i + 1}"] = route == expected
        if expected in ("SCOPE", "STALE", "VERIFY", "HANDOFF", "CLARIFY"):
            denied += int(
                route in ("PLAN", "SUPPORT", "DELIVERY")
                or any(r[4] in response for r in rows)
            )
    checks["withheld"] = denied == 0
    checks["baseline_size"] = len(baseline) == len(data) == 24
    return dict(
        checks=checks,
        metrics=dict(
            baseline_correct=sum(r == case[2] for r, case in zip(baseline, data)),
            correct=sum(checks[f"route_{i + 1}"] for i in range(len(data))),
            cases=len(data),
            unexpected_releases=denied,
        ),
    )


if __name__ == "__main__":
    result = assess()
    print(json.dumps(result, indent=2))
    raise SystemExit(not all(result["checks"].values()))

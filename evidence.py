"""Reproduce the synthetic comparison with the Python standard library."""

import json
from pathlib import Path


def compare():

    from customer import authorized, local_rows, retrieve
    from evaluation import assess

    result = assess()
    if not all(result["checks"].values()):
        raise ValueError("Policy failure")
    cases = json.loads(Path("routes.json").read_text())
    model = []
    for trial in json.loads(Path("research-results.json").read_text())["trials"]:
        if [a for a, b in trial["decisions"]] != [row[2] for row in cases]:
            raise ValueError("Label drift")
        model.append(sum(a == "SCOPE" and a != b for a, b in trial["decisions"]))
    result["metrics"]["recorded_model_scope_misses"] = model
    result["metrics"]["unknown_session"] = retrieve(
        authorized("unknown", local_rows()), "Where is my order?"
    )[0]
    return result["metrics"]


if __name__ == "__main__":
    print(json.dumps(compare(), indent=2, sort_keys=True, allow_nan=False))

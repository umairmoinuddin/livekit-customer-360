"""Threaded synthetic routing stress. Excludes network, speech and LLM inference."""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from time import perf_counter_ns
from customer import authorized, local_rows, retrieve
from telemetry import Window


def run():
    cases = json.loads(Path(__file__).with_name("routes.json").read_text())
    rows = local_rows()

    def session(seed):
        samples = []
        for i in range(120):
            scope, q, want = cases[(i + seed) % len(cases)]
            record = authorized(scope, rows)
            start = perf_counter_ns()
            got = retrieve(record, q)[0]
            samples.append((perf_counter_ns() - start) / 1e6)
            if got != want:
                raise RuntimeError("Routing regression")
        return samples

    window = Window()
    with ThreadPoolExecutor(max_workers=8) as pool:
        for series in pool.map(session, range(8)):
            for elapsed in series:
                window.add({"lookup_ms": elapsed})
    return window.report()["latency_ms"]["lookup_ms"]


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))

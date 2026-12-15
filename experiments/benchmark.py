"""Run from the repository root with python -m experiments.benchmark."""

import csv
import gc
import platform
import tracemalloc
from datetime import UTC, datetime, timedelta
from pathlib import Path
from random import Random
from statistics import median
from time import perf_counter

import numpy as np
from src.signals.signal_processor import SignalProcessor
from src.recommender.recommendation_engine import RecommendationEngine

NOW = datetime(2026, 12, 15, tzinfo=UTC)
RESULTS = Path(__file__).resolve().parents[1] / "results"


def sample(n):
    rng = Random(4321)
    rows = []
    while len(rows) < n:
        start = len(rows)
        age = rng.randrange(90)
        acceptance = rng.random() * 0.45
        for j in range(min(n - start, rng.randint(4, 32))):
            accepted = rng.random() < acceptance
            rows.append(
                dict(
                    post_id=str(start + j),
                    tags=[f"topic-{start}"],
                    title=f"timeout error {j}" if j % 3 == 0 else f"case {j}",
                    created_at=NOW - timedelta(days=age + rng.randrange(8)),
                    accepted_answer_id=str(start + j) if accepted else None,
                    answer_count=int(accepted),
                    is_answered=accepted,
                    score=rng.randrange(20),
                )
            )
    return rows


def run(rows):
    signals = SignalProcessor(now=NOW).process(rows, {})
    recs = RecommendationEngine().generate_recommendations([vars(s) for s in signals])
    return len(signals), len(recs)


def main():
    RESULTS.mkdir(exist_ok=True)
    print(platform.platform(), platform.python_version(), np.__version__)
    run(sample(100))
    with (RESULTS / "benchmark_results.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "questions",
                "median_seconds",
                "peak_traced_MiB",
                "signals",
                "recommendations",
            ]
        )
        for n in (100, 500, 1000, 5000, 10000, 50000, 100000):
            rows = sample(n)
            times = []
            for _ in range(3):
                gc.collect()
                start = perf_counter()
                counts = run(rows)
                times.append(perf_counter() - start)
            gc.collect()
            tracemalloc.start()
            assert run(rows) == counts
            peak = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            result = [n, round(median(times), 6), round(peak / 2**20, 3), *counts]
            print(result, flush=True)
            writer.writerow(result)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
from __future__ import annotations

import argparse
import statistics
import tempfile
import time
from pathlib import Path

from bashmind.config import Config
from bashmind.context import collect_context


def percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    index = min(len(ordered) - 1, round((len(ordered) - 1) * fraction))
    return ordered[index]


def main() -> int:
    parser = argparse.ArgumentParser(description="Misura solo l'overhead locale di BashMind")
    parser.add_argument("--iterations", type=int, default=100)
    args = parser.parse_args()
    iterations = max(5, min(args.iterations, 10_000))

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for index in range(40):
            (root / f"file-{index}.txt").touch()
        cfg = Config(include_git_context=False)
        samples: list[float] = []
        for _ in range(iterations):
            started = time.perf_counter_ns()
            collect_context(
                cfg,
                cwd=tmp,
                current_line="git status",
                history_text="1 pwd\n2 git status",
                last_exit_code=0,
            )
            samples.append((time.perf_counter_ns() - started) / 1_000_000)

    print(f"context collection: median={statistics.median(samples):.3f} ms p95={percentile(samples, 0.95):.3f} ms")
    print("Nota: non misura rete o latenza del modello.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

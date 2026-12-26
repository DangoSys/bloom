"""Optimize scorer: scores performance relative to baseline (0.5 = parity)."""

import math


def score(status: str, baseline: dict, candidate: dict, weights: dict) -> float:
    if status != "completed":
        return 0.0
    base = baseline["performance"]
    cand = candidate["performance"]
    if base <= 0 or cand <= 0:
        raise ValueError(f"Non-positive performance: baseline={base}, candidate={cand}")
    better = baseline.get("performance_better", "lower")
    delta = math.log(base / cand) if better == "lower" else math.log(cand / base)
    return round(min(1.0, max(0.0, 0.5 * (1.0 + math.tanh(4.0 * delta)))), 6)

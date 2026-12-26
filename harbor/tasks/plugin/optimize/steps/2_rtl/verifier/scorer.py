"""Optimize scorer: scores performance, power, and area relative to baseline (0.5 = parity)."""

import math


def score(status: str, baseline: dict, candidate: dict, weights: dict) -> float:
    if status != "completed":
        return 0.0
    weighted = 0.0
    total_weight = 0.0
    for key in ("performance", "power", "area"):
        weight = float(weights.get(key, 0.0))
        if weight <= 0.0 or key not in baseline:
            continue
        base = baseline[key]
        cand = candidate[key]
        if base <= 0 or cand <= 0:
            raise ValueError(f"Non-positive {key}: baseline={base}, candidate={cand}")
        better = baseline.get(f"{key}_better", "lower")
        delta = math.log(base / cand) if better == "lower" else math.log(cand / base)
        weighted += weight * delta
        total_weight += weight
    if total_weight <= 0.0:
        raise ValueError("No scored PPA metrics available")
    gain = weighted / total_weight
    return round(min(1.0, max(0.0, 0.5 * (1.0 + math.tanh(4.0 * gain)))), 6)

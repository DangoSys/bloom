"""Compute GRPO group-relative advantages from verified rollout scores."""

from collections import defaultdict
import json
import math
from pathlib import Path


def load_advantages(rollouts_dir):
    groups = defaultdict(list)
    for line in (
        (Path(rollouts_dir) / "scores.jsonl").read_text(encoding="utf-8").splitlines()
    ):
        if line.strip():
            rec = json.loads(line)
            groups[rec["group"]].append((rec["session_id"], float(rec["reward"])))
    advantages = {}
    for items in groups.values():
        mean = sum(r for _, r in items) / len(items)
        std = math.sqrt(sum((r - mean) ** 2 for _, r in items) / len(items))
        for sid, r in items:
            advantages[sid] = (
                max(-2.0, min(2.0, (r - mean) / std)) if std > 1e-6 else 0.0
            )
    return advantages

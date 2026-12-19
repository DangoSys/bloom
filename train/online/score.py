"""Compute group-relative advantages from a batch of rollout scores."""

import json
import math
from collections import defaultdict
from pathlib import Path


def load_advantages(rollouts_dir):
    groups = defaultdict(list)
    seen = set()
    path = Path(rollouts_dir) / "scores.jsonl"
    with path.open(encoding="utf-8") as scores:
        for lineno, line in enumerate(scores, 1):
            rec = json.loads(line)
            group, sid = rec["group"], rec["session_id"]
            if not group.strip() or not sid.strip():
                raise ValueError(f"{path}:{lineno}: Empty group or session ID")
            if sid in seen:
                raise ValueError(f"{path}:{lineno}: Duplicate session ID {sid!r}")
            reward = rec["reward"]
            if type(reward) not in (int, float) or not 0 <= reward <= 1:
                raise ValueError(f"{path}:{lineno}: Invalid reward {reward!r}")
            seen.add(sid)
            groups[group].append((sid, reward))
    if not groups:
        raise ValueError(f"No scores in {path}")

    advantages = {}
    for items in groups.values():
        mean = sum(r for _, r in items) / len(items)
        std = math.sqrt(sum((r - mean) ** 2 for _, r in items) / len(items))
        for sid, r in items:
            advantages[sid] = (
                max(-2.0, min(2.0, (r - mean) / std)) if std > 1e-6 else 0.0
            )
    return advantages

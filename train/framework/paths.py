"""Shared locations for the local model and its scored rollouts."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODEL = ROOT / "service/models/bloom"
ROLLOUTS = ROOT / "output/rollouts"


def next_round():
    completed = int((MODEL / ".grpo_round").read_text(encoding="utf-8"))
    if completed < 0:
        raise ValueError("Invalid GRPO round")
    number = completed + 1
    return number, ROLLOUTS / f"round-{number:02d}"

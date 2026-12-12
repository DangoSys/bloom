"""Build advantage-weighted multi-turn agent rollout dataset for online GRPO."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from offline.dataset import build_dataset as build_offline_dataset
from score import load_advantages


def build_dataset(rollouts_dir, tokenizer, max_length=16384):
    return build_offline_dataset(
        rollouts_dir,
        tokenizer,
        max_length=max_length,
        weights=load_advantages(rollouts_dir),
    )

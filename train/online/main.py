"""Run 8-GPU online multi-turn agent GRPO (FSDP2 + LoRA) on scored rollouts."""

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from train.framework import dist, paths
from train.offline import dataset
from train.online import score, trainer


def main():
    number, data_dir = paths.next_round()
    advantages = score.load_advantages(data_dir)
    examples = dataset.build_dataset(data_dir, paths.MODEL, weights=advantages)
    print(f"Encoded {len(examples)} training examples from {data_dir}.")
    dist.train_and_merge(trainer.train_worker, 8, paths.MODEL, examples, number)
    print(f"Training complete. Merged model saved to {paths.MODEL}.")


if __name__ == "__main__":
    if len(sys.argv) != 1:
        raise SystemExit("Usage: uv run python train/online/main.py")
    main()

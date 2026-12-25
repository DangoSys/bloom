"""Run 8-GPU offline trajectory SFT on collected Ball traces."""

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from train.framework import dist, paths
from train.offline import dataset, trainer


def main():
    if (paths.MODEL / ".grpo_round").exists():
        raise FileExistsError("SFT has already completed for service/models/bloom")
    data_dir = paths.ROLLOUTS / "selected"
    examples = dataset.build_dataset(data_dir, paths.MODEL)
    print(f"Encoded {len(examples)} training examples from {data_dir}.")
    dist.train_and_merge(trainer.train_worker, 8, paths.MODEL, examples, 0)
    print(f"Training complete. Merged model saved to {paths.MODEL}.")


if __name__ == "__main__":
    if len(sys.argv) != 1:
        raise SystemExit("Usage: uv run python train/offline/main.py")
    main()

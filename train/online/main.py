"""Run 8-GPU online multi-turn agent GRPO (FSDP2 + LoRA) on scored rollouts."""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from framework.dist import launch_workers
from trainer import train_worker


def main():
    repo = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=repo / "models/Qwen4-35B-A3B-SFT")
    parser.add_argument("--rollouts", type=Path, default=repo / "train/online/rollouts")
    args = parser.parse_args()
    model_path = args.model.expanduser().resolve(strict=True)
    rollouts_dir = args.rollouts.expanduser().resolve(strict=True)
    base_name = model_path.name.removesuffix("-SFT").removesuffix("-GRPO")
    output_dir = repo / "models" / f"{base_name}-GRPO"
    launch_workers(
        train_worker, 8, (str(model_path), str(rollouts_dir), str(output_dir))
    )
    print(f"Training complete. Model saved to {output_dir}.")


if __name__ == "__main__":
    main()

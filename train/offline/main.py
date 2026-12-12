"""Run 8-GPU offline trajectory SFT on collected Ball traces."""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from framework.dist import launch_workers
from trainer import train_worker


def main():
    repo = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=repo / "models/Qwen4-35B-A3B")
    parser.add_argument(
        "--traces", type=Path, default=repo / "train/dataset/ball/output"
    )
    args = parser.parse_args()

    model_path = args.model.expanduser().resolve(strict=True)
    trace_path = args.traces.expanduser().resolve(strict=True)
    output_dir = repo / "models" / f"{model_path.name}-SFT"
    launch_workers(train_worker, 8, (str(model_path), str(trace_path), str(output_dir)))
    print(f"Training complete. Model saved to {output_dir}.")


if __name__ == "__main__":
    main()

"""Run full-parameter GRPO on a local Qwen3-8B checkpoint."""

import argparse
import socket
from pathlib import Path

import torch

from trainer import train_worker


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--model",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "models/Qwen3-8B",
    )
    parser.add_argument("--steps", type=int, default=3)
    args = parser.parse_args()
    if args.steps < 1:
        parser.error("--steps must be positive")

    gpu_count = 8
    if torch.cuda.device_count() < gpu_count:
        parser.error(f"This training run requires {gpu_count} visible CUDA GPUs")
    model_path = str(args.model.expanduser().resolve(strict=True))
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    torch.multiprocessing.spawn(
        train_worker,
        args=(gpu_count, port, model_path, args.steps),
        nprocs=gpu_count,
    )
    print("Training complete. Model saved to train/output/.")


if __name__ == "__main__":
    main()

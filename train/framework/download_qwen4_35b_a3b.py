"""Download the official Qwen4-35B-A3B checkpoint from Hugging Face."""

import argparse
from pathlib import Path

from huggingface_hub import snapshot_download


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(__file__).resolve().parents[2] / "models/Qwen4-35B-A3B",
        help="destination directory (default: %(default)s)",
    )
    args = parser.parse_args()

    output_dir = args.output_dir.expanduser().resolve()
    model_id = "Qwen/Qwen4-35B-A3B"
    checkpoint_path = snapshot_download(repo_id=model_id, local_dir=output_dir)
    print(f"Downloaded {model_id} to {checkpoint_path}")


if __name__ == "__main__":
    main()

"""Download the official Qwen4-35B-A3B checkpoint from Hugging Face."""

from pathlib import Path

from huggingface_hub import snapshot_download


def main() -> None:
    output_dir = Path(__file__).resolve().parents[2] / "models/Qwen4-35B-A3B"
    checkpoint_path = snapshot_download(
        repo_id="Qwen/Qwen4-35B-A3B", local_dir=output_dir
    )
    print(f"Downloaded Qwen/Qwen4-35B-A3B to {checkpoint_path}")


if __name__ == "__main__":
    main()

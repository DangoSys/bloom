"""Download the official Qwen3-8B checkpoint from Hugging Face."""

from pathlib import Path

from huggingface_hub import snapshot_download


def main() -> None:
    output_dir = Path(__file__).resolve().parents[2] / "models/Qwen3-8B"
    checkpoint_path = snapshot_download(repo_id="Qwen/Qwen3-8B", local_dir=output_dir)
    print(f"Downloaded Qwen/Qwen3-8B to {checkpoint_path}")


if __name__ == "__main__":
    main()

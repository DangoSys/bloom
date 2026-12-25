"""Download the official Qwen4-35B-A3B checkpoint from Hugging Face."""

from pathlib import Path

from huggingface_hub import snapshot_download


def main() -> None:
    output_dir = Path(__file__).resolve().parents[2] / "service/models/bloom"
    if output_dir.exists() or output_dir.is_symlink():
        raise FileExistsError(output_dir)
    staging = output_dir.parent / ".download"
    snapshot_download(repo_id="Qwen/Qwen4-35B-A3B", local_dir=staging)
    staging.rename(output_dir)
    print(f"Downloaded Qwen/Qwen4-35B-A3B to {output_dir}")


if __name__ == "__main__":
    main()

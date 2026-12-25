"""Verify and publish the current Bloom checkpoint to Hugging Face."""

import sys
from pathlib import Path

from huggingface_hub import HfApi
from transformers import AutoModelForCausalLM, AutoTokenizer


def main():
    model_dir = Path(__file__).resolve().parents[1] / "service/models/bloom"
    if int((model_dir / ".grpo_round").read_text(encoding="utf-8")) < 1:
        raise ValueError("Train a GRPO checkpoint before publishing")
    if any(model_dir.rglob("adapter_*")):
        raise ValueError("Publish a merged checkpoint without adapter files")
    if (
        not (model_dir / "model.safetensors").is_file()
        and not (model_dir / "model.safetensors.index.json").is_file()
    ):
        raise ValueError("Missing full model weights or shard index")

    AutoTokenizer.from_pretrained(
        model_dir, local_files_only=True, trust_remote_code=True
    )
    model, info = AutoModelForCausalLM.from_pretrained(
        model_dir,
        local_files_only=True,
        trust_remote_code=True,
        use_kernels=False,
        dtype="auto",
        output_loading_info=True,
    )
    if any(info.values()) or any(
        "lora_" in name for name, _ in model.named_parameters()
    ):
        raise ValueError(f"Expected a complete merged model: {info}")
    del model
    print(f"Verified standalone checkpoint: {model_dir}")
    result = HfApi().upload_folder(
        repo_id="DangoSys/bloom",
        folder_path=model_dir,
        allow_patterns=[
            "README.md",
            "README-tokenizer.md",
            "LICENSE",
            "*.json",
            "*.py",
            "*.jinja",
            "*.model",
            "*.txt",
            "*.tiktoken",
            "model*.safetensors",
        ],
        ignore_patterns=[".cache/*", "__pycache__/*"],
        commit_message=f"Publish {model_dir.name} checkpoint",
    )
    print(result.commit_url)


if __name__ == "__main__":
    if len(sys.argv) != 1:
        raise SystemExit("Usage: uv run python publish/main.py")
    main()

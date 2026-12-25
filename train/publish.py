"""Verify a standalone Bloom checkpoint locally and optionally publish it."""

import argparse
from pathlib import Path

from huggingface_hub import HfApi
from transformers import AutoModelForCausalLM, AutoTokenizer


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", required=True, type=Path)
    parser.add_argument(
        "--upload", action="store_true", help="Publish the verified model"
    )
    args = parser.parse_args()
    model_dir = args.model_dir.resolve(strict=True)
    if any(model_dir.rglob("adapter_*")):
        parser.error("Publish a merged checkpoint without adapter files")
    if (
        not (model_dir / "model.safetensors").is_file()
        and not (model_dir / "model.safetensors.index.json").is_file()
    ):
        parser.error("Missing full model weights or shard index")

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
    if args.upload:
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
    main()

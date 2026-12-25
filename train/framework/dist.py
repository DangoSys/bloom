"""Shared multi-GPU spawn and Qwen4 FSDP2 + LoRA helpers."""

import argparse
import os
import shutil
import socket
from pathlib import Path
from tempfile import TemporaryDirectory

import torch
from peft import LoraConfig, PeftModel, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer


class CpuEmbedding:
    def __init__(self, weight):
        self.weight = weight

    def __call__(self, ids):
        return torch.nn.functional.embedding(ids, self.weight)


def parse_training_args(description):
    """Use the same input and output rules for both training stages."""
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--model-dir", required=True)
    parser.add_argument("--data-dir", required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument(
        "--check-data",
        action="store_true",
        help="Encode the dataset without loading weights or starting workers",
    )
    action.add_argument(
        "--output-dir", type=Path, help="New directory for the merged model"
    )
    args = parser.parse_args()
    if not args.model_dir.strip() or not args.data_dir.strip():
        parser.error("--model-dir and --data-dir must be nonempty")
    args.model_dir = Path(args.model_dir).resolve(strict=True)
    if (args.model_dir / "adapter_config.json").exists():
        parser.error("--model-dir must contain a complete model")
    args.data_dir = Path(args.data_dir).resolve(strict=True)
    if args.output_dir is not None and (
        args.output_dir.exists() or args.output_dir.is_symlink()
    ):
        parser.error(f"Output directory already exists: {args.output_dir}")
    return args


def setup_worker(rank, gpu_count, port):
    os.environ.update(
        MASTER_ADDR="127.0.0.1",
        MASTER_PORT=str(port),
        RANK=str(rank),
        LOCAL_RANK=str(rank),
        WORLD_SIZE=str(gpu_count),
        LOCAL_WORLD_SIZE=str(gpu_count),
        PYTORCH_ALLOC_CONF="expandable_segments:True",
    )
    torch.cuda.set_device(rank)


def train_and_merge(worker_fn, gpu_count, model_dir, examples, output_dir):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output_dir.parent) as tmp:
        adapter = Path(tmp) / "adapter"
        torch.multiprocessing.spawn(
            worker_fn,
            args=(gpu_count, port, model_dir, examples, adapter),
            nprocs=gpu_count,
        )

        # Reload on CPU after FSDP exits to retain the original ngram embeddings.
        base = AutoModelForCausalLM.from_pretrained(
            model_dir,
            dtype=torch.bfloat16,
            trust_remote_code=True,
            local_files_only=True,
            use_kernels=False,
        )
        merged = PeftModel.from_pretrained(
            base, adapter, local_files_only=True
        ).merge_and_unload(safe_merge=True)
        checkpoint = Path(tmp) / "bloom"
        merged.save_pretrained(checkpoint)
        tokenizer = AutoTokenizer.from_pretrained(
            adapter, trust_remote_code=True, local_files_only=True
        )
        tokenizer.save_pretrained(checkpoint)
        # The next training round loads the custom Qwen encoder offline.
        for source in model_dir.glob("*.py"):
            shutil.copy2(source, checkpoint / source.name)
        checkpoint.rename(output_dir)


def fsdp2_config():
    return {
        "version": 2,
        "reshard_after_forward": True,
        "activation_checkpointing": True,
        "cpu_ram_efficient_loading": True,
        "transformer_layer_cls_to_wrap": ["Qwen4MoeTextDecoderLayer"],
    }


def load_qwen4_lora(model_path):
    tokenizer = AutoTokenizer.from_pretrained(
        model_path, trust_remote_code=True, local_files_only=True
    )
    tokenizer.pad_token = tokenizer.pad_token or tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(
        model_path,
        local_files_only=True,
        dtype=torch.bfloat16,
        attn_implementation="sdpa",
        experts_implementation="grouped_mm",
        trust_remote_code=True,
        use_kernels=False,
    )
    for module in model.modules():
        if hasattr(module, "ngram_embedding"):
            weight = module.ngram_embedding.weight.detach()
            del module.ngram_embedding
            module.ngram_embedding = CpuEmbedding(weight)
    model.config.use_cache = False
    model.enable_input_require_grads()
    cfg = LoraConfig(
        r=64, lora_alpha=128, target_modules="all-linear", task_type="CAUSAL_LM"
    )
    return get_peft_model(model, cfg), tokenizer


def save_lora(model, tokenizer, output_dir, rank):
    model.save_pretrained(output_dir, is_main_process=(rank == 0))
    if rank == 0:
        tokenizer.save_pretrained(output_dir)
    torch.distributed.barrier()
    torch.distributed.destroy_process_group()

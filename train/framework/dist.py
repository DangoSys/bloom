"""Shared multi-GPU spawn and Qwen4 FSDP2 + LoRA helpers."""

import argparse
import json
import os
import socket
from pathlib import Path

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
        "--output-dir", type=Path, help="New directory for the trained adapter"
    )
    args = parser.parse_args()
    if not args.model_dir.strip() or not args.data_dir.strip():
        parser.error("--model-dir and --data-dir must be nonempty")
    args.model_dir = Path(args.model_dir).resolve(strict=True)
    args.data_dir = Path(args.data_dir).resolve(strict=True)
    if args.output_dir is not None and args.output_dir.exists():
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


def launch_workers(worker_fn, gpu_count, extra_args):
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    torch.multiprocessing.spawn(
        worker_fn, args=(gpu_count, port, *extra_args), nprocs=gpu_count
    )


def fsdp2_config():
    return {
        "version": 2,
        "reshard_after_forward": True,
        "activation_checkpointing": True,
        "cpu_ram_efficient_loading": True,
        "transformer_layer_cls_to_wrap": ["Qwen4MoeTextDecoderLayer"],
    }


def load_qwen4_lora(model_path):
    path = Path(model_path)
    adapter_cfg = path / "adapter_config.json"
    is_adapter = adapter_cfg.exists()
    base_path = path
    if is_adapter:
        config = json.loads(adapter_cfg.read_text(encoding="utf-8"))
        base_name = Path(config["base_model_name_or_path"]).name
        if not base_name or base_name == "..":
            raise ValueError(f"Invalid base model in {adapter_cfg}")
        base_path = (
            Path(__file__).resolve().parents[2] / "models" / base_name
        ).resolve(strict=True)
    tokenizer = AutoTokenizer.from_pretrained(path, trust_remote_code=True)
    tokenizer.pad_token = tokenizer.pad_token or tokenizer.eos_token
    model = AutoModelForCausalLM.from_pretrained(
        base_path,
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
    if is_adapter:
        model = PeftModel.from_pretrained(model, path, is_trainable=True)
        model.peft_config["default"].base_model_name_or_path = str(base_path)
        return model, tokenizer
    cfg = LoraConfig(
        r=64, lora_alpha=128, target_modules="all-linear", task_type="CAUSAL_LM"
    )
    return get_peft_model(model, cfg), tokenizer


def save_lora(model, tokenizer, output_dir, rank):
    model.save_pretrained(output_dir, is_main_process=(rank == 0))
    if rank == 0:
        # PEFT needs the local base path while saving. Only the name is portable.
        adapter_cfg = Path(output_dir) / "adapter_config.json"
        config = json.loads(adapter_cfg.read_text(encoding="utf-8"))
        config["base_model_name_or_path"] = Path(config["base_model_name_or_path"]).name
        adapter_cfg.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
        tokenizer.save_pretrained(output_dir)
    torch.distributed.barrier()
    torch.distributed.destroy_process_group()

"""Shared multi-GPU spawn and Qwen4 FSDP2 + LoRA helpers."""

import json
import os
from pathlib import Path
import socket

from peft import LoraConfig, PeftModel, get_peft_model
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer


class CpuEmbedding:
    def __init__(self, weight):
        self.weight = weight

    def __call__(self, ids):
        return torch.nn.functional.embedding(ids, self.weight)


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
    if torch.cuda.device_count() < gpu_count:
        raise SystemExit(f"This training run requires {gpu_count} visible CUDA GPUs")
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
    base_path = (
        json.loads(adapter_cfg.read_text())["base_model_name_or_path"]
        if adapter_cfg.exists()
        else path
    )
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
    if adapter_cfg.exists():
        return PeftModel.from_pretrained(model, path, is_trainable=True), tokenizer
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

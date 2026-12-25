"""Shared multi-GPU spawn and Qwen4 FSDP2 + LoRA helpers."""

import ctypes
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


def train_and_merge(worker_fn, gpu_count, model_dir, examples, round_number):
    if (model_dir / "adapter_config.json").exists():
        raise ValueError(f"Expected a complete model: {model_dir}")
    if model_dir.is_symlink():
        raise ValueError(f"Expected a local model directory: {model_dir}")
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    with TemporaryDirectory(dir=model_dir.parent) as tmp:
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
        for name in ("LICENSE", "README-tokenizer.md"):
            if (model_dir / name).is_file():
                shutil.copy2(model_dir / name, checkpoint / name)
        (checkpoint / ".grpo_round").write_text(f"{round_number}\n", encoding="utf-8")

        # Linux can exchange two non-empty directories without a window where
        # service/models/bloom is missing. The temporary directory then holds the old model.
        at_fdcwd, rename_exchange = -100, 2
        renameat2 = ctypes.CDLL(None, use_errno=True).renameat2
        if renameat2(
            at_fdcwd,
            os.fsencode(checkpoint),
            at_fdcwd,
            os.fsencode(model_dir),
            rename_exchange,
        ):
            error = ctypes.get_errno()
            raise OSError(error, os.strerror(error), model_dir)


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

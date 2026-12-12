"""Serve Qwen4-35B-A3B with the SFT LoRA adapter through vLLM."""

import json
import os
from pathlib import Path
import sys


def main():
    models_dir = Path(__file__).resolve().parents[1] / "models"
    base_model = models_dir / "Qwen4-35B-A3B"
    sft_adapter = models_dir / "Qwen4-35B-A3B-SFT"
    grpo_adapter = models_dir / "Qwen4-35B-A3B-GRPO"
    vllm = Path(sys.executable).with_name("vllm")
    os.environ.setdefault("CUDA_VISIBLE_DEVICES", "0,1,2,3")
    os.environ.setdefault("VLLM_WORKER_MULTIPROC_METHOD", "spawn")
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.execv(
        vllm,
        [
            str(vllm),
            "serve",
            str(base_model),
            "--served-model-name",
            "Qwen4-35B-A3B",
            "--enable-lora",
            "--max-lora-rank",
            "64",
            "--max-loras",
            "2",
            "--lora-modules",
            f"Qwen4-35B-A3B-SFT={sft_adapter}",
            f"Qwen4-35B-A3B-GRPO={grpo_adapter}",
            "--host",
            "0.0.0.0",
            "--port",
            "8000",
            "--tensor-parallel-size",
            "4",
            "--enable-expert-parallel",
            "--dtype",
            "bfloat16",
            "--trust-remote-code",
            "--language-model-only",
            "--max-model-len",
            "131072",
            "--gpu-memory-utilization",
            "0.85",
            "--max-num-seqs",
            "8",
            "--max-num-batched-tokens",
            "16384",
            "--disable-flashinfer-autotune",
            "--mamba-ssm-cache-dtype",
            "float32",
            "--engram-config",
            json.dumps({"cpu_offload": True, "dp_shared_memory": False}),
            "--enable-auto-tool-choice",
            "--tool-call-parser",
            "qwen4",
            "--reasoning-parser",
            "qwen4",
            "--compilation-config",
            json.dumps({"cudagraph_mode": "FULL_DECODE_ONLY"}),
        ],
    )


if __name__ == "__main__":
    main()

"""Serve the locally trained Qwen3-8B model through vLLM."""

import json
import os
import sys
from pathlib import Path


def main():
    models_dir = Path(__file__).resolve().parents[1] / "models"
    model_path = models_dir / "Qwen3-8B-GRPO"
    config = json.loads((model_path / "config.json").read_text())
    # vLLM 0.11.1 expects rope_theta at the top level of the model config.
    rope_theta = (config.get("rope_parameters") or config)["rope_theta"]
    vllm = Path(sys.executable).with_name("vllm")
    os.execv(
        vllm,
        [
            str(vllm),
            "serve",
            str(model_path),
            "--tokenizer",
            str(models_dir / "Qwen3-8B"),
            "--chat-template",
            str(model_path / "chat_template.jinja"),
            "--hf-overrides",
            json.dumps({"rope_theta": rope_theta}),
            "--served-model-name",
            "Qwen3-8B-GRPO",
            "--enable-auto-tool-choice",
            "--tool-call-parser",
            "hermes",
            "--reasoning-parser",
            "qwen3",
            "--host",
            "127.0.0.1",
            "--port",
            "8000",
            "--max-model-len",
            "32768",
            "--gpu-memory-utilization",
            "0.5",
            "--enforce-eager",
        ],
    )


if __name__ == "__main__":
    main()

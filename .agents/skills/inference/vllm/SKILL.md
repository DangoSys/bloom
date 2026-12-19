---
name: vllm
description: Configure or diagnose Bloom Qwen4 serving, LoRA selection, OpenAI-compatible requests, and Harbor connectivity through vLLM.
---

# Inference service

Run from the repository root. On first deployment or after an inference dependency change, run `./service/install.sh` to install `service/uv.lock` into `service/.venv`. Collection and training share the root `.venv`. Preview the command first.

```bash
service/.venv/bin/python service/main.py --model-dir models/Qwen4-35B-A3B \
  --adapter-dir models/Qwen4-35B-A3B-SFT --dry-run
```

Omit `--adapter-dir` for base-only serving or repeat it for multiple LoRAs. Directory names become API model IDs and must be unique. Check the base directory name in each adapter configuration and verify the weights. Preview checks command assembly only.

Before launching, check GPUs 0 through 3 and port 8000. The service listens on all interfaces, so verify exposure. Remove `--dry-run` to start. Request `curl -fsS http://127.0.0.1:8000/v1/models` from the host, then send a short request to `/v1/chat/completions` with the selected ID and inspect the response.

For agent issues, check the same model list and a tool call from the actual sandbox. Container loopback addresses refer to the container itself. Harbor prefixes the model with `openai/`. API requests use the model ID. Isolate network, model loading, template and tool parsing failures separately.

---
name: vllm
description: Configure or diagnose Bloom local model serving, OpenAI-compatible requests, and Harbor connectivity through vLLM.
---

# Inference service

Run from the repository root. On first deployment or after an inference dependency change, run `./service/deploy/install.sh` to install `service/deploy/uv.lock` into `service/deploy/.venv`. Collection and training share the root `.venv`. Use the complete local checkpoint produced by training. Link Berth to the selected round. The target directory must be named `bloom`.

```bash
git submodule update --init -- service
mkdir -p service/models
ln -sfnT ../../models/rounds/sft/bloom service/models/bloom
service/deploy/.venv/bin/python service/deploy/main.py
```

The service loads `service/models/bloom` and exposes it under API model ID `bloom`. Before launching, check GPUs 0 through 3 and port 8000. The service listens on all interfaces, so verify exposure. After startup, request `curl -fsS http://127.0.0.1:8000/v1/models` from the host, then send a short request to `/v1/chat/completions` with model `bloom` and inspect the response.

For agent issues, check the same model list and a tool call from the actual sandbox. Container loopback addresses refer to the container itself. Harbor prefixes the model with `openai/`. API requests use the model ID. Isolate network, model loading, template and tool parsing failures separately.

This directory contains offline trajectory SFT trained directly on `sessions.jsonl` exported by `harbor/harness/packages/session-trace`.

## Quick Start

```bash
cd train/offline
python main.py
```

By default, `main.py` reads `train/dataset/ball/output/sessions.jsonl`, applies an assistant-only loss mask over `Qwen3-8B` chat templates, and saves the trained model to `models/Qwen3-8B-SFT`.

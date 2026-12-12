This directory contains post-training code for language models, organized into four modules:

- `dataset/`: Trajectory collection via `dsh headless` (`collect.py` + per-task `<task>/tasks.py`).
- `framework/`: Shared training infrastructure, model downloaders, and common utilities.
- `offline/`: Offline post-training pipelines (e.g., SFT, DPO, RFT / filtered trajectory training).
- `online/`: Online post-training pipelines (e.g., GRPO / RLVR and agentic RL).

## Quick Start

1. Download the base model weights:

```bash
cd train/framework
uv run python download_qwen3_8b.py
```

2. Run online full-parameter GRPO on eight GPUs:

```bash
cd train/online
python main.py
```

This directory contains code for post-training language models with reinforcement learning (RL).

## Quick Start

1. Install

Download the weights of the model to be trained.

```bash
cd train
uv run python download_qwen3_8b.py
```

2. Run a full-parameter GRPO on eight GPUs.

```bash
python main.py
```

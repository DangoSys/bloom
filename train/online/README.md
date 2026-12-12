This directory contains online post-training pipelines where the active policy generates rollouts and receives live reward feedback (e.g., GRPO / RLVR).

## Quick Start

Run a full-parameter GRPO smoke test on eight GPUs:

```bash
cd train/online
python main.py
```

The trained checkpoint is saved to `train/output/`.

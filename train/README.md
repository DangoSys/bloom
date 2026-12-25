This directory contains post-training code for language models, organized into three modules:

- `framework/`: Shared training infrastructure, model downloaders, and common utilities.
- `offline/`: Offline post-training pipelines (e.g., SFT, DPO, RFT / filtered trajectory training).
- `online/`: Online post-training pipelines (e.g., GRPO / RLVR and agentic RL).

## Quick Start

Follow the [training and publication workflow](../README.md#train).
Each stage accepts a complete local model and writes a merged checkpoint.
Use `--check-data` in place of `--output-dir PATH` for an encoding-only check.

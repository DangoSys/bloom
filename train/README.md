This directory contains post-training code for language models, organized into three modules:

- `framework/`: Shared training infrastructure, model downloaders, and common utilities.
- `offline/`: Offline post-training pipelines (e.g., SFT, DPO, RFT / filtered trajectory training).
- `online/`: Online post-training pipelines (e.g., GRPO / RLVR and agentic RL).

## Quick Start

Follow the [training and publication workflow](../README.md#how-to-train).
SFT and GRPO read and update `service/models/bloom/`. SFT uses demonstrations in
`output/rollouts/selected/`. GRPO uses the next numbered batch in `output/rollouts/`.
Both stages encode the data before starting workers.

Training uses Linux directory exchange to replace the checkpoint after merging.
Reserve temporary disk space for a second checkpoint. The previous weights
are discarded after the exchange. The file `service/models/bloom/.grpo_round`
records the completed round, starting at zero after SFT.

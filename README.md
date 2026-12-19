<p align="center">
    <img src="./docs//images/logo.png" width = "100%" height = "70%">
</p>

<div align="center" style="margin-top: -10pt;">

The best architecture intelligence will emerge here:)

</div>

## Quick Start

Bloom uses uv to manage Python packages and virtual environments. To install uv, run the command below or follow the [official installation guide](https://docs.astral.sh/uv/getting-started/installation/).

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

1. Installation

Set up the Python environment and install the training dependencies.

```bash
uv sync
```

2. Activate the Python environment

```bash
source .venv/bin/activate
```

## Run the Loop

### How to Deploy Custom Model

1. Download the base model weights into `models/Qwen4-35B-A3B/`:

```bash
uv run python train/framework/download_qwen4_35b_a3b.py
```

2. Start the local vLLM server (`0.0.0.0:8000`). Binding to `0.0.0.0` lets local Harbor Docker sandboxes reach vLLM directly at `http://172.17.0.1:8000/v1`:

```bash
./service/install.sh
service/.venv/bin/python service/main.py --model-dir models/Qwen4-35B-A3B \
  --adapter-dir models/Qwen4-35B-A3B-SFT
```

3. Verify the deployed models:

```bash
curl -fsS http://127.0.0.1:8000/v1/models
```

### How to Generate Trace

Harbor runs [Bloom DSH](harbor/README.md) in Docker and sends hardware builds and UVM simulations to the EDA server.

1. On the EDA server, start the `bbdev` server:

```bash
bbdev start --server --port 5300
```

2. Build the sandbox from a compatible Buckyball checkout and preview the first batch:

```bash
./harbor/install.sh /path/to/buckyball
uv run --no-sync python harbor/collect.py --start 0 --count 1 \
  --output-dir output/rollouts/round-01 --dry-run
```

Remove `--dry-run` to collect trajectories and `scores.jsonl`. See [Harbor](harbor/README.md) for the standalone trial.

### How to Train

Stop `service/main.py` before training so all 8 GPUs are free for FSDP2 + LoRA training.

1. **Offline SFT** (`train/dataset/ball/output/` → `models/Qwen4-35B-A3B-SFT/`):

```bash
uv run python train/offline/main.py
```

2. **Online Agent GRPO** (`train/online/rollouts/` → `models/Qwen4-35B-A3B-GRPO/`):

```bash
uv run python train/online/main.py
```

3. Restart `service/main.py` to serve the newly trained LoRA adapter and start the next trace-generation round.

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
python service/main.py
```

3. Verify the deployed models:

```bash
curl -fsS http://127.0.0.1:8000/v1/models
```

### How to Generate Trace

Traces are generated using upstream Harbor's pre-integrated `deepseek-harness` agent (`-a deepseek-harness`) inside local Docker sandboxes, routing hardware builds and UVM simulations (`bbdev`) over HTTP to the EDA server.

1. On the EDA server, start the `bbdev` server:

```bash
bbdev start --server --port 5300
```

2. On the GPU server, install Harbor and build the `bloom-dsh-sandbox:latest` image:

```bash
./harbor/tools/scripts/install-all.sh
```

3. Run a single Harbor trial:

```bash
OPENAI_API_KEY=bloom-local uv run harbor run \
  -p harbor/tasks/ball \
  -a deepseek-harness \
  -m openai/Qwen4-35B-A3B-SFT \
  --base-url http://172.17.0.1:8000/v1 \
  --ak skip_install=true \
  --ak context_window=131072 \
  --ak max_tokens=8192 \
  -o output/harbor-jobs
```

4. Or batch-collect grouped rollouts and `scores.jsonl` into `train/online/rollouts/`:

```bash
uv run python train/dataset/collect.py
```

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

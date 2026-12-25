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

1. Initialize [Berth](https://github.com/DangoSys/berth) and download the base model once into `service/models/bloom/`.

```bash
git submodule update --init -- service
./service/deploy/install.sh
uv run python train/framework/download_qwen4_35b_a3b.py
```

2. Start the local vLLM server (`0.0.0.0:8000`). Binding to `0.0.0.0` lets local Harbor Docker sandboxes reach vLLM directly at `http://172.17.0.1:8000/v1`:

```bash
uv run python service/deploy/main.py
```

3. Verify the deployed model:

```bash
curl -fsS http://127.0.0.1:8000/v1/models
```

### How to Generate Trace

Harbor runs Ball tasks in Docker. The [sandbox](harbor/README.md) uses `service/harness/dsh` to call the local Berth model and sends hardware builds and UVM simulations to the EDA server.

1. On the EDA server, start the `bbdev` server:

```bash
bbdev start --server --port 5300
```

2. After SFT, restart Berth, build the sandbox from a compatible Buckyball checkout and collect the first batch.

```bash
./harbor/install.sh /path/to/buckyball
uv run python harbor/collect.py --task harbor/tasks/ball
```

Harbor saves trajectories and `scores.jsonl` under `output/rollouts/round-01/`. See [Harbor](harbor/README.md) for the standalone trial.

### How to Train

Stop `service/deploy/main.py` before training so all 8 GPUs are free for FSDP2 + LoRA training.

Both stages replace `service/models/bloom/` with the merged model after successful training.

1. **Offline SFT** uses selected demonstrations in `output/rollouts/selected/`.

```bash
uv run python train/offline/main.py
```

2. **Online Agent GRPO** uses the scored batch collected with the current model.

```bash
uv run python train/online/main.py
```

3. Restart Berth to evaluate the model or collect the next round. To publish the validated GRPO model to [DangoSys/bloom](https://huggingface.co/DangoSys/bloom), run

```bash
uv run python publish/main.py
```

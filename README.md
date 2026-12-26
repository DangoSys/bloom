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

Install the training, publishing and inference dependencies and build the [Harbor sandbox](harbor/README.md). The installer fetches Buckyball automatically. The image build requires Docker, rsync, npm and Corepack.

```bash
./scripts/install.sh
```

2. Activate the Python environment

```bash
source .venv/bin/activate
```

## Run the Loop

### How to Deploy Custom Model

1. Download the base model once into `service/models/bloom/`.

```bash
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

Harbor runs multi-step Buckyball tasks (`harbor/tasks/<level>/<mode>/`, running steps `0_stack` through `3_phy` or `3_fpga`/`4_phy`, parameterized by `--target`) in isolated Docker sandboxes. The [sandbox](harbor/README.md) uses `service/harness/dsh` to call the local Berth model.

After SFT, restart Berth and collect the next batch:

```bash
uv run python harbor/collect.py --task harbor/tasks/plugin/implement --target balls/matadd
```

Harbor saves trajectories and `scores.jsonl` under `output/rollouts/round-01/`. See [Harbor](harbor/README.md) for the task layout and sandbox setup.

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

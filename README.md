<p align="center">
    <img src="./docs//images/logo.png" width = "100%" height = "70%">
</p>

<div align="center" style="margin-top: -10pt;">

The best architecture intelligence will emerge here:)

</div>

## Bloom

Bloom trains and evaluates models and publishes standalone checkpoints to
[Hugging Face](https://huggingface.co/DangoSys/bloom).
[Berth](https://github.com/DangoSys/berth) owns inference. Both Bloom and
[Buckyball](https://github.com/DangoSys/buckyball) pin Berth at `service/`.
Bloom uses local training output. Buckyball downloads a published release.

## Train

### Offline SFT

Run from the repository root with [uv](https://docs.astral.sh/uv/).
Download the base checkpoint once. Stop Berth before training to free all eight GPUs.

```bash
uv sync --locked
uv run python train/framework/download_qwen4_35b_a3b.py
uv run python -m train.offline.main \
  --model-dir models/Qwen4-35B-A3B \
  --data-dir output/rollouts/selected \
  --output-dir models/rounds/sft/bloom
```

Use selected demonstration trajectories for SFT. Both SFT and GRPO use
FSDP2 and LoRA internally. After the workers exit, Bloom merges the update
on CPU and writes one complete model to a fresh output directory. Reserve
host RAM for the full model and disk space for each round.

### Collect scored rollouts with Berth and Harbor

Keep the final directory name `bloom`. Berth uses the resolved directory
name as its API model ID. Point the symlink at the round under evaluation
and restart Berth when changing rounds.

```bash
git submodule update --init -- service
./service/deploy/install.sh
mkdir -p service/models
ln -sfnT ../../models/rounds/sft/bloom service/models/bloom
service/deploy/.venv/bin/python service/deploy/main.py
```

From a second terminal, check `curl -fsS http://127.0.0.1:8000/v1/models`.
For [Harbor collection](harbor/README.md), start `bbdev start --server --port 5300`
on the EDA server. Use a compatible Buckyball checkout containing
`examples/prefab/units/balls/` and supporting `bbdev uvm --ball`.

```bash
./harbor/install.sh /path/to/compatible-buckyball
uv run --no-sync python harbor/collect.py --start 0 --count 1 \
  --output-dir output/rollouts/round-01 --dry-run
```

Remove `--dry-run` to collect trajectories and scores.

### Reinforcement learning with GRPO

Stop Berth and train from the SFT checkpoint that generated this batch.
For subsequent rounds, collect fresh rollouts with the latest GRPO checkpoint
and use that same checkpoint as the next training input.

```bash
uv run python -m train.online.main \
  --model-dir models/rounds/sft/bloom \
  --data-dir output/rollouts/round-01 \
  --output-dir models/rounds/grpo-01/bloom
```

## Publish a validated model

Use Berth to evaluate the latest GRPO checkpoint locally before publishing.
The first command checks that the
The second repeats the check and uploads
the complete checkpoint using your Hugging Face credentials.

```bash
uv run python -m publish.main --model-dir models/rounds/grpo-01/bloom
uv run python -m publish.main --model-dir models/rounds/grpo-01/bloom --upload
```

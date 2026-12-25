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

Run commands from the repository root with [uv](https://docs.astral.sh/uv/).
Bloom uses one model directory, `models/bloom/`, from download through
publication. Set up Berth once to read that directory.

```bash
git submodule update --init -- service
./service/deploy/install.sh
mkdir -p service/models
ln -sT ../../models/bloom service/models/bloom
uv run python train/framework/download_qwen4_35b_a3b.py
```

### Offline SFT

Place selected demonstration trajectories directly in `output/rollouts/selected/`.
Stop Berth before training so all eight GPUs are free.

```bash
uv run python train/offline/main.py
```

SFT trains the downloaded model and records round zero. Each training stage
merges LoRA on CPU and replaces `models/bloom/` only after the new checkpoint
is complete. The previous weights are discarded. Reserve temporary space for
a second checkpoint during the merge. This operation uses Linux directory
exchange on the same filesystem.

### Collect scored rollouts

Set up the [Harbor sandbox](harbor/README.md) and EDA server once.
Start Berth and run collection in another terminal.

```bash
uv run python service/deploy/main.py
```

```bash
uv run python harbor/collect.py
```

Harbor checks that Berth is serving the current checkpoint. The first batch
goes to `output/rollouts/round-01/`. A completed batch cannot be overwritten.

### Reinforcement learning with GRPO

Stop Berth and run the next training round.

```bash
uv run python train/online/main.py
```

GRPO reads `models/bloom/` and its matching scored batch. The checkpoint's
`.grpo_round` file records the last completed round. Collection and training
use the next number, and a failed training run leaves the number unchanged.
Restart Berth to evaluate the result or collect the next batch. Repeat collection
and GRPO for each subsequent round.

## Publish

After evaluating the latest GRPO model, run the following command with
Hugging Face write access. It validates `models/bloom` locally and immediately
uploads the full checkpoint to [DangoSys/bloom](https://huggingface.co/DangoSys/bloom).

```bash
uv run python publish/main.py
```

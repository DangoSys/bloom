# Agent GRPO

Run from the repository root after collecting a scored batch and stopping Berth.

```bash
uv run python train/online/main.py
```

The first round uses SFT and `output/rollouts/round-01`. Each successful
round replaces `service/models/bloom` and selects the next batch for collection.

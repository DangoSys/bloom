---
name: sft
description: Prepare, run or debug Bloom offline supervised fine-tuning on assistant trajectories with Qwen4, FSDP2 and LoRA.
---

# Offline supervised fine-tuning

Confirm the selected trajectories are suitable for imitation. Offline training computes cross-entropy on all assistant targets. It does not filter by `scores.jsonl`. Use `$trajectory-data` for encoding and chunking issues.

Place demonstrations in `output/rollouts/selected/` and train from the repository root.

```bash
uv run python train/offline/main.py
```

Check the example count. One long session can yield several chunks. When changing the loss, verify that each target is predicted from the preceding position and masked positions contribute no loss. The current per-device batch size is one.

Stop Berth and free all eight GPUs before training. Training merges LoRA and updates `service/models/bloom`. Restart Berth and verify with `$vllm`.

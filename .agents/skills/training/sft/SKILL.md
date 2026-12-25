---
name: sft
description: Prepare, run or debug Bloom offline supervised fine-tuning on assistant trajectories with Qwen4, FSDP2 and LoRA.
---

# Offline supervised fine-tuning

Confirm the selected trajectories are suitable for imitation. Offline training computes cross-entropy on all assistant targets. It does not filter by `scores.jsonl`. Use `$trajectory-data` for encoding and chunking issues.

Check the actual data from the repository root in the training environment. This loads the tokenizer and encoder without model weights.

```bash
uv run python -m train.offline.main \
  --model-dir models/Qwen4-35B-A3B \
  --data-dir output/rollouts/round-01 --check-data
```

Check the example count. One long session can yield several chunks. When changing the loss, verify that each target is predicted from the preceding position and masked positions contribute no loss. The current per-device batch size is one.

Training uses eight GPUs. Verify availability and avoid overlap with serving. Replace `--check-data` with `--output-dir` and a new directory. Use full model directories for input and output. Training merges LoRA automatically. Point Berth to this round’s `bloom` directory and verify with `$vllm` before collection.

# Agent GRPO

Use the model that generated the scored Harbor rollouts. Run from the repository root.

```bash
uv run python -m train.online.main \
  --model-dir models/rounds/sft/bloom \
  --data-dir output/rollouts/round-01 \
  --output-dir models/rounds/grpo-01/bloom
```

Training merges the LoRA update into a standalone model for local evaluation.

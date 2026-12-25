---
name: grpo
description: Run or debug Bloom group-relative policy training from scored rollouts, including group normalization, gradient direction, and LoRA updates.
---

# Group-relative policy training

Select the policy that produced the rollouts and the matching batch directory. Collection and training run separately. The training entrypoint makes no live Harbor requests. Use `$collect-rollouts` for fresh samples.

```bash
uv run python -m train.online.main \
  --model-dir models/rounds/sft/bloom \
  --data-dir output/rollouts/round-01 --check-data
```

- Match scores to trajectories one-to-one by `session_id`. Compute the mean and population standard deviation within each `group` for the same task and sampling round. Singleton and constant groups carry no learning signal. Inspect informative group counts and reward distributions.
- Standardized advantages are clipped to `[-2, 2]`. Zero advantages contribute no updates. Check gradient direction with two different rewards. Positive advantages should increase the selected token log probability and negative ones should decrease it.
- The loss implements an advantage-weighted policy gradient. Collected data lacks token-level old policy log probabilities. Advantage clipping differs from PPO ratio clipping. There is no reference-policy KL term.

Training requires eight available GPUs. Replace `--check-data` with `--output-dir` and a fresh path. Use full model directories for input and output. Training merges LoRA automatically. Point Berth to this round’s `bloom` directory and verify with `$vllm` before collection.

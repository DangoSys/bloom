---
name: grpo
description: Run or debug Bloom group-relative policy training from scored rollouts, including group normalization, gradient direction, and LoRA updates.
---

# Group-relative policy training

Use `$collect-rollouts` with the current model. Training selects the matching scored batch automatically.

```bash
uv run python train/online/main.py
```

- Match scores to trajectories one-to-one by `session_id`. Compute the mean and population standard deviation within each `group` for the same task and sampling round. Singleton and constant groups carry no learning signal. Inspect informative group counts and reward distributions.
- Standardized advantages are clipped to `[-2, 2]`. Zero advantages contribute no updates. Check gradient direction with two different rewards. Positive advantages should increase the selected token log probability and negative ones should decrease it.
- The loss implements an advantage-weighted policy gradient. Collected data lacks token-level old policy log probabilities. Advantage clipping differs from PPO ratio clipping. There is no reference-policy KL term.

Stop Berth and free all eight GPUs before training. Training merges LoRA and updates `service/models/bloom`. Restart Berth and verify with `$vllm`.

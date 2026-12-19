---
name: collect-rollouts
description: Prepare or diagnose Bloom Ball tasks, Harbor bloom-dsh sampling, sandbox verification and publication of scored rollouts.
---

# Collect scored trajectories

Preview the selection from the repository root. The start index is zero-based, the count must be positive and the range must fit. Choose an output directory that does not exist yet.

```bash
uv run --no-sync python harbor/collect.py --start 0 --count 1 \
  --model Qwen4-35B-A3B-SFT --n-samples 4 --n-concurrent 4 \
  --output-dir output/rollouts/round-01 --dry-run
```

Preview only resolves Harbor configuration. Check three handoffs before execution.

1. Use `$vllm` to verify model availability from the sandbox. Supply the container-accessible API endpoint through `--base-url` and the bare model ID through `--model`.
2. Match the sandbox snapshot, task prompt, `tests/ball.txt` and remote EDA target. The template requires `examples/prefab/units/balls`, remote synchronization and the `--ball` selector for `bbdev uvm`. If upstream supports only `--ip`, stop and report the mismatch. An IP test cannot establish Ball correctness.
3. Confirm that build and simulation return real results for the selected Ball. Distinguish infrastructure errors from design failures and check scoring evidence in the `verifier` logs.

Remove `--dry-run` to execute. Stop at the first failed job and inspect the printed directory under `output/harbor-jobs`. Publication requires the whole batch to pass collection checks. Verify that both trajectory and score counts equal tasks times samples. Pass this round's output directory directly to `$grpo`.

---
name: collect-rollouts
description: Prepare or diagnose Bloom Ball tasks, Harbor bloom-dsh sampling, sandbox verification and publication of scored rollouts.
---

# Collect scored trajectories

Specify a repository-relative task directory. For generated tasks, use `--task harbor/tasks/ball/matmul` and optionally `--count` for consecutive catalog entries.

```bash
uv run python harbor/collect.py --task harbor/tasks/ball
```

1. Use `$vllm` to verify that Berth serves the current `service/models/bloom` and is reachable from the sandbox.
2. Match the sandbox snapshot, task prompt, `tests/ball.txt` and remote EDA target. The template requires `examples/prefab/units/balls`, remote synchronization and the `--ball` selector for `bbdev uvm`. If upstream supports only `--ip`, stop and report the mismatch. An IP test cannot establish Ball correctness.
3. Confirm that build and simulation return real results for the selected Ball. Distinguish infrastructure errors from design failures and check scoring evidence in the `verifier` logs.

Stop at the first failed job and inspect the printed directory under `output/harbor-jobs`. Publication requires the whole batch to pass collection checks. Verify that both trajectory and score counts equal tasks times samples. `$grpo` selects this batch automatically.

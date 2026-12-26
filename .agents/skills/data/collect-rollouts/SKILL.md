---
name: collect-rollouts
description: Prepare or diagnose multi-step Bloom Buckyball Harbor tasks, bloom-dsh sampling, isolated verification and publication of scored rollouts.
---

# Collect scored trajectories

Specify a multi-step task directory `--task harbor/tasks/<level>/<mode>` (steps `0_stack` through `3_phy` or `3_fpga`/`4_phy`) and one or more `--target` names explicitly:

```bash
uv run python harbor/collect.py --task harbor/tasks/plugin/implement --target balls/matadd
```

1. Use `$vllm` to verify that Berth serves the current `service/models/bloom` and is reachable from the sandbox.
2. Confirm `bloom-buckyball:local` was built from the current local Buckyball checkout (`./harbor/install.sh ../buckyball`) and that tools required by the chosen task (Verilator, UVM+VCS, DC/PTPX/ICC2) are available.
3. Confirm the separate verifier produces authentic `result.json` and `reward.txt`. Distinguish infrastructure/missing-tool failures (errored trials) from design or timing failures (`0.0`), and verify `baseline` vs `candidate` PPA on `optimize` tasks.

Stop at the first failed job and inspect the printed directory under `output/harbor-jobs`. Publication requires the whole batch to pass collection checks. Verify that trajectory and score counts match the total executed steps across all trials. `$grpo` selects this batch automatically.

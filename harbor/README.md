# Harbor and Berth

Harbor runs Buckyball tasks in Docker using `service/harness/dsh` from Berth against the local vLLM endpoint at `http://172.17.0.1:8000/v1`.

## Task Layout

Each level × mode is one native Harbor multi-step task (`harbor/tasks/<level>/<mode>/`, **7 tasks total**), parameterized by `{target}`:

- **Levels**:
  - `plugin/{implement,optimize}` (`examples/playground/unit/{target}`): `0_stack` → `1_bemu` → `2_rtl` → `3_phy`
  - `abstract/optimize` (**optimize only**; fixes `examples/`, `bbdev/`, `verify/`, `bb-tests/` and collects git diff patches over core framework dirs `stack/` → `bebop/` → `arch/` → `physical/`, evaluated against `--abstract {target}` and `--integration {target}`): `0_stack` → `1_bemu` → `2_rtl` → `3_phy`
  - `system/{implement,optimize}` (`examples/playground/system/{target}`): `0_stack` → `1_bemu` → `2_rtl` → `3_fpga` → `4_phy`
  - `design/{implement,optimize}` (`examples/designs/{target}`): `0_stack` → `1_bemu` → `2_rtl` → `3_fpga` → `4_phy`
- **Modes**:
  - `implement/`: deletes all editable layer scopes in `environment/Dockerfile` and wipes git history. Each step builds on the previous step in the same agent container and is verified in a fresh separate `bloom-buckyball:local` verifier container; steps `0..2` gate progression on `min_reward = 1.0`.
  - `optimize/`: keeps the clean baseline intact. Each step measures the clean baseline then applies the agent's cumulative submission (directory copy for `plugin`/`system`/`design`, scoped `git diff` patch for `abstract`), gating `0..2` on `min_reward = 0.000001`.
- **Stage 3 & 4 (`3_fpga` → `4_phy`)**: Harbor's `MultiStepTrial` executes steps sequentially, so on `system/` and `design/` `3_fpga` (FPGA via `bebop-p2e`) runs before `4_phy` (DC + PT + ICC2), without a `min_reward` gate blocking `4_phy`.

Each task directory contains:

- `environment/Dockerfile` — agent image built on `bloom-buckyball:local`
- `task.toml` — Harbor `[[steps]]` pipeline, `min_reward` gates, cumulative `[[steps.verifier.collect]]` hooks, and per-step scope metadata
- `steps/<step>/instruction.md` — prompt for that stage
- `steps/<step>/verifier/` — declarative numbered step files (`0_*.toml`, `1_*.toml`, ..., line 1 is a bare `bbdev` subcommand such as `compiler --build '--design {target}'`, `[ppa]` declares only the real metrics of that stage) plus that step's own `scorer.py`

During staging, `collect.py` maps each step's `verifier/` directory to Harbor's `steps/<step>/tests/` alongside `harbor/runtime/runner.py` and a clean `bloom-buckyball:local` verifier `Dockerfile`. After Harbor finishes, `collect.py` exports each executed step's trajectory and step-level reward into `output/rollouts/round-XX/scores.jsonl` (grouped per step for GRPO).

## Build and Collect

```bash
./harbor/install.sh ../buckyball
uv run python harbor/collect.py --task harbor/tasks/plugin/implement --target balls/matadd
uv run python harbor/collect.py --task harbor/tasks/abstract/optimize --target dsa
uv run python harbor/collect.py --task harbor/tasks/design/optimize --target piplus
```

Harbor-native rollout collection for `train/dataset/ball/tasks.py`.

Runs `dsh` inside local Harbor Docker sandboxes (`harbor/dsh_agent.py`) against local `vLLM`, routes `bbdev` hardware builds/UVM runs to `runtime-01`, and writes timestamped session JSONL traces and `scores.jsonl` into `train/online/rollouts/`.

```bash
uv run python train/dataset/collect.py
```

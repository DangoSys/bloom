Harbor-native rollout collection for `train/dataset/ball/tasks.py`.

Runs upstream Harbor's `deepseek-harness` agent inside local Docker sandboxes against local `vLLM`, routes `bbdev` hardware builds/UVM runs to `runtime-01`, and writes timestamped ATIF `trajectory.json` files and `scores.jsonl` into `train/online/rollouts/`.

```bash
uv run python train/dataset/collect.py
```

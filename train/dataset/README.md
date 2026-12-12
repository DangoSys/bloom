Harbor-native trajectory collection for `train/dataset/<task>/tasks.py`.

Runs `dsh` inside local Harbor Docker sandboxes (`harbor/dsh_agent.py`) against local `vLLM`, routes `bbdev` hardware builds/UVM runs to `runtime-01` via `BBDEV_REMOTE`, and writes timestamped session JSONL traces and `scores.jsonl` locally.

```bash
uv run python train/dataset/collect.py --task ball --source bloom --model Qwen4-35B-A3B-SFT --start 0 --count 4 --n-samples 4 --n-concurrent 4
```

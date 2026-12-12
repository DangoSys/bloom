This directory holds shared training utilities used by both `offline/` and `online/` pipelines:

- `dist.py`: Multi-GPU `torch.multiprocessing.spawn` launcher, worker env setup, and DeepSpeed ZeRO-3 config.
- `download_qwen3_8b.py`: Downloads the official `Qwen/Qwen3-8B` checkpoint into `models/Qwen3-8B`.
- `download_qwen4_35b_a3b.py`: Downloads the official `Qwen/Qwen4-35B-A3B` checkpoint into `models/Qwen4-35B-A3B`.

```bash
cd train/framework
uv run python download_qwen3_8b.py
uv run python download_qwen4_35b_a3b.py
```

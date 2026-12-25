This directory holds shared training utilities used by both `offline/` and `online/` pipelines:

- `dist.py`: Multi-GPU `torch.multiprocessing.spawn` launcher, worker env setup, and FSDP2 configuration and checkpoint merging.
- `download_qwen4_35b_a3b.py`: Downloads the official `Qwen/Qwen4-35B-A3B` checkpoint into `models/Qwen4-35B-A3B`.

```bash
cd train/framework
uv run python download_qwen4_35b_a3b.py
```

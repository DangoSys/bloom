This directory holds shared training utilities used by both `offline/` and `online/` pipelines:

- `paths.py`: Fixed checkpoint and rollout paths shared by collection and training.
- `dist.py`: Multi-GPU `torch.multiprocessing.spawn` launcher, worker env setup, and FSDP2 configuration and checkpoint merging.
- `download_qwen4_35b_a3b.py`: Downloads the official `Qwen/Qwen4-35B-A3B` checkpoint into `service/models/bloom`.

```bash
uv run python train/framework/download_qwen4_35b_a3b.py
```

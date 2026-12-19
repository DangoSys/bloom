# Harbor and Bloom DSH

Harbor runs Ball tasks in Docker. Bloom DSH calls the local vLLM endpoint at `http://172.17.0.1:8000/v1`. The sandbox sends hardware builds and UVM runs to `bbdev` at `http://192.168.99.15:5300`.

## Layout

- `install.sh` builds `bloom-dsh-sandbox:local` from a Buckyball snapshot, the sandbox files in `environment/` and the pinned harness in `service/harness/`.
- `bloom-dsh/` connects the preinstalled DSH and its session trace plugin to Harbor.
- `tasks/ball/` contains a standalone `vec_add_i16` task and a separate catalog for batch collection. Both use the same verifier.
- `collect.py` runs the selected tasks and publishes one JSONL file per scored session plus `scores.jsonl`. Full trial logs stay under `output/harbor-jobs/`.

## Batch collection

Run from the repository root with a Buckyball checkout that supports `bbdev uvm --ball` and remote synchronization.

```bash
./harbor/install.sh /path/to/buckyball
uv run --no-sync python harbor/collect.py --start 0 --count 1 \
  --output-dir output/rollouts/round-01 --dry-run
```

The preview resolves Harbor configuration without starting Docker. For collection, start the model service and the EDA server, choose a new output directory and remove `--dry-run`. An incomplete batch is never published.

## Standalone trial

```bash
PYTHONPATH=harbor/bloom-dsh OPENAI_API_KEY=bloom-local uv run --no-sync harbor run \
  -p harbor/tasks/ball \
  -a dsh_agent:DshAgent \
  -m openai/Qwen4-35B-A3B-SFT \
  --base-url http://172.17.0.1:8000/v1 \
  --ak context_window=131072 \
  --ak max_tokens=8192 \
  -o output/harbor-jobs
```

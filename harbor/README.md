# Harbor and Berth

Harbor runs Ball tasks in Docker. The sandbox runs `service/harness/dsh` from Berth and calls its local vLLM endpoint at `http://172.17.0.1:8000/v1`. The sandbox sends hardware builds and UVM runs to `bbdev` at `http://192.168.99.15:5300`.

## Layout

- `install.sh` builds `bloom-dsh-sandbox:local` from a Buckyball snapshot, the sandbox files in `environment/` and the pinned harness in `service/harness/`.
- `bloom-dsh/` uses Harbor’s headless runner and ATIF exporter. The agent checks that `dsh` resolves to `/opt/bloom/harness/dsh` in the image.
- `tasks/ball/` contains a standalone `vec_add_i16` task and a separate catalog for batch collection. Both use the same verifier.
- `collect.py` runs the selected tasks and publishes one JSONL file per scored session plus `scores.jsonl`. Full trial logs stay under `output/harbor-jobs/`.

## Batch collection

Run `./install.sh` at the Bloom root first. Build the sandbox once with a Buckyball checkout containing
`examples/prefab/units/balls/` and supporting `bbdev uvm --ball` and remote sync.
Start `bbdev start --server --port 5300` on the EDA server.

```bash
./harbor/install.sh /path/to/compatible-buckyball
```

After SFT, [start Berth](../README.md#how-to-deploy-custom-model) with the updated `service/models/bloom/` checkpoint.
Pass a task directory relative to the repository root. `--task` is required.
The standalone directory runs `vec_add_i16`.

```bash
uv run python harbor/collect.py --task harbor/tasks/ball
```

For a generated task, append its catalog name to `harbor/tasks/ball/`.
By default only that task runs. This example runs `matmul` and then `matmul_u8`
in [catalog order](tasks/ball/catalog.py).

```bash
uv run python harbor/collect.py --task harbor/tasks/ball/matmul --count 2
```

The active model determines the numbered batch in `output/rollouts/`.
An incomplete batch is never published. Train GRPO before collecting the next batch.

## Standalone trial

```bash
PYTHONPATH=harbor/bloom-dsh OPENAI_API_KEY=bloom-local uv run --no-sync harbor run \
  -p harbor/tasks/ball \
  -a dsh_agent:DshAgent \
  -m openai/bloom \
  --base-url http://172.17.0.1:8000/v1 \
  --ak context_window=131072 \
  --ak max_tokens=8192 \
  -o output/harbor-jobs
```

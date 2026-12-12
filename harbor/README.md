# Harbor Sandbox + DeepSeek Harness (`dsh`)

Runs DeepSeek Harness (`dsh`) as a registered Harbor `BaseInstalledAgent` inside local Docker sandboxes on `ubuntu-gpu03`, talking directly to local `vLLM` (`http://172.17.0.1:8000/v1`) and routing `bbdev` hardware build/UVM calls to `runtime-01`'s `iii` HTTP server (`BBDEV_REMOTE=http://192.168.99.15:5300`).

## Layout

- **`dsh_agent.py`** (`DshAgent`): Harbor `BaseInstalledAgent` (`--agent dsh_agent:DshAgent`) running `dsh --profile headless` inside the sandbox and writing timestamped JSONL traces to `/logs/agent/traces/`.
- **`harness/`**: The `dsh` application (`dsh`, `config.yml`, `packages/session-trace/`, `thirdparty/deepseek-harness/`).
- **`environment/`**: Sandbox `Dockerfile` + `nix-shim`.
- **`tasks/ball/`**: Harbor Ball task template (`task.toml`, `instruction.md`, `tests/test.sh`).
- **`tools/scripts/install-all.sh`**: Single end-to-end installer (`uv sync`, `dsh` build & profile setup, lean `buckyball` snapshot & sandbox image build).

## Usage

1. Start `bbdev` server on `runtime-01`:
```bash
nix develop -c ./bbdev/bbdev start --server --port 5300
```
2. Start local `vLLM` on `ubuntu-gpu03`:
```bash
python service/main.py
```
3. Install Harbor + `dsh` and build the sandbox image:
```bash
./harbor/tools/scripts/install-all.sh
```
4. Run a Harbor trial:
```bash
PYTHONPATH=harbor uv run harbor run \
  --path harbor/tasks/ball \
  --agent dsh_agent:DshAgent \
  --model Qwen4-35B-A3B-SFT \
  -o output/harbor-jobs
```

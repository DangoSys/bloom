# Harbor Sandbox + Official DeepSeek Harness (`deepseek-harness`)

Runs upstream Harbor's pre-integrated `deepseek-harness` agent (`-a deepseek-harness`) inside local Docker sandboxes on `ubuntu-gpu03`, talking directly to local `vLLM` (`http://172.17.0.1:8000/v1`) and routing `bbdev` hardware build/UVM calls to `runtime-01`'s `iii` HTTP server (`BBDEV_REMOTE=http://192.168.99.15:5300`).

## Layout

- **`environment/`**: Sandbox `Dockerfile` (`rust:1.97.1-slim-bookworm` + Node 24 + `@deepseek-ai/dsh` + lean `buckyball` snapshot) + `nix-shim`.
- **`tasks/ball/`**: Harbor Ball task template (`task.toml`, `instruction.md`, `tests/test.sh`).
- **`tools/scripts/install-all.sh`**: Single installer (`uv sync` + stage `buckyball` snapshot + build `bloom-dsh-sandbox:latest`).

## Usage

1. Start `bbdev` server on `runtime-01`:
```bash
nix develop -c ./bbdev/bbdev start --server --port 5300
```
2. Start local `vLLM` on `ubuntu-gpu03`:
```bash
python service/main.py
```
3. Install Harbor and build the sandbox image:
```bash
./harbor/tools/scripts/install-all.sh
```
4. Run a Harbor trial:
```bash
OPENAI_API_KEY=bloom-local uv run harbor run \
  -p harbor/tasks/ball \
  -a deepseek-harness \
  -m openai/Qwen4-35B-A3B-SFT \
  --base-url http://172.17.0.1:8000/v1 \
  --ak skip_install=true \
  --ak context_window=131072 \
  --ak max_tokens=8192 \
  -o output/harbor-jobs
```

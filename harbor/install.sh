#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 1 || -z "$1" ]]; then
  echo "Usage: $0 <Buckyball source directory or rsync source>" >&2
  exit 2
fi

harbor_dir="$(cd "$(dirname "$0")" && pwd)"
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
stage="$work/image"
mkdir -p "$stage/buckyball" "$stage/harness" "$work/dsh"

echo "Staging the Buckyball sandbox sources..."
rsync -ar --files-from=- \
  --exclude='output/' --exclude='target/' --exclude='build/' --exclude='out/' \
  --exclude='__pycache__/' --exclude='*.log' --exclude='ucli.key' \
  --exclude='*.vcd' --exclude='*.fsdb' --exclude='*.saif' --exclude='*.vdb' \
  "$1/" "$stage/buckyball/" <<'FILES'
AGENTS.md
.agents/
examples/build.sc
examples/prefab/units/balls/
arch/src/main/scala/
verify/uvm/
docs/
bbdev/bbdev
bbdev/api/utils/
FILES

cd "$harbor_dir/.."
uv sync --locked
image="$(.venv/bin/python -c 'import tomllib; print(tomllib.load(open("harbor/tasks/ball/task.toml", "rb"))["environment"]["docker_image"])')"
cp harbor/environment/nix-shim "$stage/"
git submodule update --init --depth 1 -- service
cp -r service/harness/{dsh,profile,packages} "$stage/harness/"

echo "Building the pinned DeepSeek Harness..."
source_dir=thirdparty/deepseek-harness
git -C service submodule update --init --depth 1 -- "harness/$source_dir"
git -C "service/harness/$source_dir" archive HEAD | tar -x -C "$work/dsh"
export CI=true
npm install --prefix "$work/node" --no-audit --no-fund node-linux-x64@24.22.3
export PATH="$work/node/node_modules/node-linux-x64/bin:$PATH"
cp "$(command -v node)" "$stage/node"
cd "$work/dsh"
corepack pnpm install --frozen-lockfile
corepack pnpm run build:native-system
corepack pnpm exec tsx scripts/compile-referenced-projects.ts host-libraries

# Ship only the CLI dependency graph, without running workspace development hooks.
runtime="$stage/harness/$source_dir"
mkdir -p "$runtime"
rsync -a --exclude=node_modules --exclude='*.map' --exclude='*.tsbuildinfo' ./ "$runtime/"
cd "$runtime"
corepack pnpm --filter '@deepseek-ai/dsh...' install --prod --frozen-lockfile \
  --ignore-scripts --offline
# Workspace peers resolve from pnpm's shared dependency directory.
ln -s .pnpm/node_modules/@deepseek-ai node_modules/@deepseek-ai

echo "Building $image..."
docker build -f "$harbor_dir/environment/Dockerfile" -t "$image" "$stage"

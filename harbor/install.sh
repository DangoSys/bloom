#!/usr/bin/env bash
set -euo pipefail

harbor_dir="$(cd "$(dirname "$0")" && pwd)"
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
stage="$work/image"
mkdir -p "$stage/buckyball" "$stage/harness" "$work/dsh"

echo "Fetching Buckyball and its verification sources..."
buckyball="$work/buckyball"
git init -q "$buckyball"
git -C "$buckyball" remote add origin https://github.com/DangoSys/buckyball.git
git -C "$buckyball" fetch --depth 1 origin c4f9dbf188e685b4fdb0be697625f57d3d1a01b9
git -C "$buckyball" checkout -q --detach FETCH_HEAD
git -C "$buckyball" submodule update --init --depth 1 -- verify

echo "Staging the Buckyball sandbox sources..."
rsync -ar --files-from=- \
  --exclude='output/' --exclude='target/' --exclude='build/' --exclude='out/' \
  --exclude='__pycache__/' --exclude='*.log' --exclude='ucli.key' \
  --exclude='*.vcd' --exclude='*.fsdb' --exclude='*.saif' --exclude='*.vdb' \
  "$buckyball/" "$stage/buckyball/" <<'FILES'
.agents/
examples/build.sc
examples/prefab/balls/
arch/src/main/scala/
verify/uvm/
docs/
bbdev/bbdev
bbdev/api/utils/
FILES

cd "$harbor_dir/.."
image="$(.venv/bin/python -c 'import tomllib; print(tomllib.load(open("harbor/tasks/ball/task.toml", "rb"))["environment"]["docker_image"])')"
cp harbor/environment/nix-shim "$stage/"
cp -r service/harness/{dsh,profile,packages} "$stage/harness/"

echo "Building the pinned DeepSeek Harness..."
source_dir=thirdparty/deepseek-harness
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

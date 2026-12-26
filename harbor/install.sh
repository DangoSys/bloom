#!/usr/bin/env bash
set -euo pipefail

if [[ $# -gt 1 ]]; then
  echo "Usage: $0 [buckyball-dir]" >&2
  exit 2
fi

harbor_dir="$(cd "$(dirname "$0")" && pwd)"
bloom_dir="$(cd "$harbor_dir/.." && pwd)"
buckyball_dir="$(cd "${1:-$bloom_dir/../buckyball}" && pwd)"

for required in flake.nix flake.lock bbdev/bbdev examples/playground; do
  if [[ ! -e "$buckyball_dir/$required" ]]; then
    echo "Missing required Buckyball path: $buckyball_dir/$required" >&2
    exit 1
  fi
done

work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
stage="$work/image"
mkdir -p "$stage/harness" "$stage/buckyball" "$work/dsh"

cd "$bloom_dir"
image="bloom-buckyball:local"
cp -r service/harness/{dsh,profile,packages} "$stage/harness/"

echo "Staging local Buckyball snapshot from $buckyball_dir..."
rsync -a --filter=':- .gitignore' \
  --exclude='.git' \
  --exclude='/bbdev/api/.venv' \
  --exclude='/bbdev/api/data' \
  "$buckyball_dir/" "$stage/buckyball/"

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
ln -s .pnpm/node_modules/@deepseek-ai node_modules/@deepseek-ai

echo "Building $image..."
docker build --network=host --build-arg HTTPS_PROXY \
  -f "$harbor_dir/runtime/Dockerfile" -t "$image" "$stage"

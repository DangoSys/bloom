#!/usr/bin/env bash
set -euo pipefail

mkdir -p /logs/verifier
read -r ball < "$(dirname "$0")/ball.txt"
if [[ ! "$ball" =~ ^[a-z][a-z0-9_]*$ ]]; then
  echo "Invalid Ball name" >&2
  exit 1
fi
ball_dir="/workspace/buckyball/examples/prefab/units/balls/$ball"

cleanup_remote() {
  curl -fsS -X POST "$BBDEV_REMOTE/remote/sync" \
    -H "Content-Type: application/json" \
    -d "{\"workspace\":\"$(hostname)\",\"clean\":true}" >/dev/null
}
trap cleanup_remote EXIT

finish() {
  local score="$1"
  printf '%s\n' "$score" > /logs/verifier/reward.txt
  echo "Ball=$ball dirs=$have_dirs/${#required_dirs[@]} reward=$score"
  exit 0
}

required_dirs=(configs arch sims emu stack workloads verify)
have_dirs=0
for dir in "${required_dirs[@]}"; do
  if [[ -d "$ball_dir/$dir" ]]; then
    have_dirs=$((have_dirs + 1))
  fi
done

if [[ $have_dirs -ne ${#required_dirs[@]} || ! -f "$ball_dir/README.md" ]]; then
  finish 0.0
fi

cargo build --manifest-path "$ball_dir/verify/casegen/Cargo.toml" \
  >/logs/verifier/casegen.log 2>&1 || finish 0.05
bbdev uvm --build "--ball $ball" >/logs/verifier/uvm_build.log 2>&1 || finish 0.20
bbdev uvm --run "--ball $ball" >/logs/verifier/uvm_run.log 2>&1 || finish 0.75
finish 1.0

#!/usr/bin/env bash
set -uo pipefail

mkdir -p /logs/verifier
ball="${BLOOM_BALL_NAME:-vec_add_i16}"
ball_dir="/workspace/buckyball/examples/prefab/units/balls/$ball"

cleanup_remote() {
  if [[ -n "${BBDEV_REMOTE:-}" ]]; then
    curl -s -X POST "${BBDEV_REMOTE%/}/remote/sync" \
      -H "Content-Type: application/json" \
      -d "{\"workspace\":\"$(hostname)\",\"clean\":true}" >/dev/null 2>&1 || true
  fi
}
trap cleanup_remote EXIT

score=0.0
have_dirs=0
for d in configs arch sims emu stack workloads verify; do
  [[ -d "$ball_dir/$d" ]] && have_dirs=$((have_dirs + 1))
done

if [[ $have_dirs -eq 7 && -f "$ball_dir/README.md" ]]; then
  score=0.05
  if cargo build --manifest-path "$ball_dir/verify/casegen/Cargo.toml" >/logs/verifier/casegen.log 2>&1; then
    score=0.20
  fi
  if bbdev uvm --build "--ball $ball" >/logs/verifier/uvm_build.log 2>&1; then
    score=0.75
    if bbdev uvm --run "--ball $ball" >/logs/verifier/uvm_run.log 2>&1; then
      score=1.0
    fi
  fi
fi

printf '%s\n' "$score" > /logs/verifier/reward.txt
echo "Ball=$ball dirs=$have_dirs/7 reward=$score"

#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "$0")/../.." && pwd)"
dsh="$root/thirdparty/deepseek-harness"
export DSH_HOME="${DSH_HOME:-$root/.dsh}"
export CI=true

git -C "$root" submodule update --init -- thirdparty/deepseek-harness
(
  cd "$dsh"
  corepack pnpm install --frozen-lockfile
  corepack pnpm run build
)

profile_dir="$DSH_HOME/profiles/web"
mkdir -p "$profile_dir"
if [[ ! -e "$profile_dir/cordis.patch.yml" ]]; then
  cp "$root/config.yml" "$profile_dir/cordis.patch.yml"
fi
"$root/dsh" plugin --profile web add "$root/packages/model-tunnel" "$root/packages/session-trace"

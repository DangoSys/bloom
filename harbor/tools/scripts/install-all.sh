#!/usr/bin/env bash
set -euo pipefail

harbor_dir="$(cd "$(dirname "$0")/../.." && pwd)"
repo_root="$(cd "$harbor_dir/.." && pwd)"
harness_dir="$harbor_dir/harness"
dsh_dir="$harness_dir/thirdparty/deepseek-harness"
stage="$repo_root/output/harbor-build"
image="${HARBOR_SANDBOX_IMAGE:-bloom-dsh-sandbox:latest}"
remote_host="${BBDEV_SSH_HOST:-wanghui@192.168.99.15}"
ssh_key="${BBDEV_SSH_KEY:-$HOME/.ssh/gpu03_tunnel}"
ssh_cmd="ssh -o BatchMode=yes -o GSSAPIAuthentication=no -i $ssh_key"

export DSH_HOME="${DSH_HOME:-$harness_dir/.dsh}"
export CI=true

echo "[1/4] Syncing Python dependencies (including harbor)..."
(cd "$repo_root" && uv sync)

echo "[2/4] Preparing DeepSeek Harness (dsh)..."
git -C "$repo_root" submodule update --init -- harbor/harness/thirdparty/deepseek-harness
if [[ ! -f "$dsh_dir/apps/cli/lib/bin.js" || "${DSH_REBUILD:-0}" == "1" ]]; then
  (
    cd "$dsh_dir"
    corepack pnpm install --frozen-lockfile
    corepack pnpm run build
  )
fi

echo "[3/4] Configuring dsh profiles (web, headless) with session-trace..."
for profile in web headless; do
  profile_dir="$DSH_HOME/profiles/$profile"
  mkdir -p "$profile_dir/node_modules/@bloom"
  rm -rf "$profile_dir/node_modules/@bloom/dsh-session-trace"
  ln -s "$harness_dir/packages/session-trace" "$profile_dir/node_modules/@bloom/dsh-session-trace"
  printf '[]\n' > "$profile_dir/cordis.yml"
  cp -f "$harness_dir/config.yml" "$profile_dir/cordis.patch.yml"
  bundle="@deepseek-ai/dsh-headless"
  [[ "$profile" == "web" ]] && bundle="@deepseek-ai/dsh-web-app"
  cat > "$profile_dir/package.json" <<EOF
{
  "name": "dsh-profile-$profile",
  "private": true,
  "dependencies": {
    "@bloom/dsh-session-trace": "link:$harness_dir/packages/session-trace"
  },
  "dsh": {
    "profile": {
      "bundles": [
        "@deepseek-ai/dsh-base",
        "$bundle",
        "@bloom/dsh-session-trace"
      ]
    }
  }
}
EOF
done

echo "[4/4] Staging sandbox context and building Docker image $image..."
mkdir -p "$stage/bin" "$stage/dsh/thirdparty/deepseek-harness" \
         "$stage/buckyball/bbdev/api/utils" \
         "$stage/buckyball/examples/prefab/units" \
         "$stage/buckyball/arch/src/main" \
         "$stage/buckyball/verify"

cp -f "$(command -v node)" "$stage/bin/node"
cp -f "$harbor_dir/environment/nix-shim" "$stage/nix-shim"
cp -f "$harbor_dir/environment/Dockerfile" "$stage/Dockerfile"

rsync -az --delete -e "$ssh_cmd" \
  "$remote_host:~/Code/buckyball/AGENTS.md" \
  "$stage/buckyball/"
rsync -az --delete -e "$ssh_cmd" \
  "$remote_host:~/Code/buckyball/examples/build.sc" \
  "$stage/buckyball/examples/"
rsync -az --delete -e "$ssh_cmd" \
  "$remote_host:~/Code/buckyball/.agents/" \
  "$stage/buckyball/.agents/"
rsync -az --delete -e "$ssh_cmd" \
  --exclude='output/' --exclude='target/' --exclude='*.log' --exclude='ucli.key' \
  "$remote_host:~/Code/buckyball/examples/prefab/units/balls/" \
  "$stage/buckyball/examples/prefab/units/balls/"
rsync -az --delete -e "$ssh_cmd" \
  --exclude='output/' --exclude='out/' --exclude='target/' --exclude='build/' \
  --exclude='*.log' --exclude='*.vcd' --exclude='*.fsdb' --exclude='*.saif' --exclude='*.vdb' \
  "$remote_host:~/Code/buckyball/arch/src/main/scala/" \
  "$stage/buckyball/arch/src/main/scala/"
rsync -az --delete -e "$ssh_cmd" \
  "$remote_host:~/Code/buckyball/verify/uvm/" \
  "$stage/buckyball/verify/uvm/"
rsync -az --delete -e "$ssh_cmd" \
  "$remote_host:~/Code/buckyball/docs/" \
  "$stage/buckyball/docs/"
rsync -az -e "$ssh_cmd" \
  "$remote_host:~/Code/buckyball/bbdev/bbdev" \
  "$stage/buckyball/bbdev/"
rsync -az --delete --exclude='__pycache__/' -e "$ssh_cmd" \
  "$remote_host:~/Code/buckyball/bbdev/api/utils/" \
  "$stage/buckyball/bbdev/api/utils/"

cp -f "$harness_dir/dsh" "$stage/dsh/dsh"
cp -f "$harness_dir/config.yml" "$stage/dsh/config.yml"
rsync -a --delete "$harness_dir/packages/" "$stage/dsh/packages/"
rsync -a --delete \
  --exclude='.git/' \
  --exclude='apps/desktop/' \
  --exclude='apps/desktop-host/' \
  --exclude='apps/desktop-publisher/' \
  --exclude='website/' \
  --exclude='*.map' \
  "$dsh_dir/" \
  "$stage/dsh/thirdparty/deepseek-harness/"

docker build -t "$image" "$stage"
echo "Harbor + dsh installation complete ($image)."

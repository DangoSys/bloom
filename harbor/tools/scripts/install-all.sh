#!/usr/bin/env bash
set -euo pipefail

harbor_dir="$(cd "$(dirname "$0")/../.." && pwd)"
repo_root="$(cd "$harbor_dir/.." && pwd)"
stage="$repo_root/output/harbor-build"
image="bloom-dsh-sandbox:latest"
remote_host="wanghui@192.168.99.15"
ssh_cmd="ssh -o BatchMode=yes -o GSSAPIAuthentication=no -i $HOME/.ssh/gpu03_tunnel"

echo "[1/2] Syncing Python dependencies (including upstream harbor)..."
(cd "$repo_root" && uv sync)

echo "[2/2] Staging Buckyball snapshot and building Docker image $image..."
mkdir -p "$stage/buckyball/bbdev/api/utils" \
         "$stage/buckyball/examples/prefab/units" \
         "$stage/buckyball/arch/src/main" \
         "$stage/buckyball/verify"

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

docker build -t "$image" "$stage"
echo "Harbor sandbox installation complete ($image)."

FROM rust:1.97.1-slim-bookworm

RUN sed -i 's|http://deb.debian.org|https://mirrors.tuna.tsinghua.edu.cn|g' /etc/apt/sources.list.d/debian.sources \
    && apt-get update && apt-get install -y --no-install-recommends \
      bash ca-certificates curl git python3 python3-requests ripgrep procps xz-utils \
    && rm -rf /var/lib/apt/lists/* \
    && curl -fsSL https://npmmirror.com/mirrors/node/v24.15.0/node-v24.15.0-linux-x64.tar.xz \
      | tar -xJ -C /usr/local --strip-components=1 \
    && npm install -g --registry=https://registry.npmmirror.com --no-audit --no-fund @deepseek-ai/dsh

COPY nix-shim /usr/local/bin/nix
RUN chmod +x /usr/local/bin/nix

# Lean Buckyball source snapshot with a clean git baseline so `bbdev` diffs
# and syncs only the agent's changes to the remote runtime-01 server.
COPY buckyball /workspace/buckyball
RUN chmod +x /workspace/buckyball/bbdev/bbdev \
    && ln -sf /workspace/buckyball/bbdev/bbdev /usr/local/bin/bbdev \
    && git -C /workspace/buckyball init -q \
    && git -C /workspace/buckyball config user.email "harbor@bloom.local" \
    && git -C /workspace/buckyball config user.name "Harbor Sandbox" \
    && git -C /workspace/buckyball add -A \
    && git -C /workspace/buckyball commit -q -m "buckyball sandbox baseline"

ENV BBDEV_REMOTE=http://192.168.99.15:5300

WORKDIR /workspace/buckyball

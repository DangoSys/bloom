FROM rust:1.97.1-slim-bookworm

RUN sed -i 's|http://deb.debian.org|https://deb.debian.org|g' /etc/apt/sources.list.d/debian.sources \
    && apt-get update && apt-get install -y --no-install-recommends \
      bash ca-certificates curl git python3 python3-requests ripgrep procps musl-tools \
    && rm -rf /var/lib/apt/lists/*

COPY node /usr/local/bin/node
COPY nix-shim /usr/local/bin/nix
RUN chmod +x /usr/local/bin/node /usr/local/bin/nix

# Keep the repository baseline independent of the agent and its session files.
COPY buckyball /workspace/buckyball
RUN chmod +x /workspace/buckyball/bbdev/bbdev \
    && PYTHONDONTWRITEBYTECODE=1 /workspace/buckyball/bbdev/bbdev uvm --help >/dev/null \
    && git -C /workspace/buckyball init -q \
    && git -C /workspace/buckyball config user.email "harbor@bloom.local" \
    && git -C /workspace/buckyball config user.name "Harbor Sandbox" \
    && git -C /workspace/buckyball add -A \
    && git -C /workspace/buckyball commit -q -m "buckyball sandbox baseline"

ENV PATH="/workspace/buckyball/bbdev:${PATH}"
ENV BBDEV_REMOTE=http://192.168.99.15:5300
WORKDIR /workspace/buckyball

COPY harness /opt/bloom/harness
RUN cd /opt/bloom/harness/thirdparty/deepseek-harness/native/system/packages \
    && musl-gcc -std=c11 -Os -static -s -o linux-x64/bin/landlock-run entry/src/main.c \
    && ln -s /opt/bloom/harness/dsh /usr/local/bin/dsh \
    && dsh --version

FROM rust:1.97.1-slim-bookworm

RUN sed -i 's|http://deb.debian.org|https://mirrors.tuna.tsinghua.edu.cn|g' /etc/apt/sources.list.d/debian.sources \
    && apt-get update && apt-get install -y --no-install-recommends \
      bash ca-certificates curl git python3 python3-requests ripgrep procps \
    && rm -rf /var/lib/apt/lists/*

# Exact Node.js 24 binary matching the host-built dsh native addons.
COPY bin/node /usr/local/bin/node
COPY nix-shim /usr/local/bin/nix
RUN chmod +x /usr/local/bin/node /usr/local/bin/nix

# DeepSeek Harness (dsh) runtime in its own cached layer, then thin config/plugins on top.
COPY dsh/thirdparty/deepseek-harness /opt/dsh/thirdparty/deepseek-harness
COPY dsh/dsh /opt/dsh/dsh
COPY dsh/config.yml /opt/dsh/config.yml
COPY dsh/packages /opt/dsh/packages
RUN chmod +x /opt/dsh/dsh \
    && ln -sf /opt/dsh/dsh /usr/local/bin/dsh \
    && mkdir -p /opt/dsh/.dsh/profiles/headless/node_modules/@bloom \
    && ln -sf /opt/dsh/packages/session-trace /opt/dsh/.dsh/profiles/headless/node_modules/@bloom/dsh-session-trace \
    && printf '[]\n' > /opt/dsh/.dsh/profiles/headless/cordis.yml \
    && cp /opt/dsh/config.yml /opt/dsh/.dsh/profiles/headless/cordis.patch.yml \
    && printf '%s\n' \
       '{' \
       '  "name": "dsh-profile-headless",' \
       '  "private": true,' \
       '  "dependencies": {' \
       '    "@bloom/dsh-session-trace": "link:/opt/dsh/packages/session-trace"' \
       '  },' \
       '  "dsh": {' \
       '    "profile": {' \
       '      "bundles": [' \
       '        "@deepseek-ai/dsh-base",' \
       '        "@deepseek-ai/dsh-headless",' \
       '        "@bloom/dsh-session-trace"' \
       '      ]' \
       '    }' \
       '  }' \
       '}' > /opt/dsh/.dsh/profiles/headless/package.json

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

ENV DSH_HOME=/opt/dsh/.dsh \
    BBDEV_REMOTE=http://192.168.99.15:5300

WORKDIR /workspace/buckyball

FROM rust:1.97.1-slim-bookworm

RUN sed -i 's|http://deb.debian.org|https://mirrors.tuna.tsinghua.edu.cn|g' /etc/apt/sources.list.d/debian.sources \
    && apt-get update && apt-get install -y --no-install-recommends \
      bash ca-certificates curl git python3 python3-requests ripgrep procps musl-tools xz-utils \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace
ENV HOME=/workspace NIX_QUIET=1

ADD --checksum=sha256:85d1847d06d5d56167796d3f61cd992908de84584db3e700da031a782b59ea22 https://releases.nixos.org/nix/nix-2.28.3/nix-2.28.3-x86_64-linux.tar.xz /tmp/nix.tar.xz
RUN mkdir /tmp/nix /nix /etc/nix \
    && tar -xJf /tmp/nix.tar.xz --strip-components=1 -C /tmp/nix \
    && mv /tmp/nix/store /nix/ \
    && printf '%s\n' 'experimental-features = nix-command flakes' 'sandbox = false' 'build-users-group =' > /etc/nix/nix.conf \
    && /nix/store/*-nix-2.28.3/bin/nix-store --load-db < /tmp/nix/.reginfo \
    && ln -s /nix/store/*-nix-2.28.3/bin/nix /usr/local/bin/nix \
    && rm -rf /tmp/nix /tmp/nix.tar.xz

COPY buckyball /workspace/buckyball
WORKDIR /workspace/buckyball
RUN git init -q && git add -A \
    && git -c user.name=Harbor -c user.email=harbor@localhost commit -qm baseline

# Do not cache the full repository as a flake source.
RUN mkdir -p /tmp/tools/scripts && cp flake.nix flake.lock /tmp/tools/ \
    && cp -r scripts/nix /tmp/tools/scripts/ && nix build /tmp/tools \
    && rm -rf /tmp/tools
RUN cd bbdev && nix develop "path:$PWD" -c true

# Prebuild LLVM/MLIR and buddy-mlir when present in the local Buckyball snapshot.
RUN if [ -d stack/thirdparty/buddy-mlir/llvm/llvm ]; then \
      export LDFLAGS="-Wl,-rpath,$(dirname "$(result/bin/g++ -print-file-name=libstdc++.so.6)")" && \
      nix develop ./stack -c cmake -G Ninja \
        -S stack/thirdparty/buddy-mlir/llvm/llvm \
        -B stack/thirdparty/buddy-mlir/llvm/build \
        -DLLVM_ENABLE_PROJECTS='mlir;clang' \
        -DLLVM_TARGETS_TO_BUILD='host;RISCV' \
        -DLLVM_ENABLE_ASSERTIONS=ON \
        -DCMAKE_BUILD_TYPE=RELEASE \
        -DMLIR_ENABLE_BINDINGS_PYTHON=ON \
        -DPython3_EXECUTABLE=/workspace/buckyball/result/bin/python3 \
        -DPython_EXECUTABLE=/workspace/buckyball/result/bin/python3 && \
      nix develop ./stack -c ninja -C stack/thirdparty/buddy-mlir/llvm/build -j 8 && \
      nix develop -c cmake -G Ninja \
        -S stack/thirdparty/buddy-mlir \
        -B stack/thirdparty/buddy-mlir/build \
        -DMLIR_DIR=/workspace/buckyball/stack/thirdparty/buddy-mlir/llvm/build/lib/cmake/mlir \
        -DLLVM_DIR=/workspace/buckyball/stack/thirdparty/buddy-mlir/llvm/build/lib/cmake/llvm \
        -DLLVM_ENABLE_ASSERTIONS=ON \
        -DCMAKE_BUILD_TYPE=RELEASE \
        -DBUDDY_MLIR_ENABLE_PYTHON_PACKAGES=ON \
        -DPython3_EXECUTABLE=/workspace/buckyball/result/bin/python3 \
        -DPython_EXECUTABLE=/workspace/buckyball/result/bin/python3 && \
      nix develop -c ninja -C stack/thirdparty/buddy-mlir/build -j 8 \
        buddy-opt buddy-translate buddy-llc; \
    fi

COPY node /usr/local/bin/node
RUN chmod +x /usr/local/bin/node
COPY harness /opt/bloom/harness
RUN cd /opt/bloom/harness/thirdparty/deepseek-harness/native/system/packages \
    && musl-gcc -std=c11 -Os -static -s -o linux-x64/bin/landlock-run entry/src/main.c \
    && ln -s /opt/bloom/harness/dsh /usr/local/bin/dsh \
    && dsh --version

#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
git submodule update --init -- service
uv sync --locked
./service/install.sh
./harbor/install.sh

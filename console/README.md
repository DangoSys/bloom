This directory runs DeepSeek Harness with the Bloom model and local session trace collection.

## Quick Start

1. Install the console from the repository root with Node.js 24.9+ and Corepack.

```bash
cd console
./tools/scripts/install-all.sh
```

2. Start the Web profile on a client machine that has key-based SSH access to `wanghui@192.168.97.15`.

```bash
./dsh web --no-open
```

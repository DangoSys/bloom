<p align="center">
    <img src="./docs//images/logo.png" width = "100%" height = "70%">
</p>

<div align="center" style="margin-top: -10pt;">

The best architecture intelligence will emerge here:)

</div>

## Quick Start

Bloom uses uv to manage Python packages and virtual environments. To install uv, run the command below or follow the [official installation guide](https://docs.astral.sh/uv/getting-started/installation/).

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

1. Installation

Set up the Python environment and install the training dependencies.

```bash
uv sync
```

2. Activate the Python environment

```bash
source .venv/bin/activate
```

### On Training & Service Server

```bash
cd bloom
python main.py
```

### On Inference Server

This directory serves the trained language model through an OpenAI-compatible API.

## Quick Start

1. Start the service

```bash
cd service
python main.py
```

2. Test the service from another terminal

```bash
curl -fsS http://127.0.0.1:8000/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"Qwen3-8B-GRPO","messages":[{"role":"user","content":"What is 51 times 39? Reply with only the integer."}],"chat_template_kwargs":{"enable_thinking":false},"temperature":0,"max_tokens":16}'
```

The response should contain `1989` in `choices[0].message.content`.

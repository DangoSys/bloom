# 推理服务

从仓库根目录运行。首次部署或更新推理依赖时执行 `./service/install.sh`，按 `service/uv.lock` 安装到 `service/.venv`。采集和训练共用根目录 `.venv`。先预览启动命令。

```bash
service/.venv/bin/python service/main.py --model-dir models/Qwen4-35B-A3B \
  --adapter-dir models/Qwen4-35B-A3B-SFT --dry-run
```

只部署基座时省略 `--adapter-dir`，加载多个 LoRA 时重复该选项。目录名就是 API 模型名，必须唯一。核对适配器配置中的基座目录名和权重。预览只验证参数组装。

实际启动前确认 GPU 0 至 3 和端口 8000 可用。服务监听所有网卡，检查访问范围。去掉 `--dry-run` 启动。从主机请求 `curl -fsS http://127.0.0.1:8000/v1/models`，确认目标 ID 后用该 ID 向 `/v1/chat/completions` 发送短请求并检查返回内容。

排查 Agent 请求时，在实际沙箱里验证同一模型列表和工具调用。容器内回环地址指向容器自身。Harbor 的模型参数带 `openai/` 前缀，API 请求使用模型 ID。分别定位网络、模型加载、模板与工具解析错误。

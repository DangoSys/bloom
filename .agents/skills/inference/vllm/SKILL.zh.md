# 推理服务

从仓库根目录运行。首次部署或更新推理依赖时执行 `./service/deploy/install.sh`，按 `service/deploy/uv.lock` 安装到 `service/deploy/.venv`；采集和训练共用根目录 `.venv`。Bloom 使用训练后合并的本地完整模型。将 Berth 的模型链接指向要评估的轮次，目标目录名须为 `bloom`。

```bash
git submodule update --init -- service
mkdir -p service/models
ln -sfnT ../../models/rounds/sft/bloom service/models/bloom
service/deploy/.venv/bin/python service/deploy/main.py
```

服务固定加载 `service/models/bloom` 并以 `bloom` 作为 API 模型 ID。实际启动前确认 GPU 0 至 3 和端口 8000 可用。服务监听所有网卡，检查访问范围。启动后从主机请求 `curl -fsS http://127.0.0.1:8000/v1/models`，确认 `bloom` 就绪后向 `/v1/chat/completions` 发送短请求并检查返回内容。

排查 Agent 请求时，在实际沙箱里验证同一模型列表和工具调用。容器内回环地址指向容器自身。Harbor 的模型参数带 `openai/` 前缀，API 请求使用模型 ID。分别定位网络、模型加载、模板与工具解析错误。

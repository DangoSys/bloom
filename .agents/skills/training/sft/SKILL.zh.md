# 离线监督微调

先确认指定目录里的轨迹适合模仿。离线训练对所有助手目标计算交叉熵，不会按 `scores.jsonl` 自动挑选成功样本。编码和分块问题用 `$trajectory-data` 检查。

在仓库根目录用训练环境检查实际数据。以下命令只加载 tokenizer 和编码器，不加载模型权重。

```bash
uv run python -m train.offline.main \
  --model-dir models/Qwen4-35B-A3B \
  --data-dir output/rollouts/round-01 --check-data
```

核对输出的样本数。一个长会话可能生成多个训练块。修改损失时，检查每个目标都由前一个位置的 logits 预测，掩码位置不贡献损失。当前每卡每批一条样本。

实际训练使用八张 GPU。确认设备可用且与推理服务没有冲突。将 `--check-data` 换成 `--output-dir` 和一个新目录。基座输入会新建 LoRA，适配器输入会继续训练已有权重。成功后检查适配器配置、权重和 tokenizer，并核对基座路径。用 `$vllm` 验证加载。

# 离线监督微调

先确认指定目录里的轨迹适合模仿。离线训练对所有助手目标计算交叉熵，不会按 `scores.jsonl` 自动挑选成功样本。编码和分块问题用 `$trajectory-data` 检查。

将筛选后的示范轨迹放在 `output/rollouts/selected/`，从仓库根目录启动训练。

```bash
uv run python train/offline/main.py
```

核对输出的样本数。一个长会话可能生成多个训练块。修改损失时，检查每个目标都由前一个位置的 logits 预测，掩码位置不贡献损失。当前每卡每批一条样本。

运行前停止 Berth 并确认八张 GPU 空闲。训练会自动合并 LoRA 并更新 `service/models/bloom`。重启 Berth 后用 `$vllm` 验证。

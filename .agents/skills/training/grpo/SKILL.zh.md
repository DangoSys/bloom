# 分组奖励训练

指定产生本轮轨迹的策略和同一批次的数据目录。采集与训练分开运行。训练入口不会实时请求 Harbor。需要新样本时用 `$collect-rollouts`。

```bash
uv run python -m train.online.main \
  --model-dir models/rounds/sft/bloom \
  --data-dir output/rollouts/round-01 --check-data
```

- 用 `session_id` 核对轨迹和分数一一对应。按 `group` 在同一任务的同轮采样中计算奖励均值和总体标准差。单样本组和同分组没有学习信号。检查有效组数和奖励分布。
- 标准化优势裁剪到 `[-2, 2]`。零优势样本不参与更新。用两条不同奖励的样本检查梯度方向，正优势提高已选 token 的对数概率，负优势降低它。
- 当前损失是优势加权的策略梯度。采集数据没有旧策略逐 token 对数概率。优势裁剪与 PPO 概率比裁剪不同，当前也没有参考策略 KL 项。

实际训练需要八张空闲 GPU。将 `--check-data` 换成 `--output-dir` 和新路径。输入和输出均为完整模型。训练结束后自动合并 LoRA。将 Berth 指向本轮的 `bloom` 目录，用 `$vllm` 验证后再采集。

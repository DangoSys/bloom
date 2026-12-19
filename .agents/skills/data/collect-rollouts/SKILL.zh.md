# 采集带奖励的轨迹

从仓库根目录预览选中的任务。起点从零计数，数量必须为正，范围不得越界。输出目录必须尚不存在。

```bash
uv run --no-sync python harbor/collect.py --start 0 --count 1 \
  --model Qwen4-35B-A3B-SFT --n-samples 4 --n-concurrent 4 \
  --output-dir output/rollouts/round-01 --dry-run
```

预览只让 Harbor 解析配置。实际采集前核对三处交接。

1. 用 `$vllm` 确认沙箱可访问的服务地址和模型名。用 `--base-url` 指定容器可达的 API 地址，`--model` 填裸模型名。
2. 核对沙箱快照、任务提示、`tests/ball.txt` 和远端 EDA 的目标一致。当前模板依赖 `examples/prefab/units/balls`、远端同步和 `bbdev uvm` 的 `--ball` 选择器。若上游只支持 `--ip`，停止并报告接口差异。IP 测试不能证明 Ball 功能正确。
3. 确认编译、仿真能返回所选 Ball 的真实结果。区分基础设施错误与设计自身失败，检查 `verifier` 日志验证评分依据。

去掉 `--dry-run` 才会实际执行。首次任务失败立即停止，检查 `output/harbor-jobs` 下打印出的作业目录。所有任务通过采集校验后才发布批次。核对轨迹和分数数量等于任务数乘采样数。训练时把本轮输出目录直接交给 `$grpo`。

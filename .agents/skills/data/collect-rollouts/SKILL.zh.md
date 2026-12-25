# 采集带奖励的轨迹

必须用 `--task` 指定相对仓库根目录的任务路径。批量任务可用 `--task harbor/tasks/ball/matmul`，默认只跑这一题，可用 `--count` 指定连续任务数量。

```bash
uv run python harbor/collect.py --task harbor/tasks/ball
```

1. 用 `$vllm` 确认 Berth 已加载当前 `service/models/bloom`，且沙箱可以访问该服务。
2. 核对沙箱快照、任务提示、`tests/ball.txt` 和远端 EDA 的目标一致。当前模板依赖 `examples/prefab/units/balls`、远端同步和 `bbdev uvm` 的 `--ball` 选择器。若上游只支持 `--ip`，停止并报告接口差异。IP 测试不能证明 Ball 功能正确。
3. 确认编译、仿真能返回所选 Ball 的真实结果。区分基础设施错误与设计自身失败，检查 `verifier` 日志验证评分依据。

首次任务失败立即停止，检查 `output/harbor-jobs` 下打印出的作业目录。所有任务通过采集校验后才发布批次。核对轨迹和分数数量等于任务数乘采样数。`$grpo` 自动读取本轮数据。

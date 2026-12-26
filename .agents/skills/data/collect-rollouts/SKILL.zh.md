# 采集带奖励的轨迹

使用多阶段任务目录 `--task harbor/tasks/<level>/<mode>`（串行推进 `0_stack` 到 `3_phy` 或 `3_fpga`/`4_phy`）和一个或多个 `--target` 显式指定采集目标：

```bash
uv run python harbor/collect.py --task harbor/tasks/plugin/implement --target balls/matadd
```

1. 用 `$vllm` 确认 Berth 已加载当前 `service/models/bloom`，且沙箱可以访问该服务。
2. 核对 `bloom-buckyball:local` 沙箱快照来自最新本地 Buckyball（`./harbor/install.sh ../buckyball`），并确认所选任务所需的验证工具（Verilator、UVM+VCS、DC/PTPX/ICC2）在环境中可用。
3. 确认独立 verifier 输出真实结果（`result.json` 与 `reward.txt`）。区分基础设施缺工具错误（trial error）与设计/时序失败（`0.0` 分），优化任务核对 `baseline` 与 `candidate` 的 PPA 对比。

首次任务失败立即停止，检查 `output/harbor-jobs` 下打印出的作业目录。所有任务通过采集校验后才发布批次。核对轨迹和分数数量等于所有样本实际执行的 step 总数。`$grpo` 自动读取本轮数据。

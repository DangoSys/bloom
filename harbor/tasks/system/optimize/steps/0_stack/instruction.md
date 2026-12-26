在当前 Buckyball 仓库中，优化系统级目标 `{target}`（目录 `examples/playground/system/{target}`）的 `examples/playground/system/{target}/workloads`，在保持全部负载功能正确的前提下降低 Verilator 总执行周期数（`cycles`，越低越好）。

## 任务范围
- 只允许修改 `examples/playground/system/{target}/workloads/` 目录内的文件。
- 不要修改该目录以外的任何文件；评测环境只会收集 `examples/playground/system/{target}/workloads/`，并与干净基线对比评测。
- 不要在提交目录中创建符号链接。

## 验收与评测命令
```bash
nix develop -c bbdev workload --build '--system {target}'
nix develop -c bbdev verilator --sim '--system {target} --test <workload-name> --no-wave'
```
评测器会先在干净基线上运行全部负载并记录总 `cycles`，再应用你提交的 `workloads/` 重新构建并在同一 Verilator 仿真器上运行全部负载（不重编 RTL）。

## 评分说明
- 构建失败、任意负载仿真失败、删减负载数量或未输出有效周期数均计 `0.0` 分。
- 通过全部功能验证后，评测器将对比干净基线与提交版本的总 `cycles`（越低越好；与基线持平约为 `0.5`）。
- 不要删减测试用例或绕过正确性校验；自主完成分析、优化与验证，不要停下来提问。

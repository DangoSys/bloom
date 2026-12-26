在当前 Buckyball 仓库中，为系统级目标 `{target}`（目录 `examples/playground/system/{target}`）实现 RTL 架构与顶层集成层，包括 `examples/playground/system/{target}/arch/` 。

## 任务范围
- 只允许在 `examples/playground/system/{target}/arch/` 目录内以及 `examples/playground/system/{target}/sims/DigitalTop.scala` 文件中新增或修改内容，两者均须存在。
- 不要修改该范围以外的任何文件（包括 `sims/configs/`、`workloads/` 等）；评测环境只会收集 `arch/`  并在干净基线中独立验证。
- 不要在提交目录中创建符号链接。

## 验收命令（必须全部通过）
```bash
nix develop -c bbdev workload --build '--system {target}'
nix develop -c bbdev verilator --verilog '--system {target}'
nix develop -c bbdev verilator --build '--system {target}'
nix develop -c bbdev verilator --sim '--system {target} --test <workload-name> --no-wave'
```
评测器将重新生成 Verilog、编译 Verilator 仿真器，并运行 `examples/playground/build/system/{target}/workloads/` 下的全部基线负载。

## 要求
- 参考 `examples/playground/system/{target}` 现有仿真配置、负载及仓库中其它系统的 RTL 实现约定，自主完成实现与验证，不要停下来提问或等待确认。
- 直接在当前会话完成，不要执行 git 历史回退或尝试恢复被删除文件。

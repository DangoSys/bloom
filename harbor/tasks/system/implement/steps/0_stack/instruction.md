在当前 Buckyball 仓库中，为系统级目标 `{target}`（目录 `examples/playground/system/{target}`）实现软件栈与测试负载层 `examples/playground/system/{target}/workloads`。

## 任务范围
- 只允许在 `examples/playground/system/{target}/workloads/` 目录内新增或修改文件。
- 不要修改该目录以外的任何文件；评测环境只会收集 `examples/playground/system/{target}/workloads/` 并在干净基线中独立验证。
- 不要在提交目录中创建符号链接。

## 验收命令（必须全部通过）
```bash
nix develop -c bbdev workload --build '--system {target}'
nix develop -c bbdev verilator --sim '--system {target} --test <workload-name> --no-wave'
```
评测器会自动发现 `examples/playground/build/system/{target}/workloads/` 下构建出的全部可执行 ELF 负载，并在 Verilator 中逐个运行验证（不重编 RTL）。

## 要求
- 参考 `examples/playground/system/{target}` 的架构/仿真配置及仓库中其它系统的 `workloads` 约定，自主完成实现与验证，不要停下来提问或等待确认。
- 直接在当前会话完成，不要执行 git 历史回退或尝试恢复被删除文件。

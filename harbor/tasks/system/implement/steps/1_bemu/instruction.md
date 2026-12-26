在当前 Buckyball 仓库中，为系统级目标 `{target}`（目录 `examples/playground/system/{target}`）实现 Bebop 行为级仿真模型 `examples/playground/system/{target}/emu`。

## 任务范围
- 只允许在 `examples/playground/system/{target}/emu/` 目录内新增或修改文件。
- 不要修改该目录以外的任何文件；评测环境只会收集 `examples/playground/system/{target}/emu/`（自动忽略 `target/` 构建产物）并在干净基线中独立编译验证。
- 不要在提交目录中创建符号链接。

## 验收命令（全部通过 bbdev 执行，必须全部通过）
```bash
nix develop -c bbdev workload --build '--system {target}'
nix develop -c bbdev bebop-verilator --verilog '--system {target}'
nix develop -c bbdev bebop-verilator --build '--system {target} --diff'
nix develop -c bbdev bebop-verilator --sim '--system {target} --test <workload> --diff --no-wave'
```

## 要求
- 参考 `examples/playground/system/{target}` 的架构配置、`workloads` 以及 `bebop/` 中的接口约定，自主完成实现与验证，不要停下来提问或等待确认。
- 直接在当前会话完成，不要执行 git 历史回退或尝试恢复被删除文件。

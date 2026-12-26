在当前 Buckyball 仓库中，为整芯片设计 `{target}`（目录 `examples/designs/{target}`）实现顶层 RTL 架构 `examples/designs/{target}/top/arch`，并通过 Verilator 与 VCS 双仿真回归验证。

## 任务范围
- 只允许在 `examples/designs/{target}/top/arch/` 目录内新增或修改文件。
- 不要修改该目录以外的任何文件；评测环境只会收集 `examples/designs/{target}/top/arch/` 并在干净基线中独立验证。
- 不要在提交目录中创建符号链接。

## 验收命令（必须全部通过）
```bash
nix develop -c bbdev bebop-verilator --verilog '--design {target}'
nix develop -c bbdev bebop-verilator --build '--design {target}'
nix develop -c bbdev bebop-verilator --batch '--design {target} --test bare-tests'
nix develop -c bbdev vcs --verilog '--design {target}'
nix develop -c bbdev vcs --build '--design {target}'
nix develop -c bbdev bebop-vcs --batch '--design {target} --test bare-tests'
```

## 要求
- 参考 `examples/designs/{target}` 下的配置、组件、仿真和 workload 定义，自主完成顶层 RTL 实现与双仿真验证，不要停下来提问或等待确认。
- 直接在当前会话完成，不要执行 git 历史回退或尝试恢复被删除文件。

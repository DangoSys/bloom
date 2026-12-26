在当前 Buckyball 仓库中，优化 system `{target}` 的 BEMU 参考模型仿真速度（目录 `examples/playground/system/{target}/emu/`）。

仓库中已保留可运行的基线 BEMU 实现。请先通过 `bbdev` 跑通基线 diff 仿真获取耗时，再在保持全部 workload 结果与周期统计**完全一致**的前提下优化仿真实现。

验收命令（全部通过 `bbdev` 执行）：
- `nix develop -c bbdev workload --build '--system {target}'`
- `nix develop -c bbdev bebop-verilator --verilog '--system {target}'`
- `nix develop -c bbdev bebop-verilator --build '--system {target} --diff'`
- `nix develop -c bbdev bebop-verilator --sim '--system {target} --test <workload> --diff --no-wave'`

要求：
- 严格只修改 `examples/playground/system/{target}/emu/`；独立验证器只提取该目录（排除 `target/`）放回干净基线对比仿真耗时。
- 严禁改变功能输出或周期统计；任何 workload 失败或周期偏离基线均计 `0.0` 分。
- 禁止修改 `arch/`、`sims/`、`workloads/` 或其他文件，不要创建符号链接，不要执行 git 恢复操作。
- 不要开 subagent，直接在当前会话完成。

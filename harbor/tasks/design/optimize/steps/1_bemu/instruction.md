在当前 Buckyball 仓库中，优化 design `{target}` 的 BEMU 仿真性能（目录 `examples/designs/{target}/emu/`）。

仓库中已保留可运行的基线 BEMU 实现。请先运行基线 difftest 回归观测运行耗时，再在保持整机 difftest 功能与建模周期**完全不变**的前提下优化 Rust BEMU 实现速度。

验收命令：
- `nix develop -c bbdev bebop-verilator --build '--design {target} --diff'`
- `nix develop -c bbdev bebop-verilator --batch '--design {target} --test bare-tests --diff'`

要求：
- 严格只修改 `examples/designs/{target}/emu/`；独立验证器只提取该目录（排除 `target/`）放回干净基线对比回归运行耗时。
- 严禁绕过 difftest 或改变建模周期；回归失败或周期偏离基线均计 `0.0` 分。
- 禁止修改 `top/`、`workloads/` 或其他文件，不要创建符号链接，不要执行 git 恢复操作。
- 不要开 subagent，直接在当前会话完成。

在当前 Buckyball 仓库中，优化插件 `{target}` 的 BEMU 参考模型仿真性能（目录 `examples/playground/unit/{target}/emu/`）。

仓库中已保留可运行的基线 BEMU 实现。请先运行基线测试与验证以观测运行耗时，再在保持功能结果与理想建模周期**完全不变**的前提下优化 Rust 仿真实现（如减少内存拷贝、数据结构与热点计算优化）。

验收命令：
- `nix develop -c bbdev uvm --build '--unit {target}'`
- `nix develop -c bbdev uvm --run '--unit {target}'`

要求：
- 严格只修改 `examples/playground/unit/{target}/emu/`；独立验证器只提取该目录（排除 `target/`）放回干净基线对比运行耗时。
- 严禁改变建模周期或拟合/跳过计算；功能测试失败或建模周期偏离基线均计 `0.0` 分。
- 禁止修改 `arch/`、`verify/`、`configs/` 或其他文件，不要创建符号链接，不要执行 git 恢复操作。
- 不要开 subagent，直接在当前会话完成。

在当前 Buckyball 仓库中，优化系统目标 `{target}`（目录 `examples/playground/system/{target}`）的物理实现与综合流程脚本 `examples/playground/system/{target}/sims/tapeout`，在满足全部时序、DRV、SDF 仿真与物理验证约束的前提下，降低面积与动态功耗。

## 任务范围与保护约束
- 只允许修改 `examples/playground/system/{target}/sims/tapeout/` 目录内的非受保护流程脚本。
- 禁止修改或删除受保护基线文件：`config.toml`、`*.sdc`、`ip/`、`flow/6_sdf_sim/`、`flow/7_physical_verification/`、`flow/*/outputs`、`flow/*/technology.tcl`。
- 不要修改 `examples/playground/system/{target}/sims/tapeout/` 以外的任何文件，也不要创建符号链接。

## 验收命令
```bash
nix develop -c bbdev dc --netlist '--system {target}'
nix develop -c bbdev dc --area '--system {target}'
nix develop -c bbdev dc --power '--system {target}'
```
以及 `examples/playground/system/{target}/sims/tapeout/flow/` 下已配置的全部 tapeout 阶段。

- 自主完成分析、优化与验证，不要停下来提问或等待确认。

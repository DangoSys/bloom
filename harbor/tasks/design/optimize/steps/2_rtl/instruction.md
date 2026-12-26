在当前 Buckyball 仓库中，优化整芯片设计 `{target}`（目录 `examples/designs/{target}`）的顶层 RTL 架构 `examples/designs/{target}/top/arch`，在保持 Verilator、VCS 全部功能回归以及综合时序/约束全部满足的前提下，优化性能周期（`cycles`，越低越好）和 PPA（当存在 `examples/designs/{target}/top/tapeout/config.toml` 时，同步优化 `area_um2` 与 `dynamic_power_w`，均越低越好）。

## 任务范围
- 只允许修改 `examples/designs/{target}/top/arch/` 目录内的文件。
- 不要修改该目录以外的任何文件；评测环境只会收集 `examples/designs/{target}/top/arch/`，并与干净基线对比评测。
- 不要在提交目录中创建符号链接。

## 验收与评测命令
```bash
nix develop -c bbdev bebop-verilator --verilog '--design {target}'
nix develop -c bbdev bebop-verilator --build '--design {target}'
nix develop -c bbdev bebop-verilator --batch '--design {target} --test bare-tests'
nix develop -c bbdev vcs --verilog '--design {target}'
nix develop -c bbdev vcs --build '--design {target}'
nix develop -c bbdev bebop-vcs --batch '--design {target} --test bare-tests'
```
若存在 `examples/designs/{target}/top/tapeout/config.toml`，评测还将执行综合面积、时序与动态功耗检查：
```bash
nix develop -c bbdev dc --netlist '--design {target}'
nix develop -c bbdev dc --area '--design {target}'
nix develop -c bbdev dc --power '--design {target}'
```

## 评分说明
- 任意仿真回归、时序违例（`setup_wns_ns < 0`）或 DRV 违例均计 `0.0` 分。
- 通过全部门控检查后，评测器将综合对比干净基线与提交版本的 `cycles`、`area_um2`、`dynamic_power_w`（均越低越好；与基线持平约为 `0.5`）。
- 自主完成分析、优化与验证，不要停下来提问或等待确认。

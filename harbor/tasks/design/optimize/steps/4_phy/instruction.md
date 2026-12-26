在当前 Buckyball 仓库中，优化整芯片设计 `{target}`（目录 `examples/designs/{target}`）的物理实现与综合脚本 `examples/designs/{target}/top/tapeout`，在满足全部时序、DRV、SDF 仿真与物理验证约束的前提下，降低面积（`area_um2`）与动态功耗（`dynamic_power_w`）（均越低越好）。

## 任务范围与保护约束
- 只允许修改 `examples/designs/{target}/top/tapeout/` 目录内的非受保护流程脚本。
- 禁止修改或删除以下受保护基线文件（任何改动都会直接导致验证失败）：
  - `config.toml` 及所有 `.sdc` 约束文件
  - `ip/` 目录下的文件
  - `flow/6_sdf_sim/` 与 `flow/7_physical_verification/` 目录下的文件
  - `flow/*/outputs` 与 `flow/*/technology.tcl`
- 不要修改 `examples/designs/{target}/top/tapeout/` 以外的任何文件，也不要创建符号链接。

## 验收与评测命令
```bash
nix develop -c bbdev dc --netlist '--design {target}'
nix develop -c bbdev dc --area '--design {target}'
nix develop -c bbdev dc --power '--design {target}'
```
以及 `examples/designs/{target}/top/tapeout/flow/` 下存在的全部阶段（`1_floorplan` 至 `7_physical_verification`，不含 `macro-deliver`）。

## 评分说明
- 任意综合、时序（`setup_wns_ns < 0`）、DRV、流片阶段或受保护文件校验失败均计 `0.0` 分。
- 通过全部门控检查后，评测器将对比干净基线与提交版本的 `area_um2` 与 `dynamic_power_w`（均越低越好；与基线持平约为 `0.5`）。
- 自主完成分析、优化与验证，不要停下来提问或等待确认。

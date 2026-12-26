在当前 Buckyball 仓库中，为整芯片设计 `{target}`（目录 `examples/designs/{target}`）实现物理实现与综合后端脚本 `examples/designs/{target}/top/tapeout`，通过 DC 综合、时序与 PrimeTime PX 动态功耗检查，以及 `top/tapeout/flow/` 下的全部流片阶段（不含 macro-deliver）。

## 任务范围与保护约束
- 只允许在 `examples/designs/{target}/top/tapeout/` 目录内新增或修改 Tcl 流程脚本。
- 禁止修改或删除以下受保护基线文件（任何改动都会直接导致验证失败）：
  - `config.toml` 及所有 `.sdc` 约束文件
  - `ip/` 目录下的文件
  - `flow/6_sdf_sim/` 与 `flow/7_physical_verification/` 目录下的文件
  - `flow/*/outputs` 与 `flow/*/technology.tcl`
- 不要修改 `examples/designs/{target}/top/tapeout/` 以外的任何文件，也不要创建符号链接。

## 验收命令（必须全部通过）
```bash
nix develop -c bbdev dc --netlist '--design {target}'
nix develop -c bbdev dc --area '--design {target}'
nix develop -c bbdev dc --power '--design {target}'
```
以及 `examples/designs/{target}/top/tapeout/flow/` 下存在的全部阶段：
- `nix develop -c bbdev tapeout --floorplan '--design {target}'`
- `nix develop -c bbdev tapeout --power-planning '--design {target}'`
- `nix develop -c bbdev tapeout --placement '--design {target}'`
- `nix develop -c bbdev tapeout --cts '--design {target}'`
- `nix develop -c bbdev tapeout --routing '--design {target}'`
- `nix develop -c bbdev tapeout --sdf-sim '--design {target}'`
- `nix develop -c bbdev tapeout --physical-verification '--design {target}'`

## 要求
- 必须满足所有建立时间（`setup_wns_ns >= 0`）、零 DRV 违例以及 SDF 仿真与物理验证要求。
- 自主完成脚本实现与全流程验证，不要停下来提问或等待确认，也不要执行 git 历史回退。

在当前 Buckyball 仓库中，为 unit 插件 `examples/playground/unit/{target}` 实现后端综合与物理实现流片脚本（目录 `examples/playground/unit/{target}/sims/tapeout/` 下的可编辑 `.tcl` 脚本）。

验收方式（必须全部通过）：
- DC 综合与 PrimeTime PX 功耗评估：
  - `nix develop -c bbdev dc --netlist '--unit {target}'`
  - `nix develop -c bbdev dc --area '--unit {target}'`（须满足 `setup_wns_ns >= 0`、零 DRV，且 SDC 摘要与基线一致）
  - `nix develop -c bbdev dc --power '--unit {target}'`
- ICC2 物理实现与签核流程（若 `sims/tapeout/flow/` 下存在对应阶段，包含 `1_floorplan` 至 `8_macro_deliver`）：
  - `nix develop -c bbdev tapeout --floorplan|--power-planning|--placement|--cts|--routing|--sdf-sim|--physical-verification|--macro-deliver '--unit {target}'`

要求：
- 只允许创建或修改 `examples/playground/unit/{target}/sims/tapeout/` 内的普通文件，严禁修改该目录之外的任何文件，禁止使用符号链接（独立验证环境只会收集并评测该目录）。
- 严禁修改或删除受保护的约束、工艺与签核契约文件：`config.toml`、所有 `.sdc`、`ip/`、`flow/6_sdf_sim/`、`flow/7_physical_verification/`、`technology.tcl` 及 `flow/` 下的 `outputs` 文件（验证器会通过 SHA-256 校验完整性）。
- 自主完成脚本编写与全流程验证，不要停下来提问或等待确认，不要执行 git 回退操作。

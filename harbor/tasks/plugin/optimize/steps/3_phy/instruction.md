在当前 Buckyball 仓库中，优化 unit 插件 `examples/playground/unit/{target}` 的综合与物理实现脚本（目录 `examples/playground/unit/{target}/sims/tapeout/`），在全部时序、DRV 与流片签核门禁通过的前提下降低面积（`area_um2`）与动态功耗（`dynamic_power_w`）。

验收与评测方式：
- DC 综合与 PrimeTime PX 功耗评估（`bbdev dc --netlist/--area/--power '--unit {target}'`，要求 `setup_wns_ns >= 0`、零 DRV，并评估 `area_um2` 与 `dynamic_power_w`，两者均越低越好）；
- ICC2 物理实现与签核流程（`bbdev tapeout` 对应阶段，包含 `1_floorplan` 至 `8_macro_deliver`）；
- 独立验证环境会先测量干净基线的 PPA 指标，再合入你提交的 `sims/tapeout/` 目录并复测对比得分。

要求：
- 只允许修改 `examples/playground/unit/{target}/sims/tapeout/` 内的普通文件，严禁修改该目录之外的任何文件，禁止使用符号链接（独立验证环境只会收集并评测该目录）。
- 严禁修改或删除受保护的约束、工艺与签核契约文件：`config.toml`、所有 `.sdc`、`ip/`、`flow/6_sdf_sim/`、`flow/7_physical_verification/`、`technology.tcl` 及 `flow/` 下的 `outputs` 文件（验证器会通过 SHA-256 校验完整性）。
- 自主完成分析、调优与全流程验证，不要停下来提问或等待确认，不要执行 git 回退操作。

在当前 Buckyball 仓库中，优化 unit 插件 `examples/playground/unit/{target}` 的 RTL 硬件实现（目录 `examples/playground/unit/{target}/arch/`），在保证功能、断言以及综合时序/设计规则约束全部通过的前提下提升性能与 PPA。

验收与评测方式：
- UVM 功能与性能验证：`nix develop -c bbdev uvm --run '--unit {target}'`（所有功能与断言用例必须通过，记录 `rtl_cycles` 越低越好及 UVM 指标）；
- 若存在 `examples/playground/unit/{target}/sims/tapeout/config.toml`，独立验证环境还会执行 DC 综合与 PrimeTime PX 功耗评估（`bbdev dc --netlist/--area/--power '--unit {target}'`），要求满足时序（`setup_wns_ns >= 0`）与零 DRV，并同时优化 `area_um2` 与 `dynamic_power_w`（越低越好）。
- 独立验证环境会先测量干净基线指标，再合入你提交的 `arch/` 目录并复测对比得分。

要求：
- 只允许修改 `examples/playground/unit/{target}/arch/` 内的普通文件，严禁修改该目录之外的任何文件，禁止使用符号链接（独立验证环境只会收集并评测该目录）。
- 保持对外接口和协议兼容，自主完成分析、优化与验证，不要停下来提问或等待确认，不要执行 git 回退操作。

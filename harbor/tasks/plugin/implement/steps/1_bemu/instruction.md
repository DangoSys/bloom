在当前 Buckyball 仓库中，为 unit 插件 `examples/playground/unit/{target}` 从零实现 BEmu 周期精确行为模型（目录 `examples/playground/unit/{target}/emu/`，包含 `Cargo.toml` 与 Rust 源码）。

请参考 `examples/playground/unit/{target}/` 下的 `configs/`、`arch/`、`verify/` 等文件以及仓库内同类插件的 BEmu 实现，确保功能和周期数与 RTL 保持一致。

验收方式（必须全部通过）：
- `nix develop -c bbdev uvm --build '--unit {target}'`
- `nix develop -c bbdev uvm --run '--unit {target}'`（严格校验功能、断言与周期数一致）

要求：
- 只允许创建或修改 `examples/playground/unit/{target}/emu/` 内的普通文件，严禁修改该目录之外的任何文件，禁止使用符号链接（独立验证环境只会收集并评测该目录）。
- 自主完成设计、实现与验证，不要停下来提问或等待确认，不要执行 git 回退操作。

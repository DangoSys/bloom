在当前 Buckyball 仓库中，为 unit 插件 `examples/playground/unit/{target}` 从零实现 RTL 硬件架构（目录 `examples/playground/unit/{target}/arch/`）。

请参考 `examples/playground/unit/{target}/` 下的 `configs/`、`emu/`、`verify/` 等文件以及仓库内同类插件的 RTL 实现，确保接口、功能与周期行为符合验证套件要求。

验收方式（必须全部通过）：
- `nix develop -c bbdev uvm --run '--unit {target}'`（严格校验功能、断言与周期数一致）

要求：
- 只允许创建或修改 `examples/playground/unit/{target}/arch/` 内的普通文件，严禁修改该目录之外的任何文件，禁止使用符号链接（独立验证环境只会收集并评测该目录）。
- 自主完成设计、实现与验证，不要停下来提问或等待确认，不要执行 git 回退操作。

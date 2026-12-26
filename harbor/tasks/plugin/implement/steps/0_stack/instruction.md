在当前 Buckyball 仓库中，为 unit 插件 `examples/playground/unit/{target}` 从零实现软件栈插件（目录 `examples/playground/unit/{target}/stack/`）。

请先阅读 `examples/playground/unit/{target}/` 下的已有配置、硬件/行为模型、测试与仓库中同类 unit 插件的软件栈约定，确定该插件所属软件栈层级（`compiler`、`runtime` 或 `os`）：
- `compiler` 层：在 `examples/playground/unit/{target}/stack/CMakeLists.txt` 提供入口；
- `runtime` 层：在 `examples/playground/unit/{target}/stack/runtime/CMakeLists.txt` 提供入口；
- `os` 层：在 `examples/playground/unit/{target}/stack/os/CMakeLists.txt` 提供入口。

验收方式（对应层级须构建通过）：
- `nix develop -c bbdev <compiler|runtime|os> --build '--unit {target}'`

要求：
- 只允许创建或修改 `examples/playground/unit/{target}/stack/` 内的普通文件，严禁修改该目录之外的任何文件，禁止使用符号链接（独立验证环境只会收集并评测该目录）。
- 自主完成设计、实现与构建验证，不要停下来提问或等待确认，不要执行 git 回退操作。

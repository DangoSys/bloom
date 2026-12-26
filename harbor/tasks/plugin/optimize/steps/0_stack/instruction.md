在当前 Buckyball 仓库中，优化 unit 插件 `examples/playground/unit/{target}` 的软件栈实现（目录 `examples/playground/unit/{target}/stack/`），在保持构建与功能完全正确的前提下降低执行周期数（`cycles` 越低越好）。

验收与评测方式（对应软件栈层级 `compiler`、`runtime` 或 `os`）：
- `nix develop -c bbdev <compiler|runtime|os> --build '--unit {target}'`
- 独立验证环境会先测量干净基线的性能指标，再合入你提交的 `stack/` 目录并复测对比得分。

要求：
- 只允许修改 `examples/playground/unit/{target}/stack/` 内的普通文件，严禁修改该目录之外的任何文件，禁止使用符号链接（独立验证环境只会收集并评测该目录）。
- 保持原有软件栈层级与接口兼容，不可删除或伪造性能统计输出。
- 自主完成分析、优化与验证，不要停下来提问或等待确认，不要执行 git 回退操作。

在当前 Buckyball 仓库中，在固定 `examples/`（包含所有插件与 `examples/playground/integration/{target}` 测试和约束）的前提下，优化抽象 `{target}` 的核心软件栈实现（允许修改目录：`stack/`）。

## 任务要求
- 仅允许修改 `stack/` 内的核心源码；**严禁修改 `examples/`、`bbdev/`、`verify/`、`bb-tests/` 及仓库根配置**（评测器只提取 `stack/` 相对基线的 git diff 补丁并合入干净基线验收）。
- 保证抽象自身语义验证与固定插件集成验证全部通过，并优化集成 `performance`：
  - `nix develop -c bbdev <compiler|runtime|os> --build '--abstract {target}'`
  - `nix develop -c bbdev <compiler|runtime|os> --build '--integration {target}'`
- 禁止创建符号链接，不要执行破坏基线的 git 历史操作，自主完成分析、优化与验证。

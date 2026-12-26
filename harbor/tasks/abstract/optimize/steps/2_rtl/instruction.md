在当前 Buckyball 仓库中，在固定 `examples/`（所有插件与 `examples/playground/integration/{target}` 用例）的前提下，优化抽象 `{target}` 的核心硬件 RTL 框架实现（本阶段允许修改目录：`stack/`、`bebop/`、`arch/`）。

## 任务要求
- 仅允许修改 `stack/`、`bebop/`、`arch/` 内的核心源码；**严禁修改 `examples/`、`bbdev/`、`verify/`、`bb-tests/`**（评测器只提取白名单目录相对基线的 git diff 补丁）。
- 在保证 UVM 功能与断言测试全部通过的前提下，相对于基线优化抽象 `{target}` 自身定义的 `performance` 指标：
  - `nix develop -c bbdev uvm --run '--integration {target}'`
- 禁止创建符号链接，自主完成优化与验证。

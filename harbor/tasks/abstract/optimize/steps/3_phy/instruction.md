在当前 Buckyball 仓库中，在固定 `examples/`（包括 `examples/playground/integration/{target}/sims/tapeout` 的约束与签核脚本）的前提下，优化抽象 `{target}` 的核心物理实现与硬件框架（本阶段允许修改目录：`stack/`、`bebop/`、`arch/`、`physical/`）。

## 任务要求
- 仅允许修改 `stack/`、`bebop/`、`arch/`、`physical/` 内的核心源码；**严禁修改 `examples/`、`bbdev/`、`verify/`、`bb-tests/`**（评测器只提取白名单目录相对基线的 git diff 补丁）。
- 在保证 `examples/playground/integration/{target}/sims/tapeout/flow/` 下已配置的全部 tapeout 阶段签核通过的前提下，优化面积与功耗：
  - `nix develop -c bbdev tapeout --<stage> '--integration {target}'`
- 禁止创建符号链接，自主完成优化与验证。

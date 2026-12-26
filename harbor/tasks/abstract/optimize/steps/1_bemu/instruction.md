在当前 Buckyball 仓库中，在固定 `examples/` 的前提下，基于上一阶段继续优化抽象 `{target}` 的 BEMU 参考模型仿真速度（本阶段允许修改目录：`stack/`、`bebop/`）。

## 任务要求
- 仅允许修改 `stack/` 与 `bebop/` 内的核心源码；**严禁修改 `examples/`、`bbdev/`、`verify/`、`bb-tests/`**（评测器只提取白名单目录相对基线的 git diff 补丁）。
- 在保持功能结果、建模周期与抽象指标完全不变的前提下缩短仿真耗时：
  - `nix develop -c bbdev uvm --build '--integration {target}'`
  - `nix develop -c bbdev uvm --run '--integration {target}'`
- 禁止创建符号链接，自主完成优化与验证。

在当前 buckyball 仓库里实现一个独立的 `vec_add_i16` Ball（目录 `examples/prefab/units/balls/vec_add_i16/`），包含 `README.md`、`configs`、`arch`、`sims`、`emu`、`stack`、`workloads` 和 `verify`（UVM + casegen）。

任务说明：16 路并行有符号 INT16 向量加法 Ball（`out[i] = clamp_i16(a[i] + b[i])` 或 wrap-around INT16，按行读两个 bank，结果写回目标 bank）。

验收命令（必须全部通过）：
  - `nix develop -c bbdev uvm --build '--ball vec_add_i16'`
  - `nix develop -c bbdev uvm --run '--ball vec_add_i16'`

要求：
- 自主敲定命令编码与数据布局并直接完成实现与验证，不要停下来提问或等待确认。
- 只需要跑通基础功能验证即可，不需要做覆盖率（coverage）收集/收敛或 PPA 综合。
- 只做 Ball 级别，不要修改 `examples/prefab/units/balls/vec_add_i16/` 以外的任何文件（不要动 `toy` 或其他目录），也不要执行 git 回退操作。
- 不要开 subagent，直接在当前会话完成。

在当前 Buckyball 仓库中，优化整芯片设计 `{target}`（目录 `examples/designs/{target}`）的 `examples/designs/{target}/workloads`，在保持全部回归测试功能正确的前提下降低执行周期数（`cycles`，越低越好）。

## 任务范围
- 只允许修改 `examples/designs/{target}/workloads/` 目录内的文件。
- 不要修改该目录以外的任何文件；评测环境只会收集 `examples/designs/{target}/workloads/`，并与干净基线对比评测。
- 不要在提交目录中创建符号链接。

## 验收与评测命令
```bash
nix develop -c bbdev compiler --build '--design {target}'
nix develop -c bbdev workload --build '--design {target}'
nix develop -c bbdev bebop-verilator --batch '--design {target} --test bare-tests'
```

## 评分说明
- 编译、构建或任意 `bare-tests` 回归失败均计 `0.0` 分。
- 通过全部功能验证后，评测器将对比干净基线与提交版本的执行 `cycles`（越低越好；与基线持平约为 `0.5`）。
- 不要删减测试用例或绕过正确性校验；自主完成分析、优化与验证，不要停下来提问。

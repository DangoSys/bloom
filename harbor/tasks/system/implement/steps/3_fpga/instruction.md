在当前 Buckyball 仓库中，为系统目标 `{target}`（目录 `examples/playground/system/{target}`）实现可在 FPGA 上运行的原型硬件实现 `examples/playground/system/{target}/arch`，并通过 `bebop-p2e` 完成比特流构建与上板 workload 验收。

## 任务范围
- 只允许在 `examples/playground/system/{target}/arch/` 目录内新增或修改文件。
- 不要修改该目录以外的任何文件，也不要创建符号链接。

## 验收命令（全部通过 bbdev 执行）
```bash
nix develop -c bbdev workload --build '--system {target}'
nix develop -c bbdev bebop-p2e --verilog '--system {target}'
nix develop -c bbdev bebop-p2e --buildbitstream '--system {target}'
nix develop -c bbdev bebop-p2e --runworkload '--system {target} --test <workload> --bitstream <bitstream> --fpga-location <loc>'
```

- 自主完成实现与验证，不要停下来提问或等待确认，不要执行 git 历史回退。

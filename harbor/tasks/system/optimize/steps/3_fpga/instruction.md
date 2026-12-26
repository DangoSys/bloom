在当前 Buckyball 仓库中，优化系统目标 `{target}`（目录 `examples/playground/system/{target}`）的 FPGA 原型硬件实现 `examples/playground/system/{target}/arch`，在保证全部 workload 上板功能正确的前提下降低 FPGA 运行周期数。

## 任务范围
- 只允许修改 `examples/playground/system/{target}/arch/` 目录内的文件。
- 不要修改该目录以外的任何文件，也不要创建符号链接。

## 验收命令（全部通过 bbdev 执行）
```bash
nix develop -c bbdev workload --build '--system {target}'
nix develop -c bbdev bebop-p2e --verilog '--system {target}'
nix develop -c bbdev bebop-p2e --buildbitstream '--system {target}'
nix develop -c bbdev bebop-p2e --runworkload '--system {target} --test <workload> --bitstream <bitstream> --fpga-location <loc>'
```

- 自主完成分析、优化与验证，不要停下来提问或等待确认。

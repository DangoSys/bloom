在当前 Buckyball 仓库中，优化整芯片设计 `{target}`（目录 `examples/designs/{target}`）的 FPGA 原型硬件实现 `examples/designs/{target}/top/arch`，在保证上板 `bare-tests` 回归全部通过的前提下降低 FPGA 运行周期数。

## 任务范围
- 只允许修改 `examples/designs/{target}/top/arch/` 目录内的文件。
- 不要修改该目录以外的任何文件，也不要创建符号链接。

## 验收命令（全部通过 bbdev 执行）
```bash
nix develop -c bbdev bebop-p2e --verilog '--design {target}'
nix develop -c bbdev bebop-p2e --buildbitstream '--design {target}'
nix develop -c bbdev bebop-p2e --batch '--design {target} --bitstream <bitstream> --test bare-tests --fpga-location <loc>'
```

- 自主完成分析、优化与验证，不要停下来提问或等待确认。

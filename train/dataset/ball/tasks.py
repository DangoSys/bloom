"""Ball-level task definitions, Chinese prompt, and bbdev verification."""

import shlex
import shutil
import subprocess


def verify_commands(name):
    return [
        ["nix", "develop", "-c", "bbdev", "uvm", "--build", f"--ball {name}"],
        ["nix", "develop", "-c", "bbdev", "uvm", "--run", f"--ball {name}"],
    ]


def render_prompt(name, spec):
    cmds = "\n".join(f"  - `{shlex.join(c)}`" for c in verify_commands(name))
    return (
        f"在当前 buckyball 仓库里实现一个独立的 `{name}` Ball（目录 `examples/prefab/units/balls/{name}/`），"
        "包含 `README.md`、`configs`、`arch`、`sims`、`emu`、`stack`、`workloads` 和 `verify`（UVM + casegen）。\n\n"
        f"任务说明：{spec}\n\n"
        f"验收命令（必须全部通过）：\n{cmds}\n\n"
        "要求：\n"
        "- 自主敲定命令编码与数据布局并直接完成实现与验证，不要停下来提问或等待确认。\n"
        "- 只需要跑通基础功能验证即可，不需要做覆盖率（coverage）收集/收敛或 PPA 综合。\n"
        f"- 只做 Ball 级别，不要修改 `examples/prefab/units/balls/{name}/` 以外的任何文件（不要动 `toy` 或其他目录），也不要执行 git 回退操作。\n"
        "- 不要开 subagent，直接在当前会话完成。\n"
    )


def score(repo, name, env):
    ball_dir = repo / "examples/prefab/units/balls" / name
    required = (
        "README.md",
        "configs",
        "arch",
        "sims",
        "emu",
        "stack",
        "workloads",
        "verify",
    )
    has_dirs = all((ball_dir / p).exists() for p in required)
    build_ok = run_ok = False
    if has_dirs:
        cmds = verify_commands(name)
        try:
            build_ok = (
                subprocess.run(
                    cmds[0],
                    cwd=repo,
                    env=env,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.STDOUT,
                    timeout=600,
                ).returncode
                == 0
            )
            if build_ok:
                run_ok = (
                    subprocess.run(
                        cmds[1],
                        cwd=repo,
                        env=env,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.STDOUT,
                        timeout=600,
                    ).returncode
                    == 0
                )
        except subprocess.TimeoutExpired:
            pass
    out_dir = ball_dir / "output"
    has_pb = any(out_dir.glob("sims/**/design.pb"))
    has_sv = any(out_dir.glob("sims/**/BallDomain/*.sv"))
    has_so = any(out_dir.glob("casegen/**/lib*_casegen.so"))
    stages = {
        "dirs": has_dirs,
        "design_pb": has_pb,
        "rtl_sv": has_sv,
        "casegen_so": has_so,
        "uvm_build": build_ok,
        "uvm_run": run_ok,
    }
    reward = (
        0.05 * has_dirs
        + 0.15 * has_pb
        + 0.25 * has_sv
        + 0.15 * has_so
        + 0.15 * build_ok
        + 0.25 * run_ok
    )
    return round(reward, 4), stages


def verify(repo, name, env):
    return score(repo, name, env)[0] >= 0.999


def cleanup(repo, name):
    shutil.rmtree(repo / "examples/prefab/units/balls" / name, ignore_errors=True)


TASKS = [
    (
        "matmul",
        "有符号 INT8xINT8 -> INT32 的 16x16 输出驻留（OS）矩阵乘 Ball，支持多 K 块累加。",
    ),
    (
        "matmul_u8",
        "无符号 UINT8xUINT8 -> UINT32 的 16x16 输出驻留矩阵乘 Ball，支持多 K 块累加。",
    ),
    (
        "matmul_i16",
        "有符号 INT16xINT16 -> INT32 的 8x8 输出驻留矩阵乘 Ball，支持多 K 块累加。",
    ),
    (
        "matmul_relu",
        "有符号 INT8xINT8 -> INT32 的 16x16 矩阵乘 Ball，末次写回时融合 ReLU（max(x, 0)）。",
    ),
    (
        "matmul_bias",
        "有符号 INT8xINT8 -> INT32 的 16x16 矩阵乘 Ball，支持预加载 16 元 INT32 bias 向量并在末次写回累加。",
    ),
    ("matmul_ws", "有符号 INT8xINT8 -> INT32 的 16x16 权重驻留（WS）矩阵乘 Ball。"),
    (
        "matmul_tile8",
        "有符号 INT8xINT8 -> INT32 的 8x8 阵列输出驻留矩阵乘 Ball，支持多 K 块累加。",
    ),
    (
        "matmul_bt",
        "有符号 INT8xINT8 -> INT32 的 16x16 矩阵乘 Ball，计算 C = A * B^T（B 按行转置读取）。",
    ),
    (
        "matmul_mix",
        "混合符号 INT8(A) x UINT8(B) -> INT32 的 16x16 输出驻留矩阵乘 Ball。",
    ),
    (
        "matmul_req",
        "有符号 INT8xINT8 -> INT32 累加并在末次写回时右移饱和量化为 INT8 的 16x16 矩阵乘 Ball。",
    ),
    (
        "abs",
        "有符号 INT8 向量逐元素求绝对值 Ball（带 INT8 饱和，abs(-128)=127），支持按块读写 scratchpad。",
    ),
    (
        "leaky_relu",
        "有符号 INT8 向量逐元素 LeakyReLU（x >= 0 ? x : x >> 3）Ball，支持按块读写 scratchpad。",
    ),
    (
        "vec_add",
        "有符号 INT8 逐元素向量加法 Ball（C = sat_i8(A + B)），支持按块读写 scratchpad。",
    ),
    (
        "vec_mul",
        "有符号 INT8xINT8 -> INT16 逐元素向量乘法 Ball，支持按块读写 scratchpad。",
    ),
    (
        "mat_trans",
        "16x16 有符号 INT8 矩阵转置 Ball（从 scratchpad 读入 16x16 块并按转置写回）。",
    ),
    (
        "clamp",
        "有符号 INT8 向量逐元素上下界裁剪 Ball（min(max(x, lo), hi)），支持配置 lo/hi 阈值。",
    ),
    (
        "scale_shift",
        "有符号 INT8 向量逐元素缩放移位量化 Ball（sat_i8((x * scale + bias) >> shift)）。",
    ),
    ("reduce_sum", "16x16 有符号 INT8 矩阵按行求和 Ball，输出 16 元 INT32 向量。"),
    ("reduce_max", "16x16 有符号 INT8 矩阵按行求最大值 Ball，输出 16 元 INT8 向量。"),
    (
        "dot",
        "有符号 INT8xINT8 -> INT32 向量点积 Ball，支持多块累加并写回 INT32 标量结果。",
    ),
    (
        "gelu_lut",
        "有符号 INT8 逐元素分段线性/LUT 近似 GELU 激活 Ball，支持按块读写 scratchpad。",
    ),
    (
        "vec_sub",
        "有符号 INT8 逐元素向量减法 Ball（C = sat_i8(A - B)），支持按块读写 scratchpad。",
    ),
    (
        "vec_max",
        "有符号 INT8 逐元素向量取最大值 Ball（C = max(A, B)），支持按块读写 scratchpad。",
    ),
    (
        "pad2d",
        "有符号 INT8 二维张量零填充（Pad2D）Ball，从 scratchpad 读入并按上下左右 padding 写回。",
    ),
    (
        "pack_i4",
        "有符号 INT8 饱和裁剪并打包为紧凑 INT4（每字节 2 个元素）的数据打包 Ball。",
    ),
    (
        "unpack_i4",
        "紧凑有符号 INT4（每字节 2 个元素）符号扩展解包为 INT8 的数据解包 Ball。",
    ),
    ("avgpool", "有符号 INT8 2x2 步长 2 平均池化（AvgPool2D，右移舍入）Ball。"),
    (
        "rmsnorm",
        "有符号 INT8 向量定点 RMSNorm（平方和规约 + 近似倒数平方根缩放）Ball。",
    ),
    (
        "conv1d",
        "有符号 INT8 一维卷积（kernel_size=3，INT32 累加后饱和量化回 INT8）Ball。",
    ),
    (
        "dwconv",
        "有符号 INT8 3x3 深度可分离卷积（Depthwise Conv2D，INT32 累加后右移饱和回 INT8）Ball。",
    ),
    (
        "gemv_i8",
        "有符号 INT8 矩阵乘向量（16x16 矩阵 x 16 元向量 -> 16 元 INT32，支持多 K 块累加）Ball。",
    ),
    (
        "outer_prod",
        "有符号 INT8 16 元向量外积累加（C += a * b^T，输出 16x16 INT32）Ball。",
    ),
    (
        "relu6",
        "有符号 INT8 逐元素 ReLU6（min(max(x, 0), 6)）Ball，支持按块读写 scratchpad。",
    ),
    (
        "vec_min",
        "有符号 INT8 逐元素向量取最小值 Ball（C = min(A, B)），支持按块读写 scratchpad。",
    ),
]

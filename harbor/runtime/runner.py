"""Generic Harbor verifier runner: applies submission, runs bare bbdev steps, calls task scorer."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
import tomllib
from pathlib import Path


class DesignFailure(Exception):
    """A completed verification check proved incorrect design or constraint failure."""


def require_tools(*tools: str) -> None:
    missing = [tool for tool in tools if shutil.which(tool) is None]
    if missing:
        raise SystemExit(f"Missing required EDA tool(s) on PATH: {', '.join(missing)}")


def parse_bbdev_command(command: str) -> list[str]:
    """Validate and split a bare bbdev subcommand, forbidding non-bbdev tools."""
    tokens = shlex.split(command)
    if (
        len(tokens) < 2
        or "/" in tokens[0]
        or tokens[0]
        in ("nix", "bbdev", "bash", "sh", "zsh", "cargo", "python", "python3")
        or not tokens[1].startswith("--")
    ):
        raise SystemExit(
            f"Verifier command must be a bare bbdev subcommand (<tool> --<op> ...), "
            f"got: {command!r}"
        )
    return tokens


def run_bbdev(log_path: Path, tokens: list[str]) -> tuple[int, str]:
    argv = ["nix", "develop", "-c", "bbdev", *tokens]
    log_path.parent.mkdir(parents=True, exist_ok=True)
    print("+", *argv, flush=True)
    with log_path.open("wb") as output:
        process = subprocess.run(
            argv, check=False, stdout=output, stderr=subprocess.STDOUT
        )
    text = log_path.read_text(encoding="utf-8", errors="replace")
    if "Task completed on http://127.0.0.1:" not in text:
        raise SystemExit(
            f"bbdev infrastructure failure ({tokens[0]} {tokens[1]}, "
            f"rc={process.returncode}); see {log_path}"
        )
    return process.returncode, text


def snapshot_dir(directory: Path) -> set[Path]:
    directory.mkdir(parents=True, exist_ok=True)
    return set(directory.iterdir())


def snapshot_logs() -> set[Path]:
    return snapshot_dir(Path("log"))


def new_log_dir(previous: set[Path], marker: str, *, suffix: str = "") -> Path:
    log_root = Path("log")
    created = sorted(
        path
        for path in set(log_root.iterdir()) - previous
        if path.is_dir() and marker in path.name and path.name.endswith(suffix)
    )
    if len(created) != 1:
        raise SystemExit(
            f"Expected one new log directory matching ({marker!r}, {suffix!r}), "
            f"found {len(created)}"
        )
    return created[0]


def extract_cycles(text: str) -> int | None:
    for pattern in (
        r"BBVERIFY\s+cycles\s+\S+\s+rtl=(\d+)",
        r"Cycle\s+count\s*[:=]\s*(\d+)",
        r"\bcycles\s*[:=]\s*(\d+)\b",
        r"\btotal_cycles\s*[:=]\s*(\d+)\b",
    ):
        matches = [int(v) for v in re.findall(pattern, text, re.IGNORECASE)]
        if matches:
            return sum(matches)
    return None


def resolve_stack_tool(level: str, target: str, root: Path) -> str:
    if level == "plugin":
        stack_root = root / "stack"
        found = [
            layer
            for layer in ("", "runtime", "os")
            if (stack_root / layer / "CMakeLists.txt").is_file()
        ]
        if len(found) != 1:
            raise DesignFailure(f"Expected one stack CMakeLists.txt under {stack_root}")
        return found[0] or "compiler"
    if level in ("abstract", "integration"):
        found = [
            layer
            for layer in ("compiler", "runtime", "os")
            if (
                Path("stack/co-design") / layer / "src" / target / "CMakeLists.txt"
            ).is_file()
        ]
        if len(found) != 1:
            raise SystemExit(f"Cannot identify co-design stack layer for {target!r}")
        return found[0]
    raise SystemExit(f"Unsupported level for stack tool resolution: {level!r}")


def discover_system_workloads(target: str) -> list[Path]:
    workload_dir = Path("examples/playground/build/system") / target / "workloads"
    if not workload_dir.is_dir():
        raise DesignFailure(f"Missing built system workloads directory: {workload_dir}")
    binaries = sorted(
        path
        for path in workload_dir.rglob("*")
        if path.is_file()
        and os.access(path, os.X_OK)
        and path.suffix not in (".hex", ".dump", ".log", ".json")
    )
    if not binaries:
        raise DesignFailure(
            f"No built workload ELF binaries found under {workload_dir}"
        )
    return binaries


def tapeout_dir_for(level: str, target: str, root: Path) -> Path:
    if level == "abstract":
        return Path("examples/playground/integration") / target / "sims/tapeout"
    return root / ("top/tapeout" if level == "design" else "sims/tapeout")


def p2e_case_root(level: str, target: str) -> Path:
    if level == "system":
        return Path("examples/playground/build/system") / target / "p2e"
    if level == "design":
        return (
            Path("examples/designs")
            / target
            / "output/sims/design"
            / target
            / "default/p2e"
        )
    raise SystemExit(f"Unsupported level for bebop-p2e: {level!r}")


def _within_scope(rel: Path, scopes: list[Path], *, is_dir: bool) -> bool:
    for scope in scopes:
        if rel == scope or rel.is_relative_to(scope):
            return True
        if is_dir and scope.is_relative_to(rel):
            return True
    return False


def _protected_phy_hashes(tapeout_dir: Path) -> dict[Path, bytes]:
    protected: set[Path] = set()
    config_file = tapeout_dir / "config.toml"
    if config_file.is_file():
        protected.add(config_file)
        cfg = tomllib.loads(config_file.read_text(encoding="utf-8")).get("tapeout", {})
        if "constraints_sdc" in cfg:
            sdc = Path(cfg["constraints_sdc"])
            if not sdc.is_absolute():
                resolved = (tapeout_dir / sdc).resolve()
                base = tapeout_dir.resolve()
                if resolved.is_relative_to(base) and resolved.is_file():
                    protected.add(tapeout_dir / resolved.relative_to(base))

    for path in tapeout_dir.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(tapeout_dir)
        parts = rel.parts
        if (
            path.suffix == ".sdc"
            or (parts and parts[0] == "ip")
            or (
                len(parts) >= 2
                and parts[0] == "flow"
                and parts[1] in ("6_sdf_sim", "7_physical_verification")
            )
            or (
                len(parts) >= 3
                and parts[0] == "flow"
                and parts[-1] in ("outputs", "technology.tcl")
            )
        ):
            protected.add(path)

    return {
        path.relative_to(tapeout_dir): hashlib.sha256(path.read_bytes()).digest()
        for path in sorted(protected)
    }


def apply_submission(
    target_root: Path,
    scope_names: list[str],
    *,
    protect_phy: bool = False,
    tapeout_dir: Path | None = None,
    submission: Path = Path("/logs/artifacts/submission"),
) -> None:
    scopes = [Path(item) for item in scope_names]
    if not submission.is_dir() or not any(submission.iterdir()):
        raise DesignFailure("Empty submission directory")

    for path in submission.rglob("*"):
        if path.is_symlink():
            raise DesignFailure(
                f"Symlink in submission: {path.relative_to(submission)}"
            )
        rel = path.relative_to(submission)
        if ".." in rel.parts or not _within_scope(rel, scopes, is_dir=path.is_dir()):
            raise DesignFailure(f"Out-of-scope path in submission: {rel}")

    for scope in scopes:
        src = submission / scope
        if not src.exists():
            raise DesignFailure(f"Missing required submission path: {scope}")
        if src.is_dir() and not any(src.iterdir()):
            raise DesignFailure(f"Empty submission directory: {scope}")

    protected_root = (
        tapeout_dir if tapeout_dir is not None else target_root / scopes[-1]
    )
    protected = _protected_phy_hashes(protected_root) if protect_phy else None

    for scope in scopes:
        src = submission / scope
        dst = target_root / scope
        if dst.is_dir():
            shutil.rmtree(dst)
        elif dst.exists() or dst.is_symlink():
            dst.unlink()
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, dst)
        else:
            shutil.copy2(src, dst)

    if protected is not None:
        for rel, expected in protected.items():
            candidate = protected_root / rel
            if not candidate.is_file() or candidate.is_symlink():
                raise DesignFailure(f"Protected tapeout file removed: {rel}")
            if hashlib.sha256(candidate.read_bytes()).digest() != expected:
                raise DesignFailure(f"Protected tapeout file modified: {rel}")


def _parse_patch_path(raw: str) -> str:
    raw = raw.strip()
    if raw.startswith('"') and raw.endswith('"'):
        raise DesignFailure(f"Quoted path not permitted in patch: {raw}")
    if raw.startswith(("a/", "b/")):
        return raw[2:]
    return raw


def apply_patch(
    target_root: Path,
    scope_names: list[str],
    *,
    submission: Path = Path("/logs/artifacts/submission"),
) -> None:
    """Validate and apply a scoped git diff patch without touching excluded dirs."""
    scopes = [Path(item) for item in scope_names]
    if not submission.is_dir():
        raise DesignFailure("Missing submission directory")
    entries = list(submission.iterdir())
    patch_file = submission / "changes.patch"
    if entries != [patch_file] or not patch_file.is_file() or patch_file.is_symlink():
        raise DesignFailure("Patch submission must contain only changes.patch")

    patch_bytes = patch_file.read_bytes()
    if not patch_bytes.strip():
        return

    text = patch_bytes.decode("utf-8", errors="replace")
    touched: list[str] = []
    for line in text.splitlines():
        if line.startswith(("new file mode ", "old mode ", "new mode ")):
            mode_val = line.rsplit(" ", 1)[-1]
            if mode_val in ("120000", "160000"):
                raise DesignFailure(f"Disallowed file mode in patch: {line}")
        elif line.startswith("diff --git "):
            parts = line.split(" ")
            if len(parts) != 4:
                raise DesignFailure(f"Malformed diff header: {line}")
            touched.append(_parse_patch_path(parts[2]))
            touched.append(_parse_patch_path(parts[3]))
        elif line.startswith(("rename from ", "rename to ", "copy from ", "copy to ")):
            touched.append(_parse_patch_path(line.split(" ", 2)[2]))
        elif line.startswith(("--- ", "+++ ")):
            candidate = line[4:].strip()
            if candidate != "/dev/null":
                touched.append(_parse_patch_path(candidate))

    if not touched:
        raise DesignFailure("Non-empty patch contains no valid file headers")

    for raw_path in touched:
        rel = Path(raw_path)
        if (
            rel.is_absolute()
            or ".." in rel.parts
            or not _within_scope(rel, scopes, is_dir=False)
        ):
            raise DesignFailure(f"Out-of-scope path in patch: {raw_path}")

    for args in (
        ["git", "apply", "--check", "--whitespace=nowarn", str(patch_file)],
        ["git", "apply", "--whitespace=nowarn", str(patch_file)],
    ):
        proc = subprocess.run(
            args,
            cwd=target_root,
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        if proc.returncode != 0:
            detail = proc.stdout.decode("utf-8", errors="replace").strip()
            raise DesignFailure(f"Failed to apply submission patch: {detail}")


def _run_uvm_step(
    name: str, tokens: list[str], step: dict, meta: dict, logs: Path
) -> tuple[dict, dict]:
    require_tools("vcs", "urg")
    scope_prefix = "unit" if "--unit" in tokens[-1] else "integration"
    previous = snapshot_logs()
    start = time.perf_counter()
    rc, _ = run_bbdev(logs / f"{name}.log", tokens)
    elapsed = round(time.perf_counter() - start, 6)

    run_dir = new_log_dir(previous, f"-{scope_prefix}-uvm-")
    report_path = run_dir / "result.json"
    if not report_path.is_file():
        raise DesignFailure(f"UVM verification produced no result.json (rc={rc})")
    logs.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(report_path, logs / f"{name}_result.json")
    report = json.loads(report_path.read_text(encoding="utf-8"))

    tests = [
        t for entry in (report.get("results") or []) for t in (entry.get("tests") or [])
    ]
    if not tests:
        raise DesignFailure("UVM verification ran zero tests")

    for test in tests:
        kind = test.get("kind")
        if kind == "assertion":
            if test.get("status") != "pass":
                raise DesignFailure(f"UVM assertion test failed: {test.get('test')}")
        elif kind == "performance":
            if not isinstance(test.get("performance"), dict):
                raise DesignFailure(
                    f"UVM performance test failed: {test.get('test')} ({test.get('error', '')})"
                )
        else:
            functional = test.get("functional") or {}
            if functional.get("status") != "pass":
                raise DesignFailure(
                    f"UVM functional test failed: {test.get('test')} ({test.get('error', '')})"
                )

    if step.get("strict_cycles", False) and (
        rc != 0 or report.get("status") != "pass" or not report.get("success")
    ):
        failures = "; ".join(report.get("failures") or [f"rc={rc}"])
        raise DesignFailure(f"UVM verification failed: {failures}")

    invariants: dict[str, object] = {}
    bemu_cycles = sum(
        t["performance"]["bemu"]
        for t in tests
        if isinstance(t.get("performance"), dict)
    )
    rtl_cycles = sum(
        t["performance"]["rtl"] for t in tests if isinstance(t.get("performance"), dict)
    )
    if bemu_cycles > 0:
        invariants["bemu_cycles"] = bemu_cycles

    metrics = [t["metric"] for t in tests if isinstance(t.get("metric"), dict)]
    if metrics:
        invariants["bemu_metric"] = sum(m["bemu"] for m in metrics)

    if step.get("measure") == "elapsed":
        return {"performance": elapsed}, invariants

    # Each abstraction defines its own performance metric; bbdev and this runner
    # stay agnostic to metric names/units and pass values straight through.
    ppa: dict[str, object] = {}
    if metrics:
        rtl_metric = sum(m["rtl"] for m in metrics)
        if rtl_metric > 0:
            ppa["performance"] = rtl_metric
            direction = metrics[0].get("direction")
            if direction in ("lower", "higher"):
                ppa["performance_better"] = direction
    elif rtl_cycles > 0:
        ppa["performance"] = rtl_cycles
    return ppa, invariants


def _run_dc_area_step(
    name: str, tokens: list[str], step: dict, meta: dict, logs: Path
) -> dict:
    tapeout_dir = tapeout_dir_for(meta["level"], meta["target"], Path(meta["root"]))
    if not (tapeout_dir / "config.toml").is_file():
        if step.get("optional"):
            return {}
        raise SystemExit(f"Missing tapeout config: {tapeout_dir / 'config.toml'}")

    require_tools("dc_shell")
    cfg = tomllib.loads((tapeout_dir / "config.toml").read_text(encoding="utf-8"))[
        "tapeout"
    ]
    previous = snapshot_logs()
    rc, _ = run_bbdev(logs / f"{name}.log", tokens)
    if rc != 0:
        raise DesignFailure(f"dc --area failed (rc={rc})")

    area_dir = new_log_dir(previous, "-dc-", suffix="-area")
    report_path = area_dir / "report/report.json"
    if not report_path.is_file():
        raise SystemExit(f"Missing DC area report: {report_path}")
    logs.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(report_path, logs / f"{name}_area.json")
    report = json.loads(report_path.read_text(encoding="utf-8"))

    sdc_rel = Path(cfg["constraints_sdc"])
    sdc_path = sdc_rel if sdc_rel.is_absolute() else tapeout_dir / sdc_rel
    sdc_digest = hashlib.sha256(sdc_path.read_bytes()).hexdigest()
    if report.get("sdc_sha256") != sdc_digest:
        raise DesignFailure(
            "Synthesized SDC digest does not match baseline constraints.sdc"
        )

    area = report["area"]
    if area.get("status") != "pass" or not area.get("constraints_met"):
        raise DesignFailure("DC timing or design rule constraints violated")
    wns = area.get("setup_wns_ns")
    drv = area.get("drv_violations", 0)
    if wns is None or wns < 0 or drv != 0:
        raise DesignFailure(
            f"Timing/DRV failure: setup_wns_ns={wns}, drv_violations={drv}"
        )

    cell_um2 = float(area["cell_um2"])
    if cell_um2 <= 0:
        raise DesignFailure(f"Invalid DC cell area: {cell_um2}")
    return {"area": cell_um2}


def _run_dc_power_step(
    name: str, tokens: list[str], step: dict, meta: dict, logs: Path
) -> dict:
    tapeout_dir = tapeout_dir_for(meta["level"], meta["target"], Path(meta["root"]))
    if not (tapeout_dir / "config.toml").is_file():
        if step.get("optional"):
            return {}
        raise SystemExit(f"Missing tapeout config: {tapeout_dir / 'config.toml'}")

    require_tools("vcs", "pt_shell")
    previous = snapshot_logs()
    rc, _ = run_bbdev(logs / f"{name}.log", tokens)
    if rc != 0:
        raise DesignFailure(f"dc --power failed (rc={rc})")

    power_dir = new_log_dir(previous, "-dc-", suffix="-power")
    power_rpt = power_dir / "power-reports/power_total.rpt"
    if not power_rpt.is_file():
        raise DesignFailure(f"Missing PrimeTime PX report: {power_rpt}")
    logs.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(power_rpt, logs / f"{name}_power_total.rpt")

    sys.path.insert(0, str(Path("bbdev/api").resolve()))
    from steps.pt.scripts.power import read_dynamic_power

    values = read_dynamic_power(power_rpt)
    if not values or "dynamic_power" not in values:
        raise DesignFailure("Incomplete PrimeTime PX dynamic power report")
    watts = float(values["dynamic_power"].removesuffix(" W"))
    if watts <= 0:
        raise DesignFailure(f"Invalid dynamic power: {watts}")
    return {"power": watts}


def _run_tapeout_step(name: str, template: str, meta: dict, logs: Path) -> dict:
    tapeout_dir = tapeout_dir_for(meta["level"], meta["target"], Path(meta["root"]))
    if not (tapeout_dir / "config.toml").is_file():
        raise SystemExit(f"Missing tapeout config: {tapeout_dir / 'config.toml'}")

    flow_dir = tapeout_dir / "flow"
    if not flow_dir.is_dir():
        return {}
    require_tools("icc2_shell", "vcs")

    stages = [
        ("1_floorplan", "floorplan"),
        ("2_power_planning", "power-planning"),
        ("3_placement", "placement"),
        ("4_cts", "cts"),
        ("5_routing", "routing"),
        ("6_sdf_sim", "sdf-sim"),
        ("7_physical_verification", "physical-verification"),
    ]
    if meta["level"] == "plugin":
        stages.append(("8_macro_deliver", "macro-deliver"))

    completed = 0
    ppa: dict[str, float] = {}
    for stage_name, cli_stage in stages:
        if not (flow_dir / stage_name).is_dir():
            continue
        tokens = parse_bbdev_command(template.replace("{stage}", cli_stage))
        previous = snapshot_logs()
        rc, _ = run_bbdev(logs / f"{name}_{stage_name}.log", tokens)
        if rc != 0:
            raise DesignFailure(f"tapeout --{cli_stage} failed (rc={rc})")
        stage_dir = new_log_dir(previous, "-tapeout-", suffix=f"-{stage_name}")
        receipt_path = stage_dir / stage_name / "result.json"
        if not receipt_path.is_file():
            raise DesignFailure(f"Missing receipt for tapeout stage {stage_name}")
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        if receipt.get("status") != "pass":
            raise DesignFailure(
                f"Tapeout stage {stage_name} failed: {receipt.get('error', '')}"
            )
        for key in ("area", "power"):
            if key in receipt and type(receipt[key]) in (int, float):
                ppa[key] = float(receipt[key])
        completed += 1

    if completed == 0 and meta["level"] in ("abstract", "integration"):
        raise SystemExit(f"No tapeout stages configured under {flow_dir}")
    return ppa


def _run_p2e_buildbitstream(
    name: str, tokens: list[str], meta: dict, logs: Path, state: dict
) -> None:
    case_root = p2e_case_root(meta["level"], meta["target"])
    previous = snapshot_dir(case_root)
    rc, _ = run_bbdev(logs / f"{name}.log", tokens)
    if rc != 0:
        raise DesignFailure(f"bebop-p2e --buildbitstream failed (rc={rc})")
    created = sorted(
        path for path in set(case_root.iterdir()) - previous if path.is_dir()
    )
    if len(created) != 1:
        raise SystemExit(
            f"Expected one new P2E case under {case_root}, found {len(created)}"
        )
    bitstream = created[0] / "fpgaCompDir/bitstream.bit"
    if not bitstream.is_file() or not bitstream.stat().st_size:
        raise DesignFailure(f"Missing built FPGA bitstream: {bitstream}")
    state["bitstream"] = str(bitstream)


def _p2e_uart_cycles(previous_logs: set[Path]) -> int | None:
    created = sorted(
        path
        for path in set(Path("log").iterdir()) - previous_logs
        if path.is_dir() and "-p2e-" in path.name
    )
    if len(created) != 1:
        return None
    uart_text = "\n".join(
        p.read_text(encoding="utf-8", errors="replace")
        for p in sorted(created[0].glob("uart_hart_*.log"))
    )
    return extract_cycles(uart_text)


def _execute_step(
    path: Path, meta: dict, phase: str, logs: Path, state: dict
) -> tuple[dict, dict, dict]:
    step = tomllib.loads(path.read_text(encoding="utf-8"))
    name = path.stem
    weights = {
        key: float((step.get("ppa") or {}).get(key, 0.0))
        for key in ("performance", "power", "area")
    }

    if step.get("once") and phase == "candidate" and meta["mode"] == "optimize":
        return {}, {}, weights

    command = step["command"]
    if "{stack_tool}" in command:
        tool = resolve_stack_tool(meta["level"], meta["target"], Path(meta["root"]))
        command = command.replace("{stack_tool}", tool)
    if "{bitstream}" in command:
        if "bitstream" not in state:
            raise SystemExit(f"Step {name} requires {{bitstream}} from a prior step")
        command = command.replace("{bitstream}", state["bitstream"])
    if "{fpga_location}" in command:
        command = command.replace(
            "{fpga_location}", os.environ.get("FPGA_LOCATION", "0.A")
        )

    if step.get("clean_workloads") and phase == "candidate":
        for rel in ("workloads", "workloads-build"):
            stale = Path("examples/playground/build/system") / meta["target"] / rel
            if stale.is_dir():
                shutil.rmtree(stale)

    if "{stage}" in command:
        return _run_tapeout_step(name, command, meta, logs), {}, weights

    if "{workload}" in command:
        binaries = discover_system_workloads(meta["target"])
        total_cycles = 0
        have_all_cycles = True
        total_elapsed = 0.0
        invariants: dict[str, object] = {}
        for binary in binaries:
            tokens = parse_bbdev_command(command.replace("{workload}", binary.name))
            previous = snapshot_logs()
            start = time.perf_counter()
            rc, text = run_bbdev(logs / f"{name}_{binary.name}.log", tokens)
            total_elapsed += time.perf_counter() - start
            if rc != 0:
                raise DesignFailure(f"{name} failed on {binary.name} (rc={rc})")
            cycles = extract_cycles(text)
            if cycles is None and tokens[0] == "bebop-p2e":
                cycles = _p2e_uart_cycles(previous)
            if step.get("lock_cycles") and cycles is not None:
                invariants[f"cycles:{binary.name}"] = cycles
            if cycles is None:
                have_all_cycles = False
            else:
                total_cycles += cycles
        ppa: dict[str, object] = {}
        if step.get("measure") == "elapsed":
            ppa["performance"] = round(total_elapsed, 6)
        elif have_all_cycles and total_cycles > 0:
            ppa["performance"] = total_cycles
        return ppa, invariants, weights

    tokens = parse_bbdev_command(command)
    tool, op = tokens[0], tokens[1]
    if tool == "uvm" and op == "--run":
        ppa, inv = _run_uvm_step(name, tokens, step, meta, logs)
        return ppa, inv, weights
    if tool == "dc" and op == "--netlist":
        tapeout_dir = tapeout_dir_for(meta["level"], meta["target"], Path(meta["root"]))
        if not (tapeout_dir / "config.toml").is_file():
            if step.get("optional"):
                return {}, {}, weights
            raise SystemExit(f"Missing tapeout config: {tapeout_dir / 'config.toml'}")
        require_tools("dc_shell")
    elif tool == "dc" and op == "--area":
        return _run_dc_area_step(name, tokens, step, meta, logs), {}, weights
    elif tool == "dc" and op == "--power":
        return _run_dc_power_step(name, tokens, step, meta, logs), {}, weights
    elif tool == "bebop-p2e" and op == "--buildbitstream":
        _run_p2e_buildbitstream(name, tokens, meta, logs, state)
        return {}, {}, weights
    elif tool in ("vcs", "bebop-vcs"):
        require_tools("vcs")

    previous = snapshot_logs()
    start = time.perf_counter()
    rc, text = run_bbdev(logs / f"{name}.log", tokens)
    elapsed = round(time.perf_counter() - start, 6)
    if rc != 0:
        raise DesignFailure(f"{name} failed (rc={rc})")

    ppa = {}
    invariants = {}
    cycles = extract_cycles(text)
    if cycles is None and tool == "bebop-p2e":
        cycles = _p2e_uart_cycles(previous)
    if step.get("lock_cycles") and cycles is not None:
        invariants["cycles"] = cycles
    if step.get("measure") == "elapsed":
        ppa["performance"] = elapsed
    elif cycles is not None and cycles > 0:
        ppa["performance"] = cycles
    return ppa, invariants, weights


def discover_steps(verifier_dir: Path) -> list[Path]:
    numbered = [
        path
        for path in verifier_dir.glob("*.toml")
        if path.name not in ("task.toml", "step.toml") and re.match(r"^\d+_", path.name)
    ]
    return sorted(numbered, key=lambda p: (int(p.name.split("_", 1)[0]), p.name))


def load_scorer(verifier_dir: Path):
    scorer_path = verifier_dir / "scorer.py"
    if not scorer_path.is_file():
        raise SystemExit(f"Missing task scorer: {scorer_path}")
    spec = importlib.util.spec_from_file_location("task_scorer", scorer_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_steps(
    step_files: list[Path], meta: dict, phase: str, logs: Path
) -> tuple[dict, dict, dict]:
    ppa: dict[str, object] = {}
    invariants: dict[str, object] = {}
    weights: dict[str, float] = {"performance": 0.0, "power": 0.0, "area": 0.0}
    state: dict[str, str] = {}
    for path in step_files:
        step_ppa, step_inv, step_weights = _execute_step(path, meta, phase, logs, state)
        for key in ("performance", "power", "area"):
            if step_weights[key] > 0:
                weights[key] = step_weights[key]
                if key in step_ppa:
                    ppa[key] = step_ppa[key]
                    if f"{key}_better" in step_ppa:
                        ppa[f"{key}_better"] = step_ppa[f"{key}_better"]
            elif meta["mode"] == "implement" and key in step_ppa and key not in ppa:
                ppa[key] = step_ppa[key]
        invariants.update(step_inv)
    return ppa, invariants, weights


def main() -> None:
    verifier_dir = Path(__file__).resolve().parent
    step_toml = verifier_dir / "step.toml"
    if step_toml.is_file():
        meta = tomllib.loads(step_toml.read_text(encoding="utf-8"))
    else:
        meta = tomllib.loads((verifier_dir / "task.toml").read_text(encoding="utf-8"))[
            "metadata"
        ]
    step_files = discover_steps(verifier_dir)
    if not step_files:
        raise SystemExit(f"No numbered verifier TOML steps found in {verifier_dir}")
    scorer = load_scorer(verifier_dir)

    logs = Path("/logs/verifier")
    logs.mkdir(parents=True, exist_ok=True)
    Path("log").mkdir(exist_ok=True)

    mode = meta["mode"]
    root = Path(meta["root"])
    scopes = list(meta["scopes"])
    apply_mode = meta.get("apply", "copy")
    protect_phy = bool(meta.get("protect_phy", False))
    tapeout_dir = (
        tapeout_dir_for(meta["level"], meta["target"], root) if protect_phy else None
    )

    def _apply() -> None:
        if apply_mode == "patch":
            apply_patch(root, scopes)
        else:
            apply_submission(
                root, scopes, protect_phy=protect_phy, tapeout_dir=tapeout_dir
            )

    result: dict = {
        "mode": mode,
        "level": meta["level"],
        "layer": meta["layer"],
        "target": meta["target"],
        "steps": [p.stem for p in step_files],
    }
    baseline: dict = {}
    candidate: dict = {}
    weights: dict[str, float] = {"performance": 0.0, "power": 0.0, "area": 0.0}

    try:
        if mode == "optimize":
            try:
                baseline, base_inv, weights = run_steps(
                    step_files, meta, "baseline", logs / "baseline"
                )
            except DesignFailure as exc:
                raise SystemExit(f"Baseline verification failed: {exc}") from exc
            if not any(
                k in baseline and weights[k] > 0
                for k in ("performance", "power", "area")
            ):
                raise SystemExit("Baseline produced no scored PPA metrics")
            _apply()
            candidate, cand_inv, _ = run_steps(
                step_files, meta, "candidate", logs / "candidate"
            )
            for key, expected in base_inv.items():
                if cand_inv.get(key) != expected:
                    raise DesignFailure(
                        f"Invariant {key} diverged from baseline "
                        f"({expected!r} -> {cand_inv.get(key)!r})"
                    )
            for key in ("performance", "power", "area"):
                if weights[key] > 0 and key in baseline and key not in candidate:
                    raise DesignFailure(f"Candidate missing scored PPA value: {key}")
            result.update(
                status="completed",
                baseline=baseline,
                candidate=candidate,
                weights=weights,
            )
        else:
            _apply()
            candidate, _, weights = run_steps(
                step_files, meta, "candidate", logs / "candidate"
            )
            result.update(status="completed", candidate=candidate, weights=weights)
    except DesignFailure as exc:
        result.update(status="failed", reason=str(exc) or "Verification failed")

    reward = float(scorer.score(result["status"], baseline, candidate, weights))
    if not math.isfinite(reward) or not 0.0 <= reward <= 1.0:
        raise ValueError(f"Task scorer returned invalid reward: {reward!r}")
    result["reward"] = reward
    (logs / "result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    (logs / "reward.txt").write_text(f"{reward}\n", encoding="utf-8")


if __name__ == "__main__":
    main()

"""Collect a batch of verified Bloom multi-step trajectories with Harbor."""

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from train.framework import paths


def _format_step_toml(meta: dict, step_meta: dict) -> str:
    scopes_lit = "[" + ", ".join(f'"{s}"' for s in step_meta["scopes"]) + "]"
    protect_lit = "true" if step_meta.get("protect_phy") else "false"
    apply_mode = step_meta.get("apply", "copy")
    return (
        f'level = "{meta["level"]}"\n'
        f'layer = "{step_meta["layer"]}"\n'
        f'mode = "{meta["mode"]}"\n'
        f'target = "{meta["target"]}"\n'
        f'root = "{meta["root"]}"\n'
        f"scopes = {scopes_lit}\n"
        f'apply = "{apply_mode}"\n'
        f"protect_phy = {protect_lit}\n"
    )


def stage_task(
    template_dir: Path, target: str, dest_dir: Path, runner_py: Path
) -> None:
    """Stage a multi-step task directory, mapping each step's verifier/ -> Harbor tests/."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        template_dir / "environment",
        dest_dir / "environment",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    dockerfile = dest_dir / "environment/Dockerfile"
    dockerfile.write_text(
        dockerfile.read_text(encoding="utf-8").replace("{target}", target),
        encoding="utf-8",
    )

    task_toml_text = (
        (template_dir / "task.toml")
        .read_text(encoding="utf-8")
        .replace("{target}", target)
    )
    (dest_dir / "task.toml").write_text(task_toml_text, encoding="utf-8")
    parsed_task = tomllib.loads(task_toml_text)
    meta = parsed_task["metadata"]
    step_metas = meta["steps"]

    for step_cfg in parsed_task["steps"]:
        step_name = step_cfg["name"]
        src_step = template_dir / "steps" / step_name
        dst_step = dest_dir / "steps" / step_name
        dst_step.mkdir(parents=True, exist_ok=True)

        instr = (src_step / "instruction.md").read_text(encoding="utf-8")
        (dst_step / "instruction.md").write_text(
            instr.replace("{target}", target), encoding="utf-8"
        )

        tests_dir = dst_step / "tests"
        shutil.copytree(
            src_step / "verifier",
            tests_dir,
            ignore=shutil.ignore_patterns("__pycache__"),
        )
        for step_toml in tests_dir.glob("*.toml"):
            step_toml.write_text(
                step_toml.read_text(encoding="utf-8").replace("{target}", target),
                encoding="utf-8",
            )
        (tests_dir / "step.toml").write_text(
            _format_step_toml(meta, step_metas[step_name]), encoding="utf-8"
        )
        shutil.copyfile(runner_py, tests_dir / "runner.py")
        test_sh = tests_dir / "test.sh"
        test_sh.write_text(
            "#!/usr/bin/env bash\n"
            "set -euo pipefail\n\n"
            "cd /workspace/buckyball\n"
            "exec python3 -E -s /tests/runner.py\n",
            encoding="utf-8",
        )
        os.chmod(test_sh, 0o755)
        (tests_dir / "Dockerfile").write_text(
            "FROM bloom-buckyball:local\n"
            "WORKDIR /workspace/buckyball\n"
            "COPY . /tests/\n"
            "RUN chmod +x /tests/test.sh\n",
            encoding="utf-8",
        )


def _validate_verifier_dir(verifier_dir: Path, task_path: Path) -> None:
    if not (verifier_dir / "scorer.py").is_file():
        raise ValueError(
            f"Incomplete verifier directory (missing scorer.py): {verifier_dir}"
        )
    steps = [p for p in verifier_dir.glob("*.toml") if re.match(r"^\d+_", p.name)]
    if not steps:
        raise ValueError(
            f"Incomplete verifier directory (no numbered *.toml): {verifier_dir}"
        )
    for step in steps:
        parsed = tomllib.loads(step.read_text(encoding="utf-8"))
        cmd = parsed.get("command", "")
        tokens = shlex.split(cmd) if isinstance(cmd, str) else []
        if (
            len(tokens) < 2
            or "/" in tokens[0]
            or tokens[0]
            in ("nix", "bbdev", "bash", "sh", "zsh", "cargo", "python", "python3")
            or not tokens[1].startswith("--")
        ):
            raise ValueError(
                f"Verifier step must be a bare bbdev subcommand in {step}: {cmd!r}"
            )
        ppa = parsed.get("ppa")
        if ppa is not None:
            unknown = set(ppa) - {"performance", "power", "area"}
            if unknown:
                raise ValueError(f"Unknown [ppa] keys {sorted(unknown)} in {step}")


def validate_task_dir(task_path: Path) -> tuple[Path, str]:
    if task_path.is_absolute() or ".." in task_path.parts or not task_path.parts:
        raise ValueError("--task must be a repository-relative path")
    directory = (paths.ROOT / task_path).resolve()
    tasks_root = (paths.ROOT / "harbor/tasks").resolve()
    if not directory.is_relative_to(tasks_root) or not directory.is_dir():
        raise ValueError(f"Unknown task directory under harbor/tasks: {task_path}")
    for required in ("task.toml", "environment/Dockerfile"):
        if not (directory / required).is_file():
            raise ValueError(
                f"Incomplete task directory (missing {required}): {task_path}"
            )
    parsed = tomllib.loads((directory / "task.toml").read_text(encoding="utf-8"))
    steps = parsed.get("steps") or []
    if not steps:
        raise ValueError(f"Task {task_path} must declare [[steps]] in task.toml")
    step_metas = (parsed.get("metadata") or {}).get("steps") or {}
    for step_cfg in steps:
        name = step_cfg["name"]
        if name not in step_metas:
            raise ValueError(
                f"Missing [metadata.steps.{name}] in {task_path}/task.toml"
            )
        step_dir = directory / "steps" / name
        if not (step_dir / "instruction.md").is_file():
            raise ValueError(f"Missing instruction.md for step {name} in {task_path}")
        _validate_verifier_dir(step_dir / "verifier", task_path)
    return directory, directory.relative_to(tasks_root).as_posix()


def validate_target(task_key: str, target: str) -> str:
    if task_key.startswith("plugin/"):
        if not re.fullmatch(r"[A-Za-z0-9_-]+/[A-Za-z0-9_-]+", target):
            raise ValueError(
                f"Plugin task requires <category>/<name> target, got {target!r}"
            )
    elif not re.fullmatch(r"[A-Za-z0-9_-]+", target):
        raise ValueError(f"Invalid target name: {target!r}")
    return target


def _export_agent_trace(
    agent: Path,
    *,
    group: str,
    task_id: str,
    step_name: str,
    target: str,
    reward: float,
    trace_dest: Path,
    batch_dir: Path,
    session_ids: set[str],
) -> None:
    if not 0 <= reward <= 1:
        raise ValueError(f"Invalid reward {reward!r} in {agent}")
    trajectory = json.loads((agent / "trajectory.json").read_text(encoding="utf-8"))
    if not any(step["source"] == "agent" for step in trajectory["steps"]):
        raise ValueError(f"No agent steps in {agent}")
    sid = trajectory["session_id"]
    if not sid.strip() or sid in session_ids:
        raise ValueError(f"Empty or duplicate session ID {sid!r} in {agent}")
    session_ids.add(sid)

    # The ATIF session selects the scored trace. Child sessions remain in Harbor.
    filename = quote(sid, safe="!'()*") + ".jsonl"
    trace = agent / "traces" / filename
    missing = {
        "system/message",
        "user/message",
        "request/header",
        "assistant/message",
        "turn/end",
    }
    with trace.open(encoding="utf-8") as events:
        for seq, line in enumerate(events):
            record = json.loads(line)
            if record["sessionId"] != sid:
                raise ValueError(f"Session ID mismatch in {trace}")
            event = record["event"]
            if event["seq"] != seq:
                raise ValueError(f"Expected event {seq} in {trace}")
            if (
                event["type"] == "turn/end"
                and event["data"]["reason"]["kind"] != "completed"
            ):
                raise ValueError(f"Unfinished turn in {trace}")
            missing.discard(event["type"])
    if missing:
        raise ValueError(f"Missing events {sorted(missing)} in {trace}")

    shutil.copyfile(trace, trace_dest)
    record = {
        "group": group,
        "task": task_id,
        "step": step_name,
        "target": target,
        "model": "bloom",
        "session_id": sid,
        "reward": reward,
    }
    with (batch_dir / "scores.jsonl").open("a", encoding="utf-8") as scores:
        scores.write(json.dumps(record, ensure_ascii=False) + "\n")


def collect_job(job_dir, task_id, target, args, batch_dir, session_ids):
    """Export each executed step's trace and step-level reward from Harbor's trials."""
    result = json.loads((job_dir / "result.json").read_text(encoding="utf-8"))
    stats = result["stats"]
    if stats["n_errored_trials"] or stats["n_completed_trials"] != args.n_samples:
        raise ValueError(f"Incomplete Harbor job: {job_dir}")
    (evaluation,) = stats["evals"].values()
    rewards = evaluation["reward_stats"]["reward"]
    trials = [trial for names in rewards.values() for trial in names]
    if len(trials) != args.n_samples:
        raise ValueError(f"Expected {args.n_samples} verified trials in {job_dir}")

    for trial in trials:
        if not trial or Path(trial).name != trial or trial == "..":
            raise ValueError(f"Invalid trial name {trial!r}")
        trial_dir = job_dir / trial
        trial_result = json.loads(
            (trial_dir / "result.json").read_text(encoding="utf-8")
        )
        step_results = trial_result.get("step_results") or []
        if not step_results:
            raise ValueError(f"Expected step_results in multi-step trial: {trial_dir}")
        for step_res in step_results:
            step_name = step_res["step_name"]
            if step_res.get("exception_info") is not None:
                raise ValueError(f"Step {step_name} errored in {trial_dir}")
            ver = step_res.get("verifier_result") or {}
            step_rewards = ver.get("rewards") or {}
            if "reward" not in step_rewards:
                raise ValueError(f"Missing reward for step {step_name} in {trial_dir}")
            _export_agent_trace(
                trial_dir / "steps" / step_name / "agent",
                group=f"{job_dir.name}-{step_name}",
                task_id=task_id,
                step_name=step_name,
                target=target,
                reward=float(step_rewards["reward"]),
                trace_dest=batch_dir / f"{job_dir.name}-{trial}-{step_name}.jsonl",
                batch_dir=batch_dir,
                session_ids=session_ids,
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--task",
        required=True,
        type=Path,
        help="Task directory under harbor/tasks/, e.g. harbor/tasks/plugin/implement",
    )
    parser.add_argument(
        "--target",
        required=True,
        nargs="+",
        help="Target name(s) to bind into the task, e.g. balls/matadd, dsa, rocket",
    )
    parser.add_argument(
        "--n-samples",
        type=int,
        default=4,
        help="Independent attempts per target (default: 4)",
    )
    parser.add_argument(
        "--n-concurrent",
        type=int,
        default=4,
        help="Maximum simultaneous attempts per target (default: 4)",
    )
    args = parser.parse_args()
    try:
        template_dir, task_key = validate_task_dir(args.task)
        targets = [validate_target(task_key, target) for target in args.target]
    except ValueError as error:
        parser.error(str(error))
    if len(set(targets)) != len(targets):
        parser.error("Duplicate entries in --target")
    if min(args.n_samples, args.n_concurrent) < 1:
        parser.error("--n-samples and --n-concurrent must be positive")

    _, output_dir = paths.next_round()
    if output_dir.exists() or output_dir.is_symlink():
        parser.error(f"Output directory already exists: {output_dir}")

    with urlopen("http://127.0.0.1:8000/v1/models", timeout=10) as response:
        models = json.load(response)["data"]
    if not any(m["id"] == "bloom" and Path(m["root"]) == paths.MODEL for m in models):
        raise RuntimeError(f"Restart Berth with {paths.MODEL} before collecting")
    output_dir.parent.mkdir(parents=True, exist_ok=True)

    harbor_dir = Path(__file__).resolve().parent
    runner_py = harbor_dir / "runtime/runner.py"
    jobs_dir = harbor_dir.parent / "output/harbor-jobs"
    env = {
        **os.environ,
        "PYTHONPATH": str(harbor_dir / "runtime"),
        "OPENAI_API_KEY": "bloom-local",
    }
    # Stage beside the destination so a single rename publishes the entire batch.
    with tempfile.TemporaryDirectory(dir=output_dir.parent) as tmp:
        batch_dir = Path(tmp) / "batch"
        batch_dir.mkdir()
        session_ids = set()
        for target in targets:
            task_id = f"{task_key}/{target}"
            slug = task_id.replace("/", "-")
            staged_dir = Path(tmp) / slug
            stage_task(template_dir, target, staged_dir, runner_py)
            group = f"{slug}-{uuid4().hex}"
            cmd = [
                str(Path(sys.executable).with_name("harbor")),
                "run",
                "--path",
                str(staged_dir),
                "--job-name",
                group,
                "--jobs-dir",
                str(jobs_dir),
                "--agent",
                "dsh_agent:DshAgent",
                "--model",
                "openai/bloom",
                "--base-url",
                "http://172.17.0.1:8000/v1",
                "--ak",
                "context_window=131072",
                "--ak",
                "max_tokens=8192",
                "--n-samples",
                str(args.n_samples),
                "--n-concurrent",
                str(args.n_concurrent),
            ]
            print(f"[{task_id}] Harbor job: {jobs_dir / group}", flush=True)
            result = subprocess.run(cmd, check=False, env=env)
            if result.returncode:
                raise SystemExit(result.returncode)
            collect_job(jobs_dir / group, task_id, target, args, batch_dir, session_ids)

        batch_dir.rename(output_dir)
        print(f"Saved {len(session_ids)} step trajectories to {output_dir}")

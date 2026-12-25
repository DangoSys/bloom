"""Collect a batch of verified Ball trajectories with Harbor."""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen
from uuid import uuid4

from tasks.ball import catalog

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from train.framework import paths


def collect_job(job_dir, name, args, batch_dir, session_ids):
    """Export the trials listed in Harbor's final reward summary."""
    result = json.loads((job_dir / "result.json").read_text(encoding="utf-8"))
    stats = result["stats"]
    if stats["n_errored_trials"] or stats["n_completed_trials"] != args.n_samples:
        raise ValueError(f"Incomplete Harbor job: {job_dir}")
    (evaluation,) = stats["evals"].values()
    rewards = evaluation["reward_stats"]["reward"]
    trials = [(trial, value) for value, names in rewards.items() for trial in names]
    if len(trials) != args.n_samples:
        raise ValueError(f"Expected {args.n_samples} verified trials in {job_dir}")

    for trial, value in trials:
        reward = float(value)
        if not 0 <= reward <= 1:
            raise ValueError(f"Invalid Ball reward {value!r} for {trial}")
        if not trial or Path(trial).name != trial or trial == "..":
            raise ValueError(f"Invalid trial name {trial!r}")
        agent = job_dir / trial / "agent"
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

        shutil.copyfile(trace, batch_dir / f"{job_dir.name}-{trial}.jsonl")
        record = {
            "group": job_dir.name,
            "ball": name,
            "model": "bloom",
            "session_id": sid,
            "reward": reward,
        }
        with (batch_dir / "scores.jsonl").open("a", encoding="utf-8") as scores:
            scores.write(json.dumps(record, ensure_ascii=False) + "\n")


def select_tasks(task, count):
    """Select a standalone Ball directory or a range of generated Ball tasks."""
    if task.is_absolute() or ".." in task.parts or not task.parts:
        raise ValueError("--task must be a relative path within the repository")
    if count < 1:
        raise ValueError("--count must be positive")

    # Catalog tasks are generated in order when the batch is staged.
    base = Path("harbor/tasks/ball")
    for start, (name, _) in enumerate(catalog.TASKS):
        if task == base / name:
            if start + count > len(catalog.TASKS):
                raise ValueError("--count exceeds the remaining catalog tasks")
            return catalog.TASKS[start : start + count]

    directory = (paths.ROOT / task).resolve()
    if not directory.is_relative_to(paths.ROOT) or not directory.is_dir():
        raise ValueError(f"Unknown task directory: {task}")
    if count != 1:
        raise ValueError("A standalone task directory selects exactly one task")
    for filename in ("task.toml", "instruction.md", "tests/test.sh", "tests/ball.txt"):
        if not (directory / filename).is_file():
            raise ValueError(f"Missing task file: {task / filename}")
    name = (directory / "tests/ball.txt").read_text(encoding="utf-8").strip()
    if not re.fullmatch("[a-z][a-z0-9_]*", name):
        raise ValueError(f"Invalid Ball name in {task / 'tests/ball.txt'}")
    return [(name, directory)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--task",
        required=True,
        type=Path,
        help="Repository-relative task directory, e.g. harbor/tasks/ball/matmul",
    )
    parser.add_argument(
        "--count",
        type=int,
        default=1,
        help="Number of consecutive catalog tasks (default: 1)",
    )
    parser.add_argument(
        "--n-samples",
        type=int,
        default=4,
        help="Independent attempts per task (default: 4)",
    )
    parser.add_argument(
        "--n-concurrent",
        type=int,
        default=4,
        help="Maximum simultaneous attempts per task (default: 4)",
    )
    args = parser.parse_args()
    try:
        tasks = select_tasks(args.task, args.count)
    except ValueError as error:
        parser.error(str(error))
    if min(args.n_samples, args.n_concurrent) < 1:
        parser.error("--n-samples and --n-concurrent must be positive")
    _, output_dir = paths.next_round()
    if output_dir.exists() or output_dir.is_symlink():
        parser.error(f"Output directory already exists: {output_dir}")

    with urlopen("http://127.0.0.1:8000/v1/models", timeout=10) as response:
        models = json.load(response)["data"]
    if not any(m["id"] == "bloom" and Path(m["root"]) == paths.MODEL for m in models):
        raise RuntimeError(f"Restart Berth with {paths.MODEL} before collecting")

    harbor_dir = Path(__file__).resolve().parent
    jobs_dir = harbor_dir.parent / "output/harbor-jobs"
    env = {
        **os.environ,
        "PYTHONPATH": str(harbor_dir / "bloom-dsh"),
        "OPENAI_API_KEY": "bloom-local",
    }
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    # Stage beside the destination so a single rename publishes the entire batch.
    with tempfile.TemporaryDirectory(dir=output_dir.parent) as tmp:
        batch_dir = Path(tmp) / "batch"
        batch_dir.mkdir()
        session_ids = set()
        for name, spec in tasks:
            if isinstance(spec, Path):
                task_dir = spec
            else:
                task_dir = Path(tmp) / name
                catalog.write_task(task_dir, name, spec)
            group = f"{name}-{uuid4().hex}"
            cmd = [
                str(Path(sys.executable).with_name("harbor")),
                "run",
                "--path",
                str(task_dir),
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
            print(f"[{name}] Harbor job: {jobs_dir / group}", flush=True)
            result = subprocess.run(cmd, check=False, env=env)
            if result.returncode:
                raise SystemExit(result.returncode)
            collect_job(jobs_dir / group, name, args, batch_dir, session_ids)

        batch_dir.rename(output_dir)
        print(f"Saved {len(session_ids)} trajectories to {output_dir}")


if __name__ == "__main__":
    main()

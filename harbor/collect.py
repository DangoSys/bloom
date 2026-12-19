"""Collect a batch of verified Ball trajectories with Harbor."""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote
from uuid import uuid4

from tasks.ball import catalog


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
            "model": args.model,
            "session_id": sid,
            "reward": reward,
        }
        with (batch_dir / "scores.jsonl").open("a", encoding="utf-8") as scores:
            scores.write(json.dumps(record, ensure_ascii=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="Qwen4-35B-A3B-SFT")
    parser.add_argument("--base-url", default="http://172.17.0.1:8000/v1")
    parser.add_argument(
        "--output-dir", required=True, type=Path, help="New directory for this batch"
    )
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--count", type=int)
    parser.add_argument("--n-samples", type=int, default=4)
    parser.add_argument("--n-concurrent", type=int, default=4)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Resolve Harbor config without starting Docker",
    )
    args = parser.parse_args()
    if not args.model.strip() or not args.base_url.strip():
        parser.error("--model and --base-url must be nonempty")
    task_count = len(catalog.TASKS)
    end = task_count if args.count is None else args.start + args.count
    if not 0 <= args.start < end <= task_count:
        parser.error(f"Select a nonempty range within the {task_count} tasks")
    if min(args.n_samples, args.n_concurrent) < 1:
        parser.error("--n-samples and --n-concurrent must be positive")
    if args.output_dir.exists():
        parser.error(f"Output directory already exists: {args.output_dir}")

    harbor_dir = Path(__file__).resolve().parent
    jobs_dir = harbor_dir.parent / "output/harbor-jobs"
    env = {
        **os.environ,
        "PYTHONPATH": str(harbor_dir / "bloom-dsh"),
        "OPENAI_API_KEY": "bloom-local",
    }
    if not args.dry_run:
        args.output_dir.parent.mkdir(parents=True, exist_ok=True)
    # Stage beside the destination so a single rename publishes the entire batch.
    with tempfile.TemporaryDirectory(
        dir=None if args.dry_run else args.output_dir.parent
    ) as tmp:
        batch_dir = Path(tmp) / "batch"
        batch_dir.mkdir()
        session_ids = set()
        for name, spec in catalog.TASKS[args.start : end]:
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
                f"openai/{args.model}",
                "--base-url",
                args.base_url,
                "--ak",
                "context_window=131072",
                "--ak",
                "max_tokens=8192",
                "--n-samples",
                str(args.n_samples),
                "--n-concurrent",
                str(args.n_concurrent),
            ]
            if args.dry_run:
                cmd.append("--print-config")
            print(f"[{name}] Harbor job: {jobs_dir / group}", flush=True)
            result = subprocess.run(cmd, check=False, env=env)
            if result.returncode:
                raise SystemExit(result.returncode)
            if not args.dry_run:
                collect_job(jobs_dir / group, name, args, batch_dir, session_ids)

        if not args.dry_run:
            batch_dir.rename(args.output_dir)
            print(f"Saved {len(session_ids)} trajectories to {args.output_dir}")


if __name__ == "__main__":
    main()

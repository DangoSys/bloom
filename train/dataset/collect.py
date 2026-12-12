"""Harbor-native trajectory collector for train/dataset/<task>/tasks.py."""

import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def _load_task_module(task_name):
    path = Path(__file__).resolve().parent / task_name / "tasks.py"
    spec = importlib.util.spec_from_file_location(f"bloom_task_{task_name}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _first_session_id(trace_path):
    for line in trace_path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            sid = json.loads(line).get("sessionId")
            if sid:
                return sid
        except json.JSONDecodeError:
            continue
    return None


def _run_task(repo_root, task_name, mod, name, spec, args, out_dir):
    template_dir = repo_root / "harbor/tasks" / task_name
    harbor_bin = Path(sys.executable).with_name("harbor")
    env = os.environ.copy()
    env["PYTHONPATH"] = (
        f"{repo_root / 'harbor'}:{env['PYTHONPATH']}"
        if env.get("PYTHONPATH")
        else str(repo_root / "harbor")
    )
    env["BLOOM_BALL_NAME"] = name

    with tempfile.TemporaryDirectory(prefix=f"bloom-harbor-{name}-") as tmp:
        tmp_path = Path(tmp)
        task_dir = tmp_path / name
        jobs_dir = tmp_path / "jobs"
        shutil.copytree(template_dir, task_dir)
        (task_dir / "instruction.md").write_text(
            mod.render_prompt(name, spec), encoding="utf-8"
        )
        toml_path = task_dir / "task.toml"
        toml_text = toml_path.read_text(encoding="utf-8")
        toml_text = toml_text.replace(
            'BLOOM_BALL_NAME = "${BLOOM_BALL_NAME:-vec_add_i16}"',
            f'BLOOM_BALL_NAME = "{name}"',
        )
        if args.timeout:
            toml_text = toml_text.replace(
                "timeout_sec = 1800.0", f"timeout_sec = {float(args.timeout)}"
            )
        toml_path.write_text(toml_text, encoding="utf-8")

        cmd = [
            str(harbor_bin),
            "run",
            "--path",
            str(task_dir),
            "--agent",
            "dsh_agent:DshAgent",
            "--model",
            args.model,
            "--n-samples",
            str(args.n_samples),
            "--n-concurrent",
            str(args.n_concurrent),
            "-o",
            str(jobs_dir),
        ]
        subprocess.run(cmd, env=env, check=False)

        out_dir.mkdir(parents=True, exist_ok=True)
        scores_path = out_dir / "scores.jsonl"
        for trial_dir in sorted(jobs_dir.glob("*/*")):
            if not trial_dir.is_dir():
                continue
            reward_file = trial_dir / "verifier/reward.txt"
            reward = (
                float(reward_file.read_text().strip()) if reward_file.is_file() else 0.0
            )
            for trace in sorted((trial_dir / "agent/traces").glob("*.jsonl")):
                dst = out_dir / trace.name
                shutil.copy2(trace, dst)
                sid = _first_session_id(dst)
                if args.source == "bloom" and sid:
                    record = {
                        "group": name,
                        "ball": name,
                        "session_id": sid,
                        "reward": reward,
                    }
                    with scores_path.open("a", encoding="utf-8") as handle:
                        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
                print(
                    f"[{task_name}/{name}] trace={dst.name} reward={reward:.2f}",
                    flush=True,
                )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--task", required=True, help="task subdir under train/dataset/ (e.g. ball)"
    )
    parser.add_argument("--source", choices=("bloom", "teacher"), default="bloom")
    parser.add_argument("--model", default="Qwen4-35B-A3B-SFT")
    parser.add_argument("--count", type=int, default=None)
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--n-samples", type=int, default=1)
    parser.add_argument("--n-concurrent", type=int, default=4)
    parser.add_argument("--timeout", type=int, default=None)
    args = parser.parse_args()

    here = Path(__file__).resolve().parent
    repo_root = here.parents[1]
    mod = _load_task_module(args.task)
    out_dir = (
        repo_root / "train/online/rollouts"
        if args.source == "bloom"
        else here / args.task / "output"
    )
    selected = (
        mod.TASKS[args.start : args.start + args.count]
        if args.count
        else mod.TASKS[args.start :]
    )
    for name, spec in selected:
        _run_task(repo_root, args.task, mod, name, spec, args, out_dir)


if __name__ == "__main__":
    main()

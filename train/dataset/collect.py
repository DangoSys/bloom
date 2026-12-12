"""Harbor-native rollout collector for train/dataset/ball/tasks.py."""

import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def _load_ball_tasks():
    path = Path(__file__).resolve().parent / "ball/tasks.py"
    spec = importlib.util.spec_from_file_location("bloom_task_ball", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _first_session_id(trace_path):
    first_line = trace_path.read_text(encoding="utf-8").splitlines()[0]
    return json.loads(first_line)["sessionId"]


def _run_task(repo_root, mod, name, spec, args, out_dir):
    template_dir = repo_root / "harbor/tasks/ball"
    harbor_bin = Path(sys.executable).with_name("harbor")
    env = {**os.environ, "PYTHONPATH": str(repo_root / "harbor")}

    with tempfile.TemporaryDirectory(prefix=f"bloom-harbor-{name}-") as tmp:
        tmp_path = Path(tmp)
        task_dir = tmp_path / name
        jobs_dir = tmp_path / "jobs"
        shutil.copytree(template_dir, task_dir)
        (task_dir / "instruction.md").write_text(
            mod.render_prompt(name, spec), encoding="utf-8"
        )
        test_sh = task_dir / "tests/test.sh"
        test_sh.write_text(
            test_sh.read_text(encoding="utf-8").replace(
                'ball="vec_add_i16"', f'ball="{name}"'
            ),
            encoding="utf-8",
        )

        subprocess.run(
            [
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
            ],
            env=env,
            check=True,
        )

        out_dir.mkdir(parents=True, exist_ok=True)
        scores_path = out_dir / "scores.jsonl"
        for trial_dir in sorted(p for p in jobs_dir.glob("*/*") if p.is_dir()):
            reward = float((trial_dir / "verifier/reward.txt").read_text().strip())
            for trace in sorted((trial_dir / "agent/traces").glob("*.jsonl")):
                dst = out_dir / trace.name
                shutil.copy2(trace, dst)
                record = {
                    "group": name,
                    "ball": name,
                    "session_id": _first_session_id(dst),
                    "reward": reward,
                }
                with scores_path.open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(record, ensure_ascii=False) + "\n")
                print(f"[ball/{name}] trace={dst.name} reward={reward:.2f}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="Qwen4-35B-A3B-SFT")
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--count", type=int, default=None)
    parser.add_argument("--n-samples", type=int, default=4)
    parser.add_argument("--n-concurrent", type=int, default=4)
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[2]
    mod = _load_ball_tasks()
    out_dir = repo_root / "train/online/rollouts"
    selected = (
        mod.TASKS[args.start : args.start + args.count]
        if args.count
        else mod.TASKS[args.start :]
    )
    for name, spec in selected:
        _run_task(repo_root, mod, name, spec, args, out_dir)


if __name__ == "__main__":
    main()

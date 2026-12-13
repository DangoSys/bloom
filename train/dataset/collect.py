"""Harbor-native rollout collector for train/dataset/ball/tasks.py."""

import argparse
from datetime import datetime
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


def _run_task(repo_root, mod, name, spec, args, out_dir):
    template_dir = repo_root / "harbor/tasks/ball"
    harbor_bin = Path(sys.executable).with_name("harbor")
    env = {**os.environ, "OPENAI_API_KEY": "bloom-local"}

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
                "deepseek-harness",
                "--model",
                f"openai/{args.model}",
                "--base-url",
                "http://172.17.0.1:8000/v1",
                "--ak",
                "skip_install=true",
                "--ak",
                "context_window=131072",
                "--ak",
                "max_tokens=8192",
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
        ts = datetime.now().strftime("%Y%m%d-%H%M%S")
        for trial_dir in sorted(p for p in jobs_dir.glob("*/*") if p.is_dir()):
            reward = float((trial_dir / "verifier/reward.txt").read_text().strip())
            traj_src = trial_dir / "agent/trajectory.json"
            sid = json.loads(traj_src.read_text(encoding="utf-8"))["session_id"]
            dst = out_dir / f"{ts}-{sid}.json"
            shutil.copy2(traj_src, dst)
            record = {"group": name, "ball": name, "session_id": sid, "reward": reward}
            with scores_path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            print(
                f"[ball/{name}] trajectory={dst.name} reward={reward:.2f}", flush=True
            )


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

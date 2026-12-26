"""Checks that every task is fair before you spend money on it. Provided for you.

  uv run python -m evals.validate_tasks                (runs locally: these are your own files, not the model's)
  uv run python -m evals.validate_tasks final-tasks    (checks another folder)

For each task:
  null test    the untouched repo must FAIL the hidden tests, or the task is already solved
  oracle test  repo + solution/ must PASS them, or nobody can solve it
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def hidden_tests(task: Path, with_solution: bool) -> tuple[int, str]:
    tests = json.loads((task / "task.json").read_text()).get("tests", [])
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "work"
        shutil.copytree(task / "repo", work)
        if with_solution:
            shutil.copytree(task / "solution", work, dirs_exist_ok=True)
        shutil.copytree(task / "hidden", work, dirs_exist_ok=True)
        r = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--rootdir", str(work), *tests],
            cwd=work, capture_output=True, text=True, timeout=180,
        )
        return r.returncode, r.stdout + r.stderr


def main(folder: str = "tasks") -> int:
    bad = 0
    tasks = sorted(p for p in (ROOT / folder).iterdir() if p.is_dir())
    for task in tasks:
        problems = []
        meta = json.loads((task / "task.json").read_text())
        for key in ("prompt", "tags"):
            if not meta.get(key):
                problems.append(f"task.json has no {key}")
        code, out = hidden_tests(task, with_solution=False)
        # pytest exits 1 when tests ran and some failed. Anything else means the tests never really ran.
        if code != 1:
            problems.append(f"null test: expected failing tests (exit 1), got exit {code}\n{out}")
        code, out = hidden_tests(task, with_solution=True)
        if code != 0:
            problems.append(f"oracle test: the solution does not pass (exit {code})\n{out}")
        print(("BAD  " if problems else "ok   ") + task.name)
        for p in problems:
            print("     " + p.replace("\n", "\n     "))
        bad += bool(problems)
    print(f"{len(tasks) - bad} of {len(tasks)} tasks are fair")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:2]))

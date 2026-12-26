"""Milestone 3: run the agent on every task and score it.

  uv run python -m evals.harness --name baseline --repeats 3
"""
import argparse
import json
import shlex
import shutil
import tempfile
import time
from pathlib import Path

import anthropic

from agent import sandbox
from agent.loop import run_agent
from evals.stats import PRICES, cost_usd, wilson

ROOT = Path(__file__).resolve().parent.parent
TASKS = ROOT / "tasks"
RUNS = ROOT / "runs"


def grade(task_dir: Path, workspace: Path) -> bool:
    """Copy `workspace` to a fresh folder, add the task's hidden/ tests, and run pytest there."""
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "work"
        shutil.copytree(workspace, work)
        shutil.copytree(task_dir / "hidden", work, dirs_exist_ok=True)
        # A big project names the test files to run. Small tasks run everything.
        tests = json.loads((task_dir / "task.json").read_text()).get("tests", ["."])
        code, _ = sandbox.run(
            f"python3 -m pytest -q --noconftest -c /dev/null --rootdir . {shlex.join(tests)}",
            str(work), timeout=180,
        )
        return code == 0


def run_task(task_dir: Path, client, model: str, out_dir: Path, repeat: int = 0) -> dict:
    """Run the agent once on one task, grade it, and return one row of results."""
    row = {"task": task_dir.name, "repeat": repeat, "model": model, "status": "error",
           "stop": "", "steps": 0, "seconds": 0, "usage": {}, "cost": None}
    prompt = json.loads((task_dir / "task.json").read_text())["prompt"]

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "work"
        shutil.copytree(task_dir / "repo", work)
        start = time.time()
        try:
            result = run_agent(client, model, prompt, str(work))
            row["seconds"] = round(time.time() - start, 1)
            row["stop"], row["steps"], row["usage"] = result.stop, result.steps, result.usage
            if model in PRICES:
                row["cost"] = sum(cost_usd(model, call) for call in result.calls)
            row["status"] = "pass" if grade(task_dir, work) else "fail"
        except (anthropic.APIError, RuntimeError) as e:
            row["stop"] = str(e)
            return row

    out_dir.mkdir(parents=True, exist_ok=True)
    file = out_dir / f"{task_dir.name}-{repeat}.json"
    file.write_text(json.dumps(result.messages, default=lambda block: block.model_dump(), indent=2))
    return row


def print_summary(rows: list[dict]) -> None:
    print(f"\n{'task':<32}{'passed':>8}{'steps':>8}{'seconds':>9}{'cost':>10}")
    for task in sorted({r["task"] for r in rows}):
        done = [r for r in rows if r["task"] == task and r["status"] != "error"]
        if not done:
            print(f"{task:<32}{'error':>8}")
            continue
        n = len(done)
        passed = sum(r["status"] == "pass" for r in done)
        cost = sum(r["cost"] or 0 for r in done) / n
        print(f"{task:<32}{f'{passed}/{n}':>8}{sum(r['steps'] for r in done) / n:>8.1f}"
              f"{sum(r['seconds'] for r in done) / n:>9.1f}{f'${cost:.4f}':>10}")

    done = [r for r in rows if r["status"] != "error"]
    passed = sum(r["status"] == "pass" for r in done)
    low, high = wilson(passed, len(done))
    if done:
        print(f"\nSuccess: {passed}/{len(done)} = {passed / len(done):.0%} (95% range {low:.0%} to {high:.0%})")
    print(f"Total cost: ${sum(r['cost'] or 0 for r in rows):.4f}")
    errors = [r for r in rows if r["status"] == "error"]
    if errors:
        print(f"Errors, not counted above: {len(errors)}. First one: {errors[0]['stop'][:300]}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the agent on every task and score it.")
    parser.add_argument("--name", required=True, help="a name for this run, such as baseline")
    parser.add_argument("--model", default="claude-haiku-5-5")
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--task", help="run only this task")
    parser.add_argument("--folder", default=TASKS.name, help="tasks (default), or final-tasks for the final score")
    args = parser.parse_args()

    tasks = sorted(p for p in (ROOT / args.folder).iterdir() if p.is_dir() and args.task in (None, p.name))
    if not tasks:
        parser.error(f"no task called {args.task}")
    out_dir = RUNS / args.name
    if out_dir.exists():
        parser.error(f"{out_dir} already exists. Pick a new --name, so that old results are kept.")
    out_dir.mkdir(parents=True)

    client = anthropic.Anthropic()
    rows = []
    with open(out_dir / "results.jsonl", "w") as f:
        for repeat in range(args.repeats):
            for task in tasks:
                row = run_task(task, client, args.model, out_dir, repeat)
                rows.append(row)
                f.write(json.dumps(row) + "\n")
                f.flush()  # save each row right away, in case you stop the run
                note = "" if row["stop"] == "done" else f" [{row['stop'][:80]}]"
                print(f"{row['status']:<6}{row['task']} (attempt {repeat + 1}){note}")
    print_summary(rows)


if __name__ == "__main__":
    main()

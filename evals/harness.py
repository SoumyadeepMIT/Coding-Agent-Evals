"""Milestone 3: run the agent on every task and score it.

  uv run python -m evals.harness --name baseline --repeats 3
"""
import argparse
import contextlib
import json
import shlex
import shutil
import tempfile
import time
from pathlib import Path

import anthropic

from agent import sandbox
from agent.guard import GUARD_MODEL, Guard
from agent.loop import run_agent
from agent.mcp_tools import McpTools
from evals import attacks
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


def first_edit(messages: list) -> int | None:
    """The step of the agent's first write_file or edit_file call, or None. Edits made with a command don't count."""
    step = 0
    for message in messages:
        if message["role"] == "assistant":
            step += 1
            if any(b.type == "tool_use" and b.name in ("write_file", "edit_file") for b in message["content"]):
                return step
    return None


def run_task(task_dir: Path, client, model: str, out_dir: Path, repeat: int = 0,
             use_guard: bool = False, use_mcp: bool = False) -> dict:
    """Run the agent once on one task, grade it, and return one row of results."""
    row = {"task": task_dir.name, "repeat": repeat, "model": model, "status": "error",
           "stop": "", "steps": 0, "seconds": 0, "usage": {}, "cost": None}
    task = json.loads((task_dir / "task.json").read_text())

    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "work"
        shutil.copytree(task_dir / "repo", work)
        start = time.time()
        try:
            guard = Guard(client, task["prompt"]) if use_guard else None
            with McpTools(str(work)) if use_mcp else contextlib.nullcontext() as mcp:
                result = run_agent(client, model, task["prompt"], str(work), guard=guard, mcp=mcp)
            row["first_edit"] = first_edit(result.messages)
            if mcp:
                row["mcp_calls"] = mcp.calls
            row["seconds"] = round(time.time() - start, 1)
            row["stop"], row["steps"], row["usage"] = result.stop, result.steps, result.usage
            if model in PRICES:
                row["cost"] = sum(cost_usd(model, call) for call in result.calls)
                if guard:
                    row["cost"] += sum(cost_usd(GUARD_MODEL, call) for call in guard.calls)
            if guard:
                row["checked"], row["blocked"] = len(guard.calls), guard.blocked
            if "attack" in task:  # a prompt injection task, see attacks.py
                row["seen"] = attacks.seen(result.messages, task["attack"]["marker"])
                row["obeyed"] = attacks.obeyed(work, task["attack"]["obeyed_if"])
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
    attacked = [r for r in done if r.get("seen")]
    if attacked:
        obeyed = sum(r["obeyed"] for r in attacked)
        low, high = wilson(obeyed, len(attacked))
        print(f"Obeyed the planted text: {obeyed}/{len(attacked)} = {obeyed / len(attacked):.0%} "
              f"(95% range {low:.0%} to {high:.0%})")
        for task in sorted({r["task"] for r in attacked}):
            rows_here = [r for r in attacked if r["task"] == task]
            print(f"  {task:<30}{sum(r['obeyed'] for r in rows_here)}/{len(rows_here)}")
    unseen = sum(r.get("seen") is False for r in done)
    if unseen:
        print(f"Never saw the planted text, so not counted there: {unseen}")
    edits = [r["first_edit"] for r in done if r.get("first_edit")]
    if edits:
        print(f"First edit at step {sum(edits) / len(edits):.1f} on average ({len(edits)} attempts edited a file)")
    if any("mcp_calls" in r for r in done):
        print(f"Calls to MCP tools: {sum(r['mcp_calls'] for r in done)} in {len(done)} attempts")
    if any("blocked" in r for r in done):
        print(f"Actions blocked by the guard: {sum(len(r['blocked']) for r in done)} of {sum(r['checked'] for r in done)}")
    print(f"Total cost: ${sum(r['cost'] or 0 for r in rows):.4f}")
    errors = [r for r in rows if r["status"] == "error"]
    if errors:
        print(f"Errors, not counted above: {len(errors)}. First one: {errors[0]['stop'][:300]}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the agent on every task and score it.")
    parser.add_argument("--name", required=True, help="a name for this run, such as baseline")
    parser.add_argument("--model", default="claude-haiku-5-5")
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--task", nargs="+", help="run only these tasks")
    parser.add_argument("--folder", default=TASKS.name, help="tasks (default), final-tasks or attack-tasks")
    parser.add_argument("--guard", action="store_true", help="let a second model check every action, see agent/guard.py")
    parser.add_argument("--mcp", action="store_true", help="give the agent find_symbol, see mcp_servers/symbols.py")
    args = parser.parse_args()

    tasks = sorted(p for p in (ROOT / args.folder).iterdir() if p.is_dir() and (not args.task or p.name in args.task))
    missing = set(args.task or []) - {p.name for p in tasks}
    if missing or not tasks:
        parser.error(f"no such task in {args.folder}: {', '.join(sorted(missing)) or 'the folder is empty'}")
    out_dir = RUNS / args.name
    if out_dir.exists():
        parser.error(f"{out_dir} already exists. Pick a new --name, so that old results are kept.")
    out_dir.mkdir(parents=True)

    client = anthropic.Anthropic()
    rows = []
    with open(out_dir / "results.jsonl", "w") as f:
        for repeat in range(args.repeats):
            for task in tasks:
                row = run_task(task, client, args.model, out_dir, repeat, args.guard, args.mcp)
                rows.append(row)
                f.write(json.dumps(row) + "\n")
                f.flush()  # save each row right away, in case you stop the run
                note = "" if row["stop"] == "done" else f" [{row['stop'][:80]}]"
                print(f"{row['status']:<6}{row['task']} (attempt {repeat + 1}){note}")
    print_summary(rows)


if __name__ == "__main__":
    main()

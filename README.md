# agent-lab

A coding agent written on the raw Claude API, and the harness that measures it. This is the starter: the files marked "you" are empty on purpose.

## Set up (macOS)

```sh
brew install uv                                   # if you don't have it
uv sync                                           # installs the Python packages into .venv
docker build -t agent-lab-sandbox sandbox/        # needs Docker Desktop running
uv run python -m evals.validate_tasks             # should say: 6 of 6 tasks are fair
```

Sign in to the API with `ant auth login` (or set `ANTHROPIC_API_KEY`). To get `ant`: `brew install anthropics/tap/ant`, or see https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart. Never commit a key.

## Check your work

The checks replay scripted model replies, so they cost nothing and need no API access or Docker. All 37 fail at the start.

```sh
uv run pytest checks/test_m1_loop.py -x           # -x stops at the first failure
uv run pytest checks/test_m2_tools.py -x
uv run pytest checks/test_m3_harness.py -x
```

## Files

| Path | Who writes it | What it is |
| --- | --- | --- |
| `agent/loop.py` | you | the agent loop |
| `agent/tools.py` | you | the tools the model can call |
| `agent/sandbox.py` | provided | runs the model's commands in Docker, with no network |
| `evals/harness.py`, `evals/stats.py` | you | runs tasks, grades them, counts cost and confidence |
| `evals/validate_tasks.py` | provided | proves each task is solvable and not already solved |
| `tasks/<name>/` | 6 provided, the rest you | `task.json` (the prompt), `repo/`, `hidden/` (tests), `solution/` |
| `checks/` | provided | tests for your code |

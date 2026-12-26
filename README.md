# agent-lab

A coding agent written from scratch on the Claude API, and an evaluation harness that measures how well it works. It uses no agent framework: the tool loop, the tools, the grading and the statistics are plain Python.

Give the agent a small repo and a user's complaint. It explores the code, edits files and runs commands in a sandbox. The harness then grades the result with hidden tests that the agent never sees.

```
$ uv run python -m evals.harness --name first-run

task                        passed   steps  seconds
bill-split-cents               1/1     5.0      8.7
build-order-diamond            1/1     4.0      7.0
cache-evicts-hot-items         1/1     4.0      7.3
calendar-free-time             1/1     5.0      7.0
csv-nicknames                  1/1     5.0      8.4
settings-leak                  1/1     5.0      8.5

Success: 6/6 = 100% (95% range 61% to 100%)
```

*Claude Haiku 5.5, one attempt per task, December 23, 2026.* These six starter tasks are easy. The other 19 are harder, and most of them are real bugs from open-source projects.

## Results

| | Tasks | Passed | 95% interval |
| --- | --- | --- | --- |
| Development tasks, baseline | 17 | 39/51 (76%) | 63% to 86% |
| Held-out tasks, first version | 8 | 29/40 (73%) | 57% to 84% |
| Held-out tasks, best version | 8 | 30/40 (75%) | 60% to 86% |

*Claude Haiku 5.5, December 2026. A held-out run of 40 attempts cost about $1.*

I ran six experiments: tool descriptions, a higher step limit, two system prompts, more thinking and a larger model. Only the better tool description was kept, and it made no measurable difference on held-out tasks. The failures were more useful than the scores:

- **The agent tests the cases it thinks of.** The bugs it misses are in the cases it does not think of.
- **It can break working behaviour without noticing.** On one task, four of five attempts fixed the reported bug but broke something else.

[EXPERIMENTS.md](EXPERIMENTS.md) has every experiment, including the ones that failed.

## How it works

**The agent** (`agent/`)

1. Send the conversation and the tool definitions to the model.
2. If the model asks for tools, run them and send back all the results in one message.
3. Repeat until the model stops asking, or the step limit is reached.

| Tool | What it does |
| --- | --- |
| `list_files`, `read_file` | Explore the repo |
| `write_file` | Create or overwrite a file |
| `edit_file` | Replace one exact piece of text; refuses if it matches zero or several places |
| `run_command` | Run a shell command in the sandbox |

**The harness** (`evals/`)

1. Copy the task's repo to a temporary folder and run the agent on it.
2. Copy the result to a second folder, add the hidden tests, and run them.
3. Record pass, fail or error, with steps, time, tokens and cost, and save the full conversation.

## Design choices

- **Grade the result, not the claim.** A task passes only if the hidden tests pass, whatever the agent says.
- **The agent can't switch the tests off.** Grading ignores any `conftest.py` or pytest settings that the agent leaves behind.
- **Errors aren't failures.** If the API or Docker breaks, the attempt is marked `error` and left out of the success rate.
- **Rates come with a range.** Success is reported with a 95% Wilson interval, because a few attempts prove little.
- **Cost is worked out per call.** The model's price depends on the size of each prompt, so summed tokens would give the wrong answer.
- **Model commands never run on the host.** Each one gets a throwaway Docker container with no network that can see only the task's folder. File tools reject paths and symlinks that lead outside it.

## Setup

You need [uv](https://docs.astral.sh/uv/), Docker, and Claude API access.

```sh
uv sync
docker build -t agent-lab-sandbox sandbox/
ant auth login   # or set ANTHROPIC_API_KEY
```

The [`ant` CLI](https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart) signs you in through the browser.

## Usage

```sh
uv run python -m evals.harness --name baseline --repeats 3              # every task, 3 times
uv run python -m evals.harness --name one-task --task csv-nicknames     # a single task
```

Results go to `runs/<name>/`: one line per attempt in `results.jsonl`, and one file per conversation. Runs use the API and cost money. One attempt at `csv-nicknames` cost $0.0018.

## Tests

```sh
uv run pytest                               # tests for the agent and harness; no API calls or Docker
uv run python -m evals.validate_tasks       # checks that every task is fair
```

The tests replay scripted model replies. `validate_tasks` checks that each task's hidden tests fail on the original repo and pass with the reference solution.

## Adding a task

```
tasks/<name>/
  task.json     the user's complaint (prompt) and tags
  repo/         the code with the bug
  hidden/       tests the agent never sees
  solution/     the corrected files
```

Describe the symptom in the prompt, not the cause or the file.

## Roadmap

- [x] Agent loop, file tools and sandboxed commands
- [x] Harness with hidden tests, cost tracking and confidence intervals
- [x] 25 tasks: 17 for development, 8 kept apart for the final score
- [x] Six logged experiments and a final score on held-out tasks ([EXPERIMENTS.md](EXPERIMENTS.md))
- [ ] Prompt caching, an MCP code-search tool and prompt-injection tests
- [ ] Results on a public benchmark

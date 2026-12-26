# Experiments

Model: `claude-haiku-5-5`. Each task is attempted 3 times. An attempt passes only if all hidden tests pass.

## Baseline (24 December 2026)

14 tasks, 42 attempts: **37 passed (88%, 95% interval 75% to 95%)**, $0.99 in total. 7 attempts used all 30 steps.

The three harder tasks were added on 25 December, 3 attempts each: **2/9 passed**, $0.65. All 9 used all 30 steps. They ran with the tool description from experiment 1.

All 17 development tasks together: **39/51 (76%, 95% interval 63% to 86%)**, $1.64.

## 1. Describe the sandbox in the `run_command` tool

**Question:** does the agent waste fewer steps if it knows about the 30-second limit, and that only files in the project folder are kept between commands?

**Tasks:** sqlglot, tomlkit, peewee, fonttools.

| | Baseline | Change |
|---|---|---|
| Passed | 8/12 | 11/12 |
| Used all 30 steps | 7/12 | 6/12 |
| Total steps | 322 | 326 |
| Time | 49 min | 41 min |
| Cost | $0.42 | $0.54 |

**Decision: keep.** The number of steps did not change, so the idea was wrong. The higher pass rate could be chance (Fisher's exact test, p = 0.32). SQLGlot attempts were 59% faster.

## 2. Raise the step limit from 30 to 60

**Question:** does the agent finish by itself, and pass more often, if it has more room?

**Tasks:** sqlglot, tomlkit. Both sides use the description from experiment 1.

| | 30 steps | 60 steps |
|---|---|---|
| Passed | 5/6 | 5/6 |
| Used all steps | 5/6 | 1/6 |
| Total steps | 178 | 233 |
| Time | 19 min | 26 min |
| Cost | $0.21 | $0.61 |

**Decision: go back to 30.** The agent finished by itself more often, but it did not pass more often, and it cost almost three times as much. One attempt cost $0.35, because long conversations pass 100,000 tokens, where the price per token is five times higher.

## 3. Ask the agent to try inputs it has not tried yet

**Question:** does it pass more often if the system prompt tells it to list untried kinds of input, and to run at least three of them before it finishes?

**Task:** sqlglot-outer-join-nulls, 10 attempts, 30 steps.

| | Earlier runs | New prompt |
|---|---|---|
| Passed | 7/14 | 5/10 |
| Cost per attempt | not compared | $0.028 |

The earlier runs mix several settings, so this is a rough comparison.

The new prompt was also run on three new, harder tasks, 3 attempts each: **0/9**, $0.39. 8 of the 9 used all 30 steps. A run with the old prompt was skipped: with 0/9 here, it could not show that the new prompt is better.

**Decision: go back to the old prompt.** Three failed attempts were replayed:

- `sqlalchemy-stale-after-update`: finished by itself. Its last message lists tuple comparisons with NULL as "still untried". That is one of the things it got wrong. The other is `%` with negative numbers.
- `sqlglot-nested-join-filters`: wrote its own random query generator and found 0 wrong results in 3,000 queries. The first table was always a plain table and never a subquery, so the second bug could not show up.
- `sqlalchemy-criteria-leak`: reproduced the bug without chained loader options, although the task mentions them. Chained options are what still fails.

One hidden test in `sqlglot-nested-join-filters` was removed after this run. It checked a crash that the task does not mention. The replayed attempt fails without it too. The other two attempts have not been checked.

## 4. A stronger model on the three harder tasks

**Question:** Haiku 5.5 passed none of these. Can a stronger model solve them with the same tools?

**Tasks:** the three harder tasks. Sonnet 5.6 had 1 attempt at each, and Haiku 5.5 had 3. December 25, 2026.

| | Haiku 5.5 (from experiment 3) | Sonnet 5.6 |
|---|---|---|
| Passed | 0/9 | 2/3 |
| Used all 30 steps | 8/9 | 0/3 |
| Cost per attempt | $0.04 | $0.59 |

Sonnet passed `sqlalchemy-criteria-leak` (22 steps) and `sqlglot-nested-join-filters` (23 steps). On `sqlalchemy-stale-after-update` it was cut off at step 6: one reply reached the limit of 32,000 output tokens before it had changed any file. So that fail shows the limit, not whether Sonnet can solve the task.

**What it shows:** at least two of the three tasks can be solved with this agent, so the tasks are fair but hard for Haiku. Three attempts are too few for a success rate.

**Decision: keep Haiku.** Sonnet costs about 14 times as much per attempt.

## 5. More thinking: effort high instead of medium

**Question:** does Haiku 5.5 pass more often if it thinks more before each step?

**Tasks:** the three harder tasks, 3 attempts each, and sqlglot-outer-join-nulls, 3 attempts.

| | Medium (default) | High |
|---|---|---|
| Harder tasks, passed | 2/9 | 0/9 |
| Harder tasks, output tokens per attempt | 52,000 | 68,000 |
| Harder tasks, cost | $0.65 | $1.19 |
| sqlglot-outer-join-nulls, passed | 7/14 (earlier runs, mixed settings) | 3/3 |

All 12 attempts with high effort used all 30 steps.

**Decision: go back to medium.** It cost almost twice as much and did not pass more often. The samples are too small to say that high effort is worse (Fisher's exact test on the harder tasks, p = 0.47). 3/3 on the SQLGlot task can be chance too.

**A cause worth trying next:** in three replayed Haiku attempts from experiment 3, the agent almost always sent one tool call per step (85 calls in 85 steps). Sonnet sent 84 calls in 51 steps in experiment 4. On `sqlalchemy-criteria-leak`, Haiku needed 14 steps of reading before its first edit, and it had no steps left to run the tests properly.

## 6. Tell the agent about the step limit, and to send calls together

**Question:** does the agent pass more often if it knows it has 30 replies, sends several tool calls in one reply, edits early, and keeps 10 replies for testing?

**Tasks:** the three harder tasks, 3 attempts each. Both sides use medium effort and the tool description from experiment 1.

| | Baseline | Change |
|---|---|---|
| Passed | 2/9 | 2/9 |
| Finished before step 30 | 0/9 | 3/9 (all 3 failed) |
| Total steps | 270 | 254 |
| Cost | $0.65 | $0.42 |

**Decision: drop.** It did not pass more often. In the first attempt at each task, the agent sent 102 calls in 84 steps, so it followed the instruction only a little. On `sqlalchemy-criteria-leak` it sent one call per step, and used all 30 steps to investigate without ever changing the code.

**The lower cost is not clear evidence.** Two baseline attempts cost $0.32 together, most likely because their prompts passed 100,000 tokens, where the price is five times higher. The other 7 cost $0.047 each, the same as the 9 attempts with the change ($0.046).

**What I learned:** running out of steps is not the main problem. Both passes used all 30 steps, and all three attempts that finished early were wrong. I replayed the first attempt at two tasks:

- `sqlglot-nested-join-filters`: the agent compared 37 query shapes with SQLite, reported that all of them were right, and still missed the case where the group comes last.
- `sqlalchemy-stale-after-update`: 29 of 168 hidden tests failed, on modulo, empty `IN` lists and tuples. The attempt from experiment 3 also failed 29, on modulo and tuples.

The agent tests the cases it thinks of, and the bugs are in the cases it does not think of.

## Final score on 8 unseen tasks (26 December 2026)

These tasks were kept apart and never used for tuning. Each version ran once, with 5 attempts per task. The versions differ only in the description of the `run_command` tool, because experiment 1 is the only change that was kept.

| Task | First version | Best version |
|---|---|---|
| coverage-xml-lines | 5/5 | 5/5 |
| markdown-emphasis-lost-text | 0/5 | 0/5 |
| packaging-group-errors | 5/5 | 5/5 |
| parse-date-fields | 4/5 | 5/5 |
| pyyaml-merge-keys | 3/5 | 1/5 |
| urllib3-proxy-redirects | 5/5 | 5/5 |
| wcwidth-wrap-colours | 2/5 | 4/5 |
| xlsxwriter-sheet-name-formulas | 5/5 | 5/5 |
| **Passed** | **29/40 (73%)** | **30/40 (75%)** |
| 95% interval | 57% to 84% | 60% to 86% |
| Total steps | 607 | 552 |
| Time | 71 min | 65 min |
| Cost | $0.99 | $0.96 |

**Result: no measurable improvement** (Fisher's exact test, p = 1.0). The best version used 9% fewer steps, but there is only one run of each, so that can be chance too. The gain in experiment 1 (8/12 to 11/12) did not show up on new tasks.

**A test was changed after the first of these runs.** The best version ran first and scored 29/40. All five `pyyaml-merge-keys` attempts had failed, and a replay showed that some checks asked for details the prompt never mentions: the order of the keys, and which of two equal keys (`1` and `true`) is kept. Those checks were removed, and the five saved answers were graded again: 1 of 5 passed, which gives 30/40. The first version ran with the changed test.

**Why the other four PyYAML attempts failed:** they fixed the reported problem but broke something that worked before. Two crash on keys that can't be hashed, with a custom loader. Two give the wrong value when a merged mapping contains the same key twice.

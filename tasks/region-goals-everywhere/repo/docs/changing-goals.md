# Ways to change goals

**One region:** `plan.set_goal(region, goal)`.

**Import:** `import_goals(plan, text)` reads a CSV file with the columns `region` and `goal`. Rows with an empty goal are skipped. Goals in a file count as set by a person. A file is one change: the rules apply to the plan with all of its rows in place, so the order of the rows makes no difference.

**Undo:** `plan.undo()` takes back the last change, and calling it again takes back the one before. Afterwards the plan behaves as if that change had never been made. Refused changes are not part of the history.

**Preview:** `preview(plan, region, goal)` returns the goals that a change would give. The plan itself is not affected in any way.

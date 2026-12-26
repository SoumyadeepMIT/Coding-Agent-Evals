# Where this task comes from

- Project: [SQLGlot](https://github.com/tobymao/sqlglot), MIT license, copyright Toby Mao. The license is in `repo/LICENSE`.
- `repo/`: release 30.40.0 from PyPI (10 December 2026).
- `solution/`: `merge_subqueries.py` and `pushdown_predicates.py` from release 30.41.0 (17 December 2026).
- `hidden/tests/test_nested_join_filters.py`: written for this benchmark. It runs about 800 queries in SQLite, before and after optimize(), and compares the rows. It needs SQLite 3.39 or newer.
- `hidden/tests/test_optimizer.py`: the project's own tests from 30.40.0, to catch things that break.

Changes to `repo/`: the changelog, the C extension and a few test files that need extra packages are left out. The remaining tests skip the cases that need DuckDB, pandas, pytz or python-dateutil.

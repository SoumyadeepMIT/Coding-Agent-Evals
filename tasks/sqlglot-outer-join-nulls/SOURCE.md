# Where this task comes from

- Project: [SQLGlot](https://github.com/tobymao/sqlglot), MIT license, copyright Toby Mao. The license is in `repo/LICENSE`.
- `repo/`: release 30.39.0 from PyPI (8 December 2026).
- `solution/`: `annotate_types.py` and `scope.py` from release 30.40.0 (10 December 2026), which fixed [issue 9542](https://github.com/tobymao/sqlglot/issues/9542) in [pull request 9545](https://github.com/tobymao/sqlglot/pull/9545).
- `hidden/tests/test_outer_join_nulls.py`: written for this benchmark. The example queries are adapted from the tests in that pull request. They run in SQLite instead of DuckDB, so the sandbox needs no extra packages.

Changes to `repo/`: the changelog, the C extension and a few test files that need extra packages are left out. The remaining tests skip the cases that need DuckDB, pandas, pytz or python-dateutil.

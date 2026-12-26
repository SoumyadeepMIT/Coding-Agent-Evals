# Where this task comes from

- Project: [SQLAlchemy](https://github.com/sqlalchemy/sqlalchemy), MIT license, copyright the SQLAlchemy authors and contributors. The license is in `repo/LICENSE`.
- `repo/`: release 2.1.9 from PyPI (16 November 2026).
- `solution/`: `evaluator.py` and `bulk_persistence.py` from release 2.1.10 (4 December 2026), which fixed [issue 13793](https://github.com/sqlalchemy/sqlalchemy/issues/13793).
- `hidden/checks/test_session_matches_database.py`: written for this benchmark. It compares objects with rows in SQLite. Some examples are adapted from the project's tests for that issue.

Changes to `repo/`: `lib/sqlalchemy` is moved to `sqlalchemy`, so that it can be imported without installing it, and `test/conftest.py` is changed to match. `typing_extensions.py` 4.16.0 is added, because SQLAlchemy needs it and the sandbox has no packages (its license is in `LICENSE.typing_extensions`). The docs, the examples and all tests except `test/orm` are left out. Two cases of `test_evaluate_dont_refresh_expired_objects` are removed, because they expect the old behaviour.

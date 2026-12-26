# Where this task comes from

- Project: [peewee](https://github.com/coleifer/peewee), MIT license, copyright Charles Leifer. The license is in `repo/LICENSE`.
- `repo/`: release 4.5.3 from PyPI (7 October 2026).
- `solution/`: `playhouse/migrate.py` with the SQLite changes from release 4.5.4 (22 December 2026), which fixed [issue 3131](https://github.com/coleifer/peewee/issues/3131). The MySQL and Postgres changes in that release are left out.
- `hidden/tests/test_sqlite_rebuild.py`: written for this benchmark. peewee's own migration tests are not in the PyPI release.

Changes to `repo/`: the changelog, the examples and the build files are left out.

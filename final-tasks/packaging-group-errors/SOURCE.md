# Where this task comes from

- Project: [packaging](https://github.com/pypa/packaging), Apache 2.0 or BSD license, copyright Donald Stufft and individual contributors. The licenses are in `repo/`.
- `repo/`: release 26.3 from PyPI (3 August 2026).
- `solution/`: the resolver class in `dependency_groups.py` from release 26.4 (23 November 2026, pull requests [1411](https://github.com/pypa/packaging/pull/1411), [1439](https://github.com/pypa/packaging/pull/1439), [1492](https://github.com/pypa/packaging/pull/1492) and [1519](https://github.com/pypa/packaging/pull/1519)).
- `hidden/tests/test_dependency_groups.py`: the project's own tests from 26.4, without three that check private methods.
- `hidden/tests/test_group_errors.py`: written for this benchmark. It makes random tables where the mistakes are known.

Changes to `repo/`: the changelog and documentation are left out. The package is at the top level instead of in `src/`. The pytest options and the tests that check private methods are removed.

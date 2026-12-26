# Where this task comes from

- Project: [tomlkit](https://github.com/python-poetry/tomlkit), MIT license, copyright Sébastien Eustace. The license is in `repo/LICENSE`.
- `repo/`: release 0.15.2 from PyPI (16 October 2026).
- `solution/`: `container.py` and `_utils.py` with four fixes from release 0.15.3 (24 November 2026): [675](https://github.com/python-poetry/tomlkit/issues/675), [699](https://github.com/python-poetry/tomlkit/pull/699), [702](https://github.com/python-poetry/tomlkit/pull/702) and [697](https://github.com/python-poetry/tomlkit/pull/697). The other changes in that release are left out.
- `hidden/tests/test_split_tables.py`: written for this benchmark. Some examples are adapted from the tests in those pull requests.
- The other files in `hidden/tests/`: the project's own tests from 0.15.2, to catch things that break. Some have one extra import line, so that they find their fixtures when conftest.py is not loaded.

Changes to `repo/`: the changelog and the large `toml-test` folder with its test file are left out.

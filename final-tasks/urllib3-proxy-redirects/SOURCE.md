# Where this task comes from

- Project: [urllib3](https://github.com/urllib3/urllib3), MIT license, copyright Andrey Petrov and contributors. The license is in `repo/LICENSE.txt`.
- `repo/`: release 2.8.0 from PyPI (15 September 2026).
- `solution/`: the parts of `poolmanager.py` and `connectionpool.py` from release 2.8.1 (15 December 2026) that fix [issue 5126](https://github.com/urllib3/urllib3/issues/5126).
- `hidden/checks/test_redirect_headers.py`: written for this benchmark. It runs a small proxy on the same computer and looks at the headers it gets. It doesn't use the internet.

Changes to `repo/`: the changelog, the documentation and the tests that need extra packages are left out. The package is at the top level instead of in `src/`. The pytest options are removed from `pyproject.toml`.

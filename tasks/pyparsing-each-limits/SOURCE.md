# Where this task comes from

- Project: [pyparsing](https://github.com/pyparsing/pyparsing), MIT license, copyright Paul McGuire. The license is in `repo/LICENSE`.
- `repo/`: release 3.3.3 from PyPI (20 September 2026).
- `solution/`: `core.py` with the new `Each` class from release 3.3.4 (16 December 2026), which fixed this in [pull request 715](https://github.com/pyparsing/pyparsing/pull/715). The other changes in that release are left out.
- `hidden/tests/test_each_limits.py`: written for this benchmark. Some examples are adapted from the tests in that pull request.
- `hidden/tests/test_unit.py`: the project's own tests from 3.3.3, to catch things that break. `test_unit_short.py` runs them once instead of six times.

Changes to `repo/`: the changelog and the docs are left out.

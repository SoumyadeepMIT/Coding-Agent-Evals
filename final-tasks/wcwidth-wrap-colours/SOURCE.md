# Where this task comes from

- Project: [wcwidth](https://github.com/jquast/wcwidth), MIT license, copyright Jeff Quast. The license is in `repo/LICENSE`.
- `repo/`: release 0.9.5 from PyPI (21 November 2026).
- `solution/`: `textwrap.py` from release 0.9.6 (3 December 2026, issue 332 and [pull request 335](https://github.com/jquast/wcwidth/pull/335)).
- `hidden/tests/test_textwrap.py`: the project's own tests from 0.9.6, with a small stand-in for a benchmark plugin.
- `hidden/tests/test_wrap_colours.py`: written for this benchmark. It wraps random texts with and without colour codes and compares the lines.

Changes to `repo/`: the C library, the documentation and the tests that need them are left out.

# Where this task comes from

- Project: [parse](https://github.com/r1chardj0n3s/parse), MIT license, copyright Richard Jones. The license is in `repo/LICENSE`.
- `repo/`: release 1.22.3 from PyPI (10 October 2026).
- `solution/`: `parse/__init__.py` from release 1.22.4 (20 October 2026). The first bug is [issue 262](https://github.com/r1chardj0n3s/parse/issues/262).
- `hidden/tests/test_date_fields.py`: written for this benchmark. It sets the current year itself, so it gives the same result in any year.
- The other files in `hidden/tests/`: the project's own tests from 1.22.4, without one for a change that the prompt doesn't mention.

Changes to `repo/`: the pytest options that need extra packages are removed from `pyproject.toml`.

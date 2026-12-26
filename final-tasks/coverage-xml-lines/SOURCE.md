# Where this task comes from

- Project: [Coverage.py](https://github.com/coveragepy/coveragepy), Apache 2.0 license, copyright Ned Batchelder and others. The license is in `repo/LICENSE.txt`, and `repo/NOTICE.txt` has the notice.
- `repo/`: release 7.17.5 from PyPI (23 November 2026).
- `solution/`: `xmlreport.py` from release 7.18.0 (29 November 2026, [issue 1291](https://github.com/coveragepy/coveragepy/issues/1291)), and the one line of `lcovreport.py` from that release that fixes the contexts.
- `hidden/checks/test_report_lines.py`: written for this benchmark. It writes the measured lines itself and compares the reports with them.

Changes to `repo/`: the C extension, the documentation and the project's tests, which need extra packages, are left out. The pytest options are removed from `pyproject.toml`.

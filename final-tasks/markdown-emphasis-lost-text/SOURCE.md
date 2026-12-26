# Where this task comes from

- Project: [Python-Markdown](https://github.com/Python-Markdown/markdown), BSD license, copyright the Python Markdown Project, Yuri Takhteyev, Waylan Limberg and Manfred Stienstra. The license is in `repo/LICENSE.md`.
- `repo/`: release 3.11.3 from PyPI (5 November 2026).
- `solution/`: `inlinepatterns.py` from release 3.11.4 (25 November 2026, [issue 1694](https://github.com/Python-Markdown/markdown/issues/1694)). It also has two unrelated speed-ups from that release.
- `hidden/tests/test_no_lost_text.py` and `emphasis_cases.json`: written for this benchmark. The expected output comes from another program, markdown-it-py 4.4.0, in its CommonMark mode. In the few lines where release 3.11.4 and CommonMark still differ, only the text is checked.
- `hidden/tests/test_syntax/inline/test_emphasis.py`: the project's own tests from 3.11.3, to catch things that break.

Changes to `repo/`: the changelog and documentation are left out, and `test_apis.py`, which needs PyYAML. One line is removed from the emphasis test, because its expected output had lost text too.

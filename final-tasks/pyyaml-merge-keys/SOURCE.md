# Where this task comes from

- Project: [PyYAML](https://github.com/yaml/pyyaml), MIT license, copyright Ingy döt Net and Kirill Simonov. The license is in `repo/LICENSE`.
- `repo/`: release 6.0.4 from PyPI (20 November 2026).
- `solution/`: `constructor.py` and `nodes.py` from release 6.0.5 (14 December 2026, [pull request 1018](https://github.com/yaml/pyyaml/pull/1018)), with one more fix. In 6.0.5, `<<: [*base, *child]` still gives the child's value for a key that both have, when child also merges base. The rule in the prompt says that base wins, so the solution here corrects that too.
- `hidden/tests/test_merge.py`: the project's own tests from 6.0.5, without two that check details the prompt doesn't mention.
- `hidden/tests/test_merge_reference.py`: written for this benchmark. It compares random documents with a small separate implementation of the rules.

Changes to `repo/`: only the Python code is kept, without the C extension, the changelog and the older test suite. The package is at the top level instead of in `lib/`.

# Where this task comes from

- Project: [fontTools](https://github.com/fonttools/fonttools), MIT license, copyright Just van Rossum and others. The license is in `repo/LICENSE`.
- `repo/`: release 4.68.0 from PyPI (27 October 2026).
- `solution/`: `builder.py` with the new `ClassPairPosSubtableBuilder` from release 4.69.0 (25 November 2026), which fixed [issue 2793](https://github.com/fonttools/fonttools/issues/2793) in [pull request 4381](https://github.com/fonttools/fonttools/pull/4381). The other changes in that release are left out.
- `hidden/Tests/otlLib/class_kerning_test.py`: written for this benchmark. It compiles feature code, reads the font back and looks up pairs the way a text shaper does.
- `hidden/Tests/otlLib/builder_test.py`: the project's own tests from 4.68.0, to catch things that break.

Changes to `repo/`: `Lib/fontTools` is moved to `fontTools`, so that it can be imported without installing it. The docs, the build files and all tests except `Tests/otlLib` and `Tests/feaLib` are left out.

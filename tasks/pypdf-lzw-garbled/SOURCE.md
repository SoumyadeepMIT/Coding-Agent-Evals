# Where this task comes from

- Project: [pypdf](https://github.com/py-pdf/pypdf), BSD 3-clause license, copyright Mathieu Fenniak and others. The license is in `repo/LICENSE`.
- `repo/`: release 7.3.1 from PyPI (8 December 2026).
- `solution/`: `filters.py` and `_predictors.py` with the fix from release 7.4.0 (14 December 2026), [number 4307](https://github.com/py-pdf/pypdf/pull/4307) in its changelog. The other changes in that release are left out.
- `hidden/tests/test_lzw_prediction.py`: written for this benchmark. It has its own small LZW and predictor encoders, so it does not trust the code that it tests.

Changes to `repo/`: the changelog, the sample files and the tests are left out, because the tests need extra packages and downloads. The pytest settings are removed from `pyproject.toml` for the same reason.

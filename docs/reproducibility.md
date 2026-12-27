# Reproducibility

## One command

```bash
python -m pip install -r requirements.txt
python healthcare_analysis.py
```

The run takes about 10-20 seconds on a laptop. It reads only `data/raw/`, checks the snapshot's
SHA-256, and rewrites `data/processed/` and `results/`. Two consecutive runs in the same environment
produced byte-identical console output, tables, PNG and SVG files.

## Tests

```bash
python -m pip install -r requirements-dev.txt
ruff check .
python -m pytest
```

32 tests cover loading and schema errors, suppressed-value preservation, numeric and date conversion,
duplicate detection, non-overlapping aggregation, reconciliation with published totals, proportional
mortality, correlations, partial periods, figure and table export, and agreement of the committed tables
with a fresh run. Several tests recalculate results from the raw text with the `csv` module only.
Behaviour tests on broken input use tiny artificial files that are built inside the tests and are never
used as findings.

## Where it was tested

| Environment | Pipeline | Tests | Lint |
|---|---|---|---|
| Linux, Python 3.13, pandas 3.1.2, numpy 2.5.5, matplotlib 3.11.2, seaborn 0.13.2 | passed | 32 passed | passed |
| Linux, Python 3.12, pandas 2.3.3, numpy 2.5.5, matplotlib 3.11.2, seaborn 0.13.2 | passed | 32 passed | - |
| Linux, Python 3.11, pandas 2.2.3, numpy 1.26.4, matplotlib 3.8.4, seaborn 0.13.2 | passed | 32 passed | - |
| Windows 11, Python 3.11.9, pandas 2.3.0 (author's PC, earlier single-script version) | passed | not run | - |
| GitHub Actions (Ubuntu and Windows, Python 3.11-3.13), [commit `c7c5fbc`](https://github.com/abuhurairahkhan1997-wq/cdc-respiratory-mortality-analysis/actions/runs/50548925759), 19 December 2026 | passed | passed | passed |
| macOS | not tested | | |

Numerical tables agree across these environments. Image files are not expected to be byte-identical
across Matplotlib versions or systems with different fonts, so figures are compared through their data tables, not their pixels.

## Line endings

`.gitattributes` marks `data/raw/*.csv` as binary. Without it, Git on Windows (with `core.autocrlf`) would rewrite the file's line endings and the SHA-256 check would stop the run. This was confirmed by committing and cloning with `core.autocrlf=true`: with the attribute the checksum is unchanged.

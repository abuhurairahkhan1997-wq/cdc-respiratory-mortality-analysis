# Changelog

## 1.0.0 - initial public release

- Modular package in `src/` with one entry point, `python healthcare_analysis.py`.
- Raw CDC snapshot kept read-only in `data/raw/` and checked by SHA-256 before every run.
- Eight data quality checks, a cleaning log and reconciliation with published totals, written to `results/quality_control/`.
- Six analytical questions and seven exploratory sensitivity analyses, written to `results/tables/`.
- Eight figures as 300 dpi PNG and SVG, each with its plotted numbers as CSV and a caption in `results/figures/captions.md`.
- Corrected terminology: CDC's pneumonia count excludes deaths that also involved influenza, so Question 6 reports "pneumonia (excluding influenza)".
- Automated tests (pytest) with independent recalculation from the raw text, and a GitHub Actions workflow.
- `.gitattributes` keeps the raw CSV byte-for-byte on Windows, so the checksum check passes after cloning.

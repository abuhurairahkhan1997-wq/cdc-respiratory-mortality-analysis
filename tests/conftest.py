"""Shared fixtures.

Two kinds of data are used:

* the real CDC snapshot in data/raw/, for every test of an analytical result;
* tiny artificial CSV files, built here and clearly labelled, only to test how the
  code behaves with broken input. They are never used as research findings.
"""

import contextlib
import csv
import io
from pathlib import Path

import matplotlib
import pytest

matplotlib.use("Agg")

from src.analysis import analyse  # noqa: E402
from src.config import COLUMN_NAMES, DATA_FILE  # noqa: E402
from src.data_loading import load_data  # noqa: E402
from src.data_quality import assess_quality  # noqa: E402
from src.preprocessing import clean_data  # noqa: E402
from src.sensitivity import run_sensitivity  # noqa: E402


@pytest.fixture(scope="session")
def pipeline(tmp_path_factory):
    """Run loading, quality checks, cleaning, analysis and sensitivity once, quietly."""
    out = tmp_path_factory.mktemp("pipeline")
    with contextlib.redirect_stdout(io.StringIO()):
        raw = load_data(DATA_FILE)
        findings, checks = assess_quality(raw)
        clean, log, validation = clean_data(raw, findings, out / "clean.csv")
        results = analyse(clean)
        sensitivity = run_sensitivity(clean, results)
    return {"raw": raw, "findings": findings, "checks": checks, "clean": clean, "log": log,
            "validation": validation, "results": results, "sensitivity": sensitivity,
            "clean_file": out / "clean.csv"}


@pytest.fixture(scope="session")
def raw_rows():
    """The raw file read with the csv module only, for independent recalculation."""
    with open(DATA_FILE, encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def write_artificial_csv(path: Path, header: list[str], rows: list[list[str]]) -> Path:
    """Write a small ARTIFICIAL file for behaviour tests (not real data)."""
    with open(path, "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)
    return path


@pytest.fixture
def artificial_header():
    """The 16 expected column names."""
    return list(COLUMN_NAMES)

"""Run the complete analysis with one command.

    python healthcare_analysis.py

Reads the verified CDC snapshot in data/raw/, never changes it, and writes:

* data/processed/healthcare_cleaned.csv  - the cleaned copy (all 137,700 rows kept)
* results/quality_control/              - quality checks, cleaning log, validation
* results/tables/                       - every analytical and sensitivity table
* results/figures/                      - eight figures as 300 dpi PNG and SVG

The file mixes national totals with states, yearly totals with months, and two
overlapping sets of age groups. Every question first picks one level of each,
so no death is counted twice.
"""

import argparse
import logging
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw straight to files, so no window can pause the run

import pandas as pd  # noqa: E402

from src import __version__  # noqa: E402
from src.analysis import analyse  # noqa: E402
from src.config import (  # noqa: E402
    CLEAN_FILE,
    DATA_FILE,
    EXPECTED_SHA256,
    QC_DIR,
    RESULTS_DIR,
    TABLES_DIR,
)
from src.data_loading import explore_data, load_data  # noqa: E402
from src.data_quality import assess_quality  # noqa: E402
from src.preprocessing import clean_data  # noqa: E402
from src.reporting import print_title  # noqa: E402
from src.sensitivity import run_sensitivity  # noqa: E402
from src.visualisation import visualise, write_captions  # noqa: E402

log = logging.getLogger("healthcare_analysis")


def save_table(table: pd.DataFrame, path: Path, index: bool = True) -> None:
    """Write one table as CSV with a fixed number format and line ending."""
    path.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(path, index=index, float_format="%.4f", lineterminator="\n", date_format="%Y-%m-%d")
    log.info("wrote %s", path.relative_to(RESULTS_DIR.parent))


def export_results(results: dict, sensitivity: dict[str, pd.DataFrame]) -> None:
    """Save every analytical and sensitivity table under results/tables/."""
    names = {
        "monthly": "q1_national_monthly_deaths", "age_sex": "q2_age_sex_counts",
        "age_sex_share": "q2_age_sex_share", "trend": "q3_monthly_trend",
        "ranking": "q4_jurisdiction_ranking", "correlation": "q5_correlation",
        "pneumonia_share": "q6_pneumonia_share",
    }
    for key, name in names.items():
        save_table(results[key], TABLES_DIR / f"{name}.csv", index=key not in {"ranking", "correlation"})
    for name, table in sensitivity.items():
        save_table(table, TABLES_DIR / f"{name}.csv", index=name not in {
            "s1_reporting_level_and_partial_periods", "s2_reconciliation_by_measure",
            "sensitivity_summary"})


def main(argv: list[str] | None = None) -> None:
    """Run the six stages, the sensitivity analyses and the exports, in order."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", type=Path, default=DATA_FILE, help="path to the raw CDC CSV")
    parser.add_argument("--allow-new-snapshot", action="store_true",
                        help="analyse a file whose checksum differs from the verified snapshot")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stderr)

    expected = None if args.allow_new_snapshot else EXPECTED_SHA256
    df_raw = load_data(args.data, expected_sha256=expected)
    explore_data(df_raw)
    findings, checks = assess_quality(df_raw)
    df_clean, cleaning_log, validation = clean_data(df_raw, findings, CLEAN_FILE)
    save_table(checks, QC_DIR / "quality_checks.csv", index=False)
    save_table(cleaning_log, QC_DIR / "cleaning_log.csv", index=False)
    save_table(validation, QC_DIR / "validation_and_reconciliation.csv", index=False)
    results = analyse(df_clean)
    sensitivity = run_sensitivity(df_clean, results)
    export_results(results, sensitivity)
    visualise(df_clean, results)
    write_captions(results)
    print_title("FINISHED - all stages ran without errors")
    print(f"Cleaned data : {CLEAN_FILE.relative_to(RESULTS_DIR.parent).as_posix()}")
    print("Results      : results/figures, results/tables, results/quality_control")


if __name__ == "__main__":
    main()

"""Stages 1 and 2: load the raw CDC file safely and describe it exactly as loaded."""

import csv
import hashlib
import platform
import textwrap
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import seaborn as sns

from src.config import (
    COLUMN_NAMES,
    DATA_FILE,
    EXPECTED_SHA256,
    NATIONAL,
    RAW_MEASURES,
)
from src.data_quality import text_to_number
from src.reporting import print_heading, print_note, print_table, print_title


def load_data(data_file: Path = DATA_FILE,
              expected_sha256: str | None = EXPECTED_SHA256) -> pd.DataFrame:
    """Read the raw CDC CSV and check that it is the expected, unaltered snapshot.

    Args:
        data_file: Path to the raw CSV. The file is only read, never written.
        expected_sha256: Checksum of the verified snapshot. ``None`` skips the check,
            for example when testing the code with a small artificial file.

    Returns:
        The raw table exactly as published, with all values still as text.

    Raises:
        FileNotFoundError: The file is missing.
        ValueError: The columns, contents or checksum are not as expected.
    """
    print_title("STAGE 1 - DATA LOADING")
    if not data_file.exists():
        raise FileNotFoundError(
            f"Cannot find '{data_file.name}'. Put the CDC file in data/raw/ (see data/README.md)."
        )

    # pandas silently renames repeated headers, so read the header line directly.
    with open(data_file, encoding="utf-8-sig", newline="") as file:
        header = next(csv.reader(file), [])
    repeated = sorted({name for name in header if header.count(name) > 1})
    missing = [name for name in COLUMN_NAMES if name not in header]
    unexpected = [name for name in header if name not in COLUMN_NAMES]
    if repeated or missing or unexpected:
        raise ValueError(
            "The columns are not the ones expected. "
            f"Missing: {missing}. Unexpected: {unexpected}. Repeated: {repeated}."
        )

    # on_bad_lines="error" stops the run rather than dropping a damaged row.
    df_raw = pd.read_csv(data_file, encoding="utf-8-sig", low_memory=False,
                         on_bad_lines="error")
    if df_raw.empty:
        raise ValueError(f"'{data_file.name}' has column names but no rows.")

    checksum = hashlib.sha256(data_file.read_bytes()).hexdigest()
    if expected_sha256 is not None and checksum != expected_sha256:
        raise ValueError(
            f"'{data_file.name}' is not the verified snapshot (SHA-256 {checksum[:12]}... "
            f"instead of {expected_sha256[:12]}...). Run with --allow-new-snapshot to analyse "
            "a different download on purpose; results may then differ from the report."
        )
    print(f"File loaded      : {data_file.name}")
    print(f"Rows             : {len(df_raw):,}")
    print(f"Columns          : {df_raw.shape[1]} (all expected names found, none repeated)")
    print(f"SHA-256 checksum : {checksum}")
    print(f"Versions         : Python {platform.python_version()}, pandas {pd.__version__}, "
          f"numpy {np.__version__},")
    print(f"                   matplotlib {matplotlib.__version__}, seaborn {sns.__version__}")
    print_note("One row is a count of deaths for one period, one jurisdiction, one sex and one "
               "age group. It is not a person.")
    return df_raw


def explore_data(df_raw: pd.DataFrame) -> None:
    """Describe the data exactly as loaded, before anything is cleaned."""
    print_title("STAGE 2 - DATA EXPLORATION (before cleaning)")
    print("Shape (rows, columns):", df_raw.shape)

    print_heading("Column names, data types and filled cells")
    df_raw.info()

    def show_records(records: pd.DataFrame) -> None:
        """Print each record as a column, because 16 columns side by side are too wide to read."""
        shortened = records.astype("string").fillna("(blank)")
        shortened["Footnote"] = shortened["Footnote"].str.slice(0, 12)
        shortened.columns = [name[:29] for name in shortened.columns]
        print(shortened.T.to_string())

    print_heading("First five rows (each record is one column)")
    show_records(df_raw.head())
    print_heading("Last five rows (each record is one column)")
    show_records(df_raw.tail())

    print_heading("Numeric summary of columns that loaded as numbers")
    print_table(df_raw.describe())

    # The six counts loaded as text because of commas. This is a temporary copy
    # for describing them; df_raw itself is not changed.
    numeric_view = df_raw[RAW_MEASURES].apply(text_to_number).astype("Float64")
    summary = numeric_view.describe().T
    summary["count"] = summary["count"].astype(int)
    summary.index = [COLUMN_NAMES[name] for name in summary.index]
    print_heading("Numeric summary of the six death counts (temporary numeric view)")
    print_table(summary)
    print_note("Caution: these averages mix national totals with single states, so they describe the "
               "file and not a typical place or month.")

    print_heading("Unique values in each categorical column")
    text_columns = [name for name in df_raw.columns
                    if not pd.api.types.is_numeric_dtype(df_raw[name])
                    and name not in RAW_MEASURES]
    for name in text_columns:
        values = df_raw[name].dropna().unique()
        print(f"{name}: {len(values)} unique")
        if len(values) <= 17 and name != "Footnote":
            print(textwrap.fill(", ".join(sorted(values)), width=96,
                                initial_indent="    ", subsequent_indent="    "))
    print_heading("Rows per reporting group")
    print(df_raw["Group"].value_counts().to_string())

    starts = pd.to_datetime(df_raw["Start Date"], format="%m/%d/%Y")
    ends = pd.to_datetime(df_raw["End Date"], format="%m/%d/%Y")
    print_heading("Period covered")
    print(f"Earliest start date: {starts.min():%d %B %Y}")
    print(f"Latest end date    : {ends.max():%d %B %Y}")

    is_national_month = (
        (df_raw["State"] == NATIONAL) & (df_raw["Sex"] == "All Sexes")
        & (df_raw["Age Group"] == "All Ages") & (df_raw["Group"] == "By Month")
    )
    monthly_covid = numeric_view.loc[is_national_month, "COVID-19 Deaths"].astype(float)
    print_heading("Main measure, first look: national COVID-19 deaths per month")
    print(f"Months: {len(monthly_covid)} (the last one is incomplete)")
    for label, quantile in [("Minimum", 0), ("Lower quartile", 0.25), ("Median", 0.5),
                            ("Upper quartile", 0.75), ("Maximum", 1)]:
        print(f"{label:<15}: {monthly_covid.quantile(quantile):>9,.0f}")
    print(f"{'Mean':<15}: {monthly_covid.mean():>9,.0f}")
    print(f"{'Skewness':<15}: {monthly_covid.skew():>9.2f} (above 0 means a long tail of very high months)")

    print_heading("First observations about quality")
    print("1. All six death counts loaded as text, because large numbers contain commas.")
    print("2. Dates loaded as text.")
    print(f"3. {df_raw['COVID-19 Deaths'].isna().mean():.1%} of COVID-19 counts are blank, and a "
          "footnote explains why.")
    print("4. Totals and their parts sit in the same columns, so rows cannot simply be added up.")

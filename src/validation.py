"""Checks run after cleaning: values unchanged, and the parts reconcile with the published national totals."""

import pandas as pd

from src.config import (
    AGE_BANDS,
    FULL_YEARS,
    MEASURES,
    NATIONAL,
    OUTSIDE_US_TOTAL,
    RAW_MEASURES,
)
from src.reporting import print_heading


def validate_cleaning(df_raw: pd.DataFrame, df_clean: pd.DataFrame) -> pd.DataFrame:
    """Check that cleaning changed no values and that totals agree with their parts.

    Returns:
        One row per check, with the expected and observed value. Stops the run if
        cleaning altered any value.
    """
    print_heading("Validation after cleaning")
    tests = {
        "No rows lost": len(df_raw) == len(df_clean),
        "Same number of missing counts": (
            df_raw[RAW_MEASURES].isna().sum().sum() == df_clean[MEASURES].isna().sum().sum()),
        "Counts match the original text when commas are put back": all(
            df_clean[clean].dropna().map("{:,}".format).eq(df_raw[raw].dropna()).all()
            for raw, clean in zip(RAW_MEASURES, MEASURES, strict=True)),
        "All shares lie between 0% and 100%": df_clean["covid_share_pct"].dropna().between(0, 100).all(),
    }
    record = []
    for test, passed in tests.items():
        print(f"  {'PASS' if passed else 'FAIL'}  {test}")
        record.append({"check": test, "expected": "true", "observed": str(bool(passed)).lower(),
                       "difference": 0 if passed else 1})
    if not all(tests.values()):
        raise ValueError("Cleaning changed the data in an unexpected way; see FAIL above.")

    # Do the published totals equal their parts? Gaps are reported and never forced to zero.
    years = (df_clean["group"] == "By Year") & df_clean["year"].isin(FULL_YEARS)
    months = (df_clean["group"] == "By Month") & df_clean["year"].isin(FULL_YEARS)
    national = df_clean["state"] == NATIONAL
    all_sexes = df_clean["sex"] == "All Sexes"
    all_ages = df_clean["age_group"] == "All Ages"
    in_us_total = ~df_clean["state"].isin([NATIONAL, OUTSIDE_US_TOTAL])
    published = df_clean[years & national & all_sexes & all_ages]
    parts = {
        "36 months added up": df_clean[months & national & all_sexes & all_ages],
        "Male + Female": df_clean[years & national & ~all_sexes & all_ages],
        "11 age bands added up": df_clean[years & national & all_sexes
                                          & df_clean["age_group"].isin(AGE_BANDS)],
        "50 states + DC + New York City": df_clean[years & in_us_total & all_sexes & all_ages],
    }
    print("\n  Do the parts add up to the published US total, 2020-2022?")
    for measure in ["covid_deaths", "total_deaths"]:
        target = int(published[measure].sum())
        print(f"  {measure}: published total {target:,}")
        for label, rows in parts.items():
            total = int(rows[measure].sum())
            print(f"    {label:<31}: {total:>10,}  (difference {total - target:+,})")
            record.append({"check": f"{measure}: {label}", "expected": target, "observed": total,
                           "difference": total - target})
    return pd.DataFrame(record)

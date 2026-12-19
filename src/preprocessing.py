"""Stage 4: convert types, flag hidden counts and partial periods, and add the COVID-19
share. No row is removed.
"""

from pathlib import Path

import pandas as pd

from src.config import (
    CLEAN_FILE,
    COLUMN_NAMES,
    MEASURES,
    NATIONAL,
)
from src.data_quality import text_to_number
from src.reporting import print_heading, print_table, print_title
from src.validation import validate_cleaning


def national_months(df_clean: pd.DataFrame) -> pd.DataFrame:
    """Return one row per complete month for the whole United States.

    September 2023 is left out because the data stop on the 23rd.
    """
    keep = (
        (df_clean["state"] == NATIONAL)
        & (df_clean["sex"] == "All Sexes")
        & (df_clean["age_group"] == "All Ages")
        & (df_clean["group"] == "By Month")
        & ~df_clean["is_partial_period"]
    )
    return df_clean[keep].sort_values("start_date").reset_index(drop=True)


def clean_data(df_raw: pd.DataFrame, findings: dict[str, int],
               clean_file: Path = CLEAN_FILE,
               ) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Fix what Stage 3 found, log every decision, validate, and save a cleaned copy."""
    print_title("STAGE 4 - DATA CLEANING")
    df_clean = df_raw.copy()  # The raw table stays untouched for comparison.
    df_clean = df_clean.rename(columns=COLUMN_NAMES)

    for name in MEASURES:
        # Int64 (capital I) is a whole-number type that can also hold missing values.
        df_clean[name] = text_to_number(df_clean[name]).astype("Int64")
    for name in ["data_as_of", "start_date", "end_date"]:
        df_clean[name] = pd.to_datetime(df_clean[name], format="%m/%d/%Y")
    for name in ["year", "month"]:
        df_clean[name] = df_clean[name].astype("Int64")

    # Suppressed counts stay missing. Zero would understate deaths, and a guess
    # such as 5 would put invented numbers into a mortality table.
    df_clean["has_suppressed_count"] = df_clean[MEASURES].isna().any(axis=1)

    # September 2023 and the year 2023 stop early. Mark them, so that they are never
    # compared with complete periods.
    last_day = df_clean["end_date"].max()
    df_clean["is_partial_period"] = (
        (df_clean["group"] != "By Total") & (df_clean["end_date"] == last_day)
    )

    # Share of all deaths, in percent. A zero denominator gives missing, not infinity.
    usable_total = df_clean["total_deaths"].where(df_clean["total_deaths"] > 0)
    df_clean["covid_share_pct"] = (
        df_clean["covid_deaths"].astype("Float64") / usable_total * 100).round(4)

    nothing_found = findings["duplicates"] + findings["impossible_rows"] + findings["untidy_rows"] == 0
    cleaning_log = pd.DataFrame([
        ("Death counts stored as text", "6 count columns", findings["comma_rows"],
         "Removed commas; converted to whole numbers",
         "Commas stop Python reading them as numbers", "Counts can be added and compared"),
        ("Dates stored as text", "3 date columns", len(df_raw),
         "Converted using the month/day/year format",
         "A fixed format cannot swap day and month", "Months sort in the right order"),
        ("Year and Month loaded as decimals", "year, month", len(df_raw),
         "Converted to whole numbers that allow blanks",
         "2020.0 is not a sensible year; blanks in total rows are correct", "Clear labels"),
        ("Counts of 1 to 9 hidden by CDC", "6 count columns", findings["suppressed_rows"],
         "KEPT as missing; added has_suppressed_count",
         "The true value is 1 to 9, so zero would be wrong and a guess would be invented",
         "Small places and young ages have less coverage"),
        ("Incomplete periods (Sept 2023, year 2023)", "end_date", findings["partial_rows"],
         "KEPT; added is_partial_period",
         "The counts are real but not comparable with full periods", "Left out of trends and rankings"),
        ("Very high months", "covid_deaths", findings["outlier_rows"],
         "KEPT", "Same months in many places at once: real pandemic waves", "Peaks stay visible"),
        ("Totals stored beside their parts", "group, state, sex, age_group", len(df_raw),
         "KEPT; one level chosen for each question",
         "Totals are valid, but adding them to their parts double-counts", "No double-counting"),
        ("Long column names", "all columns", len(df_raw), "Renamed, for example covid_deaths",
         "Shorter names make the code easier to read", "None on the values"),
        ("Duplicates, impossible values, untidy labels", "all columns",
         findings["duplicates"] + findings["impossible_rows"] + findings["untidy_rows"],
         "None needed" if nothing_found else "Needs investigation",
         "Checks 2, 4 and 5 came back clean" if nothing_found else "See Checks 2, 4 and 5", "None"),
        ("No measure of relative burden", "covid_share_pct", len(df_raw),
         "Added COVID-19 deaths / total deaths x 100",
         "Raw counts mostly reflect population size", "Places of different size can be compared"),
    ], columns=["Issue found", "Column", "Rows", "Action taken", "Justification", "Effect"])

    print("CLEANING LOG")
    for number, entry in enumerate(cleaning_log.itertuples(index=False), start=1):
        print(f"{number:>2}. {entry[0]} | {entry[1]} | {entry[2]:,} rows")
        print(f"      Action : {entry[3]}")
        print(f"      Why    : {entry[4]}")
        print(f"      Effect : {entry[5]}")

    removed = len(df_raw) - len(df_clean)
    print_heading("Rows before and after cleaning")
    print(f"Rows before : {len(df_raw):,}")
    print(f"Rows after  : {len(df_clean):,}")
    print(f"Removed     : {removed:,} ({removed / len(df_raw):.1%})")

    print_heading("Missing values and data types, before and after")
    comparison = pd.DataFrame({
        "missing_before": df_raw[list(COLUMN_NAMES)].isna().sum().to_numpy(),
        "missing_after": df_clean[list(COLUMN_NAMES.values())].isna().sum().to_numpy(),
        "type_before": df_raw[list(COLUMN_NAMES)].dtypes.astype(str).to_numpy(),
        "type_after": df_clean[list(COLUMN_NAMES.values())].dtypes.astype(str).to_numpy(),
    }, index=list(COLUMN_NAMES.values()))
    print_table(comparison)

    validation = validate_cleaning(df_raw, df_clean)

    clean_file.parent.mkdir(parents=True, exist_ok=True)
    df_clean.to_csv(clean_file, index=False, date_format="%Y-%m-%d", lineterminator="\n")
    print(f"\nSaved: {clean_file.name} ({len(df_clean):,} rows, {df_clean.shape[1]} columns)")
    return df_clean, cleaning_log, validation

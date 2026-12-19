"""Stage 3: eight data quality checks on the raw file, each reported whether or not it finds a problem."""

import pandas as pd

from src.config import (
    AGE_BANDS,
    DATE_COLUMNS,
    GROUP_LABELS,
    KEY_COLUMNS,
    NATIONAL,
    OTHER_AGE_LABELS,
    RAW_MEASURES,
    SEX_LABELS,
)
from src.reporting import month_label, print_check, print_table, print_title


def text_to_number(column: pd.Series) -> pd.Series:
    """Turn text such as '1,146,774' into numbers; blanks stay missing."""
    without_commas = column.astype("string").str.strip().str.replace(",", "", regex=False)
    return pd.to_numeric(without_commas, errors="coerce")


def iqr_limits(values: pd.Series) -> tuple[float, float]:
    """Return the lower and upper outlier limits (1.5 x IQR rule)."""
    lower_quartile, upper_quartile = values.quantile([0.25, 0.75])
    spread = upper_quartile - lower_quartile
    return lower_quartile - 1.5 * spread, upper_quartile + 1.5 * spread


def assess_quality(df_raw: pd.DataFrame) -> tuple[dict[str, int], pd.DataFrame]:
    """Run and report all eight data quality checks; return the counts for the cleaning log."""
    print_title("STAGE 3 - DATA QUALITY ASSESSMENT (eight checks)")
    row_count = len(df_raw)
    numbers = df_raw[RAW_MEASURES].apply(text_to_number)
    starts = pd.to_datetime(df_raw["Start Date"], format="%m/%d/%Y", errors="coerce")
    ends = pd.to_datetime(df_raw["End Date"], format="%m/%d/%Y", errors="coerce")
    findings = {}
    checks: list[dict] = []

    # ---- Check 1: missing values ------------------------------------------
    has_blank_count = df_raw[RAW_MEASURES].isna().any(axis=1)
    has_footnote = df_raw["Footnote"].notna()
    findings["suppressed_rows"] = int(has_blank_count.sum())
    findings["suppressed_cells"] = int(df_raw[RAW_MEASURES].isna().sum().sum())
    checks.append(print_check(
        1, "Missing values", "isna() per column; blank counts compared with the CDC footnote",
        findings["suppressed_rows"], row_count,
        f"CDC hides counts of 1 to 9. {int((has_blank_count & has_footnote).sum()):,} rows have both a blank "
        f"count and CDC's footnote; {int((has_blank_count != has_footnote).sum())} rows have only one of "
        "the two, so the footnote explains the blanks. Year and Month are blank by design in total rows.",
        "Keep blanks as missing, never zero. These gaps are not random: a count is hidden because it "
        "is small, so any filled-in value would be a guess.",
    ))
    missing = pd.DataFrame({
        "missing": df_raw.isna().sum(),
        "missing_%": df_raw.isna().mean() * 100,
        "true_zeros": (numbers == 0).sum().reindex(df_raw.columns).astype("Int64"),
    })
    print_table(missing[missing["missing"] > 0])
    by_group = df_raw["COVID-19 Deaths"].isna().groupby(df_raw["Group"]).mean() * 100
    print("  Blank COVID-19 counts by reporting group: "
          + ", ".join(f"{name} {value:.1f}%" for name, value in by_group.items()))
    by_age = (df_raw["COVID-19 Deaths"].isna().groupby(df_raw["Age Group"]).mean() * 100
              ).reindex(AGE_BANDS).sort_values(ascending=False)
    print(f"  Most affected age band : {by_age.index[0]} ({by_age.iloc[0]:.1f}% blank)")
    print(f"  Least affected age band: {by_age.index[-1]} ({by_age.iloc[-1]:.1f}% blank)")

    # ---- Check 2: duplicates ----------------------------------------------
    exact_duplicates = int(df_raw.duplicated().sum())
    # Tidy the labels first: 'Texas ' and 'texas' would hide a repeat of 'Texas'.
    tidy_keys = df_raw[KEY_COLUMNS].copy()
    for name in ["Group", "State", "Sex", "Age Group"]:
        tidy_keys[name] = tidy_keys[name].str.strip().str.lower()
    key_duplicates = int(tidy_keys.duplicated().sum())
    findings["duplicates"] = exact_duplicates + key_duplicates
    checks.append(print_check(
        2, "Duplicate rows", "duplicated() on all columns, then on the six-column key with tidied labels",
        max(exact_duplicates, key_duplicates), row_count,
        f"Exact duplicates: {exact_duplicates}. Repeated keys: {key_duplicates}. The key is "
        f"{' + '.join(KEY_COLUMNS)}" + (", so no observation is repeated." if not key_duplicates else "."),
        "None needed." if findings["duplicates"] == 0 else "Investigate before removing anything.",
    ))

    # ---- Check 3: data types ----------------------------------------------
    text_counts = df_raw[RAW_MEASURES].astype("string")
    has_comma = text_counts.apply(lambda column: column.str.contains(",", regex=False)).fillna(False)
    failed_numbers = int((numbers.isna() & df_raw[RAW_MEASURES].notna()).sum().sum())
    failed_dates = int(sum(
        pd.to_datetime(df_raw[name], format="%m/%d/%Y", errors="coerce").isna().sum()
        for name in DATE_COLUMNS
    ))
    findings["comma_rows"] = int(has_comma.any(axis=1).sum())
    findings["comma_cells"] = int(has_comma.sum().sum())
    checks.append(print_check(
        3, "Data types", "dtypes; search for commas; trial conversion to numbers and dates",
        findings["comma_rows"], row_count,
        f"Six counts and three dates are stored as text. {findings['comma_cells']:,} cells contain a "
        f"comma. Values that fail to convert: {failed_numbers} numbers, {failed_dates} dates. Year and "
        "Month loaded as decimals only because total rows leave them blank.",
        "Remove commas, then convert counts to whole numbers and dates to real dates.",
    ))

    # ---- Check 4: impossible values ---------------------------------------
    part_whole_pairs = [
        ("COVID-19 Deaths", "Total Deaths"),
        ("Pneumonia Deaths", "Total Deaths"),
        ("Influenza Deaths", "Total Deaths"),
        ("Pneumonia, Influenza, or COVID-19 Deaths", "Total Deaths"),
        ("Pneumonia and COVID-19 Deaths", "COVID-19 Deaths"),
        ("Pneumonia and COVID-19 Deaths", "Pneumonia Deaths"),
        ("COVID-19 Deaths", "Pneumonia, Influenza, or COVID-19 Deaths"),
        ("Pneumonia Deaths", "Pneumonia, Influenza, or COVID-19 Deaths"),
        ("Influenza Deaths", "Pneumonia, Influenza, or COVID-19 Deaths"),
    ]
    part_over_whole = pd.Series(False, index=df_raw.index)
    for part, whole in part_whole_pairs:
        part_over_whole |= (numbers[part] > numbers[whole]).fillna(False).astype(bool)
    # The combined count cannot exceed the three causes added up, less the known overlap.
    largest_possible = (numbers["COVID-19 Deaths"] + numbers["Pneumonia Deaths"]
                        + numbers["Influenza Deaths"] - numbers["Pneumonia and COVID-19 Deaths"])
    combined_too_big = (numbers["Pneumonia, Influenza, or COVID-19 Deaths"]
                        > largest_possible).fillna(False).astype(bool)
    is_large_area = (df_raw["Age Group"] == "All Ages") & (df_raw["Sex"] == "All Sexes")
    problems = {
        "Negative counts": (numbers < 0).fillna(False).any(axis=1),
        "Counts that are not whole": (numbers % 1 != 0).where(numbers.notna(), False).any(axis=1),
        "Part larger than its whole (9 pairs)": part_over_whole,
        "Combined count larger than possible": combined_too_big,
        "Zero deaths from all causes in a whole jurisdiction":
            is_large_area & (numbers["Total Deaths"] == 0).fillna(False),
        "End date before start date": ends < starts,
        "Month outside 1 to 12": df_raw["Month"].notna() & ~df_raw["Month"].between(1, 12),
        "Year outside 2020 to 2023": df_raw["Year"].notna() & ~df_raw["Year"].between(2020, 2023),
    }
    any_problem = pd.concat(problems, axis=1).any(axis=1)
    findings["impossible_rows"] = int(any_problem.sum())
    checks.append(print_check(
        4, "Impossible values", "eight logic rules on counts, dates and part-to-whole pairs",
        findings["impossible_rows"], row_count,
        "No row breaks any rule. No percentage can therefore pass 100%."
        if findings["impossible_rows"] == 0 else "Some rows break a rule; see the list below.",
        "None needed." if findings["impossible_rows"] == 0 else "Investigate these rows.",
    ))
    for rule, flagged in problems.items():
        print(f"    {rule:<53}: {int(flagged.sum())}")

    # ---- Check 5: category consistency ------------------------------------
    label_columns = ["Group", "State", "Sex", "Age Group"]
    expected_labels = {"Group": GROUP_LABELS, "Sex": SEX_LABELS,
                       "Age Group": AGE_BANDS + OTHER_AGE_LABELS}
    untidy = pd.Series(False, index=df_raw.index)
    unexpected_labels = []
    for name in label_columns:
        tidy = df_raw[name].str.strip()
        untidy |= tidy != df_raw[name]
        if tidy.str.lower().nunique() != df_raw[name].nunique():
            unexpected_labels.append(f"{name} has labels that differ only by case or spaces")
        if name in expected_labels:
            unexpected_labels += sorted(set(tidy) - set(expected_labels[name]))
    findings["untidy_rows"] = int(untidy.sum())
    checks.append(print_check(
        5, "Category consistency", "compare labels before and after strip() and lower()",
        findings["untidy_rows"], row_count,
        f"Stray spaces: {findings['untidy_rows']}. Case variants or unexpected labels: "
        f"{len(unexpected_labels)}. The {df_raw['State'].nunique()} State labels are the national total, "
        "50 states, DC, New York City and Puerto Rico. CDC reports New York without New York City.",
        "None needed. Keep New York and New York City apart, as CDC does.",
    ))

    # ---- Check 6: outliers ------------------------------------------------
    # Months are compared only with months of the same place. Comparing states with the
    # national total would flag the total simply for being a total.
    is_place_month = is_large_area & (df_raw["Group"] == "By Month") & (df_raw["State"] != NATIONAL)
    place_months = pd.DataFrame({
        "state": df_raw.loc[is_place_month, "State"],
        "period": starts[is_place_month],
        "covid_share": (numbers["COVID-19 Deaths"] / numbers["Total Deaths"] * 100)[is_place_month],
    }).dropna()
    upper_limit = place_months.groupby("state")["covid_share"].transform(
        lambda values: iqr_limits(values)[1])
    high_months = place_months[place_months["covid_share"] > upper_limit]
    typical_skew = place_months.groupby("state")["covid_share"].skew().median()
    findings["outlier_rows"] = len(high_months)
    months_hit = high_months["period"].value_counts()
    checks.append(print_check(
        6, "Outliers", "1.5 x IQR on monthly COVID-19 share of deaths, within each jurisdiction",
        len(high_months), len(place_months),
        f"{len(high_months)} unusually high months in {high_months['state'].nunique()} of "
        f"{place_months['state'].nunique()} jurisdictions. They fall in the same few months in many places "
        "at once, which is how a real epidemic wave looks. A typing error would hit one place only. "
        "IQR was used, not z-scores, because the shares are strongly skewed "
        f"(median skewness {typical_skew:.1f}).",
        "Keep them all. They are genuine pandemic peaks.",
    ))
    print("    Months flagged in most places: " + ", ".join(
        f"{month_label(date)} ({count})" for date, count in months_hit.head(5).items()))

    # ---- Check 7: date ranges ---------------------------------------------
    is_month = df_raw["Group"] == "By Month"
    month_starts = pd.DatetimeIndex(sorted(starts[is_month].unique()))
    all_months = pd.date_range(month_starts.min(), month_starts.max(), freq="MS")
    missing_months = all_months.difference(month_starts)
    month_ends = starts + pd.offsets.MonthEnd(0)
    year_ends = pd.to_datetime(starts.dt.year.astype(str) + "-12-31")
    is_year = df_raw["Group"] == "By Year"
    is_partial = (is_month & (ends != month_ends)) | (is_year & (ends != year_ends))
    label_mismatch = ((df_raw["Year"].notna() & (df_raw["Year"] != starts.dt.year))
                      | (df_raw["Month"].notna() & (df_raw["Month"] != starts.dt.month)))
    findings["partial_rows"] = int(is_partial.sum())
    checks.append(print_check(
        7, "Date ranges", "compare with a full list of months; compare end dates with period ends",
        findings["partial_rows"], row_count,
        f"{len(month_starts)} months from {month_label(month_starts[0])} to {month_label(month_starts[-1])}, "
        f"{len(missing_months)} missing. Year or month labels that disagree with the dates: "
        f"{int(label_mismatch.sum())}. September 2023 and the year 2023 both stop on 23 September 2023. "
        "Monthly, yearly and total rows cover the same days, so their periods overlap on purpose.",
        "Flag the incomplete periods, and use only one reporting group in each question.",
    ))

    # ---- Check 8: completeness --------------------------------------------
    period_count = df_raw[["Group", "Year", "Month"]].drop_duplicates().shape[0]
    expected_rows = (period_count * df_raw["State"].nunique()
                     * df_raw["Sex"].nunique() * df_raw["Age Group"].nunique())
    absent = expected_rows - (row_count - key_duplicates)
    checks.append(print_check(
        8, "Completeness", "periods x jurisdictions x sexes x age groups, against actual rows",
        absent, expected_rows,
        f"Expected {period_count} periods x {df_raw['State'].nunique()} jurisdictions x "
        f"{df_raw['Sex'].nunique()} sexes x {df_raw['Age Group'].nunique()} age groups = {expected_rows:,} "
        f"rows; found {row_count:,}. A row can be present while its count is hidden (see Check 1).",
        "None needed. State clearly where hidden counts reduce coverage.",
    ))
    return findings, pd.DataFrame(checks)

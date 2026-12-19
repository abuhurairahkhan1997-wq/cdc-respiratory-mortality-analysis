"""Exploratory sensitivity analyses: do the main conclusions survive other reasonable choices?

Each function asks one question, prints its answer and returns a small table.
These analyses are secondary. They test the primary results; they do not replace them.
"""

import pandas as pd

from src.config import AGE_BANDS, FULL_YEARS, MEASURES, NATIONAL, OUTSIDE_US_TOTAL
from src.preprocessing import national_months
from src.reporting import print_heading, print_note, print_table, print_title


def _select(df: pd.DataFrame, group: str, sex: str = "All Sexes", age: str = "All Ages") -> pd.DataFrame:
    """Return rows of one reporting level for one sex and one age group."""
    return df[(df["group"] == group) & (df["sex"] == sex) & (df["age_group"] == age)]


def _share(rows: pd.DataFrame) -> float:
    """Pooled share: all COVID-19 deaths divided by all deaths, in percent."""
    return float(rows["covid_deaths"].sum() / rows["total_deaths"].sum() * 100)


def _spearman(a: pd.Series, b: pd.Series) -> float:
    """Spearman rank correlation of two aligned series (no SciPy needed)."""
    return float(pd.concat([a, b], axis=1).corr(method="spearman").iloc[0, 1])


def periods(df: pd.DataFrame) -> pd.DataFrame:
    """S1: national COVID-19 share from yearly rows, from monthly rows, and with partial periods."""
    national = df[df["state"] == NATIONAL]
    years = _select(national, "By Year")
    months = _select(national, "By Month")
    complete_months = national_months(df)
    rows = [
        ("Published yearly rows, 2020-2022", _share(years[years["year"].isin(FULL_YEARS)])),
        ("36 monthly rows, 2020-2022", _share(months[months["year"].isin(FULL_YEARS)])),
        ("All 44 complete months (Jan 2020-Aug 2023)", _share(complete_months)),
        ("All 45 months, including partial Sep 2023", _share(months)),
    ]
    table = pd.DataFrame(rows, columns=["data_used", "covid_share_pct"])
    monthly_all = months.sort_values("start_date")["covid_deaths"].astype(float)
    complete = complete_months["covid_deaths"].astype(float)
    stats = pd.DataFrame({
        "months": [len(complete), len(monthly_all)],
        "mean": [complete.mean(), monthly_all.mean()],
        "median": [complete.median(), monthly_all.median()],
    }, index=["44 complete months", "45 months incl. partial Sep 2023"])
    print_heading("S1. Reporting level and partial periods (United States)")
    print_table(table, decimals=2, index=False)
    print_table(stats, decimals=0)
    print_note("Yearly and monthly rows give the same 2020-2022 share, so the choice of level does not "
               "change it. Adding the partial September 2023 lowers the monthly mean and median; that "
               "is why it is left out.")
    return table


def reconciliation(df: pd.DataFrame) -> pd.DataFrame:
    """S2: published US totals against the sum of the 52 jurisdictions inside them, for every measure."""
    years = _select(df, "By Year")
    years = years[years["year"].isin(FULL_YEARS)]
    published = years[years["state"] == NATIONAL].groupby("year")[MEASURES].sum()
    parts = years[~years["state"].isin([NATIONAL, OUTSIDE_US_TOTAL])]
    summed = parts.groupby("year")[MEASURES].sum(min_count=1)
    hidden = parts.groupby("year")[MEASURES].agg(lambda values: int(values.isna().sum()))
    long = []
    for year in FULL_YEARS:
        for measure in MEASURES:
            long.append({
                "year": year, "measure": measure,
                "published_us": int(published.loc[year, measure]),
                "sum_of_jurisdictions": int(summed.loc[year, measure]),
                "difference": int(summed.loc[year, measure] - published.loc[year, measure]),
                "hidden_jurisdiction_counts": int(hidden.loc[year, measure]),
            })
    table = pd.DataFrame(long)
    print_heading("S2. Published US totals against 50 states + DC + New York City, by year and measure")
    print_table(table.astype({"year": str}), index=False)
    gaps = table[table["difference"] != 0]
    print_note(f"{len(table) - len(gaps)} of {len(table)} year-measure pairs match exactly. Any gap "
               "equals counts of 1 to 9 hidden in single jurisdictions; hidden counts are never filled in.")
    return table


def suppression_and_pooling(df: pd.DataFrame) -> pd.DataFrame:
    """S3 and S4: hidden counts in geographic comparisons; pooled versus averaged monthly shares."""
    years = _select(df, "By Year")
    years = years[(years["state"] != NATIONAL) & years["year"].isin(FULL_YEARS)]
    months = _select(df, "By Month")
    months = months[(months["state"] != NATIONAL) & months["year"].isin(FULL_YEARS)]
    hidden_years = int(years[["covid_deaths", "total_deaths"]].isna().any(axis=1).sum())
    hidden_months = months[months[["covid_deaths", "total_deaths"]].isna().any(axis=1)]
    pooled = years.groupby("state")[["covid_deaths", "total_deaths"]].sum()
    pooled = pooled["covid_deaths"] / pooled["total_deaths"] * 100
    averaged = months.dropna(subset=["covid_share_pct"]).groupby("state")["covid_share_pct"].mean()
    table = pd.DataFrame({"pooled_share_pct": pooled, "mean_of_monthly_pct": averaged})
    table["rank_pooled"] = table["pooled_share_pct"].rank(ascending=False, method="min").astype(int)
    table["rank_mean_monthly"] = table["mean_of_monthly_pct"].rank(ascending=False, method="min").astype(int)
    table = table.sort_values("rank_pooled")
    top10 = len(set(table.nsmallest(10, "rank_pooled").index)
                & set(table.nsmallest(10, "rank_mean_monthly").index))
    rho = _spearman(table["pooled_share_pct"], table["mean_of_monthly_pct"])
    print_heading("S3-S4. Hidden counts and pooling in the jurisdiction ranking (53 places, 2020-2022)")
    print(f"Jurisdiction-years with a hidden COVID-19 or all-cause count : {hidden_years}")
    print(f"Jurisdiction-months with a hidden count                     : {len(hidden_months)} "
          f"in {hidden_months['state'].nunique()} places")
    print(f"Spearman rank correlation, pooled against mean of monthly shares: {rho:.3f}")
    print(f"Places in both top-10 lists                                 : {top10} of 10")
    print_table(table.head(5), decimals=2)
    print_note("The primary ranking uses pooled yearly counts, which have no hidden values. Averaging "
               "monthly percentages gives every month equal weight and must drop hidden months; it "
               "is shown only as a check.")
    table.attrs.update(spearman=rho, top10_overlap=top10, hidden_years=hidden_years,
                       hidden_months=len(hidden_months))
    return table


def ranking_stability(df: pd.DataFrame) -> pd.DataFrame:
    """S5 and S6: ranking by count against ranking by share; stability of the ranking by year."""
    years = _select(df, "By Year")
    years = years[(years["state"] != NATIONAL) & years["year"].isin(FULL_YEARS)]
    share = years.pivot_table(index="state", columns="year", values="covid_share_pct", aggfunc="first")
    pooled = years.groupby("state")[["covid_deaths", "total_deaths"]].sum()
    table = pd.DataFrame({
        "deaths_2020_2022": pooled["covid_deaths"],
        "pooled_share_pct": pooled["covid_deaths"] / pooled["total_deaths"] * 100,
    })
    for year in FULL_YEARS:
        table[f"share_{year}_pct"] = share[year]
        table[f"rank_{year}"] = share[year].rank(ascending=False, method="min").astype(int)
    table["rank_by_share"] = table["pooled_share_pct"].rank(ascending=False, method="min").astype(int)
    table["rank_by_count"] = table["deaths_2020_2022"].rank(ascending=False, method="min").astype(int)
    table = table.sort_values("rank_by_share")
    pairs = {
        "2020 vs 2021": _spearman(share[2020], share[2021]),
        "2021 vs 2022": _spearman(share[2021], share[2022]),
        "2020 vs 2022": _spearman(share[2020], share[2022]),
        "count vs share": _spearman(table["deaths_2020_2022"], table["pooled_share_pct"]),
    }
    print_heading("S5-S6. Ranking by count against share, and by year (53 places)")
    for label, value in pairs.items():
        print(f"Spearman rank correlation, {label:<15}: {value:+.2f}")
    print_table(table[["rank_by_share", "rank_by_count", "rank_2020", "rank_2021", "rank_2022"]].head(10),
                index=True)
    print_note("A ranking by deaths mostly reflects population size; a ranking by share does not. "
               "Year-to-year correlations show how far one pooled ranking can be trusted.")
    table.attrs.update({f"spearman {k}": v for k, v in pairs.items()})
    return table


def age_changes(df: pd.DataFrame) -> pd.DataFrame:
    """S7: COVID-19 share of deaths by age band and year, with percentage-point changes."""
    rows = df[(df["state"] == NATIONAL) & (df["group"] == "By Year") & (df["sex"] == "All Sexes")
              & df["year"].isin(FULL_YEARS) & df["age_group"].isin(AGE_BANDS)]
    table = rows.pivot_table(index="age_group", columns="year", values="covid_share_pct",
                             aggfunc="first").reindex(AGE_BANDS)
    table.columns = [f"share_{year}_pct" for year in table.columns]
    table["change_2020_2021_pp"] = table["share_2021_pct"] - table["share_2020_pct"]
    table["change_2021_2022_pp"] = table["share_2022_pct"] - table["share_2021_pct"]
    print_heading("S7. COVID-19 share of deaths by age band and year (United States)")
    print_table(table, decimals=1)
    print_note("Percentage-point changes compare shares, not rates: a change can come from COVID-19 "
               "deaths or from deaths from other causes in the same group.")
    return table


def run_sensitivity(df_clean: pd.DataFrame, results: dict) -> dict[str, pd.DataFrame]:
    """Run all sensitivity analyses and build a one-row-per-check summary."""
    print_title("SENSITIVITY ANALYSES (exploratory)")
    out = {
        "s1_reporting_level_and_partial_periods": periods(df_clean),
        "s2_reconciliation_by_measure": reconciliation(df_clean),
        "s3_s4_suppression_and_pooling": suppression_and_pooling(df_clean),
        "s5_s6_ranking_stability": ranking_stability(df_clean),
        "s7_age_share_changes": age_changes(df_clean),
    }
    corr = results["correlation"].set_index("data")
    pool = out["s3_s4_suppression_and_pooling"]
    rank = out["s5_s6_ranking_stability"]
    s1 = out["s1_reporting_level_and_partial_periods"]["covid_share_pct"]
    age = out["s7_age_share_changes"]
    top_first, bottom_first = rank.index[0], rank.index[-1]
    summary = pd.DataFrame([
        ("Yearly vs monthly rows, 2020-2022", f"{s1.iloc[0]:.2f}%", f"{s1.iloc[1]:.2f}%",
         abs(s1.iloc[0] - s1.iloc[1]) < 0.005),
        ("Pooled vs mean of monthly shares (ranking)", "pooled ranking",
         f"Spearman {pool.attrs['spearman']:.2f}; top-10 overlap {pool.attrs['top10_overlap']}/10",
         pool.attrs["spearman"] > 0.9),
        ("Highest and lowest place in every year", f"{top_first} 1st, {bottom_first} last (pooled)",
         f"{top_first} ranked "
         + ", ".join(str(rank.loc[top_first, f"rank_{year}"]) for year in FULL_YEARS)
         + f"; {bottom_first} ranked "
         + ", ".join(str(rank.loc[bottom_first, f"rank_{year}"]) for year in FULL_YEARS)
         + f" of {len(rank)}",
         all(rank.loc[top_first, f"rank_{y}"] <= 3 for y in FULL_YEARS)
         and all(rank.loc[bottom_first, f"rank_{y}"] >= len(rank) - 2 for y in FULL_YEARS)),
        ("Correlation: all months vs from April 2020",
         f"Spearman {corr.loc['All complete months', 'spearman']:+.2f}",
         f"Spearman {corr.loc['From April 2020 (after COVID-19 arrived)', 'spearman']:+.2f}",
         abs(corr.loc["From April 2020 (after COVID-19 arrived)", "spearman"]) < 0.3),
        ("Correlation: levels vs month-on-month changes",
         f"Spearman {corr.loc['All complete months', 'spearman']:+.2f}",
         f"Spearman {corr.loc['Month-on-month changes', 'spearman']:+.2f}",
         (corr.loc["All complete months", "spearman"] > 0)
         == (corr.loc["Month-on-month changes", "spearman"] > 0)),
        ("Peak age band for COVID-19 share, by year", "same band each year?",
         ", ".join(f"{c[6:10]}: {age[c].idxmax()}" for c in age.columns if c.startswith("share_")),
         age[[c for c in age.columns if c.startswith("share_")]].idxmax().nunique() == 1),
    ], columns=["check", "primary", "alternative", "conclusion_unchanged"])
    print_heading("Summary: does the main conclusion hold?")
    print_table(summary, index=False)
    print_note("False means the alternative choice changes the picture; the report discusses each such "
               "case instead of hiding it.")
    out["sensitivity_summary"] = summary
    return out

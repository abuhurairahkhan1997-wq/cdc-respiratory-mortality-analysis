"""Stage 5: six analytical questions. Each picks one reporting level of every dimension, so
no death is counted twice.
"""

import numpy as np
import pandas as pd

from src.config import (
    AGE_BANDS,
    FULL_YEARS,
    MIN_BASE_FOR_PCT,
    MIN_DEATHS_FOR_STABLE_PCT,
    MONTHS,
    NATIONAL,
)
from src.preprocessing import national_months
from src.reporting import (
    month_label,
    print_heading,
    print_note,
    print_question,
    print_table,
    print_title,
)


def largest_cell(table: pd.DataFrame) -> tuple:
    """Return the row label and column label of the largest value in a table."""
    row, column = np.unravel_index(np.nanargmax(table.to_numpy(dtype=float)), table.shape)
    return table.index[row], table.columns[column]


def analyse(df_clean: pd.DataFrame) -> dict:
    """Answer the six analytical questions, print each result, and return them for the charts."""
    print_title("STAGE 5 - DATA ANALYSIS (six questions)")
    results = {}
    results["monthly"] = answer_descriptive(df_clean)
    results["age_sex"], results["age_sex_share"] = answer_age_and_sex(df_clean)
    results["trend"] = answer_trend(results["monthly"])
    results["ranking"], results["national_share"] = answer_ranking(df_clean)
    results["correlation"] = answer_relationship(results["monthly"])
    results["pneumonia_share"] = answer_pneumonia(df_clean)
    return results


def answer_descriptive(df_clean: pd.DataFrame) -> pd.DataFrame:
    """Question 1: summarise national monthly deaths for each cause."""
    monthly = national_months(df_clean)
    print_question(
        1, "Descriptive summary",
        "How were national monthly COVID-19, pneumonia and influenza deaths distributed?",
        f"United States, all sexes, all ages, {len(monthly)} complete months "
        f"({month_label(monthly['start_date'].iloc[0])} to {month_label(monthly['start_date'].iloc[-1])})",
        "covid_deaths, pneumonia_deaths, influenza_deaths, combined_deaths, total_deaths",
        "agg() on one row per month; IQR = upper quartile minus lower quartile")
    columns = ["covid_deaths", "pneumonia_deaths", "influenza_deaths", "combined_deaths", "total_deaths"]
    values = monthly[columns].astype(float)
    summary = values.agg(["count", "sum", "mean", "median", "std", "min", "max"]).T
    summary["q1"] = values.quantile(0.25)
    summary["q3"] = values.quantile(0.75)
    summary["iqr"] = summary["q3"] - summary["q1"]
    skewness = values.skew()
    print_heading("Deaths per month in the United States")
    print_table(summary[["count", "sum", "mean", "median", "std"]], decimals=0)
    print()
    print_table(summary[["min", "q1", "q3", "max", "iqr"]], decimals=0)
    print("\nSkewness (0 = symmetric, above 1 = strongly skewed)\n  "
          + ", ".join(f"{name.split('_')[0]} {value:.1f}" for name, value in skewness.items()))

    covid, flu = summary.loc["covid_deaths"], summary.loc["influenza_deaths"]
    overlap = int(monthly["pneumonia_covid_deaths"].sum())
    print_heading("Answer")
    print_note(f"A middle month had {covid['median']:,.0f} COVID-19 deaths, but the mean was "
               f"{covid['mean']:,.0f} because a few months were far worse (highest {covid['max']:,.0f}). "
               f"Influenza was much smaller: {flu['sum']:,.0f} deaths in total against {covid['sum']:,.0f}.")
    if covid["std"] > covid["mean"]:
        print_note(f"The standard deviation ({covid['std']:,.0f}) is larger than the mean, so COVID-19 "
                   "deaths are far from a normal curve. The median and IQR describe a typical month better.")
    print_note(f"Limitation: the causes overlap. {overlap:,} deaths involved both pneumonia and COVID-19, "
               "so the three columns must not be added. combined_deaths counts each death once.")
    return monthly


def answer_age_and_sex(df_clean: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Question 2: compare COVID-19 counts and shares across age bands and sexes."""
    keep = (
        (df_clean["state"] == NATIONAL) & (df_clean["group"] == "By Year")
        & df_clean["year"].isin(FULL_YEARS) & df_clean["sex"].isin(["Male", "Female"])
        & df_clean["age_group"].isin(AGE_BANDS)
    )
    selected = df_clean[keep]
    print_question(
        2, "Grouped comparison",
        "How did COVID-19 deaths, and their share of all deaths, differ by age group and sex?",
        f"United States, 2020-2022, Male and Female, 11 age bands that do not overlap ({len(selected)} rows, "
        f"{int(selected['covid_deaths'].isna().sum())} hidden counts)",
        "covid_deaths (numerator), total_deaths (denominator)",
        "groupby() with agg(); share = COVID-19 deaths / all deaths x 100; pivot_table()")

    # min_count=1 keeps a group missing if all its counts are hidden, instead of 0.
    age_sex = (selected.groupby(["age_group", "sex"])
               .agg(covid_deaths=("covid_deaths", lambda values: values.sum(min_count=1)),
                    total_deaths=("total_deaths", lambda values: values.sum(min_count=1)))
               .reset_index())
    age_sex["covid_share_pct"] = (age_sex["covid_deaths"].astype(float)
                                  / age_sex["total_deaths"].astype(float) * 100)
    counts = age_sex.pivot_table(index="age_group", columns="sex", values="covid_deaths",
                                 aggfunc="sum").reindex(AGE_BANDS)
    share = age_sex.pivot_table(index="age_group", columns="sex", values="covid_share_pct",
                                aggfunc="first").reindex(AGE_BANDS)
    all_causes = age_sex.pivot_table(index="age_group", columns="sex", values="total_deaths",
                                     aggfunc="sum").reindex(AGE_BANDS).astype(float)

    table = pd.DataFrame({
        "female_deaths": counts["Female"].astype(int), "male_deaths": counts["Male"].astype(int),
        "female_%": share["Female"], "male_%": share["Male"],
        "gap": share["Male"] - share["Female"],
        "%_of_covid": counts.sum(axis=1) / counts.to_numpy().sum() * 100,
        "M/F_all_causes": all_causes["Male"] / all_causes["Female"],
    })
    print_heading("COVID-19 deaths and share of all deaths, by age and sex")
    print_table(table)
    print("female_% and male_% = COVID-19 share of that group's deaths; gap = male minus female")
    print("%_of_covid = the band's share of all COVID-19 deaths")
    print("M/F_all_causes = male deaths from any cause for each female death")

    by_sex = age_sex.groupby("sex")[["covid_deaths", "total_deaths"]].sum().astype(int)
    by_sex["share_%"] = by_sex["covid_deaths"] / by_sex["total_deaths"] * 100
    print_heading("Both sexes, all ages")
    print_table(by_sex)

    most_deaths = table["%_of_covid"].idxmax()
    top = age_sex.loc[age_sex["covid_share_pct"].idxmax()]
    aged_65_plus = table.loc[["65-74 years", "75-84 years", "85 years and over"], "%_of_covid"].sum()
    print_heading("Answer")
    print_note(f"The {most_deaths} band had the most COVID-19 deaths "
               f"({table.loc[most_deaths, '%_of_covid']:.1f}% of them), and people aged 65 "
               f"and over made up {aged_65_plus:.1f}%. The largest share of a group's own "
               f"deaths was in {top['sex'].lower()}s aged {top['age_group']} "
               f"({top['covid_share_pct']:.1f}%).")
    print_note("From age 1 to 44 the share was higher in females, although more males died with COVID-19. "
               "Far more males than females of that age died from any cause "
               f"({table.loc['15-24 years', 'M/F_all_causes']:.1f} to 1 at ages 15-24), so COVID-19 was a "
               "smaller part of the male total.")
    if not female_higher_when_young(share):
        raise ValueError("The statement about ages 1 to 44 in Question 2 no longer matches the data.")
    print_note("Limitation: this is a share of deaths, not a person's risk of dying. Risk needs population "
               "figures, which this file does not contain.")
    return age_sex, share


def female_higher_when_young(share: pd.DataFrame) -> bool:
    """Check that the female share is the higher one in every band from age 1 to 44."""
    young = share.loc["1-4 years":"35-44 years"]
    return bool((young["Female"] > young["Male"]).all())


def answer_trend(monthly: pd.DataFrame) -> pd.DataFrame:
    """Question 3: follow national monthly COVID-19 deaths over time."""
    print_question(
        3, "Trend over time",
        "How did monthly COVID-19 deaths change across the United States, and when were the peaks?",
        f"United States, all sexes, all ages, {len(monthly)} complete months",
        "start_date, covid_deaths, total_deaths",
        "sort by date; change from the previous month; pivot_table() by year and month; rolling(12) average "
        "and the same month a year earlier, which both allow for the yearly cycle")
    trend = monthly[["start_date", "year", "month", "covid_deaths", "total_deaths"]].copy()
    trend["covid_deaths"] = trend["covid_deaths"].astype(float)
    previous = trend["covid_deaths"].shift(1)
    trend["change"] = trend["covid_deaths"] - previous
    # Percentages need a previous month that exists and is not tiny.
    trend["change_pct"] = (trend["change"] / previous * 100).where(previous >= MIN_BASE_FOR_PCT)
    trend["covid_share_pct"] = trend["covid_deaths"] / trend["total_deaths"].astype(float) * 100
    trend["label"] = trend["start_date"].map(month_label)
    # No month is missing (Check 7), so 12 rows are exactly 12 months. The window looks back only.
    trend["average_12_months"] = trend["covid_deaths"].rolling(12).mean()
    year_earlier = trend["covid_deaths"].shift(12)
    trend["vs_year_earlier_%"] = ((trend["covid_deaths"] / year_earlier - 1) * 100
                                  ).where(year_earlier >= MIN_BASE_FOR_PCT)

    print_heading("COVID-19 deaths by calendar month and year")
    calendar = trend.pivot_table(index="month", columns="year", values="covid_deaths", aggfunc="sum")
    calendar.index = MONTHS
    print_table(calendar, decimals=0)

    columns = ["label", "covid_deaths", "change", "change_pct", "covid_share_pct"]
    print_heading("Five highest months")
    whole = {"covid_deaths": int, "change": int}
    print_table(trend.nlargest(5, "covid_deaths")[columns].astype(whole), index=False)
    since_april_2020 = trend[trend["start_date"] >= "2020-04-01"]
    print_heading("Five lowest months since the first wave (April 2020 onwards)")
    print_table(since_april_2020.nsmallest(5, "covid_deaths")[columns].astype(whole), index=False)
    print_heading("Largest rise and largest fall from one month to the next")
    print_table(trend.loc[[trend["change"].idxmax(), trend["change"].idxmin()], columns].astype(whole),
                index=False)

    winters = []
    for year in [2020, 2021, 2022]:
        in_winter = trend["start_date"].between(f"{year}-12-01", f"{year + 1}-02-01")
        after_winter = trend["start_date"].between(f"{year + 1}-03-01", f"{year + 1}-08-01")
        winters.append({
            "winter": f"Dec {year} - Feb {year + 1}",
            "winter_mean_per_month": trend.loc[in_winter, "covid_deaths"].mean(),
            "next_Mar-Aug_mean": trend.loc[after_winter, "covid_deaths"].mean(),
        })
    winter_table = pd.DataFrame(winters)
    print_heading("Winters compared with the following March to August")
    print_table(winter_table, decimals=0, index=False)

    print_heading("Underlying trend: average of the last 12 months, and change from a year earlier")
    year_ends = trend[(trend["month"] == 12) | (trend.index == trend.index[-1])]
    print_table(year_ends[["label", "covid_deaths", "average_12_months", "vs_year_earlier_%"]]
                .astype({"covid_deaths": int}), index=False)

    peak = trend.loc[trend["covid_deaths"].idxmax()]
    smooth_peak, latest = trend.loc[trend["average_12_months"].idxmax()], trend.iloc[-1]
    low = since_april_2020.loc[since_april_2020["covid_deaths"].idxmin()]
    print_heading("Answer")
    print_note(f"Deaths came in waves. The highest month was {peak['label']} with "
               f"{peak['covid_deaths']:,.0f} deaths, {peak['covid_share_pct']:.1f}% of all deaths "
               "that month. The lowest month since the "
               f"first wave was {low['label']} with {low['covid_deaths']:,.0f}. Each winter was higher than "
               "the spring and summer after it, and each winter was lower than the one before.")
    print_note(f"The 12-month average was highest in the year to {smooth_peak['label']} "
               f"({smooth_peak['average_12_months']:,.0f} deaths a month) and had fallen to "
               f"{latest['average_12_months']:,.0f} by {latest['label']}.")
    print_note("Limitation: three winters are too few to prove a fixed season. July and August 2023 may "
               "be slightly low, because some death certificates reach CDC late. No percentage is shown "
               f"where the earlier month had fewer than {MIN_BASE_FOR_PCT:,} deaths.")
    # Guard the wording above: stop if the data ever stop supporting it.
    if not ((winter_table["winter_mean_per_month"] > winter_table["next_Mar-Aug_mean"]).all()
            and winter_table["winter_mean_per_month"].is_monotonic_decreasing):
        raise ValueError("The winter statement in Question 3 no longer matches the data.")
    return trend


def answer_ranking(df_clean: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    """Question 4: rank jurisdictions by the share of deaths involving COVID-19."""
    one_row_per_place = (df_clean["sex"] == "All Sexes") & (df_clean["age_group"] == "All Ages")
    yearly = df_clean[one_row_per_place & (df_clean["group"] == "By Year")
                      & df_clean["year"].isin(FULL_YEARS)]
    places = yearly[yearly["state"] != NATIONAL]
    print_question(
        4, "Ranking",
        "Which jurisdictions had the highest and lowest share of deaths involving COVID-19?",
        f"{places['state'].nunique()} jurisdictions (50 states, DC, New York City, Puerto Rico), 2020-2022, "
        f"all sexes, all ages ({len(places)} rows, {int(places['covid_deaths'].isna().sum())} hidden counts)",
        "covid_deaths (numerator), total_deaths (denominator)",
        "add up three full years for each place, divide, then sort_values()")
    ranking = (places.groupby("state")
               .agg(years=("covid_deaths", "count"), covid_deaths=("covid_deaths", "sum"),
                    total_deaths=("total_deaths", "sum")).astype(int))
    ranking["covid_share_pct"] = ranking["covid_deaths"] / ranking["total_deaths"] * 100
    ranking = ranking.sort_values("covid_share_pct", ascending=False).reset_index()
    ranking.insert(0, "rank", ranking.index + 1)

    national = yearly[yearly["state"] == NATIONAL]
    national_share = national["covid_deaths"].sum() / national["total_deaths"].sum() * 100
    print_heading("Ten highest")
    print_table(ranking.head(10), decimals=2, index=False)
    print_heading("Ten lowest")
    print_table(ranking.tail(10), decimals=2, index=False)
    position = np.where(ranking["covid_share_pct"] > national_share, "above", "at or below")
    print_heading(f"Compared with the United States as a whole ({national_share:.2f}%)")
    print(pd.Series(position).value_counts().rename("jurisdictions").to_string())

    first, last = ranking.iloc[0], ranking.iloc[-1]
    print_heading("Answer")
    print_note(f"{first['state']} had the highest share ({first['covid_share_pct']:.1f}% of deaths) and "
               f"{last['state']} the lowest ({last['covid_share_pct']:.1f}%), a "
               f"{first['covid_share_pct'] / last['covid_share_pct']:.1f}-fold difference.")
    print_note("Limitation: this is not a league table of health care. Age, other causes of death, testing "
               "and the timing of waves all affect the share. New York excludes New York City.")
    return ranking, national_share


def answer_relationship(monthly: pd.DataFrame) -> pd.DataFrame:
    """Question 5: measure how monthly COVID-19 and influenza deaths moved together."""
    print_question(
        5, "Relationship",
        "Did monthly COVID-19 and influenza deaths move together across the United States?",
        f"United States, all sexes, all ages, {len(monthly)} complete months with both counts",
        "covid_deaths, influenza_deaths",
        "DataFrame.corr(): Pearson (straight line) and Spearman (rank order), then repeated on parts of the "
        "data to see whether the answer holds")
    pair = monthly[["covid_deaths", "influenza_deaths"]].astype(float)
    versions = {
        "All complete months": pair,
        "From April 2020 (after COVID-19 arrived)": pair[monthly["start_date"] >= "2020-04-01"],
        "Month-on-month changes": pair.diff().dropna(),
    }
    for year, rows in pair.groupby(monthly["year"].astype(int)):
        versions[f"Within {year}{' (Jan-Aug)' if year == 2023 else ''}"] = rows
    correlation = pd.DataFrame([
        {"data": label, "pairs": len(data),
         "pearson": data.corr(method="pearson").iloc[0, 1],
         "spearman": data.corr(method="spearman").iloc[0, 1]}
        for label, data in versions.items()])
    correlation.insert(3, "r_squared", correlation["pearson"] ** 2)
    print_heading("Correlation coefficients (-1 to +1)")
    print_table(correlation, decimals=2, index=False)

    pearson, r_squared, spearman = correlation.loc[0, ["pearson", "r_squared", "spearman"]]
    within = correlation[correlation["data"].str.startswith("Within")].set_index("data")["spearman"]
    low_flu = monthly[monthly["start_date"].between("2020-05-01", "2021-11-01")]
    print_heading("Answer")
    print_note(f"Over all {len(pair)} months together the link was weak (Pearson {pearson:.2f}, Spearman "
               f"{spearman:.2f}). Inside single years Spearman ranged from {within.min():+.2f} to "
               f"{within.max():+.2f}. There was no consistent relationship, "
               "so the overall figure must not be quoted on its own.")
    print_note(f"r squared is {r_squared:.2f}: over all months, a straight line links only {r_squared:.0%} "
               "of the variation in one count to the other.")
    print_note(f"Influenza deaths stayed between {int(low_flu['influenza_deaths'].min()):,} and "
               f"{int(low_flu['influenza_deaths'].max()):,} a month from May 2020 to November 2021, while "
               "COVID-19 deaths rose and fell by tens of thousands.")
    print_note("Limitation: one year gives only 8 to 12 points. Months follow one another, so they are not "
               "independent, and no significance test is claimed. A few deaths are in both columns. Both "
               "causes can rise in winter, so moving together would not show that one causes the other.")
    return correlation


def answer_pneumonia(df_clean: pd.DataFrame) -> pd.DataFrame:
    """Question 6: find what share of COVID-19 deaths also involved pneumonia."""
    keep = (
        (df_clean["state"] == NATIONAL) & (df_clean["group"] == "By Year")
        & df_clean["year"].isin(FULL_YEARS) & (df_clean["sex"] == "All Sexes")
        & df_clean["age_group"].isin(AGE_BANDS + ["All Ages"])
    )
    selected = df_clean[keep].copy()
    print_question(
        6, "Pneumonia involvement",
        "What share of deaths involving COVID-19 also involved pneumonia, and did it vary by age and "
        "year?",
        f"United States, all sexes, 2020-2022, 11 age bands plus the published all-ages row ({len(selected)} "
        f"rows, {int(selected['pneumonia_covid_deaths'].isna().sum())} hidden counts)",
        "pneumonia_covid_deaths (numerator), covid_deaths (denominator)",
        "share = deaths with both / COVID-19 deaths x 100. The numerator is part of the denominator. "
        "CDC's pneumonia count (J12-J18) excludes deaths that also involved influenza")
    usable = selected["covid_deaths"].where(selected["covid_deaths"] > 0).astype(float)
    selected["pneumonia_share_pct"] = selected["pneumonia_covid_deaths"].astype(float) / usable * 100
    order = AGE_BANDS + ["All Ages"]
    share = selected.pivot_table(index="age_group", columns="year",
                                 values="pneumonia_share_pct", aggfunc="first").reindex(order)
    deaths = selected.pivot_table(index="age_group", columns="year", values="covid_deaths",
                                  aggfunc="sum").reindex(order).astype(int)
    table = share.add_prefix("share_%_").join(deaths.add_prefix("deaths_"))
    table.columns.name = None
    print_heading("Share of deaths involving COVID-19 that also involved pneumonia")
    print_table(table)

    small = int((deaths < MIN_DEATHS_FOR_STABLE_PCT).sum().sum())
    overall = share.loc["All Ages"]
    adults = share.loc["25-34 years":"85 years and over"]
    print_heading("Answer")
    print_note(f"Pneumonia was recorded in {overall[2020]:.1f}% of COVID-19 deaths in 2020, "
               f"{overall[2021]:.1f}% in 2021 and {overall[2022]:.1f}% in 2022. Among adults "
               "aged 25 and over, the 2021 share was highest at "
               f"{adults[2021].idxmax()} ({adults[2021].max():.1f}%) and lowest at {adults[2021].idxmin()} "
               f"({adults[2021].min():.1f}%).")
    from_15 = share.loc["15-24 years":"85 years and over"]
    lower_everywhere = bool((from_15[2022] < from_15[2021]).all())
    print_note(f"From 2021 to 2022 the all-ages share changed by {overall[2022] - overall[2021]:+.1f} "
               f"percentage points; it was lower in every age group from 15 years: "
               f"{'yes' if lower_everywhere else 'no'}.")
    print_note(f"Limitation: {small} cells rest on fewer than {MIN_DEATHS_FOR_STABLE_PCT} COVID-19 deaths, "
               "all in children, so their percentages jump around. The figures show what was written on "
               "death certificates, and pneumonia here excludes deaths that also involved influenza. "
               "They do not show why the share changed.")
    return share

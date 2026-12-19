"""Analytical results, each recalculated independently from the raw text where practical."""

import math

import pandas as pd
import pytest

from src.config import NATIONAL


def national_monthly(raw_rows, measure):
    """Complete national monthly counts, Jan 2020 to Aug 2023, from the raw text."""
    out = {}
    for r in raw_rows:
        if (r["Group"] == "By Month" and r["State"] == NATIONAL and r["Sex"] == "All Sexes"
                and r["Age Group"] == "All Ages"):
            key = (int(float(r["Year"])), int(float(r["Month"])))
            if key < (2023, 9):
                out[key] = int(r[measure].replace(",", ""))
    return dict(sorted(out.items()))


def test_monthly_summary(pipeline, raw_rows):
    months = national_monthly(raw_rows, "COVID-19 Deaths")
    values = sorted(months.values())
    assert len(values) == 44
    median = (values[21] + values[22]) / 2
    trend = pipeline["results"]["trend"]
    assert trend["covid_deaths"].median() == pytest.approx(median)
    assert trend["covid_deaths"].mean() == pytest.approx(sum(values) / 44)
    assert max(months, key=months.get) == (2021, 1) and max(values) == 105_565


def test_partial_month_excluded(pipeline):
    assert pipeline["results"]["monthly"]["start_date"].max() == pd.Timestamp("2023-08-01")


def test_ranking_extremes(pipeline):
    ranking = pipeline["results"]["ranking"]
    assert len(ranking) == 53
    assert ranking.iloc[0]["state"] == "New York City"
    assert ranking.iloc[-1]["state"] == "Vermont"
    assert ranking.iloc[0]["covid_share_pct"] == pytest.approx(37_179 / 206_287 * 100, abs=1e-6)


def test_proportional_mortality_uses_pooled_counts(pipeline):
    clean = pipeline["clean"]
    rows = clean[(clean["state"] == "Vermont") & (clean["group"] == "By Year")
                 & (clean["sex"] == "All Sexes") & (clean["age_group"] == "All Ages")
                 & clean["year"].isin([2020, 2021, 2022])]
    expected = rows["covid_deaths"].sum() / rows["total_deaths"].sum() * 100
    ranking = pipeline["results"]["ranking"].set_index("state")
    assert ranking.loc["Vermont", "covid_share_pct"] == pytest.approx(expected)


def ranks(values):
    """Average ranks, written out by hand for an independent Spearman."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    out = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for k in range(i, j + 1):
            out[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return out


def pearson(x, y):
    """Plain Pearson correlation."""
    mx, my = sum(x) / len(x), sum(y) / len(y)
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y, strict=True))
    return sxy / math.sqrt(sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y))


def test_correlation_independent(pipeline, raw_rows):
    covid = list(national_monthly(raw_rows, "COVID-19 Deaths").values())
    flu = list(national_monthly(raw_rows, "Influenza Deaths").values())
    table = pipeline["results"]["correlation"].set_index("data")
    row = table.loc["All complete months"]
    assert row["pairs"] == 44
    assert row["pearson"] == pytest.approx(pearson(covid, flu), abs=1e-9)
    assert row["spearman"] == pytest.approx(pearson(ranks(covid), ranks(flu)), abs=1e-9)


def test_pneumonia_share(pipeline):
    share = pipeline["results"]["pneumonia_share"]
    assert share.loc["All Ages", 2021] == pytest.approx(259_613 / 463_263 * 100)
    from_15 = share.loc["15-24 years":"85 years and over"]
    assert (from_15[2022] < from_15[2021]).all()


def test_age_sex_shares(pipeline):
    share = pipeline["results"]["age_sex_share"]
    assert share.stack().idxmax() == ("75-84 years", "Male")


def test_sensitivity_summary_is_computed(pipeline):
    summary = pipeline["sensitivity"]["sensitivity_summary"]
    assert len(summary) == 6 and summary["conclusion_unchanged"].dtype == bool

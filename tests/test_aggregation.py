"""Aggregation: the chosen levels never overlap, and parts add up to the published totals.

The expected totals are recalculated here from the raw text with the csv module only,
independently of the pandas code under test.
"""

from collections import defaultdict

from src.config import AGE_BANDS, NATIONAL, OUTSIDE_US_TOTAL


def number(text: str) -> int:
    """Raw text such as '1,234' to an integer."""
    return int(text.replace(",", ""))


def independent_totals(rows, measure="COVID-19 Deaths"):
    """Sum 2020-2022 yearly counts for several mutually exclusive splits."""
    out = defaultdict(int)
    for r in rows:
        if r["Group"] != "By Year" or r["Year"] not in {"2020", "2021", "2022"} or not r[measure]:
            continue
        value = number(r[measure])
        us, all_sexes = r["State"] == NATIONAL, r["Sex"] == "All Sexes"
        all_ages = r["Age Group"] == "All Ages"
        if us and all_sexes and all_ages:
            out["published"] += value
        if us and not all_sexes and all_ages:
            out["male_plus_female"] += value
        if us and all_sexes and r["Age Group"] in AGE_BANDS:
            out["age_bands"] += value
        if r["State"] not in {NATIONAL, OUTSIDE_US_TOTAL} and all_sexes and all_ages:
            out["jurisdictions"] += value
    return out


def test_independent_covid_reconciliation(raw_rows):
    totals = independent_totals(raw_rows)
    assert totals["published"] == 1_095_090
    assert totals["male_plus_female"] == totals["age_bands"] == totals["jurisdictions"] == totals["published"]


def test_independent_all_cause_reconciliation(raw_rows):
    totals = independent_totals(raw_rows, "Total Deaths")
    assert totals["published"] == 10_150_748
    assert totals["jurisdictions"] == totals["published"]


def test_age_bands_do_not_overlap():
    edges = []
    for band in AGE_BANDS[1:-1]:
        low, high = band.replace(" years", "").split("-")
        edges.append((int(low), int(high)))
    for (_, high), (low_next, _) in zip(edges, edges[1:], strict=False):
        assert low_next == high + 1


def test_puerto_rico_outside_us_total(pipeline):
    table = pipeline["sensitivity"]["s2_reconciliation_by_measure"]
    covid = table[table["measure"] == "covid_deaths"]
    assert (covid["difference"] == 0).all()  # sum excludes Puerto Rico and matches exactly


def test_suppression_gap_is_reported_not_filled(pipeline):
    table = pipeline["sensitivity"]["s2_reconciliation_by_measure"]
    gaps = table[table["difference"] != 0]
    assert (gaps["hidden_jurisdiction_counts"] > 0).all()
    assert (gaps["difference"] < 0).all()

"""Quality checks and cleaning: hidden counts stay hidden, values are unchanged, nothing is dropped."""

import pandas as pd

from src.config import MEASURES, RAW_MEASURES
from src.data_quality import iqr_limits, text_to_number


def test_text_to_number_keeps_blanks_missing():
    values = text_to_number(pd.Series(["1,146,774", " 7 ", None, ""]))
    assert values.iloc[0] == 1_146_774 and values.iloc[1] == 7
    assert values.iloc[2:].isna().all()  # a blank is never turned into zero


def test_iqr_limits():
    low, high = iqr_limits(pd.Series([1, 2, 3, 4, 5, 6, 7, 8]))
    assert (low, high) == (-2.5, 11.5)


def test_eight_checks_reported(pipeline):
    assert list(pipeline["checks"]["check"]) == list(range(1, 9))


def test_blank_counts_match_footnote(pipeline):
    raw = pipeline["raw"]
    blank = raw[RAW_MEASURES].isna().any(axis=1)
    assert blank.sum() == 97_896
    assert (blank == raw["Footnote"].notna()).all()


def test_no_duplicate_keys(pipeline):
    assert pipeline["findings"]["duplicates"] == 0


def test_cleaning_keeps_every_row_and_every_hidden_count(pipeline):
    raw, clean = pipeline["raw"], pipeline["clean"]
    assert len(clean) == len(raw)
    assert clean[MEASURES].isna().sum().sum() == raw[RAW_MEASURES].isna().sum().sum()
    assert clean["has_suppressed_count"].sum() == 97_896


def test_numbers_unchanged_by_cleaning(pipeline):
    raw, clean = pipeline["raw"], pipeline["clean"]
    for raw_name, name in zip(RAW_MEASURES, MEASURES, strict=True):
        restored = clean[name].dropna().map("{:,}".format)
        assert restored.equals(raw[raw_name].dropna())


def test_dates_parsed_and_partial_periods_flagged(pipeline):
    clean = pipeline["clean"]
    assert clean["start_date"].min() == pd.Timestamp("2020-01-01")
    assert clean["end_date"].max() == pd.Timestamp("2023-09-23")
    assert clean["is_partial_period"].sum() == 5_508


def test_cleaned_file_written(pipeline):
    saved = pd.read_csv(pipeline["clean_file"], low_memory=False)
    assert saved.shape == (137_700, 19)


def test_validation_all_pass(pipeline):
    assert (pipeline["validation"]["difference"] == 0).all()

"""Outputs: the figures and tables are written, and two runs give the same numbers."""

import contextlib
import io

import pandas as pd
from PIL import Image

from src.visualisation import visualise


def test_figures_written(pipeline, tmp_path):
    figures, tables = tmp_path / "figures", tmp_path / "tables"
    with contextlib.redirect_stdout(io.StringIO()):
        visualise(pipeline["clean"], pipeline["results"], figures, tables)
    pngs, svgs = sorted(figures.glob("*.png")), sorted(figures.glob("*.svg"))
    assert len(pngs) == 8 and len(svgs) == 8
    assert len(list(tables.glob("*_data.csv"))) == 8
    for png in pngs:
        dpi = Image.open(png).info.get("dpi", (0, 0))[0]
        assert round(dpi) == 300


def test_committed_tables_match_a_fresh_run(pipeline):
    """The tables shipped in results/ must equal what the code produces now."""
    from src.config import TABLES_DIR

    saved = pd.read_csv(TABLES_DIR / "q4_jurisdiction_ranking.csv")
    fresh = pipeline["results"]["ranking"].reset_index(drop=True)
    pd.testing.assert_series_equal(saved["state"], fresh["state"], check_names=False)
    assert (saved["covid_share_pct"] - fresh["covid_share_pct"]).abs().max() < 1e-4

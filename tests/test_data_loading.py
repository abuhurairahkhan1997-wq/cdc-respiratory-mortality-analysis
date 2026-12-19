"""Loading: the real snapshot loads intact; broken input stops the run with a clear message."""

import contextlib
import hashlib
import io

import pandas as pd
import pytest

from src.config import DATA_FILE, EXPECTED_SHA256
from src.data_loading import load_data
from tests.conftest import write_artificial_csv


def quiet_load(*args, **kwargs):
    """Call load_data without printing."""
    with contextlib.redirect_stdout(io.StringIO()):
        return load_data(*args, **kwargs)


def test_real_snapshot_shape_and_checksum():
    raw = quiet_load(DATA_FILE)
    assert raw.shape == (137_700, 16)
    assert hashlib.sha256(DATA_FILE.read_bytes()).hexdigest() == EXPECTED_SHA256


def test_counts_stay_text_on_loading():
    raw = quiet_load(DATA_FILE)
    # Commas keep large counts as text (object or string dtype, depending on the pandas version).
    assert not pd.api.types.is_numeric_dtype(raw["COVID-19 Deaths"])


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError, match="data/raw"):
        quiet_load(tmp_path / "absent.csv", expected_sha256=None)


def test_wrong_column_name(tmp_path, artificial_header):
    header = ["Covid Deaths" if h == "COVID-19 Deaths" else h for h in artificial_header]
    path = write_artificial_csv(tmp_path / "renamed.csv", header, [["x"] * 16])
    with pytest.raises(ValueError, match="Missing"):
        quiet_load(path, expected_sha256=None)


def test_repeated_column(tmp_path, artificial_header):
    header = artificial_header[:-1] + ["State"]
    path = write_artificial_csv(tmp_path / "repeated.csv", header, [["x"] * 16])
    with pytest.raises(ValueError, match="Repeated"):
        quiet_load(path, expected_sha256=None)


def test_header_only(tmp_path, artificial_header):
    path = write_artificial_csv(tmp_path / "header_only.csv", artificial_header, [])
    with pytest.raises(ValueError, match="no rows"):
        quiet_load(path, expected_sha256=None)


def test_checksum_mismatch(tmp_path, artificial_header):
    path = write_artificial_csv(tmp_path / "other.csv", artificial_header, [["x"] * 16])
    with pytest.raises(ValueError, match="not the verified snapshot"):
        quiet_load(path)

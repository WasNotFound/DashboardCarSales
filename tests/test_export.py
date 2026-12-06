"""Unit tests for the filtered CSV export."""

import io
from pathlib import Path

import duckdb
import pandas as pd
import pytest

from src.export import fetch_export_data, to_csv_bytes
from src.filters import build_where_clause

SAMPLE_CSV = (
    Path(__file__).resolve().parent.parent / "car_sales_sample_10k.csv"
).as_posix()


@pytest.fixture(scope="module")
def con():
    """Provide one in-memory DuckDB connection for the whole test module."""
    connection = duckdb.connect(database=":memory:")
    yield connection
    connection.close()


def test_export_returns_every_row_without_filter(con):
    assert len(fetch_export_data(con, SAMPLE_CSV)) == 10_000


def test_export_respects_filters(con):
    export_df = fetch_export_data(con, SAMPLE_CSV, build_where_clause(pays=["France"]))
    assert 0 < len(export_df) < 10_000
    assert set(export_df["Pays"]) == {"France"}


def test_export_is_capped_at_max_rows(con):
    assert len(fetch_export_data(con, SAMPLE_CSV, max_rows=100)) == 100


def test_export_is_empty_when_no_row_matches(con):
    assert fetch_export_data(con, SAMPLE_CSV, "1=0").empty


def test_csv_bytes_round_trip_keeps_rows_and_accents(con):
    export_df = fetch_export_data(con, SAMPLE_CSV, max_rows=50)
    csv_bytes = to_csv_bytes(export_df)
    assert csv_bytes.startswith(b"\xef\xbb\xbf")
    reloaded = pd.read_csv(io.BytesIO(csv_bytes), encoding="utf-8-sig")
    assert len(reloaded) == 50
    assert list(reloaded.columns) == list(export_df.columns)
    assert "Année" in reloaded.columns

"""Unit tests for the Commercial & Profitability tab queries and figures."""

from pathlib import Path

import duckdb
import plotly.graph_objects as go
import pytest

from src.tabs.commercial import (
    build_annual_trends_figure,
    build_discount_erosion_figure,
    build_monthly_seasonality_figure,
    build_top_brands_figure,
    fetch_annual_trends,
    fetch_discount_erosion,
    fetch_monthly_seasonality,
    fetch_top_brands,
)

SAMPLE_CSV = (
    Path(__file__).resolve().parent.parent / "car_sales_sample_10k.csv"
).as_posix()


@pytest.fixture(scope="module")
def con():
    """Provide one in-memory DuckDB connection for the whole test module."""
    connection = duckdb.connect(database=":memory:")
    yield connection
    connection.close()


# --- fetch_annual_trends ------------------------------------------------


def test_annual_trends_columns(con):
    trend_df = fetch_annual_trends(con, SAMPLE_CSV)
    assert list(trend_df.columns) == ["Année", "ca_millions", "marge_millions"]


def test_annual_trends_one_row_per_year_sorted(con):
    trend_df = fetch_annual_trends(con, SAMPLE_CSV)
    years = trend_df["Année"].tolist()
    expected_years = [
        row[0]
        for row in con.execute(
            f"SELECT DISTINCT Année FROM '{SAMPLE_CSV}' ORDER BY Année"
        ).fetchall()
    ]
    assert len(years) == len(set(years))
    assert years == expected_years


def test_annual_trends_margin_is_lower_than_revenue(con):
    trend_df = fetch_annual_trends(con, SAMPLE_CSV)
    assert not trend_df.empty
    assert (trend_df["marge_millions"] < trend_df["ca_millions"]).all()


# --- fetch_top_brands ---------------------------------------------------


@pytest.mark.parametrize("limit", [7, 3])
def test_top_brands_respects_limit(con, limit):
    brand_df = fetch_top_brands(con, SAMPLE_CSV, limit=limit)
    assert 0 < len(brand_df) <= limit


@pytest.mark.parametrize("limit", [7, 3])
def test_top_brands_sorted_by_revenue_descending(con, limit):
    brand_df = fetch_top_brands(con, SAMPLE_CSV, limit=limit)
    assert brand_df["ca_millions"].is_monotonic_decreasing


def test_top_3_brands_are_the_first_of_top_7(con):
    top7 = fetch_top_brands(con, SAMPLE_CSV, limit=7)
    top3 = fetch_top_brands(con, SAMPLE_CSV, limit=3)
    assert top3["ca_millions"].tolist() == top7["ca_millions"].head(3).tolist()


# --- fetch_discount_erosion ---------------------------------------------


def test_discount_erosion_columns(con):
    discount_df = fetch_discount_erosion(con, SAMPLE_CSV)
    assert list(discount_df.columns) == [
        "tranche_remise",
        "marge_moyenne",
        "volume_ventes",
    ]


def test_discount_erosion_volume_covers_full_sample(con):
    discount_df = fetch_discount_erosion(con, SAMPLE_CSV)
    assert discount_df["volume_ventes"].sum() == 10_000


# --- fetch_monthly_seasonality ------------------------------------------


def test_monthly_seasonality_columns(con):
    month_df = fetch_monthly_seasonality(con, SAMPLE_CSV)
    assert list(month_df.columns) == ["Mois", "ca_millions", "total_ventes"]


def test_monthly_seasonality_has_12_months_sorted(con):
    month_df = fetch_monthly_seasonality(con, SAMPLE_CSV)
    assert month_df["Mois"].tolist() == list(range(1, 13))


# --- empty results ------------------------------------------------------


@pytest.mark.parametrize(
    "fetch",
    [
        fetch_annual_trends,
        fetch_top_brands,
        fetch_discount_erosion,
        fetch_monthly_seasonality,
    ],
)
def test_fetch_returns_empty_dataframe_when_no_row_matches(con, fetch):
    assert fetch(con, SAMPLE_CSV, "1=0").empty


# --- figures ------------------------------------------------------------


@pytest.mark.parametrize(
    ("fetch", "build"),
    [
        (fetch_annual_trends, build_annual_trends_figure),
        (fetch_top_brands, build_top_brands_figure),
        (fetch_discount_erosion, build_discount_erosion_figure),
        (fetch_monthly_seasonality, build_monthly_seasonality_figure),
    ],
)
def test_build_figure_returns_plotly_figure_with_traces(con, fetch, build):
    fig = build(fetch(con, SAMPLE_CSV))
    assert isinstance(fig, go.Figure)
    assert len(fig.data) >= 1

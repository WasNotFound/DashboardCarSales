"""Unit tests for the sidebar WHERE clause builder and the KPI computation."""

from pathlib import Path

import duckdb
import pytest

from src.filters import build_where_clause
from src.kpis import _format_currency, compute_kpis

SAMPLE_CSV = (
    Path(__file__).resolve().parent.parent / "car_sales_sample_10k.csv"
).as_posix()


@pytest.fixture(scope="module")
def con():
    """Provide one in-memory DuckDB connection for the whole test module."""
    connection = duckdb.connect(database=":memory:")
    yield connection
    connection.close()


# --- build_where_clause -------------------------------------------------


def test_where_clause_without_filters_matches_everything():
    assert build_where_clause() == "1=1"


def test_where_clause_ignores_empty_lists():
    assert build_where_clause(pays=[], annees=[], carburants=[]) == "1=1"


def test_where_clause_single_country():
    assert build_where_clause(pays=["France"]) == "1=1 AND Pays IN ('France')"


def test_where_clause_years_are_unquoted_integers():
    assert build_where_clause(annees=[2023, 2024]) == "1=1 AND Année IN (2023, 2024)"


def test_where_clause_combines_all_filters_with_and():
    clause = build_where_clause(
        pays=["France", "USA"],
        annees=[2024],
        carburants=["Hybrid"],
        canaux=["Showroom"],
        clients=["Company"],
    )
    assert clause == (
        "1=1 AND Pays IN ('France', 'USA') AND Année IN (2024)"
        " AND Type_de_carburant IN ('Hybrid')"
        " AND Canal_de_vente IN ('Showroom')"
        " AND Type_de_client IN ('Company')"
    )


def test_where_clause_escapes_single_quotes():
    assert build_where_clause(pays=["Côte d'Ivoire"]) == (
        "1=1 AND Pays IN ('Côte d''Ivoire')"
    )


# --- compute_kpis -------------------------------------------------------


def test_kpis_on_full_sample(con):
    kpis = compute_kpis(con, SAMPLE_CSV)
    assert kpis["total_trans"] == 10_000
    assert kpis["total_rev"] > 0
    assert 0 < kpis["total_margin"] < kpis["total_rev"]
    assert kpis["total_units"] >= kpis["total_trans"]
    assert 1 <= kpis["avg_csat"] <= 5
    assert kpis["avg_delay"] > 0


def test_kpis_respect_where_clause(con):
    full = compute_kpis(con, SAMPLE_CSV)
    france = compute_kpis(con, SAMPLE_CSV, build_where_clause(pays=["France"]))
    assert 0 < france["total_trans"] < full["total_trans"]
    assert france["total_rev"] < full["total_rev"]


def test_kpis_per_country_add_up_to_total(con):
    full = compute_kpis(con, SAMPLE_CSV)
    countries = [
        row[0]
        for row in con.execute(f"SELECT DISTINCT Pays FROM '{SAMPLE_CSV}'").fetchall()
    ]
    per_country = [
        compute_kpis(con, SAMPLE_CSV, build_where_clause(pays=[country]))
        for country in countries
    ]
    assert sum(k["total_trans"] for k in per_country) == full["total_trans"]
    assert sum(k["total_units"] for k in per_country) == full["total_units"]
    assert sum(k["total_rev"] for k in per_country) == pytest.approx(full["total_rev"])


def test_kpis_return_zeros_when_no_row_matches(con):
    kpis = compute_kpis(con, SAMPLE_CSV, "1=0")
    assert kpis == {
        "total_trans": 0,
        "total_rev": 0.0,
        "total_margin": 0.0,
        "avg_margin_pct": 0.0,
        "total_units": 0,
        "avg_csat": 0.0,
        "avg_delay": 0.0,
    }


def test_kpis_blank_where_clause_means_no_filter(con):
    assert compute_kpis(con, SAMPLE_CSV, "  ") == compute_kpis(con, SAMPLE_CSV)


# --- _format_currency ---------------------------------------------------


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (2_500_000_000, "2.50 Md €"),
        (3_400_000, "3.40 M €"),
        (12_500, "12.5 k €"),
        (950, "950 €"),
        (0, "0 €"),
    ],
)
def test_format_currency_picks_the_right_unit(value, expected):
    assert _format_currency(value) == expected

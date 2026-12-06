"""KPI computation and Streamlit KPI metrics bar rendering for AutoBI."""

import duckdb
import streamlit as st


def compute_kpis(
    con: duckdb.DuckDBPyConnection, sql_path: str, where_sql: str = "1=1"
) -> dict[str, int | float]:
    """Compute core commercial, margin, CSAT, and delivery KPIs from DuckDB."""
    where_clause = where_sql.strip() if where_sql and where_sql.strip() else "1=1"
    query = f"""
    SELECT
        COUNT(*) AS total_trans,
        COALESCE(SUM(Revenu_total), 0) AS total_rev,
        COALESCE(SUM(Marge_totale), 0) AS total_margin,
        COALESCE(AVG("Marge_bénéfice_%"), 0) AS avg_margin_pct,
        COALESCE(SUM(Nombre_de_ventes), 0) AS total_units,
        COALESCE(AVG(Satisfaction_client), 0) AS avg_csat,
        COALESCE(AVG("Délai_livraison_jours"), 0) AS avg_delay
    FROM '{sql_path}'
    WHERE {where_clause}
    """
    row = con.execute(query).fetchone()
    return {
        "total_trans": int(row[0]),
        "total_rev": float(row[1]),
        "total_margin": float(row[2]),
        "avg_margin_pct": float(row[3]),
        "total_units": int(row[4]),
        "avg_csat": float(row[5]),
        "avg_delay": float(row[6]),
    }


def _format_currency(value: float) -> str:
    """Format monetary totals into a readable euro string (Md €, M €, k €, or €)."""
    abs_val = abs(value)
    if abs_val >= 1_000_000_000:
        return f"{value / 1_000_000_000:,.2f} Md €".replace(",", " ")
    if abs_val >= 1_000_000:
        return f"{value / 1_000_000:,.2f} M €".replace(",", " ")
    if abs_val >= 1_000:
        return f"{value / 1_000:,.1f} k €".replace(",", " ")
    return f"{value:,.0f} €".replace(",", " ")


def render_kpi_bar(kpis: dict) -> None:
    """Render 5 KPI metric cards across a horizontal Streamlit column layout."""
    col1, col2, col3, col4, col5 = st.columns(5)

    total_rev = float(kpis.get("total_rev", 0))
    total_margin = float(kpis.get("total_margin", 0))
    total_units = int(kpis.get("total_units", 0))
    total_trans = int(kpis.get("total_trans", 0))
    avg_margin_pct = float(kpis.get("avg_margin_pct", 0))
    avg_csat = float(kpis.get("avg_csat", 0))
    avg_delay = float(kpis.get("avg_delay", 0))

    col1.metric(
        label="Chiffre d'Affaires",
        value=_format_currency(total_rev),
        delta=f"Marge : {_format_currency(total_margin)}",
    )
    col2.metric(
        label="Véhicules Vendus",
        value=f"{total_units:,}".replace(",", " "),
        delta=f"{total_trans:,} transactions".replace(",", " "),
    )
    col3.metric(
        label="Taux de Marge Moyen",
        value=f"{avg_margin_pct:.2f} %",
    )
    col4.metric(
        label="Score CSAT",
        value=f"{avg_csat:.2f} / 5",
    )
    col5.metric(
        label="Délai de Livraison Moyen",
        value=f"{avg_delay:.1f} jours",
    )

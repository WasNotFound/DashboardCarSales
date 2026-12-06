"""Commercial & Profitability dashboard tab for AutoBI."""

import duckdb
import pandas as pd
import plotly.graph_objects as go
import streamlit as st


def fetch_annual_trends(
    con: duckdb.DuckDBPyConnection, sql_path: str, where_sql: str = "1=1"
) -> pd.DataFrame:
    """Query annual revenue and net margin totals (in millions of euros)."""
    where_clause = where_sql.strip() if where_sql and where_sql.strip() else "1=1"
    query = f"""
    SELECT
        Année,
        ROUND(SUM(Revenu_total) / 1e6, 2) AS ca_millions,
        ROUND(SUM(Marge_totale) / 1e6, 2) AS marge_millions
    FROM '{sql_path}'
    WHERE {where_clause}
    GROUP BY Année
    ORDER BY Année
    """
    return con.execute(query).df()


def build_annual_trends_figure(trend_df: pd.DataFrame) -> go.Figure:
    """Create a dual-axis Plotly figure comparing annual revenue and margin."""
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=trend_df["Année"],
            y=trend_df["ca_millions"],
            name="CA (M€)",
            marker_color="#2563EB",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=trend_df["Année"],
            y=trend_df["marge_millions"],
            name="Marge (M€)",
            yaxis="y2",
            mode="lines+markers",
            line=dict(color="#10B981", width=3),
        )
    )
    fig.update_layout(
        title="Évolution Annuelle : Chiffre d'Affaires vs Marge Nette",
        yaxis=dict(title="CA (M€)"),
        yaxis2=dict(title="Marge (M€)", overlaying="y", side="right"),
        legend=dict(x=0.01, y=0.99),
        hovermode="x unified",
        height=380,
        margin=dict(l=40, r=40, t=50, b=30),
    )
    return fig


def render_commercial_tab(
    con: duckdb.DuckDBPyConnection, sql_path: str, where_sql: str = "1=1"
) -> None:
    """Render the Commercial & Profitability tab."""
    col_left, col_right = st.columns([6, 4])

    with col_left:
        trend_df = fetch_annual_trends(con, sql_path, where_sql)
        if trend_df.empty:
            st.info("Aucune donnée disponible pour les filtres sélectionnés.")
        else:
            fig_trend = build_annual_trends_figure(trend_df)
            st.plotly_chart(fig_trend, use_container_width=True)

    with col_right:
        # Reserved for Top 7 Brands ranking (Branch #8)
        pass

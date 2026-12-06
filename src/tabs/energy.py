"""Energy Transition dashboard tab for AutoBI."""

import duckdb
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

FUEL_COLORS = {
    "Petrol": "#F59E0B",
    "Diesel": "#6B7280",
    "Hybrid": "#10B981",
    "Electric": "#2563EB",
}


def fetch_fuel_mix_by_year(
    con: duckdb.DuckDBPyConnection, sql_path: str, where_sql: str = "1=1"
) -> pd.DataFrame:
    """Query units sold per year and fuel type, with each fuel's yearly share (%)."""
    where_clause = where_sql.strip() if where_sql and where_sql.strip() else "1=1"
    query = f"""
    SELECT
        Année,
        Type_de_carburant,
        CAST(SUM(Nombre_de_ventes) AS BIGINT) AS total_ventes,
        ROUND(
            100.0 * SUM(Nombre_de_ventes)
            / SUM(SUM(Nombre_de_ventes)) OVER (PARTITION BY Année),
            2
        ) AS part_pct
    FROM '{sql_path}'
    WHERE {where_clause}
    GROUP BY Année, Type_de_carburant
    ORDER BY Année, Type_de_carburant
    """
    return con.execute(query).df()


def build_fuel_mix_figure(fuel_df: pd.DataFrame) -> go.Figure:
    """Build a 100% stacked area chart of the fuel-type mix over the years."""
    fig = px.area(
        fuel_df,
        x="Année",
        y="part_pct",
        color="Type_de_carburant",
        color_discrete_map=FUEL_COLORS,
        hover_data=["total_ventes"],
        labels={
            "Année": "Année",
            "part_pct": "Part des ventes (%)",
            "Type_de_carburant": "Carburant",
            "total_ventes": "Unités vendues",
        },
        title="Évolution du Mix Énergétique : Part des Ventes par Carburant",
    )
    fig.update_layout(
        yaxis=dict(range=[0, 100], ticksuffix=" %"),
        xaxis=dict(dtick=1),
        hovermode="x unified",
        height=400,
        margin=dict(l=40, r=20, t=50, b=30),
    )
    return fig


def fetch_fuel_mix_by_country(
    con: duckdb.DuckDBPyConnection, sql_path: str, where_sql: str = "1=1"
) -> pd.DataFrame:
    """Query units sold per country and fuel type, with each fuel's share (%) in its country."""
    where_clause = where_sql.strip() if where_sql and where_sql.strip() else "1=1"
    query = f"""
    SELECT
        Pays,
        Type_de_carburant,
        CAST(SUM(Nombre_de_ventes) AS BIGINT) AS total_ventes,
        ROUND(
            100.0 * SUM(Nombre_de_ventes)
            / SUM(SUM(Nombre_de_ventes)) OVER (PARTITION BY Pays),
            2
        ) AS part_pct
    FROM '{sql_path}'
    WHERE {where_clause}
    GROUP BY Pays, Type_de_carburant
    ORDER BY Pays, Type_de_carburant
    """
    return con.execute(query).df()


def build_fuel_by_country_figure(country_df: pd.DataFrame) -> go.Figure:
    """Build a horizontal 100% stacked bar chart of the fuel-type mix per country."""
    fig = px.bar(
        country_df,
        x="part_pct",
        y="Pays",
        color="Type_de_carburant",
        orientation="h",
        color_discrete_map=FUEL_COLORS,
        hover_data=["total_ventes"],
        labels={
            "Pays": "Pays",
            "part_pct": "Part des ventes (%)",
            "Type_de_carburant": "Carburant",
            "total_ventes": "Unités vendues",
        },
        title="Mix Énergétique par Pays : Part des Ventes par Carburant",
    )
    fig.update_layout(
        barmode="stack",
        xaxis=dict(range=[0, 100], ticksuffix=" %"),
        yaxis=dict(title="", categoryorder="category descending"),
        height=400,
        margin=dict(l=40, r=20, t=50, b=30),
    )
    return fig


def render_energy_tab(
    con: duckdb.DuckDBPyConnection, sql_path: str, where_sql: str = "1=1"
) -> None:
    """Render the Energy Transition tab."""
    fuel_df = fetch_fuel_mix_by_year(con, sql_path, where_sql)
    if fuel_df.empty:
        st.info("Aucune donnée de carburant disponible pour les filtres sélectionnés.")
        return

    fig_mix = build_fuel_mix_figure(fuel_df)
    st.plotly_chart(fig_mix, use_container_width=True)

    country_df = fetch_fuel_mix_by_country(con, sql_path, where_sql)
    if country_df.empty:
        st.info("Aucune donnée par pays disponible pour les filtres sélectionnés.")
    else:
        fig_country = build_fuel_by_country_figure(country_df)
        st.plotly_chart(fig_country, use_container_width=True)

"""Geographic analysis dashboard tab for AutoBI."""

import duckdb
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# French country names used in the dataset -> ISO-3 codes expected by Plotly maps.
COUNTRY_ISO3 = {
    "Allemagne": "DEU",
    "Brésil": "BRA",
    "France": "FRA",
    "Italie": "ITA",
    "Tunisie": "TUN",
    "USA": "USA",
}


def fetch_revenue_by_country(
    con: duckdb.DuckDBPyConnection, sql_path: str, where_sql: str = "1=1"
) -> pd.DataFrame:
    """Query revenue, margin (in millions of euros) and units sold per country."""
    where_clause = where_sql.strip() if where_sql and where_sql.strip() else "1=1"
    query = f"""
    SELECT
        Pays,
        ROUND(SUM(Revenu_total) / 1e6, 2) AS ca_millions,
        ROUND(SUM(Marge_totale) / 1e6, 2) AS marge_millions,
        CAST(SUM(Nombre_de_ventes) AS BIGINT) AS total_ventes
    FROM '{sql_path}'
    WHERE {where_clause}
    GROUP BY Pays
    ORDER BY ca_millions DESC
    """
    country_df = con.execute(query).df()
    country_df["iso3"] = country_df["Pays"].map(COUNTRY_ISO3)
    return country_df


def build_revenue_map_figure(country_df: pd.DataFrame) -> go.Figure:
    """Build a world choropleth map colored by revenue per country."""
    mapped_df = country_df.dropna(subset=["iso3"])
    fig = px.choropleth(
        mapped_df,
        locations="iso3",
        color="ca_millions",
        hover_name="Pays",
        hover_data={"iso3": False, "marge_millions": True, "total_ventes": True},
        color_continuous_scale="Blues",
        labels={
            "ca_millions": "CA (M€)",
            "marge_millions": "Marge (M€)",
            "total_ventes": "Unités vendues",
        },
        title="Répartition Géographique du Chiffre d'Affaires par Pays",
    )
    fig.update_geos(
        projection_type="natural earth",
        showcountries=True,
        countrycolor="#D1D5DB",
        showframe=False,
    )
    fig.update_layout(height=450, margin=dict(l=10, r=10, t=50, b=10))
    return fig


def fetch_top_dealers(
    con: duckdb.DuckDBPyConnection,
    sql_path: str,
    where_sql: str = "1=1",
    limit: int = 10,
) -> pd.DataFrame:
    """Query the top dealers ranked by total revenue (in millions of euros)."""
    where_clause = where_sql.strip() if where_sql and where_sql.strip() else "1=1"
    query = f"""
    SELECT
        Concessionnaire,
        Pays,
        ROUND(SUM(Revenu_total) / 1e6, 2) AS ca_millions,
        ROUND(SUM(Marge_totale) / 1e6, 2) AS marge_millions,
        CAST(SUM(Nombre_de_ventes) AS BIGINT) AS total_ventes
    FROM '{sql_path}'
    WHERE {where_clause}
    GROUP BY Concessionnaire, Pays
    ORDER BY ca_millions DESC
    LIMIT {int(limit)}
    """
    return con.execute(query).df()


def render_geo_tab(
    con: duckdb.DuckDBPyConnection, sql_path: str, where_sql: str = "1=1"
) -> None:
    """Render the Geographic analysis tab."""
    country_df = fetch_revenue_by_country(con, sql_path, where_sql)
    if country_df.empty:
        st.info("Aucune donnée géographique disponible pour les filtres sélectionnés.")
        return

    fig_map = build_revenue_map_figure(country_df)
    st.plotly_chart(fig_map, use_container_width=True)

    st.subheader("Top 10 des Concessionnaires par Chiffre d'Affaires")
    dealers_df = fetch_top_dealers(con, sql_path, where_sql, limit=10)
    if dealers_df.empty:
        st.info("Aucun concessionnaire disponible pour les filtres sélectionnés.")
    else:
        dealers_table = dealers_df.rename(
            columns={
                "ca_millions": "CA (M€)",
                "marge_millions": "Marge (M€)",
                "total_ventes": "Unités vendues",
            }
        )
        st.dataframe(dealers_table, use_container_width=True, hide_index=True)

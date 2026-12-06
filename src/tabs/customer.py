"""Customer Satisfaction dashboard tab for AutoBI."""

import duckdb
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

CLIENT_COLORS = {
    "Company": "#2563EB",
    "Individual": "#F59E0B",
}


def fetch_csat_by_channel(
    con: duckdb.DuckDBPyConnection, sql_path: str, where_sql: str = "1=1"
) -> pd.DataFrame:
    """Query the average CSAT score per sales channel and client type."""
    where_clause = where_sql.strip() if where_sql and where_sql.strip() else "1=1"
    query = f"""
    SELECT
        Canal_de_vente,
        Type_de_client,
        ROUND(AVG(Satisfaction_client), 2) AS csat_moyen,
        COUNT(*) AS nb_transactions
    FROM '{sql_path}'
    WHERE {where_clause}
    GROUP BY Canal_de_vente, Type_de_client
    ORDER BY Canal_de_vente, Type_de_client
    """
    return con.execute(query).df()


def build_csat_by_channel_figure(csat_df: pd.DataFrame) -> go.Figure:
    """Build a grouped bar chart of the average CSAT per channel, split by client type."""
    fig = px.bar(
        csat_df,
        x="Canal_de_vente",
        y="csat_moyen",
        color="Type_de_client",
        barmode="group",
        text="csat_moyen",
        color_discrete_map=CLIENT_COLORS,
        hover_data=["nb_transactions"],
        labels={
            "Canal_de_vente": "Canal de vente",
            "csat_moyen": "Score CSAT moyen (/5)",
            "Type_de_client": "Type de client",
            "nb_transactions": "Transactions",
        },
        title="Satisfaction Client Moyenne par Canal de Vente et Type de Client",
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(
        yaxis=dict(range=[0, 5.5]),
        xaxis_title="",
        height=400,
        margin=dict(l=40, r=20, t=50, b=30),
    )
    return fig


def render_customer_tab(
    con: duckdb.DuckDBPyConnection, sql_path: str, where_sql: str = "1=1"
) -> None:
    """Render the Customer Satisfaction tab."""
    csat_df = fetch_csat_by_channel(con, sql_path, where_sql)
    if csat_df.empty:
        st.info("Aucune donnée de satisfaction disponible pour les filtres sélectionnés.")
        return

    fig_csat = build_csat_by_channel_figure(csat_df)
    st.plotly_chart(fig_csat, use_container_width=True)

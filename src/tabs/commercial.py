"""Commercial & Profitability dashboard tab for AutoBI."""

import duckdb
import pandas as pd
import plotly.express as px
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


def fetch_top_brands(
    con: duckdb.DuckDBPyConnection,
    sql_path: str,
    where_sql: str = "1=1",
    limit: int = 7,
) -> pd.DataFrame:
    """Query the top car brands ranked by total revenue (in millions of euros)."""
    where_clause = where_sql.strip() if where_sql and where_sql.strip() else "1=1"
    query = f"""
    SELECT
        Marque,
        ROUND(SUM(Revenu_total) / 1e6, 2) AS ca_millions,
        ROUND(SUM(Marge_totale) / 1e6, 2) AS marge_millions,
        CAST(SUM(Nombre_de_ventes) AS BIGINT) AS total_ventes
    FROM '{sql_path}'
    WHERE {where_clause}
    GROUP BY Marque
    ORDER BY ca_millions DESC
    LIMIT {int(limit)}
    """
    return con.execute(query).df()


def build_top_brands_figure(brand_df: pd.DataFrame) -> go.Figure:
    """Build a horizontal Plotly bar chart sorted so the #1 brand appears at the top."""
    sorted_df = brand_df.sort_values("ca_millions", ascending=True)
    extra_hover = [
        col for col in ("marge_millions", "total_ventes") if col in sorted_df.columns
    ]
    fig = px.bar(
        sorted_df,
        x="ca_millions",
        y="Marque",
        orientation="h",
        color="ca_millions",
        color_continuous_scale="Blues",
        hover_data=extra_hover,
        labels={
            "ca_millions": "Chiffre d'Affaires (M€)",
            "Marque": "Marque",
            "marge_millions": "Marge (M€)",
            "total_ventes": "Unités vendues",
        },
        title=f"Top {len(sorted_df)} des Marques par Chiffre d'Affaires",
    )
    fig.update_layout(
        coloraxis_showscale=False,
        height=380,
        margin=dict(l=20, r=20, t=50, b=30),
        yaxis_title="",
    )
    return fig


def fetch_discount_erosion(
    con: duckdb.DuckDBPyConnection, sql_path: str, where_sql: str = "1=1"
) -> pd.DataFrame:
    """Query average profit margin % grouped by rounded discount bracket."""
    where_clause = where_sql.strip() if where_sql and where_sql.strip() else "1=1"
    query = f"""
    SELECT
        ROUND("Remise_%", 0) AS tranche_remise,
        ROUND(AVG("Marge_bénéfice_%"), 2) AS marge_moyenne,
        COUNT(*) AS volume_ventes
    FROM '{sql_path}'
    WHERE {where_clause}
    GROUP BY ROUND("Remise_%", 0)
    ORDER BY tranche_remise
    """
    return con.execute(query).df()


def build_discount_erosion_figure(discount_df: pd.DataFrame) -> go.Figure:
    """Build a scatter plot showing discount rate vs realized profit margin."""
    fig = px.scatter(
        discount_df,
        x="tranche_remise",
        y="marge_moyenne",
        size="volume_ventes",
        color="marge_moyenne",
        color_continuous_scale="RdYlGn",
        title="Relation entre Taux de Remise (%) et Marge Bénéficiaire Réalisée (%)",
        labels={
            "tranche_remise": "Taux de Remise Accordé (%)",
            "marge_moyenne": "Marge Bénéficiaire Nette (%)",
            "volume_ventes": "Volume",
        },
    )
    fig.update_layout(height=350, margin=dict(l=40, r=20, t=50, b=30))
    return fig


MONTH_LABELS = [
    "Janv", "Févr", "Mars", "Avr", "Mai", "Juin",
    "Juil", "Août", "Sept", "Oct", "Nov", "Déc",
]


def fetch_monthly_seasonality(
    con: duckdb.DuckDBPyConnection, sql_path: str, where_sql: str = "1=1"
) -> pd.DataFrame:
    """Query revenue (in millions of euros) and units sold per calendar month."""
    where_clause = where_sql.strip() if where_sql and where_sql.strip() else "1=1"
    query = f"""
    SELECT
        Mois,
        ROUND(SUM(Revenu_total) / 1e6, 2) AS ca_millions,
        CAST(SUM(Nombre_de_ventes) AS BIGINT) AS total_ventes
    FROM '{sql_path}'
    WHERE {where_clause}
    GROUP BY Mois
    ORDER BY Mois
    """
    return con.execute(query).df()


def build_monthly_seasonality_figure(month_df: pd.DataFrame) -> go.Figure:
    """Build a line chart of monthly revenue with French short month names."""
    fig = px.line(
        month_df,
        x="Mois",
        y="ca_millions",
        markers=True,
        hover_data=["total_ventes"],
        labels={
            "Mois": "Mois",
            "ca_millions": "Chiffre d'Affaires (M€)",
            "total_ventes": "Unités vendues",
        },
        title="Saisonnalité Mensuelle du Chiffre d'Affaires",
    )
    fig.update_traces(line=dict(color="#2563EB", width=3))
    fig.update_layout(
        xaxis=dict(
            tickmode="array",
            tickvals=list(range(1, 13)),
            ticktext=MONTH_LABELS,
            range=[0.5, 12.5],
            title="",
        ),
        height=350,
        margin=dict(l=40, r=20, t=50, b=30),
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
        brand_df = fetch_top_brands(con, sql_path, where_sql, limit=7)
        if brand_df.empty:
            st.info("Aucune marque disponible pour les filtres sélectionnés.")
        else:
            fig_brands = build_top_brands_figure(brand_df)
            st.plotly_chart(fig_brands, use_container_width=True)

    st.subheader("Analyse d'Érosion : Impact des Remises sur la Marge Bénéficiaire")
    discount_df = fetch_discount_erosion(con, sql_path, where_sql)
    if discount_df.empty:
        st.info("Aucune donnée de remise disponible pour les filtres sélectionnés.")
    else:
        fig_discount = build_discount_erosion_figure(discount_df)
        st.plotly_chart(fig_discount, use_container_width=True)

    month_df = fetch_monthly_seasonality(con, sql_path, where_sql)
    if month_df.empty:
        st.info("Aucune donnée mensuelle disponible pour les filtres sélectionnés.")
    else:
        fig_month = build_monthly_seasonality_figure(month_df)
        st.plotly_chart(fig_month, use_container_width=True)

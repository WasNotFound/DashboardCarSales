"""Sidebar filter options and dynamic SQL WHERE clause builder for AutoBI."""

from typing import Iterable
import duckdb
import streamlit as st
from src.data_loader import get_available_sources, normalize_sql_path


@st.cache_data(ttl=600, show_spinner=False)
def get_filter_options(_con: duckdb.DuckDBPyConnection, sql_path: str) -> dict[str, list]:
    """Fetch sorted distinct filter values from the active CSV dataset."""
    query = f"""
    SELECT
        list(DISTINCT Pays ORDER BY Pays) AS pays,
        list(DISTINCT Année ORDER BY Année) AS annees,
        list(DISTINCT Type_de_carburant ORDER BY Type_de_carburant) AS carburants,
        list(DISTINCT Canal_de_vente ORDER BY Canal_de_vente) AS canaux,
        list(DISTINCT Type_de_client ORDER BY Type_de_client) AS clients
    FROM '{sql_path}'
    """
    res = _con.execute(query).df()
    return {
        "pays": list(res["pays"][0]),
        "annees": list(res["annees"][0]),
        "carburants": list(res["carburants"][0]),
        "canaux": list(res["canaux"][0]),
        "clients": list(res["clients"][0]),
    }


def _quote_strings(values: Iterable[str]) -> str:
    """Format an iterable of strings as a comma-separated SQL literal list."""
    escaped = [val.replace("'", "''") for val in values]
    return ", ".join(f"'{val}'" for val in escaped)


def build_where_clause(
    pays: list[str] | None = None,
    annees: list[int] | None = None,
    carburants: list[str] | None = None,
    canaux: list[str] | None = None,
    clients: list[str] | None = None,
) -> str:
    """Build a DuckDB SQL WHERE clause from selected sidebar filter values."""
    clauses = ["1=1"]

    if pays:
        clauses.append(f"Pays IN ({_quote_strings(pays)})")
    if annees:
        years_str = ", ".join(str(int(y)) for y in annees)
        clauses.append(f"Année IN ({years_str})")
    if carburants:
        clauses.append(f"Type_de_carburant IN ({_quote_strings(carburants)})")
    if canaux:
        clauses.append(f"Canal_de_vente IN ({_quote_strings(canaux)})")
    if clients:
        clauses.append(f"Type_de_client IN ({_quote_strings(clients)})")

    return " AND ".join(clauses)


def render_sidebar_filters(
    con: duckdb.DuckDBPyConnection, project_dir: str
) -> tuple[str, str]:
    """Render sidebar data-source and BI filters; return (sql_path, where_sql)."""
    st.sidebar.title("Filtres Stratégiques")

    sources = get_available_sources(project_dir)
    if not sources:
        st.error("Aucun fichier CSV de données trouvé dans le répertoire du projet.")
        st.stop()

    selected_label = st.sidebar.selectbox("Source de données :", list(sources.keys()))
    sql_path = normalize_sql_path(sources[selected_label])

    options = get_filter_options(con, sql_path)

    selected_pays = st.sidebar.multiselect("Pays :", options["pays"], default=[])
    selected_annees = st.sidebar.multiselect("Année :", options["annees"], default=[])
    selected_carb = st.sidebar.multiselect(
        "Type de carburant :", options["carburants"], default=[]
    )
    selected_canal = st.sidebar.multiselect(
        "Canal de vente :", options["canaux"], default=[]
    )
    selected_client = st.sidebar.multiselect(
        "Type de client :", options["clients"], default=[]
    )

    where_sql = build_where_clause(
        pays=selected_pays,
        annees=selected_annees,
        carburants=selected_carb,
        canaux=selected_canal,
        clients=selected_client,
    )
    return sql_path, where_sql

"""CSV export of the filtered transactions for AutoBI."""

import duckdb
import pandas as pd
import streamlit as st

MAX_EXPORT_ROWS = 50_000


def fetch_export_data(
    con: duckdb.DuckDBPyConnection,
    sql_path: str,
    where_sql: str = "1=1",
    max_rows: int = MAX_EXPORT_ROWS,
) -> pd.DataFrame:
    """Query the filtered transactions, capped at max_rows to keep exports light."""
    where_clause = where_sql.strip() if where_sql and where_sql.strip() else "1=1"
    query = f"""
    SELECT *
    FROM '{sql_path}'
    WHERE {where_clause}
    LIMIT {int(max_rows)}
    """
    return con.execute(query).df()


def to_csv_bytes(export_df: pd.DataFrame) -> bytes:
    """Encode a DataFrame as UTF-8 CSV with a BOM so Excel reads accents correctly."""
    return export_df.to_csv(index=False).encode("utf-8-sig")


def render_export_button(
    con: duckdb.DuckDBPyConnection, sql_path: str, where_sql: str = "1=1"
) -> None:
    """Render a sidebar button that downloads the filtered transactions as CSV."""
    st.sidebar.divider()
    st.sidebar.subheader("Export des données")

    export_df = fetch_export_data(con, sql_path, where_sql)
    if export_df.empty:
        st.sidebar.info("Aucune ligne à exporter pour les filtres sélectionnés.")
        return

    st.sidebar.download_button(
        label="Télécharger les données filtrées (CSV)",
        data=to_csv_bytes(export_df),
        file_name="autobi_export.csv",
        mime="text/csv",
        use_container_width=True,
    )
    row_count = f"{len(export_df):,}".replace(",", " ")
    if len(export_df) >= MAX_EXPORT_ROWS:
        st.sidebar.caption(f"Export limité aux {row_count} premières lignes.")
    else:
        st.sidebar.caption(f"{row_count} lignes exportées.")

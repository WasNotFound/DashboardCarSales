"""AutoBI — Streamlit entrypoint wiring filters, KPIs and dashboard tabs."""

from pathlib import Path

import streamlit as st

from src.data_loader import get_db_connection
from src.filters import render_sidebar_filters
from src.kpis import compute_kpis, render_kpi_bar
from src.tabs.commercial import render_commercial_tab
from src.tabs.customer import render_customer_tab
from src.tabs.energy import render_energy_tab

st.set_page_config(page_title="AutoBI — Dashboard Car Sales", layout="wide")

project_dir = str(Path(__file__).resolve().parent)

con = get_db_connection()
sql_path, where_sql = render_sidebar_filters(con, project_dir)

st.title("AutoBI — Dashboard Car Sales")

render_kpi_bar(compute_kpis(con, sql_path, where_sql))

tab_commercial, tab_energy, tab_customer = st.tabs(
    ["Commercial & Rentabilité", "Transition Énergétique", "Satisfaction Client"]
)

with tab_commercial:
    render_commercial_tab(con, sql_path, where_sql)

with tab_energy:
    render_energy_tab(con, sql_path, where_sql)

with tab_customer:
    render_customer_tab(con, sql_path, where_sql)

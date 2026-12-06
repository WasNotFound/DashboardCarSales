@'
from pathlib import Path
import duckdb
import streamlit as st


@st.cache_resource
def get_db_connection() -> duckdb.DuckDBPyConnection:
    """Create and cache an in-memory DuckDB connection."""
    return duckdb.connect(database=":memory:", read_only=False)


def get_available_sources(project_dir: str) -> dict[str, str]:
    """Detect available CSV dataset files in project_dir with French labels."""
    base_dir = Path(project_dir)
    candidates = {
        "Jeu de données complet (5M lignes)": base_dir / "car_sales_5m.csv",
        "Échantillon (10k lignes)": base_dir / "car_sales_sample_10k.csv",
    }
    return {
        label: str(path)
        for label, path in candidates.items()
        if path.is_file()
    }


def normalize_sql_path(file_path: str) -> str:
    """Convert Windows backslashes to forward slashes for DuckDB SQL queries."""
    return file_path.replace("\\", "/")
'@ | Set-Content -Path "src\data_loader.py" -Encoding UTF8
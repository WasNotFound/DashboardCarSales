"""
EDA & Financial Data Integrity Audit Script
Project: AutoBI - Dashboard Car Sales
"""

import os
import time
import duckdb
from src.data_loader import get_available_sources, normalize_sql_path


def get_target_dataset(project_dir: str) -> str:
    """Select the 5M dataset if available locally, otherwise fall back to the 10k sample."""
    sources = get_available_sources(project_dir)
    if not sources:
        raise FileNotFoundError(f"Aucun fichier CSV trouvé dans {project_dir}")
    # get_available_sources checks 5M first, then 10k sample
    return next(iter(sources.values()))


def check_financial_integrity(con: duckdb.DuckDBPyConnection, sql_path: str):
    """Verify accounting formulas across all transactions."""
    query = f"""
    SELECT
        COUNT(*) AS total_rows,
        SUM(CASE WHEN ABS(Revenu_total - (Prix_après_remise * Nombre_de_ventes)) > 10 THEN 1 ELSE 0 END) AS err_revenu,
        SUM(CASE WHEN ABS(Marge_totale - (Revenu_total * ("Marge_bénéfice_%" / 100.0))) > 10 THEN 1 ELSE 0 END) AS err_marge,
        SUM(CASE WHEN ABS(Prix_après_remise - (Prix * (1 - "Remise_%" / 100.0))) > 5 THEN 1 ELSE 0 END) AS err_prix_remise
    FROM '{sql_path}'
    """
    return con.execute(query).df()


def run_audit() -> None:
    """Execute the dataset quality and financial integrity audit."""
    print("=" * 60)
    print("AUDIT DE QUALITÉ DES DONNÉES & INTÉGRITÉ FINANCIÈRE")
    print("=" * 60)

    project_dir = os.path.dirname(os.path.abspath(__file__))
    target_file = get_target_dataset(project_dir)
    sql_path = normalize_sql_path(target_file)
    file_size_mb = os.path.getsize(target_file) / (1024 * 1024)

    print(f"Fichier analysé   : {target_file}")
    print(f"Taille du fichier : {file_size_mb:.2f} MB")

    con = duckdb.connect(database=":memory:", read_only=False)
    try:
        start = time.time()
        total_rows = con.execute(f"SELECT COUNT(*) FROM '{sql_path}'").fetchone()[0]
        elapsed = time.time() - start
        print(f"\n[1] Volume total : {total_rows:,} lignes (lu en {elapsed:.3f} s)")

        print("\n[2] Contrôle de cohérence comptable et financière :")
        audit_df = check_financial_integrity(con, sql_path)
        print(audit_df.to_string(index=False))
    finally:
        con.close()


if __name__ == "__main__":
    run_audit()

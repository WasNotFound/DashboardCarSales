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


def check_csat_and_discount_quality(con: duckdb.DuckDBPyConnection, sql_path: str):
    """Check nulls, min/max/avg, and out-of-range anomalies for CSAT, discount, margin, and delay."""
    query = f"""
    SELECT
        'Satisfaction_client' AS colonne,
        COUNT(*) - COUNT(Satisfaction_client) AS nulls,
        ROUND(MIN(Satisfaction_client), 2) AS min_val,
        ROUND(MAX(Satisfaction_client), 2) AS max_val,
        ROUND(AVG(Satisfaction_client), 2) AS avg_val,
        SUM(CASE WHEN Satisfaction_client < 1 OR Satisfaction_client > 5 THEN 1 ELSE 0 END) AS anomalies_hors_plage
    FROM '{sql_path}'
    UNION ALL
    SELECT
        'Remise_%' AS colonne,
        COUNT(*) - COUNT("Remise_%") AS nulls,
        ROUND(MIN("Remise_%"), 2) AS min_val,
        ROUND(MAX("Remise_%"), 2) AS max_val,
        ROUND(AVG("Remise_%"), 2) AS avg_val,
        SUM(CASE WHEN "Remise_%" < 0 OR "Remise_%" > 100 THEN 1 ELSE 0 END) AS anomalies_hors_plage
    FROM '{sql_path}'
    UNION ALL
    SELECT
        'Marge_bénéfice_%' AS colonne,
        COUNT(*) - COUNT("Marge_bénéfice_%") AS nulls,
        ROUND(MIN("Marge_bénéfice_%"), 2) AS min_val,
        ROUND(MAX("Marge_bénéfice_%"), 2) AS max_val,
        ROUND(AVG("Marge_bénéfice_%"), 2) AS avg_val,
        SUM(CASE WHEN "Marge_bénéfice_%" < 0 OR "Marge_bénéfice_%" > 100 THEN 1 ELSE 0 END) AS anomalies_hors_plage
    FROM '{sql_path}'
    UNION ALL
    SELECT
        'Délai_livraison_jours' AS colonne,
        COUNT(*) - COUNT("Délai_livraison_jours") AS nulls,
        ROUND(MIN("Délai_livraison_jours"), 2) AS min_val,
        ROUND(MAX("Délai_livraison_jours"), 2) AS max_val,
        ROUND(AVG("Délai_livraison_jours"), 2) AS avg_val,
        SUM(CASE WHEN "Délai_livraison_jours" < 0 THEN 1 ELSE 0 END) AS anomalies_hors_plage
    FROM '{sql_path}'
    """
    return con.execute(query).df()


def check_discount_vs_margin(con: duckdb.DuckDBPyConnection, sql_path: str):
    """Compare discount brackets against profit margin and flag discounts exceeding margin."""
    corr_query = f"""
    SELECT ROUND(CORR("Remise_%", "Marge_bénéfice_%"), 4) AS corr_remise_marge
    FROM '{sql_path}'
    """
    corr_val = con.execute(corr_query).fetchone()[0]

    bracket_query = f"""
    SELECT
        CASE
            WHEN "Remise_%" < 5 THEN '1. < 5%'
            WHEN "Remise_%" < 10 THEN '2. 5-10%'
            ELSE '3. >= 10%'
        END AS tranche_remise,
        COUNT(*) AS nb_transactions,
        ROUND(AVG("Remise_%"), 2) AS avg_remise_pct,
        ROUND(AVG("Marge_bénéfice_%"), 2) AS avg_marge_pct,
        SUM(CASE WHEN "Remise_%" > "Marge_bénéfice_%" THEN 1 ELSE 0 END) AS remise_sup_marge
    FROM '{sql_path}'
    GROUP BY 1
    ORDER BY 1
    """
    return corr_val, con.execute(bracket_query).df()


def check_delay_vs_csat(con: duckdb.DuckDBPyConnection, sql_path: str):
    """Analyze the impact of delivery delay brackets on customer satisfaction (CSAT)."""
    corr_query = f"""
    SELECT ROUND(CORR("Délai_livraison_jours", Satisfaction_client), 4) AS corr_delai_csat
    FROM '{sql_path}'
    """
    corr_val = con.execute(corr_query).fetchone()[0]

    bracket_query = f"""
    SELECT
        CASE
            WHEN "Délai_livraison_jours" <= 7 THEN '1. <= 7j'
            WHEN "Délai_livraison_jours" <= 15 THEN '2. 8-15j'
            ELSE '3. > 15j'
        END AS tranche_delai,
        COUNT(*) AS nb_transactions,
        ROUND(AVG("Délai_livraison_jours"), 2) AS avg_delai_j,
        ROUND(AVG(Satisfaction_client), 2) AS avg_csat
    FROM '{sql_path}'
    GROUP BY 1
    ORDER BY 1
    """
    return corr_val, con.execute(bracket_query).df()


def get_top_brands_summary(
    con: duckdb.DuckDBPyConnection, sql_path: str, limit: int = 5
):
    """Return top car brands ranked by total revenue with sales, margin, and CSAT metrics."""
    query = f"""
    SELECT
        Marque,
        CAST(SUM(Nombre_de_ventes) AS BIGINT) AS total_ventes,
        CAST(SUM(Revenu_total) AS BIGINT) AS revenu_total,
        CAST(SUM(Marge_totale) AS BIGINT) AS marge_totale,
        ROUND(AVG("Marge_bénéfice_%"), 2) AS avg_marge_pct,
        ROUND(AVG(Satisfaction_client), 2) AS avg_csat
    FROM '{sql_path}'
    GROUP BY Marque
    ORDER BY revenu_total DESC
    LIMIT {int(limit)}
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

        print("\n[3] Qualité CSAT, remises, marges et délais de livraison :")
        quality_df = check_csat_and_discount_quality(con, sql_path)
        print(quality_df.to_string(index=False))

        print("\n[4] Analyse Remise % vs Marge bénéficiaire % :")
        corr_remise, discount_df = check_discount_vs_margin(con, sql_path)
        print(f"Corrélation (Remise_% vs Marge_bénéfice_%) : {corr_remise}")
        print(discount_df.to_string(index=False))

        print("\n[5] Impact Délai de livraison vs Satisfaction client (CSAT) :")
        corr_delai, delay_df = check_delay_vs_csat(con, sql_path)
        print(f"Corrélation (Délai_livraison_jours vs CSAT) : {corr_delai}")
        print(delay_df.to_string(index=False))

        print("\n[6] Top 5 des marques par Revenu total :")
        top_brands_df = get_top_brands_summary(con, sql_path, limit=5)
        print(top_brands_df.to_string(index=False))
    finally:
        con.close()


if __name__ == "__main__":
    run_audit()

# 🚗 AutoBI — Dashboard Car Sales

> **Projet Data Lab (IA · GitHub · BI) — Binôme**  
> Tableau de bord décisionnel interactif pour l'analyse commerciale, la rentabilité, la transition énergétique et la satisfaction client dans le secteur automobile.

Application développée en Python avec **Streamlit** (interface), **DuckDB** (requêtes SQL directement sur les fichiers CSV) et **Plotly** (graphiques interactifs).

---

## ✨ Fonctionnalités

### Barre de KPI
Cinq indicateurs recalculés à chaque changement de filtre :
- **Chiffre d'Affaires** (avec la marge totale)
- **Véhicules Vendus** (avec le nombre de transactions)
- **Taux de Marge Moyen**
- **Score CSAT** (satisfaction client sur 5)
- **Délai de Livraison Moyen** (en jours)

### Filtres (barre latérale)
- **Source de données** : échantillon 10k ou jeu complet 5M (s'il est présent en local)
- **Pays**, **Année**, **Type de carburant**, **Canal de vente**, **Type de client**

Tous les filtres s'appliquent à la barre de KPI, aux quatre onglets et à l'export.

### Export CSV
Un bouton « Télécharger les données filtrées (CSV) » dans la barre latérale exporte les transactions correspondant aux filtres actifs (limité aux 50 000 premières lignes, encodage compatible Excel).

### Les 4 onglets

| Onglet | Contenu |
|---|---|
| **Commercial & Rentabilité** | Évolution annuelle du chiffre d'affaires vs marge nette (barres + courbe) · Top 7 des marques par chiffre d'affaires (barres horizontales) · Relation entre taux de remise et marge bénéficiaire (nuage de points) · Saisonnalité mensuelle du chiffre d'affaires (courbe) |
| **Transition Énergétique** | Évolution du mix énergétique par année (aires empilées à 100 %) · Mix énergétique par pays (barres horizontales empilées) |
| **Satisfaction Client** | Score CSAT moyen par canal de vente et type de client (barres groupées) · Impact du délai de livraison sur la satisfaction client (barres) |
| **Analyse Géographique** | Carte du chiffre d'affaires par pays (choroplèthe) · Tableau du Top 10 des concessionnaires par chiffre d'affaires |

## 📦 Jeu de données
- `car_sales_sample_10k.csv` : échantillon de 10 000 transactions inclus dans le dépôt pour le développement rapide.
- `car_sales_5m.csv` *(ignoré par Git)* : jeu de données complet étendu à 5 000 000 de lignes.

## 🛠️ Installation
```bash
pip install -r requirements.txt
```

## 🚀 Lancement
```bash
streamlit run app.py
```

## ✅ Tests
```bash
python -m pytest -q
```
Les tests sont aussi lancés automatiquement sur chaque Pull Request grâce à GitHub Actions.

## 🗂️ Architecture du projet
```
DashboardCarSales/
├── .github/
│   └── workflows/
│       └── tests.yml           # GitHub Actions : lance pytest sur chaque Pull Request
├── app.py                      # Point d'entrée Streamlit : relie filtres, export, KPI et onglets
├── eda_audit.py                # Script d'audit exploratoire et de contrôle d'intégrité des données
├── requirements.txt            # Dépendances Python du projet
├── car_sales_sample_10k.csv    # Échantillon de 10 000 transactions
├── src/
│   ├── data_loader.py          # Connexion DuckDB et détection des fichiers CSV disponibles
│   ├── filters.py              # Filtres de la barre latérale et construction de la clause SQL WHERE
│   ├── kpis.py                 # Calcul des KPI et affichage de la barre de KPI
│   ├── export.py               # Export CSV des transactions filtrées
│   └── tabs/
│       ├── commercial.py       # Onglet « Commercial & Rentabilité »
│       ├── energy.py           # Onglet « Transition Énergétique »
│       ├── customer.py         # Onglet « Satisfaction Client »
│       └── geo.py              # Onglet « Analyse Géographique »
└── tests/
    ├── test_filters_kpis.py    # Tests des filtres et du calcul des KPI
    ├── test_commercial.py      # Tests des requêtes et graphiques de l'onglet commercial
    └── test_export.py          # Tests de l'export CSV
```

## 🌿 Organisation du travail
Ce projet a été développé en binôme avec **22 branches (11 chacun)**. Chaque branche correspond à une petite fonctionnalité et à une seule Pull Request, relue et fusionnée par l'autre membre du binôme. Aucun commit n'a été fait directement sur `main`.

| PR | Branche | Auteur |
|---|---|---|
| #1 | `feat/project-structure` | Wassim |
| #2 | `feat/data-loader` | Yosra |
| #3 | `feat/eda-integrity-checks` | Wassim |
| #4 | `feat/eda-kpi-summary` | Yosra |
| #5 | `feat/sidebar-filters` | Wassim |
| #6 | `feat/kpi-metrics-bar` | Yosra |
| #7 | `feat/tab-commercial-trends` | Wassim |
| #8 | `feat/tab-brand-ranking` | Yosra |
| #9 | `feat/discount-erosion-chart` | Wassim |
| #10 | `feat/app-entrypoint` | Yosra |
| #11 | `feat/tab-energy-mix` | Wassim |
| #12 | `feat/energy-country-breakdown` | Yosra |
| #13 | `feat/tab-customer-csat` | Wassim |
| #14 | `feat/delivery-delay-impact` | Yosra |
| #15 | `feat/geo-revenue-map` | Wassim |
| #16 | `feat/dealer-ranking-table` | Yosra |
| #17 | `test/filters-kpis` | Wassim |
| #18 | `test/commercial-queries` | Yosra |
| #19 | `feat/csv-export` | Wassim |
| #20 | `docs/readme-final` | Yosra |
| #21 | `ci/github-actions-tests` | Wassim |
| #22 | `feat/monthly-seasonality-chart` | Yosra |

## 👥 Auteurs
- **Wassim Chommakh** — [@WasNotFound](https://github.com/WasNotFound)
- **Yosra Elhadj Braiek** — [@bkyosra2](https://github.com/bkyosra2)

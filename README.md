# HR Analytics & Workforce Insights

An end-to-end HR Analytics portfolio project built for Data Analyst and BI Analyst roles. The repository turns raw HR data into validated cleaning pipelines, a normalized PostgreSQL database with analytical SQL queries, exploratory data analysis, statistical hypothesis testing, and (next) an interactive BI dashboard.

## Project Status & Roadmap

| Batch | Focus | Status |
| :--- | :--- | :--- |
| **Batch 1** | Repository audit, dataset evaluation, KPI & architecture blueprint | Complete |
| **Batch 2** | Project structure, dataset documentation, Python cleaning pipeline & tests | Complete |
| **Batch 3** | PostgreSQL schema design, idempotent loader, views, SQL queries & DB tests | Complete |
| **Batch 4** | Exploratory data analysis, visualizations, statistical tests & EDA report | Complete |
| **Batch 5** | Interactive Streamlit & Plotly BI dashboard | Planned |
| **Batch 6** | End-to-end verification, screenshots & final portfolio documentation | Planned |

## Repository Structure

```text
HR-Analytics-Dashboard/
├── data/
│   ├── README.md                 # Dataset provenance, licensing, download steps & caveats
│   ├── raw/                      # Local raw dataset (gitignored)
│   └── processed/                # Cleaned dataset outputs (gitignored)
├── docs/
│   └── database.md               # PostgreSQL ERD, setup guide, SQL views & query guide
├── notebooks/
│   ├── 01_data_overview.ipynb                # Data audit, distributions & workforce profile
│   ├── 02_attrition_analysis.ipynb           # Snapshot attrition proportions & cohorts
│   ├── 03_compensation_and_satisfaction.ipynb# Stratified pay, satisfaction & Spearman correlations
│   └── 04_statistical_testing.ipynb          # Chi-square, Mann-Whitney U, Kruskal-Wallis & Holm tests
├── reports/
│   ├── eda_report.md             # Full EDA & statistical inference findings report
│   └── figures/                  # Saved publication-grade PNG charts (10 figures)
├── sql/
│   ├── schema.sql                # Normalized 5-table PostgreSQL DDL & constraints
│   ├── views.sql                 # Reusable analytical SQL views
│   └── queries/                  # Organized analytical SQL scripts
├── src/
│   └── hr_analytics/
│       ├── __init__.py           # Package metadata and project-relative paths
│       ├── data_loader.py        # CSV loading (UTF-8 BOM safe) and persistence
│       ├── data_cleaning.py      # Standardization, derived bands & deterministic cleaning
│       ├── validation.py         # Schema, uniqueness, finite numeric & range checks
│       ├── database.py           # PostgreSQL config (.env) and connection handling
│       ├── db_loader.py          # Idempotent PostgreSQL loader & SQL-vs-Pandas reconciliation
│       ├── eda.py                # Reusable EDA & grouped attrition summary functions
│       ├── statistics.py         # Chi-square, Mann-Whitney U, Kruskal-Wallis, Holm & Wilson CIs
│       └── visualizations.py     # Consistent Matplotlib/Seaborn analytical chart builders
├── tests/
│   ├── conftest.py
│   ├── fixtures/                 # Synthetic test fixtures (no full dataset required)
│   ├── test_data_loader.py
│   ├── test_data_cleaning.py
│   ├── test_validation.py
│   ├── test_database.py          # Unit + isolated hr_analytics_test integration tests
│   ├── test_eda.py               # EDA & visualization tests
│   └── test_statistics.py        # Statistical testing & correction tests
├── .env.example                  # Local environment & PostgreSQL template
├── .gitignore
├── pyproject.toml                # Project metadata and pytest configuration
├── requirements.txt              # Python 3.12 dependencies
└── README.md
```

## Local Setup & Execution (Python 3.12 + PostgreSQL 16)

1. Create and activate a Python 3.12 virtual environment and install dependencies:

   ```bash
   python3.12 -m venv .venv
   source .venv/bin/activate
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

2. Download the dataset following [`data/README.md`](data/README.md), then run the cleaning pipeline:

   ```bash
   PYTHONPATH=src python -m hr_analytics.data_cleaning
   ```

3. Configure PostgreSQL (see [`docs/database.md`](docs/database.md)), copy `.env.example` to `.env`, and load the database:

   ```bash
   cp .env.example .env
   PYTHONPATH=src python -m hr_analytics.db_loader
   ```

4. Execute the analytical notebooks or review [`reports/eda_report.md`](reports/eda_report.md):

   ```bash
   PYTHONPATH=src jupyter nbconvert --to notebook --execute --inplace notebooks/*.ipynb
   ```

5. Run the test suite:

   ```bash
   pytest -v
   ```

## Dataset Notice

This project uses the synthetic **IBM HR Analytics Employee Attrition & Performance** dataset (`1,470` records, cross-sectional snapshot). Raw and processed data files are excluded from Git via `.gitignore`. Detailed attribution, download instructions, and analytical limitations are documented in [`data/README.md`](data/README.md).

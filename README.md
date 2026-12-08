# HR Analytics & Workforce Insights

An end-to-end HR Analytics portfolio project built for Data Analyst and BI Analyst roles. The repository is being rebuilt in structured batches to turn raw HR data into validated analytics, PostgreSQL tables and SQL queries, statistical findings, and an interactive BI dashboard.

## Project Status & Roadmap

| Batch | Focus | Status |
| :--- | :--- | :--- |
| **Batch 1** | Repository audit, dataset evaluation, KPI & architecture blueprint | Complete |
| **Batch 2** | Project structure, dataset documentation, Python cleaning pipeline & tests | Complete |
| **Batch 3** | PostgreSQL schema design, idempotent loader, views, SQL queries & DB tests | Complete |
| **Batch 4** | Exploratory data analysis & statistical hypothesis testing | Planned |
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
├── notebooks/                    # Exploratory and statistical analysis notebooks (planned)
├── sql/
│   ├── schema.sql                # Normalized 5-table PostgreSQL DDL & constraints
│   ├── views.sql                 # Reusable analytical SQL views
│   └── queries/                  # Organized analytical SQL scripts (overview, attrition, pay, segments)
├── src/
│   └── hr_analytics/
│       ├── __init__.py           # Package metadata and project-relative paths
│       ├── data_loader.py        # CSV loading (UTF-8 BOM safe) and persistence
│       ├── data_cleaning.py      # Standardization, derived bands & deterministic cleaning
│       ├── validation.py         # Schema, uniqueness, finite numeric & range checks
│       ├── database.py           # PostgreSQL config (.env) and connection handling
│       └── db_loader.py          # Idempotent PostgreSQL loader & SQL-vs-Pandas reconciliation
├── tests/
│   ├── conftest.py
│   ├── fixtures/                 # Synthetic test fixtures (no full dataset required)
│   ├── test_data_loader.py
│   ├── test_data_cleaning.py
│   ├── test_validation.py
│   └── test_database.py          # Unit + isolated hr_analytics_test integration tests
├── .env.example                  # Local environment & PostgreSQL template
├── .gitignore
├── pyproject.toml                # Project metadata and pytest configuration
├── requirements.txt              # Python 3.12 dependencies
└── README.md
```

## Local Setup (Python 3.12 + PostgreSQL 16)

1. Create and activate a Python 3.12 virtual environment:

   ```bash
   python3.12 -m venv .venv
   source .venv/bin/activate
   ```

2. Install dependencies:

   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

3. Download the dataset following [`data/README.md`](data/README.md), then run the cleaning pipeline:

   ```bash
   PYTHONPATH=src python -m hr_analytics.data_cleaning
   ```

4. Configure PostgreSQL (see [`docs/database.md`](docs/database.md) for full setup), copy `.env.example` to `.env`, and initialize/load the database:

   ```bash
   cp .env.example .env
   PYTHONPATH=src python -m hr_analytics.db_loader
   ```

5. Run the test suite:

   ```bash
   pytest -v
   ```

## Dataset Notice

This project uses the synthetic **IBM HR Analytics Employee Attrition & Performance** dataset. Raw and processed data files are intentionally excluded from Git via `.gitignore`. Detailed dataset attribution, download instructions, and analytical limitations are documented in [`data/README.md`](data/README.md).

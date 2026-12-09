# HR Analytics & Workforce Insights

An end-to-end HR Analytics portfolio project built for Data Analyst and BI Analyst roles. The repository transforms raw HR records into validated cleaning pipelines, a normalized PostgreSQL database with analytical SQL queries, exploratory data analysis, statistical hypothesis testing, and a polished four-page interactive Streamlit + Plotly BI dashboard.

## Project Status & Roadmap

| Batch | Focus | Status |
| :--- | :--- | :--- |
| **Batch 1** | Repository audit, dataset evaluation, KPI & architecture blueprint | Complete |
| **Batch 2** | Project structure, dataset documentation, Python cleaning pipeline & tests | Complete |
| **Batch 3** | PostgreSQL schema design, idempotent loader, views, SQL queries & DB tests | Complete |
| **Batch 4** | Exploratory data analysis, visualizations, statistical tests & EDA report | Complete |
| **Batch 5** | Interactive four-page Streamlit & Plotly BI dashboard | Complete |
| **Batch 6** | End-to-end polish, dashboard screenshots & final portfolio presentation | Planned |

## Dashboard Features

- **Page 1 — Overview:** Executive KPIs (total, active, departed, Snapshot Attrition Proportion with 95% Wilson CI, mean and median monthly income), department headcount, attrition split, department/role attrition benchmarks, job-level composition, and dynamic insights.
- **Page 2 — Attrition Analysis:** Within-group attrition proportions vs. share of all departures, ranked job roles with 95% Wilson CIs, tenure band, age group, overtime, business travel, `Department × Overtime` heatmap, marital status, and ordinal satisfaction/work-life balance tabs.
- **Page 3 — Salary Analysis:** Department and role compensation (mean, median, IQR), seniority-level box plots, unstratified vs. **job-level stratified** active-vs-departed income comparisons, and pay distribution histogram (reported in unspecified monetary units without invented currency symbols).
- **Page 4 — Workforce Insights:** Age and tenure distributions, gender and education composition, satisfaction/balance distributions, overtime and business travel splits, and department-by-role staffing composition.
- **Shared Sidebar Navigation & Global Filters:** Consistent filtering by Department, cascading Job Role, Gender, Overtime, Age Group, and Tenure Band with one-click reset, live filtered employee count, and active data-source indicator (PostgreSQL primary or cleaned CSV fallback).
- **Methodology & Limitations Notice:** Built-in disclosure of synthetic snapshot scope, non-annualized attrition denominators, unspecified currency, non-causal associations, and aggregate-only analysis.

## Technology Stack

- **Language:** Python 3.12
- **Database:** PostgreSQL 16 (`psycopg[binary]` 3.x)
- **Data & Statistics:** Pandas, NumPy, SciPy
- **Interactive Dashboard:** Streamlit, Plotly
- **Exploration & Static Visuals:** Jupyter, Matplotlib, Seaborn
- **Testing & Config:** pytest, `python-dotenv`

## Screenshots

*(Dashboard screenshots will be captured and added in Batch 6. Static EDA and statistical testing figures are currently available under [`reports/figures/`](reports/figures/).)*

## Repository Structure

```text
HR-Analytics-Dashboard/
├── .streamlit/
│   └── config.toml               # Light-first SaaS Streamlit theme configuration
├── app.py                        # Streamlit dashboard entrypoint
├── data/
│   ├── README.md                 # Dataset provenance, licensing, download steps & caveats
│   ├── raw/                      # Local raw dataset (gitignored)
│   └── processed/                # Cleaned dataset outputs (gitignored)
├── docs/
│   └── database.md               # PostgreSQL ERD, setup guide, SQL views & query guide
├── notebooks/                    # Executed EDA and statistical testing notebooks (01..04)
├── reports/
│   ├── eda_report.md             # Comprehensive EDA & statistical inference report
│   └── figures/                  # Saved static analytical figures (10 PNGs)
├── sql/
│   ├── schema.sql                # Normalized 5-table PostgreSQL DDL & constraints
│   ├── views.sql                 # Reusable analytical SQL views
│   └── queries/                  # Organized analytical SQL scripts
├── src/
│   └── hr_analytics/
│       ├── __init__.py
│       ├── data_loader.py        # Raw CSV loading & cleaned persistence
│       ├── data_cleaning.py      # Deterministic cleaning & derived bands
│       ├── validation.py         # Schema, uniqueness & range checks
│       ├── database.py           # PostgreSQL config (.env) & connections
│       ├── db_loader.py          # Idempotent PostgreSQL loader & reconciliation
│       ├── eda.py                # Reusable EDA & grouped attrition metrics
│       ├── statistics.py         # Chi-square, Mann-Whitney, Kruskal-Wallis, Holm & Wilson CIs
│       ├── visualizations.py     # Matplotlib/Seaborn analytical charts
│       └── dashboard/            # Modular Streamlit + Plotly BI dashboard package
│           ├── data.py           # Cached PostgreSQL primary + CSV fallback loader
│           ├── filters.py        # Shared sidebar navigation & global filters
│           ├── metrics.py        # Dashboard KPIs & dynamic insights
│           ├── charts.py         # Cohesive Plotly SaaS chart factory
│           ├── styles.py         # Executive light-first CSS & KPI cards
│           └── pages/            # Overview, Attrition, Salary & Workforce renderers
├── tests/
│   ├── conftest.py
│   ├── fixtures/
│   ├── test_data_loader.py
│   ├── test_data_cleaning.py
│   ├── test_validation.py
│   ├── test_database.py
│   ├── test_eda.py
│   ├── test_statistics.py
│   └── test_dashboard.py         # Dashboard unit, filter, chart & AppTest smoke tests
├── .env.example
├── .gitignore
├── pyproject.toml
├── requirements.txt
└── README.md
```

## Installation & Setup

1. **Create a Python 3.12 virtual environment and install dependencies:**

   ```bash
   python3.12 -m venv .venv
   source .venv/bin/activate
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

2. **Prepare the dataset (required for both PostgreSQL and CSV fallback):**

   Download `WA_Fn-UseC_-HR-Employee-Attrition.csv` into `data/raw/` following [`data/README.md`](data/README.md), then generate the cleaned CSV:

   ```bash
   PYTHONPATH=src python -m hr_analytics.data_cleaning
   ```

3. **Option A — Primary PostgreSQL Setup (recommended):**

   Follow [`docs/database.md`](docs/database.md) to start PostgreSQL 16, create `hr_analytics` (and `hr_analytics_test` for DB tests), copy `.env.example` to `.env`, and load the normalized database:

   ```bash
   cp .env.example .env
   PYTHONPATH=src python -m hr_analytics.db_loader
   ```

4. **Option B — Cleaned CSV Fallback:**

   If PostgreSQL is not running or `.env` is not configured, the dashboard automatically falls back to `data/processed/hr_employees_clean.csv` (with ordinal labels attached in memory) and displays a fallback notice in the sidebar.

## Running the Dashboard

```bash
streamlit run app.py
```

Open the local URL printed by Streamlit (typically `http://localhost:8501`).

## Running Tests

```bash
.venv/bin/pytest -v
```

## Dataset Notice

This project uses the synthetic **IBM HR Analytics Employee Attrition & Performance** dataset (`1,470` records, cross-sectional snapshot). Raw and processed data files are excluded from Git via `.gitignore`. Detailed attribution, download instructions, and analytical limitations are documented in [`data/README.md`](data/README.md).

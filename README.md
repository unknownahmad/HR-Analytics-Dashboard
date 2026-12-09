# HR Analytics & Workforce Insights

An end-to-end HR Analytics & People Insights portfolio project demonstrating practical **Data Analyst** and **BI Analyst** workflows—from raw CSV validation and normalized PostgreSQL modeling to statistical hypothesis testing and a polished four-page interactive Streamlit + Plotly dashboard.

**Business Problem:** Employee turnover creates steep hiring, onboarding, and productivity costs. Rather than relying on surface-level headcount averages, this project investigates where attrition concentrates across departments, job roles, tenure bands, and workload segments—pairing relational SQL views with non-parametric statistical tests and seniority-stratified pay analysis.

**Core Stack:** Python 3.12 · PostgreSQL 16 (`psycopg 3`) · Pandas & NumPy · SciPy · Streamlit & Plotly · Jupyter · Matplotlib & Seaborn · pytest & Ruff · GitHub Actions CI

---

## Dashboard Screenshots

*Captured directly from the live Streamlit application connected to the local PostgreSQL `vw_employee_analytics` view (`n = 1,470` records, light executive theme).*

| Executive Overview | Attrition Analysis |
| :---: | :---: |
| ![Executive Overview](docs/screenshots/overview.png) | ![Attrition Analysis](docs/screenshots/attrition-analysis.png) |
| **Page 1:** Executive KPIs, department distribution, attrition split, and role benchmarks. | **Page 2:** Group attrition rates vs. departure shares, 95% Wilson CIs, and overtime heatmap. |

| Salary Analysis | Workforce Insights |
| :---: | :---: |
| ![Salary Analysis](docs/screenshots/salary-analysis.png) | ![Workforce Insights](docs/screenshots/workforce-insights.png) |
| **Page 3:** Department/role compensation and job-level stratified Active vs. Departed pay. | **Page 4:** Age, tenure, gender, education, satisfaction, workload, and role composition. |

### Interactive Global Filtering (`Overtime = Yes`)
![Global Filters Applied](docs/screenshots/global-filters.png)
*Selecting `Overtime = Yes` dynamically filters all KPIs, charts, confidence intervals, and written insights to the `416` matching employee records (`30.53%` snapshot attrition proportion).*

---

## Business Questions Investigated

1. What is the overall workforce baseline and snapshot attrition proportion across the organization?
2. Which departments and job roles exhibit elevated attrition proportions, and how do within-group rates differ from raw shares of all departures?
3. How do tenure bands, age groups, overtime status, and business travel frequency relate to attrition?
4. How is monthly income distributed across departments, roles, and job levels—and do Active vs. Departed pay differences hold once stratified by job level?
5. What patterns emerge across self-reported job satisfaction, environment satisfaction, and work-life balance?

---

## Key Verified Findings

All figures below come from [`reports/eda_report.md`](reports/eda_report.md) and [`sql/queries/`](sql/queries/) on the cleaned `1,470`-record snapshot (`237` departed / `1,233` active):

- **Baseline Snapshot:** Overall snapshot attrition proportion is **`16.12%`** (`237/1,470`, 95% Wilson CI: `14.33%–18.09%`).
- **Department Rate vs. Exit Volume:** `Sales` has the highest department attrition proportion at **`20.63%`** (`92/446`, `38.82%` of all exits), whereas `Research & Development` accounts for **`56.12%`** of all departures (`133/237`) despite a lower group rate (**`13.84%`**, `133/961`).
- **Role-Level Disparities (`Cramér's V = 0.2421`, `p_holm = 2.20e-14`):** `Sales Representative` (`39.76%`, `33/83`) and `Laboratory Technician` (`23.94%`, `62/259`) have substantially higher attrition proportions than `Research Director` (`2.50%`, `2/80`). `job_role` exhibits nearly triple the effect size of `department` (`V = 0.0857`).
- **Overtime & Early Tenure Associations:** Employees working overtime show a **`30.53%`** attrition proportion (`127/416`) compared with **`10.44%`** for non-overtime staff (`110/1,054`; `Cramér's V = 0.2461`, `p_holm = 3.86e-20`). Employees with `0-1 yrs` tenure show **`34.88%`** attrition (`75/215`), and the combined `OverTime = Yes` + `0-1 yrs` cohort reaches **`55.07%`** (`38/69`).
- **Compensation & Seniority Confounding:** Unstratified median `MonthlyIncome` is `3,202` for departed records vs. `5,204` for active staff (`Mann-Whitney r = -0.3113`, `p_holm = 2.66e-13`). However, `60.34%` of departures (`143/237`) sit in `JobLevel = 1`. Stratified within `job_level`, median pay differences shrink to `-282` (Level 1), `+11.5` (Level 2), and `-95.5` (Level 3).
- **Gender Parity:** `Gender` (`17.01%` Male vs. `14.80%` Female) is **not** statistically associated with attrition (`chi2 = 1.28`, `p_holm = 0.2588`, `V = 0.0295`).

*(All findings represent statistical associations in a synthetic snapshot, not proof of causation.)*

---

## Technical Architecture

```text
Raw Kaggle CSV (data/raw/, gitignored)
  └─▶ Python Cleaning & Validation (data_loader.py, validation.py, data_cleaning.py)
        └─▶ Cleaned CSV (data/processed/, 1,470 × 36, gitignored)
              ├─▶ PostgreSQL 16 (db_loader.py → 5 tables + 6 views → sql/queries/*.sql)
              │     └─▶ Primary Source (vw_employee_analytics)
              └─▶ Python EDA, Statistics & Interactive BI Dashboard
                    ├─▶ eda.py, statistics.py, visualizations.py + 4 Notebooks
                    └─▶ Streamlit + Plotly Dashboard (app.py, automatic CSV fallback)
```

- **Architecture & ERD Guide:** [`docs/architecture.md`](docs/architecture.md)
- **PostgreSQL & SQL Guide:** [`docs/database.md`](docs/database.md)
- **Statistical EDA Report:** [`reports/eda_report.md`](reports/eda_report.md)

---

## Key Features

- **Reproducible Data Engineering:** UTF-8 BOM-safe ingestion, explicit schema/uniqueness/finiteness/range checks, verified constant-column removal (`EmployeeCount`, `Over18`, `StandardHours`), `snake_case` standardization, and byte-identical output.
- **Normalized PostgreSQL 16 Database:** Five relational tables (`departments`, `job_roles`, `employees`, `employee_compensation`, `employee_surveys`) with `CHECK` and `FK` constraints, idempotent parameterized upserts, automated SQL-vs-Pandas reconciliation, 6 reusable views, and 4 analytical SQL scripts.
- **Statistical Rigor:** Non-parametric Mann–Whitney U and Kruskal–Wallis tests, Chi-square with Fisher fallback, Holm–Bonferroni multiple-testing correction, Cramér's V / rank-biserial `r` / epsilon-squared effect sizes, and 95% Wilson confidence intervals.
- **Polished Four-Page Dashboard:** Executive Overview, Attrition Analysis, Salary Analysis, and Workforce Insights with shared global filters (`Department`, cascading `Job Role`, `Gender`, `Overtime`, `Age Group`, `Tenure Band`), PostgreSQL primary + automatic CSV fallback, and built-in methodology disclosures.
- **Automated Quality & CI:** `95` pytest tests (unit, isolated `hr_analytics_test` PostgreSQL integration, chart checks, and Streamlit `AppTest`), `ruff` linting, and GitHub Actions CI.

---

## Project Structure

```text
HR-Analytics-Dashboard/
├── .github/workflows/ci.yml      # Python 3.12 Ruff + pytest CI workflow
├── .streamlit/config.toml        # Light-first SaaS Streamlit theme configuration
├── app.py                        # Streamlit dashboard entrypoint
├── data/
│   ├── README.md                 # Dataset provenance, ODbL/DbCL attribution & caveats
│   ├── raw/                      # Local raw CSV (gitignored)
│   └── processed/                # Local cleaned CSV (gitignored)
├── docs/
│   ├── architecture.md           # End-to-end architecture & design decisions
│   ├── database.md               # PostgreSQL ERD, setup & SQL query guide
│   └── screenshots/              # Genuine live dashboard screenshots (5 PNGs)
├── notebooks/                    # 4 executed EDA & statistical testing notebooks
├── reports/
│   ├── eda_report.md             # Full EDA & statistical findings report
│   └── figures/                  # 10 static analytical figures
├── sql/
│   ├── schema.sql                # Normalized 5-table PostgreSQL DDL & constraints
│   ├── views.sql                 # 6 reusable analytical SQL views
│   └── queries/                  # 4 analytical SQL scripts
├── src/hr_analytics/
│   ├── data_loader.py, data_cleaning.py, validation.py
│   ├── database.py, db_loader.py
│   ├── eda.py, statistics.py, visualizations.py
│   └── dashboard/                # data.py, filters.py, metrics.py, charts.py, styles.py, pages/
├── tests/                        # 7 test modules + synthetic fixtures
├── .env.example
├── pyproject.toml
├── requirements.txt
└── README.md
```

---

## Installation & Setup

### 1. Clone and Create a Python 3.12 Environment

```bash
git clone https://github.com/unknownahmad/HR-Analytics-Dashboard.git
cd HR-Analytics-Dashboard
python3.12 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

*(Optional dev tools for linting: `pip install -e ".[dev]"` or `pip install "ruff>=0.8,<1.0"`.)*

### 2. Acquire & Clean the Dataset

Download `WA_Fn-UseC_-HR-Employee-Attrition.csv` into `data/raw/` following [`data/README.md`](data/README.md), then run the cleaning pipeline:

```bash
PYTHONPATH=src python -m hr_analytics.data_cleaning
```

### 3. Configure Environment & PostgreSQL (Recommended Primary Source)

Copy `.env.example` to `.env` (gitignored) and set your local PostgreSQL settings:

```bash
cp .env.example .env
```

Create local databases (`hr_analytics`, plus `hr_analytics_test` for DB integration tests — see [`docs/database.md`](docs/database.md)) and load the cleaned dataset:

```bash
createdb -h localhost hr_analytics
createdb -h localhost hr_analytics_test
PYTHONPATH=src python -m hr_analytics.db_loader
```

> **CSV Fallback Mode:** If PostgreSQL is unavailable or `.env` is unconfigured, the dashboard automatically loads `data/processed/hr_employees_clean.csv` (attaching decoded ordinal labels in memory) and indicates fallback mode in the sidebar.

### 4. Run the Dashboard

```bash
streamlit run app.py
```

### 5. Run Tests & Linting

```bash
pytest -v
ruff check app.py src/ tests/
```

*(Running `PGTESTDATABASE="" pytest -v` executes all synthetic-fixture unit, EDA, statistics, chart, and Streamlit `AppTest` checks without requiring a local PostgreSQL server.)*

---

## Data Source, Attribution & Limitations

- **Source & Attribution:** **IBM HR Analytics Employee Attrition & Performance** (fictional sample data created by IBM data scientists, distributed via [Kaggle](https://www.kaggle.com/datasets/pavansubhasht/ibm-hr-analytics-attrition-dataset) under **ODbL 1.0 / DbCL 1.0** terms). See [`data/README.md`](data/README.md) for full details.
- **Synthetic & Cross-Sectional:** Records are synthetic and represent a single point-in-time snapshot without hire or exit dates.
- **Snapshot Attrition Proportion:** Calculated as `employees_left / total_employee_records_in_group × 100`. This is **not** an annualized turnover rate.
- **Unspecified Currency:** `MonthlyIncome` has no confirmed currency code in the source dataset and is displayed without currency symbols.
- **Non-Causal & Aggregate Only:** Reported patterns are statistical associations, not causal proof; no individual employee attrition risk scores or predictive ML models are produced.

---

## Future Improvements

- Add role-specific retention benchmarking exports (filtered CSV/summary download buttons directly inside the dashboard).
- Add a multi-period longitudinal schema extension if real time-stamped HRIS snapshots become available (enabling true cohort survival and annualized turnover).
- Optionally containerize the Streamlit + PostgreSQL stack with Docker Compose for one-command cloud or local evaluation.

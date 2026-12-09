# System Architecture — HR Analytics & Workforce Insights

This document describes the verified end-to-end architecture, module responsibilities, and design decisions connecting raw HR data ingestion through PostgreSQL analytics, Python statistical inference, and the interactive Streamlit + Plotly BI dashboard.

---

## 1. End-to-End Data Flow

```mermaid
flowchart LR
    RAW["Raw CSV<br/>data/raw/WA_Fn-UseC_-HR-Employee-Attrition.csv<br/>(1,470 rows × 35 cols, gitignored)"]
    CLEAN["Cleaning & Validation<br/>data_loader.py · validation.py · data_cleaning.py"]
    PROC["Processed CSV<br/>data/processed/hr_employees_clean.csv<br/>(1,470 rows × 36 cols, gitignored)"]
    PG[("PostgreSQL 16<br/>5 Normalized Tables + 6 Views<br/>sql/schema.sql · sql/views.sql")]
    SQL["Analytical SQL Suite<br/>sql/queries/01..04.sql"]
    PY["Python EDA & Statistics<br/>eda.py · statistics.py · visualizations.py<br/>4 Jupyter Notebooks + reports/eda_report.md"]
    DASH["Interactive BI Dashboard<br/>app.py + dashboard/* (Streamlit + Plotly)"]

    RAW --> CLEAN --> PROC
    PROC -->|"db_loader.py (Primary)"| PG
    PG --> SQL
    PG -->|"vw_employee_analytics (Primary)"| PY
    PG -->|"vw_employee_analytics (Primary)"| DASH
    PROC -.->|"Automatic Fallback"| PY
    PROC -.->|"Automatic Fallback"| DASH
```

---

## 2. Module & Layer Responsibilities

| Layer | File / Path | Responsibility |
| :--- | :--- | :--- |
| **Configuration** | `src/hr_analytics/__init__.py`, `.env.example`, `.streamlit/config.toml` | Project-relative paths (`PROJECT_ROOT`), safe environment variable templates, and light-first Streamlit theme tokens. |
| **Ingestion & Cleaning** | `data_loader.py`, `validation.py`, `data_cleaning.py` | UTF-8 BOM-safe CSV loading, schema/uniqueness/finiteness/range checks, removal of verified constant columns (`EmployeeCount`, `Over18`, `StandardHours`), `snake_case` normalization, derived age/tenure bands, and byte-identical CSV persistence. |
| **PostgreSQL Storage** | `database.py`, `db_loader.py`, `sql/schema.sql`, `sql/views.sql`, `sql/queries/*.sql` | Normalized 5-table schema (`departments`, `job_roles`, `employees`, `employee_compensation`, `employee_surveys`), parameterized idempotent upserts, automated SQL-vs-Pandas reconciliation, 6 reusable views, and 4 analytical SQL scripts. |
| **EDA & Inference** | `eda.py`, `statistics.py`, `visualizations.py`, `notebooks/01..04.ipynb`, `reports/eda_report.md` | Reusable grouped attrition metrics, Wilson 95% confidence intervals, Holm–Bonferroni correction, Chi-square/Fisher, Mann–Whitney U, Kruskal–Wallis + post-hoc tests, Matplotlib/Seaborn figures, and narrative report. |
| **Interactive BI UI** | `app.py`, `src/hr_analytics/dashboard/` (`data.py`, `filters.py`, `metrics.py`, `charts.py`, `styles.py`, `pages/*.py`) | Cached PostgreSQL primary + CSV fallback loading, shared sidebar navigation & global filters, executive KPI cards, Plotly charts, and 4 focused analytical pages. |
| **Quality & CI** | `tests/test_*.py`, `.github/workflows/ci.yml` | Synthetic-fixture unit tests, isolated `hr_analytics_test` integration tests, Streamlit `AppTest` smoke tests, `ruff` linting, and GitHub Actions CI. |

---

## 3. Key Architectural Decisions

1. **Normalized Lookup Separation (`departments` vs. `job_roles`):** `job_roles` is intentionally decoupled from `departments` because roles such as `Manager` appear across all three departments (`Human Resources`, `Research & Development`, `Sales`).
2. **Primary PostgreSQL + Graceful CSV Fallback:** Both the EDA modules and the Streamlit dashboard query PostgreSQL `vw_employee_analytics` first for real relational BI workflow fidelity, while automatically falling back to `data/processed/hr_employees_clean.csv` with in-memory ordinal label decoding if a local database is unavailable.
3. **Single Source of Truth for Metrics:** Grouped attrition denominators (`employees_left / total_employees_in_group * 100`), Wilson confidence intervals, and job-level pay stratification live in `eda.py` and `statistics.py` and are imported directly by notebooks, dashboard modules, and tests—avoiding duplicated metric code.
4. **Analytical Guardrails Enforced in Code & UI:** No currency symbols are assumed on `MonthlyIncome`, attrition is explicitly labeled as a cross-sectional **Snapshot Attrition Proportion** (never annualized turnover), and no individual employee risk scoring or causal modeling is performed.

---

## Related Documentation

- Database ERD, setup, and SQL guide: [`docs/database.md`](database.md)
- Dataset source, licensing, and limitations: [`data/README.md`](../data/README.md)
- Statistical findings report: [`reports/eda_report.md`](../reports/eda_report.md)

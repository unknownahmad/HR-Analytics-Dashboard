# PostgreSQL Database & Analytical SQL Guide

This guide documents the PostgreSQL 16 relational database, repeatable data-loading pipeline, reusable views, and analytical SQL queries built for the HR Analytics & Workforce Insights project.

---

## 1. Schema Design & Architecture

The cleaned dataset (`data/processed/hr_employees_clean.csv`, 1,470 rows × 36 columns) is normalized into five tables in [`sql/schema.sql`](../sql/schema.sql):

```mermaid
erDiagram
    departments ||--o{ employees : "contains"
    job_roles ||--o{ employees : "defines"
    employees ||--|| employee_compensation : "has"
    employees ||--|| employee_surveys : "has"

    departments {
        int department_id PK
        varchar department_name UK
    }

    job_roles {
        int job_role_id PK
        varchar job_role_name UK
    }

    employees {
        int employee_number PK
        int department_id FK
        int job_role_id FK
        smallint job_level
        smallint age
        varchar age_group
        varchar gender
        varchar marital_status
        smallint education
        varchar education_field
        smallint distance_from_home
        varchar business_travel
        smallint num_companies_worked
        smallint total_working_years
        smallint training_times_last_year
        smallint years_at_company
        varchar tenure_band
        smallint years_in_current_role
        smallint years_since_last_promotion
        smallint years_with_curr_manager
        varchar attrition
        boolean attrition_flag
    }

    employee_compensation {
        int employee_number PK
        int monthly_income
        int daily_rate
        int hourly_rate
        int monthly_rate
        smallint percent_salary_hike
        smallint stock_option_level
        varchar over_time
        boolean over_time_flag
    }

    employee_surveys {
        int employee_number PK
        smallint environment_satisfaction
        smallint job_involvement
        smallint job_satisfaction
        smallint performance_rating
        smallint relationship_satisfaction
        smallint work_life_balance
    }
```

### Key Design Decisions

1. **Stable Primary Key (`employee_number`):** Uses the dataset's unique positive integer `employee_number` directly across `employees`, `employee_compensation`, and `employee_surveys`.
2. **Independent `departments` and `job_roles` Tables:** Eliminates repeated department and role strings while keeping `job_roles` independent of `departments` rather than hierarchically nested—because `Manager` appears across all three departments (`Human Resources`: 11, `Research & Development`: 54, `Sales`: 37).
3. **1:1 Domain Separation (`employee_compensation`, `employee_surveys`):** Separates compensation/overtime attributes and ordinal 1–4 survey scores from core profile/tenure records without inventing artificial many-to-many or time-series tables.
4. **Integrity Constraints:** Enforces `NOT NULL`, `UNIQUE`, `CHECK` domain ranges (e.g., `age BETWEEN 18 AND 100`, `monthly_income > 0`, `job_level BETWEEN 1 AND 5`), label-to-boolean consistency (`attrition` vs. `attrition_flag`, `over_time` vs. `over_time_flag`), `ON DELETE RESTRICT` on lookup references, and `ON DELETE CASCADE` on 1:1 employee satellite tables.

---

## 2. Prerequisites & Local Setup (macOS)

1. **Install and start PostgreSQL 16 (Homebrew):**

   ```bash
   brew install postgresql@16
   brew services start postgresql@16
   pg_isready
   ```

2. **Create local main and isolated test databases:**

   ```bash
   createdb -h localhost hr_analytics
   createdb -h localhost hr_analytics_test
   ```

3. **Configure environment variables:**

   ```bash
   cp .env.example .env
   ```

   Edit `.env` (gitignored) with your local PostgreSQL settings:

   ```dotenv
   DATA_RAW_DIR=data/raw
   DATA_PROCESSED_DIR=data/processed

   PGHOST=localhost
   PGPORT=5432
   PGDATABASE=hr_analytics
   PGUSER=your_macos_username
   PGPASSWORD=
   PGTESTDATABASE=hr_analytics_test
   ```

---

## 3. Schema Initialization, Data Import & Reconciliation

Ensure you have generated the cleaned dataset first (`PYTHONPATH=src .venv/bin/python -m hr_analytics.data_cleaning`), then run the repeatable Python loader:

```bash
PYTHONPATH=src .venv/bin/python -m hr_analytics.db_loader
```

What [`src/hr_analytics/db_loader.py`](../src/hr_analytics/db_loader.py) does atomically:
1. Applies [`sql/schema.sql`](../sql/schema.sql) idempotently (`CREATE TABLE IF NOT EXISTS`, `CREATE INDEX IF NOT EXISTS`).
2. Upserts `departments`, `job_roles`, `employees`, `employee_compensation`, and `employee_surveys` inside a single transaction using parameterized `%s` queries (`ON CONFLICT DO UPDATE` / `DO NOTHING`). Running the loader twice keeps exact row counts (`1,470`) with zero duplicates.
3. Applies [`sql/views.sql`](../sql/views.sql) (`CREATE OR REPLACE VIEW`).
4. Runs `reconcile_database()` to verify `1,470` unique employees, `0` orphan foreign keys, and exact agreement between PostgreSQL views and Pandas calculations.

*(Optional manual `psql` step for schema/views alone: `psql -h localhost -v ON_ERROR_STOP=1 -d hr_analytics -f sql/schema.sql` and `-f sql/views.sql`.)*

---

## 4. Reusable SQL Views & Analytical Queries

### Views ([`sql/views.sql`](../sql/views.sql))

| View | Purpose |
| :--- | :--- |
| `vw_employee_analytics` | Joined 1-row-per-employee analytical dataset with decoded `CASE WHEN` labels for education, satisfaction, work-life balance, involvement, and rating scores. |
| `vw_executive_kpis` | Single-row organization snapshot summary (headcount, active/leaver counts, attrition %, mean/median monthly income, active payroll, tenure, overtime %). |
| `vw_department_summary` | Department-level headcount, workforce share %, attrition %, mean/median/P25/P75 monthly income, active payroll, tenure, and overtime %. |
| `vw_job_role_summary` | Role-level headcount, share %, attrition %, `RANK()` by attrition proportion, mean/median monthly income, and average tenure. |
| `vw_attrition_by_dimension` | Standardized stacked breakdown across `department`, `job_role`, `age_group`, `tenure_band`, `over_time`, `business_travel`, `job_satisfaction`, and `work_life_balance`. |
| `vw_compensation_by_attrition` | Compensation metrics grouped by `job_level` × `attrition` for fair within-level pay comparisons. |

### Analytical Query Files (`sql/queries/`)

Run any query file directly via `psql`:

```bash
psql -h localhost -v ON_ERROR_STOP=1 -d hr_analytics -f sql/queries/01_workforce_overview.sql
psql -h localhost -v ON_ERROR_STOP=1 -d hr_analytics -f sql/queries/02_attrition_breakdown.sql
psql -h localhost -v ON_ERROR_STOP=1 -d hr_analytics -f sql/queries/03_compensation_analysis.sql
psql -h localhost -v ON_ERROR_STOP=1 -d hr_analytics -f sql/queries/04_satisfaction_and_segments.sql
```

### Example Verified Results & Business Interpretation

- **Executive Baseline (`01_workforce_overview.sql`):** Out of `1,470` employee records, `1,233` (`83.88%`) are active and `237` (`16.12%`) are marked `Attrition = Yes`. Mean `MonthlyIncome` is `6,502.93` vs. median `4,919.00` (right-skewed distribution, unspecified monetary units).
- **Department & Role Hotspots (`02_attrition_breakdown.sql`):** `Sales` has the highest department attrition proportion (`20.63%`, `92/446`), while `Research & Development` accounts for `56.12%` of total exits (`133/237`) due to its larger headcount (`961`). At the role level, `Sales Representative` ranks #1 at `39.76%` (`33/83`), followed by `Laboratory Technician` at `23.94%` (`62/259`).
- **Overtime & Early Tenure (`02_attrition_breakdown.sql`, `04_satisfaction_and_segments.sql`):** Employees working overtime show a `30.53%` attrition proportion (`127/416`) compared with `10.44%` (`110/1,054`) for non-overtime staff. Within the `OverTime = Yes` & `0-1 yrs` tenure cohort (`n=69`), the snapshot attrition proportion reaches `55.07%` (`38/69`).
- **Stratified Compensation Check (`03_compensation_analysis.sql`):** Overall leavers have a much lower median income (`3,202.00` vs. `5,204.00` for active staff), largely because `143` of `237` exits occur in `JobLevel = 1`. When stratified within `JobLevel`, median differences narrow substantially (`-282.00` at Level 1, `+11.50` at Level 2, `-95.50` at Level 3), demonstrating why seniority-stratified comparisons are essential.

> **Analytical Caveats:** All figures come from IBM's synthetic cross-sectional snapshot (`n=1,470`). Attrition proportions are **not** annualized turnover rates, compensation fields have no verified currency unit, relationships are non-causal associations, and all analysis remains strictly aggregate.

---

## 5. Running Tests

Database tests target `PGTESTDATABASE` (`hr_analytics_test`) exclusively and never touch `hr_analytics`:

```bash
.venv/bin/pytest -v
```

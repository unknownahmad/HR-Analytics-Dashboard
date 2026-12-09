"""Idempotent PostgreSQL schema setup, data loading, and reconciliation."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import psycopg

from hr_analytics import PROJECT_ROOT
from hr_analytics.data_loader import get_processed_data_path
from hr_analytics.database import DatabaseConfig, get_connection

SQL_DIR = PROJECT_ROOT / "sql"
DEFAULT_SCHEMA_PATH = SQL_DIR / "schema.sql"
DEFAULT_VIEWS_PATH = SQL_DIR / "views.sql"

REQUIRED_CLEAN_COLUMNS: tuple[str, ...] = (
    "age",
    "attrition",
    "business_travel",
    "daily_rate",
    "department",
    "distance_from_home",
    "education",
    "education_field",
    "employee_number",
    "environment_satisfaction",
    "gender",
    "hourly_rate",
    "job_involvement",
    "job_level",
    "job_role",
    "job_satisfaction",
    "marital_status",
    "monthly_income",
    "monthly_rate",
    "num_companies_worked",
    "over_time",
    "percent_salary_hike",
    "performance_rating",
    "relationship_satisfaction",
    "stock_option_level",
    "total_working_years",
    "training_times_last_year",
    "work_life_balance",
    "years_at_company",
    "years_in_current_role",
    "years_since_last_promotion",
    "years_with_curr_manager",
    "attrition_flag",
    "over_time_flag",
    "age_group",
    "tenure_band",
)


@dataclass(frozen=True)
class LoadSummary:
    """Row counts observed immediately after loading data into PostgreSQL."""

    input_rows: int
    departments_count: int
    job_roles_count: int
    employees_count: int
    compensation_count: int
    surveys_count: int


def execute_sql_file(conn: psycopg.Connection, sql_path: Path | str) -> None:
    """Execute a SQL script inside an atomic transaction."""
    path = Path(sql_path)
    if not path.exists():
        raise FileNotFoundError(f"SQL file not found: '{path}'")

    sql_text = path.read_text(encoding="utf-8")
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute(sql_text)


def apply_schema(
    conn: psycopg.Connection,
    schema_path: Path | str = DEFAULT_SCHEMA_PATH,
) -> None:
    """Create database tables, constraints, and indexes idempotently."""
    execute_sql_file(conn, schema_path)


def apply_views(
    conn: psycopg.Connection,
    views_path: Path | str = DEFAULT_VIEWS_PATH,
) -> None:
    """Create or replace reusable analytical SQL views."""
    execute_sql_file(conn, views_path)


def _validate_clean_dataframe(df: pd.DataFrame) -> None:
    """Verify cleaned DataFrame structure before inserting into PostgreSQL."""
    if df.empty:
        raise ValueError("Cleaned dataset is empty; nothing to load into PostgreSQL.")

    missing_cols = [col for col in REQUIRED_CLEAN_COLUMNS if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Cleaned dataset is missing required columns: {missing_cols}")

    null_counts = df[list(REQUIRED_CLEAN_COLUMNS)].isna().sum()
    cols_with_nulls = {col: int(cnt) for col, cnt in null_counts.items() if cnt > 0}
    if cols_with_nulls:
        raise ValueError(f"Cleaned dataset contains missing values: {cols_with_nulls}")

    if df["employee_number"].duplicated().any():
        dup_ids = sorted(df.loc[df["employee_number"].duplicated(), "employee_number"].tolist())
        raise ValueError(f"Duplicate employee_number values found before DB load: {dup_ids}")


def load_cleaned_dataframe(
    conn: psycopg.Connection,
    df: pd.DataFrame,
) -> LoadSummary:
    """Upsert cleaned HR records across normalized PostgreSQL tables in one transaction."""
    _validate_clean_dataframe(df)

    dept_names = sorted({str(val) for val in df["department"].unique()})
    role_names = sorted({str(val) for val in df["job_role"].unique()})

    with conn.transaction():
        with conn.cursor() as cur:
            cur.executemany(
                """
                INSERT INTO departments (department_name)
                VALUES (%s)
                ON CONFLICT (department_name) DO NOTHING;
                """,
                [(name,) for name in dept_names],
            )
            cur.execute("SELECT department_name, department_id FROM departments;")
            dept_map = {name: dept_id for name, dept_id in cur.fetchall()}

            cur.executemany(
                """
                INSERT INTO job_roles (job_role_name)
                VALUES (%s)
                ON CONFLICT (job_role_name) DO NOTHING;
                """,
                [(name,) for name in role_names],
            )
            cur.execute("SELECT job_role_name, job_role_id FROM job_roles;")
            role_map = {name: role_id for name, role_id in cur.fetchall()}

            employee_rows = [
                (
                    int(row.employee_number),
                    int(dept_map[str(row.department)]),
                    int(role_map[str(row.job_role)]),
                    int(row.job_level),
                    int(row.age),
                    str(row.age_group),
                    str(row.gender),
                    str(row.marital_status),
                    int(row.education),
                    str(row.education_field),
                    int(row.distance_from_home),
                    str(row.business_travel),
                    int(row.num_companies_worked),
                    int(row.total_working_years),
                    int(row.training_times_last_year),
                    int(row.years_at_company),
                    str(row.tenure_band),
                    int(row.years_in_current_role),
                    int(row.years_since_last_promotion),
                    int(row.years_with_curr_manager),
                    str(row.attrition),
                    bool(row.attrition_flag),
                )
                for row in df.itertuples(index=False)
            ]

            cur.executemany(
                """
                INSERT INTO employees (
                    employee_number,
                    department_id,
                    job_role_id,
                    job_level,
                    age,
                    age_group,
                    gender,
                    marital_status,
                    education,
                    education_field,
                    distance_from_home,
                    business_travel,
                    num_companies_worked,
                    total_working_years,
                    training_times_last_year,
                    years_at_company,
                    tenure_band,
                    years_in_current_role,
                    years_since_last_promotion,
                    years_with_curr_manager,
                    attrition,
                    attrition_flag
                )
                VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                )
                ON CONFLICT (employee_number) DO UPDATE SET
                    department_id = EXCLUDED.department_id,
                    job_role_id = EXCLUDED.job_role_id,
                    job_level = EXCLUDED.job_level,
                    age = EXCLUDED.age,
                    age_group = EXCLUDED.age_group,
                    gender = EXCLUDED.gender,
                    marital_status = EXCLUDED.marital_status,
                    education = EXCLUDED.education,
                    education_field = EXCLUDED.education_field,
                    distance_from_home = EXCLUDED.distance_from_home,
                    business_travel = EXCLUDED.business_travel,
                    num_companies_worked = EXCLUDED.num_companies_worked,
                    total_working_years = EXCLUDED.total_working_years,
                    training_times_last_year = EXCLUDED.training_times_last_year,
                    years_at_company = EXCLUDED.years_at_company,
                    tenure_band = EXCLUDED.tenure_band,
                    years_in_current_role = EXCLUDED.years_in_current_role,
                    years_since_last_promotion = EXCLUDED.years_since_last_promotion,
                    years_with_curr_manager = EXCLUDED.years_with_curr_manager,
                    attrition = EXCLUDED.attrition,
                    attrition_flag = EXCLUDED.attrition_flag;
                """,
                employee_rows,
            )

            compensation_rows = [
                (
                    int(row.employee_number),
                    int(row.monthly_income),
                    int(row.daily_rate),
                    int(row.hourly_rate),
                    int(row.monthly_rate),
                    int(row.percent_salary_hike),
                    int(row.stock_option_level),
                    str(row.over_time),
                    bool(row.over_time_flag),
                )
                for row in df.itertuples(index=False)
            ]

            cur.executemany(
                """
                INSERT INTO employee_compensation (
                    employee_number,
                    monthly_income,
                    daily_rate,
                    hourly_rate,
                    monthly_rate,
                    percent_salary_hike,
                    stock_option_level,
                    over_time,
                    over_time_flag
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (employee_number) DO UPDATE SET
                    monthly_income = EXCLUDED.monthly_income,
                    daily_rate = EXCLUDED.daily_rate,
                    hourly_rate = EXCLUDED.hourly_rate,
                    monthly_rate = EXCLUDED.monthly_rate,
                    percent_salary_hike = EXCLUDED.percent_salary_hike,
                    stock_option_level = EXCLUDED.stock_option_level,
                    over_time = EXCLUDED.over_time,
                    over_time_flag = EXCLUDED.over_time_flag;
                """,
                compensation_rows,
            )

            survey_rows = [
                (
                    int(row.employee_number),
                    int(row.environment_satisfaction),
                    int(row.job_involvement),
                    int(row.job_satisfaction),
                    int(row.performance_rating),
                    int(row.relationship_satisfaction),
                    int(row.work_life_balance),
                )
                for row in df.itertuples(index=False)
            ]

            cur.executemany(
                """
                INSERT INTO employee_surveys (
                    employee_number,
                    environment_satisfaction,
                    job_involvement,
                    job_satisfaction,
                    performance_rating,
                    relationship_satisfaction,
                    work_life_balance
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (employee_number) DO UPDATE SET
                    environment_satisfaction = EXCLUDED.environment_satisfaction,
                    job_involvement = EXCLUDED.job_involvement,
                    job_satisfaction = EXCLUDED.job_satisfaction,
                    performance_rating = EXCLUDED.performance_rating,
                    relationship_satisfaction = EXCLUDED.relationship_satisfaction,
                    work_life_balance = EXCLUDED.work_life_balance;
                """,
                survey_rows,
            )

            cur.execute(
                """
                SELECT
                    (SELECT COUNT(*) FROM departments),
                    (SELECT COUNT(*) FROM job_roles),
                    (SELECT COUNT(*) FROM employees),
                    (SELECT COUNT(*) FROM employee_compensation),
                    (SELECT COUNT(*) FROM employee_surveys);
                """
            )
            dept_cnt, role_cnt, emp_cnt, comp_cnt, surv_cnt = cur.fetchone()

    return LoadSummary(
        input_rows=int(len(df)),
        departments_count=int(dept_cnt),
        job_roles_count=int(role_cnt),
        employees_count=int(emp_cnt),
        compensation_count=int(comp_cnt),
        surveys_count=int(surv_cnt),
    )


def reconcile_database(
    conn: psycopg.Connection,
    df: pd.DataFrame,
) -> dict[str, object]:
    """Verify database row counts, referential integrity, and aggregate metrics against Pandas."""
    expected_rows = int(len(df))
    expected_active = int((~df["attrition_flag"]).sum())
    expected_left = int(df["attrition_flag"].sum())
    expected_attrition_pct = round(100.0 * expected_left / expected_rows, 2)
    expected_avg_income = round(float(df["monthly_income"].mean()), 2)
    expected_median_income = round(float(df["monthly_income"].median()), 2)
    expected_active_payroll = int(df.loc[~df["attrition_flag"], "monthly_income"].sum())
    expected_avg_tenure = round(float(df["years_at_company"].mean()), 2)

    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM employees),
                (SELECT COUNT(DISTINCT employee_number) FROM employees),
                (SELECT COUNT(*) FROM employee_compensation),
                (SELECT COUNT(*) FROM employee_surveys),
                (SELECT COUNT(*) FROM vw_employee_analytics);
            """
        )
        emp_cnt, uniq_emp_cnt, comp_cnt, surv_cnt, view_cnt = [int(v) for v in cur.fetchone()]

        cur.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM employees e LEFT JOIN departments d ON e.department_id = d.department_id WHERE d.department_id IS NULL),
                (SELECT COUNT(*) FROM employees e LEFT JOIN job_roles jr ON e.job_role_id = jr.job_role_id WHERE jr.job_role_id IS NULL),
                (SELECT COUNT(*) FROM employee_compensation c LEFT JOIN employees e ON c.employee_number = e.employee_number WHERE e.employee_number IS NULL),
                (SELECT COUNT(*) FROM employee_surveys s LEFT JOIN employees e ON s.employee_number = e.employee_number WHERE e.employee_number IS NULL);
            """
        )
        orphan_counts = [int(v) for v in cur.fetchone()]

        cur.execute(
            """
            SELECT
                total_employees,
                active_employees,
                employees_left,
                attrition_pct,
                avg_monthly_income,
                median_monthly_income,
                active_monthly_payroll,
                avg_tenure_years
            FROM vw_executive_kpis;
            """
        )
        exec_row = cur.fetchone()

        cur.execute(
            """
            SELECT department, total_employees, employees_left, avg_monthly_income
            FROM vw_department_summary
            ORDER BY department;
            """
        )
        db_dept_rows = cur.fetchall()

    mismatches: list[str] = []
    if emp_cnt != expected_rows or uniq_emp_cnt != expected_rows:
        mismatches.append(
            f"employees count={emp_cnt} (unique={uniq_emp_cnt}) != expected {expected_rows}"
        )
    if comp_cnt != expected_rows:
        mismatches.append(f"employee_compensation count={comp_cnt} != expected {expected_rows}")
    if surv_cnt != expected_rows:
        mismatches.append(f"employee_surveys count={surv_cnt} != expected {expected_rows}")
    if view_cnt != expected_rows:
        mismatches.append(f"vw_employee_analytics count={view_cnt} != expected {expected_rows}")
    if any(cnt > 0 for cnt in orphan_counts):
        mismatches.append(f"Orphan foreign-key records detected: {orphan_counts}")

    (
        db_total,
        db_active,
        db_left,
        db_attr_pct,
        db_avg_inc,
        db_med_inc,
        db_active_pay,
        db_avg_ten,
    ) = exec_row

    checks = [
        ("total_employees", int(db_total), expected_rows),
        ("active_employees", int(db_active), expected_active),
        ("employees_left", int(db_left), expected_left),
        ("attrition_pct", float(db_attr_pct), expected_attrition_pct),
        ("avg_monthly_income", float(db_avg_inc), expected_avg_income),
        ("median_monthly_income", float(db_med_inc), expected_median_income),
        ("active_monthly_payroll", int(db_active_pay), expected_active_payroll),
        ("avg_tenure_years", float(db_avg_ten), expected_avg_tenure),
    ]
    for label, db_val, pd_val in checks:
        if abs(db_val - pd_val) > 0.01:
            mismatches.append(f"{label}: SQL={db_val} != Pandas={pd_val}")

    pd_dept = (
        df.groupby("department", as_index=True)
        .agg(
            total=("employee_number", "count"),
            left=("attrition_flag", "sum"),
            avg_inc=("monthly_income", "mean"),
        )
        .sort_index()
    )
    db_dept_map = {
        dept: (int(total), int(left), float(avg_inc))
        for dept, total, left, avg_inc in db_dept_rows
    }
    if set(db_dept_map.keys()) != set(pd_dept.index):
        mismatches.append(
            f"Department mismatch: SQL={sorted(db_dept_map)} != Pandas={sorted(pd_dept.index)}"
        )
    else:
        for dept, row in pd_dept.iterrows():
            db_t, db_l, db_a = db_dept_map[dept]
            pd_t, pd_l, pd_a = int(row["total"]), int(row["left"]), round(float(row["avg_inc"]), 2)
            if db_t != pd_t or db_l != pd_l or abs(db_a - pd_a) > 0.01:
                mismatches.append(
                    f"Dept '{dept}' mismatch: SQL=({db_t}, {db_l}, {db_a}) != Pandas=({pd_t}, {pd_l}, {pd_a})"
                )

    if mismatches:
        raise ValueError("Database reconciliation failed: " + "; ".join(mismatches))

    return {
        "status": "PASSED",
        "rows_verified": emp_cnt,
        "unique_employee_numbers": uniq_emp_cnt,
        "orphan_records": sum(orphan_counts),
        "total_employees": int(db_total),
        "active_employees": int(db_active),
        "employees_left": int(db_left),
        "attrition_pct": float(db_attr_pct),
        "avg_monthly_income": float(db_avg_inc),
        "median_monthly_income": float(db_med_inc),
        "active_monthly_payroll": int(db_active_pay),
        "avg_tenure_years": float(db_avg_ten),
        "departments_reconciled": len(db_dept_map),
    }


def setup_and_load_database(
    csv_path: Path | str | None = None,
    config: DatabaseConfig | None = None,
    schema_path: Path | str = DEFAULT_SCHEMA_PATH,
    views_path: Path | str = DEFAULT_VIEWS_PATH,
) -> tuple[LoadSummary, dict[str, object]]:
    """Initialize schema, load cleaned HR CSV idempotently, create views, and reconcile."""
    resolved_csv = Path(csv_path) if csv_path is not None else get_processed_data_path()
    if not resolved_csv.exists():
        raise FileNotFoundError(
            f"Cleaned dataset not found at '{resolved_csv}'. "
            "Run 'PYTHONPATH=src .venv/bin/python -m hr_analytics.data_cleaning' first."
        )

    df = pd.read_csv(resolved_csv, encoding="utf-8")
    with get_connection(config=config) as conn:
        apply_schema(conn, schema_path=schema_path)
        summary = load_cleaned_dataframe(conn, df)
        apply_views(conn, views_path=views_path)
        reconciliation = reconcile_database(conn, df)

    return summary, reconciliation


def format_load_report(summary: LoadSummary, reconciliation: dict[str, object]) -> str:
    """Format a readable CLI summary of database loading and reconciliation."""
    lines = [
        "=== PostgreSQL Load & Reconciliation Summary ===",
        f"Input cleaned rows:     {summary.input_rows}",
        f"departments rows:       {summary.departments_count}",
        f"job_roles rows:         {summary.job_roles_count}",
        f"employees rows:         {summary.employees_count}",
        f"employee_compensation:  {summary.compensation_count}",
        f"employee_surveys:       {summary.surveys_count}",
        f"Reconciliation status:  {reconciliation['status']}",
        f"Orphan FK records:      {reconciliation['orphan_records']}",
        f"Snapshot attrition:     {reconciliation['employees_left']}/{reconciliation['total_employees']} ({reconciliation['attrition_pct']}%)",
        f"Income avg / median:    {reconciliation['avg_monthly_income']} / {reconciliation['median_monthly_income']}",
        f"Active monthly payroll: {reconciliation['active_monthly_payroll']}",
        f"Average tenure (yrs):   {reconciliation['avg_tenure_years']}",
    ]
    return "\n".join(lines)


def main() -> None:
    """CLI entry point to initialize PostgreSQL schema, import cleaned CSV, and reconcile."""
    summary, reconciliation = setup_and_load_database()
    print(format_load_report(summary, reconciliation))


if __name__ == "__main__":
    main()

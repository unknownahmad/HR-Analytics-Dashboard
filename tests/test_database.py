"""Unit and isolated integration tests for PostgreSQL configuration, schema, loader, and SQL."""

from pathlib import Path
import pandas as pd
import psycopg
from psycopg import errors as pg_errors
import pytest

from hr_analytics import PROJECT_ROOT
from hr_analytics.data_cleaning import clean_hr_data
from hr_analytics.database import DatabaseConfig, check_connection, get_connection
from hr_analytics.db_loader import (
    apply_schema,
    apply_views,
    execute_sql_file,
    load_cleaned_dataframe,
    reconcile_database,
    setup_and_load_database,
)


def _get_isolated_test_config() -> DatabaseConfig:
    """Resolve test database configuration and ensure it never points to the main DB."""
    try:
        config = DatabaseConfig.from_env(use_test_db=True)
    except ValueError as exc:
        pytest.skip(f"PostgreSQL test database not configured: {exc}")

    if not config.dbname.endswith("_test"):
        pytest.fail(
            f"Safety guard triggered: PGTESTDATABASE='{config.dbname}' must end with '_test'."
        )
    return config


@pytest.fixture
def pg_test_conn():
    """Provide a clean isolated connection to hr_analytics_test, skipping if unavailable."""
    config = _get_isolated_test_config()
    try:
        conn = get_connection(config=config, connect_timeout=2)
    except ConnectionError as exc:
        pytest.skip(f"PostgreSQL test database unavailable: {exc}")

    try:
        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute(
                    """
                    DROP VIEW IF EXISTS
                        vw_compensation_by_attrition,
                        vw_attrition_by_dimension,
                        vw_job_role_summary,
                        vw_department_summary,
                        vw_executive_kpis,
                        vw_employee_analytics
                    CASCADE;
                    DROP TABLE IF EXISTS
                        employee_surveys,
                        employee_compensation,
                        employees,
                        job_roles,
                        departments
                    CASCADE;
                    """
                )
        yield conn
    finally:
        conn.close()


@pytest.fixture
def cleaned_synthetic_df(synthetic_df: pd.DataFrame) -> pd.DataFrame:
    """Cleaned 6-row synthetic HR dataset."""
    cleaned, _ = clean_hr_data(synthetic_df)
    return cleaned


def test_database_config_from_env_reads_main_and_test_names(monkeypatch) -> None:
    """DatabaseConfig reads PG* variables cleanly for main and test modes."""
    monkeypatch.setenv("PGHOST", "localhost")
    monkeypatch.setenv("PGPORT", "5432")
    monkeypatch.setenv("PGDATABASE", "hr_analytics")
    monkeypatch.setenv("PGTESTDATABASE", "hr_analytics_test")
    monkeypatch.setenv("PGUSER", "tester")
    monkeypatch.setenv("PGPASSWORD", "secret_placeholder")

    main_cfg = DatabaseConfig.from_env(use_test_db=False, load_env=False)
    test_cfg = DatabaseConfig.from_env(use_test_db=True, load_env=False)

    assert main_cfg.dbname == "hr_analytics"
    assert test_cfg.dbname == "hr_analytics_test"
    assert main_cfg.port == 5432
    assert main_cfg.user == "tester"


def test_database_config_missing_required_vars_raises(monkeypatch) -> None:
    """Missing PGDATABASE or PGUSER raises a clear ValueError."""
    monkeypatch.setenv("PGHOST", "localhost")
    monkeypatch.setenv("PGPORT", "5432")
    monkeypatch.delenv("PGDATABASE", raising=False)
    monkeypatch.delenv("PGUSER", raising=False)

    with pytest.raises(ValueError, match="PGDATABASE") as exc_info:
        DatabaseConfig.from_env(load_env=False)

    assert "PGUSER" in str(exc_info.value)


@pytest.mark.parametrize("bad_port", ["not_an_int", "0", "70000"])
def test_database_config_invalid_port_raises(monkeypatch, bad_port: str) -> None:
    """Non-numeric or out-of-range PGPORT raises ValueError."""
    monkeypatch.setenv("PGHOST", "localhost")
    monkeypatch.setenv("PGPORT", bad_port)
    monkeypatch.setenv("PGDATABASE", "hr_analytics_test")
    monkeypatch.setenv("PGUSER", "tester")

    with pytest.raises(ValueError, match="PGPORT"):
        DatabaseConfig.from_env(load_env=False)


def test_get_connection_unreachable_port_raises_connection_error() -> None:
    """Connecting to an unreachable port raises a clear ConnectionError."""
    bad_cfg = DatabaseConfig(
        host="127.0.0.1",
        port=59999,
        dbname="hr_analytics_test",
        user="nobody",
        password="",
    )

    with pytest.raises(ConnectionError, match="Could not connect to PostgreSQL"):
        get_connection(config=bad_cfg, connect_timeout=1)


def test_setup_and_load_missing_csv_raises(tmp_path: Path) -> None:
    """Missing cleaned CSV raises FileNotFoundError before touching the DB."""
    missing_csv = tmp_path / "missing_clean.csv"

    with pytest.raises(FileNotFoundError, match="Cleaned dataset not found"):
        setup_and_load_database(csv_path=missing_csv)


def test_load_cleaned_dataframe_rejects_incomplete_dataframe(pg_test_conn) -> None:
    """Incomplete or empty DataFrames fail loudly before insertion."""
    apply_schema(pg_test_conn)

    with pytest.raises(ValueError, match="empty"):
        load_cleaned_dataframe(pg_test_conn, pd.DataFrame())

    with pytest.raises(ValueError, match="missing required columns"):
        load_cleaned_dataframe(pg_test_conn, pd.DataFrame([{"employee_number": 1}]))


def test_execute_sql_file_missing_path_raises(pg_test_conn, tmp_path: Path) -> None:
    """Missing SQL file raises FileNotFoundError."""
    with pytest.raises(FileNotFoundError, match="SQL file not found"):
        execute_sql_file(pg_test_conn, tmp_path / "missing.sql")


def test_check_connection_succeeds_on_test_db() -> None:
    """Health check returns True when test PostgreSQL database is reachable."""
    config = _get_isolated_test_config()
    try:
        assert check_connection(config=config) is True
    except ConnectionError as exc:
        pytest.skip(f"PostgreSQL test database unavailable: {exc}")


def test_schema_creation_is_idempotent(pg_test_conn) -> None:
    """Applying schema.sql twice succeeds and creates all five normalized tables."""
    apply_schema(pg_test_conn)
    apply_schema(pg_test_conn)

    with pg_test_conn.cursor() as cur:
        cur.execute(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
            ORDER BY table_name;
            """
        )
        tables = [row[0] for row in cur.fetchall()]

    assert tables == [
        "departments",
        "employee_compensation",
        "employee_surveys",
        "employees",
        "job_roles",
    ]


def test_load_and_duplicate_reimport_are_idempotent(
    pg_test_conn,
    cleaned_synthetic_df: pd.DataFrame,
) -> None:
    """Importing the same dataset twice creates zero duplicate records."""
    apply_schema(pg_test_conn)

    first = load_cleaned_dataframe(pg_test_conn, cleaned_synthetic_df)
    second = load_cleaned_dataframe(pg_test_conn, cleaned_synthetic_df)

    assert first.input_rows == 6
    assert first.employees_count == 6
    assert first.compensation_count == 6
    assert first.surveys_count == 6
    assert second == first


def test_referential_integrity_and_check_constraints(
    pg_test_conn,
    cleaned_synthetic_df: pd.DataFrame,
) -> None:
    """Foreign keys, ON DELETE RESTRICT, and CHECK constraints enforce data integrity."""
    apply_schema(pg_test_conn)
    load_cleaned_dataframe(pg_test_conn, cleaned_synthetic_df)

    # Invalid foreign key department_id should fail.
    with pytest.raises(pg_errors.ForeignKeyViolation):
        with pg_test_conn.transaction():
            with pg_test_conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO employees (
                        employee_number, department_id, job_role_id, job_level,
                        age, age_group, gender, marital_status, education,
                        education_field, distance_from_home, business_travel,
                        num_companies_worked, total_working_years,
                        training_times_last_year, years_at_company, tenure_band,
                        years_in_current_role, years_since_last_promotion,
                        years_with_curr_manager, attrition, attrition_flag
                    )
                    VALUES (
                        99999, 99999, 1, 1, 30, '26-35', 'Male', 'Single', 3,
                        'Life Sciences', 5, 'Non-Travel', 1, 5, 2, 2, '2-4 yrs',
                        1, 0, 1, 'No', FALSE
                    );
                    """
                )

    # Deleting a referenced department must be blocked by ON DELETE RESTRICT.
    with pytest.raises(pg_errors.ForeignKeyViolation):
        with pg_test_conn.transaction():
            with pg_test_conn.cursor() as cur:
                cur.execute("DELETE FROM departments;")

    # Non-positive monthly_income violates CHECK (monthly_income > 0).
    with pytest.raises(pg_errors.CheckViolation):
        with pg_test_conn.transaction():
            with pg_test_conn.cursor() as cur:
                cur.execute(
                    "UPDATE employee_compensation SET monthly_income = -100 WHERE employee_number = 9001;"
                )

    # Mismatched attrition vs attrition_flag violates consistency CHECK constraint.
    with pytest.raises(pg_errors.CheckViolation):
        with pg_test_conn.transaction():
            with pg_test_conn.cursor() as cur:
                cur.execute(
                    "UPDATE employees SET attrition_flag = TRUE WHERE employee_number = 9001;"
                )


def test_analytical_views_and_reconciliation(
    pg_test_conn,
    cleaned_synthetic_df: pd.DataFrame,
) -> None:
    """Views return accurate metrics and reconcile 100% with Pandas calculations."""
    apply_schema(pg_test_conn)
    load_cleaned_dataframe(pg_test_conn, cleaned_synthetic_df)
    apply_views(pg_test_conn)

    report = reconcile_database(pg_test_conn, cleaned_synthetic_df)
    assert report["status"] == "PASSED"
    assert report["total_employees"] == 6
    assert report["employees_left"] == 2
    assert report["active_employees"] == 4
    assert report["orphan_records"] == 0

    with pg_test_conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM vw_department_summary;")
        assert cur.fetchone()[0] == 3

        cur.execute("SELECT COUNT(*) FROM vw_job_role_summary;")
        assert cur.fetchone()[0] == 6

        cur.execute("SELECT COUNT(*) FROM vw_attrition_by_dimension;")
        assert cur.fetchone()[0] > 0

        cur.execute("SELECT COUNT(*) FROM vw_compensation_by_attrition;")
        assert cur.fetchone()[0] > 0

    # Verify reconciliation catches a mismatch if Pandas baseline differs from DB.
    altered_df = cleaned_synthetic_df.copy()
    altered_df.loc[0, "monthly_income"] += 5000
    with pytest.raises(ValueError, match="Database reconciliation failed"):
        reconcile_database(pg_test_conn, altered_df)


def test_analytical_sql_query_files_execute_cleanly(
    pg_test_conn,
    cleaned_synthetic_df: pd.DataFrame,
) -> None:
    """Every analytical SQL query file in sql/queries/ executes without syntax or runtime errors."""
    apply_schema(pg_test_conn)
    load_cleaned_dataframe(pg_test_conn, cleaned_synthetic_df)
    apply_views(pg_test_conn)

    query_files = sorted((PROJECT_ROOT / "sql" / "queries").glob("*.sql"))
    assert len(query_files) == 4

    for sql_file in query_files:
        sql_text = sql_file.read_text(encoding="utf-8")
        with pg_test_conn.cursor() as cur:
            cur.execute(sql_text)
            while True:
                if cur.description is not None:
                    cur.fetchall()
                if not cur.nextset():
                    break

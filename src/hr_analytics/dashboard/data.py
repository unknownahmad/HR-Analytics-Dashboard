"""Data loading, caching, validation, and PostgreSQL/CSV fallback handling."""

from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import psycopg
import streamlit as st

from hr_analytics.database import DatabaseConfig, get_connection
from hr_analytics.eda import attach_ordinal_labels, load_analysis_dataset

REQUIRED_DASHBOARD_COLUMNS: tuple[str, ...] = (
    "employee_number",
    "department",
    "job_role",
    "job_level",
    "age",
    "age_group",
    "gender",
    "marital_status",
    "education",
    "education_label",
    "education_field",
    "business_travel",
    "over_time",
    "over_time_flag",
    "years_at_company",
    "tenure_band",
    "monthly_income",
    "percent_salary_hike",
    "attrition",
    "attrition_flag",
    "job_satisfaction",
    "job_satisfaction_label",
    "environment_satisfaction",
    "environment_satisfaction_label",
    "work_life_balance",
    "work_life_balance_label",
)


class DataUnavailableError(RuntimeError):
    """Raised when neither PostgreSQL nor the cleaned CSV fallback can provide data."""


@dataclass(frozen=True)
class DashboardDataResult:
    """Loaded analytical dataset paired with source metadata and fallback status."""

    df: pd.DataFrame
    source: str
    source_label: str
    is_fallback: bool
    fallback_reason: str | None = None


def validate_dashboard_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Validate that required analytical columns exist and the dataset is non-empty."""
    if df is None or df.empty:
        raise ValueError("Loaded dataset is empty; expected at least one employee record.")

    enriched = attach_ordinal_labels(df)
    missing = [col for col in REQUIRED_DASHBOARD_COLUMNS if col not in enriched.columns]
    if missing:
        raise ValueError(
            f"Dataset is missing required dashboard column(s): {', '.join(missing)}."
        )
    return enriched


def load_dashboard_data(
    prefer_db: bool = True,
    csv_path: Path | str | None = None,
) -> DashboardDataResult:
    """Load analytical data from PostgreSQL (primary) or cleaned CSV (fallback)."""
    fallback_reason: str | None = None

    if prefer_db:
        try:
            config = DatabaseConfig.from_env(use_test_db=False)
            with get_connection(config=config, connect_timeout=3) as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT * FROM vw_employee_analytics ORDER BY employee_number;")
                    columns = [desc.name for desc in cur.description]
                    rows = cur.fetchall()
            db_df = validate_dashboard_dataframe(pd.DataFrame(rows, columns=columns))
            return DashboardDataResult(
                df=db_df,
                source="postgresql",
                source_label=f"PostgreSQL ({config.dbname}.vw_employee_analytics)",
                is_fallback=False,
                fallback_reason=None,
            )
        except (ValueError, ConnectionError, psycopg.Error) as exc:
            fallback_reason = str(exc)

    try:
        csv_df, csv_source = load_analysis_dataset(prefer_db=False, csv_path=csv_path)
        validated_df = validate_dashboard_dataframe(csv_df)
        return DashboardDataResult(
            df=validated_df,
            source="csv",
            source_label=f"Processed CSV Fallback ({csv_source.removeprefix('csv:')})",
            is_fallback=prefer_db,
            fallback_reason=fallback_reason,
        )
    except FileNotFoundError as exc:
        db_hint = f" PostgreSQL note: {fallback_reason}" if fallback_reason else ""
        raise DataUnavailableError(
            "Unable to load HR analytics data from PostgreSQL or the cleaned CSV fallback. "
            "Follow data/README.md to place the raw CSV in data/raw/, run "
            "'PYTHONPATH=src python -m hr_analytics.data_cleaning', and optionally run "
            "'PYTHONPATH=src python -m hr_analytics.db_loader' for PostgreSQL."
            + db_hint
        ) from exc


@st.cache_data(ttl=300, show_spinner=False)
def get_cached_dashboard_data(
    prefer_db: bool = True,
    csv_path: str | None = None,
) -> DashboardDataResult:
    """Cached wrapper around load_dashboard_data to avoid reloading on widget reruns."""
    return load_dashboard_data(prefer_db=prefer_db, csv_path=csv_path)

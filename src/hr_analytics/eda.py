"""Reusable exploratory data analysis (EDA) utilities for HR Workforce Insights."""

from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pandas as pd

from hr_analytics.data_loader import get_processed_data_path
from hr_analytics.database import DatabaseConfig, get_connection
from hr_analytics.statistics import wilson_confidence_interval

ORDINAL_LABEL_MAPS: dict[str, dict[int, str]] = {
    "education": {
        1: "Below College",
        2: "College",
        3: "Bachelor",
        4: "Master",
        5: "Doctor",
    },
    "environment_satisfaction": {1: "Low", 2: "Medium", 3: "High", 4: "Very High"},
    "job_involvement": {1: "Low", 2: "Medium", 3: "High", 4: "Very High"},
    "job_satisfaction": {1: "Low", 2: "Medium", 3: "High", 4: "Very High"},
    "performance_rating": {1: "Low", 2: "Good", 3: "Excellent", 4: "Outstanding"},
    "relationship_satisfaction": {1: "Low", 2: "Medium", 3: "High", 4: "Very High"},
    "work_life_balance": {1: "Bad", 2: "Good", 3: "Better", 4: "Best"},
}

KEY_NUMERIC_COLUMNS: tuple[str, ...] = (
    "age",
    "monthly_income",
    "daily_rate",
    "distance_from_home",
    "total_working_years",
    "years_at_company",
    "years_in_current_role",
    "years_since_last_promotion",
    "years_with_curr_manager",
    "percent_salary_hike",
    "job_level",
    "job_satisfaction",
    "environment_satisfaction",
    "work_life_balance",
    "job_involvement",
    "relationship_satisfaction",
    "performance_rating",
)

KEY_CATEGORICAL_COLUMNS: tuple[str, ...] = (
    "attrition",
    "department",
    "job_role",
    "gender",
    "marital_status",
    "education_field",
    "business_travel",
    "over_time",
    "age_group",
    "tenure_band",
)


def attach_ordinal_labels(df: pd.DataFrame) -> pd.DataFrame:
    """Attach human-readable *_label columns for ordinal 1-4 / 1-5 survey fields."""
    enriched = df.copy()
    for col, mapping in ORDINAL_LABEL_MAPS.items():
        label_col = f"{col}_label"
        if col in enriched.columns and label_col not in enriched.columns:
            enriched[label_col] = enriched[col].map(mapping).fillna("Unknown")
    return enriched


def load_analysis_dataset(
    prefer_db: bool = True,
    csv_path: Path | str | None = None,
) -> tuple[pd.DataFrame, str]:
    """Load the cleaned 1,470-row analytical dataset from PostgreSQL or processed CSV.

    Returns a tuple of (DataFrame, source_description). Both sources yield consistent
    columns, including decoded *_label fields for ordinal scores.
    """
    if prefer_db:
        try:
            config = DatabaseConfig.from_env(use_test_db=False)
            with get_connection(config=config, connect_timeout=3) as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT * FROM vw_employee_analytics ORDER BY employee_number;")
                    columns = [desc.name for desc in cur.description]
                    rows = cur.fetchall()
            return pd.DataFrame(rows, columns=columns), f"postgresql:{config.dbname}.vw_employee_analytics"
        except (ValueError, ConnectionError):
            pass

    resolved_csv = Path(csv_path) if csv_path is not None else get_processed_data_path()
    if not resolved_csv.exists():
        raise FileNotFoundError(
            f"Cleaned dataset not found at '{resolved_csv}'. "
            "Run 'PYTHONPATH=src python -m hr_analytics.data_cleaning' first."
        )

    df = pd.read_csv(resolved_csv, encoding="utf-8")
    df = attach_ordinal_labels(df)
    return df, f"csv:{resolved_csv.name}"


def dataset_overview(df: pd.DataFrame) -> dict[str, object]:
    """Return structural and quality diagnostics for an analytical DataFrame."""
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    categorical_cols = df.select_dtypes(include=["object", "string", "category", "bool"]).columns.tolist()
    null_counts = df.isna().sum()
    missing_by_column = {col: int(cnt) for col, cnt in null_counts.items() if cnt > 0}
    unique_counts = {col: int(df[col].nunique(dropna=True)) for col in df.columns}
    constant_columns = [col for col, n_uniq in unique_counts.items() if n_uniq <= 1]
    near_constant_numeric = [
        col
        for col in numeric_cols
        if unique_counts[col] == 2 and col not in {"attrition_flag", "over_time_flag"}
    ]

    return {
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "numeric_columns": numeric_cols,
        "categorical_columns": categorical_cols,
        "missing_values_total": int(null_counts.sum()),
        "missing_by_column": missing_by_column,
        "exact_duplicate_rows": int(df.duplicated().sum()),
        "unique_counts": unique_counts,
        "constant_columns": constant_columns,
        "near_constant_numeric_columns": near_constant_numeric,
    }


def numerical_summary(
    df: pd.DataFrame,
    columns: Sequence[str] | None = None,
) -> pd.DataFrame:
    """Compute descriptive statistics, IQR, skewness, and Tukey outlier counts (without deleting)."""
    target_cols = (
        [col for col in columns if col in df.columns]
        if columns is not None
        else df.select_dtypes(include=[np.number]).columns.tolist()
    )

    records: list[dict[str, object]] = []
    for col in target_cols:
        raw_series = df[col]
        missing = int(raw_series.isna().sum())
        series = pd.to_numeric(raw_series, errors="coerce").dropna()
        count = int(len(series))

        if count == 0:
            records.append(
                {
                    "column": col,
                    "count": 0,
                    "missing": missing,
                    "mean": np.nan,
                    "std": np.nan,
                    "min": np.nan,
                    "q25": np.nan,
                    "median": np.nan,
                    "q75": np.nan,
                    "max": np.nan,
                    "iqr": np.nan,
                    "skewness": np.nan,
                    "iqr_outlier_count": 0,
                    "iqr_outlier_pct": 0.0,
                }
            )
            continue

        q25 = float(series.quantile(0.25))
        median = float(series.quantile(0.50))
        q75 = float(series.quantile(0.75))
        iqr = q75 - q25
        lower_fence = q25 - 1.5 * iqr
        upper_fence = q75 + 1.5 * iqr
        outlier_count = int(((series < lower_fence) | (series > upper_fence)).sum()) if iqr > 0 else 0
        skew_val = float(series.skew()) if count >= 3 and series.nunique() > 1 else 0.0

        records.append(
            {
                "column": col,
                "count": count,
                "missing": missing,
                "mean": round(float(series.mean()), 2),
                "std": round(float(series.std(ddof=1)), 2) if count > 1 else 0.0,
                "min": round(float(series.min()), 2),
                "q25": round(q25, 2),
                "median": round(median, 2),
                "q75": round(q75, 2),
                "max": round(float(series.max()), 2),
                "iqr": round(iqr, 2),
                "skewness": round(skew_val, 3),
                "iqr_outlier_count": outlier_count,
                "iqr_outlier_pct": round(100.0 * outlier_count / count, 2),
            }
        )

    return pd.DataFrame(records)


def categorical_summary(
    df: pd.DataFrame,
    columns: Sequence[str] | None = None,
) -> pd.DataFrame:
    """Compute frequency and percentage distributions across categorical columns."""
    target_cols = (
        [col for col in columns if col in df.columns]
        if columns is not None
        else [col for col in KEY_CATEGORICAL_COLUMNS if col in df.columns]
    )

    rows: list[dict[str, object]] = []
    for col in target_cols:
        series = df[col].dropna()
        total = int(len(series))
        if total == 0:
            continue
        counts = series.value_counts()
        for category, cnt in counts.items():
            rows.append(
                {
                    "column": col,
                    "category": str(category),
                    "count": int(cnt),
                    "pct": round(100.0 * int(cnt) / total, 2),
                }
            )

    return pd.DataFrame(rows, columns=["column", "category", "count", "pct"])


def _extract_attrition_flag(df: pd.DataFrame) -> pd.Series:
    """Return a clean boolean Series representing Attrition == 'Yes'."""
    if "attrition_flag" in df.columns:
        return df["attrition_flag"].astype(bool)
    if "attrition" in df.columns:
        return df["attrition"].astype(str).str.strip() == "Yes"
    raise KeyError("Expected 'attrition_flag' or 'attrition' column in DataFrame.")


def attrition_by_group(
    df: pd.DataFrame,
    group_col: str,
    order: Sequence[str] | None = None,
    confidence: float = 0.95,
) -> pd.DataFrame:
    """Compute grouped snapshot attrition proportions, Wilson CIs, and share of all departures.

    Denominator for attrition_pct is ALWAYS total_employees inside that group
    (employees_left / total_employees). share_of_departures_pct divides by total
    departures across all valid rows in df.
    """
    columns = [
        "group",
        "total_employees",
        "active_employees",
        "employees_left",
        "attrition_pct",
        "ci_lower_pct",
        "ci_upper_pct",
        "share_of_departures_pct",
    ]
    if df.empty:
        return pd.DataFrame(columns=columns)
    if group_col not in df.columns:
        raise KeyError(f"Group column '{group_col}' not found in DataFrame.")

    working = df.copy()
    working["_left"] = _extract_attrition_flag(working)
    working = working.dropna(subset=[group_col])
    if working.empty:
        return pd.DataFrame(columns=columns)

    total_departures = int(working["_left"].sum())
    grouped = (
        working.groupby(group_col, dropna=True, observed=False)["_left"]
        .agg(total_employees="count", employees_left="sum")
        .reset_index()
    )

    records: list[dict[str, object]] = []
    for row in grouped.itertuples(index=False):
        group_val = getattr(row, group_col)
        total = int(row.total_employees)
        left = int(row.employees_left)
        active = total - left
        attr_pct = round(100.0 * left / total, 2) if total > 0 else 0.0
        ci_low, ci_high = wilson_confidence_interval(left, total, confidence=confidence)
        share_pct = round(100.0 * left / total_departures, 2) if total_departures > 0 else 0.0

        records.append(
            {
                "group": group_val,
                "total_employees": total,
                "active_employees": active,
                "employees_left": left,
                "attrition_pct": attr_pct,
                "ci_lower_pct": round(ci_low * 100.0, 2),
                "ci_upper_pct": round(ci_high * 100.0, 2),
                "share_of_departures_pct": share_pct,
            }
        )

    result = pd.DataFrame(records, columns=columns)
    if order is not None:
        order_map = {val: idx for idx, val in enumerate(order)}
        result["_sort"] = result["group"].map(lambda g: order_map.get(g, len(order_map)))
        result = result.sort_values(["_sort", "group"]).drop(columns=["_sort"]).reset_index(drop=True)
    else:
        result = result.sort_values(
            ["attrition_pct", "employees_left"], ascending=[False, False]
        ).reset_index(drop=True)

    return result


def attrition_by_two_groups(
    df: pd.DataFrame,
    row_col: str,
    col_col: str,
    min_cohort_size: int = 1,
) -> pd.DataFrame:
    """Compute aggregate snapshot attrition across combinations of two categorical fields."""
    columns = [
        row_col,
        col_col,
        "total_employees",
        "active_employees",
        "employees_left",
        "attrition_pct",
        "share_of_departures_pct",
        "avg_monthly_income",
        "median_monthly_income",
    ]
    if df.empty:
        return pd.DataFrame(columns=columns)

    working = df.copy()
    working["_left"] = _extract_attrition_flag(working)
    working = working.dropna(subset=[row_col, col_col])
    if working.empty:
        return pd.DataFrame(columns=columns)

    total_departures = int(working["_left"].sum())
    grouped = (
        working.groupby([row_col, col_col], dropna=True, observed=False)
        .agg(
            total_employees=("_left", "count"),
            employees_left=("_left", "sum"),
            avg_monthly_income=("monthly_income", "mean"),
            median_monthly_income=("monthly_income", "median"),
        )
        .reset_index()
    )
    grouped = grouped[grouped["total_employees"] >= min_cohort_size].copy()
    if grouped.empty:
        return pd.DataFrame(columns=columns)

    grouped["active_employees"] = grouped["total_employees"] - grouped["employees_left"]
    grouped["attrition_pct"] = (100.0 * grouped["employees_left"] / grouped["total_employees"]).round(2)
    grouped["share_of_departures_pct"] = (
        (100.0 * grouped["employees_left"] / total_departures).round(2)
        if total_departures > 0
        else 0.0
    )
    grouped["avg_monthly_income"] = grouped["avg_monthly_income"].round(2)
    grouped["median_monthly_income"] = grouped["median_monthly_income"].round(2)

    return (
        grouped[columns]
        .sort_values(["attrition_pct", "total_employees"], ascending=[False, False])
        .reset_index(drop=True)
    )


def compare_numeric_by_attrition(
    df: pd.DataFrame,
    columns: Sequence[str],
) -> pd.DataFrame:
    """Compare descriptive statistics of numeric features between Active and Left groups."""
    working = df.copy()
    working["_left"] = _extract_attrition_flag(working)

    records: list[dict[str, object]] = []
    for col in columns:
        if col not in working.columns:
            continue
        subset = working[[col, "_left"]].dropna(subset=[col])
        stayed = pd.to_numeric(subset.loc[~subset["_left"], col], errors="coerce").dropna()
        left = pd.to_numeric(subset.loc[subset["_left"], col], errors="coerce").dropna()

        stayed_med = round(float(stayed.median()), 2) if len(stayed) else np.nan
        left_med = round(float(left.median()), 2) if len(left) else np.nan
        med_diff = (
            round(left_med - stayed_med, 2)
            if pd.notna(left_med) and pd.notna(stayed_med)
            else np.nan
        )

        records.append(
            {
                "variable": col,
                "stayed_n": int(len(stayed)),
                "stayed_mean": round(float(stayed.mean()), 2) if len(stayed) else np.nan,
                "stayed_median": stayed_med,
                "stayed_iqr": round(float(stayed.quantile(0.75) - stayed.quantile(0.25)), 2)
                if len(stayed)
                else np.nan,
                "left_n": int(len(left)),
                "left_mean": round(float(left.mean()), 2) if len(left) else np.nan,
                "left_median": left_med,
                "left_iqr": round(float(left.quantile(0.75) - left.quantile(0.25)), 2)
                if len(left)
                else np.nan,
                "median_diff_left_minus_stayed": med_diff,
            }
        )

    return pd.DataFrame(records)


def stratified_income_by_job_level(df: pd.DataFrame) -> pd.DataFrame:
    """Compare MonthlyIncome between Stayed and Left groups within each job_level."""
    working = df.copy()
    working["_left"] = _extract_attrition_flag(working)
    working = working.dropna(subset=["job_level", "monthly_income"])

    records: list[dict[str, object]] = []
    for level in sorted(working["job_level"].unique()):
        lvl_df = working[working["job_level"] == level]
        stayed = lvl_df.loc[~lvl_df["_left"], "monthly_income"]
        left = lvl_df.loc[lvl_df["_left"], "monthly_income"]

        stayed_med = round(float(stayed.median()), 2) if len(stayed) else np.nan
        left_med = round(float(left.median()), 2) if len(left) else np.nan
        diff = (
            round(left_med - stayed_med, 2)
            if pd.notna(left_med) and pd.notna(stayed_med)
            else np.nan
        )

        records.append(
            {
                "job_level": int(level),
                "stayed_n": int(len(stayed)),
                "left_n": int(len(left)),
                "stayed_mean": round(float(stayed.mean()), 2) if len(stayed) else np.nan,
                "left_mean": round(float(left.mean()), 2) if len(left) else np.nan,
                "stayed_median": stayed_med,
                "left_median": left_med,
                "median_diff_left_minus_stayed": diff,
            }
        )

    return pd.DataFrame(records)


def correlation_matrix(
    df: pd.DataFrame,
    columns: Sequence[str],
    method: str = "spearman",
) -> pd.DataFrame:
    """Compute Spearman or Pearson correlation matrix across selected numeric columns."""
    valid_cols = [col for col in columns if col in df.columns]
    if not valid_cols:
        return pd.DataFrame()
    return df[valid_cols].corr(method=method).round(3)

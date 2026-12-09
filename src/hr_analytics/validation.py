"""Data quality and schema validation rules for raw HR datasets."""

from collections.abc import Sequence

import numpy as np
import pandas as pd
import pandas.api.types as ptypes

REQUIRED_COLUMNS: tuple[str, ...] = (
    "Age",
    "Attrition",
    "BusinessTravel",
    "DailyRate",
    "Department",
    "DistanceFromHome",
    "Education",
    "EducationField",
    "EmployeeCount",
    "EmployeeNumber",
    "EnvironmentSatisfaction",
    "Gender",
    "HourlyRate",
    "JobInvolvement",
    "JobLevel",
    "JobRole",
    "JobSatisfaction",
    "MaritalStatus",
    "MonthlyIncome",
    "MonthlyRate",
    "NumCompaniesWorked",
    "Over18",
    "OverTime",
    "PercentSalaryHike",
    "PerformanceRating",
    "RelationshipSatisfaction",
    "StandardHours",
    "StockOptionLevel",
    "TotalWorkingYears",
    "TrainingTimesLastYear",
    "WorkLifeBalance",
    "YearsAtCompany",
    "YearsInCurrentRole",
    "YearsSinceLastPromotion",
    "YearsWithCurrManager",
)

NUMERIC_RANGE_RULES: dict[str, tuple[float | None, float | None]] = {
    "Age": (18, 100),
    "DailyRate": (1, None),
    "DistanceFromHome": (0, None),
    "Education": (1, 5),
    "EmployeeCount": (1, None),
    "EmployeeNumber": (1, None),
    "EnvironmentSatisfaction": (1, 4),
    "HourlyRate": (1, None),
    "JobInvolvement": (1, 4),
    "JobLevel": (1, 5),
    "JobSatisfaction": (1, 4),
    "MonthlyIncome": (1, None),
    "MonthlyRate": (1, None),
    "NumCompaniesWorked": (0, None),
    "PercentSalaryHike": (0, 100),
    "PerformanceRating": (1, 4),
    "RelationshipSatisfaction": (1, 4),
    "StandardHours": (1, 168),
    "StockOptionLevel": (0, 3),
    "TotalWorkingYears": (0, 80),
    "TrainingTimesLastYear": (0, 50),
    "WorkLifeBalance": (1, 4),
    "YearsAtCompany": (0, 80),
    "YearsInCurrentRole": (0, 80),
    "YearsSinceLastPromotion": (0, 80),
    "YearsWithCurrManager": (0, 80),
}

ALLOWED_CATEGORIES: dict[str, set[str]] = {
    "Attrition": {"Yes", "No"},
    "OverTime": {"Yes", "No"},
}


def validate_not_empty(df: pd.DataFrame) -> None:
    """Ensure the DataFrame contains at least one row."""
    if df.empty:
        raise ValueError("Dataset is empty; expected at least one employee record.")


def validate_required_columns(
    df: pd.DataFrame,
    required_columns: Sequence[str] = REQUIRED_COLUMNS,
) -> None:
    """Verify all expected columns exist in the DataFrame."""
    missing = [col for col in required_columns if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")


def validate_no_missing_values(df: pd.DataFrame) -> None:
    """Verify no missing (NaN/null) values exist anywhere in the DataFrame."""
    null_counts = df.isna().sum()
    cols_with_nulls = {col: int(cnt) for col, cnt in null_counts.items() if cnt > 0}
    if cols_with_nulls:
        raise ValueError(f"Missing values detected: {cols_with_nulls}")


def validate_unique_employee_ids(
    df: pd.DataFrame,
    id_col: str = "EmployeeNumber",
) -> None:
    """Verify employee identifiers are finite, positive, non-null integers with no duplicates."""
    if id_col not in df.columns:
        raise ValueError(f"Identifier column '{id_col}' not found.")

    raw_ids = df[id_col]
    if ptypes.is_bool_dtype(raw_ids) or not ptypes.is_numeric_dtype(raw_ids):
        raise ValueError(
            f"Column '{id_col}' must have a numeric dtype (got '{raw_ids.dtype}')."
        )

    if raw_ids.isna().any():
        raise ValueError(f"Column '{id_col}' contains missing values.")

    if not np.isfinite(raw_ids).all():
        raise ValueError(f"Column '{id_col}' contains non-finite values (inf/-inf).")

    if not (raw_ids % 1 == 0).all() or (raw_ids <= 0).any():
        raise ValueError(f"Column '{id_col}' must contain strictly positive integers.")

    duplicated = raw_ids[raw_ids.duplicated(keep=False)]
    if not duplicated.empty:
        dup_values = sorted({int(val) for val in duplicated.tolist()})
        raise ValueError(f"Duplicate employee identifiers found in '{id_col}': {dup_values}")


def validate_numeric_ranges(
    df: pd.DataFrame,
    range_rules: dict[str, tuple[float | None, float | None]] = NUMERIC_RANGE_RULES,
) -> None:
    """Verify numeric columns have numeric dtypes, finite values, and valid bounds."""
    violations: list[str] = []

    for col, (min_val, max_val) in range_rules.items():
        if col not in df.columns:
            continue

        series = df[col]
        if ptypes.is_bool_dtype(series) or not ptypes.is_numeric_dtype(series):
            violations.append(
                f"{col}: expected numeric dtype, got '{series.dtype}'"
            )
            continue

        non_finite_mask = series.notna() & ~np.isfinite(series)
        if non_finite_mask.any():
            non_finite_count = int(non_finite_mask.sum())
            violations.append(f"{col}: {non_finite_count} non-finite value(s) (inf/-inf)")
            continue

        finite_series = series.dropna()
        if finite_series.empty:
            continue

        if min_val is not None and (finite_series < min_val).any():
            observed_min = finite_series.min()
            violations.append(f"{col}: min {observed_min} is below allowed {min_val}")

        if max_val is not None and (finite_series > max_val).any():
            observed_max = finite_series.max()
            violations.append(f"{col}: max {observed_max} exceeds allowed {max_val}")

    if violations:
        raise ValueError("Numeric validation failed: " + "; ".join(violations))


def validate_categorical_values(
    df: pd.DataFrame,
    allowed_categories: dict[str, set[str]] = ALLOWED_CATEGORIES,
) -> None:
    """Verify controlled categorical columns only contain expected labels."""
    violations: list[str] = []

    for col, allowed in allowed_categories.items():
        if col not in df.columns:
            continue
        observed = {str(val).strip() for val in df[col].dropna().unique()}
        unexpected = sorted(observed - allowed)
        if unexpected:
            violations.append(f"{col}: unexpected value(s) {unexpected}")

    if violations:
        raise ValueError("Categorical validation failed: " + "; ".join(violations))


def find_constant_columns(df: pd.DataFrame) -> dict[str, object]:
    """Identify columns with <= 1 unique value (zero analytical variance)."""
    constants: dict[str, object] = {}
    for col in df.columns:
        if df[col].nunique(dropna=False) <= 1:
            unique_vals = df[col].unique().tolist()
            val = unique_vals[0] if unique_vals else None
            if hasattr(val, "item"):
                val = val.item()
            constants[col] = val
    return constants


def inspect_raw_dataset(df: pd.DataFrame) -> dict[str, object]:
    """Collect structural and quality diagnostics without mutating the DataFrame."""
    null_counts = df.isna().sum()
    missing_by_column = {col: int(cnt) for col, cnt in null_counts.items() if cnt > 0}
    dup_ids = 0
    if "EmployeeNumber" in df.columns:
        dup_ids = int(df["EmployeeNumber"].duplicated().sum())

    return {
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
        "missing_values_total": int(null_counts.sum()),
        "missing_by_column": missing_by_column,
        "exact_duplicate_rows": int(df.duplicated().sum()),
        "duplicate_employee_ids": dup_ids,
        "constant_columns": find_constant_columns(df),
    }


def validate_raw_dataset(df: pd.DataFrame) -> dict[str, object]:
    """Run all schema and data quality checks on the raw HR DataFrame."""
    validate_not_empty(df)
    validate_required_columns(df)
    validate_no_missing_values(df)
    validate_unique_employee_ids(df)
    validate_numeric_ranges(df)
    validate_categorical_values(df)
    return inspect_raw_dataset(df)

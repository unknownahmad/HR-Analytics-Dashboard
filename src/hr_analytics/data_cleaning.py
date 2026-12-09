"""Reproducible data cleaning and standardization pipeline for the HR dataset."""

import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from hr_analytics.data_loader import (
    get_processed_data_path,
    get_raw_data_path,
    load_raw_data,
    save_cleaned_data,
)
from hr_analytics.validation import validate_raw_dataset

# Verified zero-variance columns in the IBM HR dataset; only these are dropped when constant.
KNOWN_CONSTANT_COLUMNS: tuple[str, ...] = ("EmployeeCount", "Over18", "StandardHours")

# Bin boundaries use right=True and include_lowest=True so the first interval includes its
# lower bound and every subsequent interval is (lower, upper]:
# Age groups: [18, 25], (25, 35], (35, 45], (45, 55], (55, inf)
AGE_BINS = [18, 25, 35, 45, 55, np.inf]
AGE_LABELS = ["18-25", "26-35", "36-45", "46-55", "56+"]

# Tenure bands (years_at_company): [0, 1], (1, 4], (4, 9], (9, inf)
TENURE_BINS = [0, 1, 4, 9, np.inf]
TENURE_LABELS = ["0-1 yrs", "2-4 yrs", "5-9 yrs", "10+ yrs"]


@dataclass(frozen=True)
class CleaningSummary:
    """Structured summary of the data cleaning run."""

    rows_before: int
    columns_before: int
    rows_after: int
    columns_after: int
    missing_values_total: int
    exact_duplicate_rows: int
    duplicate_employee_ids: int
    dropped_constant_columns: dict[str, object]
    retained_constant_columns: dict[str, object]
    columns_standardized_to_snake_case: int
    categorical_normalizations: list[str]
    derived_columns: list[str]
    sorted_by: str
    notes: list[str]


def to_snake_case(name: str) -> str:
    """Convert PascalCase/camelCase column names into clean snake_case."""
    step1 = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name.strip())
    step2 = re.sub(r"([A-Za-z])([0-9])", r"\1_\2", step1)
    return re.sub(r"[^a-zA-Z0-9]+", "_", step2).strip("_").lower()


def clean_hr_data(df: pd.DataFrame) -> tuple[pd.DataFrame, CleaningSummary]:
    """Validate, standardize, and enrich raw HR data without silently dropping rows."""
    inspection = validate_raw_dataset(df)
    cleaned = df.copy()

    # Drop only known zero-variance columns (after verifying they are constant);
    # keep any other constant columns intact (important for small subsets/fixtures) and log them.
    detected_constants = dict(inspection["constant_columns"])
    dropped_constant_columns = {
        col: val for col, val in detected_constants.items() if col in KNOWN_CONSTANT_COLUMNS
    }
    retained_constant_columns = {
        col: val for col, val in detected_constants.items() if col not in KNOWN_CONSTANT_COLUMNS
    }
    if dropped_constant_columns:
        cleaned = cleaned.drop(columns=list(dropped_constant_columns.keys()))

    # Standardize all remaining column names to snake_case.
    original_columns = list(cleaned.columns)
    standardized_columns = [to_snake_case(col) for col in original_columns]
    cleaned.columns = standardized_columns
    renamed_count = sum(orig != std for orig, std in zip(original_columns, standardized_columns))

    # Strip leading/trailing whitespace across all string columns.
    object_cols = cleaned.select_dtypes(include=["object", "string"]).columns
    for col in object_cols:
        cleaned[col] = cleaned[col].astype(str).str.strip()

    categorical_normalizations = ["Trimmed whitespace across all text columns"]
    if "business_travel" in cleaned.columns:
        cleaned["business_travel"] = cleaned["business_travel"].str.replace("_", " ", regex=False)
        categorical_normalizations.append(
            "Replaced underscores with spaces in business_travel (e.g., Travel_Rarely -> Travel Rarely)"
        )

    # Derive explicit analytical helper columns while retaining original fields.
    cleaned["attrition_flag"] = cleaned["attrition"] == "Yes"
    cleaned["over_time_flag"] = cleaned["over_time"] == "Yes"
    cleaned["age_group"] = pd.cut(
        cleaned["age"],
        bins=AGE_BINS,
        labels=AGE_LABELS,
        right=True,
        include_lowest=True,
    ).astype(str)
    cleaned["tenure_band"] = pd.cut(
        cleaned["years_at_company"],
        bins=TENURE_BINS,
        labels=TENURE_LABELS,
        right=True,
        include_lowest=True,
    ).astype(str)

    derived_columns = [
        "attrition_flag",
        "over_time_flag",
        "age_group",
        "tenure_band",
    ]

    # Sort deterministically so repeated runs always emit byte-identical output.
    cleaned = cleaned.sort_values("employee_number", ascending=True).reset_index(drop=True)
    sorted_by = "employee_number (ascending)"

    attrition_yes = int(cleaned["attrition_flag"].sum())
    total_rows = len(cleaned)
    attrition_pct = (attrition_yes / total_rows) * 100.0 if total_rows else 0.0
    perf_values = sorted(cleaned["performance_rating"].unique().tolist())

    notes = [
        f"Snapshot attrition count: {attrition_yes}/{total_rows} ({attrition_pct:.2f}% snapshot proportion, not annual turnover).",
        f"Observed performance_rating values: {perf_values} (all records fall in levels {perf_values}).",
        "Compensation fields have no currency code in the source dataset; values are preserved in raw numeric units.",
        "Rate columns (hourly_rate, daily_rate, monthly_rate) do not reconcile mathematically with monthly_income and are preserved as-is for transparency.",
    ]

    summary = CleaningSummary(
        rows_before=int(inspection["rows"]),
        columns_before=int(inspection["columns"]),
        rows_after=int(cleaned.shape[0]),
        columns_after=int(cleaned.shape[1]),
        missing_values_total=int(inspection["missing_values_total"]),
        exact_duplicate_rows=int(inspection["exact_duplicate_rows"]),
        duplicate_employee_ids=int(inspection["duplicate_employee_ids"]),
        dropped_constant_columns=dropped_constant_columns,
        retained_constant_columns=retained_constant_columns,
        columns_standardized_to_snake_case=renamed_count,
        categorical_normalizations=categorical_normalizations,
        derived_columns=derived_columns,
        sorted_by=sorted_by,
        notes=notes,
    )

    return cleaned, summary


def format_cleaning_summary(
    summary: CleaningSummary,
    input_path: Path | None = None,
    output_path: Path | None = None,
) -> str:
    """Format a readable plain-text report of the cleaning run."""
    lines = ["=== HR Data Cleaning Summary ==="]
    if input_path is not None:
        lines.append(f"Input file:  {input_path}")
    if output_path is not None:
        lines.append(f"Output file: {output_path}")

    lines.extend(
        [
            f"Shape before cleaning: {summary.rows_before} rows x {summary.columns_before} columns",
            f"Shape after cleaning:  {summary.rows_after} rows x {summary.columns_after} columns",
            f"Missing values found:  {summary.missing_values_total}",
            f"Exact duplicate rows:  {summary.exact_duplicate_rows}",
            f"Duplicate employee IDs: {summary.duplicate_employee_ids}",
            f"Dropped known constant columns ({len(summary.dropped_constant_columns)}): "
            + (
                ", ".join(f"{k}={v!r}" for k, v in summary.dropped_constant_columns.items())
                if summary.dropped_constant_columns
                else "none"
            ),
            f"Retained other constant columns ({len(summary.retained_constant_columns)}): "
            + (
                ", ".join(f"{k}={v!r}" for k, v in summary.retained_constant_columns.items())
                if summary.retained_constant_columns
                else "none"
            ),
            f"Column standardization: renamed {summary.columns_standardized_to_snake_case} columns to snake_case",
            f"Deterministic row order: sorted by {summary.sorted_by}",
            "Categorical normalizations:",
            *[f"  - {item}" for item in summary.categorical_normalizations],
            f"Derived columns added ({len(summary.derived_columns)}): "
            + ", ".join(summary.derived_columns),
            "Analytical notes:",
            *[f"  - {note}" for note in summary.notes],
        ]
    )
    return "\n".join(lines)


def run_cleaning_pipeline(
    input_path: Path | str | None = None,
    output_path: Path | str | None = None,
) -> tuple[pd.DataFrame, CleaningSummary, Path]:
    """Execute the full load -> validate -> clean -> save pipeline."""
    resolved_in = Path(input_path) if input_path is not None else get_raw_data_path()
    resolved_out = Path(output_path) if output_path is not None else get_processed_data_path()

    raw_df = load_raw_data(resolved_in)
    cleaned_df, summary = clean_hr_data(raw_df)
    saved_path = save_cleaned_data(cleaned_df, resolved_out)
    return cleaned_df, summary, saved_path


def main() -> None:
    """CLI entry point for running the HR cleaning pipeline."""
    resolved_in = get_raw_data_path()
    _, summary, saved_path = run_cleaning_pipeline(input_path=resolved_in)
    print(format_cleaning_summary(summary, input_path=resolved_in, output_path=saved_path))


if __name__ == "__main__":
    main()

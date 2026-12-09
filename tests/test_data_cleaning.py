"""Tests for the HR data cleaning pipeline, boundaries, preservation, and reproducibility."""

import hashlib
from pathlib import Path

import pandas as pd
import pytest

from hr_analytics.data_cleaning import (
    KNOWN_CONSTANT_COLUMNS,
    clean_hr_data,
    format_cleaning_summary,
    run_cleaning_pipeline,
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_clean_hr_data_valid_output_and_preserves_records(synthetic_df: pd.DataFrame) -> None:
    """Cleaning drops only known constants, standardizes schema, and keeps every record."""
    original_snapshot = synthetic_df.copy(deep=True)
    cleaned, summary = clean_hr_data(synthetic_df)

    # Input DataFrame must not be mutated in place.
    pd.testing.assert_frame_equal(synthetic_df, original_snapshot)

    # All 6 synthetic employees preserved and sorted deterministically.
    assert cleaned.shape == (6, 36)
    assert summary.rows_before == 6
    assert summary.rows_after == 6
    assert cleaned["employee_number"].tolist() == [9001, 9002, 9003, 9004, 9005, 9006]

    # Known constant columns dropped; original analytical columns kept alongside derived ones.
    for dropped in ("employee_count", "over_18", "standard_hours"):
        assert dropped not in cleaned.columns
    for preserved in ("attrition", "over_time", "age", "years_at_company", "monthly_income"):
        assert preserved in cleaned.columns
    for derived in ("attrition_flag", "over_time_flag", "age_group", "tenure_band"):
        assert derived in cleaned.columns

    # All column names are lowercase snake_case.
    assert all(col == col.lower() and " " not in col for col in cleaned.columns)

    # Business travel underscores replaced cleanly.
    assert set(cleaned["business_travel"]) == {"Travel Rarely", "Travel Frequently", "Non-Travel"}

    # Boolean flags match original Attrition / OverTime labels.
    assert cleaned["attrition_flag"].tolist() == (cleaned["attrition"] == "Yes").tolist()
    assert cleaned["over_time_flag"].tolist() == (cleaned["over_time"] == "Yes").tolist()


def test_clean_hr_data_trims_whitespace_in_text_columns(make_row) -> None:
    """Leading and trailing whitespace in string columns is trimmed."""
    df = pd.DataFrame(
        [
            make_row(EmployeeNumber=101, Department="  Sales  ", JobRole=" Manager "),
            make_row(EmployeeNumber=102, Attrition="Yes", OverTime="Yes"),
        ]
    )

    cleaned, _ = clean_hr_data(df)

    row_101 = cleaned.loc[cleaned["employee_number"] == 101].iloc[0]
    assert row_101["department"] == "Sales"
    assert row_101["job_role"] == "Manager"


def test_clean_hr_data_preserves_constant_analytical_columns_in_small_dataset(
    make_row,
) -> None:
    """Small datasets with uniform analytical columns keep all analytical columns intact."""
    df = pd.DataFrame(
        [
            make_row(EmployeeNumber=101),
            make_row(EmployeeNumber=102),
        ]
    )

    cleaned, summary = clean_hr_data(df)

    assert cleaned.shape == (2, 36)
    assert set(summary.dropped_constant_columns) == set(KNOWN_CONSTANT_COLUMNS)
    assert "Department" in summary.retained_constant_columns
    assert "Attrition" in summary.retained_constant_columns
    for col in ("department", "attrition", "over_time", "performance_rating", "job_role"):
        assert col in cleaned.columns


def test_clean_hr_data_keeps_known_constant_column_if_it_varies(make_row) -> None:
    """A column in KNOWN_CONSTANT_COLUMNS is only dropped when genuinely constant."""
    df = pd.DataFrame(
        [
            make_row(EmployeeNumber=101, StandardHours=80),
            make_row(EmployeeNumber=102, StandardHours=40),
        ]
    )

    cleaned, summary = clean_hr_data(df)

    assert "StandardHours" not in summary.dropped_constant_columns
    assert "standard_hours" in cleaned.columns
    assert cleaned.shape == (2, 37)


@pytest.mark.parametrize(
    ("age", "expected_group"),
    [
        (18, "18-25"),
        (25, "18-25"),
        (26, "26-35"),
        (35, "26-35"),
        (36, "36-45"),
        (45, "36-45"),
        (46, "46-55"),
        (55, "46-55"),
        (56, "56+"),
        (100, "56+"),
    ],
)
def test_age_group_boundaries(make_row, age: int, expected_group: str) -> None:
    """Age bin boundaries classify boundary ages accurately."""
    df = pd.DataFrame(
        [
            make_row(EmployeeNumber=101, Age=age),
            make_row(EmployeeNumber=102, Age=30),
        ]
    )

    cleaned, _ = clean_hr_data(df)
    got = cleaned.loc[cleaned["employee_number"] == 101, "age_group"].iloc[0]

    assert got == expected_group


@pytest.mark.parametrize(
    ("years", "expected_band"),
    [
        (0, "0-1 yrs"),
        (1, "0-1 yrs"),
        (2, "2-4 yrs"),
        (4, "2-4 yrs"),
        (5, "5-9 yrs"),
        (9, "5-9 yrs"),
        (10, "10+ yrs"),
        (40, "10+ yrs"),
    ],
)
def test_tenure_band_boundaries(make_row, years: int, expected_band: str) -> None:
    """Tenure bin boundaries classify years_at_company accurately."""
    df = pd.DataFrame(
        [
            make_row(EmployeeNumber=101, YearsAtCompany=years),
            make_row(EmployeeNumber=102, YearsAtCompany=3),
        ]
    )

    cleaned, _ = clean_hr_data(df)
    got = cleaned.loc[cleaned["employee_number"] == 101, "tenure_band"].iloc[0]

    assert got == expected_band


def test_format_cleaning_summary_reports_all_transformations(synthetic_df: pd.DataFrame) -> None:
    """Summary text includes shape changes, constants, renaming, sorting, and notes."""
    _, summary = clean_hr_data(synthetic_df)
    text = format_cleaning_summary(summary)

    assert "Shape before cleaning: 6 rows x 35 columns" in text
    assert "Shape after cleaning:  6 rows x 36 columns" in text
    assert "Dropped known constant columns (3)" in text
    assert "Retained other constant columns" in text
    assert "snake_case" in text
    assert "sorted by employee_number (ascending)" in text
    assert "attrition_flag" in text
    assert "snapshot proportion" in text


def test_run_cleaning_pipeline_reproducible_and_idempotent(
    synthetic_csv_path: Path,
    tmp_path: Path,
) -> None:
    """Repeated pipeline runs on the same input produce byte-identical output CSVs."""
    output_csv = tmp_path / "processed" / "clean_hr.csv"

    df_first, _, saved_first = run_cleaning_pipeline(synthetic_csv_path, output_csv)
    hash_first = _sha256(saved_first)

    df_second, _, saved_second = run_cleaning_pipeline(synthetic_csv_path, output_csv)
    hash_second = _sha256(saved_second)

    assert saved_first == saved_second == output_csv
    assert hash_first == hash_second
    pd.testing.assert_frame_equal(df_first, df_second)

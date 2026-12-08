"""Tests for HR schema, identifier, missingness, range, and category validation."""

import numpy as np
import pandas as pd
import pytest

from hr_analytics.validation import validate_raw_dataset


def test_validate_raw_dataset_passes_on_valid_data(synthetic_df: pd.DataFrame) -> None:
    """Valid synthetic data passes validation and returns accurate diagnostics."""
    report = validate_raw_dataset(synthetic_df)

    assert report["rows"] == 6
    assert report["columns"] == 35
    assert report["missing_values_total"] == 0
    assert report["exact_duplicate_rows"] == 0
    assert report["duplicate_employee_ids"] == 0
    assert report["constant_columns"] == {
        "EmployeeCount": 1,
        "Over18": "Y",
        "StandardHours": 80,
    }


def test_validate_empty_dataframe_raises(synthetic_df: pd.DataFrame) -> None:
    """Empty DataFrame raises ValueError."""
    empty_df = synthetic_df.iloc[0:0]

    with pytest.raises(ValueError, match="empty"):
        validate_raw_dataset(empty_df)


def test_validate_missing_required_columns_raises(synthetic_df: pd.DataFrame) -> None:
    """Missing required column raises ValueError."""
    reduced_df = synthetic_df.drop(columns=["JobRole"])

    with pytest.raises(ValueError, match="Missing required columns"):
        validate_raw_dataset(reduced_df)


def test_validate_missing_values_raises(synthetic_df: pd.DataFrame) -> None:
    """Missing values in numeric or text columns raise ValueError."""
    df_with_nulls = synthetic_df.copy()
    df_with_nulls.loc[0, "MonthlyIncome"] = np.nan
    df_with_nulls.loc[1, "Department"] = None

    with pytest.raises(ValueError, match="Missing values detected") as exc_info:
        validate_raw_dataset(df_with_nulls)

    assert "MonthlyIncome" in str(exc_info.value)
    assert "Department" in str(exc_info.value)


def test_validate_duplicate_employee_ids_raises(make_row) -> None:
    """Duplicate EmployeeNumber values raise ValueError listing duplicate ID."""
    df = pd.DataFrame(
        [
            make_row(EmployeeNumber=101),
            make_row(EmployeeNumber=101, Age=40),
        ]
    )

    with pytest.raises(ValueError, match="Duplicate employee identifiers") as exc_info:
        validate_raw_dataset(df)

    assert "101" in str(exc_info.value)


@pytest.mark.parametrize(
    "bad_id",
    [0, -5, 12.5, "abc", True, np.inf, -np.inf],
)
def test_validate_invalid_employee_ids_raises(make_row, bad_id: object) -> None:
    """Non-positive, fractional, boolean, non-numeric, or infinite IDs raise ValueError."""
    df = pd.DataFrame(
        [
            make_row(EmployeeNumber=101),
            make_row(EmployeeNumber=bad_id),
        ]
    )

    with pytest.raises(ValueError, match="EmployeeNumber"):
        validate_raw_dataset(df)


@pytest.mark.parametrize("col_name", ["MonthlyIncome", "Age"])
@pytest.mark.parametrize("inf_value", [np.inf, -np.inf])
def test_validate_infinity_in_numeric_columns_raises(
    make_row,
    col_name: str,
    inf_value: float,
) -> None:
    """Positive and negative infinity are rejected in both bounded and unbounded numeric columns."""
    df = pd.DataFrame(
        [
            make_row(EmployeeNumber=101),
            make_row(EmployeeNumber=102, **{col_name: inf_value}),
        ]
    )

    with pytest.raises(ValueError, match="non-finite") as exc_info:
        validate_raw_dataset(df)

    assert col_name in str(exc_info.value)


def test_validate_non_numeric_string_in_numeric_column_raises(make_row) -> None:
    """Invalid string in a numeric field fails dtype validation instead of silent coercion."""
    df = pd.DataFrame(
        [
            make_row(EmployeeNumber=101),
            make_row(EmployeeNumber=102, MonthlyIncome="not_a_number"),
        ]
    )

    with pytest.raises(ValueError, match="expected numeric dtype") as exc_info:
        validate_raw_dataset(df)

    assert "MonthlyIncome" in str(exc_info.value)


def test_validate_boolean_in_numeric_column_raises(make_row) -> None:
    """Boolean values in numeric columns are rejected explicitly."""
    df = pd.DataFrame(
        [
            make_row(EmployeeNumber=101, Age=True),
            make_row(EmployeeNumber=102, Age=False),
        ]
    )

    with pytest.raises(ValueError, match="expected numeric dtype") as exc_info:
        validate_raw_dataset(df)

    assert "Age" in str(exc_info.value)


@pytest.mark.parametrize(
    ("column", "bad_value"),
    [
        ("Age", 17),
        ("Age", 101),
        ("MonthlyIncome", 0),
        ("DailyRate", 0),
        ("JobSatisfaction", 5),
        ("StockOptionLevel", 4),
        ("YearsAtCompany", -1),
        ("PercentSalaryHike", 150),
    ],
)
def test_validate_numeric_range_violations_raises(
    make_row, column: str, bad_value: int
) -> None:
    """Out-of-range numeric values raise ValueError naming the offending column."""
    df = pd.DataFrame(
        [
            make_row(EmployeeNumber=101),
            make_row(EmployeeNumber=102, **{column: bad_value}),
        ]
    )

    with pytest.raises(ValueError, match="Numeric validation failed") as exc_info:
        validate_raw_dataset(df)

    assert column in str(exc_info.value)


@pytest.mark.parametrize(
    ("column", "bad_value"),
    [
        ("Attrition", "Maybe"),
        ("OverTime", "Sometimes"),
    ],
)
def test_validate_unexpected_categories_raises(
    make_row, column: str, bad_value: str
) -> None:
    """Unexpected categorical values raise ValueError."""
    df = pd.DataFrame(
        [
            make_row(EmployeeNumber=101),
            make_row(EmployeeNumber=102, **{column: bad_value}),
        ]
    )

    with pytest.raises(ValueError, match="Categorical validation failed") as exc_info:
        validate_raw_dataset(df)

    assert column in str(exc_info.value)

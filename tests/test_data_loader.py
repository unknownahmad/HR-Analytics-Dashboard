"""Tests for raw CSV loading and cleaned CSV persistence."""

from pathlib import Path

import pandas as pd
import pytest

from hr_analytics.data_loader import load_raw_data, save_cleaned_data
from hr_analytics.validation import REQUIRED_COLUMNS


def test_load_raw_data_success(synthetic_csv_path: Path) -> None:
    """Valid CSV loads with expected dimensions and all required columns."""
    df = load_raw_data(synthetic_csv_path)

    assert df.shape == (6, 35)
    assert tuple(df.columns) == REQUIRED_COLUMNS


def test_load_raw_data_strips_utf8_bom(synthetic_df: pd.DataFrame, tmp_path: Path) -> None:
    """UTF-8 BOM prefix on the first header is stripped cleanly."""
    bom_csv = tmp_path / "bom_sample.csv"
    synthetic_df.to_csv(bom_csv, index=False, encoding="utf-8-sig")

    loaded = load_raw_data(bom_csv)

    assert loaded.columns[0] == "Age"
    assert not loaded.columns[0].startswith("\ufeff")


def test_load_raw_data_missing_file_raises(tmp_path: Path) -> None:
    """Missing input CSV raises a clear FileNotFoundError."""
    missing_path = tmp_path / "does_not_exist.csv"

    with pytest.raises(FileNotFoundError, match=r"data/README\.md"):
        load_raw_data(missing_path)


def test_load_raw_data_missing_required_columns_raises(
    synthetic_df: pd.DataFrame,
    tmp_path: Path,
) -> None:
    """CSV missing required columns raises ValueError naming missing fields."""
    incomplete_csv = tmp_path / "incomplete.csv"
    synthetic_df.drop(columns=["MonthlyIncome", "Department"]).to_csv(incomplete_csv, index=False)

    with pytest.raises(ValueError, match="MonthlyIncome") as exc_info:
        load_raw_data(incomplete_csv)

    assert "Department" in str(exc_info.value)


def test_save_cleaned_data_creates_parent_and_writes_csv(
    synthetic_df: pd.DataFrame,
    tmp_path: Path,
) -> None:
    """save_cleaned_data creates missing parent directories and persists valid CSV."""
    output_path = tmp_path / "nested" / "processed" / "clean.csv"

    saved_path = save_cleaned_data(synthetic_df, output_path)
    reloaded = pd.read_csv(saved_path)

    assert saved_path == output_path
    assert output_path.exists()
    assert reloaded.shape == synthetic_df.shape

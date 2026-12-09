"""Data loading and persistence utilities for raw and processed HR datasets."""

import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv

from hr_analytics import DATA_PROCESSED_DIR, DATA_RAW_DIR, PROJECT_ROOT
from hr_analytics.validation import validate_required_columns

DEFAULT_RAW_FILENAME = "WA_Fn-UseC_-HR-Employee-Attrition.csv"
DEFAULT_CLEAN_FILENAME = "hr_employees_clean.csv"


def _resolve_configured_dir(env_var: str, default_dir: Path) -> Path:
    """Resolve directory from environment variable (if set) relative to project root."""
    load_dotenv(PROJECT_ROOT / ".env")
    override = os.getenv(env_var)
    if not override:
        return default_dir
    candidate = Path(override)
    return candidate if candidate.is_absolute() else PROJECT_ROOT / candidate


def get_raw_data_path(filename: str = DEFAULT_RAW_FILENAME) -> Path:
    """Return the path to the raw HR CSV inside data/raw/."""
    return _resolve_configured_dir("DATA_RAW_DIR", DATA_RAW_DIR) / filename


def get_processed_data_path(filename: str = DEFAULT_CLEAN_FILENAME) -> Path:
    """Return the path to the cleaned HR CSV inside data/processed/."""
    return _resolve_configured_dir("DATA_PROCESSED_DIR", DATA_PROCESSED_DIR) / filename


def load_raw_data(
    path: Path | str | None = None,
    validate_columns: bool = True,
) -> pd.DataFrame:
    """Load the raw IBM HR CSV from disk and verify required columns exist."""
    csv_path = Path(path) if path is not None else get_raw_data_path()

    if not csv_path.exists():
        raise FileNotFoundError(
            f"Raw dataset not found at '{csv_path}'. "
            "See data/README.md for instructions on downloading "
            "WA_Fn-UseC_-HR-Employee-Attrition.csv into data/raw/."
        )

    # utf-8-sig strips the UTF-8 BOM present in the original Kaggle CSV.
    df = pd.read_csv(csv_path, encoding="utf-8-sig")

    if validate_columns:
        validate_required_columns(df)

    return df


def save_cleaned_data(
    df: pd.DataFrame,
    path: Path | str | None = None,
) -> Path:
    """Write the cleaned DataFrame deterministically to CSV and return the output path."""
    output_path = Path(path) if path is not None else get_processed_data_path()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False, encoding="utf-8")
    return output_path

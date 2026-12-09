"""Shared pytest fixtures and synthetic row helpers for HR analytics tests."""

from pathlib import Path

import pandas as pd
import pytest

SYNTHETIC_CSV_PATH = Path(__file__).resolve().parent / "fixtures" / "synthetic_hr_sample.csv"


def make_synthetic_row(**overrides: object) -> dict[str, object]:
    """Return a valid synthetic 35-column employee record with optional overrides."""
    row: dict[str, object] = {
        "Age": 30,
        "Attrition": "No",
        "BusinessTravel": "Travel_Rarely",
        "DailyRate": 800,
        "Department": "Research & Development",
        "DistanceFromHome": 6,
        "Education": 3,
        "EducationField": "Life Sciences",
        "EmployeeCount": 1,
        "EmployeeNumber": 5001,
        "EnvironmentSatisfaction": 3,
        "Gender": "Female",
        "HourlyRate": 65,
        "JobInvolvement": 3,
        "JobLevel": 2,
        "JobRole": "Research Scientist",
        "JobSatisfaction": 3,
        "MaritalStatus": "Single",
        "MonthlyIncome": 5500,
        "MonthlyRate": 14000,
        "NumCompaniesWorked": 1,
        "Over18": "Y",
        "OverTime": "No",
        "PercentSalaryHike": 13,
        "PerformanceRating": 3,
        "RelationshipSatisfaction": 3,
        "StandardHours": 80,
        "StockOptionLevel": 1,
        "TotalWorkingYears": 6,
        "TrainingTimesLastYear": 2,
        "WorkLifeBalance": 3,
        "YearsAtCompany": 3,
        "YearsInCurrentRole": 2,
        "YearsSinceLastPromotion": 1,
        "YearsWithCurrManager": 2,
    }
    row.update(overrides)
    return row


@pytest.fixture
def synthetic_csv_path() -> Path:
    """Path to the committed 6-row synthetic HR fixture CSV."""
    return SYNTHETIC_CSV_PATH


@pytest.fixture
def synthetic_df() -> pd.DataFrame:
    """Fresh DataFrame copy loaded from the synthetic HR fixture CSV."""
    return pd.read_csv(SYNTHETIC_CSV_PATH, encoding="utf-8")


@pytest.fixture
def make_row():
    """Factory fixture returning a valid synthetic 35-column employee record."""
    return make_synthetic_row

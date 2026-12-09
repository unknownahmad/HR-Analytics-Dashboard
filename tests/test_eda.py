"""Unit tests for reusable EDA summaries, grouped attrition metrics, and visualizations."""

from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import pytest

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from hr_analytics.data_cleaning import clean_hr_data
from hr_analytics.eda import (
    attach_ordinal_labels,
    attrition_by_group,
    attrition_by_two_groups,
    categorical_summary,
    compare_numeric_by_attrition,
    correlation_matrix,
    dataset_overview,
    load_analysis_dataset,
    numerical_summary,
    stratified_income_by_job_level,
)
from hr_analytics.statistics import run_statistical_test_suite
from hr_analytics.visualizations import (
    plot_attrition_by_department_and_role,
    plot_effect_sizes_summary,
    plot_stratified_income_by_job_level,
    plot_workforce_composition,
)


@pytest.fixture
def cleaned_sample(synthetic_df: pd.DataFrame) -> pd.DataFrame:
    """Cleaned and label-enriched 6-row synthetic fixture."""
    cleaned, _ = clean_hr_data(synthetic_df)
    return attach_ordinal_labels(cleaned)


def test_load_analysis_dataset_csv_fallback(cleaned_sample: pd.DataFrame, tmp_path: Path) -> None:
    """load_analysis_dataset loads cleaned CSV with decoded ordinal labels when DB is skipped."""
    csv_path = tmp_path / "clean.csv"
    cleaned_sample.drop(columns=["job_satisfaction_label"]).to_csv(csv_path, index=False)

    loaded, src = load_analysis_dataset(prefer_db=False, csv_path=csv_path)

    assert src == "csv:clean.csv"
    assert len(loaded) == 6
    assert "job_satisfaction_label" in loaded.columns


def test_dataset_overview_detects_missing_duplicates_and_constants() -> None:
    """dataset_overview accurately reports shape, nulls, duplicates, and constant columns."""
    df = pd.DataFrame(
        [
            {"a": 1, "b": "x", "const": 10, "binary": 3},
            {"a": 1, "b": "x", "const": 10, "binary": 3},
            {"a": 2, "b": "y", "const": 10, "binary": 4},
            {"a": np.nan, "b": "z", "const": 10, "binary": 4},
        ]
    )

    ov = dataset_overview(df)

    assert ov["rows"] == 4
    assert ov["columns"] == 4
    assert ov["missing_values_total"] == 1
    assert ov["missing_by_column"] == {"a": 1}
    assert ov["exact_duplicate_rows"] == 1
    assert ov["constant_columns"] == ["const"]
    assert "binary" in ov["near_constant_numeric_columns"]


def test_numerical_summary_retains_outliers_and_handles_all_missing() -> None:
    """numerical_summary computes quartiles, IQR, skewness, and Tukey outlier counts without dropping rows."""
    df = pd.DataFrame(
        {
            "income": [100, 102, 104, 105, 106, 108, 110, 500],
            "all_na": [np.nan] * 8,
        }
    )

    summary = numerical_summary(df, columns=["income", "all_na"])
    inc_row = summary.loc[summary["column"] == "income"].iloc[0]
    na_row = summary.loc[summary["column"] == "all_na"].iloc[0]

    assert inc_row["count"] == 8
    assert inc_row["iqr_outlier_count"] == 1
    assert inc_row["max"] == 500.0
    assert inc_row["iqr"] > 0
    assert inc_row["skewness"] > 1.0
    assert na_row["count"] == 0
    assert na_row["missing"] == 8


def test_categorical_summary_percentages_sum_to_100(cleaned_sample: pd.DataFrame) -> None:
    """categorical_summary produces accurate frequency counts and percentages."""
    summary = categorical_summary(cleaned_sample, columns=["department", "attrition"])

    for col in ("department", "attrition"):
        sub = summary[summary["column"] == col]
        assert sub["count"].sum() == 6
        assert sub["pct"].sum() == pytest.approx(100.0, abs=0.05)


def test_attrition_by_group_uses_correct_denominator_and_exit_share(
    cleaned_sample: pd.DataFrame,
) -> None:
    """attrition_pct divides by group total; share_of_departures_pct divides by total exits."""
    dept_df = attrition_by_group(cleaned_sample, "department")

    assert dept_df["total_employees"].sum() == 6
    assert dept_df["employees_left"].sum() == 2
    assert dept_df["share_of_departures_pct"].sum() == pytest.approx(100.0, abs=0.05)

    # Human Resources has 1 employee who left out of 1 -> 100.0% attrition, 50.0% of all exits
    hr_row = dept_df.loc[dept_df["group"] == "Human Resources"].iloc[0]
    assert hr_row["attrition_pct"] == 100.0
    assert hr_row["share_of_departures_pct"] == 50.0
    assert 0.0 <= hr_row["ci_lower_pct"] <= hr_row["attrition_pct"] <= hr_row["ci_upper_pct"] <= 100.0


def test_attrition_by_group_handles_empty_and_zero_departure_cases(
    cleaned_sample: pd.DataFrame,
) -> None:
    """Empty DataFrames and datasets with zero exits return valid results without division errors."""
    empty_res = attrition_by_group(cleaned_sample.iloc[0:0], "department")
    assert empty_res.empty

    no_exits = cleaned_sample.copy()
    no_exits["attrition"] = "No"
    no_exits["attrition_flag"] = False
    res = attrition_by_group(no_exits, "department")
    assert (res["attrition_pct"] == 0.0).all()
    assert (res["share_of_departures_pct"] == 0.0).all()


def test_attrition_by_two_groups_filters_min_cohort_size(cleaned_sample: pd.DataFrame) -> None:
    """attrition_by_two_groups enforces min_cohort_size and computes cohort averages."""
    all_cohorts = attrition_by_two_groups(cleaned_sample, "department", "over_time", min_cohort_size=1)
    filtered = attrition_by_two_groups(cleaned_sample, "department", "over_time", min_cohort_size=2)

    assert all_cohorts["total_employees"].sum() == 6
    assert (filtered["total_employees"] >= 2).all()
    assert len(filtered) <= len(all_cohorts)


def test_compare_numeric_and_stratified_income_and_correlation(
    cleaned_sample: pd.DataFrame,
) -> None:
    """Numeric comparisons, job-level stratification, and Spearman correlations match expected values."""
    comp = compare_numeric_by_attrition(cleaned_sample, ["monthly_income", "age"])
    inc_row = comp.loc[comp["variable"] == "monthly_income"].iloc[0]
    assert inc_row["stayed_n"] == 4
    assert inc_row["left_n"] == 2
    assert inc_row["median_diff_left_minus_stayed"] == pytest.approx(
        inc_row["left_median"] - inc_row["stayed_median"]
    )

    strat = stratified_income_by_job_level(cleaned_sample)
    assert strat["stayed_n"].sum() == 4
    assert strat["left_n"].sum() == 2

    corr = correlation_matrix(cleaned_sample, ["age", "monthly_income", "job_level"], method="spearman")
    assert corr.shape == (3, 3)
    assert corr.loc["age", "age"] == 1.0


def test_visualization_builders_save_png_without_currency_symbol(
    cleaned_sample: pd.DataFrame,
    tmp_path: Path,
) -> None:
    """Chart helpers build and save PNGs cleanly without assuming currency units."""
    fig1 = plot_workforce_composition(cleaned_sample, save_path=tmp_path / "comp.png")
    assert (tmp_path / "comp.png").exists()

    dept_df = attrition_by_group(cleaned_sample, "department")
    role_df = attrition_by_group(cleaned_sample, "job_role")
    fig2 = plot_attrition_by_department_and_role(
        dept_df, role_df, 33.33, save_path=tmp_path / "attr.png"
    )
    assert (tmp_path / "attr.png").exists()

    strat = stratified_income_by_job_level(cleaned_sample).fillna(0)
    fig3 = plot_stratified_income_by_job_level(strat, save_path=tmp_path / "strat.png")
    assert (tmp_path / "strat.png").exists()
    # Ensure no '$' currency symbol was added to axis labels or title.
    for ax in fig3.axes:
        assert "$" not in ax.get_ylabel()
        assert "$" not in ax.get_title()

    suite = run_statistical_test_suite(cleaned_sample)
    fig4 = plot_effect_sizes_summary(
        suite["chi_square"], suite["mann_whitney"], save_path=tmp_path / "effects.png"
    )
    assert (tmp_path / "effects.png").exists()

    for fig in (fig1, fig2, fig3, fig4):
        plt.close(fig)

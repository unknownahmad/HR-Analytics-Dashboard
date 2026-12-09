"""Automated unit, chart, filter, and Streamlit AppTest tests for the dashboard."""

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import pytest
from streamlit.testing.v1 import AppTest

from hr_analytics import PROJECT_ROOT
from hr_analytics.dashboard.charts import (
    chart_attrition_by_group,
    chart_attrition_rate_vs_exit_share,
    chart_attrition_split,
    chart_category_distribution,
    chart_department_headcount,
    chart_dept_overtime_heatmap,
    chart_dept_role_composition,
    chart_histogram_with_median,
    chart_job_level_composition,
    chart_salary_box_by_group,
    chart_salary_by_group,
    chart_salary_histogram,
    chart_stratified_income_by_job_level,
)
from hr_analytics.dashboard.data import (
    DashboardDataResult,
    DataUnavailableError,
    load_dashboard_data,
    validate_dashboard_dataframe,
)
from hr_analytics.dashboard.filters import (
    AGE_GROUP_ORDER,
    TENURE_BAND_ORDER,
    FilterState,
    apply_filters,
    default_filter_state,
    get_available_job_roles,
    has_active_filters,
)
from hr_analytics.dashboard.metrics import (
    build_attrition_insights,
    build_overview_insights,
    build_salary_insights,
    build_workforce_insights,
    compute_active_vs_left_income,
    compute_overview_kpis,
    summarize_salary_by_group,
)
from hr_analytics.data_cleaning import clean_hr_data
from hr_analytics.eda import (
    attach_ordinal_labels,
    attrition_by_group,
    attrition_by_two_groups,
    stratified_income_by_job_level,
)


@pytest.fixture
def dashboard_df(synthetic_df: pd.DataFrame) -> pd.DataFrame:
    """Cleaned and ordinal-labeled 6-row synthetic DataFrame ready for dashboard rendering."""
    cleaned, _ = clean_hr_data(synthetic_df)
    return attach_ordinal_labels(cleaned)


def test_validate_dashboard_dataframe_rejects_empty_and_missing_columns(
    dashboard_df: pd.DataFrame,
) -> None:
    """Empty DataFrames and missing required columns raise ValueError."""
    with pytest.raises(ValueError, match="empty"):
        validate_dashboard_dataframe(dashboard_df.iloc[0:0])

    with pytest.raises(ValueError, match="missing required dashboard column"):
        validate_dashboard_dataframe(dashboard_df.drop(columns=["monthly_income"]))


def test_load_dashboard_data_csv_fallback_and_db_failure_fallback(
    dashboard_df: pd.DataFrame,
    tmp_path: Path,
    monkeypatch,
) -> None:
    """CSV fallback works directly and automatically activates when PostgreSQL fails."""
    csv_path = tmp_path / "clean.csv"
    dashboard_df.to_csv(csv_path, index=False)

    direct_res = load_dashboard_data(prefer_db=False, csv_path=csv_path)
    assert direct_res.source == "csv"
    assert direct_res.is_fallback is False
    assert len(direct_res.df) == 6

    monkeypatch.setattr(
        "hr_analytics.dashboard.data.DatabaseConfig.from_env",
        lambda **kwargs: (_ for _ in ()).throw(ConnectionError("Simulated DB offline")),
    )
    fallback_res = load_dashboard_data(prefer_db=True, csv_path=csv_path)
    assert fallback_res.source == "csv"
    assert fallback_res.is_fallback is True
    assert "Simulated DB offline" in (fallback_res.fallback_reason or "")


def test_load_dashboard_data_raises_when_no_source_available(
    tmp_path: Path,
    monkeypatch,
) -> None:
    """DataUnavailableError is raised with clear instructions when DB and CSV both fail."""
    monkeypatch.setattr(
        "hr_analytics.dashboard.data.DatabaseConfig.from_env",
        lambda **kwargs: (_ for _ in ()).throw(ValueError("Missing PGDATABASE")),
    )
    with pytest.raises(DataUnavailableError, match="Unable to load HR analytics data"):
        load_dashboard_data(prefer_db=True, csv_path=tmp_path / "nonexistent.csv")


def test_filters_single_combined_cascading_and_reset(dashboard_df: pd.DataFrame) -> None:
    """Global filters narrow records accurately, cascade job roles, and detect active state."""
    defaults = default_filter_state(dashboard_df)
    assert len(apply_filters(dashboard_df, defaults)) == 6
    assert has_active_filters(dashboard_df, defaults) is False

    # Cascading job roles for Sales only
    sales_roles = get_available_job_roles(dashboard_df, ["Sales"])
    assert set(sales_roles) == {"Manager", "Sales Representative"}

    # Combined filters: Sales + Overtime=Yes -> only 1 synthetic record (row 9005)
    narrowed = FilterState(
        departments=("Sales",),
        job_roles=tuple(sales_roles),
        genders=defaults.genders,
        overtime="Yes",
        age_groups=defaults.age_groups,
        tenure_bands=defaults.tenure_bands,
    )
    filtered = apply_filters(dashboard_df, narrowed)
    assert len(filtered) == 1
    assert filtered["employee_number"].iloc[0] == 9005
    assert has_active_filters(dashboard_df, narrowed) is True

    # Empty filter selection returns 0 rows cleanly
    empty_state = FilterState(
        departments=(),
        job_roles=(),
        genders=defaults.genders,
        overtime="All",
        age_groups=defaults.age_groups,
        tenure_bands=defaults.tenure_bands,
    )
    assert apply_filters(dashboard_df, empty_state).empty


def test_kpis_attrition_denominator_and_edge_cases(dashboard_df: pd.DataFrame) -> None:
    """KPI calculations use total records as denominator and handle empty/null edge cases."""
    kpis = compute_overview_kpis(dashboard_df)
    # 2 departed out of 6 total = 33.33% (NOT 2/4 = 50%)
    assert kpis["total_employees"] == 6
    assert kpis["active_employees"] == 4
    assert kpis["employees_left"] == 2
    assert kpis["snapshot_attrition_pct"] == pytest.approx(33.33, abs=0.01)
    assert kpis["avg_monthly_income"] == pytest.approx(dashboard_df["monthly_income"].mean(), abs=0.1)
    assert kpis["median_monthly_income"] == pytest.approx(dashboard_df["monthly_income"].median(), abs=0.1)

    empty_kpis = compute_overview_kpis(dashboard_df.iloc[0:0])
    assert empty_kpis["total_employees"] == 0
    assert empty_kpis["snapshot_attrition_pct"] == 0.0

    with_nulls = dashboard_df.copy()
    with_nulls.loc[0, "monthly_income"] = np.nan
    null_kpis = compute_overview_kpis(with_nulls)
    assert null_kpis["total_employees"] == 6
    assert null_kpis["avg_monthly_income"] > 0


def test_salary_aggregations_and_insights(dashboard_df: pd.DataFrame) -> None:
    """Salary aggregations and dynamic insight builders handle normal and empty DataFrames."""
    dept_pay = summarize_salary_by_group(dashboard_df, "department")
    assert set(dept_pay["group"]) == {"Human Resources", "Research & Development", "Sales"}
    assert (dept_pay["iqr_monthly_income"] >= 0).all()

    active_vs_left = compute_active_vs_left_income(dashboard_df)
    assert list(active_vs_left["attrition"]) == ["No", "Yes"]
    assert active_vs_left["employee_count"].sum() == 6

    assert summarize_salary_by_group(dashboard_df.iloc[0:0], "department").empty
    assert compute_active_vs_left_income(dashboard_df.iloc[0:0]).empty

    assert len(build_overview_insights(dashboard_df)) >= 3
    assert len(build_attrition_insights(dashboard_df)) >= 3
    assert len(build_salary_insights(dashboard_df)) >= 2
    assert len(build_workforce_insights(dashboard_df)) >= 3


def test_plotly_charts_build_and_contain_no_currency_symbol(
    dashboard_df: pd.DataFrame,
) -> None:
    """All Plotly chart builders produce Figures without '$' currency symbols."""
    dept_attr = attrition_by_group(dashboard_df, "department")
    dept_ot = attrition_by_two_groups(dashboard_df, "department", "over_time")
    dept_pay = summarize_salary_by_group(dashboard_df, "department")
    strat_pay = stratified_income_by_job_level(dashboard_df)

    figs = [
        chart_department_headcount(dept_attr),
        chart_attrition_split(4, 2),
        chart_attrition_by_group(dept_attr, "Dept Attrition", "Subtitle", 33.33, show_ci=True),
        chart_attrition_rate_vs_exit_share(dept_attr, 33.33),
        chart_job_level_composition(dashboard_df),
        chart_dept_overtime_heatmap(dept_ot),
        chart_salary_by_group(dept_pay, "Dept Pay", "Subtitle"),
        chart_salary_box_by_group(dashboard_df, "job_level", "Level Box", "Subtitle"),
        chart_stratified_income_by_job_level(strat_pay),
        chart_salary_histogram(dashboard_df),
        chart_histogram_with_median(dashboard_df, "age", "Age", "Subtitle", "Age (years)"),
        chart_category_distribution(dashboard_df, "age_group", "Ages", "Subtitle", order=AGE_GROUP_ORDER),
        chart_category_distribution(dashboard_df, "tenure_band", "Tenure", "Subtitle", order=TENURE_BAND_ORDER),
        chart_dept_role_composition(dashboard_df),
    ]

    for fig in figs:
        assert isinstance(fig, go.Figure)
        assert len(fig.data) >= 1
        assert "$" not in (fig.layout.title.text or "")
        assert "$" not in (fig.layout.yaxis.title.text or "")
        assert "$" not in (fig.layout.xaxis.title.text or "")


def test_streamlit_apptest_all_pages_and_filters(
    dashboard_df: pd.DataFrame,
    monkeypatch,
) -> None:
    """End-to-end Streamlit AppTest renders all 4 pages and reacts to sidebar filters."""
    fake_result = DashboardDataResult(
        df=dashboard_df,
        source="csv",
        source_label="Synthetic Test Fixture",
        is_fallback=False,
        fallback_reason=None,
    )
    monkeypatch.setattr(
        "hr_analytics.dashboard.data.get_cached_dashboard_data",
        lambda **kwargs: fake_result,
    )

    app_path = str(PROJECT_ROOT / "app.py")
    at = AppTest.from_file(app_path, default_timeout=15)
    at.run()
    assert not at.exception

    # Fresh session must start completely unrestricted across all global filters
    assert len(at.sidebar.multiselect[0].value) == 3  # Departments
    assert len(at.sidebar.multiselect[1].value) == 6  # Job Roles
    assert len(at.sidebar.multiselect[2].value) == 2  # Genders
    assert at.sidebar.selectbox[0].value == "All"  # Overtime
    assert len(at.sidebar.multiselect[3].value) == 5  # Age Groups
    assert len(at.sidebar.multiselect[4].value) == 4  # Tenure Bands
    assert any("Full Snapshot: 6 employees" in m.value for m in at.markdown)

    # Navigate across all 4 pages cleanly
    for page_name in (
        "Overview",
        "Attrition Analysis",
        "Salary Analysis",
        "Workforce Insights",
    ):
        at.sidebar.radio[0].set_value(page_name).run()
        assert not at.exception
        assert len(at.markdown) > 0

    # Apply Overtime filter and verify it persists when navigating across all pages
    at.sidebar.radio[0].set_value("Overview").run()
    at.sidebar.selectbox[0].set_value("Yes").run()
    assert not at.exception
    assert any("Filtered: 2 / 6 employees" in m.value for m in at.markdown)

    for page_name in ("Attrition Analysis", "Salary Analysis", "Workforce Insights", "Overview"):
        at.sidebar.radio[0].set_value(page_name).run()
        assert not at.exception
        assert at.sidebar.selectbox[0].value == "Yes"
        assert any("Filtered: 2 / 6 employees" in m.value for m in at.markdown)

    # Reset Filters button restores full 6 unrestricted records
    at.sidebar.button[0].click().run()
    assert not at.exception
    assert at.sidebar.selectbox[0].value == "All"
    assert any("Full Snapshot: 6 employees" in m.value for m in at.markdown)

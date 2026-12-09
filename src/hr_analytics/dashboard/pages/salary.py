"""Page 3 — Salary Analysis dashboard renderer."""

import pandas as pd
import streamlit as st

from hr_analytics.dashboard.charts import (
    PLOTLY_CONFIG,
    chart_active_vs_left_income_distribution,
    chart_salary_box_by_group,
    chart_salary_by_group,
    chart_salary_histogram,
    chart_stratified_income_by_job_level,
)
from hr_analytics.dashboard.metrics import (
    build_salary_insights,
    compute_active_vs_left_income,
    compute_overview_kpis,
    summarize_salary_by_group,
)
from hr_analytics.dashboard.styles import (
    render_insights_panel,
    render_kpi_row,
    render_methodology_footer,
    render_page_header,
)
from hr_analytics.eda import stratified_income_by_job_level


def render_salary_page(
    df: pd.DataFrame,
    full_df: pd.DataFrame,
    active_filters: bool,
) -> None:
    """Render the Salary Analysis page without currency assumptions or causal claims."""
    render_page_header(
        title="Salary Analysis",
        subtitle="Compensation distributions across departments, roles, job levels, and attrition status (unspecified currency)",
        filtered_count=len(df),
        total_count=len(full_df),
        active_filters=active_filters,
    )

    kpis = compute_overview_kpis(df)
    overall_comp = compute_active_vs_left_income(df)

    raw_gap_str = "—"
    if {"No", "Yes"}.issubset(set(overall_comp["attrition"])):
        stay_med = float(overall_comp.loc[overall_comp["attrition"] == "No", "median_monthly_income"].iloc[0])
        left_med = float(overall_comp.loc[overall_comp["attrition"] == "Yes", "median_monthly_income"].iloc[0])
        raw_gap_str = f"{left_med - stay_med:+,.0f}"

    render_kpi_row(
        [
            {
                "label": "Median Monthly Income",
                "value": f"{kpis['median_monthly_income']:,.0f}",
                "subtitle": "Primary central measure (unspecified units)",
                "accent": "primary",
            },
            {
                "label": "Average Monthly Income",
                "value": f"{kpis['avg_monthly_income']:,.0f}",
                "subtitle": "Mean across filtered records",
                "accent": "neutral",
            },
            {
                "label": "Raw Median Diff (Left - Active)",
                "value": raw_gap_str,
                "subtitle": "Unstratified difference (units)",
                "accent": "warning",
            },
            {
                "label": "Active Monthly Payroll",
                "value": f"{kpis['active_monthly_payroll']:,}",
                "subtitle": f"Sum across {kpis['active_employees']:,} active staff",
                "accent": "positive",
            },
        ]
    )

    st.markdown(
        """
        <div class="hr-callout-note">
            <strong>Analytical Note:</strong> Raw compensation comparisons between active and departed employees mix seniority levels.
            Use the <strong>Job-Level Stratified Comparison</strong> below to inspect pay within the same seniority tier rather than assuming lower pay caused departures.
        </div>
        """,
        unsafe_allow_html=True,
    )

    dept_pay = summarize_salary_by_group(df, "department")
    role_pay = summarize_salary_by_group(df, "job_role")
    strat_pay = stratified_income_by_job_level(df)

    col1, col2 = st.columns(2, gap="medium")
    with col1:
        st.plotly_chart(
            chart_salary_by_group(
                dept_pay,
                title="Average & Median Monthly Income by Department",
                subtitle="Unspecified source monetary units",
                horizontal=False,
                height=390,
            ),
            width="stretch",
            config=PLOTLY_CONFIG,
        )
    with col2:
        st.plotly_chart(
            chart_salary_box_by_group(
                df,
                group_col="job_level",
                title="Monthly Income Spread by Job Level",
                subtitle="Median and interquartile range across seniority tiers",
                height=390,
            ),
            width="stretch",
            config=PLOTLY_CONFIG,
        )

    st.plotly_chart(
        chart_salary_by_group(
            role_pay,
            title="Average & Median Monthly Income by Job Role",
            subtitle="Ranked by median monthly income (unspecified units)",
            horizontal=True,
            height=460,
        ),
        width="stretch",
        config=PLOTLY_CONFIG,
    )

    col3, col4 = st.columns([0.85, 1.45], gap="medium")
    with col3:
        st.plotly_chart(
            chart_active_vs_left_income_distribution(df),
            width="stretch",
            config=PLOTLY_CONFIG,
        )
    with col4:
        st.plotly_chart(
            chart_stratified_income_by_job_level(strat_pay),
            width="stretch",
            config=PLOTLY_CONFIG,
        )

    st.plotly_chart(
        chart_salary_histogram(df),
        width="stretch",
        config=PLOTLY_CONFIG,
    )

    render_insights_panel("Key Compensation Insights", build_salary_insights(df))
    render_methodology_footer()

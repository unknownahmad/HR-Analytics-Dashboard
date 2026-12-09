"""Page 1 — Executive Overview dashboard renderer."""

import pandas as pd
import streamlit as st

from hr_analytics.dashboard.charts import (
    PLOTLY_CONFIG,
    chart_attrition_by_group,
    chart_attrition_split,
    chart_department_headcount,
    chart_job_level_composition,
)
from hr_analytics.dashboard.metrics import build_overview_insights, compute_overview_kpis
from hr_analytics.dashboard.styles import (
    render_insights_panel,
    render_kpi_row,
    render_methodology_footer,
    render_page_header,
)
from hr_analytics.eda import attrition_by_group


def render_overview_page(
    df: pd.DataFrame,
    full_df: pd.DataFrame,
    active_filters: bool,
) -> None:
    """Render the executive Overview page."""
    render_page_header(
        title="Executive Overview",
        subtitle="Workforce headcount, snapshot attrition proportion, and compensation summary",
        filtered_count=len(df),
        total_count=len(full_df),
        active_filters=active_filters,
    )

    kpis = compute_overview_kpis(df)
    overall_pct = float(kpis["snapshot_attrition_pct"])

    render_kpi_row(
        [
            {
                "label": "Total Employees",
                "value": f"{kpis['total_employees']:,}",
                "subtitle": "Records in current selection",
                "accent": "primary",
            },
            {
                "label": "Active Employees",
                "value": f"{kpis['active_employees']:,}",
                "subtitle": f"{100.0 - overall_pct:.2f}% retained in snapshot",
                "accent": "positive",
            },
            {
                "label": "Employees Who Left",
                "value": f"{kpis['employees_left']:,}",
                "subtitle": "Attrition = Yes records",
                "accent": "attrition",
            },
        ]
    )

    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

    render_kpi_row(
        [
            {
                "label": "Snapshot Attrition Proportion",
                "value": f"{overall_pct:.2f}%",
                "subtitle": f"95% CI: {kpis['attrition_ci_low_pct']:.1f}%–{kpis['attrition_ci_high_pct']:.1f}% (not annualized)",
                "accent": "attrition",
            },
            {
                "label": "Average Monthly Income",
                "value": f"{kpis['avg_monthly_income']:,.0f}",
                "subtitle": "Mean (unspecified monetary units)",
                "accent": "neutral",
            },
            {
                "label": "Median Monthly Income",
                "value": f"{kpis['median_monthly_income']:,.0f}",
                "subtitle": "Median (unspecified monetary units)",
                "accent": "neutral",
            },
        ]
    )

    dept_attr = attrition_by_group(df, "department")
    role_attr = attrition_by_group(df, "job_role")

    st.markdown("<div style='height: 0.85rem;'></div>", unsafe_allow_html=True)
    col1, col2 = st.columns([1.25, 1.0], gap="medium")
    with col1:
        st.plotly_chart(
            chart_department_headcount(dept_attr),
            width="stretch",
            config=PLOTLY_CONFIG,
        )
    with col2:
        st.plotly_chart(
            chart_attrition_split(int(kpis["active_employees"]), int(kpis["employees_left"])),
            width="stretch",
            config=PLOTLY_CONFIG,
        )

    col3, col4 = st.columns([1.0, 1.45], gap="medium")
    with col3:
        st.plotly_chart(
            chart_attrition_by_group(
                dept_attr,
                title="Snapshot Attrition Proportion by Department",
                subtitle="Within-group exits / total records in department",
                overall_pct=overall_pct,
                horizontal=True,
                show_ci=True,
                height=440,
            ),
            width="stretch",
            config=PLOTLY_CONFIG,
        )
    with col4:
        st.plotly_chart(
            chart_attrition_by_group(
                role_attr,
                title="Snapshot Attrition Proportion by Job Role",
                subtitle="Ranked within-group attrition with 95% Wilson CIs",
                overall_pct=overall_pct,
                horizontal=True,
                show_ci=True,
                height=440,
            ),
            width="stretch",
            config=PLOTLY_CONFIG,
        )

    st.plotly_chart(
        chart_job_level_composition(df),
        width="stretch",
        config=PLOTLY_CONFIG,
    )

    render_insights_panel("Key Executive Insights", build_overview_insights(df))
    render_methodology_footer()

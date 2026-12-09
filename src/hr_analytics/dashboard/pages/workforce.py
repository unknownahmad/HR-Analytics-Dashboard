"""Page 4 — Workforce Insights dashboard renderer."""

import pandas as pd
import streamlit as st

from hr_analytics.dashboard.charts import (
    PLOTLY_CONFIG,
    chart_category_distribution,
    chart_dept_role_composition,
    chart_histogram_with_median,
)
from hr_analytics.dashboard.metrics import build_workforce_insights, compute_overview_kpis
from hr_analytics.dashboard.styles import (
    PALETTE,
    render_insights_panel,
    render_kpi_row,
    render_methodology_footer,
    render_page_header,
)


def render_workforce_page(
    df: pd.DataFrame,
    full_df: pd.DataFrame,
    active_filters: bool,
) -> None:
    """Render the Workforce Insights page exploring workforce demographics and structure."""
    render_page_header(
        title="Workforce Insights",
        subtitle="Age, tenure, education, sentiment, workload, and departmental structure",
        filtered_count=len(df),
        total_count=len(full_df),
        active_filters=active_filters,
    )

    kpis = compute_overview_kpis(df)
    render_kpi_row(
        [
            {
                "label": "Average Age",
                "value": f"{kpis['avg_age']:.1f} yrs",
                "subtitle": f"Across {kpis['total_employees']:,} records",
                "accent": "primary",
            },
            {
                "label": "Average Tenure",
                "value": f"{kpis['avg_tenure_years']:.2f} yrs",
                "subtitle": f"Median: {kpis['median_tenure_years']:.1f} yrs",
                "accent": "positive",
            },
            {
                "label": "Overtime Share",
                "value": f"{kpis['overtime_pct']:.1f}%",
                "subtitle": "Employees with OverTime = Yes",
                "accent": "warning",
            },
            {
                "label": "Frequent Business Travel",
                "value": f"{kpis['frequent_travel_pct']:.1f}%",
                "subtitle": "Travel Frequently share",
                "accent": "neutral",
            },
        ]
    )

    st.markdown("<div style='height: 0.85rem;'></div>", unsafe_allow_html=True)

    col1, col2 = st.columns(2, gap="medium")
    with col1:
        st.plotly_chart(
            chart_histogram_with_median(
                df,
                col="age",
                title="Age Distribution",
                subtitle="Employee age profile with median marker",
                xlabel="Age (years)",
                nbins=22,
            ),
            width="stretch",
            config=PLOTLY_CONFIG,
        )
    with col2:
        st.plotly_chart(
            chart_histogram_with_median(
                df,
                col="years_at_company",
                title="Tenure Distribution (Years at Company)",
                subtitle="Right-skewed tenure profile with median marker",
                xlabel="Years at Company",
                nbins=22,
            ),
            width="stretch",
            config=PLOTLY_CONFIG,
        )

    col3, col4 = st.columns(2, gap="medium")
    with col3:
        st.plotly_chart(
            chart_category_distribution(
                df,
                col="gender",
                title="Gender Distribution",
                subtitle="Aggregate representation in selection",
                horizontal=False,
                color=PALETTE["primary"],
            ),
            width="stretch",
            config=PLOTLY_CONFIG,
        )
    with col4:
        st.plotly_chart(
            chart_category_distribution(
                df,
                col="education_label",
                title="Education Level Distribution",
                subtitle="Highest attained education tier",
                order=["Below College", "College", "Bachelor", "Master", "Doctor"],
                horizontal=False,
                color="#0D9488",
                height=360,
            ),
            width="stretch",
            config=PLOTLY_CONFIG,
        )

    col5, col6, col7 = st.columns(3, gap="medium")
    with col5:
        st.plotly_chart(
            chart_category_distribution(
                df,
                col="job_satisfaction_label",
                title="Job Satisfaction",
                subtitle="Self-reported 1–4 scale",
                order=["Low", "Medium", "High", "Very High"],
                horizontal=False,
                color=PALETTE["primary"],
                height=350,
            ),
            width="stretch",
            config=PLOTLY_CONFIG,
        )
    with col6:
        st.plotly_chart(
            chart_category_distribution(
                df,
                col="environment_satisfaction_label",
                title="Environment Satisfaction",
                subtitle="Self-reported 1–4 scale",
                order=["Low", "Medium", "High", "Very High"],
                horizontal=False,
                color="#0D9488",
                height=350,
            ),
            width="stretch",
            config=PLOTLY_CONFIG,
        )
    with col7:
        st.plotly_chart(
            chart_category_distribution(
                df,
                col="work_life_balance_label",
                title="Work-Life Balance",
                subtitle="Self-reported 1–4 scale",
                order=["Bad", "Good", "Better", "Best"],
                horizontal=False,
                color=PALETTE["warning"],
                height=350,
            ),
            width="stretch",
            config=PLOTLY_CONFIG,
        )

    col8, col9 = st.columns(2, gap="medium")
    with col8:
        st.plotly_chart(
            chart_category_distribution(
                df,
                col="over_time",
                title="Overtime Distribution",
                subtitle="Proportion of employees working overtime",
                order=["No", "Yes"],
                horizontal=False,
                color=PALETTE["primary"],
            ),
            width="stretch",
            config=PLOTLY_CONFIG,
        )
    with col9:
        st.plotly_chart(
            chart_category_distribution(
                df,
                col="business_travel",
                title="Business Travel Distribution",
                subtitle="Work travel frequency categories",
                order=["Non-Travel", "Travel Rarely", "Travel Frequently"],
                horizontal=False,
                color="#0D9488",
            ),
            width="stretch",
            config=PLOTLY_CONFIG,
        )

    st.plotly_chart(
        chart_dept_role_composition(df),
        width="stretch",
        config=PLOTLY_CONFIG,
    )

    render_insights_panel("Workforce Composition Summary", build_workforce_insights(df))
    render_methodology_footer()

"""Page 2 — Attrition Analysis dashboard renderer."""

import pandas as pd
import streamlit as st

from hr_analytics.dashboard.charts import (
    PLOTLY_CONFIG,
    chart_attrition_by_group,
    chart_attrition_rate_vs_exit_share,
    chart_dept_overtime_heatmap,
)
from hr_analytics.dashboard.filters import AGE_GROUP_ORDER, TENURE_BAND_ORDER
from hr_analytics.dashboard.metrics import build_attrition_insights, compute_overview_kpis
from hr_analytics.dashboard.styles import (
    render_insights_panel,
    render_kpi_row,
    render_methodology_footer,
    render_page_header,
)
from hr_analytics.eda import attrition_by_group, attrition_by_two_groups


def render_attrition_page(
    df: pd.DataFrame,
    full_df: pd.DataFrame,
    active_filters: bool,
) -> None:
    """Render the Attrition Analysis page with group rates, exit shares, and CIs."""
    render_page_header(
        title="Attrition Analysis",
        subtitle="Within-group snapshot attrition proportions, departure shares, and 95% Wilson confidence intervals",
        filtered_count=len(df),
        total_count=len(full_df),
        active_filters=active_filters,
    )

    kpis = compute_overview_kpis(df)
    overall_pct = float(kpis["snapshot_attrition_pct"])

    dept_attr = attrition_by_group(df, "department")
    role_attr = attrition_by_group(df, "job_role")
    age_attr = attrition_by_group(df, "age_group", order=AGE_GROUP_ORDER)
    tenure_attr = attrition_by_group(df, "tenure_band", order=TENURE_BAND_ORDER)
    ot_attr = attrition_by_group(df, "over_time", order=["No", "Yes"])
    travel_attr = attrition_by_group(
        df, "business_travel", order=["Non-Travel", "Travel Rarely", "Travel Frequently"]
    )
    marital_attr = attrition_by_group(df, "marital_status")

    top_role_name = str(role_attr.iloc[0]["group"]) if not role_attr.empty else "—"
    top_role_pct = float(role_attr.iloc[0]["attrition_pct"]) if not role_attr.empty else 0.0

    ot_gap_str = "—"
    if {"Yes", "No"}.issubset(set(ot_attr["group"])):
        yes_p = float(ot_attr.loc[ot_attr["group"] == "Yes", "attrition_pct"].iloc[0])
        no_p = float(ot_attr.loc[ot_attr["group"] == "No", "attrition_pct"].iloc[0])
        ot_gap_str = f"{yes_p - no_p:+.1f} pp"

    early_row = tenure_attr[tenure_attr["group"] == "0-1 yrs"]
    early_pct_str = f"{float(early_row.iloc[0]['attrition_pct']):.1f}%" if not early_row.empty else "—"
    early_sub = (
        f"{int(early_row.iloc[0]['employees_left'])}/{int(early_row.iloc[0]['total_employees'])} records"
        if not early_row.empty
        else "No 0-1 yrs records in selection"
    )

    render_kpi_row(
        [
            {
                "label": "Snapshot Attrition Proportion",
                "value": f"{overall_pct:.2f}%",
                "subtitle": f"{kpis['employees_left']:,} of {kpis['total_employees']:,} records",
                "accent": "attrition",
            },
            {
                "label": "Highest-Attrition Role",
                "value": f"{top_role_pct:.1f}%",
                "subtitle": top_role_name,
                "accent": "warning",
            },
            {
                "label": "Overtime Attrition Gap",
                "value": ot_gap_str,
                "subtitle": "Overtime Yes minus No (pp)",
                "accent": "attrition",
            },
            {
                "label": "Early-Tenure (0-1 yrs)",
                "value": early_pct_str,
                "subtitle": early_sub,
                "accent": "warning",
            },
        ]
    )

    st.markdown("<div style='height: 0.85rem;'></div>", unsafe_allow_html=True)

    col1, col2 = st.columns([1.05, 1.3], gap="medium")
    with col1:
        st.plotly_chart(
            chart_attrition_rate_vs_exit_share(dept_attr, overall_pct),
            width="stretch",
            config=PLOTLY_CONFIG,
        )
    with col2:
        st.plotly_chart(
            chart_attrition_by_group(
                role_attr,
                title="Snapshot Attrition Proportion by Job Role",
                subtitle="Within-group rate with 95% Wilson CI error bars",
                overall_pct=overall_pct,
                horizontal=True,
                show_ci=True,
                height=450,
            ),
            width="stretch",
            config=PLOTLY_CONFIG,
        )

    col3, col4 = st.columns(2, gap="medium")
    with col3:
        st.plotly_chart(
            chart_attrition_by_group(
                tenure_attr,
                title="Attrition Proportion by Tenure Band",
                subtitle="Years at company with 95% Wilson CI",
                overall_pct=overall_pct,
                horizontal=False,
                show_ci=True,
                height=380,
            ),
            width="stretch",
            config=PLOTLY_CONFIG,
        )
    with col4:
        st.plotly_chart(
            chart_attrition_by_group(
                age_attr,
                title="Attrition Proportion by Age Group",
                subtitle="Cohort rate with 95% Wilson CI",
                overall_pct=overall_pct,
                horizontal=False,
                show_ci=True,
                height=380,
            ),
            width="stretch",
            config=PLOTLY_CONFIG,
        )

    col5, col6 = st.columns(2, gap="medium")
    with col5:
        st.plotly_chart(
            chart_attrition_by_group(
                ot_attr,
                title="Attrition by Overtime Status",
                subtitle="Within-group rate with 95% Wilson CI",
                overall_pct=overall_pct,
                horizontal=False,
                show_ci=True,
                height=370,
            ),
            width="stretch",
            config=PLOTLY_CONFIG,
        )
    with col6:
        st.plotly_chart(
            chart_attrition_by_group(
                travel_attr,
                title="Attrition by Business Travel Frequency",
                subtitle="Within-group rate with 95% Wilson CI",
                overall_pct=overall_pct,
                horizontal=False,
                show_ci=True,
                height=370,
            ),
            width="stretch",
            config=PLOTLY_CONFIG,
        )

    col7, col8 = st.columns([1.1, 1.0], gap="medium")
    with col7:
        dept_ot = attrition_by_two_groups(df, "department", "over_time", min_cohort_size=1)
        st.plotly_chart(
            chart_dept_overtime_heatmap(dept_ot),
            width="stretch",
            config=PLOTLY_CONFIG,
        )
    with col8:
        st.plotly_chart(
            chart_attrition_by_group(
                marital_attr,
                title="Attrition by Marital Status",
                subtitle="Aggregate demographic cohort comparison",
                overall_pct=overall_pct,
                horizontal=False,
                show_ci=True,
                height=370,
            ),
            width="stretch",
            config=PLOTLY_CONFIG,
        )

    st.markdown(
        '<div class="hr-section-title">Satisfaction & Work-Life Balance Comparisons</div>',
        unsafe_allow_html=True,
    )
    tab_js, tab_env, tab_wlb = st.tabs(
        ["Job Satisfaction", "Environment Satisfaction", "Work-Life Balance"]
    )
    with tab_js:
        js_df = attrition_by_group(
            df, "job_satisfaction_label", order=["Low", "Medium", "High", "Very High"]
        )
        st.plotly_chart(
            chart_attrition_by_group(
                js_df,
                title="Attrition by Job Satisfaction",
                subtitle="Ordinal survey levels (1 = Low to 4 = Very High)",
                overall_pct=overall_pct,
                horizontal=False,
                show_ci=True,
                height=360,
            ),
            width="stretch",
            config=PLOTLY_CONFIG,
        )
    with tab_env:
        env_df = attrition_by_group(
            df, "environment_satisfaction_label", order=["Low", "Medium", "High", "Very High"]
        )
        st.plotly_chart(
            chart_attrition_by_group(
                env_df,
                title="Attrition by Environment Satisfaction",
                subtitle="Ordinal survey levels (1 = Low to 4 = Very High)",
                overall_pct=overall_pct,
                horizontal=False,
                show_ci=True,
                height=360,
            ),
            width="stretch",
            config=PLOTLY_CONFIG,
        )
    with tab_wlb:
        wlb_df = attrition_by_group(
            df, "work_life_balance_label", order=["Bad", "Good", "Better", "Best"]
        )
        st.plotly_chart(
            chart_attrition_by_group(
                wlb_df,
                title="Attrition by Work-Life Balance",
                subtitle="Ordinal survey levels (1 = Bad to 4 = Best)",
                overall_pct=overall_pct,
                horizontal=False,
                show_ci=True,
                height=360,
            ),
            width="stretch",
            config=PLOTLY_CONFIG,
        )

    render_insights_panel("Key Attrition Observations", build_attrition_insights(df))
    render_methodology_footer()

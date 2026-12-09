"""Streamlit entrypoint for the HR Analytics & Workforce Insights Dashboard."""

import sys
from pathlib import Path

import streamlit as st

# Ensure src/ is importable when launching via `streamlit run app.py`.
_SRC_DIR = Path(__file__).resolve().parent / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from hr_analytics.dashboard.data import DataUnavailableError, get_cached_dashboard_data
from hr_analytics.dashboard.filters import (
    has_active_filters,
    render_sidebar_navigation_and_filters,
)
from hr_analytics.dashboard.pages.attrition import render_attrition_page
from hr_analytics.dashboard.pages.overview import render_overview_page
from hr_analytics.dashboard.pages.salary import render_salary_page
from hr_analytics.dashboard.pages.workforce import render_workforce_page
from hr_analytics.dashboard.styles import (
    inject_dashboard_styles,
    render_empty_state,
    render_methodology_footer,
)


def main() -> None:
    """Configure page layout, load data safely, apply shared filters, and route pages."""
    st.set_page_config(
        page_title="HR Analytics Dashboard",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_dashboard_styles()

    try:
        data_result = get_cached_dashboard_data()
    except (DataUnavailableError, ValueError) as exc:
        st.error("Unable to load HR Analytics dataset.")
        st.info(str(exc))
        render_methodology_footer()
        return

    full_df = data_result.df
    selected_page, filtered_df, filter_state = render_sidebar_navigation_and_filters(
        full_df, data_result
    )
    filters_active = has_active_filters(full_df, filter_state)

    if filtered_df.empty:
        st.title(selected_page)
        render_empty_state()
        render_methodology_footer()
        return

    page_renderers = {
        "Overview": render_overview_page,
        "Attrition Analysis": render_attrition_page,
        "Salary Analysis": render_salary_page,
        "Workforce Insights": render_workforce_page,
    }
    renderer = page_renderers.get(selected_page, render_overview_page)
    renderer(filtered_df, full_df, filters_active)


if __name__ == "__main__":
    main()

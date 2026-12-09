"""Shared sidebar navigation and consistent global filters across all dashboard pages."""

from dataclasses import dataclass

import pandas as pd
import streamlit as st

from hr_analytics.dashboard.data import DashboardDataResult

PAGES: tuple[str, ...] = (
    "Overview",
    "Attrition Analysis",
    "Salary Analysis",
    "Workforce Insights",
)

AGE_GROUP_ORDER: list[str] = ["18-25", "26-35", "36-45", "46-55", "56+"]
TENURE_BAND_ORDER: list[str] = ["0-1 yrs", "2-4 yrs", "5-9 yrs", "10+ yrs"]

_FILTER_KEYS = {
    "departments": "hr_filter_departments",
    "job_roles": "hr_filter_job_roles",
    "genders": "hr_filter_genders",
    "overtime": "hr_filter_overtime",
    "age_groups": "hr_filter_age_groups",
    "tenure_bands": "hr_filter_tenure_bands",
}


@dataclass(frozen=True)
class FilterState:
    """Immutable snapshot of the currently active global sidebar filters."""

    departments: tuple[str, ...]
    job_roles: tuple[str, ...]
    genders: tuple[str, ...]
    overtime: str
    age_groups: tuple[str, ...]
    tenure_bands: tuple[str, ...]


def _ordered_unique(values: pd.Series, preferred_order: list[str] | None = None) -> list[str]:
    """Return unique string values sorted either by a domain order or alphabetically."""
    unique_vals = {str(v) for v in values.dropna().unique().tolist()}
    if preferred_order is not None:
        ordered = [v for v in preferred_order if v in unique_vals]
        extras = sorted(v for v in unique_vals if v not in preferred_order)
        return ordered + extras
    return sorted(unique_vals)


def get_available_job_roles(df: pd.DataFrame, selected_departments: list[str] | tuple[str, ...]) -> list[str]:
    """Return sorted job roles available within the selected departments."""
    if not selected_departments:
        return []
    subset = df[df["department"].isin(selected_departments)]
    return _ordered_unique(subset["job_role"])


def default_filter_state(df: pd.DataFrame) -> FilterState:
    """Construct default FilterState selecting the entire workforce."""
    return FilterState(
        departments=tuple(_ordered_unique(df["department"])),
        job_roles=tuple(_ordered_unique(df["job_role"])),
        genders=tuple(_ordered_unique(df["gender"])),
        overtime="All",
        age_groups=tuple(_ordered_unique(df["age_group"], AGE_GROUP_ORDER)),
        tenure_bands=tuple(_ordered_unique(df["tenure_band"], TENURE_BAND_ORDER)),
    )


def apply_filters(df: pd.DataFrame, state: FilterState) -> pd.DataFrame:
    """Apply all global filters consistently without altering column schemas."""
    if df.empty:
        return df.copy()

    mask = (
        df["department"].isin(state.departments)
        & df["job_role"].isin(state.job_roles)
        & df["gender"].isin(state.genders)
        & df["age_group"].isin(state.age_groups)
        & df["tenure_band"].isin(state.tenure_bands)
    )
    if state.overtime in {"Yes", "No"}:
        mask = mask & (df["over_time"] == state.overtime)

    return df.loc[mask].copy()


def has_active_filters(df: pd.DataFrame, state: FilterState) -> bool:
    """Return True if any global filter narrows the dataset below full capacity."""
    defaults = default_filter_state(df)
    return (
        set(state.departments) != set(defaults.departments)
        or set(state.job_roles) != set(defaults.job_roles)
        or set(state.genders) != set(defaults.genders)
        or state.overtime != "All"
        or set(state.age_groups) != set(defaults.age_groups)
        or set(state.tenure_bands) != set(defaults.tenure_bands)
    )


def reset_filter_session_state(df: pd.DataFrame) -> None:
    """Reset all sidebar filter session keys back to full-workforce defaults."""
    defaults = default_filter_state(df)
    st.session_state[_FILTER_KEYS["departments"]] = list(defaults.departments)
    st.session_state[_FILTER_KEYS["job_roles"]] = list(defaults.job_roles)
    st.session_state[_FILTER_KEYS["genders"]] = list(defaults.genders)
    st.session_state[_FILTER_KEYS["overtime"]] = defaults.overtime
    st.session_state[_FILTER_KEYS["age_groups"]] = list(defaults.age_groups)
    st.session_state[_FILTER_KEYS["tenure_bands"]] = list(defaults.tenure_bands)


def _ensure_filter_session_defaults(df: pd.DataFrame) -> None:
    """Initialize sidebar session state keys on first run."""
    defaults = default_filter_state(df)
    mapping = {
        _FILTER_KEYS["departments"]: list(defaults.departments),
        _FILTER_KEYS["job_roles"]: list(defaults.job_roles),
        _FILTER_KEYS["genders"]: list(defaults.genders),
        _FILTER_KEYS["overtime"]: defaults.overtime,
        _FILTER_KEYS["age_groups"]: list(defaults.age_groups),
        _FILTER_KEYS["tenure_bands"]: list(defaults.tenure_bands),
    }
    for key, default_val in mapping.items():
        if key not in st.session_state:
            st.session_state[key] = default_val


def render_sidebar_navigation_and_filters(
    df: pd.DataFrame,
    data_result: DashboardDataResult,
) -> tuple[str, pd.DataFrame, FilterState]:
    """Render shared sidebar navigation, global filters, and source/count status."""
    _ensure_filter_session_defaults(df)

    all_depts = _ordered_unique(df["department"])
    all_genders = _ordered_unique(df["gender"])
    all_ages = _ordered_unique(df["age_group"], AGE_GROUP_ORDER)
    all_tenures = _ordered_unique(df["tenure_band"], TENURE_BAND_ORDER)

    with st.sidebar:
        st.markdown(
            """
            <div class="hr-brand-block">
                <div class="hr-brand-title">Workforce Insights</div>
                <div class="hr-brand-subtitle">HR Analytics · Synthetic Snapshot</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown('<div class="hr-sidebar-label">Navigation</div>', unsafe_allow_html=True)
        selected_page = st.radio(
            "Navigation",
            options=list(PAGES),
            key="hr_nav_page",
            label_visibility="collapsed",
        )

        st.markdown("---")
        st.markdown('<div class="hr-sidebar-label">Global Filters</div>', unsafe_allow_html=True)

        selected_depts = st.multiselect(
            "Department",
            options=all_depts,
            key=_FILTER_KEYS["departments"],
        )

        available_roles = get_available_job_roles(df, selected_depts)
        current_roles = [
            r for r in st.session_state.get(_FILTER_KEYS["job_roles"], []) if r in available_roles
        ]
        if not current_roles and available_roles and set(selected_depts) == set(all_depts):
            current_roles = list(available_roles)
        st.session_state[_FILTER_KEYS["job_roles"]] = current_roles

        selected_roles = st.multiselect(
            "Job Role",
            options=available_roles,
            key=_FILTER_KEYS["job_roles"],
        )

        selected_genders = st.multiselect(
            "Gender",
            options=all_genders,
            key=_FILTER_KEYS["genders"],
        )

        selected_overtime = st.selectbox(
            "Overtime",
            options=["All", "Yes", "No"],
            key=_FILTER_KEYS["overtime"],
        )

        selected_ages = st.multiselect(
            "Age Group",
            options=all_ages,
            key=_FILTER_KEYS["age_groups"],
        )

        selected_tenures = st.multiselect(
            "Tenure Band",
            options=all_tenures,
            key=_FILTER_KEYS["tenure_bands"],
        )

        st.button(
            "Reset Filters",
            on_click=reset_filter_session_state,
            args=(df,),
            width="stretch",
        )

        state = FilterState(
            departments=tuple(selected_depts),
            job_roles=tuple(selected_roles),
            genders=tuple(selected_genders),
            overtime=selected_overtime,
            age_groups=tuple(selected_ages),
            tenure_bands=tuple(selected_tenures),
        )
        filtered_df = apply_filters(df, state)

        st.markdown("---")
        source_badge_cls = "hr-badge-amber" if data_result.is_fallback else "hr-badge-green"
        st.markdown(
            f"""
            <div class="hr-sidebar-status">
                <div class="hr-status-row">
                    <span class="hr-badge {source_badge_cls}">{data_result.source_label}</span>
                </div>
                <div class="hr-count-summary">
                    Representing <strong>{len(filtered_df):,}</strong> of <strong>{len(df):,}</strong> employee records
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if data_result.is_fallback and data_result.fallback_reason:
            st.caption("PostgreSQL unavailable; running on local cleaned CSV fallback.")

    return selected_page, filtered_df, state

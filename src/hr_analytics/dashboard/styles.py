"""Light-first executive SaaS styling and reusable UI card/header components."""

import html

import streamlit as st

PALETTE = {
    "bg": "#F8FAFC",
    "card": "#FFFFFF",
    "sidebar": "#F1F5F9",
    "border": "#E2E8F0",
    "text": "#0F172A",
    "subtext": "#475569",
    "muted": "#64748B",
    "primary": "#2563EB",
    "attrition": "#E11D48",
    "positive": "#059669",
    "warning": "#D97706",
    "neutral": "#CBD5E1",
}


def inject_dashboard_styles() -> None:
    """Inject clean executive SaaS typography, card surfaces, and layout spacing."""
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

        html, body, [class*="css"] {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            color: {PALETTE["text"]};
        }}

        .stApp {{
            background-color: {PALETTE["bg"]};
        }}

        [data-testid="stSidebar"] {{
            background-color: {PALETTE["sidebar"]};
            border-right: 1px solid {PALETTE["border"]};
        }}

        .block-container {{
            padding-top: 1.75rem;
            padding-bottom: 2.5rem;
            max-width: 1360px;
        }}

        /* Hide redundant Streamlit deploy button & footer while preserving sidebar toggle */
        [data-testid="stToolbarActions"],
        #MainMenu,
        footer {{
            visibility: hidden;
        }}

        .hr-brand-block {{
            padding: 0.25rem 0 0.75rem 0;
            border-bottom: 1px solid {PALETTE["border"]};
            margin-bottom: 0.85rem;
        }}
        .hr-brand-title {{
            font-size: 1.15rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            color: {PALETTE["text"]};
        }}
        .hr-brand-subtitle {{
            font-size: 0.78rem;
            color: {PALETTE["subtext"]};
            margin-top: 0.15rem;
        }}

        .hr-sidebar-label {{
            font-size: 0.72rem;
            font-weight: 700;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: {PALETTE["muted"]};
            margin-bottom: 0.4rem;
        }}

        .hr-sidebar-status {{
            background: {PALETTE["card"]};
            border: 1px solid {PALETTE["border"]};
            border-radius: 10px;
            padding: 0.75rem 0.85rem;
        }}
        .hr-status-row {{
            margin-bottom: 0.45rem;
        }}
        .hr-badge {{
            display: inline-block;
            font-size: 0.72rem;
            font-weight: 600;
            padding: 0.18rem 0.55rem;
            border-radius: 999px;
        }}
        .hr-badge-green {{
            background: #ECFDF5;
            color: #065F46;
            border: 1px solid #A7F3D0;
        }}
        .hr-badge-amber {{
            background: #FFFBEB;
            color: #92400E;
            border: 1px solid #FDE68A;
        }}
        .hr-badge-blue {{
            background: #EFF6FF;
            color: #1D4ED8;
            border: 1px solid #BFDBFE;
        }}
        .hr-count-summary {{
            font-size: 0.80rem;
            color: {PALETTE["subtext"]};
        }}

        /* Page header */
        .hr-page-header {{
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            align-items: flex-end;
            gap: 0.75rem;
            margin-bottom: 1.1rem;
            padding-bottom: 0.85rem;
            border-bottom: 1px solid {PALETTE["border"]};
        }}
        .hr-page-title {{
            font-size: 1.6rem;
            font-weight: 700;
            letter-spacing: -0.025em;
            color: {PALETTE["text"]};
            margin: 0;
            line-height: 1.2;
        }}
        .hr-page-subtitle {{
            font-size: 0.92rem;
            color: {PALETTE["subtext"]};
            margin-top: 0.25rem;
        }}

        /* KPI cards */
        .hr-kpi-card {{
            background: {PALETTE["card"]};
            border: 1px solid {PALETTE["border"]};
            border-radius: 12px;
            padding: 1rem 1.15rem;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
            height: 100%;
        }}
        .hr-kpi-accent-primary {{ border-top: 3px solid {PALETTE["primary"]}; }}
        .hr-kpi-accent-attrition {{ border-top: 3px solid {PALETTE["attrition"]}; }}
        .hr-kpi-accent-positive {{ border-top: 3px solid {PALETTE["positive"]}; }}
        .hr-kpi-accent-warning {{ border-top: 3px solid {PALETTE["warning"]}; }}
        .hr-kpi-accent-neutral {{ border-top: 3px solid {PALETTE["neutral"]}; }}

        .hr-kpi-label {{
            font-size: 0.73rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            color: {PALETTE["muted"]};
            margin-bottom: 0.35rem;
        }}
        .hr-kpi-value {{
            font-size: 1.65rem;
            font-weight: 700;
            font-variant-numeric: tabular-nums;
            color: {PALETTE["text"]};
            line-height: 1.15;
            margin-bottom: 0.35rem;
        }}
        .hr-kpi-sub {{
            font-size: 0.78rem;
            color: {PALETTE["subtext"]};
        }}

        /* Section headers & insight callout */
        .hr-section-title {{
            font-size: 1.05rem;
            font-weight: 600;
            color: {PALETTE["text"]};
            margin: 1.25rem 0 0.5rem 0;
        }}
        .hr-insights-card {{
            background: {PALETTE["card"]};
            border: 1px solid {PALETTE["border"]};
            border-left: 4px solid {PALETTE["primary"]};
            border-radius: 10px;
            padding: 1rem 1.2rem;
            margin-top: 0.75rem;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
        }}
        .hr-insights-title {{
            font-size: 0.88rem;
            font-weight: 700;
            color: {PALETTE["text"]};
            margin-bottom: 0.45rem;
        }}
        .hr-insights-list {{
            margin: 0;
            padding-left: 1.15rem;
            color: {PALETTE["subtext"]};
            font-size: 0.88rem;
            line-height: 1.55;
        }}
        .hr-insights-list li {{
            margin-bottom: 0.28rem;
        }}
        .hr-callout-note {{
            background: #EFF6FF;
            border: 1px solid #BFDBFE;
            border-radius: 10px;
            padding: 0.8rem 1rem;
            font-size: 0.86rem;
            color: #1E3A8A;
            margin: 0.5rem 0 0.9rem 0;
        }}

        /* Plotly chart wrapper look */
        [data-testid="stPlotlyChart"] {{
            background: {PALETTE["card"]};
            border: 1px solid {PALETTE["border"]};
            border-radius: 12px;
            padding: 0.5rem 0.65rem 0.25rem 0.65rem;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(
    title: str,
    subtitle: str,
    filtered_count: int,
    total_count: int,
    active_filters: bool,
) -> None:
    """Render a clean executive page header with active sample-size context."""
    pill_cls = "hr-badge-amber" if active_filters else "hr-badge-blue"
    pill_text = (
        f"Filtered: {filtered_count:,} / {total_count:,} employees"
        if active_filters
        else f"Full Snapshot: {total_count:,} employees"
    )
    st.markdown(
        f"""
        <div class="hr-page-header">
            <div>
                <h1 class="hr-page-title">{html.escape(title)}</h1>
                <div class="hr-page-subtitle">{html.escape(subtitle)}</div>
            </div>
            <div>
                <span class="hr-badge {pill_cls}">{html.escape(pill_text)}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_row(cards: list[dict[str, str]]) -> None:
    """Render a responsive row of styled KPI cards."""
    if not cards:
        return
    cols = st.columns(len(cards), gap="medium")
    for col, card in zip(cols, cards):
        accent = card.get("accent", "neutral")
        label = html.escape(str(card["label"]))
        value = html.escape(str(card["value"]))
        subtitle = html.escape(str(card.get("subtitle", "")))
        with col:
            st.markdown(
                f"""
                <div class="hr-kpi-card hr-kpi-accent-{accent}">
                    <div class="hr-kpi-label">{label}</div>
                    <div class="hr-kpi-value">{value}</div>
                    <div class="hr-kpi-sub">{subtitle}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_insights_panel(title: str, insights: list[str]) -> None:
    """Render a structured executive insight callout panel."""
    if not insights:
        return
    items_html = "".join(f"<li>{html.escape(line)}</li>" for line in insights)
    st.markdown(
        f"""
        <div class="hr-insights-card">
            <div class="hr-insights-title">{html.escape(title)}</div>
            <ul class="hr-insights-list">{items_html}</ul>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_empty_state(
    message: str = "No employee records match the current sidebar filter selection.",
) -> None:
    """Render a thoughtful empty state when filters produce zero matching records."""
    st.warning(
        f"{message} Try expanding one or more selections or click **Reset Filters** in the sidebar."
    )


def render_methodology_footer() -> None:
    """Render a discreet methodology & data-limitations panel on every page."""
    with st.expander("Data Scope, Metric Definitions & Analytical Limitations", expanded=False):
        st.markdown(
            """
- **Synthetic Snapshot:** Derived from IBM's fictional HR Analytics sample dataset (`1,470` cross-sectional records). It does not represent real IBM employees or historical timelines.
- **Snapshot Attrition Proportion:** Calculated strictly as `employees_left / total_employees_in_group × 100`. Because the dataset lacks hire and exit dates, this metric is **not** an annualized turnover rate.
- **Group Rate vs. Exit Share:** Within-group attrition proportion measures turnover intensity inside a group, whereas share of departures measures what percentage of all exits came from that group.
- **Unspecified Currency:** `MonthlyIncome` values have no confirmed currency code in the source dataset and are displayed in raw numeric units without currency symbols.
- **Aggregate & Non-Causal Scope:** Patterns represent statistical associations only—never proof of causation—and are intended strictly for aggregate workforce diagnostics, not individual employee scoring.
            """
        )

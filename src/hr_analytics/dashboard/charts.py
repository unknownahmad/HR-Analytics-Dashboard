"""Reusable Plotly chart builders with cohesive SaaS executive styling."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from hr_analytics.dashboard.styles import PALETTE

PLOTLY_CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}

_WRAP_LABELS = {
    "Research & Development": "Research &<br>Development",
    "Human Resources": "Human<br>Resources",
    "Travel Frequently": "Travel<br>Frequently",
    "Travel Rarely": "Travel<br>Rarely",
    "Below College": "Below<br>College",
    "Very High": "Very<br>High",
}


def _wrap_label(label: str) -> str:
    """Wrap known multi-word category labels so x-axis ticks stay horizontal cleanly."""
    return _WRAP_LABELS.get(label, label)


def _apply_saas_layout(
    fig: go.Figure,
    title: str,
    subtitle: str = "",
    height: int = 380,
    show_legend: bool = True,
    top_margin: int | None = None,
    bottom_margin: int | None = None,
) -> go.Figure:
    """Apply uniform clean typography, spacing, and subtle gridlines to Plotly figures."""
    title_text = (
        f"<b>{title}</b><br><span style='font-size:12px;color:{PALETTE['subtext']};'>{subtitle}</span>"
        if subtitle
        else f"<b>{title}</b>"
    )
    if top_margin is None:
        if show_legend:
            top_margin = 104 if subtitle else 82
        else:
            top_margin = 78 if subtitle else 58
    if bottom_margin is None:
        bottom_margin = 48 if show_legend else 46

    fig.update_layout(
        title={
            "text": title_text,
            "x": 0.01,
            "xanchor": "left",
            "y": 0.96,
            "yanchor": "top",
            "yref": "container",
            "font": {"size": 15, "color": PALETTE["text"]},
        },
        font={"family": "Inter, -apple-system, sans-serif", "size": 12, "color": PALETTE["text"]},
        paper_bgcolor=PALETTE["card"],
        plot_bgcolor=PALETTE["card"],
        height=height,
        margin={"l": 24, "r": 28, "t": top_margin, "b": bottom_margin},
        showlegend=show_legend,
        legend={
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "left",
            "x": 0.0,
            "title_text": "",
            "bgcolor": "rgba(255,255,255,0)",
            "font": {"size": 11},
        },
        hoverlabel={"bgcolor": "#0F172A", "font": {"color": "#FFFFFF", "size": 12}},
    )
    fig.update_xaxes(
        showgrid=False,
        automargin=True,
        linecolor=PALETTE["border"],
        tickfont={"color": PALETTE["subtext"]},
        title_font={"color": PALETTE["subtext"], "size": 12},
    )
    fig.update_yaxes(
        gridcolor="#F1F5F9",
        automargin=True,
        zerolinecolor=PALETTE["border"],
        linecolor=PALETTE["border"],
        tickfont={"color": PALETTE["subtext"]},
        title_font={"color": PALETTE["subtext"], "size": 12},
    )
    return fig


def chart_department_headcount(dept_df: pd.DataFrame) -> go.Figure:
    """Horizontal bar chart of total employee records by department."""
    ordered = dept_df.sort_values("total_employees", ascending=True).copy()
    total = max(int(ordered["total_employees"].sum()), 1)
    ordered["share_pct"] = (100.0 * ordered["total_employees"] / total).round(1)
    max_emp = float(ordered["total_employees"].max()) if not ordered.empty else 10.0

    fig = go.Figure(
        go.Bar(
            x=ordered["total_employees"],
            y=ordered["group"].astype(str),
            orientation="h",
            marker_color=PALETTE["primary"],
            text=[f"{int(n):,} ({s:.1f}%)" for n, s in zip(ordered["total_employees"], ordered["share_pct"])],
            textposition="outside",
            textfont={"size": 11, "color": PALETTE["text"]},
            cliponaxis=False,
            hovertemplate="<b>%{y}</b><br>Employees: %{x:,}<br>Share: %{customdata:.1f}%<extra></extra>",
            customdata=ordered["share_pct"],
        )
    )
    fig.update_layout(bargap=0.32)
    fig.update_xaxes(title_text="Employees (count)", range=[0, max(max_emp * 1.38, 10.0)])
    fig.update_yaxes(title_text="")
    return _apply_saas_layout(
        fig,
        "Workforce Distribution by Department",
        "Total employee records in current selection",
        height=340,
        show_legend=False,
    )


def chart_attrition_split(active_count: int, left_count: int) -> go.Figure:
    """Donut chart showing Active vs. Departed employee split."""
    total = max(active_count + left_count, 1)
    fig = go.Figure(
        go.Pie(
            labels=["Active (No)", "Departed (Yes)"],
            values=[active_count, left_count],
            hole=0.60,
            domain={"x": [0.05, 0.95], "y": [0.02, 0.90]},
            marker={"colors": [PALETTE["primary"], PALETTE["attrition"]], "line": {"color": "#FFFFFF", "width": 2}},
            textinfo="label+percent",
            textfont={"size": 12},
            hovertemplate="<b>%{label}</b><br>Count: %{value:,}<br>Share: %{percent}<extra></extra>",
            sort=False,
        )
    )
    fig.add_annotation(
        x=0.5,
        y=0.46,
        xref="paper",
        yref="paper",
        text=f"<b>{100.0 * left_count / total:.1f}%</b><br><span style='font-size:11px;'>Snapshot<br>Attrition</span>",
        showarrow=False,
        font={"size": 15, "color": PALETTE["text"]},
    )
    fig = _apply_saas_layout(
        fig,
        "Attrition Distribution",
        "Active vs. departed records in snapshot",
        height=340,
        show_legend=False,
        top_margin=82,
        bottom_margin=24,
    )
    fig.update_layout(margin={"l": 20, "r": 20, "t": 82, "b": 24})
    return fig


def chart_attrition_by_group(
    grouped_df: pd.DataFrame,
    title: str,
    subtitle: str,
    overall_pct: float,
    horizontal: bool = True,
    show_ci: bool = False,
    height: int = 390,
) -> go.Figure:
    """Bar chart of within-group Snapshot Attrition Proportion (%) with unobstructed CI & labels."""
    plot_df = grouped_df.copy()
    if horizontal:
        plot_df = plot_df.sort_values("attrition_pct", ascending=True)

    raw_groups = plot_df["group"].astype(str).tolist()
    display_groups = raw_groups if horizontal else [_wrap_label(g) for g in raw_groups]

    colors = [
        PALETTE["attrition"] if pct > overall_pct else PALETTE["primary"]
        for pct in plot_df["attrition_pct"]
    ]
    customdata = list(
        zip(
            plot_df["employees_left"],
            plot_df["total_employees"],
            plot_df["share_of_departures_pct"],
            plot_df["ci_lower_pct"],
            plot_df["ci_upper_pct"],
            raw_groups,
        )
    )
    hover = (
        "<b>%{customdata[5]}</b><br>"
        + ("Snapshot Attrition: %{x:.2f}%<br>" if horizontal else "Snapshot Attrition: %{y:.2f}%<br>")
        + "Left / Total: %{customdata[0]:,} / %{customdata[1]:,}<br>"
        + "Share of All Exits: %{customdata[2]:.1f}%<br>"
        + "95% Wilson CI: %{customdata[3]:.1f}%–%{customdata[4]:.1f}%<extra></extra>"
    )

    err_kwargs: dict = {}
    if show_ci and not plot_df.empty:
        err_dict = {
            "type": "data",
            "symmetric": False,
            "array": (plot_df["ci_upper_pct"] - plot_df["attrition_pct"]).clip(lower=0).tolist(),
            "arrayminus": (plot_df["attrition_pct"] - plot_df["ci_lower_pct"]).clip(lower=0).tolist(),
            "color": "#64748B",
            "thickness": 1.4,
            "width": 3,
        }
        err_kwargs["error_x" if horizontal else "error_y"] = err_dict

    if plot_df.empty:
        max_val = max(overall_pct, 10.0)
    elif show_ci:
        max_val = max(float(plot_df["ci_upper_pct"].max()), overall_pct, 10.0)
    else:
        max_val = max(float(plot_df["attrition_pct"].max()), overall_pct, 10.0)

    pad = max_val * 0.03
    labels_pct = [f"{p:.1f}%" for p in plot_df["attrition_pct"]]

    bar_text_kwargs: dict = {}
    if not show_ci:
        bar_text_kwargs = {
            "text": labels_pct,
            "textposition": "outside",
            "textfont": {"size": 11, "color": PALETTE["text"]},
            "cliponaxis": False,
        }

    fig = go.Figure()
    if horizontal:
        fig.add_trace(
            go.Bar(
                x=plot_df["attrition_pct"],
                y=display_groups,
                orientation="h",
                marker_color=colors,
                customdata=customdata,
                hovertemplate=hover,
                **bar_text_kwargs,
                **err_kwargs,
            )
        )
        if show_ci and not plot_df.empty:
            for grp, ci_up, pct_lbl in zip(display_groups, plot_df["ci_upper_pct"], labels_pct):
                fig.add_annotation(
                    x=float(ci_up) + pad,
                    y=grp,
                    text=pct_lbl,
                    xanchor="left",
                    yanchor="middle",
                    showarrow=False,
                    font={"size": 11, "color": PALETTE["text"]},
                    bgcolor="rgba(255,255,255,0.92)",
                    borderpad=1.5,
                )
        fig.update_layout(bargap=0.28)
        fig.update_xaxes(title_text="Attrition Proportion (%)", range=[0, max_val * 1.28])
        fig.update_yaxes(title_text="")
        fig.add_vline(
            x=overall_pct,
            line_dash="dash",
            line_color=PALETTE["warning"],
            line_width=1.6,
            layer="below",
        )
    else:
        fig.add_trace(
            go.Bar(
                x=display_groups,
                y=plot_df["attrition_pct"],
                marker_color=colors,
                customdata=customdata,
                hovertemplate=hover,
                **bar_text_kwargs,
                **err_kwargs,
            )
        )
        if show_ci and not plot_df.empty:
            for grp, ci_up, pct_lbl in zip(display_groups, plot_df["ci_upper_pct"], labels_pct):
                fig.add_annotation(
                    x=grp,
                    y=float(ci_up) + pad,
                    text=pct_lbl,
                    xanchor="center",
                    yanchor="bottom",
                    showarrow=False,
                    font={"size": 11, "color": PALETTE["text"]},
                    bgcolor="rgba(255,255,255,0.92)",
                    borderpad=1.5,
                )
        fig.update_layout(bargap=0.30)
        fig.update_yaxes(title_text="Attrition Proportion (%)", range=[0, max_val * 1.30])
        fig.update_xaxes(title_text="", tickangle=0)
        fig.add_hline(
            y=overall_pct,
            line_dash="dash",
            line_color=PALETTE["warning"],
            line_width=1.6,
            layer="below",
        )

    fig.add_annotation(
        x=1.0,
        y=1.03,
        xref="paper",
        yref="paper",
        xanchor="right",
        yanchor="bottom",
        showarrow=False,
        font={"size": 11, "color": PALETTE["subtext"]},
        text=f"<span style='color:{PALETTE['warning']};font-weight:700;'>---</span> Org baseline: <b>{overall_pct:.1f}%</b>",
    )

    fig = _apply_saas_layout(
        fig,
        title,
        subtitle,
        height=height,
        show_legend=False,
        top_margin=88 if subtitle else 68,
    )
    fig.update_layout(margin={"l": 24, "r": 36, "t": 88 if subtitle else 68, "b": 46})
    return fig


def chart_attrition_rate_vs_exit_share(dept_df: pd.DataFrame, overall_pct: float) -> go.Figure:
    """Grouped bar chart contrasting group attrition proportion vs. share of all exits."""
    plot_df = dept_df.sort_values("attrition_pct", ascending=True)
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Attrition %",
            y=plot_df["group"].astype(str),
            x=plot_df["attrition_pct"],
            orientation="h",
            marker_color=PALETTE["attrition"],
            text=[f"{v:.1f}%" for v in plot_df["attrition_pct"]],
            textposition="outside",
            textfont={"size": 11, "color": PALETTE["text"]},
            cliponaxis=False,
            hovertemplate="<b>%{y}</b><br>Group Attrition: %{x:.2f}%<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Exit Share %",
            y=plot_df["group"].astype(str),
            x=plot_df["share_of_departures_pct"],
            orientation="h",
            marker_color="#475569",
            text=[f"{v:.1f}%" for v in plot_df["share_of_departures_pct"]],
            textposition="outside",
            textfont={"size": 11, "color": PALETTE["text"]},
            cliponaxis=False,
            hovertemplate="<b>%{y}</b><br>Share of All Exits: %{x:.2f}%<extra></extra>",
        )
    )
    fig.add_vline(
        x=overall_pct,
        line_dash="dash",
        line_color=PALETTE["warning"],
        line_width=1.6,
        layer="below",
    )
    max_x = (
        max(float(plot_df["attrition_pct"].max()), float(plot_df["share_of_departures_pct"].max()), overall_pct, 10.0)
        if not plot_df.empty
        else 10.0
    )
    fig.update_layout(barmode="group", bargap=0.28, bargroupgap=0.10)
    fig.update_xaxes(title_text="Percentage (%)", range=[0, max_x * 1.28])
    fig.update_yaxes(title_text="")
    return _apply_saas_layout(
        fig,
        "Attrition Rate vs. Exit Share by Dept",
        f"Within-group % vs. exit volume (dashed line = {overall_pct:.1f}% baseline)",
        height=450,
        top_margin=104,
    )


def chart_job_level_composition(df: pd.DataFrame) -> go.Figure:
    """Stacked bar chart showing Active vs. Departed headcount by Job Level."""
    counts = (
        df.groupby(["job_level", "attrition"], observed=True)
        .size()
        .reset_index(name="count")
    )
    counts["job_level_label"] = "Level " + counts["job_level"].astype(str)
    fig = px.bar(
        counts,
        x="job_level_label",
        y="count",
        color="attrition",
        barmode="stack",
        color_discrete_map={"No": PALETTE["primary"], "Yes": PALETTE["attrition"]},
        category_orders={"attrition": ["No", "Yes"], "job_level_label": [f"Level {i}" for i in sorted(df["job_level"].unique())]},
        labels={"job_level_label": "Job Level", "count": "Employees (count)", "attrition": "Attrition"},
    )
    fig.update_layout(bargap=0.28)
    fig.update_xaxes(tickangle=0)
    return _apply_saas_layout(
        fig,
        "Workforce Composition by Job Level",
        "Active vs. departed employee count across seniority levels",
        height=370,
    )


def chart_dept_overtime_heatmap(dept_ot_df: pd.DataFrame) -> go.Figure:
    """Heatmap of Snapshot Attrition Proportion across Department x Overtime."""
    pivot = dept_ot_df.pivot(index="department", columns="over_time", values="attrition_pct")
    ordered_cols = [c for c in ["No", "Yes"] if c in pivot.columns]
    pivot = pivot[ordered_cols]

    text_vals = [[f"{val:.1f}%" if pd.notna(val) else "—" for val in row] for row in pivot.values]
    fig = go.Figure(
        go.Heatmap(
            z=pivot.values,
            x=[f"Overtime: {c}" for c in ordered_cols],
            y=pivot.index.tolist(),
            text=text_vals,
            texttemplate="%{text}",
            textfont={"size": 12},
            colorscale=[[0.0, "#EFF6FF"], [0.5, "#FDBA74"], [1.0, "#E11D48"]],
            colorbar={"title": {"text": "Attrition %", "side": "right"}, "thickness": 14},
            hovertemplate="<b>%{y}</b><br>%{x}<br>Snapshot Attrition: %{z:.2f}%<extra></extra>",
        )
    )
    fig.update_xaxes(tickangle=0)
    fig.update_yaxes(title_text="")
    return _apply_saas_layout(
        fig,
        "Department × Overtime Attrition Heatmap",
        "Snapshot attrition proportion (%) by department and overtime status",
        height=370,
        show_legend=False,
    )


def chart_salary_by_group(
    salary_df: pd.DataFrame,
    title: str,
    subtitle: str,
    horizontal: bool = False,
    height: int = 390,
) -> go.Figure:
    """Grouped bar chart comparing Average and Median Monthly Income (no currency symbol)."""
    plot_df = salary_df.sort_values("median_monthly_income", ascending=horizontal)
    raw_groups = plot_df["group"].astype(str).tolist()
    display_groups = raw_groups if horizontal else [_wrap_label(g) for g in raw_groups]

    fig = go.Figure()
    if horizontal:
        fig.add_trace(
            go.Bar(
                name="Median Income",
                y=display_groups,
                x=plot_df["median_monthly_income"],
                orientation="h",
                marker_color=PALETTE["primary"],
                customdata=raw_groups,
                hovertemplate="<b>%{customdata}</b><br>Median: %{x:,.0f} units<extra></extra>",
            )
        )
        fig.add_trace(
            go.Bar(
                name="Average Income",
                y=display_groups,
                x=plot_df["avg_monthly_income"],
                orientation="h",
                marker_color=PALETTE["neutral"],
                customdata=raw_groups,
                hovertemplate="<b>%{customdata}</b><br>Mean: %{x:,.0f} units<extra></extra>",
            )
        )
        fig.update_layout(barmode="group", bargap=0.24, bargroupgap=0.10)
        fig.update_xaxes(title_text="Monthly Income (unspecified units)")
        fig.update_yaxes(title_text="")
    else:
        max_y = (
            max(
                float(plot_df["median_monthly_income"].max()),
                float(plot_df["avg_monthly_income"].max()),
                1000.0,
            )
            if not plot_df.empty
            else 1000.0
        )
        fig.add_trace(
            go.Bar(
                name="Median Income",
                x=display_groups,
                y=plot_df["median_monthly_income"],
                marker_color=PALETTE["primary"],
                text=[f"{v:,.0f}" for v in plot_df["median_monthly_income"]],
                textposition="outside",
                textfont={"size": 10, "color": PALETTE["text"]},
                textangle=0,
                constraintext="none",
                cliponaxis=False,
                customdata=raw_groups,
                hovertemplate="<b>%{customdata}</b><br>Median: %{y:,.0f} units<extra></extra>",
            )
        )
        fig.add_trace(
            go.Bar(
                name="Average Income",
                x=display_groups,
                y=plot_df["avg_monthly_income"],
                marker_color=PALETTE["neutral"],
                text=[f"{v:,.0f}" for v in plot_df["avg_monthly_income"]],
                textposition="outside",
                textfont={"size": 10, "color": PALETTE["text"]},
                textangle=0,
                constraintext="none",
                cliponaxis=False,
                customdata=raw_groups,
                hovertemplate="<b>%{customdata}</b><br>Mean: %{y:,.0f} units<extra></extra>",
            )
        )
        fig.update_layout(barmode="group", bargap=0.28, bargroupgap=0.12)
        fig.update_yaxes(title_text="Monthly Income (unspecified units)", range=[0, max_y * 1.22])
        fig.update_xaxes(title_text="", tickangle=0)

    return _apply_saas_layout(fig, title, subtitle, height=height)


def chart_salary_box_by_group(
    df: pd.DataFrame,
    group_col: str,
    title: str,
    subtitle: str,
    order: list | None = None,
    height: int = 390,
) -> go.Figure:
    """Box plot of MonthlyIncome spread across groups without currency symbols."""
    plot_df = df.copy()
    if group_col == "job_level":
        plot_df["_grp"] = "Level " + plot_df["job_level"].astype(str)
        grp_order = [f"Level {lvl}" for lvl in sorted(plot_df["job_level"].unique())]
    else:
        plot_df["_grp"] = plot_df[group_col].astype(str)
        grp_order = order

    fig = px.box(
        plot_df,
        x="_grp",
        y="monthly_income",
        category_orders={"_grp": grp_order} if grp_order else None,
        color_discrete_sequence=[PALETTE["primary"]],
        labels={"_grp": "", "monthly_income": "Monthly Income (unspecified units)"},
    )
    fig.update_xaxes(tickangle=0)
    return _apply_saas_layout(fig, title, subtitle, height=height, show_legend=False)


def chart_active_vs_left_income_distribution(df: pd.DataFrame) -> go.Figure:
    """Box plot comparison of overall MonthlyIncome for Active vs. Departed staff."""
    fig = px.box(
        df,
        x="attrition",
        y="monthly_income",
        color="attrition",
        category_orders={"attrition": ["No", "Yes"]},
        color_discrete_map={"No": PALETTE["primary"], "Yes": PALETTE["attrition"]},
        labels={"attrition": "Attrition Status", "monthly_income": "Monthly Income (unspecified units)"},
    )
    fig.update_xaxes(tickangle=0)
    return _apply_saas_layout(
        fig,
        "Overall Monthly Income: Active vs. Departed",
        "Unstratified spread across seniority tiers",
        height=410,
        show_legend=False,
    )


def chart_stratified_income_by_job_level(strat_df: pd.DataFrame) -> go.Figure:
    """Grouped bar comparing Active vs. Departed median income within each Job Level."""
    x_labels = [f"Level {int(lvl)}" for lvl in strat_df["job_level"]]
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Active (No)",
            x=x_labels,
            y=strat_df["stayed_median"],
            marker_color=PALETTE["primary"],
            text=[f"{v:,.0f}" if pd.notna(v) else "—" for v in strat_df["stayed_median"]],
            textposition="outside",
            textfont={"size": 9.5, "color": PALETTE["text"]},
            textangle=0,
            constraintext="none",
            cliponaxis=False,
            customdata=strat_df["stayed_n"],
            hovertemplate="<b>%{x} · Active</b><br>Median Income: %{y:,.0f} units<br>n = %{customdata:,}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Departed (Yes)",
            x=x_labels,
            y=strat_df["left_median"],
            marker_color=PALETTE["attrition"],
            text=[f"{v:,.0f}" if pd.notna(v) else "—" for v in strat_df["left_median"]],
            textposition="outside",
            textfont={"size": 9.5, "color": PALETTE["text"]},
            textangle=0,
            constraintext="none",
            cliponaxis=False,
            customdata=strat_df["left_n"],
            hovertemplate="<b>%{x} · Departed</b><br>Median Income: %{y:,.0f} units<br>n = %{customdata:,}<extra></extra>",
        )
    )
    max_y = max(
        float(strat_df["stayed_median"].fillna(0).max()) if not strat_df.empty else 0.0,
        float(strat_df["left_median"].fillna(0).max()) if not strat_df.empty else 0.0,
        1000.0,
    )
    fig.update_layout(barmode="group", bargap=0.18, bargroupgap=0.22)
    fig.update_yaxes(title_text="Median Monthly Income (unspecified units)", range=[0, max_y * 1.26])
    fig.update_xaxes(title_text="Job Level", tickangle=0)
    return _apply_saas_layout(
        fig,
        "Stratified Median Monthly Income by Job Level",
        "Comparing active and departed employees within identical seniority tiers",
        height=410,
    )


def chart_salary_histogram(df: pd.DataFrame) -> go.Figure:
    """Histogram of MonthlyIncome with mean and median markers (no currency symbol)."""
    series = df["monthly_income"].dropna()
    fig = px.histogram(
        df,
        x="monthly_income",
        nbins=30,
        color="attrition",
        barmode="overlay",
        category_orders={"attrition": ["No", "Yes"]},
        color_discrete_map={"No": PALETTE["primary"], "Yes": PALETTE["attrition"]},
        opacity=0.65,
        labels={"monthly_income": "Monthly Income (unspecified units)", "count": "Employees", "attrition": "Attrition"},
    )
    if not series.empty:
        med_val = float(series.median())
        mean_val = float(series.mean())
        fig.add_vline(
            x=med_val,
            line_color=PALETTE["positive"],
            line_width=2,
            annotation_text=f"Median {med_val:,.0f}",
            annotation_position="top left",
            annotation_xshift=-6,
            annotation_yshift=4,
            annotation_font_size=11,
        )
        fig.add_vline(
            x=mean_val,
            line_color=PALETTE["warning"],
            line_dash="dash",
            line_width=2,
            annotation_text=f"Mean {mean_val:,.0f}",
            annotation_position="top right",
            annotation_xshift=6,
            annotation_yshift=4,
            annotation_font_size=11,
        )
    fig.update_yaxes(title_text="Employees (count)")
    fig = _apply_saas_layout(
        fig,
        "Monthly Income Distribution",
        "Right-skewed compensation distribution across selected records",
        height=390,
    )
    fig.update_layout(margin={"l": 24, "r": 36, "t": 104, "b": 48})
    return fig


def chart_histogram_with_median(
    df: pd.DataFrame,
    col: str,
    title: str,
    subtitle: str,
    xlabel: str,
    nbins: int = 24,
) -> go.Figure:
    """Clean histogram with median vertical benchmark line."""
    series = df[col].dropna()
    fig = px.histogram(
        df,
        x=col,
        nbins=nbins,
        color_discrete_sequence=[PALETTE["primary"]],
        labels={col: xlabel},
    )
    if not series.empty:
        med = float(series.median())
        fig.add_vline(
            x=med,
            line_color=PALETTE["positive"],
            line_width=2,
            annotation_text=f"Median {med:.1f}",
            annotation_position="top right",
            annotation_xshift=6,
            annotation_yshift=4,
            annotation_font_size=11,
        )
    fig.update_yaxes(title_text="Employees (count)")
    return _apply_saas_layout(fig, title, subtitle, height=350, show_legend=False)


def chart_category_distribution(
    df: pd.DataFrame,
    col: str,
    title: str,
    subtitle: str,
    order: list[str] | None = None,
    horizontal: bool = False,
    color: str = PALETTE["primary"],
    height: int = 340,
) -> go.Figure:
    """Clean frequency and share bar chart for categorical workforce attributes."""
    counts = df[col].value_counts().reset_index()
    counts.columns = ["category", "count"]
    total = max(int(counts["count"].sum()), 1)
    counts["pct"] = (100.0 * counts["count"] / total).round(1)

    if order is not None:
        order_map = {v: i for i, v in enumerate(order)}
        counts["_s"] = counts["category"].astype(str).map(lambda x: order_map.get(x, 999))
        counts = counts.sort_values("_s").drop(columns=["_s"])
    elif horizontal:
        counts = counts.sort_values("count", ascending=True)

    raw_cats = counts["category"].astype(str).tolist()
    max_c = float(counts["count"].max()) if not counts.empty else 10.0

    if horizontal:
        fig = go.Figure(
            go.Bar(
                x=counts["count"],
                y=raw_cats,
                orientation="h",
                marker_color=color,
                text=[f"{int(c):,} ({p:.1f}%)" for c, p in zip(counts["count"], counts["pct"])],
                textposition="outside",
                textfont={"size": 11, "color": PALETTE["text"]},
                cliponaxis=False,
                customdata=list(zip(raw_cats, counts["pct"])),
                hovertemplate="<b>%{customdata[0]}</b><br>Count: %{x:,}<br>Share: %{customdata[1]:.1f}%<extra></extra>",
            )
        )
        fig.update_layout(bargap=0.28)
        fig.update_xaxes(title_text="Employees (count)", range=[0, max(max_c * 1.30, 10.0)])
        fig.update_yaxes(title_text="")
    else:
        display_cats = [_wrap_label(c) for c in raw_cats]
        compact_bars = len(counts) >= 4
        bar_labels = (
            [f"{p:.1f}%" for p in counts["pct"]]
            if compact_bars
            else [f"{int(c):,}<br>({p:.1f}%)" for c, p in zip(counts["count"], counts["pct"])]
        )
        fig = go.Figure(
            go.Bar(
                x=display_cats,
                y=counts["count"],
                marker_color=color,
                text=bar_labels,
                textposition="outside",
                textfont={"size": 10 if compact_bars else 11, "color": PALETTE["text"]},
                textangle=0,
                constraintext="none",
                cliponaxis=False,
                customdata=list(zip(raw_cats, counts["pct"])),
                hovertemplate="<b>%{customdata[0]}</b><br>Count: %{y:,}<br>Share: %{customdata[1]:.1f}%<extra></extra>",
            )
        )
        fig.update_layout(bargap=0.28)
        fig.update_yaxes(title_text="Employees (count)", range=[0, max(max_c * 1.32, 10.0)])
        fig.update_xaxes(title_text="", tickangle=0)

    return _apply_saas_layout(fig, title, subtitle, height=height, show_legend=False)


def chart_dept_role_composition(df: pd.DataFrame) -> go.Figure:
    """Stacked horizontal bar chart showing job role headcount across departments."""
    counts = (
        df.groupby(["job_role", "department"], observed=True)
        .size()
        .reset_index(name="count")
    )
    role_totals = counts.groupby("job_role")["count"].sum().sort_values(ascending=True).index.tolist()
    fig = px.bar(
        counts,
        x="count",
        y="job_role",
        color="department",
        orientation="h",
        category_orders={"job_role": role_totals},
        color_discrete_sequence=[PALETTE["primary"], "#0D9488", PALETTE["warning"]],
        labels={"count": "Employees (count)", "job_role": "", "department": "Department"},
    )
    fig.update_layout(bargap=0.24)
    return _apply_saas_layout(
        fig,
        "Department & Job Role Composition",
        "Headcount breakdown by role and department (note: Manager spans all departments)",
        height=450,
    )

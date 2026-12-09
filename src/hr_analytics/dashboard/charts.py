"""Reusable Plotly chart builders with cohesive SaaS executive styling."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from hr_analytics.dashboard.styles import PALETTE

PLOTLY_CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}


def _apply_saas_layout(
    fig: go.Figure,
    title: str,
    subtitle: str = "",
    height: int = 380,
    show_legend: bool = True,
) -> go.Figure:
    """Apply uniform clean typography, spacing, and subtle gridlines to Plotly figures."""
    title_text = (
        f"<b>{title}</b><br><span style='font-size:12px;color:{PALETTE['subtext']};'>{subtitle}</span>"
        if subtitle
        else f"<b>{title}</b>"
    )
    fig.update_layout(
        title={"text": title_text, "x": 0.01, "xanchor": "left", "font": {"size": 15, "color": PALETTE["text"]}},
        font={"family": "Inter, -apple-system, sans-serif", "size": 12, "color": PALETTE["text"]},
        paper_bgcolor=PALETTE["card"],
        plot_bgcolor=PALETTE["card"],
        height=height,
        margin={"l": 20, "r": 20, "t": 68 if subtitle else 52, "b": 36},
        showlegend=show_legend,
        legend={
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.01,
            "xanchor": "right",
            "x": 1.0,
            "bgcolor": "rgba(255,255,255,0)",
            "font": {"size": 11},
        },
        hoverlabel={"bgcolor": "#0F172A", "font": {"color": "#FFFFFF", "size": 12}},
    )
    fig.update_xaxes(
        showgrid=False,
        linecolor=PALETTE["border"],
        tickfont={"color": PALETTE["subtext"]},
        title_font={"color": PALETTE["subtext"], "size": 12},
    )
    fig.update_yaxes(
        gridcolor="#F1F5F9",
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

    fig = go.Figure(
        go.Bar(
            x=ordered["total_employees"],
            y=ordered["group"],
            orientation="h",
            marker_color=PALETTE["primary"],
            text=[f"{int(n):,} ({s:.1f}%)" for n, s in zip(ordered["total_employees"], ordered["share_pct"])],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="<b>%{y}</b><br>Employees: %{x:,}<br>Share: %{customdata:.1f}%<extra></extra>",
            customdata=ordered["share_pct"],
        )
    )
    fig.update_xaxes(title_text="Employees (count)", range=[0, ordered["total_employees"].max() * 1.25])
    fig.update_yaxes(title_text="")
    return _apply_saas_layout(
        fig,
        "Workforce Distribution by Department",
        "Total employee records in current selection",
        height=330,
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
            marker={"colors": [PALETTE["primary"], PALETTE["attrition"]], "line": {"color": "#FFFFFF", "width": 2}},
            textinfo="label+percent",
            hovertemplate="<b>%{label}</b><br>Count: %{value:,}<br>Share: %{percent}<extra></extra>",
            sort=False,
        )
    )
    fig.add_annotation(
        text=f"<b>{100.0 * left_count / total:.1f}%</b><br><span style='font-size:11px;'>Snapshot<br>Attrition</span>",
        showarrow=False,
        font={"size": 15, "color": PALETTE["text"]},
    )
    return _apply_saas_layout(
        fig,
        "Attrition Distribution",
        "Active vs. departed records in snapshot",
        height=330,
        show_legend=False,
    )


def chart_attrition_by_group(
    grouped_df: pd.DataFrame,
    title: str,
    subtitle: str,
    overall_pct: float,
    horizontal: bool = True,
    show_ci: bool = False,
    height: int = 390,
) -> go.Figure:
    """Bar chart of within-group Snapshot Attrition Proportion (%) with org benchmark."""
    plot_df = grouped_df.copy()
    if horizontal:
        plot_df = plot_df.sort_values("attrition_pct", ascending=True)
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
        )
    )
    hover = (
        "<b>%{y}</b><br>Snapshot Attrition: %{x:.2f}%<br>"
        if horizontal
        else "<b>%{x}</b><br>Snapshot Attrition: %{y:.2f}%<br>"
    ) + (
        "Left / Total: %{customdata[0]:,} / %{customdata[1]:,}<br>"
        "Share of All Exits: %{customdata[2]:.1f}%<br>"
        "95% Wilson CI: %{customdata[3]:.1f}%–%{customdata[4]:.1f}%<extra></extra>"
    )

    err_kwargs: dict = {}
    if show_ci and not plot_df.empty:
        err_dict = {
            "type": "data",
            "symmetric": False,
            "array": (plot_df["ci_upper_pct"] - plot_df["attrition_pct"]).clip(lower=0).tolist(),
            "arrayminus": (plot_df["attrition_pct"] - plot_df["ci_lower_pct"]).clip(lower=0).tolist(),
            "color": "#64748B",
            "thickness": 1.3,
            "width": 3,
        }
        err_kwargs["error_x" if horizontal else "error_y"] = err_dict

    if horizontal:
        trace = go.Bar(
            x=plot_df["attrition_pct"],
            y=plot_df["group"].astype(str),
            orientation="h",
            marker_color=colors,
            text=[f"{p:.1f}% ({int(l)}/{int(t)})" for p, l, t in zip(plot_df["attrition_pct"], plot_df["employees_left"], plot_df["total_employees"])],
            textposition="outside",
            cliponaxis=False,
            customdata=customdata,
            hovertemplate=hover,
            **err_kwargs,
        )
        fig = go.Figure(trace)
        max_x = max(float(plot_df["ci_upper_pct"].max() if show_ci else plot_df["attrition_pct"].max()), overall_pct, 10.0)
        fig.update_xaxes(title_text="Snapshot Attrition Proportion (%)", range=[0, max_x * 1.28])
        fig.update_yaxes(title_text="")
        fig.add_vline(
            x=overall_pct,
            line_dash="dash",
            line_color=PALETTE["warning"],
            annotation_text=f"Baseline {overall_pct:.1f}%",
            annotation_position="top right",
        )
    else:
        trace = go.Bar(
            x=plot_df["group"].astype(str),
            y=plot_df["attrition_pct"],
            marker_color=colors,
            text=[f"{p:.1f}%<br>({int(l)}/{int(t)})" for p, l, t in zip(plot_df["attrition_pct"], plot_df["employees_left"], plot_df["total_employees"])],
            textposition="outside",
            cliponaxis=False,
            customdata=customdata,
            hovertemplate=hover,
            **err_kwargs,
        )
        fig = go.Figure(trace)
        max_y = max(float(plot_df["ci_upper_pct"].max() if show_ci else plot_df["attrition_pct"].max()), overall_pct, 10.0)
        fig.update_yaxes(title_text="Snapshot Attrition Proportion (%)", range=[0, max_y * 1.28])
        fig.update_xaxes(title_text="")
        fig.add_hline(
            y=overall_pct,
            line_dash="dash",
            line_color=PALETTE["warning"],
            annotation_text=f"Baseline {overall_pct:.1f}%",
            annotation_position="top right",
        )

    return _apply_saas_layout(fig, title, subtitle, height=height, show_legend=False)


def chart_attrition_rate_vs_exit_share(dept_df: pd.DataFrame, overall_pct: float) -> go.Figure:
    """Grouped bar chart contrasting group attrition proportion vs. share of all exits."""
    plot_df = dept_df.sort_values("attrition_pct", ascending=True)
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Group Attrition %",
            y=plot_df["group"],
            x=plot_df["attrition_pct"],
            orientation="h",
            marker_color=PALETTE["attrition"],
            text=[f"{v:.1f}%" for v in plot_df["attrition_pct"]],
            textposition="outside",
            hovertemplate="<b>%{y}</b><br>Group Attrition: %{x:.2f}%<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Share of All Departures %",
            y=plot_df["group"],
            x=plot_df["share_of_departures_pct"],
            orientation="h",
            marker_color="#475569",
            text=[f"{v:.1f}%" for v in plot_df["share_of_departures_pct"]],
            textposition="outside",
            hovertemplate="<b>%{y}</b><br>Share of All Exits: %{x:.2f}%<extra></extra>",
        )
    )
    fig.add_vline(x=overall_pct, line_dash="dash", line_color=PALETTE["warning"])
    max_x = max(float(plot_df["attrition_pct"].max()), float(plot_df["share_of_departures_pct"].max()), 10.0)
    fig.update_layout(barmode="group")
    fig.update_xaxes(title_text="Percentage (%)", range=[0, max_x * 1.25])
    fig.update_yaxes(title_text="")
    return _apply_saas_layout(
        fig,
        "Department Attrition Proportion vs. Share of Departures",
        "Distinguishing turnover intensity inside a group from total exit volume",
        height=370,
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
    return _apply_saas_layout(
        fig,
        "Workforce Composition by Job Level",
        "Active vs. departed employee count across seniority levels",
        height=360,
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
            colorscale=[[0.0, "#EFF6FF"], [0.5, "#FDBA74"], [1.0, "#E11D48"]],
            colorbar={"title": "Attrition %"},
            hovertemplate="<b>%{y}</b><br>%{x}<br>Snapshot Attrition: %{z:.2f}%<extra></extra>",
        )
    )
    fig.update_yaxes(title_text="")
    return _apply_saas_layout(
        fig,
        "Department × Overtime Attrition Heatmap",
        "Snapshot attrition proportion (%) by department and overtime status",
        height=350,
        show_legend=False,
    )


def chart_salary_by_group(
    salary_df: pd.DataFrame,
    title: str,
    subtitle: str,
    horizontal: bool = False,
    height: int = 380,
) -> go.Figure:
    """Grouped bar chart comparing Average and Median Monthly Income (no currency symbol)."""
    plot_df = salary_df.sort_values("median_monthly_income", ascending=horizontal)
    fig = go.Figure()
    if horizontal:
        fig.add_trace(
            go.Bar(
                name="Median Income",
                y=plot_df["group"].astype(str),
                x=plot_df["median_monthly_income"],
                orientation="h",
                marker_color=PALETTE["primary"],
                hovertemplate="<b>%{y}</b><br>Median: %{x:,.0f} units<extra></extra>",
            )
        )
        fig.add_trace(
            go.Bar(
                name="Average Income",
                y=plot_df["group"].astype(str),
                x=plot_df["avg_monthly_income"],
                orientation="h",
                marker_color=PALETTE["neutral"],
                hovertemplate="<b>%{y}</b><br>Mean: %{x:,.0f} units<extra></extra>",
            )
        )
        fig.update_xaxes(title_text="Monthly Income (unspecified units)")
        fig.update_yaxes(title_text="")
    else:
        fig.add_trace(
            go.Bar(
                name="Median Income",
                x=plot_df["group"].astype(str),
                y=plot_df["median_monthly_income"],
                marker_color=PALETTE["primary"],
                hovertemplate="<b>%{x}</b><br>Median: %{y:,.0f} units<extra></extra>",
            )
        )
        fig.add_trace(
            go.Bar(
                name="Average Income",
                x=plot_df["group"].astype(str),
                y=plot_df["avg_monthly_income"],
                marker_color=PALETTE["neutral"],
                hovertemplate="<b>%{x}</b><br>Mean: %{y:,.0f} units<extra></extra>",
            )
        )
        fig.update_yaxes(title_text="Monthly Income (unspecified units)")
        fig.update_xaxes(title_text="")

    fig.update_layout(barmode="group")
    return _apply_saas_layout(fig, title, subtitle, height=height)


def chart_salary_box_by_group(
    df: pd.DataFrame,
    group_col: str,
    title: str,
    subtitle: str,
    order: list | None = None,
    height: int = 380,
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
    return _apply_saas_layout(fig, title, subtitle, height=height, show_legend=False)


def chart_active_vs_left_income_distribution(df: pd.DataFrame) -> go.Figure:
    """Box/violin comparison of overall MonthlyIncome for Active vs. Departed staff."""
    fig = px.box(
        df,
        x="attrition",
        y="monthly_income",
        color="attrition",
        category_orders={"attrition": ["No", "Yes"]},
        color_discrete_map={"No": PALETTE["primary"], "Yes": PALETTE["attrition"]},
        labels={"attrition": "Attrition Status", "monthly_income": "Monthly Income (unspecified units)"},
    )
    return _apply_saas_layout(
        fig,
        "Overall Monthly Income: Active vs. Departed",
        "Unstratified spread (note: seniority composition differs between groups)",
        height=370,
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
            customdata=strat_df["left_n"],
            hovertemplate="<b>%{x} · Departed</b><br>Median Income: %{y:,.0f} units<br>n = %{customdata:,}<extra></extra>",
        )
    )
    max_y = max(
        float(strat_df["stayed_median"].fillna(0).max()),
        float(strat_df["left_median"].fillna(0).max()),
        1000.0,
    )
    fig.update_layout(barmode="group")
    fig.update_yaxes(title_text="Median Monthly Income (unspecified units)", range=[0, max_y * 1.22])
    fig.update_xaxes(title_text="Job Level")
    return _apply_saas_layout(
        fig,
        "Stratified Median Monthly Income by Job Level",
        "Comparing active and departed employees within identical seniority tiers",
        height=390,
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
        fig.add_vline(x=med_val, line_color=PALETTE["positive"], line_width=2, annotation_text=f"Median {med_val:,.0f}")
        fig.add_vline(x=mean_val, line_color=PALETTE["warning"], line_dash="dash", line_width=2, annotation_text=f"Mean {mean_val:,.0f}", annotation_position="top left")
    fig.update_yaxes(title_text="Employees (count)")
    return _apply_saas_layout(
        fig,
        "Monthly Income Distribution",
        "Right-skewed compensation distribution across selected records",
        height=380,
    )


def chart_histogram_with_median(
    df: pd.DataFrame,
    col: str,
    title: str,
    subtitle: str,
    xlabel: str,
    nbins: int = 24,
) -> go.Figure:
    """Clean histogram with median and mean vertical benchmark lines."""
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
        fig.add_vline(x=med, line_color=PALETTE["positive"], line_width=2, annotation_text=f"Median {med:.1f}")
    fig.update_yaxes(title_text="Employees (count)")
    return _apply_saas_layout(fig, title, subtitle, height=340, show_legend=False)


def chart_category_distribution(
    df: pd.DataFrame,
    col: str,
    title: str,
    subtitle: str,
    order: list[str] | None = None,
    horizontal: bool = False,
    color: str = PALETTE["primary"],
    height: int = 330,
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

    if horizontal:
        fig = go.Figure(
            go.Bar(
                x=counts["count"],
                y=counts["category"].astype(str),
                orientation="h",
                marker_color=color,
                text=[f"{int(c):,} ({p:.1f}%)" for c, p in zip(counts["count"], counts["pct"])],
                textposition="outside",
                cliponaxis=False,
                customdata=counts["pct"],
                hovertemplate="<b>%{y}</b><br>Count: %{x:,}<br>Share: %{customdata:.1f}%<extra></extra>",
            )
        )
        fig.update_xaxes(title_text="Employees (count)", range=[0, counts["count"].max() * 1.25])
        fig.update_yaxes(title_text="")
    else:
        fig = go.Figure(
            go.Bar(
                x=counts["category"].astype(str),
                y=counts["count"],
                marker_color=color,
                text=[f"{int(c):,}<br>({p:.1f}%)" for c, p in zip(counts["count"], counts["pct"])],
                textposition="outside",
                cliponaxis=False,
                customdata=counts["pct"],
                hovertemplate="<b>%{x}</b><br>Count: %{y:,}<br>Share: %{customdata:.1f}%<extra></extra>",
            )
        )
        fig.update_yaxes(title_text="Employees (count)", range=[0, counts["count"].max() * 1.25])
        fig.update_xaxes(title_text="")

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
    return _apply_saas_layout(
        fig,
        "Department & Job Role Composition",
        "Headcount breakdown by role and department (note: Manager spans all departments)",
        height=400,
    )

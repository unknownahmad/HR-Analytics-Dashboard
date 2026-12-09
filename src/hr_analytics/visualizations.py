"""Publication-grade Matplotlib/Seaborn visualization helpers for HR Analytics."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

# Restrained semantic palette
COLOR_ATTRITION = "#E11D48"  # Rose/red for employees who left
COLOR_ACTIVE = "#2563EB"     # Slate/blue for active employees
COLOR_TEAL = "#0D9488"       # Teal for neutral/positive metrics
COLOR_WARNING = "#D97706"    # Amber for elevated-risk highlights
COLOR_SLATE = "#334155"      # Dark slate for text/reference lines
COLOR_MUTED = "#94A3B8"      # Muted gray for secondary accents
COLOR_GRID = "#E2E8F0"       # Faint gridlines

PALETTE_ATTRITION = {"No": COLOR_ACTIVE, "Yes": COLOR_ATTRITION}


def apply_chart_theme() -> None:
    """Apply consistent clean styling across all Matplotlib and Seaborn figures."""
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams.update(
        {
            "figure.facecolor": "#FFFFFF",
            "axes.facecolor": "#FFFFFF",
            "axes.edgecolor": "#CBD5E1",
            "axes.linewidth": 0.8,
            "grid.color": COLOR_GRID,
            "grid.linestyle": "--",
            "grid.linewidth": 0.6,
            "axes.titlesize": 13,
            "axes.titleweight": "bold",
            "axes.labelsize": 10.5,
            "xtick.labelsize": 9.5,
            "ytick.labelsize": 9.5,
            "text.color": "#0F172A",
            "axes.labelcolor": "#1E293B",
            "xtick.color": "#334155",
            "ytick.color": "#334155",
        }
    )


def _finalize_figure(fig: plt.Figure, save_path: Path | str | None = None) -> plt.Figure:
    """Adjust subplot spacing and optionally save PNG figure cleanly."""
    if len(fig.axes) > 1:
        fig.subplots_adjust(wspace=0.40, hspace=0.35)
    if save_path is not None:
        out_path = Path(save_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out_path, dpi=150, bbox_inches="tight", facecolor="#FFFFFF")
    return fig


def plot_workforce_composition(
    df: pd.DataFrame,
    save_path: Path | str | None = None,
) -> plt.Figure:
    """Plot headcount by department, job role, and overall snapshot attrition split."""
    apply_chart_theme()
    fig, axes = plt.subplots(1, 3, figsize=(16, 5))

    # 1. Department headcount
    dept_counts = df["department"].value_counts().sort_values(ascending=True)
    axes[0].barh(dept_counts.index, dept_counts.values, color=COLOR_ACTIVE, alpha=0.9)
    axes[0].set_title("Headcount by Department")
    axes[0].set_xlabel("Employees (count)")
    for idx, val in enumerate(dept_counts.values):
        axes[0].text(val + 12, idx, f"{val} ({100*val/len(df):.1f}%)", va="center", fontsize=9)
    axes[0].set_xlim(0, dept_counts.max() * 1.28)
    sns.despine(ax=axes[0])

    # 2. Job role headcount
    role_counts = df["job_role"].value_counts().sort_values(ascending=True)
    axes[1].barh(role_counts.index, role_counts.values, color=COLOR_TEAL, alpha=0.9)
    axes[1].set_title("Headcount by Job Role")
    axes[1].set_xlabel("Employees (count)")
    for idx, val in enumerate(role_counts.values):
        axes[1].text(val + 5, idx, f"{val}", va="center", fontsize=9)
    axes[1].set_xlim(0, role_counts.max() * 1.15)
    sns.despine(ax=axes[1])

    # 3. Overall snapshot attrition split
    attr_counts = df["attrition"].value_counts().reindex(["No", "Yes"], fill_value=0)
    labels = ["Active (No)", "Left (Yes)"]
    colors = [COLOR_ACTIVE, COLOR_ATTRITION]
    bars = axes[2].bar(labels, attr_counts.values, color=colors, width=0.55)
    axes[2].set_title("Snapshot Attrition Split")
    axes[2].set_ylabel("Employees (count)")
    for bar, val in zip(bars, attr_counts.values):
        axes[2].text(
            bar.get_x() + bar.get_width() / 2,
            val + 18,
            f"{val:,}\n({100*val/len(df):.2f}%)",
            ha="center",
            va="bottom",
            fontsize=9.5,
            fontweight="bold",
        )
    axes[2].set_ylim(0, attr_counts.max() * 1.2)
    sns.despine(ax=axes[2])

    fig.suptitle(
        "Workforce Composition Overview (Synthetic Snapshot, n = {:,})".format(len(df)),
        fontsize=14,
        fontweight="bold",
        y=1.03,
    )
    return _finalize_figure(fig, save_path)


def plot_numeric_distributions(
    df: pd.DataFrame,
    save_path: Path | str | None = None,
) -> plt.Figure:
    """Plot distributions of Age, MonthlyIncome, YearsAtCompany, and TotalWorkingYears."""
    apply_chart_theme()
    fig, axes = plt.subplots(2, 2, figsize=(13, 8.5))
    specs = [
        ("age", "Age Distribution", "Age (years)"),
        ("monthly_income", "Monthly Income Distribution (Unspecified Currency)", "Monthly Income (units)"),
        ("years_at_company", "Tenure at Company Distribution", "Years at Company"),
        ("total_working_years", "Total Career Experience Distribution", "Total Working Years"),
    ]

    for ax, (col, title, xlabel) in zip(axes.flat, specs):
        series = df[col].dropna()
        sns.histplot(series, bins=25, kde=True, color=COLOR_ACTIVE, alpha=0.7, ax=ax)
        mean_val = float(series.mean())
        med_val = float(series.median())
        ax.axvline(mean_val, color=COLOR_WARNING, linestyle="--", linewidth=1.6, label=f"Mean: {mean_val:,.1f}")
        ax.axvline(med_val, color=COLOR_TEAL, linestyle="-", linewidth=1.8, label=f"Median: {med_val:,.1f}")
        ax.set_title(title)
        ax.set_xlabel(xlabel)
        ax.set_ylabel("Employees (count)")
        ax.legend(frameon=True, fontsize=9)
        sns.despine(ax=ax)

    fig.suptitle("Key Numerical Feature Distributions (Mean vs. Median)", fontsize=14, fontweight="bold", y=1.02)
    return _finalize_figure(fig, save_path)


def plot_attrition_by_department_and_role(
    dept_df: pd.DataFrame,
    role_df: pd.DataFrame,
    overall_pct: float,
    save_path: Path | str | None = None,
) -> plt.Figure:
    """Plot within-group attrition proportions alongside share of total departures."""
    apply_chart_theme()
    fig, axes = plt.subplots(1, 2, figsize=(15, 6), gridspec_kw={"width_ratios": [1, 1.35]})

    # Left: Department attrition % vs share of departures
    d_plot = dept_df.sort_values("attrition_pct", ascending=True)
    y_pos = np.arange(len(d_plot))
    bar_h = 0.36
    axes[0].barh(y_pos + bar_h / 2, d_plot["attrition_pct"], height=bar_h, color=COLOR_ATTRITION, label="Group Attrition %")
    axes[0].barh(y_pos - bar_h / 2, d_plot["share_of_departures_pct"], height=bar_h, color=COLOR_SLATE, alpha=0.8, label="Share of All Exits %")
    axes[0].axvline(overall_pct, color=COLOR_WARNING, linestyle="--", linewidth=1.4, label=f"Org Baseline ({overall_pct:.2f}%)")
    axes[0].set_yticks(y_pos)
    axes[0].set_yticklabels(d_plot["group"])
    axes[0].set_xlabel("Percentage (%)")
    axes[0].set_title("Department: Attrition Rate vs. Exit Share")
    for idx, row in enumerate(d_plot.itertuples(index=False)):
        axes[0].text(row.attrition_pct + 0.8, idx + bar_h / 2, f"{row.attrition_pct:.1f}% ({row.employees_left}/{row.total_employees})", va="center", fontsize=8.5)
        axes[0].text(row.share_of_departures_pct + 0.8, idx - bar_h / 2, f"{row.share_of_departures_pct:.1f}%", va="center", fontsize=8.5)
    axes[0].set_xlim(0, max(d_plot["attrition_pct"].max(), d_plot["share_of_departures_pct"].max()) * 1.28)
    axes[0].legend(loc="lower right", fontsize=8.5)
    sns.despine(ax=axes[0])

    # Right: Job Role ranked attrition % with 95% Wilson CI bars
    r_plot = role_df.sort_values("attrition_pct", ascending=True)
    colors = [COLOR_ATTRITION if pct > overall_pct else COLOR_ACTIVE for pct in r_plot["attrition_pct"]]
    xerr_low = np.maximum(0, r_plot["attrition_pct"] - r_plot["ci_lower_pct"])
    xerr_high = np.maximum(0, r_plot["ci_upper_pct"] - r_plot["attrition_pct"])
    axes[1].barh(
        r_plot["group"],
        r_plot["attrition_pct"],
        xerr=[xerr_low, xerr_high],
        color=colors,
        alpha=0.9,
        error_kw={"ecolor": "#475569", "elinewidth": 1.1, "capsize": 3},
    )
    axes[1].axvline(overall_pct, color=COLOR_WARNING, linestyle="--", linewidth=1.5, label=f"Org Baseline ({overall_pct:.2f}%)")
    axes[1].set_title("Attrition Proportion by Job Role (95% Wilson CI)")
    axes[1].set_xlabel("Snapshot Attrition Proportion (%)")
    for idx, row in enumerate(r_plot.itertuples(index=False)):
        axes[1].text(row.ci_upper_pct + 1.0, idx, f"{row.attrition_pct:.1f}% (n={row.total_employees})", va="center", fontsize=8.5)
    axes[1].set_xlim(0, r_plot["ci_upper_pct"].max() * 1.22)
    axes[1].legend(loc="lower right", fontsize=8.5)
    sns.despine(ax=axes[1])

    fig.suptitle("Snapshot Attrition by Department and Job Role", fontsize=14, fontweight="bold", y=1.02)
    return _finalize_figure(fig, save_path)


def plot_attrition_by_tenure_and_age(
    tenure_df: pd.DataFrame,
    age_df: pd.DataFrame,
    overall_pct: float,
    save_path: Path | str | None = None,
) -> plt.Figure:
    """Plot snapshot attrition across ordered tenure bands and age groups."""
    apply_chart_theme()
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))

    for ax, sub_df, title, xlabel in [
        (axes[0], tenure_df, "Attrition by Tenure Band", "Years at Company Band"),
        (axes[1], age_df, "Attrition by Age Group", "Age Group (years)"),
    ]:
        colors = [COLOR_ATTRITION if pct > overall_pct else COLOR_ACTIVE for pct in sub_df["attrition_pct"]]
        yerr_low = np.maximum(0, sub_df["attrition_pct"] - sub_df["ci_lower_pct"])
        yerr_high = np.maximum(0, sub_df["ci_upper_pct"] - sub_df["attrition_pct"])
        bars = ax.bar(
            sub_df["group"],
            sub_df["attrition_pct"],
            yerr=[yerr_low, yerr_high],
            color=colors,
            width=0.58,
            capsize=4,
            error_kw={"ecolor": "#475569", "elinewidth": 1.1},
        )
        ax.axhline(overall_pct, color=COLOR_WARNING, linestyle="--", linewidth=1.5, label=f"Org Baseline ({overall_pct:.2f}%)")
        for bar, row in zip(bars, sub_df.itertuples(index=False)):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                row.ci_upper_pct + 1.2,
                f"{row.attrition_pct:.1f}%\n({row.employees_left}/{row.total_employees})",
                ha="center",
                va="bottom",
                fontsize=8.5,
            )
        ax.set_title(title)
        ax.set_xlabel(xlabel)
        ax.set_ylabel("Snapshot Attrition Proportion (%)")
        ax.set_ylim(0, sub_df["ci_upper_pct"].max() * 1.22)
        ax.legend(fontsize=8.5)
        sns.despine(ax=ax)

    fig.suptitle("Early-Career & Early-Tenure Attrition Patterns (95% Wilson CI)", fontsize=14, fontweight="bold", y=1.03)
    return _finalize_figure(fig, save_path)


def plot_overtime_and_travel_attrition(
    ot_df: pd.DataFrame,
    travel_df: pd.DataFrame,
    dept_ot_df: pd.DataFrame,
    save_path: Path | str | None = None,
) -> plt.Figure:
    """Plot attrition across overtime status, business travel, and department x overtime heatmap."""
    apply_chart_theme()
    fig, axes = plt.subplots(1, 3, figsize=(16, 5))

    # 1. Overtime
    ot_plot = ot_df.sort_values("group")
    bars0 = axes[0].bar(
        ot_plot["group"],
        ot_plot["attrition_pct"],
        color=[COLOR_ACTIVE, COLOR_ATTRITION],
        width=0.5,
    )
    axes[0].set_title("Attrition by Overtime")
    axes[0].set_xlabel("Overtime Status")
    axes[0].set_ylabel("Snapshot Attrition Proportion (%)")
    for bar, row in zip(bars0, ot_plot.itertuples(index=False)):
        axes[0].text(
            bar.get_x() + bar.get_width() / 2,
            row.attrition_pct + 0.8,
            f"{row.attrition_pct:.1f}%\n({row.employees_left}/{row.total_employees})",
            ha="center",
            va="bottom",
            fontsize=9,
        )
    axes[0].set_ylim(0, ot_plot["attrition_pct"].max() * 1.25)
    sns.despine(ax=axes[0])

    # 2. Business Travel
    travel_order = ["Non-Travel", "Travel Rarely", "Travel Frequently"]
    t_plot = travel_df.set_index("group").reindex(travel_order).reset_index()
    bars1 = axes[1].bar(
        t_plot["group"],
        t_plot["attrition_pct"],
        color=[COLOR_TEAL, COLOR_ACTIVE, COLOR_ATTRITION],
        width=0.55,
    )
    axes[1].set_title("Attrition by Business Travel")
    axes[1].set_xlabel("Business Travel Frequency")
    axes[1].set_ylabel("Snapshot Attrition Proportion (%)")
    axes[1].tick_params(axis="x", rotation=12)
    for bar, row in zip(bars1, t_plot.itertuples(index=False)):
        axes[1].text(
            bar.get_x() + bar.get_width() / 2,
            row.attrition_pct + 0.7,
            f"{row.attrition_pct:.1f}%\n({row.employees_left}/{row.total_employees})",
            ha="center",
            va="bottom",
            fontsize=8.5,
        )
    axes[1].set_ylim(0, t_plot["attrition_pct"].max() * 1.25)
    sns.despine(ax=axes[1])

    # 3. Department x Overtime Heatmap
    pivot = dept_ot_df.pivot(index="department", columns="over_time", values="attrition_pct")
    pivot = pivot[[col for col in ["No", "Yes"] if col in pivot.columns]]
    sns.heatmap(
        pivot,
        annot=True,
        fmt=".1f",
        cmap="YlOrRd",
        cbar_kws={"label": "Attrition (%)"},
        linewidths=0.8,
        ax=axes[2],
    )
    axes[2].set_title("Department x Overtime Attrition (%)")
    axes[2].set_xlabel("Overtime")
    axes[2].set_ylabel("")

    fig.suptitle("Workload & Travel Associations with Snapshot Attrition", fontsize=14, fontweight="bold", y=1.03)
    return _finalize_figure(fig, save_path)


def plot_income_by_department_and_attrition(
    df: pd.DataFrame,
    save_path: Path | str | None = None,
) -> plt.Figure:
    """Plot MonthlyIncome across departments and overall Attrition status (no currency symbol)."""
    apply_chart_theme()
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))

    dept_order = df.groupby("department")["monthly_income"].median().sort_values(ascending=False).index.tolist()
    sns.boxplot(
        data=df,
        x="department",
        y="monthly_income",
        order=dept_order,
        color=COLOR_ACTIVE,
        width=0.5,
        fliersize=3,
        ax=axes[0],
    )
    axes[0].set_title("Monthly Income by Department")
    axes[0].set_xlabel("Department")
    axes[0].set_ylabel("Monthly Income (unspecified units)")
    axes[0].tick_params(axis="x", rotation=10)
    sns.despine(ax=axes[0])

    sns.violinplot(
        data=df,
        x="attrition",
        y="monthly_income",
        order=["No", "Yes"],
        hue="attrition",
        palette=PALETTE_ATTRITION,
        legend=False,
        inner="quartile",
        cut=0,
        ax=axes[1],
    )
    axes[1].set_title("Overall Monthly Income: Active vs. Left")
    axes[1].set_xlabel("Attrition Status")
    axes[1].set_ylabel("Monthly Income (unspecified units)")
    sns.despine(ax=axes[1])

    fig.suptitle("Compensation Distributions (Unspecified Source Units)", fontsize=14, fontweight="bold", y=1.02)
    return _finalize_figure(fig, save_path)


def plot_stratified_income_by_job_level(
    strat_df: pd.DataFrame,
    save_path: Path | str | None = None,
) -> plt.Figure:
    """Plot median MonthlyIncome for Active vs. Left within each Job Level."""
    apply_chart_theme()
    fig, ax = plt.subplots(figsize=(10, 5.5))

    x = np.arange(len(strat_df))
    width = 0.36
    bars_stay = ax.bar(x - width / 2, strat_df["stayed_median"], width=width, color=COLOR_ACTIVE, label="Active (No)")
    bars_left = ax.bar(x + width / 2, strat_df["left_median"], width=width, color=COLOR_ATTRITION, label="Left (Yes)")

    for bar, val, n_val in zip(bars_stay, strat_df["stayed_median"], strat_df["stayed_n"]):
        ax.text(bar.get_x() + bar.get_width() / 2, val + 250, f"{val:,.0f}\n(n={n_val})", ha="center", va="bottom", fontsize=8)
    for bar, val, n_val in zip(bars_left, strat_df["left_median"], strat_df["left_n"]):
        ax.text(bar.get_x() + bar.get_width() / 2, val + 250, f"{val:,.0f}\n(n={n_val})", ha="center", va="bottom", fontsize=8)

    ax.set_xticks(x)
    ax.set_xticklabels([f"Level {lvl}" for lvl in strat_df["job_level"]])
    ax.set_title("Median Monthly Income by Job Level: Active vs. Left (Stratified Comparison)")
    ax.set_xlabel("Job Level")
    ax.set_ylabel("Median Monthly Income (unspecified units)")
    ax.set_ylim(0, max(strat_df["stayed_median"].max(), strat_df["left_median"].max()) * 1.18)
    ax.legend()
    sns.despine(ax=ax)

    return _finalize_figure(fig, save_path)


def plot_satisfaction_and_wlb_attrition(
    js_df: pd.DataFrame,
    wlb_df: pd.DataFrame,
    env_df: pd.DataFrame,
    save_path: Path | str | None = None,
) -> plt.Figure:
    """Plot snapshot attrition across ordinal satisfaction and work-life balance levels."""
    apply_chart_theme()
    fig, axes = plt.subplots(1, 3, figsize=(16, 5))

    specs = [
        (axes[0], js_df, "Job Satisfaction", {1: "1: Low", 2: "2: Medium", 3: "3: High", 4: "4: Very High"}),
        (axes[1], wlb_df, "Work-Life Balance", {1: "1: Bad", 2: "2: Good", 3: "3: Better", 4: "4: Best"}),
        (axes[2], env_df, "Environment Satisfaction", {1: "1: Low", 2: "2: Medium", 3: "3: High", 4: "4: Very High"}),
    ]

    for ax, sub_df, title, label_map in specs:
        ordered = sub_df.sort_values("group")
        labels = [label_map.get(int(g), str(g)) for g in ordered["group"]]
        colors = [COLOR_ATTRITION if i == 0 else COLOR_ACTIVE for i in range(len(ordered))]
        bars = ax.bar(labels, ordered["attrition_pct"], color=colors, width=0.55)
        for bar, row in zip(bars, ordered.itertuples(index=False)):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                row.attrition_pct + 0.7,
                f"{row.attrition_pct:.1f}%\n(n={row.total_employees})",
                ha="center",
                va="bottom",
                fontsize=8.5,
            )
        ax.set_title(f"Attrition by {title}")
        ax.set_ylabel("Snapshot Attrition Proportion (%)")
        ax.tick_params(axis="x", rotation=15)
        ax.set_ylim(0, max(ordered["attrition_pct"].max(), 35) * 1.18)
        sns.despine(ax=ax)

    fig.suptitle("Satisfaction & Work-Life Balance Associations with Attrition", fontsize=14, fontweight="bold", y=1.03)
    return _finalize_figure(fig, save_path)


def plot_spearman_correlation_heatmap(
    corr_df: pd.DataFrame,
    save_path: Path | str | None = None,
) -> plt.Figure:
    """Plot lower-triangle Spearman correlation heatmap across key numerical/ordinal features."""
    apply_chart_theme()
    fig, ax = plt.subplots(figsize=(11, 8.5))
    mask = np.triu(np.ones_like(corr_df, dtype=bool), k=1)
    sns.heatmap(
        corr_df,
        mask=mask,
        annot=True,
        fmt=".2f",
        cmap="RdBu_r",
        vmin=-1.0,
        vmax=1.0,
        center=0.0,
        linewidths=0.5,
        cbar_kws={"label": "Spearman Correlation"},
        ax=ax,
    )
    ax.set_title("Spearman Correlation Matrix (Key Numerical & Ordinal Variables)")
    plt.xticks(rotation=35, ha="right")
    plt.yticks(rotation=0)
    return _finalize_figure(fig, save_path)


def plot_effect_sizes_summary(
    chi_df: pd.DataFrame,
    mw_df: pd.DataFrame,
    save_path: Path | str | None = None,
) -> plt.Figure:
    """Plot effect sizes (Cramér's V and |Rank-Biserial r|) distinguishing Holm significance."""
    apply_chart_theme()
    fig, axes = plt.subplots(1, 2, figsize=(15, 5.5))

    # Left: Chi-square Cramér's V
    c_plot = chi_df.sort_values("cramers_v", ascending=True)
    c_colors = [COLOR_ATTRITION if sig else COLOR_MUTED for sig in c_plot["reject_null_holm"]]
    axes[0].barh(c_plot["feature"], c_plot["cramers_v"], color=c_colors, alpha=0.9)
    axes[0].set_title("Categorical Associations with Attrition (Cramér's V)")
    axes[0].set_xlabel("Cramér's V Effect Size")
    for idx, row in enumerate(c_plot.itertuples(index=False)):
        tag = "*" if row.reject_null_holm else "ns"
        axes[0].text(row.cramers_v + 0.005, idx, f"{row.cramers_v:.3f} ({tag})", va="center", fontsize=8.5)
    axes[0].set_xlim(0, max(c_plot["cramers_v"].max(), 0.25) * 1.28)
    sns.despine(ax=axes[0])

    # Right: Mann-Whitney |Rank-Biserial r|
    m_plot = mw_df.assign(abs_r=mw_df["rank_biserial_r"].abs()).sort_values("abs_r", ascending=True)
    m_colors = [COLOR_ACTIVE if sig else COLOR_MUTED for sig in m_plot["reject_null_holm"]]
    axes[1].barh(m_plot["variable"], m_plot["abs_r"], color=m_colors, alpha=0.9)
    axes[1].set_title("Numeric Group Differences by Attrition (|Rank-Biserial r|)")
    axes[1].set_xlabel("|Rank-Biserial r| Effect Size")
    for idx, row in enumerate(m_plot.itertuples(index=False)):
        tag = "*" if row.reject_null_holm else "ns"
        axes[1].text(row.abs_r + 0.006, idx, f"{row.rank_biserial_r:+.3f} ({tag})", va="center", fontsize=8.5)
    axes[1].set_xlim(0, max(m_plot["abs_r"].max(), 0.30) * 1.28)
    sns.despine(ax=axes[1])

    fig.suptitle(
        "Statistical Effect-Size Ranking (* = Significant at alpha = 0.05 after Holm Correction; ns = Not Significant)",
        fontsize=13,
        fontweight="bold",
        y=1.03,
    )
    return _finalize_figure(fig, save_path)

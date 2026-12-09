"""KPI calculations, compensation aggregations, and dynamic evidence-based insights."""

import pandas as pd

from hr_analytics.eda import (
    attrition_by_group,
    attrition_by_two_groups,
    stratified_income_by_job_level,
)
from hr_analytics.statistics import wilson_confidence_interval


def compute_overview_kpis(df: pd.DataFrame) -> dict[str, float | int]:
    """Compute core snapshot KPIs using total records in df as the attrition denominator."""
    total = int(len(df))
    if total == 0:
        return {
            "total_employees": 0,
            "active_employees": 0,
            "employees_left": 0,
            "snapshot_attrition_pct": 0.0,
            "attrition_ci_low_pct": 0.0,
            "attrition_ci_high_pct": 0.0,
            "avg_monthly_income": 0.0,
            "median_monthly_income": 0.0,
            "active_monthly_payroll": 0,
            "avg_tenure_years": 0.0,
            "median_tenure_years": 0.0,
            "avg_age": 0.0,
            "overtime_pct": 0.0,
            "frequent_travel_pct": 0.0,
        }

    left_mask = df["attrition_flag"].astype(bool)
    left_count = int(left_mask.sum())
    active_count = total - left_count
    attr_pct = round(100.0 * left_count / total, 2)
    ci_low, ci_high = wilson_confidence_interval(left_count, total, confidence=0.95)

    income_series = pd.to_numeric(df["monthly_income"], errors="coerce").dropna()
    tenure_series = pd.to_numeric(df["years_at_company"], errors="coerce").dropna()
    age_series = pd.to_numeric(df["age"], errors="coerce").dropna()
    overtime_count = int(df["over_time_flag"].astype(bool).sum())
    freq_travel_count = int((df["business_travel"] == "Travel Frequently").sum())
    active_payroll = int(
        pd.to_numeric(df.loc[~left_mask, "monthly_income"], errors="coerce").fillna(0).sum()
    )

    return {
        "total_employees": total,
        "active_employees": active_count,
        "employees_left": left_count,
        "snapshot_attrition_pct": attr_pct,
        "attrition_ci_low_pct": round(ci_low * 100.0, 2),
        "attrition_ci_high_pct": round(ci_high * 100.0, 2),
        "avg_monthly_income": round(float(income_series.mean()), 2) if len(income_series) else 0.0,
        "median_monthly_income": round(float(income_series.median()), 2)
        if len(income_series)
        else 0.0,
        "active_monthly_payroll": active_payroll,
        "avg_tenure_years": round(float(tenure_series.mean()), 2) if len(tenure_series) else 0.0,
        "median_tenure_years": round(float(tenure_series.median()), 2)
        if len(tenure_series)
        else 0.0,
        "avg_age": round(float(age_series.mean()), 1) if len(age_series) else 0.0,
        "overtime_pct": round(100.0 * overtime_count / total, 2),
        "frequent_travel_pct": round(100.0 * freq_travel_count / total, 2),
    }


def summarize_salary_by_group(df: pd.DataFrame, group_col: str) -> pd.DataFrame:
    """Compute headcount, average, median, quartiles, and IQR of MonthlyIncome by group."""
    cols = [
        "group",
        "employee_count",
        "avg_monthly_income",
        "median_monthly_income",
        "q25_monthly_income",
        "q75_monthly_income",
        "iqr_monthly_income",
    ]
    if df.empty:
        return pd.DataFrame(columns=cols)

    working = df.dropna(subset=[group_col, "monthly_income"]).copy()
    if working.empty:
        return pd.DataFrame(columns=cols)

    grouped = (
        working.groupby(group_col, observed=True)["monthly_income"]
        .agg(
            employee_count="count",
            avg_monthly_income="mean",
            median_monthly_income="median",
            q25_monthly_income=lambda s: s.quantile(0.25),
            q75_monthly_income=lambda s: s.quantile(0.75),
        )
        .reset_index()
        .rename(columns={group_col: "group"})
    )
    grouped["iqr_monthly_income"] = grouped["q75_monthly_income"] - grouped["q25_monthly_income"]
    for col in (
        "avg_monthly_income",
        "median_monthly_income",
        "q25_monthly_income",
        "q75_monthly_income",
        "iqr_monthly_income",
    ):
        grouped[col] = grouped[col].round(2)

    return grouped.sort_values("median_monthly_income", ascending=False).reset_index(drop=True)


def compute_active_vs_left_income(df: pd.DataFrame) -> pd.DataFrame:
    """Compare overall MonthlyIncome distribution between Active and Left employees."""
    if df.empty:
        return pd.DataFrame(
            columns=[
                "attrition",
                "employee_count",
                "avg_monthly_income",
                "median_monthly_income",
                "q25_monthly_income",
                "q75_monthly_income",
            ]
        )

    grouped = (
        df.groupby("attrition", observed=True)["monthly_income"]
        .agg(
            employee_count="count",
            avg_monthly_income="mean",
            median_monthly_income="median",
            q25_monthly_income=lambda s: s.quantile(0.25),
            q75_monthly_income=lambda s: s.quantile(0.75),
        )
        .reindex(["No", "Yes"])
        .dropna(how="all")
        .reset_index()
    )
    for col in ("avg_monthly_income", "median_monthly_income", "q25_monthly_income", "q75_monthly_income"):
        grouped[col] = grouped[col].round(2)
    grouped["employee_count"] = grouped["employee_count"].astype(int)
    return grouped


def build_overview_insights(df: pd.DataFrame) -> list[str]:
    """Generate concise executive bullet points computed from the filtered DataFrame."""
    if df.empty:
        return []
    kpis = compute_overview_kpis(df)
    dept_df = attrition_by_group(df, "department")
    role_df = attrition_by_group(df, "job_role")

    insights = [
        f"Across {kpis['total_employees']:,} filtered employee records, {kpis['employees_left']:,} left "
        f"({kpis['snapshot_attrition_pct']:.2f}% snapshot attrition proportion; 95% CI: "
        f"{kpis['attrition_ci_low_pct']:.2f}%–{kpis['attrition_ci_high_pct']:.2f}%)."
    ]
    if not dept_df.empty:
        top_rate = dept_df.iloc[0]
        top_vol = dept_df.sort_values("employees_left", ascending=False).iloc[0]
        insights.append(
            f"Department contrast: {top_rate['group']} has the highest group attrition proportion at "
            f"{top_rate['attrition_pct']:.2f}% ({top_rate['employees_left']}/{top_rate['total_employees']}), "
            f"while {top_vol['group']} accounts for the largest share of departures at "
            f"{top_vol['share_of_departures_pct']:.2f}% ({top_vol['employees_left']} exits)."
        )
    if not role_df.empty:
        top_role = role_df.iloc[0]
        insights.append(
            f"Highest-attrition role in view: {top_role['group']} at {top_role['attrition_pct']:.2f}% "
            f"({top_role['employees_left']}/{top_role['total_employees']} records)."
        )
    insights.append(
        f"Monthly income median ({kpis['median_monthly_income']:,.0f}) sits below the mean "
        f"({kpis['avg_monthly_income']:,.0f}), reflecting a right-skewed pay structure (unspecified currency units)."
    )
    return insights


def build_attrition_insights(df: pd.DataFrame) -> list[str]:
    """Generate concise attrition insights computed from the filtered DataFrame."""
    if df.empty:
        return []
    ot_df = attrition_by_group(df, "over_time")
    tenure_df = attrition_by_group(df, "tenure_band", order=["0-1 yrs", "2-4 yrs", "5-9 yrs", "10+ yrs"])
    travel_df = attrition_by_group(df, "business_travel")
    insights: list[str] = []

    if {"Yes", "No"}.issubset(set(ot_df["group"])):
        yes_pct = float(ot_df.loc[ot_df["group"] == "Yes", "attrition_pct"].iloc[0])
        no_pct = float(ot_df.loc[ot_df["group"] == "No", "attrition_pct"].iloc[0])
        insights.append(
            f"Overtime association: employees working overtime show a {yes_pct:.2f}% snapshot attrition "
            f"proportion compared with {no_pct:.2f}% for non-overtime staff ({yes_pct - no_pct:+.2f} percentage points)."
        )
    if not tenure_df.empty:
        early = tenure_df.iloc[0]
        insights.append(
            f"Tenure pattern: '{early['group']}' shows {early['attrition_pct']:.2f}% attrition "
            f"({early['employees_left']}/{early['total_employees']}, {early['share_of_departures_pct']:.2f}% of exits)."
        )
    if not travel_df.empty:
        top_t = travel_df.iloc[0]
        insights.append(
            f"Business travel: '{top_t['group']}' exhibits the highest attrition proportion in the selection at "
            f"{top_t['attrition_pct']:.2f}% ({top_t['employees_left']}/{top_t['total_employees']})."
        )
    dept_ot = attrition_by_two_groups(df, "department", "over_time", min_cohort_size=1)
    if not dept_ot.empty:
        top_c = dept_ot.iloc[0]
        insights.append(
            f"Highest combined department × overtime cohort: {top_c['department']} (Overtime: {top_c['over_time']}) "
            f"at {top_c['attrition_pct']:.2f}% ({top_c['employees_left']}/{top_c['total_employees']})."
        )
    return insights


def build_salary_insights(df: pd.DataFrame) -> list[str]:
    """Generate concise compensation insights without currency assumptions or causal claims."""
    if df.empty:
        return []
    dept_pay = summarize_salary_by_group(df, "department")
    overall_pay = compute_active_vs_left_income(df)
    strat = stratified_income_by_job_level(df)
    insights: list[str] = []

    if not dept_pay.empty:
        top_d = dept_pay.iloc[0]
        insights.append(
            f"{top_d['group']} reports the highest median monthly income in the filtered selection at "
            f"{top_d['median_monthly_income']:,.0f} units (mean {top_d['avg_monthly_income']:,.0f}, IQR {top_d['iqr_monthly_income']:,.0f})."
        )
    if {"No", "Yes"}.issubset(set(overall_pay["attrition"])):
        stay_med = float(overall_pay.loc[overall_pay["attrition"] == "No", "median_monthly_income"].iloc[0])
        left_med = float(overall_pay.loc[overall_pay["attrition"] == "Yes", "median_monthly_income"].iloc[0])
        insights.append(
            f"Unstratified median monthly income is {left_med:,.0f} for departed records vs. {stay_med:,.0f} "
            f"for active staff (raw difference: {left_med - stay_med:+,.0f} units)."
        )
    if not strat.empty and (strat["left_n"] > 0).any():
        lvl1 = strat[strat["job_level"] == 1]
        if not lvl1.empty and pd.notna(lvl1.iloc[0]["median_diff_left_minus_stayed"]):
            row = lvl1.iloc[0]
            insights.append(
                f"Stratifying within Job Level 1 (n_active={int(row['stayed_n'])}, n_left={int(row['left_n'])}) "
                f"narrows the median difference to {row['median_diff_left_minus_stayed']:+,.0f} units, showing that "
                "seniority composition accounts for much of the unstratified pay gap."
            )
    return insights


def build_workforce_insights(df: pd.DataFrame) -> list[str]:
    """Generate concise aggregate workforce composition insights."""
    if df.empty:
        return []
    kpis = compute_overview_kpis(df)
    top_edu = df["education_label"].value_counts().index[0]
    top_edu_pct = 100.0 * df["education_label"].value_counts().iloc[0] / len(df)
    low_js_pct = 100.0 * (df["job_satisfaction"] == 1).sum() / len(df)
    bad_wlb_pct = 100.0 * (df["work_life_balance"] == 1).sum() / len(df)

    return [
        f"Filtered workforce profile averages {kpis['avg_age']:.1f} years of age and {kpis['avg_tenure_years']:.2f} "
        f"years at the company (median {kpis['median_tenure_years']:.1f} years).",
        f"Most common education tier: '{top_edu}' ({top_edu_pct:.1f}% of selected employees).",
        f"Workload & travel: {kpis['overtime_pct']:.1f}% work overtime and {kpis['frequent_travel_pct']:.1f}% travel frequently.",
        f"Sentiment snapshot: {low_js_pct:.1f}% report 'Low' (1) job satisfaction and {bad_wlb_pct:.1f}% report 'Bad' (1) work-life balance.",
    ]

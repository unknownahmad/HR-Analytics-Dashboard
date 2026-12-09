"""Statistical hypothesis testing, effect sizes, CIs, and multiple-testing correction."""

import math
from collections.abc import Sequence
from itertools import combinations

import numpy as np
import pandas as pd
from scipy import stats


def wilson_confidence_interval(
    successes: int,
    total: int,
    confidence: float = 0.95,
) -> tuple[float, float]:
    """Compute the Wilson score confidence interval (proportions in [0.0, 1.0])."""
    if total <= 0:
        return 0.0, 0.0
    if successes < 0 or successes > total:
        raise ValueError(f"successes ({successes}) must be between 0 and total ({total}).")

    z = float(stats.norm.ppf(1.0 - (1.0 - confidence) / 2.0))
    p = successes / total
    z2 = z * z
    denom = 1.0 + z2 / total
    center = (p + z2 / (2.0 * total)) / denom
    half_width = (z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * total)) / total)) / denom
    low = 0.0 if successes == 0 else max(0.0, center - half_width)
    high = 1.0 if successes == total else min(1.0, center + half_width)
    return low, high


def interpret_cramers_v(v: float, df_min: int) -> str:
    """Interpret Cramér's V magnitude adjusted by min(rows-1, cols-1) (Cohen's guidelines)."""
    if df_min <= 0 or v <= 0:
        return "Negligible"
    # Scale thresholds by sqrt(df_min) equivalent to Cohen's w / df_min conventions.
    if df_min == 1:
        small, medium, large = 0.10, 0.30, 0.50
    elif df_min == 2:
        small, medium, large = 0.07, 0.21, 0.35
    else:
        small, medium, large = 0.06, 0.17, 0.29

    if v < small:
        return "Negligible"
    if v < medium:
        return "Small"
    if v < large:
        return "Moderate"
    return "Large"


def interpret_rank_biserial(r: float) -> str:
    """Interpret absolute rank-biserial correlation magnitude."""
    abs_r = abs(r)
    if abs_r < 0.10:
        return "Negligible"
    if abs_r < 0.30:
        return "Small"
    if abs_r < 0.50:
        return "Moderate"
    return "Large"


def interpret_epsilon_squared(eps2: float) -> str:
    """Interpret Kruskal-Wallis epsilon-squared effect size."""
    if eps2 < 0.01:
        return "Negligible"
    if eps2 < 0.06:
        return "Small"
    if eps2 < 0.14:
        return "Moderate"
    return "Large"


def apply_holm_correction(
    p_values: Sequence[float],
    alpha: float = 0.05,
) -> tuple[list[float], list[bool]]:
    """Apply Holm-Bonferroni step-down multiple-testing correction, preserving input order."""
    m = len(p_values)
    if m == 0:
        return [], []

    indexed = sorted(enumerate(p_values), key=lambda pair: float(pair[1]))
    adjusted = [1.0] * m
    running_max = 0.0

    for rank_idx, (orig_idx, raw_p) in enumerate(indexed):
        factor = m - rank_idx
        scaled = min(1.0, float(raw_p) * factor)
        running_max = max(running_max, scaled)
        adjusted[orig_idx] = running_max

    rejected = [adj_p < alpha for adj_p in adjusted]
    return adjusted, rejected


def chi_square_independence(
    df: pd.DataFrame,
    feature_col: str,
    target_col: str = "attrition",
    alpha: float = 0.05,
) -> dict[str, object]:
    """Run Chi-square test of independence (with Fisher fallback for sparse 2x2 tables)."""
    if feature_col not in df.columns or target_col not in df.columns:
        raise KeyError(f"Columns '{feature_col}' and '{target_col}' must exist in DataFrame.")

    clean = df[[feature_col, target_col]].dropna()
    n_dropped = int(len(df) - len(clean))
    n_used = int(len(clean))
    if n_used == 0:
        raise ValueError(f"No non-missing observations for '{feature_col}' vs '{target_col}'.")

    contingency = pd.crosstab(clean[feature_col], clean[target_col])
    n_rows, n_cols = contingency.shape
    df_min = min(n_rows - 1, n_cols - 1)

    null_h = f"'{feature_col}' and '{target_col}' are independent in the workforce snapshot."
    alt_h = f"'{feature_col}' and '{target_col}' are associated (not independent)."

    if n_rows < 2 or n_cols < 2:
        return {
            "feature": feature_col,
            "target": target_col,
            "test_used": "Not applicable (constant variable)",
            "null_hypothesis": null_h,
            "alternative_hypothesis": alt_h,
            "statistic": 0.0,
            "dof": 0,
            "p_value": 1.0,
            "cramers_v": 0.0,
            "effect_size_label": "Negligible",
            "min_expected_freq": float(n_used),
            "assumption_met": False,
            "reject_null": False,
            "n_used": n_used,
            "n_dropped_missing": n_dropped,
        }

    chi2, p_chi2, dof, expected = stats.chi2_contingency(contingency, correction=False)
    min_expected = float(np.min(expected))
    low_expected_cells = int(np.sum(expected < 5.0))
    total_cells = int(expected.size)

    if n_rows == 2 and n_cols == 2 and min_expected < 5.0:
        _, p_val = stats.fisher_exact(contingency)
        test_used = "Fisher's exact test (2x2 with expected count < 5)"
        assumption_met = True
    else:
        p_val = float(p_chi2)
        assumption_met = (min_expected >= 1.0) and (low_expected_cells / total_cells <= 0.20)
        test_used = "Pearson chi-square"

    cramers_v = math.sqrt(float(chi2) / (n_used * df_min)) if (n_used * df_min) > 0 else 0.0

    return {
        "feature": feature_col,
        "target": target_col,
        "test_used": test_used,
        "null_hypothesis": null_h,
        "alternative_hypothesis": alt_h,
        "statistic": round(float(chi2), 4),
        "dof": int(dof),
        "p_value": float(p_val),
        "cramers_v": round(cramers_v, 4),
        "effect_size_label": interpret_cramers_v(cramers_v, df_min),
        "min_expected_freq": round(min_expected, 2),
        "assumption_met": bool(assumption_met),
        "reject_null": bool(float(p_val) < alpha),
        "n_used": n_used,
        "n_dropped_missing": n_dropped,
    }


def mann_whitney_comparison(
    df: pd.DataFrame,
    numeric_col: str,
    group_col: str = "attrition",
    group_a: object = "Yes",
    group_b: object = "No",
    alpha: float = 0.05,
) -> dict[str, object]:
    """Compare two independent groups with two-sided Mann-Whitney U and rank-biserial r."""
    if numeric_col not in df.columns or group_col not in df.columns:
        raise KeyError(f"Columns '{numeric_col}' and '{group_col}' must exist in DataFrame.")

    clean = df[[numeric_col, group_col]].dropna()
    series_a = pd.to_numeric(clean.loc[clean[group_col] == group_a, numeric_col], errors="coerce").dropna()
    series_b = pd.to_numeric(clean.loc[clean[group_col] == group_b, numeric_col], errors="coerce").dropna()

    n_a, n_b = int(len(series_a)), int(len(series_b))
    if n_a == 0 or n_b == 0:
        raise ValueError(
            f"Both groups '{group_a}' (n={n_a}) and '{group_b}' (n={n_b}) must be non-empty."
        )

    med_a = float(series_a.median())
    med_b = float(series_b.median())

    if pd.concat([series_a, series_b]).nunique() <= 1:
        u_stat = (n_a * n_b) / 2.0
        p_val = 1.0
        r_rb = 0.0
    else:
        res = stats.mannwhitneyu(series_a, series_b, alternative="two-sided")
        u_stat = float(res.statistic)
        p_val = float(res.pvalue)
        # Positive rank-biserial r means group_a values tend to exceed group_b values.
        r_rb = (2.0 * u_stat) / (n_a * n_b) - 1.0

    return {
        "variable": numeric_col,
        "group_col": group_col,
        "group_a": str(group_a),
        "group_b": str(group_b),
        "n_a": n_a,
        "n_b": n_b,
        "median_a": round(med_a, 2),
        "median_b": round(med_b, 2),
        "median_diff": round(med_a - med_b, 2),
        "null_hypothesis": f"The distribution of '{numeric_col}' is identical across '{group_a}' and '{group_b}'.",
        "alternative_hypothesis": f"The distribution of '{numeric_col}' differs between '{group_a}' and '{group_b}'.",
        "u_statistic": round(u_stat, 2),
        "p_value": p_val,
        "rank_biserial_r": round(r_rb, 4),
        "effect_size_label": interpret_rank_biserial(r_rb),
        "reject_null": bool(p_val < alpha),
    }


def kruskal_wallis_comparison(
    df: pd.DataFrame,
    numeric_col: str,
    group_col: str,
    alpha: float = 0.05,
) -> dict[str, object]:
    """Compare three or more independent groups using Kruskal-Wallis H and epsilon-squared."""
    if numeric_col not in df.columns or group_col not in df.columns:
        raise KeyError(f"Columns '{numeric_col}' and '{group_col}' must exist in DataFrame.")

    clean = df[[numeric_col, group_col]].dropna().copy()
    clean[numeric_col] = pd.to_numeric(clean[numeric_col], errors="coerce")
    clean = clean.dropna(subset=[numeric_col])

    groups: list[pd.Series] = []
    group_sizes: dict[str, int] = {}
    group_medians: dict[str, float] = {}

    for grp, grp_df in clean.groupby(group_col, observed=True):
        vals = grp_df[numeric_col]
        if len(vals) > 0:
            groups.append(vals)
            group_sizes[str(grp)] = int(len(vals))
            group_medians[str(grp)] = round(float(vals.median()), 2)

    k = len(groups)
    n_total = sum(group_sizes.values())
    if k < 2:
        raise ValueError(f"Kruskal-Wallis requires at least 2 non-empty groups; found {k}.")

    if clean[numeric_col].nunique() <= 1:
        h_stat = 0.0
        p_val = 1.0
        eps2 = 0.0
    else:
        res = stats.kruskal(*groups)
        h_stat = float(res.statistic)
        p_val = float(res.pvalue)
        eps2 = max(0.0, (h_stat - k + 1.0) / (n_total - k)) if n_total > k else 0.0

    return {
        "variable": numeric_col,
        "group_col": group_col,
        "num_groups": k,
        "total_n": n_total,
        "group_sizes": group_sizes,
        "group_medians": group_medians,
        "null_hypothesis": f"All '{group_col}' groups share the same '{numeric_col}' distribution.",
        "alternative_hypothesis": f"At least one '{group_col}' group differs in '{numeric_col}'.",
        "h_statistic": round(h_stat, 4),
        "p_value": p_val,
        "epsilon_squared": round(eps2, 4),
        "effect_size_label": interpret_epsilon_squared(eps2),
        "reject_null": bool(p_val < alpha),
    }


def pairwise_mann_whitney_posthoc(
    df: pd.DataFrame,
    numeric_col: str,
    group_col: str,
    alpha: float = 0.05,
) -> pd.DataFrame:
    """Run pairwise Mann-Whitney U post-hoc comparisons with Holm-Bonferroni correction."""
    clean = df[[numeric_col, group_col]].dropna()
    levels = sorted(clean[group_col].unique().tolist(), key=str)

    records: list[dict[str, object]] = []
    for grp_a, grp_b in combinations(levels, 2):
        res = mann_whitney_comparison(
            clean,
            numeric_col=numeric_col,
            group_col=group_col,
            group_a=grp_a,
            group_b=grp_b,
            alpha=alpha,
        )
        records.append(res)

    posthoc_df = pd.DataFrame(records)
    if posthoc_df.empty:
        return posthoc_df

    adj_p, rejected = apply_holm_correction(posthoc_df["p_value"].tolist(), alpha=alpha)
    posthoc_df["p_value_holm"] = adj_p
    posthoc_df["reject_null_holm"] = rejected
    return posthoc_df[
        [
            "group_a",
            "group_b",
            "n_a",
            "n_b",
            "median_a",
            "median_b",
            "median_diff",
            "u_statistic",
            "p_value",
            "p_value_holm",
            "rank_biserial_r",
            "effect_size_label",
            "reject_null_holm",
        ]
    ]


def run_statistical_test_suite(
    df: pd.DataFrame,
    alpha: float = 0.05,
) -> dict[str, pd.DataFrame]:
    """Execute all curated Chi-square, Mann-Whitney U, Kruskal-Wallis, and post-hoc tests."""
    chi_features = [
        "over_time",
        "department",
        "business_travel",
        "job_role",
        "age_group",
        "tenure_band",
        "marital_status",
        "gender",
        "job_satisfaction",
        "work_life_balance",
    ]
    chi_rows = [chi_square_independence(df, feat, alpha=alpha) for feat in chi_features if feat in df.columns]
    chi_df = pd.DataFrame(chi_rows)
    if not chi_df.empty:
        adj_p, rej = apply_holm_correction(chi_df["p_value"].tolist(), alpha=alpha)
        chi_df["p_value_holm"] = adj_p
        chi_df["reject_null_holm"] = rej
        chi_df = chi_df.sort_values("cramers_v", ascending=False).reset_index(drop=True)

    mw_features = [
        "monthly_income",
        "total_working_years",
        "age",
        "years_at_company",
        "years_in_current_role",
        "years_with_curr_manager",
        "distance_from_home",
        "job_satisfaction",
        "environment_satisfaction",
        "work_life_balance",
    ]
    mw_rows = [
        mann_whitney_comparison(df, col, group_col="attrition", group_a="Yes", group_b="No", alpha=alpha)
        for col in mw_features
        if col in df.columns
    ]
    mw_df = pd.DataFrame(mw_rows)
    if not mw_df.empty:
        adj_p, rej = apply_holm_correction(mw_df["p_value"].tolist(), alpha=alpha)
        mw_df["p_value_holm"] = adj_p
        mw_df["reject_null_holm"] = rej
        mw_df = mw_df.assign(_abs_r=mw_df["rank_biserial_r"].abs()).sort_values(
            "_abs_r", ascending=False
        ).drop(columns=["_abs_r"]).reset_index(drop=True)

    kw_specs = [
        ("monthly_income", "department"),
        ("years_at_company", "department"),
        ("monthly_income", "job_level"),
    ]
    kw_rows = [
        kruskal_wallis_comparison(df, num_col, grp_col, alpha=alpha)
        for num_col, grp_col in kw_specs
        if num_col in df.columns and grp_col in df.columns
    ]
    kw_df = pd.DataFrame(kw_rows)
    if not kw_df.empty:
        adj_p, rej = apply_holm_correction(kw_df["p_value"].tolist(), alpha=alpha)
        kw_df["p_value_holm"] = adj_p
        kw_df["reject_null_holm"] = rej

    results: dict[str, pd.DataFrame] = {
        "chi_square": chi_df,
        "mann_whitney": mw_df,
        "kruskal_wallis": kw_df,
    }

    if not kw_df.empty:
        for row in kw_df.itertuples(index=False):
            key = f"posthoc_{row.variable}_by_{row.group_col}"
            if row.reject_null_holm:
                results[key] = pairwise_mann_whitney_posthoc(
                    df, numeric_col=row.variable, group_col=row.group_col, alpha=alpha
                )
            else:
                results[key] = pd.DataFrame()

    return results

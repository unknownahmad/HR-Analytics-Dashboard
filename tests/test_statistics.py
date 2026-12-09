"""Unit tests for hypothesis testing, effect sizes, CIs, and Holm correction."""

import numpy as np
import pandas as pd
import pytest

from hr_analytics.statistics import (
    apply_holm_correction,
    chi_square_independence,
    kruskal_wallis_comparison,
    mann_whitney_comparison,
    pairwise_mann_whitney_posthoc,
    wilson_confidence_interval,
)


def test_wilson_confidence_interval_edge_and_standard_cases() -> None:
    """Wilson CI handles 0%, 100%, empty total, and standard proportions accurately."""
    assert wilson_confidence_interval(0, 0) == (0.0, 0.0)

    low_zero, high_zero = wilson_confidence_interval(0, 50)
    assert low_zero == 0.0
    assert 0.0 < high_zero < 0.15

    low_full, high_full = wilson_confidence_interval(50, 50)
    assert 0.85 < low_full < 1.0
    assert high_full == 1.0

    low, high = wilson_confidence_interval(237, 1470)
    assert 0.14 < low < 0.1612 < high < 0.19

    with pytest.raises(ValueError, match="successes"):
        wilson_confidence_interval(10, 5)


def test_apply_holm_correction_preserves_order_and_caps_at_one() -> None:
    """Holm-Bonferroni step-down adjustment matches manual calculation and preserves order."""
    raw_p = [0.04, 0.005, 0.60, 0.015]
    adj_p, rejected = apply_holm_correction(raw_p, alpha=0.05)

    # Sorted raw p: 0.005 (x4=0.02), 0.015 (x3=0.045), 0.04 (x2=0.08), 0.60 (x1=0.60)
    assert adj_p == pytest.approx([0.08, 0.02, 0.60, 0.045])
    assert rejected == [False, True, False, True]
    assert apply_holm_correction([]) == ([], [])


def test_chi_square_independence_detects_association_and_uses_fisher_fallback() -> None:
    """Chi-square detects clear association, handles missing rows, and falls back to Fisher on sparse 2x2."""
    rows = (
        [{"feature": "Yes", "attrition": "Yes"}] * 20
        + [{"feature": "Yes", "attrition": "No"}] * 5
        + [{"feature": "No", "attrition": "Yes"}] * 5
        + [{"feature": "No", "attrition": "No"}] * 30
        + [{"feature": None, "attrition": "Yes"}]
    )
    df = pd.DataFrame(rows)
    res = chi_square_independence(df, "feature", "attrition")

    assert res["test_used"] == "Pearson chi-square"
    assert res["n_used"] == 60
    assert res["n_dropped_missing"] == 1
    assert res["reject_null"] is True
    assert 0.0 < res["cramers_v"] <= 1.0

    # Sparse 2x2 table triggers Fisher's exact test
    sparse_df = pd.DataFrame(
        [
            {"feature": "A", "attrition": "Yes"},
            {"feature": "A", "attrition": "Yes"},
            {"feature": "A", "attrition": "No"},
            {"feature": "B", "attrition": "No"},
            {"feature": "B", "attrition": "No"},
            {"feature": "B", "attrition": "No"},
        ]
    )
    sparse_res = chi_square_independence(sparse_df, "feature", "attrition")
    assert "Fisher" in sparse_res["test_used"]


def test_chi_square_constant_variable_returns_non_significant() -> None:
    """Constant categorical columns return p=1.0 and Cramér's V=0.0 cleanly."""
    df = pd.DataFrame({"feature": ["Same"] * 10, "attrition": ["Yes"] * 4 + ["No"] * 6})
    res = chi_square_independence(df, "feature", "attrition")

    assert res["p_value"] == 1.0
    assert res["cramers_v"] == 0.0
    assert res["reject_null"] is False


def test_mann_whitney_comparison_effect_size_and_edge_cases() -> None:
    """Mann-Whitney computes medians, rank-biserial r, and handles constant or empty groups."""
    df = pd.DataFrame(
        {
            "attrition": ["Yes"] * 6 + ["No"] * 6,
            "income": [100, 110, 120, 130, 140, 150, 500, 520, 540, 560, 580, 600],
            "flat": [5] * 12,
        }
    )

    res = mann_whitney_comparison(df, "income", group_col="attrition")
    assert res["median_a"] == 125.0
    assert res["median_b"] == 550.0
    assert res["rank_biserial_r"] == pytest.approx(-1.0)
    assert res["effect_size_label"] == "Large"
    assert res["reject_null"] is True

    flat_res = mann_whitney_comparison(df, "flat", group_col="attrition")
    assert flat_res["p_value"] == 1.0
    assert flat_res["rank_biserial_r"] == 0.0

    with pytest.raises(ValueError, match="non-empty"):
        mann_whitney_comparison(df[df["attrition"] == "No"], "income", group_col="attrition")


def test_kruskal_wallis_and_posthoc_holm_correction() -> None:
    """Kruskal-Wallis and pairwise post-hoc tests detect multi-group differences with Holm adjustment."""
    df = pd.DataFrame(
        {
            "dept": ["A"] * 6 + ["B"] * 6 + ["C"] * 6,
            "val": [10, 12, 14, 16, 18, 20, 50, 52, 54, 56, 58, 60, 100, 102, 104, 106, 108, 110],
            "flat": [1] * 18,
        }
    )

    kw = kruskal_wallis_comparison(df, "val", "dept")
    assert kw["num_groups"] == 3
    assert kw["reject_null"] is True
    assert 0.5 < kw["epsilon_squared"] <= 1.0

    posthoc = pairwise_mann_whitney_posthoc(df, "val", "dept")
    assert len(posthoc) == 3
    assert posthoc["reject_null_holm"].all()

    kw_flat = kruskal_wallis_comparison(df, "flat", "dept")
    assert kw_flat["h_statistic"] == 0.0
    assert kw_flat["p_value"] == 1.0

    with pytest.raises(ValueError, match="at least 2"):
        kruskal_wallis_comparison(df[df["dept"] == "A"], "val", "dept")

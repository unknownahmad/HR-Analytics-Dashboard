# Exploratory Data Analysis & Statistical Inference Report

**Dataset:** IBM HR Analytics Employee Attrition & Performance (Cleaned Snapshot: `1,470` records × `36` cleaned columns; `45` columns in `vw_employee_analytics` with decoded ordinal labels)  
**Analysis Date:** December 2026  
**Scope:** Descriptive EDA, snapshot attrition proportions, compensation & satisfaction patterns, and non-parametric / categorical statistical hypothesis testing (`alpha = 0.05` with Holm–Bonferroni correction).

---

## 1. Executive Summary

Across `1,470` synthetic employee records in the point-in-time snapshot, **`237` employees (`16.12%`, 95% Wilson CI: `14.33%–18.09%`)** are recorded as having left the organization (`Attrition = Yes`), while **`1,233` (`83.88%`)** remain active (`Attrition = No`).

- **Strongest statistical associations with attrition** (all `p_holm < 0.001` after Holm–Bonferroni correction): **overtime status** (`30.53%` vs. `10.44%`, Cramér's `V = 0.2461`), **job role** (`39.76%` for Sales Representatives vs. `2.50%` for Research Directors, `V = 0.2421`), **tenure band** (`34.88%` in `0-1 yrs` vs. `10.38%` in `10+ yrs`, `V = 0.2271`), and **age group** (`35.77%` in `18-25` vs. `9.19%` in `36-45`, `V = 0.2011`).
- **Compensation confounding uncovered by stratification:** Unstratified median `MonthlyIncome` for departed employees (`3,202.00`) is `2,002.00` units lower than for active staff (`5,204.00`, Mann–Whitney `r = -0.3113`). However, `60.34%` of all departures (`143/237`) occur at `JobLevel = 1`. When stratified within `job_level`, median differences shrink substantially (`-282.00` at Level 1, `+11.50` at Level 2, `-95.50` at Level 3), showing that seniority mix explains much of the raw pay gap.
- **Demographic parity check:** `Gender` (`17.01%` Male vs. `14.80%` Female) shows **no statistically significant association** with attrition (`chi2 = 1.2752`, `p_holm = 0.2588`, `V = 0.0295`).

---

## 2. Dataset Overview & Data Quality

- **Source & Integrity:** Loaded directly from `postgresql:hr_analytics.vw_employee_analytics` (`1,470` rows × `45` columns, reconciled 100% with `data/processed/hr_employees_clean.csv`).
- **Completeness & Uniqueness:** `0` missing values, `0` exact duplicate rows, and `1,470` unique positive `employee_number` identifiers.
- **Constant & Near-Constant Columns:** Three zero-variance columns (`EmployeeCount = 1`, `Over18 = 'Y'`, `StandardHours = 80`) were removed and logged during Batch 2 cleaning. Among retained numeric fields, `performance_rating` is near-constant: despite a documented 1–4 scale, only levels `3` (`1,244`, `84.63%`) and `4` (`226`, `15.37%`) appear.
- **Skewness & Outliers (Retained):** Right-skewed distributions appear in `monthly_income` (`skewness = 1.370`, `114` upper Tukey IQR outliers = `7.76%`), `years_at_company` (`skewness = 1.765`, `104` outliers = `7.07%`), `years_since_last_promotion` (`skewness = 1.984`, `107` outliers = `7.28%`), and `total_working_years` (`skewness = 1.117`, `63` outliers = `4.29%`). **No outliers were deleted**, because these upper-tail values represent legitimate senior executives (`JobLevel` 4–5) and long-tenured personnel.

| Numerical Feature | Mean | Std Dev | Min | Q25 | Median | Q75 | Max | IQR | Skewness | IQR Outliers (%) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `age` | 36.92 | 9.14 | 18.0 | 30.0 | 36.0 | 43.0 | 60.0 | 13.0 | 0.413 | 0 (0.00%) |
| `monthly_income` | 6,502.93 | 4,707.96 | 1,009.0 | 2,911.0 | 4,919.0 | 8,379.0 | 19,999.0 | 5,468.0 | 1.370 | 114 (7.76%) |
| `daily_rate` | 802.49 | 403.51 | 102.0 | 465.0 | 802.0 | 1,157.0 | 1,499.0 | 692.0 | -0.004 | 0 (0.00%) |
| `distance_from_home` | 9.19 | 8.11 | 1.0 | 2.0 | 7.0 | 14.0 | 29.0 | 12.0 | 0.958 | 0 (0.00%) |
| `total_working_years` | 11.28 | 7.78 | 0.0 | 6.0 | 10.0 | 15.0 | 40.0 | 9.0 | 1.117 | 63 (4.29%) |
| `years_at_company` | 7.01 | 6.13 | 0.0 | 3.0 | 5.0 | 9.0 | 40.0 | 6.0 | 1.765 | 104 (7.07%) |
| `years_in_current_role` | 4.23 | 3.62 | 0.0 | 2.0 | 3.0 | 7.0 | 18.0 | 5.0 | 0.917 | 21 (1.43%) |
| `years_since_last_promotion` | 2.19 | 3.22 | 0.0 | 0.0 | 1.0 | 3.0 | 15.0 | 3.0 | 1.984 | 107 (7.28%) |
| `years_with_curr_manager` | 4.12 | 3.57 | 0.0 | 2.0 | 3.0 | 7.0 | 17.0 | 5.0 | 0.833 | 14 (0.95%) |
| `percent_salary_hike` | 15.21 | 3.66 | 11.0 | 12.0 | 14.0 | 18.0 | 25.0 | 6.0 | 0.821 | 0 (0.00%) |

---

## 3. Workforce Composition

- **Departments:** `Research & Development` (`961`, `65.37%`), `Sales` (`446`, `30.34%`), `Human Resources` (`63`, `4.29%`).
- **Largest Job Roles:** `Sales Executive` (`326`, `22.18%`), `Research Scientist` (`292`, `19.86%`), `Laboratory Technician` (`259`, `17.62%`), `Manufacturing Director` (`145`, `9.86%`), `Healthcare Representative` (`131`, `8.91%`), `Manager` (`102`, `6.94%`), `Sales Representative` (`83`, `5.65%`), `Research Director` (`80`, `5.44%`), and `Human Resources` (`52`, `3.54%`).
- **Demographics & Work Characteristics:** `60.00%` Male (`882`) / `40.00%` Female (`588`); `45.78%` Married (`673`), `31.97%` Single (`470`), `22.24%` Divorced (`327`); `41.22%` aged `26-35` (`606`); `71.70%` non-overtime (`1,054`) vs. `28.30%` overtime (`416`); `70.95%` `Travel Rarely` (`1,043`), `18.84%` `Travel Frequently` (`277`), `10.20%` `Non-Travel` (`150`).

See [`reports/figures/01_workforce_composition.png`](figures/01_workforce_composition.png) and [`reports/figures/02_numeric_distributions.png`](figures/02_numeric_distributions.png).

---

## 4. Attrition Patterns (Snapshot Proportions vs. Exit Shares)

Every attrition percentage below uses `employees_left / total_employees_in_group * 100`. Because group sizes differ widely, **within-group attrition proportion** and **share of all `237` departures** tell complementary stories:

### Department & Job Role

| Segment | Total | Active | Left | Group Attrition % (95% Wilson CI) | Share of All 237 Exits |
| :--- | ---: | ---: | ---: | :---: | ---: |
| **Dept: Sales** | 446 | 354 | 92 | **20.63%** (`17.13%–24.63%`) | 38.82% |
| **Dept: Human Resources** | 63 | 51 | 12 | **19.05%** (`11.25%–30.41%`) | 5.06% |
| **Dept: Research & Development** | 961 | 828 | 133 | **13.84%** (`11.80%–16.17%`) | **56.12%** |
| **Role: Sales Representative** | 83 | 50 | 33 | **39.76%** (`29.91%–50.52%`) | 13.92% |
| **Role: Laboratory Technician** | 259 | 197 | 62 | **23.94%** (`19.15%–29.49%`) | **26.16%** |
| **Role: Human Resources** | 52 | 40 | 12 | **23.08%** (`13.72%–36.13%`) | 5.06% |
| **Role: Sales Executive** | 326 | 269 | 57 | **17.48%** (`13.75%–21.98%`) | 24.05% |
| **Role: Research Scientist** | 292 | 245 | 47 | **16.10%** (`12.33%–20.75%`) | 19.83% |
| **Role: Manufacturing Director** | 145 | 135 | 10 | **6.90%** (`3.79%–12.23%`) | 4.22% |
| **Role: Healthcare Representative** | 131 | 122 | 9 | **6.87%** (`3.66%–12.54%`) | 3.80% |
| **Role: Manager** | 102 | 97 | 5 | **4.90%** (`2.11%–10.97%`) | 2.11% |
| **Role: Research Director** | 80 | 78 | 2 | **2.50%** (`0.69%–8.66%`) | 0.84% |

### Tenure, Age, Overtime, Travel & Combined Cohorts

- **Tenure (`years_at_company`):** `0-1 yrs` has **`34.88%`** attrition (`75/215`, CI `28.83%–41.47%`; `31.65%` of exits) vs. `18.08%` in `2-4 yrs` (`66/365`), `11.07%` in `5-9 yrs` (`58/524`), and `10.38%` in `10+ yrs` (`38/366`).
- **Age Group:** `18-25` has **`35.77%`** attrition (`44/123`, CI `27.85%–44.56%`), dropping to `19.14%` (`26-35`, `116/606` — `48.95%` of all departures), `9.19%` (`36-45`), `11.50%` (`46-55`), and `17.02%` (`56+`, `n=47`).
- **Overtime:** `OverTime = Yes` shows **`30.53%`** attrition (`127/416`, CI `26.30%–35.12%`; `53.59%` of exits) vs. **`10.44%`** for `OverTime = No` (`110/1,054`, CI `8.73%–12.43%`).
- **Business Travel:** `Travel Frequently` shows **`24.91%`** (`69/277`) vs. `Travel Rarely` (`14.96%`, `156/1,043`) and `Non-Travel` (`8.00%`, `12/150`).
- **Aggregate Multi-Factor Cohorts:** Within `Sales` + `OverTime = Yes`, attrition is **`37.50%`** (`48/128`) vs. `13.84%` for `Sales` + `No`. Across `OverTime = Yes` + `0-1 yrs` tenure, snapshot attrition reaches **`55.07%`** (`38/69`, `16.03%` of exits) vs. **`6.07%`** (`23/379`) for `OverTime = No` + `5-9 yrs`.

See [`reports/figures/03_attrition_dept_role.png`](figures/03_attrition_dept_role.png), [`04_attrition_tenure_age.png`](figures/04_attrition_tenure_age.png), and [`05_overtime_travel_attrition.png`](figures/05_overtime_travel_attrition.png).

---

## 5. Compensation Analysis (Unspecified Currency Units)

- **By Department (Medians & IQRs):** `Sales` has the highest median `MonthlyIncome` (`5,754.50`, IQR `4,330.50`, mean `6,959.17`), followed by `Research & Development` (`4,374.00`, IQR `4,914.00`, mean `6,281.25`) and `Human Resources` (`3,886.00`, IQR `5,768.50`, mean `6,654.51`).
- **Active vs. Left (Unstratified vs. Stratified):**
  - Unstratified: Active median `5,204.00` (mean `6,832.74`, `n=1,233`) vs. Left median `3,202.00` (mean `4,787.09`, `n=237`), raw gap `-2,002.00`.
  - Stratified by `job_level`:
    - `Level 1` (`n_stay=400`, `n_left=143`): Stayed median `2,719.00` vs. Left `2,437.00` (`-282.00`).
    - `Level 2` (`n_stay=482`, `n_left=52`): Stayed median `5,334.50` vs. Left `5,346.00` (`+11.50`).
    - `Level 3` (`n_stay=186`, `n_left=32`): Stayed median `9,982.50` vs. Left `9,887.00` (`-95.50`).
    - `Level 4` (`n_stay=101`, `n_left=5`): Stayed median `16,307.00` vs. Left `13,194.00` (`-3,113.00`, small `n_left=5` caveat).
    - `Level 5` (`n_stay=64`, `n_left=5`): Stayed median `19,199.50` vs. Left `19,545.00` (`+345.50`, small `n_left=5` caveat).
- **Structural Spearman Correlations:** `monthly_income` correlates tightly with `job_level` (`r = 0.920`) and `total_working_years` (`r = 0.710`), and moderately with `age` (`r = 0.472`) and `years_at_company` (`r = 0.464`).

See [`06_income_dept_attrition.png`](figures/06_income_dept_attrition.png), [`07_stratified_income_job_level.png`](figures/07_stratified_income_job_level.png), and [`09_spearman_correlation_heatmap.png`](figures/09_spearman_correlation_heatmap.png).

---

## 6. Satisfaction & Work-Life Balance Analysis

- **Job Satisfaction:** `1: Low` shows **`22.84%`** attrition (`66/289`) vs. `2: Medium` (`16.43%`, `46/280`), `3: High` (`16.52%`, `73/442`), and `4: Very High` (`11.33%`, `52/459`).
- **Environment Satisfaction:** `1: Low` shows **`25.35%`** attrition (`72/284`) vs. `14.98%` (`2: Medium`), `13.69%` (`3: High`), and `13.45%` (`4: Very High`).
- **Work-Life Balance:** `1: Bad` shows **`31.25%`** attrition (`25/80`, CI `22.15%–42.07%`) vs. `16.86%` (`2: Good`), `14.22%` (`3: Better`), and `17.65%` (`4: Best`).

See [`reports/figures/08_satisfaction_wlb_attrition.png`](figures/08_satisfaction_wlb_attrition.png).

---

## 7. Statistical Methodology

- **Significance Level:** `alpha = 0.05`.
- **Non-Parametric Rationale:** Key numeric fields (`monthly_income`, `years_at_company`, `total_working_years`) exhibit strong positive skewness, and satisfaction scores are 4-point ordinal scales. Therefore, two-group comparisons use **two-sided Mann–Whitney U** tests and multi-group comparisons use **Kruskal–Wallis H** tests rather than normality-dependent t-tests or ANOVA.
- **Categorical Tests:** **Pearson Chi-square tests of independence** (`correction=False`), checking expected cell frequencies (minimum expected count >= 5 verified across all 10 tested tables; Fisher's exact fallback implemented for sparse 2×2 tables).
- **Multiple-Testing Control:** **Holm–Bonferroni step-down correction** applied within each family of tests (`chi_square`, `mann_whitney`, `kruskal_wallis`, and pairwise post-hoc comparisons).
- **Effect Sizes & Uncertainty:** Cramér's `V`, rank-biserial correlation `r`, epsilon-squared `eps^2`, and 95% Wilson score confidence intervals are reported alongside p-values.

---

## 8. Hypothesis-Testing Results

### A. Chi-Square Tests of Independence (Target: `Attrition`)

| Feature | Test Used | $\chi^2$ | dof | Min Exp. | Raw p-value | Holm p-value | Cramér's V | Magnitude | Reject $H_0$ (Holm) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- | :---: |
| `over_time` | Pearson chi-square | 89.0439 | 1 | 67.07 | 3.86e-21 | 3.86e-20 | 0.2461 | Small | **Yes** |
| `job_role` | Pearson chi-square | 86.1903 | 8 | 8.38 | 2.75e-15 | 2.20e-14 | 0.2421 | Small | **Yes** |
| `tenure_band` | Pearson chi-square | 75.8112 | 3 | 34.66 | 2.43e-16 | 2.19e-15 | 0.2271 | Small | **Yes** |
| `age_group` | Pearson chi-square | 59.4387 | 4 | 7.58 | 3.81e-12 | 2.66e-11 | 0.2011 | Small | **Yes** |
| `marital_status` | Pearson chi-square | 46.1637 | 2 | 52.72 | 9.46e-11 | 5.67e-10 | 0.1772 | Small | **Yes** |
| `business_travel` | Pearson chi-square | 24.1824 | 2 | 24.18 | 5.61e-06 | 2.80e-05 | 0.1283 | Small | **Yes** |
| `job_satisfaction` | Pearson chi-square | 17.5051 | 3 | 45.14 | 5.56e-04 | 2.23e-03 | 0.1091 | Small | **Yes** |
| `work_life_balance` | Pearson chi-square | 16.3251 | 3 | 12.90 | 9.73e-04 | 2.92e-03 | 0.1054 | Small | **Yes** |
| `department` | Pearson chi-square | 10.7960 | 2 | 10.16 | 4.53e-03 | 9.05e-03 | 0.0857 | Negligible | **Yes** |
| `gender` | Pearson chi-square | 1.2752 | 1 | 94.80 | 2.59e-01 | 2.59e-01 | 0.0295 | Negligible | **No** |

### B. Mann–Whitney U Tests (`Left [n=237]` vs. `Active [n=1,233]`)

| Variable | Median (Left) | Median (Active) | Diff | $U$ | Raw p-value | Holm p-value | Rank-Biserial $r$ | Magnitude | Reject $H_0$ (Holm) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- | :---: |
| `total_working_years` | 7.0 | 10.0 | -3.0 | 100,524.0 | 2.40e-14 | 2.40e-13 | -0.3117 | Moderate | **Yes** |
| `monthly_income` | 3,202.0 | 5,204.0 | -2,002.0 | 100,590.5 | 2.95e-14 | 2.66e-13 | -0.3113 | Moderate | **Yes** |
| `years_at_company` | 3.0 | 6.0 | -3.0 | 102,550.5 | 2.92e-13 | 2.33e-12 | -0.2979 | Small | **Yes** |
| `years_in_current_role` | 2.0 | 3.0 | -1.0 | 105,171.5 | 4.43e-12 | 3.10e-11 | -0.2799 | Small | **Yes** |
| `years_with_curr_manager` | 2.0 | 3.0 | -1.0 | 106,337.0 | 1.81e-11 | 1.08e-10 | -0.2720 | Small | **Yes** |
| `age` | 32.0 | 36.0 | -4.0 | 106,829.5 | 5.30e-11 | 2.65e-10 | -0.2686 | Small | **Yes** |
| `job_satisfaction` | 3.0 | 3.0 | 0.0 | 123,318.0 | 7.96e-05 | 3.18e-04 | -0.1557 | Small | **Yes** |
| `environment_satisfaction` | 3.0 | 3.0 | 0.0 | 124,748.5 | 2.17e-04 | 6.52e-04 | -0.1459 | Small | **Yes** |
| `distance_from_home` | 9.0 | 7.0 | +2.0 | 164,225.5 | 2.39e-03 | 4.77e-03 | +0.1240 | Small | **Yes** |
| `work_life_balance` | 3.0 | 3.0 | 0.0 | 135,682.5 | 4.65e-02 | 4.65e-02 | -0.0712 | Negligible | **Yes** |

### C. Kruskal–Wallis H Tests & Post-Hoc Results

| Test | Groups | $H$ | Raw p-value | Holm p-value | $\varepsilon^2$ | Magnitude | Reject $H_0$ (Holm) |
| :--- | :---: | ---: | ---: | ---: | ---: | :--- | :---: |
| `monthly_income` by `job_level` | 5 | 1,245.1756 | 2.56e-268 | 7.68e-268 | 0.8472 | Large | **Yes** |
| `monthly_income` by `department` | 3 | 42.6186 | 5.57e-10 | 1.11e-09 | 0.0277 | Small | **Yes** |
| `years_at_company` by `department` | 3 | 2.0392 | 3.61e-01 | 3.61e-01 | 0.0000 | Negligible | **No** |

- **Post-hoc (`monthly_income` by `department`, Holm-corrected):** `Sales` (`5,754.5`) exceeds `Research & Development` (`4,374.0`, `p_holm = 3.29e-10`, `r = -0.2135`) and `Human Resources` (`3,886.0`, `p_holm = 1.13e-02`, `r = -0.2152`), whereas `HR` vs. `R&D` shows **no significant difference** (`p_holm = 0.6498`, `r = -0.0341`).
- **Post-hoc (`monthly_income` by `job_level`, Holm-corrected):** All 10 pairwise level comparisons are highly significant (`p_holm <= 6.11e-29`, `|r| >= 0.9305`).

---

## 9. Practical Significance vs. Statistical Significance

Because `n = 1,470` provides high statistical power, even subtle differences yield `p < 0.05`. Pairing p-values with effect sizes prevents over-interpreting weak signals:
- **`department` (`p_holm = 0.0091`, `V = 0.0857`)** and **`work_life_balance` (`p_holm = 0.0465`, `r = -0.0712`)** reach statistical significance, yet their effect sizes are small/negligible compared with **`over_time` (`V = 0.2461`)**, **`job_role` (`V = 0.2421`)**, and **`tenure_band` (`V = 0.2271`)**.
- **`gender`** is neither statistically (`p_holm = 0.2588`) nor practically (`V = 0.0295`) associated with attrition.

See [`reports/figures/10_effect_sizes_summary.png`](figures/10_effect_sizes_summary.png).

---

## 10. Main Findings (Observations vs. Evidence vs. Interpretation)

1. **Overtime & Early Tenure Are the Clearest Snapshot Correlates:**
   - *Descriptive:* `OverTime = Yes` attrition is `30.53%` vs. `10.44%`; `0-1 yrs` tenure is `34.88%`; combined `OverTime = Yes` & `0-1 yrs` reaches `55.07%` (`38/69`).
   - *Statistical Evidence:* Both `over_time` (`p_holm = 3.86e-20`, `V = 0.2461`) and `tenure_band` (`p_holm = 2.19e-15`, `V = 0.2271`) reject independence strongly; `years_at_company` is significantly lower among departed employees (`r = -0.2979`, `p_holm = 2.33e-12`).
   - *Interpretation:* Workload intensity and early onboarding retention represent the highest-priority areas for aggregate workforce diagnostics.
2. **Role-Level Analysis Matters More Than Department Aggregates:**
   - *Descriptive:* `R&D` shows `13.84%` overall attrition, yet `Laboratory Technician` inside `R&D` reaches `23.94%` (`62` exits). `Sales Representative` reaches `39.76%` (`33/83`).
   - *Statistical Evidence:* `job_role` (`V = 0.2421`) has nearly triple the effect size of `department` (`V = 0.0857`).
   - *Interpretation:* Department-level reporting masks distinct role-level turnover concentrations.
3. **Raw Pay Gap Reflects Seniority Concentration:**
   - *Descriptive / Statistical Evidence:* Unstratified `monthly_income` differs substantially (`r = -0.3113`, `p_holm = 2.66e-13`), yet `60.34%` of departures (`143/237`) occur in `JobLevel = 1`, and stratified median differences in Levels 1–3 shrink to `-282.0`, `+11.5`, and `-95.5`.
   - *Interpretation:* Lower median pay among departed workers largely reflects higher turnover among junior roles rather than uniform underpayment across all levels.

---

## 11. Limitations

1. **Synthetic Dataset:** Fictional data created by IBM data scientists; does not represent actual IBM employees or any real company.
2. **Cross-Sectional Snapshot:** No hire dates, termination dates, or longitudinal panel history exist; attrition % is a snapshot proportion and **must not** be interpreted as an annualized turnover rate.
3. **Unspecified Currency:** Compensation fields (`monthly_income`, rates) have no confirmed currency unit.
4. **Non-Causal Associations:** All Chi-square, Mann–Whitney, Kruskal–Wallis, and Spearman findings demonstrate statistical associations only, not causation.
5. **Aggregate-Only Scope:** No individual employee attrition risk scores or predictive ML classifiers were built.

---

## 12. Business Implications & Recommendations (Aggregate-Level)

1. **Audit Overtime Allocation in High-Attrition Roles & Early Cohorts:** Prioritize workload reviews in `Sales` (`37.50%` overtime attrition) and among employees in their first `0–1` years (`55.07%` when working overtime).
2. **Investigate Role-Specific Retention Drivers for `Sales Representative` and `Laboratory Technician`:** Together these two roles account for `40.08%` (`95/237`) of all exits despite representing `23.27%` (`342/1,470`) of total headcount; examine onboarding, travel load (`24.91%` attrition for frequent travelers), and career progression paths.
3. **Strengthen First-Year Onboarding & Manager Check-Ins:** `31.65%` of all departures occur within `0–1` years at the company; structured 90-day/6-month/12-month pulse surveys could help detect low job/environment satisfaction (`22.84%` / `25.35%`) early.
4. **Pair Compensation Reviews with Job-Level Benchmarking:** Evaluate Level 1 entry pay competitiveness (`-282` median gap vs. active Level 1 peers) alongside non-monetary drivers rather than relying solely on company-wide average pay metrics.

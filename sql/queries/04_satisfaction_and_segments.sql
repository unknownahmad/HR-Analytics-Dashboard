-- 04_satisfaction_and_segments.sql
-- Purpose: Examine ordinal job satisfaction and work-life balance patterns alongside
-- aggregate multi-factor employee cohort comparisons.
-- Caveat: Strictly aggregate, non-causal associations; no individual risk scoring.

-- 4.1 Attrition by Job Satisfaction (1 = Low to 4 = Very High)
SELECT
    job_satisfaction,
    job_satisfaction_label,
    COUNT(*) AS total_employees,
    COUNT(*) FILTER (WHERE NOT attrition_flag) AS active_employees,
    COUNT(*) FILTER (WHERE attrition_flag) AS employees_left,
    ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag) / NULLIF(COUNT(*), 0), 2) AS attrition_pct
FROM vw_employee_analytics
GROUP BY job_satisfaction, job_satisfaction_label
ORDER BY job_satisfaction ASC;

-- 4.2 Attrition by Work-Life Balance (1 = Bad to 4 = Best)
SELECT
    work_life_balance,
    work_life_balance_label,
    COUNT(*) AS total_employees,
    COUNT(*) FILTER (WHERE NOT attrition_flag) AS active_employees,
    COUNT(*) FILTER (WHERE attrition_flag) AS employees_left,
    ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag) / NULLIF(COUNT(*), 0), 2) AS attrition_pct
FROM vw_employee_analytics
GROUP BY work_life_balance, work_life_balance_label
ORDER BY work_life_balance ASC;

-- 4.3 Department x Overtime Attrition Comparison
WITH dept_ot AS (
    SELECT
        department,
        over_time,
        over_time_flag,
        COUNT(*) AS total_employees,
        COUNT(*) FILTER (WHERE attrition_flag) AS employees_left,
        ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag) / NULLIF(COUNT(*), 0), 2) AS attrition_pct
    FROM vw_employee_analytics
    GROUP BY department, over_time, over_time_flag
)
SELECT
    department,
    MAX(CASE WHEN NOT over_time_flag THEN total_employees END) AS no_ot_headcount,
    MAX(CASE WHEN NOT over_time_flag THEN attrition_pct END) AS no_ot_attrition_pct,
    MAX(CASE WHEN over_time_flag THEN total_employees END) AS ot_headcount,
    MAX(CASE WHEN over_time_flag THEN attrition_pct END) AS ot_attrition_pct,
    ROUND(
        MAX(CASE WHEN over_time_flag THEN attrition_pct END)
        - MAX(CASE WHEN NOT over_time_flag THEN attrition_pct END),
        2
    ) AS overtime_gap_pp
FROM dept_ot
GROUP BY department
ORDER BY overtime_gap_pp DESC;

-- 4.4 Aggregate Cohort Comparison: Overtime x Tenure Band (minimum cohort >= 15)
WITH org_rate AS (
    SELECT
        ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag) / NULLIF(COUNT(*), 0), 2) AS org_attrition_pct
    FROM vw_employee_analytics
)
SELECT
    e.over_time,
    e.tenure_band,
    COUNT(*) AS cohort_headcount,
    COUNT(*) FILTER (WHERE e.attrition_flag) AS employees_left,
    ROUND(100.0 * COUNT(*) FILTER (WHERE e.attrition_flag) / NULLIF(COUNT(*), 0), 2) AS cohort_attrition_pct,
    o.org_attrition_pct,
    ROUND(
        ROUND(100.0 * COUNT(*) FILTER (WHERE e.attrition_flag) / NULLIF(COUNT(*), 0), 2)
        - o.org_attrition_pct,
        2
    ) AS diff_vs_org_pp,
    ROUND(AVG(e.monthly_income), 2) AS avg_monthly_income
FROM vw_employee_analytics AS e
CROSS JOIN org_rate AS o
GROUP BY e.over_time, e.tenure_band, o.org_attrition_pct
HAVING COUNT(*) >= 15
ORDER BY cohort_attrition_pct DESC, cohort_headcount DESC;

-- 02_attrition_breakdown.sql
-- Purpose: Snapshot attrition proportions across departments, job roles, age groups,
-- tenure bands, overtime status, and business travel frequency.
-- Denominator: Total employee records within each group (NULLIF(COUNT(*), 0)).
-- Caveat: Snapshot proportion only; associations do not imply causality.

-- 2.1 Attrition by Department (benchmarked against organization average)
WITH org_baseline AS (
    SELECT
        ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag) / NULLIF(COUNT(*), 0), 2) AS org_attrition_pct
    FROM vw_employee_analytics
)
SELECT
    ds.department,
    ds.total_employees,
    ds.active_employees,
    ds.employees_left,
    ROUND(100.0 * ds.employees_left / NULLIF(SUM(ds.employees_left) OVER (), 0), 2) AS share_of_total_exits_pct,
    ds.attrition_pct,
    ob.org_attrition_pct,
    ROUND(ds.attrition_pct - ob.org_attrition_pct, 2) AS diff_vs_org_pp
FROM vw_department_summary AS ds
CROSS JOIN org_baseline AS ob
ORDER BY ds.attrition_pct DESC, ds.employees_left DESC;

-- 2.2 Attrition by Job Role (ranked highest to lowest)
SELECT
    job_role,
    total_employees,
    active_employees,
    employees_left,
    attrition_pct,
    attrition_rank,
    ROUND(100.0 * employees_left / NULLIF(SUM(employees_left) OVER (), 0), 2) AS share_of_total_exits_pct
FROM vw_job_role_summary
ORDER BY attrition_rank ASC, job_role ASC;

-- 2.3 Attrition by Age Group
SELECT
    age_group,
    COUNT(*) AS total_employees,
    COUNT(*) FILTER (WHERE NOT attrition_flag) AS active_employees,
    COUNT(*) FILTER (WHERE attrition_flag) AS employees_left,
    ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag) / NULLIF(COUNT(*), 0), 2) AS attrition_pct
FROM vw_employee_analytics
GROUP BY age_group
ORDER BY
    CASE age_group
        WHEN '18-25' THEN 1
        WHEN '26-35' THEN 2
        WHEN '36-45' THEN 3
        WHEN '46-55' THEN 4
        WHEN '56+' THEN 5
        ELSE 99
    END;

-- 2.4 Attrition by Tenure Band
SELECT
    tenure_band,
    COUNT(*) AS total_employees,
    COUNT(*) FILTER (WHERE NOT attrition_flag) AS active_employees,
    COUNT(*) FILTER (WHERE attrition_flag) AS employees_left,
    ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag) / NULLIF(COUNT(*), 0), 2) AS attrition_pct,
    ROUND(AVG(years_since_last_promotion), 2) AS avg_years_since_promotion
FROM vw_employee_analytics
GROUP BY tenure_band
ORDER BY
    CASE tenure_band
        WHEN '0-1 yrs' THEN 1
        WHEN '2-4 yrs' THEN 2
        WHEN '5-9 yrs' THEN 3
        WHEN '10+ yrs' THEN 4
        ELSE 99
    END;

-- 2.5 Attrition by Overtime Status
SELECT
    over_time,
    COUNT(*) AS total_employees,
    COUNT(*) FILTER (WHERE NOT attrition_flag) AS active_employees,
    COUNT(*) FILTER (WHERE attrition_flag) AS employees_left,
    ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag) / NULLIF(COUNT(*), 0), 2) AS attrition_pct
FROM vw_employee_analytics
GROUP BY over_time
ORDER BY attrition_pct DESC;

-- 2.6 Attrition by Business Travel Frequency
SELECT
    business_travel,
    COUNT(*) AS total_employees,
    COUNT(*) FILTER (WHERE NOT attrition_flag) AS active_employees,
    COUNT(*) FILTER (WHERE attrition_flag) AS employees_left,
    ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag) / NULLIF(COUNT(*), 0), 2) AS attrition_pct
FROM vw_employee_analytics
GROUP BY business_travel
ORDER BY attrition_pct DESC;

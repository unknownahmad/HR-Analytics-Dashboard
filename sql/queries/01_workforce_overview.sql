-- 01_workforce_overview.sql
-- Purpose: Executive snapshot KPIs, active vs. leaver comparison, and workforce
-- distribution across departments and job roles.
-- Population & Caveats: Cross-sectional synthetic snapshot (1,470 records).
-- Attrition percentages are snapshot proportions, NOT annualized turnover rates.
-- Monetary fields preserve unspecified source units (no assumed currency).

-- 1.1 Overall Workforce KPIs (single-row snapshot summary)
SELECT
    total_employees,
    active_employees,
    employees_left,
    attrition_pct AS snapshot_attrition_pct,
    retention_pct AS snapshot_retention_pct,
    avg_monthly_income,
    median_monthly_income,
    active_monthly_payroll,
    leaver_monthly_payroll,
    avg_tenure_years,
    median_tenure_years,
    avg_age,
    overtime_employees,
    overtime_pct
FROM vw_executive_kpis;

-- 1.2 Active Employees vs. Employees Who Left (summary comparison)
SELECT
    attrition,
    CASE WHEN attrition_flag THEN 'Left Organization' ELSE 'Active Workforce' END AS workforce_status,
    COUNT(*) AS headcount,
    ROUND(100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS workforce_share_pct,
    ROUND(AVG(age), 2) AS avg_age,
    ROUND(AVG(years_at_company), 2) AS avg_tenure_years,
    ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY years_at_company)::NUMERIC, 2) AS median_tenure_years,
    ROUND(AVG(monthly_income), 2) AS avg_monthly_income,
    ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY monthly_income)::NUMERIC, 2) AS median_monthly_income
FROM vw_employee_analytics
GROUP BY attrition, attrition_flag
ORDER BY attrition_flag ASC;

-- 1.3 Workforce Distribution by Department and Job Role (with window shares & rankings)
SELECT
    d.department_name AS department,
    jr.job_role_name AS job_role,
    COUNT(*) AS total_employees,
    ROUND(100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS org_share_pct,
    ROUND(
        100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (PARTITION BY d.department_name), 0),
        2
    ) AS dept_share_pct,
    COUNT(*) FILTER (WHERE NOT e.attrition_flag) AS active_employees,
    COUNT(*) FILTER (WHERE e.attrition_flag) AS employees_left,
    RANK() OVER (
        PARTITION BY d.department_name
        ORDER BY COUNT(*) DESC, jr.job_role_name ASC
    ) AS role_size_rank_in_dept
FROM employees AS e
INNER JOIN departments AS d ON e.department_id = d.department_id
INNER JOIN job_roles AS jr ON e.job_role_id = jr.job_role_id
GROUP BY d.department_name, jr.job_role_name
ORDER BY d.department_name ASC, total_employees DESC, jr.job_role_name ASC;

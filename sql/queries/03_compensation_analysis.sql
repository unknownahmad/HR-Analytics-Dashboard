-- 03_compensation_analysis.sql
-- Purpose: Analyze MonthlyIncome distributions by department, compare employees who
-- left vs. stayed (both overall and stratified by job_level), and inspect role pay.
-- Caveat: Source dataset does not specify a currency unit for MonthlyIncome.

-- 3.1 Average, Median, and Quartile Monthly Income by Department
SELECT
    ds.department,
    ds.total_employees,
    ds.active_employees,
    ROUND(MIN(e.monthly_income), 2) AS min_monthly_income,
    ds.p25_monthly_income,
    ds.median_monthly_income,
    ds.avg_monthly_income,
    ds.p75_monthly_income,
    ROUND((ds.p75_monthly_income - ds.p25_monthly_income)::NUMERIC, 2) AS iqr_monthly_income,
    ROUND(MAX(e.monthly_income), 2) AS max_monthly_income,
    ds.active_monthly_payroll
FROM vw_department_summary AS ds
INNER JOIN vw_employee_analytics AS e ON ds.department = e.department
GROUP BY
    ds.department,
    ds.total_employees,
    ds.active_employees,
    ds.p25_monthly_income,
    ds.median_monthly_income,
    ds.avg_monthly_income,
    ds.p75_monthly_income,
    ds.active_monthly_payroll
ORDER BY ds.median_monthly_income DESC;

-- 3.2 Overall Salary Comparison: Employees Who Left vs. Stayed
SELECT
    attrition,
    COUNT(*) AS employee_count,
    ROUND(AVG(monthly_income), 2) AS avg_monthly_income,
    ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY monthly_income)::NUMERIC, 2) AS median_monthly_income,
    ROUND(PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY monthly_income)::NUMERIC, 2) AS p25_monthly_income,
    ROUND(PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY monthly_income)::NUMERIC, 2) AS p75_monthly_income,
    ROUND(AVG(percent_salary_hike), 2) AS avg_percent_salary_hike
FROM vw_employee_analytics
GROUP BY attrition, attrition_flag
ORDER BY attrition_flag ASC;

-- 3.3 Stratified Salary Comparison by Job Level (Stayed vs. Left)
-- Comparing within job_level avoids mixing entry-level turnover with executive pay.
WITH level_pay AS (
    SELECT
        job_level,
        attrition,
        attrition_flag,
        employee_count,
        avg_monthly_income,
        median_monthly_income,
        avg_percent_salary_hike
    FROM vw_compensation_by_attrition
)
SELECT
    job_level,
    MAX(CASE WHEN NOT attrition_flag THEN employee_count END) AS stayed_count,
    MAX(CASE WHEN attrition_flag THEN employee_count END) AS left_count,
    MAX(CASE WHEN NOT attrition_flag THEN median_monthly_income END) AS stayed_median_income,
    MAX(CASE WHEN attrition_flag THEN median_monthly_income END) AS left_median_income,
    ROUND(
        MAX(CASE WHEN attrition_flag THEN median_monthly_income END)
        - MAX(CASE WHEN NOT attrition_flag THEN median_monthly_income END),
        2
    ) AS left_minus_stayed_median,
    MAX(CASE WHEN NOT attrition_flag THEN avg_monthly_income END) AS stayed_avg_income,
    MAX(CASE WHEN attrition_flag THEN avg_monthly_income END) AS left_avg_income
FROM level_pay
GROUP BY job_level
ORDER BY job_level ASC;

-- 3.4 Department x Job Role Compensation & Attrition (minimum cohort size >= 10)
SELECT
    department,
    job_role,
    COUNT(*) AS headcount,
    COUNT(*) FILTER (WHERE attrition_flag) AS employees_left,
    ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag) / NULLIF(COUNT(*), 0), 2) AS attrition_pct,
    ROUND(AVG(monthly_income), 2) AS avg_monthly_income,
    ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY monthly_income)::NUMERIC, 2) AS median_monthly_income
FROM vw_employee_analytics
GROUP BY department, job_role
HAVING COUNT(*) >= 10
ORDER BY median_monthly_income DESC, department ASC;

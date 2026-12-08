-- Reusable Analytical SQL Views for HR Analytics & Workforce Insights
-- All attrition percentages represent snapshot proportions (employees_left / total_employees),
-- NOT annualized turnover rates. Compensation metrics preserve unspecified source monetary units.

CREATE OR REPLACE VIEW vw_employee_analytics AS
SELECT
    e.employee_number,
    d.department_id,
    d.department_name AS department,
    jr.job_role_id,
    jr.job_role_name AS job_role,
    e.job_level,
    e.age,
    e.age_group,
    e.gender,
    e.marital_status,
    e.education,
    CASE e.education
        WHEN 1 THEN 'Below College'
        WHEN 2 THEN 'College'
        WHEN 3 THEN 'Bachelor'
        WHEN 4 THEN 'Master'
        WHEN 5 THEN 'Doctor'
        ELSE 'Unknown'
    END AS education_label,
    e.education_field,
    e.distance_from_home,
    e.business_travel,
    e.num_companies_worked,
    e.total_working_years,
    e.training_times_last_year,
    e.years_at_company,
    e.tenure_band,
    e.years_in_current_role,
    e.years_since_last_promotion,
    e.years_with_curr_manager,
    e.attrition,
    e.attrition_flag,
    c.monthly_income,
    c.daily_rate,
    c.hourly_rate,
    c.monthly_rate,
    c.percent_salary_hike,
    c.stock_option_level,
    c.over_time,
    c.over_time_flag,
    s.environment_satisfaction,
    CASE s.environment_satisfaction
        WHEN 1 THEN 'Low'
        WHEN 2 THEN 'Medium'
        WHEN 3 THEN 'High'
        WHEN 4 THEN 'Very High'
        ELSE 'Unknown'
    END AS environment_satisfaction_label,
    s.job_involvement,
    CASE s.job_involvement
        WHEN 1 THEN 'Low'
        WHEN 2 THEN 'Medium'
        WHEN 3 THEN 'High'
        WHEN 4 THEN 'Very High'
        ELSE 'Unknown'
    END AS job_involvement_label,
    s.job_satisfaction,
    CASE s.job_satisfaction
        WHEN 1 THEN 'Low'
        WHEN 2 THEN 'Medium'
        WHEN 3 THEN 'High'
        WHEN 4 THEN 'Very High'
        ELSE 'Unknown'
    END AS job_satisfaction_label,
    s.performance_rating,
    CASE s.performance_rating
        WHEN 1 THEN 'Low'
        WHEN 2 THEN 'Good'
        WHEN 3 THEN 'Excellent'
        WHEN 4 THEN 'Outstanding'
        ELSE 'Unknown'
    END AS performance_rating_label,
    s.relationship_satisfaction,
    CASE s.relationship_satisfaction
        WHEN 1 THEN 'Low'
        WHEN 2 THEN 'Medium'
        WHEN 3 THEN 'High'
        WHEN 4 THEN 'Very High'
        ELSE 'Unknown'
    END AS relationship_satisfaction_label,
    s.work_life_balance,
    CASE s.work_life_balance
        WHEN 1 THEN 'Bad'
        WHEN 2 THEN 'Good'
        WHEN 3 THEN 'Better'
        WHEN 4 THEN 'Best'
        ELSE 'Unknown'
    END AS work_life_balance_label
FROM employees AS e
INNER JOIN departments AS d ON e.department_id = d.department_id
INNER JOIN job_roles AS jr ON e.job_role_id = jr.job_role_id
INNER JOIN employee_compensation AS c ON e.employee_number = c.employee_number
INNER JOIN employee_surveys AS s ON e.employee_number = s.employee_number;


CREATE OR REPLACE VIEW vw_executive_kpis AS
SELECT
    COUNT(*) AS total_employees,
    COUNT(*) FILTER (WHERE NOT attrition_flag) AS active_employees,
    COUNT(*) FILTER (WHERE attrition_flag) AS employees_left,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE attrition_flag) / NULLIF(COUNT(*), 0),
        2
    ) AS attrition_pct,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE NOT attrition_flag) / NULLIF(COUNT(*), 0),
        2
    ) AS retention_pct,
    ROUND(AVG(monthly_income), 2) AS avg_monthly_income,
    ROUND(
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY monthly_income)::NUMERIC,
        2
    ) AS median_monthly_income,
    COALESCE(SUM(monthly_income) FILTER (WHERE NOT attrition_flag), 0) AS active_monthly_payroll,
    COALESCE(SUM(monthly_income) FILTER (WHERE attrition_flag), 0) AS leaver_monthly_payroll,
    ROUND(AVG(years_at_company), 2) AS avg_tenure_years,
    ROUND(
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY years_at_company)::NUMERIC,
        2
    ) AS median_tenure_years,
    ROUND(AVG(age), 2) AS avg_age,
    COUNT(*) FILTER (WHERE over_time_flag) AS overtime_employees,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE over_time_flag) / NULLIF(COUNT(*), 0),
        2
    ) AS overtime_pct
FROM vw_employee_analytics;


CREATE OR REPLACE VIEW vw_department_summary AS
SELECT
    department,
    COUNT(*) AS total_employees,
    ROUND(100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS workforce_share_pct,
    COUNT(*) FILTER (WHERE NOT attrition_flag) AS active_employees,
    COUNT(*) FILTER (WHERE attrition_flag) AS employees_left,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE attrition_flag) / NULLIF(COUNT(*), 0),
        2
    ) AS attrition_pct,
    ROUND(AVG(monthly_income), 2) AS avg_monthly_income,
    ROUND(
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY monthly_income)::NUMERIC,
        2
    ) AS median_monthly_income,
    ROUND(
        PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY monthly_income)::NUMERIC,
        2
    ) AS p25_monthly_income,
    ROUND(
        PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY monthly_income)::NUMERIC,
        2
    ) AS p75_monthly_income,
    COALESCE(SUM(monthly_income) FILTER (WHERE NOT attrition_flag), 0) AS active_monthly_payroll,
    ROUND(AVG(years_at_company), 2) AS avg_tenure_years,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE over_time_flag) / NULLIF(COUNT(*), 0),
        2
    ) AS overtime_pct
FROM vw_employee_analytics
GROUP BY department;


CREATE OR REPLACE VIEW vw_job_role_summary AS
WITH role_metrics AS (
    SELECT
        job_role,
        COUNT(*) AS total_employees,
        ROUND(100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS workforce_share_pct,
        COUNT(*) FILTER (WHERE NOT attrition_flag) AS active_employees,
        COUNT(*) FILTER (WHERE attrition_flag) AS employees_left,
        ROUND(
            100.0 * COUNT(*) FILTER (WHERE attrition_flag) / NULLIF(COUNT(*), 0),
            2
        ) AS attrition_pct,
        ROUND(AVG(monthly_income), 2) AS avg_monthly_income,
        ROUND(
            PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY monthly_income)::NUMERIC,
            2
        ) AS median_monthly_income,
        ROUND(AVG(years_at_company), 2) AS avg_tenure_years
    FROM vw_employee_analytics
    GROUP BY job_role
)
SELECT
    job_role,
    total_employees,
    workforce_share_pct,
    active_employees,
    employees_left,
    attrition_pct,
    RANK() OVER (ORDER BY attrition_pct DESC, employees_left DESC) AS attrition_rank,
    avg_monthly_income,
    median_monthly_income,
    avg_tenure_years
FROM role_metrics;


CREATE OR REPLACE VIEW vw_attrition_by_dimension AS
SELECT
    'department'::TEXT AS dimension_name,
    department::TEXT AS dimension_value,
    1 AS sort_order,
    COUNT(*) AS total_employees,
    COUNT(*) FILTER (WHERE attrition_flag) AS employees_left,
    COUNT(*) FILTER (WHERE NOT attrition_flag) AS active_employees,
    ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag) / NULLIF(COUNT(*), 0), 2) AS attrition_pct
FROM vw_employee_analytics
GROUP BY department

UNION ALL

SELECT
    'job_role'::TEXT,
    job_role::TEXT,
    1,
    COUNT(*),
    COUNT(*) FILTER (WHERE attrition_flag),
    COUNT(*) FILTER (WHERE NOT attrition_flag),
    ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag) / NULLIF(COUNT(*), 0), 2)
FROM vw_employee_analytics
GROUP BY job_role

UNION ALL

SELECT
    'age_group'::TEXT,
    age_group::TEXT,
    CASE age_group
        WHEN '18-25' THEN 1
        WHEN '26-35' THEN 2
        WHEN '36-45' THEN 3
        WHEN '46-55' THEN 4
        WHEN '56+' THEN 5
        ELSE 99
    END,
    COUNT(*),
    COUNT(*) FILTER (WHERE attrition_flag),
    COUNT(*) FILTER (WHERE NOT attrition_flag),
    ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag) / NULLIF(COUNT(*), 0), 2)
FROM vw_employee_analytics
GROUP BY age_group

UNION ALL

SELECT
    'tenure_band'::TEXT,
    tenure_band::TEXT,
    CASE tenure_band
        WHEN '0-1 yrs' THEN 1
        WHEN '2-4 yrs' THEN 2
        WHEN '5-9 yrs' THEN 3
        WHEN '10+ yrs' THEN 4
        ELSE 99
    END,
    COUNT(*),
    COUNT(*) FILTER (WHERE attrition_flag),
    COUNT(*) FILTER (WHERE NOT attrition_flag),
    ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag) / NULLIF(COUNT(*), 0), 2)
FROM vw_employee_analytics
GROUP BY tenure_band

UNION ALL

SELECT
    'over_time'::TEXT,
    over_time::TEXT,
    CASE over_time WHEN 'No' THEN 1 WHEN 'Yes' THEN 2 ELSE 99 END,
    COUNT(*),
    COUNT(*) FILTER (WHERE attrition_flag),
    COUNT(*) FILTER (WHERE NOT attrition_flag),
    ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag) / NULLIF(COUNT(*), 0), 2)
FROM vw_employee_analytics
GROUP BY over_time

UNION ALL

SELECT
    'business_travel'::TEXT,
    business_travel::TEXT,
    CASE business_travel
        WHEN 'Non-Travel' THEN 1
        WHEN 'Travel Rarely' THEN 2
        WHEN 'Travel Frequently' THEN 3
        ELSE 99
    END,
    COUNT(*),
    COUNT(*) FILTER (WHERE attrition_flag),
    COUNT(*) FILTER (WHERE NOT attrition_flag),
    ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag) / NULLIF(COUNT(*), 0), 2)
FROM vw_employee_analytics
GROUP BY business_travel

UNION ALL

SELECT
    'job_satisfaction'::TEXT,
    job_satisfaction || ' - ' || job_satisfaction_label,
    job_satisfaction,
    COUNT(*),
    COUNT(*) FILTER (WHERE attrition_flag),
    COUNT(*) FILTER (WHERE NOT attrition_flag),
    ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag) / NULLIF(COUNT(*), 0), 2)
FROM vw_employee_analytics
GROUP BY job_satisfaction, job_satisfaction_label

UNION ALL

SELECT
    'work_life_balance'::TEXT,
    work_life_balance || ' - ' || work_life_balance_label,
    work_life_balance,
    COUNT(*),
    COUNT(*) FILTER (WHERE attrition_flag),
    COUNT(*) FILTER (WHERE NOT attrition_flag),
    ROUND(100.0 * COUNT(*) FILTER (WHERE attrition_flag) / NULLIF(COUNT(*), 0), 2)
FROM vw_employee_analytics
GROUP BY work_life_balance, work_life_balance_label;


CREATE OR REPLACE VIEW vw_compensation_by_attrition AS
SELECT
    job_level,
    attrition,
    attrition_flag,
    COUNT(*) AS employee_count,
    ROUND(AVG(monthly_income), 2) AS avg_monthly_income,
    ROUND(
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY monthly_income)::NUMERIC,
        2
    ) AS median_monthly_income,
    ROUND(
        PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY monthly_income)::NUMERIC,
        2
    ) AS p25_monthly_income,
    ROUND(
        PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY monthly_income)::NUMERIC,
        2
    ) AS p75_monthly_income,
    MIN(monthly_income) AS min_monthly_income,
    MAX(monthly_income) AS max_monthly_income,
    ROUND(AVG(percent_salary_hike), 2) AS avg_percent_salary_hike
FROM vw_employee_analytics
GROUP BY job_level, attrition, attrition_flag;

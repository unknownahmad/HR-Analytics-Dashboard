# Dataset Documentation

## 1. Source & Attribution

- **Dataset Name:** IBM HR Analytics Employee Attrition & Performance
- **Original Creator:** IBM data scientists (created as fictional sample data for IBM Watson Analytics demonstrations)
- **Primary Distribution URL:** https://www.kaggle.com/datasets/pavansubhasht/ibm-hr-analytics-attrition-dataset
- **Expected Raw Filename:** `WA_Fn-UseC_-HR-Employee-Attrition.csv`
- **Local Target Path:** `data/raw/WA_Fn-UseC_-HR-Employee-Attrition.csv`

## 2. Synthetic Data Disclosure

This is a **fictional, synthetic dataset** created by IBM data scientists for educational, analytical, and demonstration purposes. It does **not** contain real IBM employees, real personal data, or actual corporate HR records.

## 3. Licensing & Redistribution Policy

- On Kaggle and OpenML, this dataset is distributed under open database terms (**ODbL 1.0** for the database structure and **DbCL 1.0** for the database contents), requiring proper attribution of the original source.
- Because the Kaggle dataset requires user acknowledgment/download and to keep the repository lightweight and compliant with redistribution practices, **raw (`data/raw/`) and processed (`data/processed/`) CSV files are excluded from Git via `.gitignore`**.
- Do not download this file from random or unverified third-party mirrors. Obtain it directly from the official Kaggle link above.

## 4. Manual Download & Placement Instructions

Because Kaggle downloads require signing in with a Kaggle account (or configuring a personal Kaggle API token), follow these steps to place the dataset locally:

1. Visit https://www.kaggle.com/datasets/pavansubhasht/ibm-hr-analytics-attrition-dataset and sign in to your Kaggle account.
2. Click **Download** to download the dataset archive (`.zip`).
3. Extract the archive and locate `WA_Fn-UseC_-HR-Employee-Attrition.csv`.
4. Move or copy the unmodified CSV file into:

   ```text
   data/raw/WA_Fn-UseC_-HR-Employee-Attrition.csv
   ```

5. Confirm the file is in place and remains ignored by Git:

   ```bash
   ls -la data/raw/
   git status
   ```

   (`git status` should remain clean because `data/raw/*` is ignored while `data/raw/.gitkeep` is tracked.)

## 5. Important Analytical & Ethical Limitations

All queries, notebooks, dashboards, and portfolio summaries in this project must respect the following constraints:

1. **Cross-Sectional Snapshot (Not a Time Series):** The dataset represents a single point-in-time snapshot of employee records rather than longitudinal HRIS event logs.
2. **No Exit or Hire Dates:** Individual hire dates and termination dates are not present in the dataset.
3. **Attrition Rate Is Not Annual Turnover:** The attrition percentage reflects the proportion of snapshot records labeled `Attrition = Yes` and **must never be described as an annual turnover rate**.
4. **No Assumed Currency Unit:** Compensation fields (`MonthlyIncome`, `DailyRate`, `HourlyRate`, `MonthlyRate`) have no currency code in the dataset. **Do not invent or assume a currency** (e.g., do not label values as USD unless verified); present raw numeric units or clearly mark currency as unspecified.
5. **Correlation Is Not Causation:** Observed relationships (such as between overtime, job level, satisfaction, and attrition) are statistical associations and **must not be presented as causal proof**.
6. **Aggregate Analysis Only (No Individual Risk Scoring):** All analysis and visualizations must operate at the department, role, cohort, or workforce level. Do **not** build individual employee attrition risk scores or target specific individuals.
7. **Known Structural Quirks to Verify in the Pipeline:** The dataset includes zero-variance constant fields (`EmployeeCount`, `Over18`, `StandardHours`), ordinal survey ratings encoded as integers (`1`–`4`), and rate fields (`HourlyRate`, `DailyRate`, `MonthlyRate`) that do not mathematically reconcile with `MonthlyIncome`. These will be inspected and documented programmatically in the cleaning pipeline.

## 6. Data Directory Layout

- `data/raw/` — Unmodified original CSV (`WA_Fn-UseC_-HR-Employee-Attrition.csv`), treated as read-only and ignored by Git.
- `data/processed/` — Cleaned, validated CSV output generated reproducibly by `src/hr_analytics/` and ignored by Git.
- `tests/fixtures/` — Small, independently authored synthetic CSV fixtures used for `pytest` unit tests (never copied or extracted from the Kaggle dataset).

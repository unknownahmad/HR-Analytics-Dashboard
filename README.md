# HR Analytics & Workforce Insights

An end-to-end HR Analytics portfolio project built for Data Analyst and BI Analyst roles. The repository is being rebuilt in structured batches to turn raw HR data into validated analytics, SQL queries, statistical findings, and an interactive BI dashboard.

## Project Status & Roadmap

| Batch | Focus | Status |
| :--- | :--- | :--- |
| **Batch 1** | Repository audit, dataset evaluation, KPI & architecture blueprint | Complete |
| **Batch 2** | Project structure, dataset documentation, Python cleaning pipeline & tests | **In progress** |
| **Batch 3** | PostgreSQL schema design, data loading & analytical SQL queries | Planned |
| **Batch 4** | Exploratory data analysis & statistical hypothesis testing | Planned |
| **Batch 5** | Interactive Streamlit & Plotly BI dashboard | Planned |
| **Batch 6** | End-to-end verification, screenshots & final portfolio documentation | Planned |

## Repository Structure

```text
HR-Analytics-Dashboard/
├── data/
│   ├── raw/                  # Local raw dataset (gitignored)
│   └── processed/            # Cleaned dataset outputs (gitignored)
├── notebooks/                # Exploratory and statistical analysis notebooks (planned)
├── src/
│   └── hr_analytics/
│       ├── __init__.py       # Package metadata and project-relative paths
│       ├── data_loader.py    # CSV loading and input verification (in progress)
│       ├── data_cleaning.py  # Cleaning and standardization pipeline (in progress)
│       └── validation.py     # Schema and data-quality checks (in progress)
├── tests/
│   └── fixtures/             # Synthetic test fixtures (no full dataset required)
├── .env.example              # Local environment template
├── .gitignore
├── pyproject.toml            # Project metadata and pytest configuration
├── requirements.txt          # Python 3.12 dependencies
└── README.md
```

## Local Setup (Python 3.12)

1. Create and activate a Python 3.12 virtual environment:

   ```bash
   python3.12 -m venv .venv
   source .venv/bin/activate
   ```

2. Install dependencies:

   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

3. Optionally copy `.env.example` to `.env` for local configuration:

   ```bash
   cp .env.example .env
   ```

4. Run tests:

   ```bash
   pytest
   ```

## Dataset Notice

This project uses the synthetic **IBM HR Analytics Employee Attrition & Performance** dataset. Raw and processed data files are intentionally excluded from Git via `.gitignore`. Detailed dataset attribution, download instructions, and analytical limitations are documented in [`data/README.md`](data/README.md).

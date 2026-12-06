# Day 4 Task 2: Pandas Exploratory Data Analysis

This task analyzes the sample messy sales CSV. It trims text, normalizes currency values, removes duplicate order IDs, drops rows without an order ID or valid date, fills missing descriptive fields with `Unknown`, and fills invalid/missing numeric values with the median of usable values. If there are no usable numeric values, the fallback is zero.

The analysis writes a cleaned CSV, summaries grouped by region, category, and month, and a JSON audit containing row counts, remaining nulls, and overall indicators.

## Install and run (from the repository root in PowerShell)

```powershell
.\.venv\Scripts\python.exe -m pip install -r Internship\Day4\Task2_Pandas_EDA\requirements.txt
.\.venv\Scripts\python.exe Internship\Day4\Task2_Pandas_EDA\pandas_eda.py
```

Outputs are written to `Internship/Day4/Task2_Pandas_EDA/output/`. To analyze another CSV, pass its path after the script name.

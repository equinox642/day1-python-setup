# Day 8 Task 2: Pandas Library Exploratory Analysis

This project analyzes a deliberately messy set of library loan records. It cleans missing values, duplicate IDs, mixed date formats, invalid numeric fields, and negative fines, then writes cleaned data and grouped category/month summaries.

## Run locally (PowerShell)

From this task folder:

```powershell
..\..\..\.venv\Scripts\python.exe -m pip install -r requirements.txt
..\..\..\.venv\Scripts\python.exe analytics.py
..\..\..\.venv\Scripts\python.exe -m pytest
```

Generated CSV and JSON audit files are written to `output/`. The grouped indicators include loan counts, unique members, return rates, average days late, and total fines.

Settings are stored in `config.json`. Set `LIBRARY_DATA_FILE` or `LIBRARY_OUTPUT_DIR` in PowerShell to override the paths for one session.

## Continuous integration

The repository-root workflow `.github/workflows/day8-task2-pandas-eda.yml` installs the task dependencies and runs pytest on every push and pull request.

See [design_notes.md](design_notes.md) for cleaning rules and test coverage details.

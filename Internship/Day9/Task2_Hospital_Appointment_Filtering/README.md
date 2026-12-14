# Day 9 Task 2: Hospital Appointment Data Filtering

This project reads nested JSON and flat CSV appointment files, validates and normalizes their records, removes invalid, excluded, and duplicate appointments, then writes cleaned JSON/CSV files and a summary audit.

## Run locally (PowerShell)

From this task folder, use the virtual environment in the repository root:

```powershell
..\..\..\.venv\Scripts\python.exe -m pip install -r requirements.txt
..\..\..\.venv\Scripts\python.exe appointment_audit.py
..\..\..\.venv\Scripts\python.exe -m pytest --basetemp=test_temp
```

The pipeline writes `filtered_appointments.json`, `filtered_appointments.csv`, and `audit_summary.json` under `output/`. The audit includes kept/rejected counts, rejection reasons, status and department totals, and runtime.

## Measured runtime

One local run processed 17 sample appointments, kept 6, and reported **0.016230 seconds**. This measurement uses `time.perf_counter()` around input reading, normalization/filtering, and report writing; it excludes Python startup. Environment: Windows, Python 3.13.14. Runtime varies with machine and input size; the exact run result is also saved to `output/audit_summary.json`.

## Configuration and CI

Input and output paths are in `config.json`. PowerShell variables `HOSPITAL_JSON_FILE`, `HOSPITAL_CSV_FILE`, and `HOSPITAL_OUTPUT_DIR` override them for a session.

The repository-root workflow `.github/workflows/day9-task2-hospital-filter.yml` runs the tests on every push and pull request. See [design_notes.md](design_notes.md) for the record rules and audit choices.

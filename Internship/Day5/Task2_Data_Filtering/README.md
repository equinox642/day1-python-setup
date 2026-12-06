# Day 5 Task 2: Data Structure Filtering

This task parses sample CSV records and nested JSON orders, normalizes each order into one format, keeps completed orders, and writes a JSON audit summary. Invalid rows are counted and skipped. The script uses only Python's standard library.

From the repository root in PowerShell, run:

```powershell
.\.venv\Scripts\python.exe Internship\Day5\Task2_Data_Filtering\data_audit.py
```

The script writes `filtered_records.json` and `audit_summary.json` into this task's `output` folder. To use different files, pass their paths:

```powershell
.\.venv\Scripts\python.exe Internship\Day5\Task2_Data_Filtering\data_audit.py path\to\orders.csv path\to\orders.json
```

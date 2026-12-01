# Day 1: Python environment and GitHub setup

A small starter project for practicing Python environments and Git.

## Setup (Windows PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py
```

If PowerShell blocks activation, use the environment's Python directly:

```powershell
.\.venv\Scripts\python.exe main.py
```

## Dependencies

`requirements.txt` is ready for third-party packages. This starter currently uses only Python's standard library, so there are no packages to install.

## Day 1 Task 2: Data Structure Filtering

The sample files in `data/` contain CSV orders and JSON orders with nested customer and item data. Run the audit script from PowerShell:

```powershell
python data_audit.py
```

It normalizes the records, calculates totals for JSON item lists, keeps orders with `completed` status, and writes `output/filtered_records.json` and `output/audit_summary.json`. You can also provide your own CSV/JSON files:

```powershell
python data_audit.py path\to\file.csv path\to\file.json
```

## Day 2 Task 1: OOP Library Management System

`library_management.py` demonstrates an abstract `LibraryItem` base class, `Book` and `Magazine` subclasses, and a `Library` inventory manager with check-out and check-in behavior. Run the example with:

```powershell
py library_management.py
```

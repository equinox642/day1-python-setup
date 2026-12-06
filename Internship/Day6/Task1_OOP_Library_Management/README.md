# Day 6 Task 1: OOP Library Management System

A validated, in-memory library inventory using an abstract `LibraryItem` base class, `Book` and `Magazine` subclasses, `LibraryMember`, and a `Library` manager. It handles registration, searching, checkout, return, removal, and inventory summaries with specific error types.

## Run the demo

From the repository root in PowerShell, enter this task folder:

```powershell
cd Internship\Day6\Task1_OOP_Library_Management
..\..\..\.venv\Scripts\python.exe library_management.py
```

## Run edge-case tests and coverage

```powershell
..\..\..\.venv\Scripts\python.exe -m pip install -r requirements.txt
..\..\..\.venv\Scripts\python.exe -m pytest tests --basetemp=test_temp
```

Tests cover empty inputs, wrong types, long values, capacity limits, a 5,000-item inventory, duplicate IDs, and checkout/return edge cases. The run reports terminal coverage and writes an HTML report to `htmlcov/`.

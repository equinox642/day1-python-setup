# Day 8 Task 1: Pytest Library Management System

An object-oriented library inventory with books, magazines, members, and checkout/return rules. The project includes validation, clear operation errors, JSON settings with environment overrides, edge-case tests, coverage reports, and GitHub Actions automation.

## Run locally (PowerShell)

From this folder, install the requirements and run the tests using the repository's root virtual environment:

```powershell
..\..\..\.venv\Scripts\python.exe -m pip install -r requirements.txt
..\..\..\.venv\Scripts\python.exe -m pytest
```

Pytest prints coverage in the terminal and generates `htmlcov/index.html`. The suite enforces at least 85% coverage.

To run the example program:

```powershell
..\..\..\.venv\Scripts\python.exe library_system.py
```

Settings live in `config.json`. Set `$env:LIBRARY_NAME` or `$env:LIBRARY_MAX_ITEMS` in PowerShell to override the values for one session.

## Continuous integration

`.github/workflows/tests.yml` runs pytest on every push and pull request. The workflow generates coverage and saves the HTML report as a downloadable workflow artifact.

See [design_notes.md](design_notes.md) for the model decisions and test strategy.

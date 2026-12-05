# Day 4 Task 1: Pytest Unit Testing Suite

The suite covers edge cases in the data filter, library system, Flask API, async downloader, and SQLAlchemy models. It uses temporary files and an in-memory SQLite database so test runs do not alter the sample outputs or the task database.

## Install and run (from the repository root in PowerShell)

```powershell
.\.venv\Scripts\python.exe -m pip install -r Internship\Day4\Task1_Pytest_Suites\requirements.txt
.\.venv\Scripts\python.exe -m pytest -c Internship\Day4\Task1_Pytest_Suites\pytest.ini --basetemp=Internship\Day4\Task1_Pytest_Suites\test_temp
```

The terminal shows the coverage summary. An HTML report is generated at `Internship/Day4/Task1_Pytest_Suites/htmlcov/index.html`. The run fails if total coverage is below 85%.

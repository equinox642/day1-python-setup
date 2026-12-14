# Internship Python Tasks

This repository contains the Python internship tasks, organized by day and task.

## Folder structure

- `Internship/Day1/Task1_Python_Env/` — Python starter script and requirements file
- `Internship/Day1/Task2_Data_Filtering/` — CSV/JSON filtering script, sample data, and generated audit output
- `Internship/Day2/Task1_Library_Management/` — OOP library inventory example
- `Internship/Day2/Task2_Flask_API/` — Flask REST API with GET and POST routes
- `Internship/Day3/Task1_Asyncio_Downloaders/` — concurrent async JSON API downloader
- `Internship/Day3/Task2_SQLAlchemy_ORM/` — SQLAlchemy models, relationships, and Alembic migrations
- `Internship/Day4/Task1_Pytest_Suites/` — pytest edge-case suite and coverage reports
- `Internship/Day4/Task2_Pandas_EDA/` — Pandas data cleaning and grouped exploratory summaries
- `Internship/Day5/Task1_Python_Env/` — Python version and virtual environment starter
- `Internship/Day5/Task2_Data_Filtering/` — CSV/JSON filtering with audit output
- `Internship/Day6/Task1_OOP_Library_Management/` — validated library inventory and edge-case tests
- `Internship/Day6/Task2_Flask_Library_API/` — Flask JSON API with validation and edge-case tests
- `Internship/Day7/Task1_Async_Library_Downloader/` — configurable concurrent async book API downloader
- `Internship/Day7/Task2_SQLAlchemy_Library_ORM/` — configurable SQLAlchemy library ORM, Alembic migration, and edge-case tests
- `Internship/Day8/Task1_Pytest_Library_System/` — OOP library, pytest coverage, JSON settings, and GitHub Actions checks
- `Internship/Day8/Task2_Pandas_Library_EDA/` — messy library loans EDA, cleaned outputs, grouped summaries, tests, and GitHub Actions checks
- `Internship/Day9/Task2_Hospital_Appointment_Filtering/` — nested JSON and CSV appointment filtering, audit outputs, timing, tests, and GitHub Actions checks

## Run a task

From the repository root in PowerShell:

```powershell
py Internship\Day1\Task1_Python_Env\main.py
py Internship\Day1\Task2_Data_Filtering\data_audit.py
py Internship\Day2\Task1_Library_Management\library_management.py
```

For the Flask API, install its requirements and run it with the commands in `Internship/Day2/Task2_Flask_API/README.md`.

The Day 1 Task 2 script reads its sample files from its own folder and writes results to that task's `output` folder.

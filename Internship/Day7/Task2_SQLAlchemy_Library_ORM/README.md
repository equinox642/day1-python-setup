# Day 7 Task 2: SQLAlchemy Library ORM

A small library inventory backed by SQLAlchemy ORM. Categories contain books, and members can borrow books. Database settings are stored in `config.json` and can be overridden with `LIBRARY_DATABASE_URL`.

## Setup (PowerShell)

From this task folder, using the virtual environment in the repository root:

```powershell
..\..\..\.venv\Scripts\python.exe -m pip install -r requirements.txt
..\..\..\.venv\Scripts\python.exe -m alembic upgrade head
..\..\..\.venv\Scripts\python.exe demo.py
```

To use another SQLite database for this PowerShell session:

```powershell
$env:LIBRARY_DATABASE_URL = "sqlite:///library-local.db"
..\..\..\.venv\Scripts\python.exe -m alembic upgrade head
```

## Tests and coverage

Run from this task folder:

```powershell
..\..\..\.venv\Scripts\python.exe -m pytest --cov --cov-report=term-missing --basetemp=test_temp
```

The suite covers validation, duplicate and missing records, checkout/return rules, ORM relationships, configuration overrides, and applying the Alembic migration to a temporary database.

## Design

See [design_notes.md](design_notes.md) for the model relationships, validation choices, and migration workflow. Alembic's migration is committed explicitly so schema creation is repeatable and reviewable.

# Day 3 Task 2: SQLAlchemy ORM and Migrations

This example uses SQLAlchemy ORM models for `Author` and `Book`. One author can have many books, and each book belongs to one author. Alembic manages the SQLite schema with a checked-in initial migration.

## Install and migrate (PowerShell)

From this task folder:

```powershell
py -m pip install -r requirements.txt
py -m alembic -c alembic.ini upgrade head
py demo.py
```

The migration creates `library.db`, `authors`, and `books`. The demo adds a sample author and books, then prints the relationship.

## Create a migration after changing a model

```powershell
py -m alembic -c alembic.ini revision --autogenerate -m "describe your change"
```

Review the generated file under `migrations/versions/`, then apply it with:

```powershell
py -m alembic -c alembic.ini upgrade head
```

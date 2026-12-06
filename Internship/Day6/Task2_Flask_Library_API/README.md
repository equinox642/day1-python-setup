# Day 6 Task 2: Flask REST API for Library Inventory

A small Flask API for listing, retrieving, and creating books and magazines. It validates raw JSON bodies, limits request size and inventory capacity, and returns consistent JSON errors. See `design_notes.md` for structure and tradeoffs.

## Run the API

From the repository root in PowerShell:

```powershell
cd Internship\Day6\Task2_Flask_Library_API
..\..\..\.venv\Scripts\python.exe -m pip install -r requirements.txt
..\..\..\.venv\Scripts\python.exe app.py
```

The API listens locally at `http://127.0.0.1:5000`.

## Routes

- `GET /api/items` — list items
- `GET /api/items/1` — retrieve an item by ID
- `POST /api/items` — create a book or magazine from JSON

Example PowerShell request:

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:5000/api/items -Method Post -ContentType "application/json" -Body '{"item_type":"book","title":"Dune","author":"Frank Herbert","isbn":"9780441013593"}'
```

## Run tests and coverage

Run this from the task folder:

```powershell
..\..\..\.venv\Scripts\python.exe -m pytest tests --basetemp=test_temp
```

The suite includes empty, very large, and wrong-type inputs. It writes an HTML coverage report to `htmlcov/` and requires at least 90% coverage.

# Day 2 Task 2: Flask REST API

A beginner REST API with GET routes to list or fetch items and a POST route that accepts a raw JSON request body. New items are stored in memory and reset when the server restarts.

## Install and run (from the repository root in PowerShell)

```powershell
py -m pip install -r Internship\Day2\Task2_Flask_API\requirements.txt
py Internship\Day2\Task2_Flask_API\app.py
```

The server runs locally at `http://127.0.0.1:5000`.

## Endpoints

- `GET /api/items` — return all items
- `GET /api/items/1` — return one item by ID
- `POST /api/items` — create an item from a JSON object with a required `name` and optional `description`

Example POST body:

```json
{
  "name": "Pencil",
  "description": "HB pencil"
}
```

PowerShell POST example:

```powershell
Invoke-RestMethod -Uri http://127.0.0.1:5000/api/items -Method Post -ContentType "application/json" -Body '{"name":"Pencil","description":"HB pencil"}'
```

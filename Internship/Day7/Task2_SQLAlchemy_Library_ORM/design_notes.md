# Design notes

- `Category` has a one-to-many relationship with `Book`; deleting a category through the ORM removes its inventory books.
- `Member` has a one-to-many relationship with currently borrowed `Book` records. A book's nullable `borrower_id` represents its availability.
- `services.py` is the validation and operation boundary. It rejects empty, wrong-type, oversized, duplicate, or missing inputs with specific exceptions before flushing changes.
- SQLite is configured in `config.json`. `LIBRARY_DATABASE_URL` overrides it so local runs and tests can select a separate database without editing Python code.
- Alembic migration `0001_library_tables` creates the three related tables. Run `python -m alembic upgrade head` from this folder to apply it; review generated migrations before applying them in a real deployment.
- Tests use isolated in-memory SQLite databases; migration tests use a temporary file so they never modify the demo database.

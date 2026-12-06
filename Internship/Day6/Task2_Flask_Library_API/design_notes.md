# Design Notes

## API and inventory structure

- `LibraryInventory` owns the in-memory item index and sequential ID assignment.
- `app.py` is the HTTP layer; it converts validated operations into JSON responses and status codes.
- `GET /api/items` lists the inventory, `GET /api/items/<id>` retrieves one item, and `POST /api/items` creates a book or magazine from a JSON object.
- New records are dictionaries with a stable `id` and an `item_type`; book and magazine fields are validated separately.

## Input limits and errors

The API accepts only JSON objects for POST. Text is trimmed, required fields cannot be empty, and text fields have length limits. `issue_number` must be a positive integer; booleans are rejected even though Python treats them as integers. Requests are limited to 16 KB and the inventory has a configurable item limit.

Invalid input returns JSON with HTTP 400, missing items return 404, a full inventory returns 409, and oversized requests return 413. The inventory is in memory, so records reset when the server restarts.

## Testing approach

Flask's test client exercises GET and POST without starting a network server. Each test gets a fresh inventory. Tests cover empty, malformed, oversized, and wrong-type payloads, valid books and magazines, missing IDs, inventory capacity, and defensive copies.

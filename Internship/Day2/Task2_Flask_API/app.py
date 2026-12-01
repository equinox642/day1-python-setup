"""A small Flask REST API with GET and JSON POST endpoints."""

from flask import Flask, jsonify, request

app = Flask(__name__)

items = [
    {"id": 1, "name": "Notebook", "description": "A ruled paper notebook"},
    {"id": 2, "name": "Pen", "description": "A blue ink pen"},
]


@app.get("/api/items")
def get_items():
    return jsonify(items)


@app.get("/api/items/<int:item_id>")
def get_item(item_id: int):
    item = next((entry for entry in items if entry["id"] == item_id), None)
    if item is None:
        return jsonify({"error": "Item not found"}), 404
    return jsonify(item)


@app.post("/api/items")
def create_item():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Request body must be a JSON object"}), 400

    name = payload.get("name")
    if not isinstance(name, str) or not name.strip():
        return jsonify({"error": "The 'name' field is required"}), 400

    new_item = {
        "id": max((item["id"] for item in items), default=0) + 1,
        "name": name.strip(),
        "description": str(payload.get("description", "")).strip(),
    }
    items.append(new_item)
    return jsonify(new_item), 201


if __name__ == "__main__":
    app.run()

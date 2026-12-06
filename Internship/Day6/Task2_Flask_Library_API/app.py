"""Flask REST API for a small library inventory."""

from flask import Flask, current_app, jsonify, request

from library_inventory import (
    ApiInputError,
    LibraryInventory,
    LibraryInventoryFullError,
    LibraryItemNotFoundError,
)


def create_app(inventory: LibraryInventory | None = None) -> Flask:
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
    app.extensions["library_inventory"] = inventory or LibraryInventory()

    @app.errorhandler(ApiInputError)
    def handle_invalid_input(error: ApiInputError):
        return jsonify({"error": "invalid_input", "message": str(error)}), 400

    @app.errorhandler(LibraryItemNotFoundError)
    def handle_missing_item(error: LibraryItemNotFoundError):
        return jsonify({"error": "not_found", "message": str(error)}), 404

    @app.errorhandler(LibraryInventoryFullError)
    def handle_full_inventory(error: LibraryInventoryFullError):
        return jsonify({"error": "inventory_full", "message": str(error)}), 409

    @app.errorhandler(413)
    def handle_large_request(_error):
        return jsonify({
            "error": "request_too_large",
            "message": "Request body must be no larger than 16 KB.",
        }), 413

    @app.get("/api/items")
    def list_items():
        items = current_app.extensions["library_inventory"].list_items()
        return jsonify({"count": len(items), "items": items})

    @app.get("/api/items/<int:item_id>")
    def get_item(item_id: int):
        item = current_app.extensions["library_inventory"].get_item(item_id)
        return jsonify({"item": item})

    @app.post("/api/items")
    def create_item():
        payload = request.get_json(silent=True)
        item = current_app.extensions["library_inventory"].create_item(payload)
        return jsonify({"item": item}), 201

    return app


app = create_app()


if __name__ == "__main__":
    app.run()

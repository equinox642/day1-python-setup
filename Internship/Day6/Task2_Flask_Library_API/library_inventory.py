"""Validated in-memory library inventory used by the Flask API."""


MAX_FIELD_LENGTH = 120
MAX_ISBN_LENGTH = 32
MAX_INVENTORY_SIZE = 100_000


class ApiInputError(ValueError):
    """Raised when a request contains missing or invalid input."""


class LibraryItemNotFoundError(LookupError):
    """Raised when an inventory item ID does not exist."""


class LibraryInventoryFullError(Exception):
    """Raised when the configured inventory limit has been reached."""


class LibraryInventory:
    """Small inventory service with sequential IDs and defensive reads."""

    def __init__(self, max_items: int = 10_000) -> None:
        if isinstance(max_items, bool) or not isinstance(max_items, int):
            raise TypeError("max_items must be an integer.")
        if not 1 <= max_items <= MAX_INVENTORY_SIZE:
            raise ApiInputError(f"max_items must be between 1 and {MAX_INVENTORY_SIZE}.")
        self.max_items = max_items
        self._items: dict[int, dict] = {}
        self._next_id = 1

    @staticmethod
    def _require_text(value: object, field_name: str, max_length: int = MAX_FIELD_LENGTH) -> str:
        if not isinstance(value, str):
            raise ApiInputError(f"'{field_name}' must be a string.")
        value = value.strip()
        if not value:
            raise ApiInputError(f"'{field_name}' cannot be empty.")
        if len(value) > max_length:
            raise ApiInputError(f"'{field_name}' must be at most {max_length} characters.")
        return value

    def list_items(self) -> list[dict]:
        return [item.copy() for item in self._items.values()]

    def get_item(self, item_id: int) -> dict:
        if isinstance(item_id, bool) or not isinstance(item_id, int):
            raise ApiInputError("item_id must be an integer.")
        if item_id <= 0:
            raise ApiInputError("item_id must be greater than zero.")
        try:
            return self._items[item_id].copy()
        except KeyError as error:
            raise LibraryItemNotFoundError(f"No library item found with ID {item_id}.") from error

    def create_item(self, payload: object) -> dict:
        if not isinstance(payload, dict):
            raise ApiInputError("Request body must be a JSON object.")
        if len(self._items) >= self.max_items:
            raise LibraryInventoryFullError("The library inventory is full.")

        item_type = self._require_text(payload.get("item_type"), "item_type").casefold()
        if item_type == "book":
            allowed_fields = {"item_type", "title", "author", "isbn"}
            item = {
                "item_type": "book",
                "title": self._require_text(payload.get("title"), "title"),
                "author": self._require_text(payload.get("author"), "author"),
                "isbn": self._require_text(payload.get("isbn"), "isbn", MAX_ISBN_LENGTH),
            }
        elif item_type == "magazine":
            allowed_fields = {"item_type", "title", "issue_number"}
            issue_number = payload.get("issue_number")
            if isinstance(issue_number, bool) or not isinstance(issue_number, int):
                raise ApiInputError("'issue_number' must be an integer.")
            if issue_number <= 0:
                raise ApiInputError("'issue_number' must be greater than zero.")
            item = {
                "item_type": "magazine",
                "title": self._require_text(payload.get("title"), "title"),
                "issue_number": issue_number,
            }
        else:
            raise ApiInputError("'item_type' must be 'book' or 'magazine'.")

        extra_fields = set(payload) - allowed_fields
        if extra_fields:
            raise ApiInputError(f"Unexpected field(s): {', '.join(sorted(map(str, extra_fields)))}.")

        item["id"] = self._next_id
        self._items[self._next_id] = item
        self._next_id += 1
        return item.copy()

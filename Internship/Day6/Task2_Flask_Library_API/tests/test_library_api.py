import pytest

from app import create_app
from library_inventory import (
    ApiInputError,
    LibraryInventory,
    LibraryInventoryFullError,
    LibraryItemNotFoundError,
)


@pytest.fixture
def client():
    test_app = create_app(LibraryInventory())
    test_app.config.update(TESTING=True)
    return test_app.test_client()


def test_get_empty_inventory(client):
    response = client.get("/api/items")
    assert response.status_code == 200
    assert response.get_json() == {"count": 0, "items": []}


def test_post_book_then_get_list_and_item(client):
    created = client.post(
        "/api/items",
        json={"item_type": " BOOK ", "title": " Dune ", "author": "Frank Herbert", "isbn": "9780441013593"},
    )

    assert created.status_code == 201
    assert created.get_json()["item"] == {
        "id": 1,
        "item_type": "book",
        "title": "Dune",
        "author": "Frank Herbert",
        "isbn": "9780441013593",
    }
    listing = client.get("/api/items")
    detail = client.get("/api/items/1")
    assert listing.get_json()["count"] == 1
    assert detail.get_json()["item"]["title"] == "Dune"


def test_post_magazine(client):
    response = client.post(
        "/api/items", json={"item_type": "magazine", "title": "Science Monthly", "issue_number": 12}
    )
    assert response.status_code == 201
    assert response.get_json()["item"]["issue_number"] == 12


@pytest.mark.parametrize(
    "body,content_type",
    [
        (b"", "application/json"),
        (b"{broken", "application/json"),
        (b"[]", "application/json"),
        (b"null", "application/json"),
        (b'{"item_type":"book"}', "text/plain"),
    ],
)
def test_post_rejects_empty_malformed_or_non_object_json(client, body, content_type):
    response = client.post("/api/items", data=body, content_type=content_type)
    assert response.status_code == 400
    assert response.get_json()["error"] == "invalid_input"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"item_type": "book", "title": " ", "author": "A", "isbn": "1"},
        {"item_type": "book", "title": "Dune", "author": " ", "isbn": "1"},
        {"item_type": "book", "title": "Dune", "author": "A", "isbn": ""},
        {"item_type": "unknown", "title": "Dune"},
    ],
)
def test_post_rejects_missing_empty_or_unknown_fields(client, payload):
    response = client.post("/api/items", json=payload)
    assert response.status_code == 400
    assert response.get_json()["error"] == "invalid_input"


@pytest.mark.parametrize(
    "payload",
    [
        {"item_type": 5, "title": "Dune", "author": "A", "isbn": "1"},
        {"item_type": "book", "title": 5, "author": "A", "isbn": "1"},
        {"item_type": "book", "title": "Dune", "author": [], "isbn": "1"},
        {"item_type": "book", "title": "Dune", "author": "A", "isbn": "1", "extra": True},
        {"item_type": "magazine", "title": "Science", "issue_number": True},
        {"item_type": "magazine", "title": "Science", "issue_number": "12"},
        {"item_type": "magazine", "title": "Science", "issue_number": 0},
    ],
)
def test_post_rejects_wrong_types_and_unexpected_fields(client, payload):
    response = client.post("/api/items", json=payload)
    assert response.status_code == 400
    assert response.get_json()["error"] == "invalid_input"


def test_post_rejects_very_large_request_body(client):
    oversized_payload = '{"item_type":"book","title":"' + ("X" * 20_000) + '"}'
    response = client.post(
        "/api/items", data=oversized_payload, content_type="application/json"
    )
    assert response.status_code == 413
    assert response.get_json()["error"] == "request_too_large"


def test_post_rejects_field_over_length_limit(client):
    response = client.post(
        "/api/items",
        json={"item_type": "book", "title": "T" * 121, "author": "A", "isbn": "1"},
    )
    assert response.status_code == 400
    assert "at most 120" in response.get_json()["message"]


def test_unknown_item_is_json_404(client):
    response = client.get("/api/items/999")
    assert response.status_code == 404
    assert response.get_json()["error"] == "not_found"


def test_inventory_capacity_returns_conflict():
    test_app = create_app(LibraryInventory(max_items=1))
    test_app.config.update(TESTING=True)
    client = test_app.test_client()
    payload = {"item_type": "book", "title": "Dune", "author": "A", "isbn": "1"}

    assert client.post("/api/items", json=payload).status_code == 201
    full = client.post("/api/items", json=payload)
    assert full.status_code == 409
    assert full.get_json()["error"] == "inventory_full"


def test_inventory_validates_constructor_and_lookup_edge_cases():
    with pytest.raises(TypeError):
        LibraryInventory(max_items=True)
    with pytest.raises(ApiInputError):
        LibraryInventory(max_items=0)

    inventory = LibraryInventory()
    with pytest.raises(ApiInputError):
        inventory.get_item(True)
    with pytest.raises(ApiInputError):
        inventory.get_item(0)
    with pytest.raises(LibraryItemNotFoundError):
        inventory.get_item(1)


def test_inventory_returns_copies_not_mutable_internal_records():
    inventory = LibraryInventory()
    item = inventory.create_item({"item_type": "book", "title": "Dune", "author": "A", "isbn": "1"})
    item["title"] = "changed outside"
    assert inventory.get_item(1)["title"] == "Dune"

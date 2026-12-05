import pytest

import app as api


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(api, "items", [
        {"id": 1, "name": "Notebook", "description": "A ruled paper notebook"},
        {"id": 2, "name": "Pen", "description": "A blue ink pen"},
    ])
    api.app.config.update(TESTING=True)
    return api.app.test_client()


def test_get_items_returns_all_items(client):
    response = client.get("/api/items")

    assert response.status_code == 200
    assert len(response.get_json()) == 2


def test_get_item_found_and_missing(client):
    found = client.get("/api/items/1")
    missing = client.get("/api/items/99")

    assert found.status_code == 200
    assert found.get_json()["name"] == "Notebook"
    assert missing.status_code == 404
    assert missing.get_json() == {"error": "Item not found"}


@pytest.mark.parametrize(
    "payload",
    [{}, {"name": "  "}, {"name": 12}],
)
def test_post_rejects_missing_blank_or_non_string_name(client, payload):
    response = client.post("/api/items", json=payload)

    assert response.status_code == 400
    assert "error" in response.get_json()


def test_post_rejects_invalid_or_non_object_json(client):
    invalid_json = client.post("/api/items", data="{bad", content_type="application/json")
    array_json = client.post("/api/items", json=["not", "an", "object"])

    assert invalid_json.status_code == 400
    assert array_json.status_code == 400


def test_post_creates_item_and_assigns_id_when_inventory_is_empty(client, monkeypatch):
    monkeypatch.setattr(api, "items", [])

    response = client.post(
        "/api/items", json={"name": " Pencil ", "description": 5}
    )

    assert response.status_code == 201
    assert response.get_json() == {"id": 1, "name": "Pencil", "description": "5"}
    assert api.items == [response.get_json()]

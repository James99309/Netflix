"""Tests for /api/me/favorites - RTP-PL S2."""
import pytest


def test_add_and_list_favorite(authed_client):
    """Add + list roundtrip with a fixed person id."""
    pid = 1  # any int works since we do not FK-check entity_id existence
    r = authed_client.post("/api/me/favorites",
                            json={"entity_type": "person", "entity_id": pid})
    assert r.status_code == 201, r.data
    assert r.json["entity_type"] == "person"
    assert r.json["entity_id"] == pid

    r2 = authed_client.get("/api/me/favorites")
    assert r2.status_code == 200
    assert any(f["entity_id"] == pid and f["entity_type"] == "person" for f in r2.json)


def test_duplicate_favorite_409(authed_client):
    payload = {"entity_type": "person", "entity_id": 2}
    authed_client.post("/api/me/favorites", json=payload)
    r2 = authed_client.post("/api/me/favorites", json=payload)
    assert r2.status_code == 409


def test_invalid_type_400(authed_client):
    r = authed_client.post("/api/me/favorites",
                            json={"entity_type": "alarm", "entity_id": 1})
    assert r.status_code == 400


def test_invalid_entity_id_400(authed_client):
    r = authed_client.post("/api/me/favorites",
                            json={"entity_type": "person"})
    assert r.status_code == 400


def test_delete_favorite(authed_client):
    pid = 3
    authed_client.post("/api/me/favorites",
                        json={"entity_type": "person", "entity_id": pid})
    r = authed_client.delete(f"/api/me/favorites/person/{pid}")
    assert r.status_code == 204

    r2 = authed_client.get("/api/me/favorites")
    assert all(f["entity_id"] != pid or f["entity_type"] != "person" for f in r2.json)


def test_delete_missing_404(authed_client):
    r = authed_client.delete("/api/me/favorites/person/99999")
    assert r.status_code == 404


def test_add_device_favorite(authed_client):
    """Independent device can be favorited."""
    did = 7
    r = authed_client.post("/api/me/favorites",
                            json={"entity_type": "device", "entity_id": did})
    assert r.status_code == 201
    assert r.json["entity_type"] == "device"

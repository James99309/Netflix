def test_missing_bearer_401(client):
    r = client.post("/v1/_authping", json={})
    assert r.status_code == 401
    assert r.json()["message"] in ("missing_bearer", "invalid_token")


def test_bad_token_401(client):
    r = client.post("/v1/_authping", headers={"Authorization": "Bearer wrong"}, json={})
    assert r.status_code == 401

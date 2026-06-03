def test_health_ok(client):
    r = client.get("/v1/health")
    assert r.status_code == 200
    body = r.json()
    assert body["code"] == 0
    assert body["data"]["status"] == "healthy"


def test_version(client):
    r = client.get("/v1/version")
    assert r.status_code == 200
    assert "1.0" in r.json()["data"]["north_api_versions"]

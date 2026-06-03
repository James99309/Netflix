def test_patrol_tasks_stub_empty(client, auth_headers):
    r = client.get("/v1/terminal/patrol/tasks?status=-1&page=1&size=10",
                   headers={**auth_headers, "X-Terminal-Sn": "SN1"})
    assert r.status_code == 200
    assert r.json()["data"]["list"] == [] and r.json()["data"]["total"] == 0


def test_patrol_stat_before_id(client, auth_headers):
    r = client.get("/v1/terminal/patrol/tasks/stat", headers={**auth_headers, "X-Terminal-Sn": "SN1"})
    assert r.status_code == 200
    assert r.json()["data"]["total"] == 0


def test_orders_stub(client, auth_headers):
    r = client.get("/v1/terminal/orders?status=-1&page=1&size=10",
                   headers={**auth_headers, "X-Terminal-Sn": "SN1"})
    assert r.status_code == 200 and r.json()["data"]["list"] == []


def test_orders_stat_before_id(client, auth_headers):
    r = client.get("/v1/terminal/orders/stat", headers={**auth_headers, "X-Terminal-Sn": "SN1"})
    assert r.status_code == 200 and r.json()["data"]["total"] == 0


def test_remote_action_result_stub(client, auth_headers):
    r = client.post("/v1/terminal/remote_action/result", headers=auth_headers,
                    json={"trace_id": "t", "ts": 0, "body": {"action_id": 1, "success": True}})
    assert r.status_code == 200


def test_upload_image_stub(client, auth_headers):
    r = client.post("/v1/terminal/upload/image", headers=auth_headers)
    assert r.status_code == 200

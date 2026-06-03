import respx
import httpx


@respx.mock
def test_login_proxies_to_internal(client, auth_headers):
    respx.post("http://app:5001/internal/terminal/login").mock(
        return_value=httpx.Response(200, json={"code": 0, "message": "ok",
            "data": {"token": "tk-x", "user_info": {"real_name": "张三"}}}))
    r = client.post("/v1/terminal/login", headers={**auth_headers, "X-Terminal-Sn": "SN1"},
                    json={"trace_id": "t", "ts": 0, "body": {"username": "u", "password": "p", "sn": "SN1"}})
    assert r.status_code == 200
    assert r.json()["data"]["token"] == "tk-x"


@respx.mock
def test_login_failure_maps_status(client, auth_headers):
    respx.post("http://app:5001/internal/terminal/login").mock(
        return_value=httpx.Response(401, json={"code": 401, "message": "invalid_credentials", "data": None}))
    r = client.post("/v1/terminal/login", headers={**auth_headers, "X-Terminal-Sn": "SN1"},
                    json={"trace_id": "t", "ts": 0, "body": {"username": "u", "password": "wrong", "sn": "SN1"}})
    assert r.status_code == 401


def test_login_missing_sn_400(client, auth_headers):
    r = client.post("/v1/terminal/login", headers=auth_headers,
                    json={"trace_id": "t", "ts": 0, "body": {"username": "u", "password": "p"}})
    assert r.status_code == 400


def test_init_returns_features(client, auth_headers):
    r = client.post("/v1/terminal/init", headers={**auth_headers, "X-Terminal-Sn": "SN1"},
                    json={"trace_id": "t", "ts": 0, "body": {}})
    assert r.status_code == 200
    assert r.json()["data"]["features"]["gps_report"] is True


def test_qrcode_stub(client, auth_headers):
    r = client.post("/v1/terminal/login/qrcode", headers={**auth_headers, "X-Terminal-Sn": "SN1"},
                    json={"trace_id": "t", "ts": 0, "body": {"sn": "SN1"}})
    assert r.status_code == 200
    assert r.json()["data"]["qrid"] == ""


def test_qr_poll_stub(client, auth_headers):
    r = client.post("/v1/terminal/login/qr_poll", headers=auth_headers,
                    json={"trace_id": "t", "ts": 0, "body": {"qrid": "x"}})
    assert r.status_code == 200
    assert r.json()["data"]["status"] == 2

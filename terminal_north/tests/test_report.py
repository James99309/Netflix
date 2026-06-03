import respx
import httpx


@respx.mock
def test_bluetooth_forwards_observe(client, auth_headers):
    route = respx.post("http://app:5001/internal/positioning/observe").mock(
        return_value=httpx.Response(200, json={"code": 0, "message": "ok", "data": {"next_second": 10}}))
    body = {"beacons": [{"major": 1, "minor": 2, "rssi": -60},
                        {"major": 1, "minor": 3, "rssi": -70},
                        {"major": 1, "minor": 4, "rssi": -80}]}
    r = client.post("/v1/terminal/report/bluetooth",
                    headers={**auth_headers, "X-Terminal-Sn": "SN1"},
                    json={"trace_id": "t", "ts": 0, "body": body})
    assert r.status_code == 200
    assert r.json()["data"]["next_second"] == 10
    assert route.called


def test_bluetooth_too_few_400(client, auth_headers):
    r = client.post("/v1/terminal/report/bluetooth",
                    headers={**auth_headers, "X-Terminal-Sn": "SN1"},
                    json={"trace_id": "t", "ts": 0, "body": {"beacons": [{"major": 1, "minor": 2, "rssi": -60}]}})
    assert r.status_code == 400


def test_bluetooth_missing_sn_400(client, auth_headers):
    r = client.post("/v1/terminal/report/bluetooth", headers=auth_headers,
                    json={"trace_id": "t", "ts": 0, "body": {"beacons": [{"major": 1, "minor": 2, "rssi": -60},
                                                                          {"major": 1, "minor": 3, "rssi": -70},
                                                                          {"major": 1, "minor": 4, "rssi": -80}]}})
    assert r.status_code == 400


@respx.mock
def test_gps_forwards_observe(client, auth_headers):
    route = respx.post("http://app:5001/internal/positioning/observe").mock(
        return_value=httpx.Response(200, json={"code": 0, "message": "ok", "data": {"next_second": 7}}))
    r = client.post("/v1/terminal/report/gps", headers={**auth_headers, "X-Terminal-Sn": "SN1"},
                    json={"trace_id": "t", "ts": 0, "body": {"points": [{"lng": 1.0, "lat": 2.0, "valid": True}]}})
    assert r.status_code == 200 and r.json()["data"]["next_second"] == 7 and route.called


def test_cell_returns_next_second(client, auth_headers):
    r = client.post("/v1/terminal/report/cell", headers={**auth_headers, "X-Terminal-Sn": "SN1"},
                    json={"trace_id": "t", "ts": 0, "body": {"cell_status": "CELL_STATE_CAPLOW", "cell_level": 15}})
    assert r.status_code == 200 and "next_second" in r.json()["data"]


def test_basic(client, auth_headers):
    r = client.get("/v1/terminal/report/basic", headers=auth_headers)
    assert r.status_code == 200 and r.json()["data"]["next_second"] == 10

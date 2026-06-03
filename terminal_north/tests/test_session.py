import respx
import httpx


@respx.mock
def test_session_online_forwards(client, auth_headers):
    route = respx.post("http://app:5001/internal/terminal/session").mock(
        return_value=httpx.Response(200, json={"code": 0, "message": "ok", "data": {}}))
    r = client.post("/v1/gateway/session/online", headers=auth_headers,
                    json={"sn": "SN1", "connected_at": 1, "peer_addr": "1.2.3.4:5"})
    assert r.status_code == 200 and route.called


@respx.mock
def test_session_offline_forwards(client, auth_headers):
    route = respx.post("http://app:5001/internal/terminal/session").mock(
        return_value=httpx.Response(200, json={"code": 0, "message": "ok", "data": {}}))
    r = client.post("/v1/gateway/session/offline", headers=auth_headers,
                    json={"sn": "SN1", "reason": "tcp_closed"})
    assert r.status_code == 200 and route.called


def test_push_ack_idempotent(client, auth_headers):
    p = {"event_id": "evt-xyz", "sn": "SN1", "ack_code": 0}
    r1 = client.post("/v1/gateway/session/push_ack", headers=auth_headers, json=p)
    r2 = client.post("/v1/gateway/session/push_ack", headers=auth_headers, json=p)
    assert r1.status_code == 200 and r2.status_code == 200


@respx.mock
def test_feature_state_report(client, auth_headers):
    route = respx.post("http://app:5001/internal/terminal/feature-state").mock(
        return_value=httpx.Response(200, json={"code": 0, "message": "ok", "data": {}}))
    r = client.post("/v1/terminal/feature/state/report",
                    headers={**auth_headers, "X-Terminal-Sn": "SN1"},
                    json={"trace_id": "t", "ts": 0, "body": {"features": {"gps_report": True}, "trigger": "boot"}})
    assert r.status_code == 200 and route.called


def test_feature_set_result(client, auth_headers):
    r = client.post("/v1/terminal/feature/set/result",
                    headers={**auth_headers, "X-Terminal-Sn": "SN1"},
                    json={"trace_id": "t", "ts": 0, "body": {"set_id": 12, "applied": {}, "failed": {}}})
    assert r.status_code == 200 and r.json()["data"]["set_id"] == 12

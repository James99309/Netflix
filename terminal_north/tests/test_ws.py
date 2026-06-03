import asyncio
import pytest


def test_ws_rejects_bad_token(client):
    with pytest.raises(Exception):
        with client.websocket_connect("/v1/gateway/subscribe",
                headers={"Authorization": "Bearer wrong", "X-Gateway-Id": "g"}):
            pass


def test_ws_accept_ping_pong(client, auth_headers):
    with client.websocket_connect("/v1/gateway/subscribe",
            headers={**auth_headers, "X-Gateway-Id": "gw-001"}) as ws:
        ws.send_json({"kind": "ping", "ts": 123})
        msg = ws.receive_json()
        assert msg["kind"] == "pong" and msg["ts"] == 123


class _FakeWS:
    def __init__(self):
        self.sent = []
    async def send_json(self, d):
        self.sent.append(d)


def test_manager_offline_queue_and_replay():
    from terminal_north.ws.manager import WSManager
    async def run():
        m = WSManager()
        await m.push("SNX", {"type": "feature.set", "body": {"set_id": 1, "features": {"gps_report": True}}})
        ws = _FakeWS()
        await m.attach(ws, "gw-1")
        m.mark_online("SNX")
        await m.replay("SNX")
        assert any(e.get("type") == "feature.set" for e in ws.sent)
    asyncio.run(run())


def test_manager_feature_set_collapse():
    from terminal_north.ws.manager import WSManager
    async def run():
        m = WSManager()
        await m.push("SNY", {"type": "feature.set", "body": {"set_id": 1}})
        await m.push("SNY", {"type": "feature.set", "body": {"set_id": 2}})
        ws = _FakeWS()
        await m.attach(ws, "g")
        m.mark_online("SNY")
        await m.replay("SNY")
        fs = [e for e in ws.sent if e.get("type") == "feature.set"]
        assert len(fs) == 1 and fs[0]["body"]["set_id"] == 2   # 折叠为最新
    asyncio.run(run())


def test_manager_push_online_direct():
    from terminal_north.ws.manager import WSManager
    async def run():
        m = WSManager()
        ws = _FakeWS()
        await m.attach(ws, "g")
        m.mark_online("SNZ")
        delivered = await m.push("SNZ", {"type": "remote_action.exec", "body": {"action_id": 5}})
        assert delivered is True
        assert ws.sent and ws.sent[-1]["target_sn"] == "SNZ"
    asyncio.run(run())

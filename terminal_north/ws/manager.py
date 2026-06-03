"""WS 下行管理 — north_api/03. 单 gateway 连接 + 离线队列 + ack. 单实例内存."""
import time
from collections import defaultdict


class WSManager:
    def __init__(self):
        self._ws = None
        self._gateway_id = None
        self._online = set()
        self._offline_q = defaultdict(list)
        self._seq = 0

    def _next_id(self):
        self._seq += 1
        return f"evt-{self._seq:08d}"

    async def attach(self, ws, gateway_id):
        self._ws = ws
        self._gateway_id = gateway_id

    def detach(self, ws):
        if self._ws is ws:
            self._ws = None
            self._gateway_id = None

    def mark_online(self, sn):
        self._online.add(sn)

    def mark_offline(self, sn):
        self._online.discard(sn)

    async def replay(self, sn):
        pending = self._offline_q.pop(sn, [])
        latest_feature = None
        others = []
        for evt in pending:
            if evt["type"] == "feature.set":
                latest_feature = evt
            else:
                others.append(evt)
        for evt in ([latest_feature] if latest_feature else []) + others:
            await self._send(evt)

    async def push(self, sn, event):
        evt = {"kind": "event", "id": self._next_id(), "type": event["type"],
               "target_sn": sn, "ts": int(time.time() * 1000), "body": event.get("body", {})}
        if self._ws is not None and sn in self._online:
            await self._send(evt)
            return True
        self._offline_q[sn].append(evt)
        return False

    async def _send(self, evt):
        if self._ws is not None:
            await self._ws.send_json(evt)


_mgr = None


def get_ws_manager():
    global _mgr
    if _mgr is None:
        _mgr = WSManager()
    return _mgr

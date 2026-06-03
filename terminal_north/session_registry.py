"""内存会话注册表 — SN→{token,...} + ack 幂等去重 (单实例)."""
import threading


class SessionRegistry:
    def __init__(self):
        self._sessions = {}
        self._seen_ids = set()
        self._lock = threading.Lock()

    def set(self, sn, **fields):
        with self._lock:
            self._sessions.setdefault(sn, {}).update(fields)

    def get(self, sn):
        with self._lock:
            return dict(self._sessions.get(sn, {}))

    def drop(self, sn):
        with self._lock:
            self._sessions.pop(sn, None)

    def seen(self, dedup_id):
        with self._lock:
            if dedup_id in self._seen_ids:
                return True
            self._seen_ids.add(dedup_id)
            return False


registry = SessionRegistry()

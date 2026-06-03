"""Kalman 状态 + RSSI 历史的存取接口. 进程内实现; Redis 实现是 drop-in 槽位. Spec C S5."""
from abc import ABC, abstractmethod
from collections import deque


class FilterStateStore(ABC):
    @abstractmethod
    def get_kalman(self, device_id, now, ttl_sec):
        """超 ttl 返回 None (调用方当首帧). now=当前 datetime."""
        ...

    @abstractmethod
    def set_kalman(self, device_id, state):
        ...

    @abstractmethod
    def get_rssi_history(self, device_id, beacon_key):
        ...

    @abstractmethod
    def push_rssi(self, device_id, beacon_key, rssi, maxlen):
        ...

    @abstractmethod
    def drop(self, device_id):
        ...


class InMemoryFilterStateStore(FilterStateStore):
    """进程内 dict. 单进程 16 gthread 共享同一实例 (内存一致)."""

    def __init__(self):
        self._kalman = {}       # device_id -> KalmanState
        self._rssi = {}         # device_id -> {beacon_key: deque}

    def get_kalman(self, device_id, now, ttl_sec):
        st = self._kalman.get(device_id)
        if st is None:
            return None
        if st.last_ts is not None and (now - st.last_ts).total_seconds() > ttl_sec:
            # 失效: 丢状态 + 清历史 (人离开/新会话)
            self.drop(device_id)
            return None
        return st

    def set_kalman(self, device_id, state):
        self._kalman[device_id] = state

    def get_rssi_history(self, device_id, beacon_key):
        return list(self._rssi.get(device_id, {}).get(beacon_key, []))

    def push_rssi(self, device_id, beacon_key, rssi, maxlen):
        dev = self._rssi.setdefault(device_id, {})
        dq = dev.get(beacon_key)
        if dq is None or dq.maxlen != maxlen:
            dq = deque(dq or [], maxlen=maxlen)
            dev[beacon_key] = dq
        dq.append(float(rssi))

    def drop(self, device_id):
        self._kalman.pop(device_id, None)
        self._rssi.pop(device_id, None)


_filter_store = InMemoryFilterStateStore()


def get_filter_store():
    return _filter_store

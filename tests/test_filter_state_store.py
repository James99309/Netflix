"""FilterStateStore 进程内状态 (Kalman + RSSI 历史) + TTL 失效 — Spec C S5."""
from datetime import datetime, timezone, timedelta
from app.positioning.engine.state_store import InMemoryFilterStateStore
from app.positioning.engine.kalman import CVKalman


def _ts(sec):
    return datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=sec)


def test_kalman_roundtrip():
    store = InMemoryFilterStateStore()
    kf = CVKalman()
    st = kf.init_state(1.0, 2.0, _ts(0))
    store.set_kalman(7, st)
    got = store.get_kalman(7, now=_ts(1), ttl_sec=30)
    assert got is not None and abs(got.s[0] - 1.0) < 1e-9


def test_kalman_ttl_expiry_returns_none():
    store = InMemoryFilterStateStore()
    kf = CVKalman()
    st = kf.init_state(1.0, 2.0, _ts(0))
    store.set_kalman(7, st)
    # 距 last_ts 超 ttl → None
    assert store.get_kalman(7, now=_ts(60), ttl_sec=30) is None


def test_rssi_history_ring():
    store = InMemoryFilterStateStore()
    for v in [-60, -61, -62, -63, -64, -65]:
        store.push_rssi(7, '200:1', v, maxlen=5)
    hist = store.get_rssi_history(7, '200:1')
    assert len(hist) == 5 and hist[-1] == -65 and hist[0] == -61


def test_drop_clears_device():
    store = InMemoryFilterStateStore()
    kf = CVKalman()
    store.set_kalman(7, kf.init_state(0, 0, _ts(0)))
    store.push_rssi(7, '200:1', -60, maxlen=5)
    store.drop(7)
    assert store.get_kalman(7, now=_ts(1), ttl_sec=30) is None
    assert store.get_rssi_history(7, '200:1') == []

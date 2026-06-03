"""CSV 真实迹迹重放 loader — Spec C §8 预留 (实采数据上来同套测试验真)."""
import io
from app.positioning.engine.replay import load_trace_from_string


def test_load_trace_groups_by_ts():
    csv = (
        "ts,major,minor,rssi\n"
        "2026-06-03T10:00:00Z,200,1,-60\n"
        "2026-06-03T10:00:00Z,200,2,-65\n"
        "2026-06-03T10:00:04Z,200,1,-58\n"
    )
    obs_list = load_trace_from_string(csv, device_id=7, device_code='T')
    assert len(obs_list) == 2           # 两个时间戳 → 两帧
    assert len(obs_list[0].beacons) == 2
    assert obs_list[0].beacons[0].major == 200
    assert obs_list[1].beacons[0].rssi == -58

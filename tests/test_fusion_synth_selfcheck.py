"""合成真值工具自检: 前向模型与解析模型自洽 (无噪声时距离可逆)."""
import math
from tests.fusion_synth import forward_rssi, FakeBeacon


def test_forward_rssi_inverts_to_distance():
    # A=-59, n=2.5, d=4m → rssi; 反算 d 应 ≈ 4
    a, n, d = -59.0, 2.5, 4.0
    rssi = forward_rssi(a, n, d, noise=0.0)
    d_back = 10 ** ((a - rssi) / (10 * n))
    assert abs(d_back - d) < 1e-6


def test_forward_rssi_monotonic():
    # 距离越远 RSSI 越弱
    assert forward_rssi(-59, 2.5, 2, 0.0) > forward_rssi(-59, 2.5, 8, 0.0)


def test_fake_beacon_distance():
    b = FakeBeacon(id=1, x=0.0, y=0.0, floor_id=24, area_id=10, tx_power=-59)
    assert abs(b.distance_to(3.0, 4.0) - 5.0) < 1e-9

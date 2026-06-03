"""RSSI→距离换算 + A(1m参考RSSI)三级解析 — Spec C S2."""
import math
from app.positioning.engine.rssi_distance import rssi_to_distance, resolve_a, DEFAULT_A


def test_resolve_a_prefers_tx_power():
    assert resolve_a(-62, default_a=-59) == -62.0


def test_resolve_a_falls_back_to_default():
    assert resolve_a(None, default_a=-59) == -59.0
    assert resolve_a(None) == float(DEFAULT_A)


def test_rssi_at_one_meter_is_one_meter():
    # rssi == A → d = 1m
    assert abs(rssi_to_distance(-59, a=-59, n_value=2.5) - 1.0) < 1e-9


def test_rssi_to_distance_matches_formula():
    a, n, rssi = -59.0, 2.5, -75.0
    expect = 10 ** ((a - rssi) / (10 * n))
    assert abs(rssi_to_distance(rssi, a=a, n_value=n) - expect) < 1e-6


def test_distance_clamped():
    # 极强 RSSI → 不小于 d_min; 极弱 → 不大于 d_max
    assert rssi_to_distance(50, a=-59, n_value=2.5) == 0.5
    assert rssi_to_distance(-200, a=-59, n_value=2.5) == 50.0


def test_bad_n_falls_back():
    # n<=0 用 2.5 兜底, 不崩
    d = rssi_to_distance(-75, a=-59, n_value=0)
    assert d > 0

"""Hampel 中位数±k·MAD 离群过滤 — Spec C S1."""
from app.positioning.engine.filters.hampel import hampel_filter


def test_history_too_short_passes_through():
    # 历史 < 3 不判离群, 直接采用 new
    val, is_out = hampel_filter([-60, -61], -10, k=3.0)
    assert val == -10.0 and is_out is False


def test_normal_value_passes():
    hist = [-60, -61, -59, -60, -62]
    val, is_out = hampel_filter(hist, -60, k=3.0)
    assert val == -60.0 and is_out is False


def test_outlier_replaced_by_median():
    hist = [-60, -61, -59, -60, -62]
    val, is_out = hampel_filter(hist, -10, k=3.0)  # 突跳到 -10
    assert is_out is True
    assert val == -60.0  # median(hist)


def test_zero_mad_does_not_flag():
    # 历史全相同 → mad=0 → 不判离群 (无离散度信息)
    val, is_out = hampel_filter([-60, -60, -60, -60], -50, k=3.0)
    assert is_out is False and val == -50.0

"""RSSI → 距离换算 + A(1m参考RSSI) 解析. Spec C S2.

d = 10 ^ ((A - rssi) / (10 * n)),  clamp 到 [d_min, d_max].
A 来源: 信标 tx_power → DEFAULT_A (调用方传入). 场景级默认 (LocationRule beacon_default) 为未来扩展, 当前未接.
"""

DEFAULT_A = -59.0  # iBeacon 典型 1m 参考 RSSI (dBm)


def resolve_a(tx_power, default_a=DEFAULT_A):
    """信标出厂功率优先; 缺省回退场景默认值."""
    return float(tx_power) if tx_power is not None else float(default_a)


def rssi_to_distance(rssi, a, n_value, *, d_min=0.5, d_max=50.0):
    if n_value is None or n_value <= 0:
        n_value = 2.5
    d = 10 ** ((a - rssi) / (10.0 * n_value))
    return max(d_min, min(d_max, d))

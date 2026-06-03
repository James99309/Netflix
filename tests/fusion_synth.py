"""Spec C 合成真值生成器 (测试工具, 非被测代码).

前向模型: RSSI(d) = A - 10*n*log10(d) + N(0, sigma).
固定随机种子保证确定性. 用于端到端精度 / 对抗测试.
"""
import math
import random
from dataclasses import dataclass


def forward_rssi(a: float, n: float, d: float, noise: float = 0.0, rng: random.Random = None) -> float:
    """已知 A(1m参考RSSI)/n(路损指数)/d(米) → RSSI(dBm). noise=高斯标准差."""
    d = max(d, 0.1)
    base = a - 10.0 * n * math.log10(d)
    if noise > 0.0:
        base += (rng or random).gauss(0.0, noise)
    return base


@dataclass
class FakeBeacon:
    id: int
    x: float
    y: float
    floor_id: int
    area_id: int
    tx_power: float = -59.0

    def distance_to(self, x: float, y: float) -> float:
        return math.hypot(self.x - x, self.y - y)


def simulate_beacons_rssi(beacons, true_x, true_y, n=2.5, noise=0.0, seed=42):
    """对每个 beacon 按真值位置生成 (major-less) RSSI. 返回 [(beacon, rssi)]."""
    rng = random.Random(seed)
    out = []
    for b in beacons:
        d = b.distance_to(true_x, true_y)
        rssi = forward_rssi(b.tx_power, n, d, noise=noise, rng=rng)
        out.append((b, rssi))
    return out

"""线性闭式 WLS 三角定位 — Spec C S3."""
import math
from app.positioning.engine.wls import solve_wls


def _d(ax, ay, px, py):
    return math.hypot(ax - px, ay - py)


def test_recovers_known_point_no_noise():
    # 4 信标围一圈, 真值 (3,4); 用精确距离 → 应恢复 (3,4)
    true_x, true_y = 3.0, 4.0
    bxy = [(0, 0), (10, 0), (10, 10), (0, 10)]
    anchors = [(x, y, _d(x, y, true_x, true_y), 1.0) for (x, y) in bxy]
    res = solve_wls(anchors)
    assert res is not None
    x, y, rms = res
    assert abs(x - true_x) < 1e-6 and abs(y - true_y) < 1e-6
    assert rms < 1e-6


def test_too_few_anchors_returns_none():
    assert solve_wls([(0, 0, 1.0, 1.0), (1, 0, 1.0, 1.0)]) is None


def test_collinear_anchors_returns_none():
    # 三点共线 → 法矩阵奇异 → None
    anchors = [(0, 0, 5.0, 1.0), (5, 0, 5.0, 1.0), (10, 0, 5.0, 1.0)]
    assert solve_wls(anchors) is None


def test_weighting_biases_toward_close_beacon():
    # 含一个错误的远信标但权重低 → 结果仍接近真值
    true_x, true_y = 2.0, 2.0
    good = [(0, 0), (4, 0), (0, 4)]
    anchors = [(x, y, _d(x, y, true_x, true_y), 4.0) for (x, y) in good]
    anchors.append((10, 10, 1.0, 0.01))  # 错误距离, 极低权重
    res = solve_wls(anchors)
    assert res is not None
    x, y, _ = res
    assert abs(x - true_x) < 1.0 and abs(y - true_y) < 1.0

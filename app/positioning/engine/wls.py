"""线性闭式加权最小二乘三角定位. Spec C S3.

圆方程 (x-xi)^2+(y-yi)^2 = di^2, 选参考锚点差分消去 x^2+y^2 二次项,
解加权法方程 (A^T W A) p = A^T W b. 共线/不足 → None.
"""
import math
import numpy as np


def solve_wls(anchors):
    """anchors = [(x, y, d, w)], 需 >=3. 返回 (x, y, residual_rms) 或 None."""
    if anchors is None or len(anchors) < 3:
        return None
    # 选权重最大的锚点作参考, 避免低质量锚点污染所有方程
    ref_idx = max(range(len(anchors)), key=lambda i: anchors[i][3])
    xr, yr, dr, wr = anchors[ref_idx]
    A, b, w_rows = [], [], []
    for idx, (xi, yi, di, wi) in enumerate(anchors):
        if idx == ref_idx:
            continue
        A.append([2.0 * (xr - xi), 2.0 * (yr - yi)])
        b.append(di * di - dr * dr - xi * xi - yi * yi + xr * xr + yr * yr)
        w_rows.append(wi)
    A = np.array(A, dtype=float)
    b = np.array(b, dtype=float)
    W = np.diag(w_rows)
    N = A.T @ W @ A
    if abs(np.linalg.det(N)) < 1e-9:
        return None
    try:
        p = np.linalg.solve(N, A.T @ W @ b)
    except np.linalg.LinAlgError:
        return None
    x, y = float(p[0]), float(p[1])
    res = [math.hypot(x - xi, y - yi) - di for (xi, yi, di, _w) in anchors]
    rms = math.sqrt(sum(r * r for r in res) / len(res))
    return (x, y, rms)

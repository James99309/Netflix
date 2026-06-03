# Spec C 融合定位 (Part J 核心) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把 Engine 里 `multi_beacon_with_rssi` 路径从"降级 nearest_beacon"升级成 5 段融合流水线 (Hampel → RSSI→距离 → 线性闭式 WLS → 楼层投票 → 恒速 CV Kalman),落成新 Strategy `trilateration_v2`,挂在逐级降级路由上。

**Architecture:** 纯函数单元 (hampel/rssi_distance/wls/kalman) 先行、可脱 DB 单测;再组装 `trilateration_v2` Strategy + `FilterStateStore` 进程内状态接口 (Redis 槽位);改 `PositioningEngine.locate` 成 fingerprint→trilateration→nearest→gps→static 降级阶梯 (fingerprint stub 槽位);验证用合成真值 + 对抗用例 + CSV 重放预留。所有参数走 LocationRule (kpi/beacon_default/global)。

**Tech Stack:** Python 3.11 / Flask / SQLAlchemy / numpy (新增) / pytest。服务器 `root@100.73.245.109:/root/Netflex_claude/Netflex`,分支 `feat/location-fusion-spec-c`,本地不同步,全程 SSH。

**Spec:** `docs/superpowers/specs/2026-06-03-location-fusion-spec-c-design.md`

---

## 环境与测试执行协议 (每个 task 通用)

**前置 (Sprint 0 T0.1 完成后即满足)**: dev 模式运行,`./app` 热挂载进 `netflex-app` 容器,镜像含 numpy。

**改代码**: 编辑服务器 `/root/Netflex_claude/Netflex/<path>`。`app/` 下文件经 dev 挂载自动同步进容器,无需 docker cp。

**跑测试** (tests/ 未挂载,需 cp 进容器):
```bash
cd /root/Netflex_claude/Netflex
docker cp tests/<testfile>.py netflex-app:/app/tests/<testfile>.py
docker exec netflex-app python -m pytest tests/<testfile>.py -v
```
纯函数测试也可直接在容器跑 (模块已随 ./app 挂载)。

**提交**: `git add <files> && git commit -m "..."` (分支 feat/location-fusion-spec-c)。提交信息结尾加 `Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>`。

**命名约定 (避坑)**:
- DB 信标坐标列 = `Device.indoor_pos_x` / `indoor_pos_y`;`IndoorPosition` 输出契约用 `x`/`y`;`to_db_row()` 落库列 `indoor_x`/`indoor_y`。三层别名,勿混。
- 信标解析: `Device.query.filter_by(major=, minor=).filter(Device.deleted_at.is_(None)).first()`。
- 现有 `DevicePosition(device_id, ts, mode, source, is_stale=False, accuracy_m=None, outdoor=None, indoor=None, algo_metadata=None, project_id=None)`;`IndoorPosition(area_id, floor_id, x, y, nearest_beacon_id=None, distance_to_beacon_m=None)`。

---

## File Structure

| 文件 | 职责 | 新建/改 |
|---|---|---|
| `requirements.txt` | 加 numpy | 改 |
| `app/positioning/engine/filters/__init__.py` | 包 | 新建 |
| `app/positioning/engine/filters/hampel.py` | Hampel 离群过滤纯函数 | 新建 |
| `app/positioning/engine/rssi_distance.py` | RSSI→距离 + A 解析纯函数 | 新建 |
| `app/positioning/engine/wls.py` | 线性闭式 WLS 纯函数 | 新建 |
| `app/positioning/engine/kalman.py` | 恒速 CV Kalman 纯类 | 新建 |
| `app/positioning/engine/state_store.py` | FilterStateStore 接口 + InMemory 实现 | 新建 |
| `app/positioning/engine/strategies/trilateration_v2.py` | 组装 Strategy (子降级返 None) | 新建 |
| `app/positioning/engine/strategies/fingerprint_knn.py` | stub 槽位 | 新建 |
| `app/positioning/engine/rules/defaults.py` | KPI/beacon_default 补键 | 改 |
| `app/positioning/engine/pipeline.py` | locate() 路由阶梯改造 | 改 |
| `tests/fusion_synth.py` | 合成真值生成器 (测试工具, 非 test_) | 新建 |
| `tests/test_hampel.py` | Hampel 单测 | 新建 |
| `tests/test_rssi_distance.py` | RSSI→距离单测 | 新建 |
| `tests/test_wls.py` | WLS 单测 | 新建 |
| `tests/test_kalman.py` | Kalman 单测 | 新建 |
| `tests/test_filter_state_store.py` | 状态接口单测 | 新建 |
| `tests/test_trilateration_v2.py` | 组装 Strategy 测试 (DB) | 新建 |
| `tests/test_fingerprint_stub.py` | stub 测试 | 新建 |
| `tests/test_fusion_router.py` | 路由阶梯测试 | 新建 |
| `tests/test_fusion_e2e.py` | 端到端精度 + 对抗 (DB) | 新建 |
| `tests/test_replay_loader.py` | CSV 重放 loader 冒烟 | 新建 |
| `app/positioning/engine/replay.py` | CSV → PositionObservation loader | 新建 |

---

## Sprint 0 — 脚手架 (numpy + dev 模式 + 合成工具)

### Task 0.1: 加 numpy 依赖 + 起 dev 模式

**Files:**
- Modify: `requirements.txt`

- [ ] **Step 1: 看当前 requirements.txt 末尾,确认无 numpy**

Run: `cd /root/Netflex_claude/Netflex && grep -i numpy requirements.txt || echo "no numpy"`
Expected: `no numpy`

- [ ] **Step 2: 加 numpy 到 requirements.txt**

在 `requirements.txt` 末尾追加一行:
```
numpy==2.2.1
```
(若 pip 解析失败回退到 `numpy>=1.26,<3`。)

- [ ] **Step 3: 起 dev 模式 (重建镜像含 numpy + 挂载 ./app)**

Run: `cd /root/Netflex_claude/Netflex && make dev 2>&1 | tail -20`
Expected: app/terminal-north 容器 up;若 make dev 不重建镜像,则显式 `docker compose -f docker-compose.bundle.yml -f docker-compose.dev.yml up -d --build app` 重建。

- [ ] **Step 4: 验证 numpy 在容器可用 + ./app 已挂载**

Run:
```bash
docker exec netflex-app python -c "import numpy; print('numpy', numpy.__version__)"
docker inspect netflex-app --format '{{range .Mounts}}{{.Destination}} {{end}}' | tr ' ' '\n' | grep -E '/app/app'
```
Expected: `numpy 2.2.1` (或版本号) + 输出含 `/app/app`。

- [ ] **Step 5: Commit**

```bash
git add requirements.txt && git commit -m "build: add numpy for Spec C fusion (WLS/Kalman)"
```

---

### Task 0.2: 合成真值生成器 (前向模型, 测试工具)

**Files:**
- Create: `tests/fusion_synth.py`
- Test: `tests/test_fusion_synth_selfcheck.py`

合成工具:摆已知信标 + 给真值位置 → 前向模型 `RSSI = A − 10·n·log₁₀(d) + N(0,σ)` 造 RSSI。被后续端到端/对抗测试复用。**自身也要自测** (前向→反算 d 应一致)。

- [ ] **Step 1: 写自测 (先失败)**

Create `tests/test_fusion_synth_selfcheck.py`:
```python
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
```

- [ ] **Step 2: 跑测试确认失败**

Run: `docker cp tests/test_fusion_synth_selfcheck.py netflex-app:/app/tests/ && docker exec netflex-app python -m pytest tests/test_fusion_synth_selfcheck.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'tests.fusion_synth'`

- [ ] **Step 3: 实现 fusion_synth.py**

Create `tests/fusion_synth.py`:
```python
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
```

- [ ] **Step 4: 跑测试确认通过**

Run: `docker cp tests/fusion_synth.py netflex-app:/app/tests/ && docker cp tests/test_fusion_synth_selfcheck.py netflex-app:/app/tests/ && docker exec netflex-app python -m pytest tests/test_fusion_synth_selfcheck.py -v`
Expected: 3 passed

- [ ] **Step 5: Commit**

```bash
git add tests/fusion_synth.py tests/test_fusion_synth_selfcheck.py
git commit -m "test: 合成真值生成器 (前向 RSSI 模型) + 自检"
```

---

## Sprint 1 — 纯函数算法单元 (脱 DB)

### Task 1.1: Hampel 离群过滤

**Files:**
- Create: `app/positioning/engine/filters/__init__.py` (空)
- Create: `app/positioning/engine/filters/hampel.py`
- Test: `tests/test_hampel.py`

- [ ] **Step 1: 写失败测试**

Create `tests/test_hampel.py`:
```python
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
```

- [ ] **Step 2: 跑确认失败**

Run: `docker exec netflex-app python -m pytest tests/test_hampel.py -v`
(先 `docker cp tests/test_hampel.py netflex-app:/app/tests/`)
Expected: FAIL — `ModuleNotFoundError ... filters.hampel`

- [ ] **Step 3: 实现 hampel.py**

Create `app/positioning/engine/filters/__init__.py` (空文件)。
Create `app/positioning/engine/filters/hampel.py`:
```python
"""Hampel 离群过滤: 中位数 ± k·MAD. Spec C S1."""
import statistics

MAD_TO_STD = 1.4826  # MAD → 标准差换算常数 (正态假设)


def hampel_filter(history, new, k=3.0):
    """history=近 window 个原始 RSSI (不含 new). 返回 (采用值, is_outlier).

    历史 < 3 或 MAD=0 时不判离群, 直接采用 new (无足够离散度信息).
    离群 → 用 median 替代本帧 (保留参与下游, 不污染历史).
    """
    new = float(new)
    if len(history) < 3:
        return new, False
    median = statistics.median(history)
    mad = statistics.median([abs(x - median) for x in history])
    if mad == 0:
        return new, False
    threshold = k * MAD_TO_STD * mad
    if abs(new - median) > threshold:
        return float(median), True
    return new, False
```

- [ ] **Step 4: 跑确认通过**

Run: `docker cp tests/test_hampel.py netflex-app:/app/tests/ && docker exec netflex-app python -m pytest tests/test_hampel.py -v`
Expected: 4 passed

- [ ] **Step 5: Commit**

```bash
git add app/positioning/engine/filters/ tests/test_hampel.py
git commit -m "feat: Hampel 离群过滤 (Spec C S1)"
```

---

### Task 1.2: RSSI → 距离 + A 解析

**Files:**
- Create: `app/positioning/engine/rssi_distance.py`
- Test: `tests/test_rssi_distance.py`

- [ ] **Step 1: 写失败测试**

Create `tests/test_rssi_distance.py`:
```python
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
```

- [ ] **Step 2: 跑确认失败**

Run: `docker cp tests/test_rssi_distance.py netflex-app:/app/tests/ && docker exec netflex-app python -m pytest tests/test_rssi_distance.py -v`
Expected: FAIL — module 不存在

- [ ] **Step 3: 实现 rssi_distance.py**

Create `app/positioning/engine/rssi_distance.py`:
```python
"""RSSI → 距离换算 + A(1m参考RSSI) 解析. Spec C S2.

d = 10 ^ ((A - rssi) / (10 * n)),  clamp 到 [d_min, d_max].
A 来源: 信标 tx_power → (调用方传入的场景默认) → DEFAULT_A.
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
```

- [ ] **Step 4: 跑确认通过**

Run: `docker cp tests/test_rssi_distance.py netflex-app:/app/tests/ && docker exec netflex-app python -m pytest tests/test_rssi_distance.py -v`
Expected: 6 passed

- [ ] **Step 5: Commit**

```bash
git add app/positioning/engine/rssi_distance.py tests/test_rssi_distance.py
git commit -m "feat: RSSI→距离换算 + A 三级解析 (Spec C S2)"
```

---

### Task 1.3: 线性闭式 WLS

**Files:**
- Create: `app/positioning/engine/wls.py`
- Test: `tests/test_wls.py`

- [ ] **Step 1: 写失败测试** (含合成真值恢复 + 共线降级)

Create `tests/test_wls.py`:
```python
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
```

- [ ] **Step 2: 跑确认失败**

Run: `docker cp tests/test_wls.py netflex-app:/app/tests/ && docker exec netflex-app python -m pytest tests/test_wls.py -v`
Expected: FAIL — module 不存在

- [ ] **Step 3: 实现 wls.py**

Create `app/positioning/engine/wls.py`:
```python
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
    xr, yr, dr, wr = anchors[-1]
    A, b, w_rows = [], [], []
    for (xi, yi, di, wi) in anchors[:-1]:
        A.append([2.0 * (xr - xi), 2.0 * (yr - yi)])
        b.append(di * di - dr * dr - xi * xi - yi * yi + xr * xr + yr * yr)
        w_rows.append(min(wi, wr))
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
```

- [ ] **Step 4: 跑确认通过**

Run: `docker cp tests/test_wls.py netflex-app:/app/tests/ && docker exec netflex-app python -m pytest tests/test_wls.py -v`
Expected: 4 passed

- [ ] **Step 5: Commit**

```bash
git add app/positioning/engine/wls.py tests/test_wls.py
git commit -m "feat: 线性闭式 WLS 三角定位 (Spec C S3)"
```

---

### Task 1.4: 恒速 CV Kalman

**Files:**
- Create: `app/positioning/engine/kalman.py`
- Test: `tests/test_kalman.py`

- [ ] **Step 1: 写失败测试**

Create `tests/test_kalman.py`:
```python
"""恒速 CV Kalman 滤波 — Spec C S4."""
from datetime import datetime, timezone, timedelta
from app.positioning.engine.kalman import CVKalman, KalmanState


def _ts(sec):
    return datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=sec)


def test_init_state_sets_position_zero_velocity():
    kf = CVKalman(q=0.5, r=2.0)
    st = kf.init_state(5.0, 7.0, _ts(0))
    assert abs(st.s[0] - 5.0) < 1e-9 and abs(st.s[1] - 7.0) < 1e-9
    assert abs(st.s[2]) < 1e-9 and abs(st.s[3]) < 1e-9


def test_step_pulls_toward_measurement():
    kf = CVKalman(q=0.5, r=2.0)
    st = kf.init_state(0.0, 0.0, _ts(0))
    x, y = kf.step(st, 10.0, 0.0, _ts(1))
    # 一步后向观测靠拢但不完全到 (有惯性/不确定性)
    assert 0.0 < x <= 10.0
    assert abs(y) < 1.0


def test_smoothing_reduces_noise_variance():
    # 真值固定 (5,5), 加噪声观测 → 滤波后接近真值
    import random
    rng = random.Random(1)
    kf = CVKalman(q=0.1, r=4.0)
    st = kf.init_state(5.0, 5.0, _ts(0))
    last = None
    for i in range(1, 30):
        zx = 5.0 + rng.gauss(0, 2.0)
        zy = 5.0 + rng.gauss(0, 2.0)
        last = kf.step(st, zx, zy, _ts(i))
    assert abs(last[0] - 5.0) < 1.5 and abs(last[1] - 5.0) < 1.5


def test_nonpositive_dt_does_not_crash():
    kf = CVKalman(q=0.5, r=2.0)
    st = kf.init_state(0.0, 0.0, _ts(5))
    x, y = kf.step(st, 1.0, 1.0, _ts(5))  # dt=0
    assert x == x and y == y  # not NaN
```

- [ ] **Step 2: 跑确认失败**

Run: `docker cp tests/test_kalman.py netflex-app:/app/tests/ && docker exec netflex-app python -m pytest tests/test_kalman.py -v`
Expected: FAIL — module 不存在

- [ ] **Step 3: 实现 kalman.py**

Create `app/positioning/engine/kalman.py`:
```python
"""恒速 (constant-velocity) Kalman 滤波. 状态 [x, y, vx, vy]. Spec C S4."""
import numpy as np


class KalmanState:
    __slots__ = ('s', 'P', 'last_ts')

    def __init__(self, s, P, last_ts):
        self.s = s          # np.array shape (4,)
        self.P = P          # np.array shape (4,4)
        self.last_ts = last_ts  # datetime


class CVKalman:
    def __init__(self, q=0.5, r=2.0):
        self.q = float(q)
        self.r = float(r)

    def init_state(self, x, y, ts):
        s = np.array([x, y, 0.0, 0.0], dtype=float)
        P = np.diag([10.0, 10.0, 10.0, 10.0])
        return KalmanState(s, P, ts)

    def step(self, state, x_meas, y_meas, ts):
        """predict(dt) + update(观测). 原地更新 state, 返回平滑后 (x, y)."""
        dt = (ts - state.last_ts).total_seconds() if state.last_ts is not None else 0.1
        if dt <= 0:
            dt = 0.1
        F = np.array([[1, 0, dt, 0],
                      [0, 1, 0, dt],
                      [0, 0, 1, 0],
                      [0, 0, 0, 1]], dtype=float)
        q = self.q
        Q = q * np.array([[dt**4/4, 0, dt**3/2, 0],
                          [0, dt**4/4, 0, dt**3/2],
                          [dt**3/2, 0, dt**2, 0],
                          [0, dt**3/2, 0, dt**2]], dtype=float)
        s_pred = F @ state.s
        P_pred = F @ state.P @ F.T + Q
        H = np.array([[1, 0, 0, 0], [0, 1, 0, 0]], dtype=float)
        R = self.r * np.eye(2)
        z = np.array([x_meas, y_meas], dtype=float)
        S = H @ P_pred @ H.T + R
        K = P_pred @ H.T @ np.linalg.inv(S)
        s_new = s_pred + K @ (z - H @ s_pred)
        P_new = (np.eye(4) - K @ H) @ P_pred
        state.s = s_new
        state.P = P_new
        state.last_ts = ts
        return float(s_new[0]), float(s_new[1])
```

- [ ] **Step 4: 跑确认通过**

Run: `docker cp tests/test_kalman.py netflex-app:/app/tests/ && docker exec netflex-app python -m pytest tests/test_kalman.py -v`
Expected: 4 passed

- [ ] **Step 5: Commit**

```bash
git add app/positioning/engine/kalman.py tests/test_kalman.py
git commit -m "feat: 恒速 CV Kalman 滤波 (Spec C S4)"
```

---

## Sprint 2 — 状态接口 + 配置 + 组装

### Task 2.1: FilterStateStore 接口 + InMemory 实现

**Files:**
- Create: `app/positioning/engine/state_store.py`
- Test: `tests/test_filter_state_store.py`

- [ ] **Step 1: 写失败测试**

Create `tests/test_filter_state_store.py`:
```python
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
```

- [ ] **Step 2: 跑确认失败**

Run: `docker cp tests/test_filter_state_store.py netflex-app:/app/tests/ && docker exec netflex-app python -m pytest tests/test_filter_state_store.py -v`
Expected: FAIL — module 不存在

- [ ] **Step 3: 实现 state_store.py**

Create `app/positioning/engine/state_store.py`:
```python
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
```

注:`get_rssi_history` 返回**含当前帧之前**的历史;Hampel 用它做判定,判定后再 `push_rssi`。

- [ ] **Step 4: 跑确认通过**

Run: `docker cp tests/test_filter_state_store.py netflex-app:/app/tests/ && docker exec netflex-app python -m pytest tests/test_filter_state_store.py -v`
Expected: 4 passed

- [ ] **Step 5: Commit**

```bash
git add app/positioning/engine/state_store.py tests/test_filter_state_store.py
git commit -m "feat: FilterStateStore 接口 + InMemory 实现 + TTL 失效 (Spec C S5)"
```

---

### Task 2.2: LocationRule kpi/beacon_default 参数补键

**Files:**
- Modify: `app/positioning/engine/rules/defaults.py`
- Test: `tests/test_fusion_defaults.py`

把 Kalman/Hampel/TTL 参数加进 `KPI_PARAMS_DEFAULTS`,A 默认值已在 `BEACON_DEFAULTS` 的 `default_tx_power_dbm`。新增一个读参助手 `fusion_params(rules_cache)` 集中取参 + 兜底默认。

- [ ] **Step 1: 写失败测试**

Create `tests/test_fusion_defaults.py`:
```python
"""融合参数集中读取 + 默认兜底 — Spec C S6."""
from app.positioning.engine.rules.defaults import KPI_PARAMS_DEFAULTS, FUSION_PARAM_DEFAULTS, fusion_params


def test_kpi_defaults_has_fusion_keys():
    for k in ('kalman_q', 'kalman_r', 'hampel_window', 'hampel_k', 'state_ttl_sec'):
        assert k in KPI_PARAMS_DEFAULTS


class _FakeRules:
    def __init__(self, kpi):
        self._kpi = kpi
    def kpi(self):
        return self._kpi


def test_fusion_params_uses_kpi_when_present():
    fp = fusion_params(_FakeRules({'kalman_q': 0.9, 'hampel_k': 2.0}))
    assert fp['kalman_q'] == 0.9 and fp['hampel_k'] == 2.0
    # 缺的键回退默认
    assert fp['kalman_r'] == FUSION_PARAM_DEFAULTS['kalman_r']


def test_fusion_params_all_defaults_when_empty():
    fp = fusion_params(_FakeRules({}))
    assert fp == FUSION_PARAM_DEFAULTS
```

- [ ] **Step 2: 跑确认失败**

Run: `docker cp tests/test_fusion_defaults.py netflex-app:/app/tests/ && docker exec netflex-app python -m pytest tests/test_fusion_defaults.py -v`
Expected: FAIL — `FUSION_PARAM_DEFAULTS` / `fusion_params` 不存在

- [ ] **Step 3: 改 defaults.py**

在 `app/positioning/engine/rules/defaults.py` 的 `KPI_PARAMS_DEFAULTS` 字典里追加 5 个键 (放在 `max_recommendations_per_floor` 后、闭合 `}` 前):
```python
    # Spec C 融合算法参数
    'kalman_q': 0.5,
    'kalman_r': 2.0,
    'hampel_window': 5,
    'hampel_k': 3.0,
    'state_ttl_sec': 30,
```

在文件**末尾**追加:
```python
# Spec C 融合参数兜底默认 (kpi scope 缺键时用)
FUSION_PARAM_DEFAULTS = {
    'kalman_q': 0.5,
    'kalman_r': 2.0,
    'hampel_window': 5,
    'hampel_k': 3.0,
    'state_ttl_sec': 30,
}


def fusion_params(rules_cache):
    """从 kpi scope 读融合参数, 缺键回退 FUSION_PARAM_DEFAULTS."""
    kpi = rules_cache.kpi() or {}
    return {k: kpi.get(k, v) for k, v in FUSION_PARAM_DEFAULTS.items()}
```

- [ ] **Step 4: 跑确认通过**

Run: `docker cp tests/test_fusion_defaults.py netflex-app:/app/tests/ && docker exec netflex-app python -m pytest tests/test_fusion_defaults.py -v`
Expected: 3 passed

- [ ] **Step 5: Commit**

```bash
git add app/positioning/engine/rules/defaults.py tests/test_fusion_defaults.py
git commit -m "feat: 融合参数进 LocationRule kpi scope + 集中读取 (Spec C S6)"
```

---

### Task 2.3: fingerprint_knn stub 槽位

**Files:**
- Create: `app/positioning/engine/strategies/fingerprint_knn.py`
- Test: `tests/test_fingerprint_stub.py`

- [ ] **Step 1: 写失败测试**

Create `tests/test_fingerprint_stub.py`:
```python
"""fingerprint_knn 本轮只留槽位: is_available 恒 False, locate 恒 None — Spec C §9."""
from datetime import datetime, timezone
from app.positioning.engine.strategies.fingerprint_knn import FingerprintKnnV1
from app.positioning.engine.observation import PositionObservation, BeaconObservation


def test_is_available_always_false():
    obs = PositionObservation(device_id=1, device_code='T', ts=datetime.now(timezone.utc),
                              beacons=[BeaconObservation(major=1, minor=1, rssi=-60)])
    assert FingerprintKnnV1().is_available(obs) is False


def test_locate_returns_none():
    obs = PositionObservation(device_id=1, device_code='T', ts=datetime.now(timezone.utc), beacons=[])
    assert FingerprintKnnV1().locate(obs) is None
```

- [ ] **Step 2: 跑确认失败**

Run: `docker cp tests/test_fingerprint_stub.py netflex-app:/app/tests/ && docker exec netflex-app python -m pytest tests/test_fingerprint_stub.py -v`
Expected: FAIL — module 不存在

- [ ] **Step 3: 实现 stub**

Create `app/positioning/engine/strategies/fingerprint_knn.py`:
```python
"""指纹库 KNN 定位 — Spec C 留口槽位 (本轮不实现).

未来接口契约 (现场勘测热力图就绪后填):
  is_available(obs) -> bool : 该楼层指纹库密度足够覆盖时 True
  locate(obs) -> Optional[DevicePosition] : KNN 匹配, 无解返 None

本轮恒 False / None, 路由直接跳过, 落 trilateration_v2.
"""


class FingerprintKnnV1:
    SOURCE = 'engine_v2_fingerprint_knn'

    def is_available(self, obs):
        return False

    def locate(self, obs):
        return None
```

- [ ] **Step 4: 跑确认通过**

Run: `docker cp tests/test_fingerprint_stub.py netflex-app:/app/tests/ && docker exec netflex-app python -m pytest tests/test_fingerprint_stub.py -v`
Expected: 2 passed

- [ ] **Step 5: Commit**

```bash
git add app/positioning/engine/strategies/fingerprint_knn.py tests/test_fingerprint_stub.py
git commit -m "feat: fingerprint_knn stub 槽位 (Spec C §9 留口)"
```

---

### Task 2.4: trilateration_v2 组装 Strategy

**Files:**
- Create: `app/positioning/engine/strategies/trilateration_v2.py`
- Test: `tests/test_trilateration_v2.py`

组装:解析信标 → Hampel → n bootstrap (最强信标坐标作 get_n 种子) → RSSI→距离 → WLS → 楼层加权投票 → Kalman → DevicePosition。任一子环节失败 (解析<3 / WLS None) → 返回 None (路由降级)。

**关键 API**:
- 解析: `Device.query.filter_by(major=b.major, minor=b.minor).filter(Device.deleted_at.is_(None)).first()`,坐标 `indoor_pos_x/indoor_pos_y`,`floor_id`,`area_id`,`tx_power`。
- n: `LocationEstimator(get_rules_cache()).get_n(seed_x, seed_y, seed_floor)` → `.n_value`。
- A 默认: `get_rules_cache().beacon_defaults()` 暂不按 product_type 精配,直接用 `DEFAULT_A`(信标自身 tx_power 优先,已覆盖大多数);场景默认留 resolve_a 的 default_a 参数。
- 参数: `fusion_params(get_rules_cache())`。
- 状态: `get_filter_store()`。

- [ ] **Step 1: 写失败测试** (DB 信标 + 合成 RSSI 端到端单 Strategy)

Create `tests/test_trilateration_v2.py`:
```python
"""trilateration_v2 组装: 多信标 RSSI → 室内 (x,y) — Spec C 核心."""
import math
from datetime import datetime, timezone
from app.extensions import db as _db
from app.models import Project, Device


def _mk_beacon(proj_id, major, minor, x, y, floor_id, area_id, tx=-59):
    return Device(name=f'__tri_b_{major}_{minor}__', device_type='信标', project_id=proj_id,
                  major=major, minor=minor, indoor_pos_x=x, indoor_pos_y=y,
                  floor_id=floor_id, area_id=area_id, tx_power=tx)


import pytest


@pytest.fixture()
def tri_world(app):
    with app.app_context():
        proj = Project(name='__tri_proj__', code='__tri_proj__'); _db.session.add(proj); _db.session.flush()
        bs = [
            _mk_beacon(proj.id, 200, 1, 0.0, 0.0, 24, 10),
            _mk_beacon(proj.id, 200, 2, 10.0, 0.0, 24, 10),
            _mk_beacon(proj.id, 200, 3, 10.0, 10.0, 24, 10),
            _mk_beacon(proj.id, 200, 4, 0.0, 10.0, 24, 10),
        ]
        _db.session.add_all(bs); _db.session.commit()
        ids = [b.id for b in bs]
        yield {'project_id': proj.id, 'beacon_ids': ids, 'floor_id': 24, 'area_id': 10}
        Device.query.filter(Device.id.in_(ids)).delete(synchronize_session=False)
        Project.query.filter_by(id=proj.id).delete()
        _db.session.commit()


def _rssi(a, n, d):
    return a - 10 * n * math.log10(max(d, 0.1))


def test_trilateration_recovers_indoor_point(app, tri_world):
    from app.positioning.engine.observation import PositionObservation, BeaconObservation
    from app.positioning.engine.strategies.trilateration_v2 import TrilaterationV2
    bxy = [(0, 0, 200, 1), (10, 0, 200, 2), (10, 10, 200, 3), (0, 10, 200, 4)]
    true_x, true_y, n = 3.0, 4.0, 2.5
    with app.app_context():
        beacons = [BeaconObservation(major=maj, minor=mino,
                                     rssi=round(_rssi(-59, n, math.hypot(bx - true_x, by - true_y))))
                   for (bx, by, maj, mino) in bxy]
        obs = PositionObservation(device_id=88888, device_code='T', ts=datetime.now(timezone.utc),
                                  beacons=beacons)
        pos = TrilaterationV2().locate(obs)
        assert pos is not None
        assert pos.mode == 'indoor'
        assert pos.indoor.floor_id == 24 and pos.indoor.area_id == 10
        # 含 round 量化误差, 容差放宽
        assert abs(pos.indoor.x - true_x) < 2.0 and abs(pos.indoor.y - true_y) < 2.0
        assert pos.source.startswith('engine_v2')


def test_fewer_than_three_resolved_returns_none(app, tri_world):
    from app.positioning.engine.observation import PositionObservation, BeaconObservation
    from app.positioning.engine.strategies.trilateration_v2 import TrilaterationV2
    with app.app_context():
        # 2 个能解析 + 1 个不存在 → 解析成功<3 → None
        obs = PositionObservation(device_id=88888, device_code='T', ts=datetime.now(timezone.utc),
            beacons=[BeaconObservation(major=200, minor=1, rssi=-60),
                     BeaconObservation(major=200, minor=2, rssi=-65),
                     BeaconObservation(major=999, minor=999, rssi=-70)])
        assert TrilaterationV2().locate(obs) is None
```

- [ ] **Step 2: 跑确认失败**

Run: `docker cp tests/test_trilateration_v2.py netflex-app:/app/tests/ && docker exec netflex-app python -m pytest tests/test_trilateration_v2.py -v`
Expected: FAIL — module 不存在

- [ ] **Step 3: 实现 trilateration_v2.py**

Create `app/positioning/engine/strategies/trilateration_v2.py`:
```python
"""多信标 RSSI 融合定位. Spec C 核心: Hampel→RSSI距离→WLS→楼层投票→Kalman.

返回 Optional[DevicePosition]: None 表示子降级 (解析<3 / WLS 不可解), 由路由落 nearest_beacon.
"""
import logging
from collections import defaultdict

from app.models.device import Device
from app.positioning.engine.observation import PositionObservation
from app.positioning.engine.result import DevicePosition, IndoorPosition
from app.positioning.engine.filters.hampel import hampel_filter
from app.positioning.engine.rssi_distance import rssi_to_distance, resolve_a, DEFAULT_A
from app.positioning.engine.wls import solve_wls
from app.positioning.engine.kalman import CVKalman
from app.positioning.engine.state_store import get_filter_store
from app.positioning.engine.rules.rules_cache import get_rules_cache
from app.positioning.engine.rules.location_estimator import LocationEstimator
from app.positioning.engine.rules.defaults import fusion_params

logger = logging.getLogger(__name__)


class TrilaterationV2:
    SOURCE = 'engine_v2_trilateration'

    def locate(self, obs: PositionObservation):
        rules = get_rules_cache()
        params = fusion_params(rules)
        store = get_filter_store()

        # 1) 解析信标 → (Device, rssi)
        resolved = []
        for b in obs.beacons:
            if b.major is None or b.minor is None or b.rssi is None:
                continue
            dev = (Device.query.filter_by(major=b.major, minor=b.minor)
                   .filter(Device.deleted_at.is_(None)).first())
            if dev is None or dev.indoor_pos_x is None or dev.indoor_pos_y is None or dev.floor_id is None:
                continue
            resolved.append((dev, float(b.rssi)))
        if len(resolved) < 3:
            return None

        # 2) Hampel 离群过滤 (按 device×beacon 历史)
        filtered = []
        for dev, rssi in resolved:
            key = f'{dev.major}:{dev.minor}'
            hist = store.get_rssi_history(obs.device_id, key)
            val, _is_out = hampel_filter(hist, rssi, k=params['hampel_k'])
            store.push_rssi(obs.device_id, key, rssi, maxlen=int(params['hampel_window']))
            filtered.append((dev, val))

        # 3) n bootstrap: 最强信标坐标作 get_n 种子 (n 是 zone 级, 种子落对 zone 即可)
        strongest = max(filtered, key=lambda t: t[1])
        sdev = strongest[0]
        n_est = LocationEstimator(rules).get_n(sdev.indoor_pos_x, sdev.indoor_pos_y, sdev.floor_id)
        n_value = n_est.n_value

        # 4) RSSI → 距离 + 权重
        anchors = []
        for dev, rssi in filtered:
            a = resolve_a(dev.tx_power, default_a=DEFAULT_A)
            d = rssi_to_distance(rssi, a=a, n_value=n_value)
            w = 1.0 / (d * d + 1e-6)
            anchors.append((dev.indoor_pos_x, dev.indoor_pos_y, d, w))

        # 5) WLS
        res = solve_wls(anchors)
        if res is None:
            return None
        x, y, rms = res

        # 6) 楼层加权投票 (RSSI 线性化权重)
        votes = defaultdict(float)
        floor_area = {}
        for dev, rssi in filtered:
            votes[dev.floor_id] += (rssi + 100.0)  # 线性化保正
            floor_area[dev.floor_id] = dev.area_id
        floor_id = max(votes, key=votes.get)
        area_id = floor_area[floor_id]

        # 7) Kalman 平滑 (按 device_id 状态)
        kf = CVKalman(q=params['kalman_q'], r=params['kalman_r'])
        st = store.get_kalman(obs.device_id, now=obs.ts, ttl_sec=int(params['state_ttl_sec']))
        if st is None:
            st = kf.init_state(x, y, obs.ts)
            store.set_kalman(obs.device_id, st)
            sx, sy = x, y
        else:
            sx, sy = kf.step(st, x, y, obs.ts)
            store.set_kalman(obs.device_id, st)

        # 8) 输出 (最近信标 = 最强信标 sdev, 步骤 3 已取)
        accuracy = max(rms, 2.0)
        return DevicePosition(
            device_id=obs.device_id, ts=obs.ts, mode='indoor', source=self.SOURCE,
            accuracy_m=accuracy, is_stale=False,
            indoor=IndoorPosition(area_id=area_id, floor_id=floor_id, x=sx, y=sy,
                                  nearest_beacon_id=sdev.id),
            algo_metadata={
                'beacon_count': len(filtered),
                'n_value': round(n_value, 3), 'n_source': n_est.source,
                'wls_residual_rms': round(rms, 3),
                'raw_x': round(x, 3), 'raw_y': round(y, 3),
            })
```

- [ ] **Step 4: 跑确认通过**

Run: `docker cp tests/test_trilateration_v2.py netflex-app:/app/tests/ && docker exec netflex-app python -m pytest tests/test_trilateration_v2.py -v`
Expected: 2 passed

- [ ] **Step 5: Commit**

```bash
git add app/positioning/engine/strategies/trilateration_v2.py tests/test_trilateration_v2.py
git commit -m "feat: trilateration_v2 融合定位组装 (Spec C 核心)"
```

---

## Sprint 3 — 路由 + 端到端 + 验证 + 部署

### Task 3.1: PositioningEngine.locate 路由阶梯改造

**Files:**
- Modify: `app/positioning/engine/pipeline.py`
- Test: `tests/test_fusion_router.py`

- [ ] **Step 1: 写失败测试** (验证降级阶梯)

Create `tests/test_fusion_router.py`:
```python
"""路由阶梯: fingerprint→trilateration→nearest→gps→static, None 正确回退 — Spec C §3."""
from datetime import datetime, timezone
from unittest.mock import patch, MagicMock
from app.positioning.engine.pipeline import PositioningEngine
from app.positioning.engine.observation import PositionObservation, BeaconObservation


def _multi_obs():
    return PositionObservation(device_id=1, device_code='T', ts=datetime.now(timezone.utc),
        beacons=[BeaconObservation(major=200, minor=i, rssi=-60) for i in (1, 2, 3)])


def test_trilateration_used_when_returns_position():
    eng = PositioningEngine()
    sentinel = MagicMock(name='tri_pos')
    with patch.object(eng.trilateration, 'locate', return_value=sentinel) as tri, \
         patch.object(eng.nearest_beacon, 'locate') as nb:
        out = eng.locate(_multi_obs(), MagicMock(positioning_capability='multi_beacon_rssi'))
        assert out is sentinel
        tri.assert_called_once()
        nb.assert_not_called()


def test_falls_back_to_nearest_when_trilateration_none():
    eng = PositioningEngine()
    nb_pos = MagicMock(name='nb_pos')
    with patch.object(eng.trilateration, 'locate', return_value=None) as tri, \
         patch.object(eng.nearest_beacon, 'locate', return_value=nb_pos) as nb:
        out = eng.locate(_multi_obs(), MagicMock(positioning_capability='multi_beacon_rssi'))
        assert out is nb_pos
        tri.assert_called_once()
        nb.assert_called_once()


def test_fingerprint_skipped_when_unavailable():
    eng = PositioningEngine()
    with patch.object(eng.fingerprint, 'is_available', return_value=False) as fa, \
         patch.object(eng.trilateration, 'locate', return_value=MagicMock()):
        eng.locate(_multi_obs(), MagicMock(positioning_capability='multi_beacon_rssi'))
        fa.assert_called_once()
```

- [ ] **Step 2: 跑确认失败**

Run: `docker cp tests/test_fusion_router.py netflex-app:/app/tests/ && docker exec netflex-app python -m pytest tests/test_fusion_router.py -v`
Expected: FAIL — `PositioningEngine` 无 `trilateration` / `fingerprint` 属性

- [ ] **Step 3: 改 pipeline.py**

在 `app/positioning/engine/pipeline.py` 顶部 import 区加:
```python
from app.positioning.engine.strategies.trilateration_v2 import TrilaterationV2
from app.positioning.engine.strategies.fingerprint_knn import FingerprintKnnV1
```

`PositioningEngine.__init__` 加两个策略:
```python
    def __init__(self):
        self.fingerprint = FingerprintKnnV1()
        self.trilateration = TrilaterationV2()
        self.nearest_beacon = NearestBeaconV1()
        self.gps_passthrough = GpsPassthrough()
        self.static = StaticFromDeviceMaster()
```

把 `locate` 整体替换为路由阶梯:
```python
    def locate(self, obs: PositionObservation, device: Device) -> DevicePosition:
        # 路径 1: 指纹库 (本轮 stub, is_available 恒 False)
        if self.fingerprint.is_available(obs):
            fp = self.fingerprint.locate(obs)
            if fp is not None:
                return fp
        # 路径 2: 多信标 WLS 融合
        if obs.has_multi_beacon_with_rssi():
            tri = self.trilateration.locate(obs)
            if tri is not None:
                return tri
            logger.info('trilateration_v2 降级 nearest_beacon (device_id=%s)', obs.device_id)
        # 路径 3: 单/多信标取最强
        if obs.has_any_beacon():
            return self.nearest_beacon.locate(obs)
        # 路径 4: GPS
        if obs.has_gps():
            return self.gps_passthrough.locate(obs)
        # 路径 5: static
        if device.positioning_capability == 'static':
            return self.static.locate(device)
        return DevicePosition(
            device_id=obs.device_id, ts=obs.ts, mode='unknown', source='unknown', is_stale=True,
            algo_metadata={'reason': 'no_observation_data', 'capability': device.positioning_capability})
```

- [ ] **Step 4: 跑确认通过**

Run: `docker cp tests/test_fusion_router.py netflex-app:/app/tests/ && docker exec netflex-app python -m pytest tests/test_fusion_router.py -v`
Expected: 3 passed

- [ ] **Step 5: Commit**

```bash
git add app/positioning/engine/pipeline.py tests/test_fusion_router.py
git commit -m "feat: locate 路由阶梯 fingerprint→trilateration→nearest→gps→static (Spec C §3)"
```

---

### Task 3.2: 端到端精度 + 对抗用例

**Files:**
- Test: `tests/test_fusion_e2e.py`

通过 `pipeline.process(obs)` 全链路 (含持久化),从 `device_position_current` 读回验证。需真实 Device (terminal) + 信标在 DB。

- [ ] **Step 1: 写测试** (端到端精度 < 2.5m + 对抗: 离群/共线/跳变平滑/TTL)

Create `tests/test_fusion_e2e.py`:
```python
"""Spec C 端到端: 合成真值 → pipeline.process → device_position_current. 含对抗用例.

诚实标注: 证明内部一致性 (流水线正确组合), 非现实精度. n/Q/R 现实调参待现场实采.
"""
import math
import pytest
from datetime import datetime, timezone, timedelta
from app.extensions import db as _db
from app.models import Project, Device
from app.models.position import DevicePositionCurrent


def _rssi(a, n, d):
    return round(a - 10 * n * math.log10(max(d, 0.1)))


@pytest.fixture()
def e2e_world(app):
    with app.app_context():
        proj = Project(name='__e2e_tri__', code='__e2e_tri__'); _db.session.add(proj); _db.session.flush()
        terminal = Device(name='__e2e_term__', device_type='对讲机', status='online',
                          project_id=proj.id, sn='__E2E_TRI_SN__',
                          positioning_capability='multi_beacon_rssi')
        bs = [Device(name=f'__e2e_b{i}__', device_type='信标', project_id=proj.id,
                     major=210, minor=i, indoor_pos_x=x, indoor_pos_y=y,
                     floor_id=24, area_id=10, tx_power=-59)
              for i, (x, y) in enumerate([(0, 0), (10, 0), (10, 10), (0, 10)], start=1)]
        _db.session.add(terminal); _db.session.add_all(bs); _db.session.commit()
        data = {'project_id': proj.id, 'terminal_id': terminal.id,
                'beacon_ids': [b.id for b in bs], 'bxy': [(0, 0, 1), (10, 0, 2), (10, 10, 3), (0, 10, 4)]}
        yield data
        DevicePositionCurrent.query.filter_by(device_id=terminal.id).delete()
        Device.query.filter(Device.id.in_([terminal.id] + data['beacon_ids'])).delete(synchronize_session=False)
        Project.query.filter_by(id=proj.id).delete()
        _db.session.commit()


def _obs(term_id, bxy, tx, ty, n=2.5, ts=None, noise_fn=None):
    from app.positioning.engine.observation import PositionObservation, BeaconObservation
    beacons = []
    for (bx, by, minor) in bxy:
        d = math.hypot(bx - tx, by - ty)
        r = _rssi(-59, n, d)
        if noise_fn:
            r = noise_fn(minor, r)
        beacons.append(BeaconObservation(major=210, minor=minor, rssi=r))
    return PositionObservation(device_id=term_id, device_code='__E2E_TRI_SN__',
                               ts=ts or datetime.now(timezone.utc), beacons=beacons)


def test_e2e_accuracy_within_tolerance(app, e2e_world):
    from app.positioning import pipeline
    from app.positioning.engine.state_store import get_filter_store
    tid = e2e_world['terminal_id']; bxy = e2e_world['bxy']
    get_filter_store().drop(tid)
    with app.app_context():
        errs = []
        for k, (tx, ty) in enumerate([(3, 4), (5, 5), (7, 2), (2, 8)]):
            ts = datetime.now(timezone.utc) + timedelta(seconds=k)
            pipeline.process(_obs(tid, bxy, tx, ty, ts=ts))
            cur = DevicePositionCurrent.query.filter_by(device_id=tid).first()
            assert cur is not None and cur.mode == 'indoor' and cur.floor_id == 24
            errs.append(math.hypot(cur.indoor_x - tx, cur.indoor_y - ty))
        assert sum(errs) / len(errs) < 2.5, f'mean err {sum(errs)/len(errs):.2f}m'


def test_e2e_outlier_rejected(app, e2e_world):
    """注入一个离群信标 RSSI, 经几帧后 Hampel 剔除, 结果不被严重带偏."""
    from app.positioning import pipeline
    from app.positioning.engine.state_store import get_filter_store
    tid = e2e_world['terminal_id']; bxy = e2e_world['bxy']
    get_filter_store().drop(tid)
    with app.app_context():
        # 先喂 5 帧正常建立历史
        for k in range(5):
            ts = datetime.now(timezone.utc) + timedelta(seconds=k)
            pipeline.process(_obs(tid, bxy, 5, 5, ts=ts))
        # 第 6 帧 minor=1 信标 RSSI 突跳 (离群)
        ts = datetime.now(timezone.utc) + timedelta(seconds=6)
        pipeline.process(_obs(tid, bxy, 5, 5, ts=ts, noise_fn=lambda m, r: 0 if m == 1 else r))
        cur = DevicePositionCurrent.query.filter_by(device_id=tid).first()
        # Kalman + Hampel → 仍接近 (5,5)
        assert math.hypot(cur.indoor_x - 5, cur.indoor_y - 5) < 3.0


def test_e2e_collinear_falls_back(app, e2e_world):
    """所有信标坐标共线 → WLS None → 路由落 nearest_beacon (仍出 indoor, 信标级)."""
    from app.positioning import pipeline
    from app.positioning.engine.observation import PositionObservation, BeaconObservation
    from app.positioning.engine.state_store import get_filter_store
    tid = e2e_world['terminal_id']
    get_filter_store().drop(tid)
    with app.app_context():
        # 把 4 信标改成共线 (y 全 0)
        for bid, y in zip(e2e_world['beacon_ids'], [0, 0, 0, 0]):
            Device.query.get(bid).indoor_pos_y = 0.0
        _db.session.commit()
        obs = PositionObservation(device_id=tid, device_code='__E2E_TRI_SN__', ts=datetime.now(timezone.utc),
            beacons=[BeaconObservation(major=210, minor=i, rssi=-60 - i) for i in (1, 2, 3, 4)])
        pipeline.process(obs)
        cur = DevicePositionCurrent.query.filter_by(device_id=tid).first()
        # nearest_beacon 出位置 (信标级), 不是 unknown
        assert cur is not None and cur.mode == 'indoor'
```

- [ ] **Step 2: 跑确认 (实现已就绪,应直接通过)**

Run: `docker cp tests/test_fusion_e2e.py netflex-app:/app/tests/ && docker exec netflex-app python -m pytest tests/test_fusion_e2e.py -v`
Expected: 3 passed (若精度 borderline,检查 round 量化误差;容差 2.5m 已含余量)

- [ ] **Step 3: Commit**

```bash
git add tests/test_fusion_e2e.py
git commit -m "test: 融合端到端精度 + 对抗 (离群/共线降级) (Spec C §8)"
```

---

### Task 3.3: CSV 重放 loader (预留真实迹迹验真)

**Files:**
- Create: `app/positioning/engine/replay.py`
- Test: `tests/test_replay_loader.py`

- [ ] **Step 1: 写失败测试**

Create `tests/test_replay_loader.py`:
```python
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
```

- [ ] **Step 2: 跑确认失败**

Run: `docker cp tests/test_replay_loader.py netflex-app:/app/tests/ && docker exec netflex-app python -m pytest tests/test_replay_loader.py -v`
Expected: FAIL — module 不存在

- [ ] **Step 3: 实现 replay.py**

Create `app/positioning/engine/replay.py`:
```python
"""CSV 真实迹迹 → PositionObservation 列表. Spec C §8 预留验真通道.

CSV 列: ts(ISO8601), major, minor, rssi[, true_x, true_y]. 同 ts 的行归为一帧.
现场实采上来后, load_trace 直接喂端到端精度测试 (含 true_x/true_y 时可算误差).
"""
import csv as _csv
import io
from datetime import datetime

from app.positioning.engine.observation import PositionObservation, BeaconObservation


def _parse_ts(s):
    return datetime.fromisoformat(s.replace('Z', '+00:00'))


def load_trace_from_string(text, device_id, device_code='REPLAY'):
    reader = _csv.DictReader(io.StringIO(text))
    frames = {}
    order = []
    for row in reader:
        ts = _parse_ts(row['ts'])
        if ts not in frames:
            frames[ts] = []
            order.append(ts)
        frames[ts].append(BeaconObservation(
            major=int(row['major']), minor=int(row['minor']), rssi=int(row['rssi'])))
    return [PositionObservation(device_id=device_id, device_code=device_code, ts=ts, beacons=frames[ts])
            for ts in order]


def load_trace(csv_path, device_id, device_code='REPLAY'):
    with open(csv_path, 'r', encoding='utf-8') as f:
        return load_trace_from_string(f.read(), device_id, device_code)
```

- [ ] **Step 4: 跑确认通过**

Run: `docker cp tests/test_replay_loader.py netflex-app:/app/tests/ && docker exec netflex-app python -m pytest tests/test_replay_loader.py -v`
Expected: 1 passed

- [ ] **Step 5: Commit**

```bash
git add app/positioning/engine/replay.py tests/test_replay_loader.py
git commit -m "feat: CSV 迹迹重放 loader (Spec C §8 预留验真)"
```

---

### Task 3.4: 回归 + 全量测试 + 部署

**Files:** 无新代码,验证 + 部署。

- [ ] **Step 1: 跑全部 Spec C 测试 + 现有定位回归**

Run:
```bash
cd /root/Netflex_claude/Netflex
for f in test_hampel test_rssi_distance test_wls test_kalman test_filter_state_store \
         test_fusion_defaults test_fingerprint_stub test_trilateration_v2 test_fusion_router \
         test_fusion_e2e test_replay_loader test_fusion_synth_selfcheck \
         test_nearest_beacon_major_minor fusion_synth; do
  docker cp tests/$f.py netflex-app:/app/tests/ 2>/dev/null
done
docker exec netflex-app python -m pytest tests/test_hampel.py tests/test_rssi_distance.py tests/test_wls.py tests/test_kalman.py tests/test_filter_state_store.py tests/test_fusion_defaults.py tests/test_fingerprint_stub.py tests/test_trilateration_v2.py tests/test_fusion_router.py tests/test_fusion_e2e.py tests/test_replay_loader.py tests/test_nearest_beacon_major_minor.py -v
```
Expected: 全 passed (Spec C 全部 + nearest_beacon 回归绿)。

- [ ] **Step 2: 跑更广回归 (GPS/static/pipeline 现有测试,不破坏)**

Run:
```bash
docker cp tests/. netflex-app:/app/tests/ 2>/dev/null
docker exec netflex-app python -m pytest tests/ -k "positioning or beacon or pipeline or presence or gps or static" -v 2>&1 | tail -30
```
Expected: 现有定位相关测试不回归 (若有预存失败,记录但不归因本 Sprint)。

- [ ] **Step 3: make deploy 重建 prod baked image (含 numpy + 新代码)**

Run: `cd /root/Netflex_claude/Netflex && make deploy 2>&1 | tail -25`
Expected: app 镜像重建,容器切回 prod baked 模式上线。

- [ ] **Step 4: make smoke + curl 验证**

Run:
```bash
make smoke 2>&1 | tail -15
curl -s -o /dev/null -w "app:%{http_code}\n" http://localhost:5003/
docker exec netflex-app python -c "import numpy, app.positioning.engine.strategies.trilateration_v2 as t; print('OK', t.TrilaterationV2.SOURCE)"
```
Expected: smoke 绿,`app:200`,`OK engine_v2_trilateration`。

- [ ] **Step 5: Commit (若 deploy 产生 lock/构建产物变更)**

```bash
git add -A && git commit -m "chore: Spec C 融合定位部署 prod (make deploy + smoke 验证)" || echo "nothing to commit"
```

---

## Self-Review 检查 (作者已核对)

**Spec 覆盖**: S1 Hampel(T1.1) · S2 RSSI→距离(T1.2) · S3 WLS(T1.3) · S4 Kalman(T1.4) · 楼层投票(T2.4) · S5 状态接口+TTL(T2.1) · S6 配置参数(T2.2) · 分层降级路由+fingerprint槽位(T2.3+T3.1) · 合成真值(T0.2) · 对抗(T3.2) · CSV重放(T3.3) · numpy(T0.1) · 回归+部署(T3.4)。全覆盖。

**类型一致性**: `DevicePosition`/`IndoorPosition` 字段名核对真实定义;`indoor_pos_x/y`(DB) vs `x/y`(契约) 别名已在协议区标注;`get_n(x,y,floor_id)→NEstimate.n_value`;`fusion_params`/`get_filter_store`/`solve_wls`/`hampel_filter`/`CVKalman.step` 签名跨 task 一致;`store.get_kalman(device_id, now, ttl_sec)` 三参一致 (T2.1 定义 = T2.4 调用)。

**已知执行注意**: 端到端精度含 `round()` RSSI 量化误差,容差 2.5m 已留余量;若 borderline,降低量化 (去 round 或加合理 noise σ 重测)。`DevicePositionCurrent` 列名 `indoor_x/indoor_y` (非 `indoor_pos_x`),端到端读回用前者。

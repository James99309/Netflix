# Spec C — 位置服务中台融合定位算法 (Part J 核心) 设计

> 状态: 设计已与用户逐段确认 (2026-06-03), 待用户 review 后转 writing-plans。
> 前置: Spec A (位置服务中台基础) 已上线; Spec B 定位切片 (PNR2100 北向接入) 已合 master。
> 本 spec 范围: **核心融合数学 + 分层降级路由 (fingerprint 槽位) + 状态存取接口 (Redis 槽位)**。

---

## §0 目标与边界

**一句话**: 把现有 Engine 里 `multi_beacon_with_rssi` 这条路径, 从"降级到 nearest_beacon"升级成真正的 5 段融合流水线 (Hampel → RSSI→距离 → 线性闭式 WLS → 楼层投票 → 恒速 CV Kalman), 落成新 Strategy `trilateration_v2`, 挂在逐级优雅降级的路由阶梯上。

**关键约束**: 当前**无真实终端 / 无真实 RSSI / 无标定数据**。验证只能合成。因此:
- 算法实现追求**内部一致性可证** (合成真值 → 流水线 → 恢复位置在容差内), 而非现实精度。
- n / Q / R 等参数的**现实调参**留到现场实采数据上来之后 (本 spec 给出合理合成默认值)。
- 测试框架**预留 CSV 真实迹迹重放** (`replay.py`), 实采数据上来后同一套测试直接验真。

**本轮明确不做** (架构已留口, 见 §9):
- `fingerprint_knn` 实现 (等现场勘测热力图; 本轮只留 stub 槽位)
- Celery 配置变更触发历史回算
- Redis 跨 worker pub-sub (当前单进程 1 worker × 16 gthread, 共享进程内存, 不需要)
- alpha-beta 等其它滤波变体

---

## §1 现状接缝 (改造锚点)

`app/positioning/engine/pipeline.py` 的 `PositioningEngine.locate()` 当前:

```python
def locate(self, obs, device):
    if obs.has_multi_beacon_with_rssi():
        logger.info('multi_beacon_with_rssi observed but trilateration_v2 not yet (device_id=%s)', obs.device_id)
        return self.nearest_beacon.locate(obs)   # ← 本 spec 替换这里
    if obs.has_any_beacon():
        return self.nearest_beacon.locate(obs)
    ...
```

`obs.has_multi_beacon_with_rssi()` 已定义为 `len(beacons) >= 3 and all(b.rssi is not None)` —— **恰好就是 trilateration 的准入门**。

**已就绪的依赖** (Spec A):
- `LocationEstimator(rules_cache).get_n(x, y, floor_id) -> NEstimate(n_value, source, confidence, metadata)` —— 三级降级路径损耗指数。
- `BeaconObservation(beacon_code, rssi, major, minor)` / `PositionObservation(device_id, device_code, ts, beacons, gps, ...)`。
- `DevicePosition(device_id, ts, mode, source, is_stale, accuracy_m, outdoor, indoor, algo_metadata, project_id)` + `IndoorPosition(area_id, floor_id, x, y, nearest_beacon_id, distance_to_beacon_m)`。
- 信标解析: `Device.query.filter_by(major=, minor=).filter(Device.deleted_at.is_(None))`, 信标坐标在 `Device.indoor_pos_x / indoor_pos_y / area_id / floor_id`, 出厂功率在 `Device.tx_power`。
- LocationRule 7 类 scope (含 `beacon_default / kpi / global`), `RulesCache` 内存缓存。

**列名三层别名 (实现必须写准)**:
| 层 | x 字段 | y 字段 |
|---|---|---|
| DB `devices` 信标坐标 | `indoor_pos_x` | `indoor_pos_y` |
| `IndoorPosition` 输出契约 | `x` | `y` |
| `to_db_row()` / `device_position_current` 列 | `indoor_x` | `indoor_y` |

---

## §2 融合流水线 (5 段)

输入: `PositionObservation` (beacons 带 rssi, ≥3 个)。输出: `DevicePosition` (mode='indoor')。

```
观测 beacons[] (major/minor/rssi)
 │
 ├─[解析]  每个 beacon major/minor → Device (信标坐标 indoor_pos_x/y, floor_id, tx_power)
 │         解析不到的 beacon 丢弃; 解析成功数 < 3 → 返回 None (路由降级 nearest_beacon)
 │
 ├─[S1 Hampel]  对每个 (device_id, beacon_key) 维护近 window 个 RSSI 历史,
 │              中位数 ± k·MAD 外的新值判为离群 → 用中位数替代本帧 RSSI (保留该信标参与 WLS, 不减信标数)
 │
 ├─[n bootstrap]  取本帧解析成功且 RSSI 最强的 beacon, 用其 (indoor_pos_x, indoor_pos_y, floor_id)
 │                作种子调 get_n() 一次 → n_value (zone 级字段, 种子落对 zone 即可, 无需迭代)
 │
 ├─[S2 RSSI→距离]  对每个 beacon:  A = beacon.tx_power ?? rule.beacon_default.rssi_ref_default ?? -59
 │                 d_i = 10 ^ ((A - rssi_i) / (10 * n_value))    (clamp 到 [0.5, 50] m)
 │                 权重 w_i = 1 / (d_i^2 + eps)   (近信标权重高)
 │
 ├─[S3 线性闭式 WLS]  ≥3 个 (x_i, y_i, d_i, w_i) → 选参考锚点差分消二次项 → 解加权法方程 → (x, y)
 │                    法矩阵奇异 (信标共线) → 返回 None (路由降级)
 │                    残差 RMS → 计 confidence
 │
 ├─[楼层判定]  解析成功的 beacons 按 RSSI 加权投票各自的 floor_id, 得票最高楼层胜
 │            area_id 取该楼层信标的 area_id (同楼层信标 area_id 一致)
 │
 ├─[S4 恒速 CV Kalman]  按 device_id 取/建状态 [x, y, vx, vy];
 │                      predict(dt) → update(观测 x,y, R) → 平滑后 (x, y)
 │                      状态距上次 > TTL → 先重置再当首帧
 │
 └─[S5 输出]  DevicePosition(mode='indoor', indoor=IndoorPosition(area_id, floor_id, x, y,
              nearest_beacon_id=最强信标id, distance_to_beacon_m=最强信标距离),
              accuracy_m=由残差估, source='engine_v2_trilateration',
              algo_metadata={n_value, n_source, beacon_count, wls_residual_rms, confidence, kalman_dt, ...})
```

---

## §3 分层降级路由

`PositioningEngine.locate()` 改成显式阶梯。**每层失败自动落下一层, 永不抛异常给上层**:

```python
def locate(self, obs, device):
    # 路径 1: 指纹库 (本轮 stub, is_available 恒 False → 跳过)
    if self.fingerprint.is_available(obs):
        pos = self.fingerprint.locate(obs)
        if pos is not None:
            return pos
    # 路径 2: 多信标 WLS 融合 (本轮核心)
    if obs.has_multi_beacon_with_rssi():
        pos = self.trilateration.locate(obs)   # 内部子降级时返回 None
        if pos is not None:
            return pos
        # WLS 不可解 (解析<3 / 共线 / 全离群) → 落 nearest_beacon
    # 路径 3: 单/多信标取最强
    if obs.has_any_beacon():
        return self.nearest_beacon.locate(obs)
    # 路径 4: GPS
    if obs.has_gps():
        return self.gps_passthrough.locate(obs)
    # 路径 5: static
    if device.positioning_capability == 'static':
        return self.static.locate(device)
    return DevicePosition(device_id=obs.device_id, ts=obs.ts, mode='unknown',
                          source='unknown', is_stale=True,
                          algo_metadata={'reason': 'no_observation_data'})
```

**关键约定**: `trilateration.locate()` 返回 `Optional[DevicePosition]` —— `None` 表示"我搞不定, 请降级"。其它现有 Strategy 仍返回非 None。`fingerprint.is_available()` 本轮恒 False。

---

## §4 组件与文件 (单一职责, 可独立测试)

| 文件 | 职责 | 依赖 | 纯度 |
|---|---|---|---|
| `engine/filters/hampel.py` | `hampel_filter(history: list[float], new: float, k: float) -> tuple[float, bool]` 返回 (采用值, 是否离群) | 无 | 纯函数 |
| `engine/rssi_distance.py` | `rssi_to_distance(rssi, tx_power, n_value, *, default_a, clamp) -> float`; `resolve_a(device, rule_default) -> float` | 无 (入参注入) | 纯函数 |
| `engine/kalman.py` | `class CVKalman` (predict(dt)/update(z,R)); `class KalmanState` (x,y,vx,vy,P,last_ts) | numpy | 纯类 |
| `engine/state_store.py` | `FilterStateStore` 抽象 + `InMemoryFilterStateStore` | 无 | 进程内 dict |
| `engine/strategies/trilateration_v2.py` | `class TrilaterationV2`: 解析→Hampel→n→距离→WLS→楼层→Kalman→DevicePosition; 子降级返回 None | 上面所有 + Device + get_n | DB 读信标 |
| `engine/strategies/fingerprint_knn.py` | `class FingerprintKnnV1`: `is_available(obs)->False`, `locate(obs)->None`; 文档化未来接口 | 无 | stub |
| `engine/wls.py` (可并入 trilateration_v2) | `solve_wls(anchors: list[(x,y,d,w)]) -> Optional[tuple[x,y,residual_rms]]`; 奇异返回 None | numpy | 纯函数 |

`StrategyRouter` 不另起文件 —— 阶梯直接写在 `PositioningEngine.locate`, 一目了然。

---

## §5 状态管理 (单进程内, Redis 槽位)

```python
class FilterStateStore(ABC):
    def get_kalman(self, device_id: int) -> Optional[KalmanState]: ...
    def set_kalman(self, device_id: int, state: KalmanState) -> None: ...
    def get_rssi_history(self, device_id: int, beacon_key: str) -> list[float]: ...
    def push_rssi(self, device_id: int, beacon_key: str, rssi: float, maxlen: int) -> None: ...
    def drop(self, device_id: int) -> None: ...

class InMemoryFilterStateStore(FilterStateStore):
    # 进程内 dict; 16 gthread 共享同一实例 (单进程内存一致)
    # 将来 RedisFilterStateStore 是 drop-in 替换
```

- `beacon_key` = `f"{major}:{minor}"` (或 beacon_code)。
- **失效重置**: `get_kalman` 时若 `now - state.last_ts > kpi.state_ttl_sec` (默认 30s) → 返回 None (调用方当首帧重新初始化), 并 `drop` 旧 RSSI 历史。理由: 人离开/新会话, 避免陈旧速度向量乱预测。
- 模块级单例 `_filter_store = InMemoryFilterStateStore()`, `trilateration_v2` 引用之 (与 `_engine` 同模式)。

---

## §6 配置参数 (全落 LocationRule, 零新表)

| 参数键 | scope | 默认 | 用途 |
|---|---|---|---|
| `rssi_ref_default` | `beacon_default` | -59 (dBm) | A 缺省回退 (tx_power 为空时) |
| `kalman_q` | `kpi` | 0.5 | 过程噪声 (米尺度) |
| `kalman_r` | `kpi` | 2.0 | 观测噪声 (米尺度) |
| `hampel_window` | `kpi` | 5 | Hampel 历史窗口 |
| `hampel_k` | `kpi` | 3.0 | Hampel MAD 阈值倍数 |
| `state_ttl_sec` | `kpi` | 30 | 状态失效秒数 |
| `min_beacons_for_trilateration` | `global` | 3 | 已存在 ✅ |

- 取参经 `RulesCache` (启动 load, PUT 失效), 与 `get_n` 同源。
- 缺键时用上表默认 (代码内 `DEFAULTS` 常量, 与 `rules/defaults.py` 同风格)。
- n_value 来自 `get_n()`, 不在此表。

---

## §7 算法细节

### §7.1 Hampel 离群过滤
```
median = median(history)
mad = median(|history_i - median|)
threshold = k * 1.4826 * mad        # 1.4826 = MAD→标准差换算常数
若 |new - median| > threshold  →  离群: 采用 median (不污染历史), is_outlier=True
否则                            →  采用 new, push 进历史
```
历史不足 (< 3) 时不判离群, 直接采用 new。

### §7.2 RSSI → 距离
```
A = tx_power if tx_power is not None else rule.beacon_default.rssi_ref_default (默认 -59)
d = 10 ^ ((A - rssi) / (10 * n_value))
d = clamp(d, 0.5, 50.0)             # 防 RSSI 异常导致距离爆炸/为 0
w = 1 / (d^2 + 1e-6)                # 加权: 近信标更可信
```

### §7.3 线性闭式 WLS
n 个信标 (x_i, y_i), 测距 d_i, 权重 w_i。圆方程 `(x-x_i)^2 + (y-y_i)^2 = d_i^2`。
选最后一个信标 (或权重最大者) 作参考 r, 两两相减消去 x²+y²:
```
对 i = 1..n-1:
  A_i = [ 2(x_r - x_i),  2(y_r - y_i) ]
  b_i = d_i^2 - d_r^2 - x_i^2 - y_i^2 + x_r^2 + y_r^2
解加权法方程:  (Aᵀ W A) p = Aᵀ W b,  p = [x, y]
  W = diag(min(w_i, w_r))          # 每行权重取两端较小者
若 det(Aᵀ W A) ≈ 0 (共线) → 返回 None
残差 RMS = sqrt(mean((√((x-x_i)²+(y-y_i)²) - d_i)²))
```
numpy `np.linalg.solve` (奇异捕 `LinAlgError` → None)。

### §7.4 楼层加权投票
```
votes = defaultdict(float)
对每个解析成功的 beacon:
  w_floor = rssi_linear(beacon.rssi)        # 例 (rssi + 100), 保证正
  votes[beacon.floor_id] += w_floor
floor_id = argmax(votes)
area_id  = 该 floor_id 任一信标的 area_id
```

### §7.5 恒速 CV Kalman
状态 `s = [x, y, vx, vy]ᵀ`, 协方差 P (4×4)。
```
predict(dt):
  F = [[1,0,dt,0],[0,1,0,dt],[0,0,1,0],[0,0,0,1]]
  Q = q * [[dt⁴/4,0,dt³/2,0],[0,dt⁴/4,0,dt³/2],[dt³/2,0,dt²,0],[0,dt³/2,0,dt²]]
  s = F s;  P = F P Fᵀ + Q
update(z=[x_meas,y_meas]):
  H = [[1,0,0,0],[0,1,0,0]];  R = r * I₂
  K = P Hᵀ (H P Hᵀ + R)⁻¹
  s = s + K (z - H s);  P = (I - K H) P
```
首帧 (无状态/已失效): `s = [x_meas, y_meas, 0, 0]`, P = 大初值 (例 diag([10,10,10,10]))。
`dt` = 本帧 ts - state.last_ts (秒); dt ≤ 0 时取一个小正数 (例 0.1) 防退化。

### §7.6 置信度
```
conf = clamp( base
              * residual_factor(wls_residual_rms)    # 残差大 → 低; 例 1/(1+rms)
              * n_conf_factor(n_estimate.confidence)  # n 来源差 → 低
              * beacon_factor(beacon_count),          # 信标多 → 高, 封顶
              0.0, 1.0 )
accuracy_m ≈ max(wls_residual_rms, 信标级下限 2.0)
```
写入 `algo_metadata` 供前端/调试; 不新增 DB 列 (复用 accuracy_m + algo_metadata)。

---

## §8 验证 (合成真值 + 可重放真实迹迹)

目录 `tests/positioning/fusion/`:

1. **合成真值生成器 `synth.py`** (测试工具, 非被测代码):
   - `make_beacons(layout) -> list[fake Device]` (已知 x/y/floor/tx_power)
   - `simulate_rssi(true_xy, beacon, n, noise_std) -> rssi` (前向模型 `A - 10n·log₁₀(d) + N(0,σ)`)
   - `make_observation(true_xy, beacons, n, noise) -> PositionObservation`
2. **端到端精度测试 `test_trilateration_accuracy.py`**:
   - 固定随机种子 (确定性); 多个真值点 → 断言**平均/95 分位误差 < 容差** (合成噪声 σ 下, 例 mean < 2.5m)。
3. **对抗用例 `test_degradation.py`**:
   - 注入离群 RSSI → Hampel 剔除, 结果不被带偏。
   - 共线信标 → WLS 返回 None → 路由落 nearest_beacon。
   - 仅 2 个有效信标 → `has_multi_beacon_with_rssi` False / 解析<3 → nearest_beacon。
   - 阶跃跳变轨迹 → Kalman 平滑收敛 (误差包络收窄)。
   - 状态 TTL 失效 → 重置当首帧。
4. **CSV 重放装载器 `replay.py`** (预留):
   - `load_trace(csv_path) -> list[PositionObservation]`, 列 `ts, major, minor, rssi` (可选 `true_x,true_y` 作真值)。
   - **本轮只实现 loader + 1 个用最小合成 CSV 的冒烟测试**; 现场实采上来后, 同样 `load_trace` 直接喂 `test_trilateration_accuracy` 验真。
5. **单元测试**: Hampel / rssi_to_distance / solve_wls / CVKalman / 楼层投票 各自独立单测 (手造输入输出断言)。
6. **路由测试 `test_router_ladder.py`**: mock 各 Strategy, 验证降级阶梯命中顺序与 None 回退。

**测试诚实标注** (写在测试模块 docstring): 证明**内部一致性** (WLS 正确反演前向模型 / Kalman 平滑 / Hampel 剔离群 / 路由正确降级), **非现实精度**; n/Q/R 现实调参待现场实采。

测试执行: app 侧测试 `tests/` 未挂载进容器 → `docker cp tests/positioning/fusion netflex-app:/app/tests/positioning/` 后 `docker exec netflex-app python -m pytest tests/positioning/fusion -v`。

**numpy 依赖 (已确认加)**: 当前 app 镜像/requirements.txt **均无 numpy**, WLS/Kalman 用 numpy 实现。
- **首个 task**: `requirements.txt` 加 `numpy` (固定版本, 例 `numpy==2.x`), 提交。
- **dev 迭代**: dev 模式运行容器用的是镜像内已装包, 仅改 requirements 不生效 → 先 `docker exec netflex-app pip install numpy` 让 dev 容器当场可用; 实现/测试期都靠这个。
- **deploy**: Sprint 末 `make deploy` 重建 app 镜像时 numpy 进 baked image, prod 永久可用。

---

## §9 未来扩展 (本 spec 留口, 不实现)

| 项 | 留口方式 | 触发条件 |
|---|---|---|
| `fingerprint_knn` 实现 | `FingerprintKnnV1` stub 已在路由路径 1; 实现时填 `is_available`/`locate` + 指纹库表 | 现场勘测热力图就绪 |
| Redis 跨 worker | `FilterStateStore` 接口 → 加 `RedisFilterStateStore` drop-in | 扩多 worker (>~1000 终端) |
| Celery 配置回算 | 配置 PUT 已 invalidate cache; 加 Celery task 重算历史 | 标定后需回算历史精度 |
| 按 device_id 一致性路由 | (Redis 替代方案) | 同上扩容场景 |

---

## §10 验收标准

- [ ] `multi_beacon_with_rssi` (≥3 信标) 观测走 `trilateration_v2`, 不再降级 nearest_beacon (除非子降级)。
- [ ] 合成真值端到端: 平均误差 < 2.5m (固定种子, 合成噪声 σ 默认值下)。
- [ ] 全部对抗用例通过 (离群剔除 / 共线降级 / <3 降级 / 跳变平滑 / TTL 重置)。
- [ ] 路由阶梯按 fingerprint→trilateration→nearest→gps→static 顺序, None 正确回退。
- [ ] 所有参数经 LocationRule (kpi/beacon_default/global), 缺键回退代码默认。
- [ ] `FilterStateStore` 接口存在且 `InMemory` 实现; Kalman 状态进程内一致 (16 线程)。
- [ ] CSV `replay.load_trace` 可装载 + 冒烟测试绿。
- [ ] 现有路径 (GPS/单信标/static) 行为不变 (回归测试绿)。
- [ ] dev 模式迭代, 末尾 `make deploy` + `make smoke`, prod baked image 上线验证。

---

## §11 词汇表 (增量)

| 术语 | 含义 |
|---|---|
| **A / rssi_ref** | 1 米参考 RSSI (TxPower/Measured Power), `devices.tx_power` → rule → -59 三级 |
| **n / n_value** | 路径损耗指数, `LocationEstimator.get_n()` 三级降级给出 |
| **WLS** | 加权最小二乘三角定位 (线性闭式, 参考锚点差分) |
| **CV Kalman** | 恒速运动模型卡尔曼滤波, 状态 [x,y,vx,vy] |
| **Hampel** | 中位数±k·MAD 离群检测 |
| **FilterStateStore** | Kalman 状态 + RSSI 历史的存取接口 (InMemory 实现, Redis 槽位) |
| **分层降级路由** | fingerprint→trilateration→nearest→gps→static 阶梯, 每层失败落下层 |
| **合成真值** | 前向模型造 RSSI + 已知真值位置, 验证流水线恢复精度 (内部一致性) |

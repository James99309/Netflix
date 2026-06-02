# 定位中台对外契约 (Positioning Middleware CONTRACT)

> Spec A 基础设施层的外部契约。任何接入方 (新数据源 Adapter / 新算法 Strategy / 配置消费者) 必须遵守本文件描述的边界。本文件描述 **实际代码现状**，与 `app/positioning/` 下的实现 1:1 对应。

---

## 1. 总体数据流

```
外部 payload
   │
   ▼ Adapter.to_observation(payload)         (app/positioning/adapters/)
PositionObservation                          (app/positioning/engine/observation.py)
   │
   ▼ pipeline.process(obs)                    (app/positioning/engine/pipeline.py)
   │   ├─ FrameLog(obs)                        观测起点 (observability.py)
   │   ├─ Device.query.get(device_id)          device 不存在则 warning + return
   │   ├─ PositioningEngine.locate(obs, dev)   Strategy 路由
   │   ├─ current_repo.upsert(pos)             写 device_position_current
   │   ├─ ts_repo.insert(pos)                  写 device_position_ts (时序)
   │   └─ frame.finish(pos)                    收尾日志: latency / strategy / mode
   ▼
DevicePosition                               (app/positioning/engine/result.py)
```

核心 (Engine + Storage + Result) 对数据源无感知；新增数据源只触碰 Adapter 层 (架构原则 Q1：数据源解耦)。

---

## 2. 输入契约 — `PositionObservation`

定义于 `app/positioning/engine/observation.py`。这是 **Adapter 的唯一输出 / Engine 的唯一输入**。

| 字段 | 类型 | 说明 |
|------|------|------|
| `device_id` | `int` | 平台 Device 主键 (Adapter 必须解析出来) |
| `device_code` | `str` | 设备业务编码 |
| `ts` | `datetime` | 观测时间戳 |
| `beacons` | `list[BeaconObservation]` | 观测到的信标列表，可空 |
| `gps` | `Optional[GpsObservation]` | GPS 读数，默认 `None` |
| `battery` | `Optional[int]` | 电量 |
| `meta` | `Optional[ObservationMeta]` | 来源元数据 (见下) |
| `raw` | `Optional[dict]` | 原始 payload (排障留存) |

`BeaconObservation`: `beacon_code: str`, `rssi: Optional[int]` (dBm；`None` 表示单点信标不带强度)。
`GpsObservation`: `lng: float`, `lat: float`, `accuracy_m: Optional[float]`。
`ObservationMeta`: `source_adapter: str` (如 `'talkie_p1'`), `source_endpoint: str`, `source_message_id: str`, `received_at: datetime`。

### 2.1 三个 has_* 谓词 (Engine 路由依据)

```python
has_any_beacon()            -> len(beacons) > 0
has_multi_beacon_with_rssi()-> len(beacons) >= 3 and 所有 rssi 非 None   # 预留三角定位 (Spec C)
has_gps()                   -> gps is not None
```

Engine 路由优先级 (`PositioningEngine.locate`)：
1. `has_multi_beacon_with_rssi()` → 暂仍走 nearest_beacon (记 INFO，trilateration_v2 留 Spec C)
2. `has_any_beacon()` → `NearestBeaconV1`
3. `has_gps()` → `GpsPassthrough`
4. `device.positioning_capability == 'static'` → `StaticFromDeviceMaster`
5. 否则 → `mode='unknown', source='unknown', is_stale=True`

---

## 3. 输出契约 — `DevicePosition`

定义于 `app/positioning/engine/result.py`。Engine / Storage / Broadcaster / API 共用，**与前端 `services/positions/types.js` 1:1**。

| 字段 | 类型 | 说明 |
|------|------|------|
| `device_id` | `int` | |
| `ts` | `datetime` | |
| `mode` | `str` | `outdoor` / `indoor` / `static` / `unknown` |
| `source` | `str` | 产出该结果的 Strategy 的 `SOURCE` (见 §5) |
| `is_stale` | `bool` | 默认 `False`；无观测数据时 `True` |
| `accuracy_m` | `Optional[float]` | |
| `outdoor` | `Optional[OutdoorPosition]` | `lng, lat` |
| `indoor` | `Optional[IndoorPosition]` | `area_id, floor_id, x, y, nearest_beacon_id?, distance_to_beacon_m?` |
| `algo_metadata` | `Optional[dict]` | 算法附加信息 (如 `reason`) |
| `project_id` | `Optional[int]` | Storage 层 JOIN devices 后回填 (pipeline 里 `pos.project_id = device.project_id`) |

### 3.1 `to_db_row()` 映射 (current + ts 两表共用)

```
device_id, project_id, ts, mode, source, accuracy_m, algo_metadata   # 始终写
outdoor 存在 → lng, lat
indoor  存在 → area_id, floor_id, indoor_x, indoor_y, nearest_beacon_id
```

- `current_repo.upsert`: PostgreSQL `ON CONFLICT (device_id) DO UPDATE`，额外写 `last_update_at=now()`, `is_stale=False`。失败 rollback + warning，不抛。
- `ts_repo.insert`: 追加一行到时序表。失败 rollback + warning，不抛。

> 持久化层对异常做了吞掉 (warning) 处理，保证单帧失败不影响后续帧。

---

## 4. 如何新增一个 Adapter (Spec B P2 终端接入用)

核心代码 **零改动**，只需：

1. 在 `app/positioning/adapters/` 下新建模块，子类化 `BaseAdapter` (`adapters/base.py`)：
   ```python
   class TerminalP2(BaseAdapter):
       SOURCE_ADAPTER = 'terminal_p2'
       SOURCE_ENDPOINT = '/api/terminal-reports'

       def to_observation(self, payload: dict) -> 'PositionObservation | None':
           # 解析 payload → 构造 PositionObservation
           # device_id 必须解析到平台主键；无法定位的 payload 返回 None
           ...
   ```
2. 在接收该数据源的入口 (路由 / 消费者) 处调用 `adapter.to_observation(payload)`，得到 `obs` 后调用 `app.positioning.engine.pipeline.process(obs)`。
3. `to_observation` 返回 `None` 表示该 payload 不产位置 (调用方应跳过，不要传 `None` 给 `process`)。
4. `meta.source_adapter` 会原样出现在 FrameLog (`adapter=...`) 与排障日志里，务必填准。

参考实现：`app/positioning/adapters/talkie_p1.py` (`SOURCE_ADAPTER='talkie_p1'`, `SOURCE_ENDPOINT='/api/talkie-reports'`)。

---

## 5. 如何新增一个 Strategy (Spec C 算法升级用)

1. 在 `app/positioning/engine/strategies/` 下子类化 `BaseStrategy` (`strategies/base.py`)：
   ```python
   class TrilaterationV2(BaseStrategy):
       SOURCE = 'engine_v2_trilateration'

       def locate(self, obs: PositionObservation) -> DevicePosition:
           ...
   ```
   `SOURCE` 字符串会写进 `DevicePosition.source`，也即 FrameLog 的 `strategy=...`。
2. 在 `PositioningEngine.__init__` 实例化，并在 `PositioningEngine.locate` 的路由分支里挂上 (通常按 `obs.has_*()` 谓词分流)。
3. 已注册 Strategy 及其 `SOURCE`：
   - `NearestBeaconV1` → `engine_v1_nearest_beacon` (有信标)
   - `GpsPassthrough` → `gps_passthrough` (有 GPS)
   - `StaticFromDeviceMaster` → `static` (capability=static)
4. Strategy 只读 `obs` (+ static 读 `device`)，产出 `DevicePosition`；**不要在 Strategy 里做持久化**，持久化由 pipeline 统一协调。

---

## 6. LocationRule 配置中心 — 7 类 scope + 缓存失效约定

配置存于 `location_rules` 表，按 `scope` 分 7 类 (默认值见 `engine/rules/defaults.py`)：

| scope | key | parameters | singleton? |
|-------|-----|-----------|------------|
| `global` | `singleton` | 全局参数 (path_loss_n / 阈值 / 置信度…) | 是 |
| `scene` | 场景 key (`office` 等) | `{name, n, description}` | 否 (默认 5 条) |
| `wall` | 材质 key (`brick` 等) | `{name, extra_db, color}` | 否 (默认 5 条) |
| `beacon_default` | product_type_id | 信标默认参数 | 否 (默认 1 条) |
| `coverage` | `singleton` | 覆盖判定阈值 (list) | 是 |
| `kpi` | `singleton` | 业务 KPI | 是 |
| `floor_mapping` | floor_id | `{scene_key, override_n, notes}` | 否 |

> 活跃基线 = 14 行 (global 1 + scene 5 + wall 5 + beacon_default 1 + coverage 1 + kpi 1)。`floor_mapping` 默认 0 行，按需配置。

### 6.1 RulesCache 失效约定 (强制)

- `RulesCache` (`engine/rules/rules_cache.py`) 是 **单 worker 内存缓存**，启动/首访时 `load()`，`invalidate()` 仅清 `_loaded_at`，下次访问惰性重载。跨 worker 共享留 Spec C (Redis)。
- **任何对 `location_rules` 的写都必须使 RulesCache 失效。** 经 `app/positioning/storage/rules_repo.py` 的写 (`put_all` / `create_one` / `update_one` / `delete_one` / `restore_defaults`) 都已在提交后调用 `_invalidate()`，调用方无需手动处理。
- **绕过 rules_repo 直接写库 (如 psql / 裸 SQL) 不会失效缓存**，必须显式 `get_rules_cache().invalidate()`，否则读到陈旧值。
- `singleton` 行不可删 (`delete_one` 对 `key=='singleton'` 抛 `ValueError`)。
- 列表型 scope 的全量替换是软删 (旧 active 置 `is_active=False`) + 新插入，保留历史行。

---

## 7. 三级降级 LocationEstimator (n 值评估)

`engine/rules/location_estimator.py` 的 `LocationEstimator(rules_cache).get_n(x, y, floor_id)` 按 **calibrated → zone → floor_scene → default** 顺序降级，返回 `NEstimate(n_value, source, confidence, metadata)`：

| 级别 | source | 触发条件 | confidence (默认) |
|------|--------|----------|-------------------|
| 1 标定 | `calibrated` | 半径内标定样本 ≥ min_samples 且拟合 R² ≥ min_r_squared | 0.85 |
| 2 区域 | `zone` | 点落在某 `FloorZone` 多边形内 (override_n 或 scene n) | 0.65 |
| 3 楼层场景 | `floor_scene` | 该 floor_id 有 `floor_mapping` 且 scene_key 命中 scene | 0.45 |
| 4 兜底 | `default` | 以上都未命中 → `global.default_path_loss_n` (2.5) | 0.30 |

- 标定走 `LocationCalibration` 表 + 对数距离模型反算 n (简化版，全功能留 Spec C)。
- 区域走 `FloorZone` + ray-casting 点在多边形判定。
- 楼层场景走 RulesCache 的 `floor_mappings()` + `scenes()`。
- 各级阈值/置信度均来自 `global` scope，可在配置中心调整 (调整后经 rules_repo 自动失效缓存)。

> 验证示例：配 `floor_mapping {key:'999', scene_key:'office'}` 后 `get_n(5,5,floor_id=999)` → `source='floor_scene', n_value=3.0` (office 场景 n)。

---

## 8. 可观测性 — FrameLog

`app/positioning/observability.py` 的 `FrameLog` 在 `pipeline.process` 开头构造、结尾 `finish(pos)`，输出单行 INFO：

```
positioning frame: id=<uuid> adapter=<source_adapter> device=<device_id> strategy=<pos.source> mode=<pos.mode> latency_ms=<float>
```

用于按 adapter/strategy 统计帧率与延迟。`device` 不存在时 (early return) 不产 finish 行。

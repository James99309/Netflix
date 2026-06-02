# 位置服务中台 Spec A: 底盘 + 配置中心 + 简易引擎

**spec id**: 2026-05-29-location-service-platform-spec-a-foundation
**作者**: brainstorming 2026-05-29 (Opus 4.7)
**Master memory**: [project_location_service_platform_v2](../../../memory/project_location_service_platform_v2.md)
**关联文档**:
- [BLE 定位技术底层说明.md](../../BLE定位技术底层说明.md) (Part F/G/H 算法本体)
- [定位规则模块方案.md](../../定位规则模块方案.md) (LocationRule 7 类配置 + 三级降级)
- [设备地图模块方案.md](../../设备地图模块方案.md)

**替代关系**: 替代 `2026-05-29-location-engine-stage2-backend-design.md` (范围窄, 算法只 nearest_beacon)

---

## §0 决策摘要 (用户已签字)

### scope 拆分 (Q1)
本次评估涉及"驱动→网关→平台→数据库→中台→前端"完整数据流, 拆 **3 个 spec 串行**:
- **Spec A (本 spec)** ★ — 底盘 + 配置中心 + 简易引擎. 工时 ~2-2.5 周
- Spec B — 终端接入模块对接 + P2 数据吸收. 工时 ~1-1.5 周, 依赖 A
- Spec C — 融合算法升级 (Part J 完整流水线). 工时 ~2-3 周, 依赖 A+B

### Spec A 范围 (Q2)
- ✅ LocationRule 后端 (7 类配置 + 全量 API + 三级降级 LocationEstimator)
- ❌ 不做 LocationRules.vue 前端配置 UI (拆独立 ticket)
- 理由: LocationEstimator 三级降级是 Spec C Part J Stage 2 (RSSI→距离换算) 强依赖

### 数据底盘 (Q3)
**建 5 表**: device_position_current / device_positions_ts / location_rules / location_calibrations / floor_zones (空表 OK). BeaconRecommendation 推 Sprint 3+.

### 中台架构原则 (沿用 2026-05-29 spec Q1/Q2/Q3)
- **Q1 数据源解耦** — Adapter 层 + meta.source_* 标签
- **Q2 能力声明 + Strategy 自适应** — devices.positioning_capability + 运行时数据现状路由
- **Q3 跟 DDP 平级不串联** — ingest 并行分流, cross-facade 读允许, 不互为前置依赖

---

## §1 目标与原则

### 1.1 目标

本 spec 落地的能力:
1. **P1 (PNR2000) 真实可用** — 信道机上报蓝牙信标 → 设备位置区域/楼层级精度可查
2. **配置参数全集中** — LocationRule 7 类作为定位算法的唯一参数源, 后续 Spec C 算法升级无需改算法代码
3. **三级降级算法落地** — LocationEstimator 完整实现 (运行时空表降级到 Level 3+兜底; Sprint 3+ 校准数据采集后 Level 1/2 自动激活)
4. **中台外壳完整** — Adapter / Engine / Storage / Broadcaster / API 五层 + 配置中心 6 层
5. **前端契约不变** — `frontend/src/services/positions/types.js` + `http.js` 6 endpoint + SSE 完全沿用

### 1.2 原则

- **YAGNI**: nearest_beacon 阶段不引入 Part J 完整流水线 (Hampel/WLS/Kalman 留 Spec C)
- **中台化**: 5 表 + 6 层物理隔离, 未来真要拆独立服务时直接搬子包
- **故障隔离**: 跟 DDP 互不为前置依赖, 配置变更不影响位置写入
- **零边缘改动**: P1 边缘协议 0 改, talkie_reports POST 现有行为完全保留
- **三层降级**: 即便 LocationCalibration/FloorZone 空表也能跑 (Level 3 + 兜底)

### 1.3 不在范围

- **Spec B 内容**: 终端接入 `/api/terminal/pnr2100/*` endpoint / TerminalP2Adapter / sn↔device_code 映射
- **Spec C 内容**: Part J 流水线 (Hampel/WLS/Kalman/指纹库) / 配置变更触发重算 Celery / Redis pub-sub
- **前端 LocationRules.vue 7 Tab 配置 UI** (独立 ticket)
- **MapManagement 数据采集 UI**: 校准录入 (CalibrationDialog) / Zone 编辑 / BeaconRecommendation (Sprint 3+)
- **BeaconRecommendation 表 + 推荐流程** (跟定位运行无关, Sprint 3+ 在设备地图模块)

---

## §2 定位中台架构原则 (沿用 2026-05-29 spec)

### 2.1 Q1: 数据源解耦 (Adapter 层 + meta 标签)

每个数据源一个 Adapter 类, 输出统一 `PositionObservation` 中间表达:

```python
@dataclass
class PositionObservation:
    device_id: int
    device_code: str
    ts: datetime
    beacons: list                              # list[BeaconObservation]
    gps: Optional[GpsObservation] = None
    battery: Optional[int] = None
    meta: ObservationMeta                      # 强制贴源标签
    raw: Optional[dict] = None
```

| Adapter | 接什么 | 输出特征 | 本 spec |
|---|---|---|---|
| `TalkieP1Adapter` | `POST /api/talkie-reports` (信道机/PNR2000) | beacons=[1 个 无 rssi], gps=可选 | ✅ 实现 |
| `TerminalP2Adapter` (Spec B) | `POST /api/terminal/pnr2100/report/surround` + `/report/gps` | beacons=[N 个 + rssi], gps=完整 | 留 Spec B |

### 2.2 Q2: 能力声明 + Strategy 自适应

#### 数据层: `devices.positioning_capability` 字段 (本 spec 新增)

| 取值 | 含义 | 示例 |
|---|---|---|
| `single_beacon` | 仅支持单蓝牙信标 | PNR2000 (device_type='对讲机') |
| `multi_beacon_rssi` | 多信标 + RSSI (无 GPS) | 部分 PNR2100 |
| `gps` | 仅 GPS (无信标) | 户外巡更设备 |
| `fusion` | 多源融合 (多信标 + RSSI + GPS) | 高规终端 |
| `static` | 静态固定位置 (信标本身) | device_type='信标' / '天线' |
| `NULL` | 未声明 → unknown 处理 | 老设备未配对 |

#### 算法层: Strategy 路由按实际 obs 数据 (本 spec Strategy 路由)

```python
class PositioningEngine:
    def locate(obs, device) -> DevicePosition:
        if obs.has_multi_beacon_with_rssi():
            # Spec C 将路由到 trilateration_v2 (WLS), 本 spec 降级到 nearest_beacon
            return self.nearest_beacon.locate(obs)
        if obs.has_any_beacon():
            return self.nearest_beacon.locate(obs)
        if obs.has_gps():
            return self.gps_passthrough.locate(obs)
        if device.positioning_capability == 'static':
            return self.static.locate(device)
        return Unknown(reason='no_observation_data')
```

### 2.3 Q3: 跟 DDP 中台平级不串联

边缘网关已分流 8+ ingest endpoint (memory `project_device_data_platform`):

```
POST /api/talkie-reports          ← P1 信道机 → 本 spec 中台 ★
POST /api/alarms/batch            ← 告警 → DDP
POST /api/recordings              ← 录音 → 录音表
POST /api/devices/by-code/<code>  ← 设备主数据 → DDP
POST /api/edge-rejected-attempts  ← 拒接 → 拒接表
... (8+ endpoints)
```

**关系**: 物理对称, ingest 并行分流, cross-facade 读允许, 不互为前置依赖.

- 本 spec 读 DDP 主数据: `devices.positioning_capability` / `devices.indoor_pos_x/y` / `areas.name`
- DDP 也可反向读本 spec: `device_position_current` (告警中台想知道告警设备位置时)

---

## §3 数据模型 (5 表 + 1 列)

### 3.1 `device_position_current` (1 row/device, UPSERT 快照)

```sql
CREATE TABLE device_position_current (
  device_id          INTEGER PRIMARY KEY REFERENCES devices(id) ON DELETE CASCADE,
  project_id         INTEGER,
  ts                 TIMESTAMPTZ NOT NULL,
  mode               VARCHAR(16) NOT NULL,            -- outdoor/indoor/static/unknown
  source             VARCHAR(64) NOT NULL,            -- engine_v1_nearest_beacon / gps_passthrough / static / unknown
  accuracy_m         REAL,
  -- outdoor
  lng                DOUBLE PRECISION,
  lat                DOUBLE PRECISION,
  -- indoor
  area_id            INTEGER REFERENCES areas(id) ON DELETE SET NULL,
  floor_id           INTEGER REFERENCES floors(id) ON DELETE SET NULL,
  indoor_x           REAL,
  indoor_y           REAL,
  nearest_beacon_id  INTEGER REFERENCES devices(id) ON DELETE SET NULL,
  algo_metadata      JSONB,                            -- 留 P2 RSSI 数组等
  -- broadcaster 维护
  last_update_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
  is_stale           BOOLEAN NOT NULL DEFAULT false
);

CREATE INDEX ix_dpc_project_area ON device_position_current (project_id, area_id);
CREATE INDEX ix_dpc_project_floor ON device_position_current (project_id, floor_id);
CREATE INDEX ix_dpc_project_mode ON device_position_current (project_id, mode);
```

### 3.2 `device_positions_ts` (Timescale hypertable, 时序追加)

```sql
CREATE TABLE device_positions_ts (
  ts                 TIMESTAMPTZ NOT NULL,
  device_id          INTEGER NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
  project_id         INTEGER,
  mode               VARCHAR(16) NOT NULL,
  source             VARCHAR(64) NOT NULL,
  accuracy_m         REAL,
  lng                DOUBLE PRECISION,
  lat                DOUBLE PRECISION,
  area_id            INTEGER REFERENCES areas(id) ON DELETE SET NULL,
  floor_id           INTEGER REFERENCES floors(id) ON DELETE SET NULL,
  indoor_x           REAL,
  indoor_y           REAL,
  nearest_beacon_id  INTEGER REFERENCES devices(id) ON DELETE SET NULL,
  algo_metadata      JSONB
);

SELECT create_hypertable('device_positions_ts', 'ts', chunk_time_interval => INTERVAL '1 day', if_not_exists => TRUE);
SELECT add_retention_policy('device_positions_ts', INTERVAL '90 days');
CREATE INDEX ix_dpts_device_ts ON device_positions_ts (device_id, ts DESC);
CREATE INDEX ix_dpts_project_ts ON device_positions_ts (project_id, ts DESC);
```

### 3.3 `location_rules` (配置中心, 7 类 scope)

```sql
CREATE TABLE location_rules (
  id           SERIAL PRIMARY KEY,
  scope        VARCHAR(32) NOT NULL,         -- global/scene/wall/beacon_default/coverage/kpi/floor_mapping
  key          VARCHAR(64) NULL,             -- 各 scope 子标识 (单例型 = 'singleton')
  name         VARCHAR(128),
  parameters   JSONB NOT NULL,               -- scope 特定 schema (见 §9)
  is_active    BOOLEAN NOT NULL DEFAULT true,
  updated_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_by   INTEGER REFERENCES users(id) ON DELETE SET NULL
);

CREATE UNIQUE INDEX uq_location_rules_scope_key ON location_rules (scope, key);
CREATE INDEX ix_location_rules_scope ON location_rules (scope);
```

**示例数据**:

| id | scope | key | parameters |
|----|---|---|---|
| 1 | global | singleton | `{default_path_loss_n: 2.5, rssi_min_threshold: -85, ...}` |
| 2 | scene | free_space | `{name: '自由空间', n: 2.0, description: '户外开阔'}` |
| 5 | beacon_default | 121 | `{is_beacon_node: true, default_tx_power_dbm: -59, ...}` |
| 7 | coverage | singleton | `[{cover_count: 0, name: '盲区', ...}, ...]` |
| 8 | kpi | singleton | `{target_coverage_ratio: 0.90, ...}` |
| 9 | floor_mapping | 1 | `{scene_key: 'open_indoor', override_n: null, notes: ''}` |

### 3.4 `location_calibrations` (校准采样, 空表 OK)

```sql
CREATE TABLE location_calibrations (
  id           SERIAL PRIMARY KEY,
  floor_id     INTEGER NOT NULL REFERENCES floors(id) ON DELETE CASCADE,
  x_m          REAL NOT NULL,                -- 楼层图原点米
  y_m          REAL NOT NULL,
  rssi_vector  JSONB NOT NULL,               -- {beacon_id: rssi_dbm}
  sampled_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
  sampled_by   INTEGER REFERENCES users(id) ON DELETE SET NULL,
  status       VARCHAR(16) NOT NULL DEFAULT 'active',   -- active/excluded
  notes        TEXT
);

CREATE INDEX ix_lc_floor_xy ON location_calibrations (floor_id, x_m, y_m);
CREATE INDEX ix_lc_floor_status ON location_calibrations (floor_id, status);
```

> **本 spec 阶段表为空**, 算法 Level 1 (calibrated) 不命中, 直接降级. Sprint 3+ 在 MapManagement 加录入 UI 后启用.

### 3.5 `floor_zones` (楼层多边形分区, 空表 OK)

```sql
CREATE TABLE floor_zones (
  id           SERIAL PRIMARY KEY,
  floor_id     INTEGER NOT NULL REFERENCES floors(id) ON DELETE CASCADE,
  name         VARCHAR(128),
  polygon      JSONB NOT NULL,               -- [[x1,y1],[x2,y2],...] 米坐标
  scene_key    VARCHAR(64) NOT NULL,         -- 引用 location_rules.scope=scene
  override_n   REAL,                         -- 可覆盖 scene 默认 n
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX ix_fz_floor ON floor_zones (floor_id);
```

> **本 spec 阶段表为空**, 算法 Level 2 (zone) 不命中, 直接降级. Sprint 3+ 在 MapManagement 加编辑 UI 后启用.

### 3.6 `devices.positioning_capability` (新增列)

```sql
ALTER TABLE devices ADD COLUMN IF NOT EXISTS positioning_capability VARCHAR(32);
COMMENT ON COLUMN devices.positioning_capability IS
  '定位能力声明 (规格属性). 取值: single_beacon/multi_beacon_rssi/gps/fusion/static/NULL';
```

**数据回填规则** (S0 实际验证后调):
- `device_type='信标'` → `static` (14 行)
- `device_type='天线'` → `static` (13 行)
- `device_type='对讲机'` → `single_beacon` (2 行, PNR2000)
- 其他保持 NULL

---

## §4 Ingest 与 Adapter 层

### 4.1 P1 Ingest 入口 (协议 0 改)

阶段保留: `POST /api/talkie-reports` (信道机驱动现有路径, 不动)

```python
# app/routes/talkie_reports.py POST handler (增量改造)
@bp.route('/api/talkie-reports', methods=['POST'])
@role_required('admin', 'service', 'fire', 'operator', 'edge_gateway')
@log_edge_inbound
def create_talkie_report():
    data = request.get_json(silent=True) or {}
    items = data.get('items') if 'items' in data else [data]

    # 现有路径不动: 写 talkie_reports 表
    for item in items:
        # ... 现有写库逻辑
        ...
    db.session.commit()

    # 新增: 调位置中台 pipeline (try/except 包裹不阻塞 ingest 响应)
    try:
        from app.positioning import pipeline
        from app.positioning.adapters.talkie_p1 import TalkieP1Adapter
        adapter = TalkieP1Adapter()
        for item in items:
            try:
                obs = adapter.to_observation(item)
                if obs is not None:
                    pipeline.process(obs)
            except Exception as e:
                current_app.logger.warning('positioning pipeline error: %s', e)
    except Exception as e:
        current_app.logger.error('positioning pipeline import failed: %s', e)

    return jsonify({'created': len(created_ids), 'ids': created_ids}), 201
```

**关键约束**:
- 老路径写 TalkieReport 表先 commit, 再调 pipeline
- pipeline 异常不阻塞 ingest 响应

### 4.2 TalkieP1Adapter

```python
# app/positioning/adapters/talkie_p1.py
class TalkieP1Adapter(BaseAdapter):
    SOURCE_ADAPTER = 'talkie_p1'
    SOURCE_ENDPOINT = '/api/talkie-reports'

    def to_observation(self, payload: dict) -> PositionObservation | None:
        device_code = payload.get('device_code')
        if not device_code:
            return None
        device = Device.query.filter_by(device_code=device_code).first()
        if device is None:
            logger.warning('TalkieP1Adapter: device_code=%s not found', device_code)
            return None

        raw = payload.get('raw') or payload
        beacon_code = raw.get('blueTooth') if isinstance(raw, dict) else None
        beacons = []
        if beacon_code:
            beacons.append(BeaconObservation(beacon_code=beacon_code, rssi=None))

        gps = None
        if payload.get('lng') is not None and payload.get('lat') is not None:
            gps = GpsObservation(lng=payload['lng'], lat=payload['lat'], accuracy_m=None)

        ts = _parse_reported_at(payload.get('reported_at')) or datetime.now(timezone.utc)

        return PositionObservation(
            device_id=device.id, device_code=device_code, ts=ts,
            beacons=beacons, gps=gps, battery=payload.get('battery'),
            meta=ObservationMeta(
                source_adapter=self.SOURCE_ADAPTER,
                source_endpoint=self.SOURCE_ENDPOINT,
                source_message_id=str(uuid.uuid4()),
                received_at=datetime.now(timezone.utc),
            ),
            raw=payload,
        )
```

### 4.3 BaseAdapter (留 P2 扩展)

```python
class BaseAdapter(ABC):
    SOURCE_ADAPTER: str = 'base'
    SOURCE_ENDPOINT: str = ''

    @abstractmethod
    def to_observation(self, payload: dict) -> 'PositionObservation | None':
        ...
```

**Spec B 添加 TerminalP2Adapter 时**: 实现同接口, 核心模块 0 改动.

### 4.4 P1 边缘上报 raw.blueTooth 跟 devices 表关联策略 (R6 风险)

实测 (memory `project_location_service_platform_v2` 调研):
- `talkie_reports.raw.blueTooth` 值类似 `"2A31000148"` (16 进制字符串)
- `devices.device_code` 是否能匹配 → S0 task 用 SQL 验证
- 若不匹配, 改用 `devices.ble_uuid` 字段 (2026-05 加过)

NearestBeaconV1 实现用兜底 OR 查询:

```python
beacon = Device.query.filter(
    or_(Device.device_code == beacon_code,
        Device.ble_uuid == beacon_code)
).filter(Device.deleted_at.is_(None)).first()
```

---

## §5 算法引擎 (Strategy 路由 + 三级降级)

### 5.1 PositioningEngine 协调器

```python
# app/positioning/engine/pipeline.py
class PositioningEngine:
    def __init__(self):
        self.nearest_beacon = NearestBeaconV1()
        self.gps_passthrough = GpsPassthrough()
        self.static = StaticFromDeviceMaster()

    def locate(self, obs: PositionObservation, device: Device) -> DevicePosition:
        # 数据现状优先 (下界)
        if obs.has_multi_beacon_with_rssi():
            # 本 spec 不实现 trilateration_v2, 降级到 nearest_beacon
            logger.info('multi_beacon_with_rssi observed but trilateration_v2 not yet (device_id=%s)', obs.device_id)
            return self.nearest_beacon.locate(obs)
        if obs.has_any_beacon():
            return self.nearest_beacon.locate(obs)
        if obs.has_gps():
            return self.gps_passthrough.locate(obs)
        # 能力兜底 (上界)
        if device.positioning_capability == 'static':
            return self.static.locate(device)
        return DevicePosition(
            device_id=obs.device_id, ts=obs.ts, mode='unknown', source='unknown',
            is_stale=True,
            algo_metadata={'reason': 'no_observation_data',
                           'capability': device.positioning_capability},
        )


_engine = PositioningEngine()


def process(obs: PositionObservation) -> None:
    """对外入口 — 协调器: locate → persist."""
    from app.positioning.observability import FrameLog
    frame = FrameLog(obs)
    device = Device.query.get(obs.device_id)
    if device is None:
        logger.warning('positioning.process: device_id=%s not found', obs.device_id)
        return
    pos = _engine.locate(obs, device)
    pos.project_id = device.project_id
    current_repo.upsert(pos)
    ts_repo.insert(pos)
    frame.finish(pos)
```

### 5.2 4 个 Strategy 类 (本 spec 实现)

#### NearestBeaconV1 (P1 主力)

```python
# app/positioning/engine/strategies/nearest_beacon_v1.py
class NearestBeaconV1(BaseStrategy):
    """单点信标 → 设备位置 = 信标静态位置.
    适用: PNR2000 信道机上报 raw.blueTooth 单信标.
    精度: 信标级 (5m 估值).
    """
    SOURCE = 'engine_v1_nearest_beacon'
    DEFAULT_ACCURACY_M = 5.0

    def locate(self, obs: PositionObservation) -> DevicePosition:
        beacon_code = obs.beacons[0].beacon_code
        beacon = Device.query.filter(
            or_(Device.device_code == beacon_code, Device.ble_uuid == beacon_code)
        ).filter(Device.deleted_at.is_(None)).first()

        if beacon is None:
            return DevicePosition(
                device_id=obs.device_id, ts=obs.ts, mode='unknown',
                source=self.SOURCE, is_stale=False,
                algo_metadata={'reason': 'beacon_not_found', 'beacon_code': beacon_code},
            )

        has_indoor = (beacon.area_id and beacon.floor_id
                      and beacon.indoor_pos_x is not None and beacon.indoor_pos_y is not None)
        has_outdoor = beacon.position_lng is not None and beacon.position_lat is not None

        if has_indoor:
            return DevicePosition(
                device_id=obs.device_id, ts=obs.ts, mode='indoor',
                source=self.SOURCE,
                accuracy_m=self.DEFAULT_ACCURACY_M,
                is_stale=False,
                indoor=IndoorPosition(
                    area_id=beacon.area_id, floor_id=beacon.floor_id,
                    x=beacon.indoor_pos_x, y=beacon.indoor_pos_y,
                    nearest_beacon_id=beacon.id,
                    distance_to_beacon_m=0.0,
                ),
                algo_metadata={'beacon_code': beacon_code},
            )

        if has_outdoor:
            return DevicePosition(
                device_id=obs.device_id, ts=obs.ts, mode='outdoor',
                source=self.SOURCE,
                accuracy_m=self.DEFAULT_ACCURACY_M,
                is_stale=False,
                outdoor=OutdoorPosition(lng=beacon.position_lng, lat=beacon.position_lat),
                algo_metadata={'beacon_code': beacon_code},
            )

        return DevicePosition(
            device_id=obs.device_id, ts=obs.ts, mode='unknown',
            source=self.SOURCE, is_stale=False,
            algo_metadata={'reason': 'beacon_no_position', 'beacon_id': beacon.id},
        )
```

#### GpsPassthrough

```python
class GpsPassthrough(BaseStrategy):
    SOURCE = 'gps_passthrough'
    def locate(self, obs) -> DevicePosition:
        return DevicePosition(
            device_id=obs.device_id, ts=obs.ts, mode='outdoor',
            source=self.SOURCE, accuracy_m=obs.gps.accuracy_m, is_stale=False,
            outdoor=OutdoorPosition(lng=obs.gps.lng, lat=obs.gps.lat),
        )
```

#### StaticFromDeviceMaster

```python
class StaticFromDeviceMaster(BaseStrategy):
    """设备本身静态 (信标/天线/固定设施), 位置取自 devices 主数据."""
    SOURCE = 'static'

    def locate(self, device) -> DevicePosition:
        ts = datetime.now(timezone.utc)
        has_indoor = (device.area_id and device.floor_id
                      and device.indoor_pos_x is not None and device.indoor_pos_y is not None)
        if has_indoor:
            return DevicePosition(
                device_id=device.id, ts=ts, mode='static',
                source=self.SOURCE, accuracy_m=0.0, is_stale=False,
                indoor=IndoorPosition(
                    area_id=device.area_id, floor_id=device.floor_id,
                    x=device.indoor_pos_x, y=device.indoor_pos_y,
                    nearest_beacon_id=device.id, distance_to_beacon_m=0.0,
                ),
            )
        if device.position_lng is not None and device.position_lat is not None:
            return DevicePosition(
                device_id=device.id, ts=ts, mode='static',
                source=self.SOURCE, accuracy_m=0.0, is_stale=False,
                outdoor=OutdoorPosition(lng=device.position_lng, lat=device.position_lat),
            )
        return DevicePosition(
            device_id=device.id, ts=ts, mode='unknown',
            source=self.SOURCE, is_stale=True,
            algo_metadata={'reason': 'static_device_no_master_position'},
        )
```

#### Unknown (兜底, 隐式实现, 不显式 Strategy)

直接在 `PositioningEngine.locate()` 末尾返回. 不抽 class.

### 5.3 LocationEstimator (三级降级 n 值评估)

**本 spec 完整实现** — 阶段 Strategy 不调用 (nearest_beacon 不需要 n 值), 但 **Spec C Part J Stage 2 (RSSI→距离换算) 必备前置**.

```python
# app/positioning/engine/rules/location_estimator.py
from typing import Optional, Literal
from dataclasses import dataclass

DataSource = Literal['calibrated', 'zone', 'floor_scene', 'default']


@dataclass
class NEstimate:
    n_value: float
    source: DataSource
    confidence: float
    metadata: dict


class LocationEstimator:
    """三级降级 n 值评估 (跟 BLE 文档 § H 严格对齐).

    Level 1 calibrated: location_calibrations 在半径内有 ≥ N 个采样, 反算 n + R² 拟合
    Level 2 zone:       floor_zones 多边形包含 (x, y) → 取 scene 或 override_n
    Level 3 floor_scene: location_rules.floor_mapping[floor_id] → 取 scene 或 override_n
    Default:            location_rules.global.default_path_loss_n
    """

    def __init__(self, rules_cache):
        self.rules = rules_cache

    def get_n(self, x: float, y: float, floor_id: int) -> NEstimate:
        n_cal = self._try_calibration(x, y, floor_id)
        if n_cal is not None:
            return n_cal
        n_zone = self._try_zone(x, y, floor_id)
        if n_zone is not None:
            return n_zone
        n_floor = self._try_floor_scene(floor_id)
        if n_floor is not None:
            return n_floor
        return NEstimate(
            n_value=self.rules.global_settings()['default_path_loss_n'],
            source='default',
            confidence=0.30,
            metadata={'reason': 'no rule configured'}
        )

    def _try_calibration(self, x, y, floor_id):
        from app.models import LocationCalibration
        radius = self.rules.global_settings()['calibration_radius_m']
        min_samples = self.rules.global_settings()['min_calibration_samples']

        nearby = LocationCalibration.query \
            .filter_by(floor_id=floor_id, status='active') \
            .filter(
                (LocationCalibration.x_m - x) * (LocationCalibration.x_m - x) +
                (LocationCalibration.y_m - y) * (LocationCalibration.y_m - y) <= radius * radius
            ).all()

        if len(nearby) < min_samples:
            return None

        n_fit, r2 = self._fit_n_log_distance(nearby)

        if r2 < self.rules.global_settings().get('min_r_squared', 0.6):
            return None

        return NEstimate(
            n_value=n_fit,
            source='calibrated',
            confidence=self.rules.global_settings()['confidence_threshold_calibrated'],
            metadata={'sample_count': len(nearby), 'r_squared': r2}
        )

    def _try_zone(self, x, y, floor_id):
        from app.models import FloorZone
        zones = FloorZone.query.filter_by(floor_id=floor_id).all()
        for zone in zones:
            if self._point_in_polygon(x, y, zone.polygon):
                if zone.override_n is not None:
                    n = zone.override_n
                else:
                    scene = self.rules.scenes().get(zone.scene_key)
                    if not scene:
                        continue
                    n = scene['n']
                return NEstimate(
                    n_value=n, source='zone',
                    confidence=self.rules.global_settings()['confidence_threshold_zone'],
                    metadata={'zone_id': zone.id, 'scene_key': zone.scene_key}
                )
        return None

    def _try_floor_scene(self, floor_id):
        fmap = self.rules.floor_mappings().get(floor_id)
        if not fmap:
            return None
        scene_key = fmap.get('scene_key')
        scene = self.rules.scenes().get(scene_key)
        if not scene:
            return None
        n = fmap.get('override_n') or scene['n']
        return NEstimate(
            n_value=n, source='floor_scene',
            confidence=self.rules.global_settings()['confidence_threshold_floor'],
            metadata={'scene_key': scene_key}
        )

    @staticmethod
    def _fit_n_log_distance(calibrations):
        """对数距离模型反算 n: RSSI(d) = TxPower - 10*n*log10(d/d0)
        给定 N 个 (distance, rssi) 样本, 最小二乘拟合 n. 返回 (n, R²).

        本 spec 阶段算法简化版 (BLE 文档 § D.3 全功能留 Spec C):
        - rssi_vector 里 beacon_id → 查信标位置 → 算 distance
        - 多个 (信标距离, rssi) 拟合 y = TxPower - 10n*log10(d/1m)
        """
        import math
        from app.models.device import Device
        points = []
        for cal in calibrations:
            for beacon_id_str, rssi in (cal.rssi_vector or {}).items():
                beacon = Device.query.get(int(beacon_id_str))
                if beacon is None or beacon.indoor_pos_x is None:
                    continue
                d = math.hypot(cal.x_m - beacon.indoor_pos_x, cal.y_m - beacon.indoor_pos_y)
                if d <= 0.1:  # 太近, 信号饱和, 跳过
                    continue
                # TxPower 从 beacon_default scope 取 (按信标 device.device_type_id 查):
                # beacon_defaults = self.rules.beacon_defaults()
                # tx_power = beacon_defaults.get(beacon.device_type_id, {}).get('default_tx_power_dbm', -59)
                # 实施时跟 _fit_n_log_distance 调用方拿到 beacon 对象一起传入
                tx_power = -59  # 默认 -59 dBm (iBeacon 标准, 配置可覆盖)
                points.append((d, rssi, tx_power))
        if len(points) < 3:
            return 2.5, 0.0  # 数据不够, 用兜底
        # 拟合 y = -10n * log10(d), 其中 y = rssi - tx_power
        sum_x, sum_y, sum_xx, sum_xy = 0.0, 0.0, 0.0, 0.0
        for d, rssi, tx in points:
            x_val = math.log10(d)
            y_val = (tx - rssi) / 10.0
            sum_x += x_val
            sum_y += y_val
            sum_xx += x_val * x_val
            sum_xy += x_val * y_val
        n_samples = len(points)
        # n = slope (slope = sum_xy * N - sum_x * sum_y) / (sum_xx * N - sum_x**2)
        denom = sum_xx * n_samples - sum_x * sum_x
        if abs(denom) < 1e-9:
            return 2.5, 0.0
        n_fit = (sum_xy * n_samples - sum_x * sum_y) / denom
        # 算 R² (留 Spec C 完整实现, 这里给个粗算)
        mean_y = sum_y / n_samples
        ss_tot, ss_res = 0.0, 0.0
        for d, rssi, tx in points:
            x_val = math.log10(d)
            y_val = (tx - rssi) / 10.0
            y_pred = n_fit * x_val
            ss_tot += (y_val - mean_y) ** 2
            ss_res += (y_val - y_pred) ** 2
        r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 1e-9 else 0.0
        return n_fit, r2

    @staticmethod
    def _point_in_polygon(x, y, polygon):
        """ray casting 算法 (经典). polygon = [[x1,y1],[x2,y2],...]."""
        n = len(polygon)
        if n < 3:
            return False
        inside = False
        j = n - 1
        for i in range(n):
            xi, yi = polygon[i][0], polygon[i][1]
            xj, yj = polygon[j][0], polygon[j][1]
            if ((yi > y) != (yj > y)) and \
               (x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi):
                inside = not inside
            j = i
        return inside
```

### 5.4 RulesCache (启动加载 + PUT 失效)

```python
# app/positioning/engine/rules/rules_cache.py
import logging
import threading
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


class RulesCache:
    """7 类配置内存缓存. 启动 load, PUT 后 invalidate.
    单 worker 模式 (跟 sse_hub 一致, 跨 worker 留 Redis pub-sub).
    """

    def __init__(self):
        self._lock = threading.Lock()
        self._global = None                   # dict
        self._scenes = {}                     # {scene_key: dict}
        self._walls = {}
        self._beacon_defaults = {}            # {product_type_id: dict}
        self._coverage_thresholds = []        # list
        self._kpi = None
        self._floor_mappings = {}             # {floor_id: dict}
        self._loaded_at = None

    def load(self):
        from app.models import LocationRule
        with self._lock:
            rules = LocationRule.query.filter_by(is_active=True).all()
            self._global = None
            self._scenes = {}
            self._walls = {}
            self._beacon_defaults = {}
            self._coverage_thresholds = []
            self._kpi = None
            self._floor_mappings = {}
            for r in rules:
                p = r.parameters or {}
                if r.scope == 'global' and r.key == 'singleton':
                    self._global = p
                elif r.scope == 'scene':
                    self._scenes[r.key] = p
                elif r.scope == 'wall':
                    self._walls[r.key] = p
                elif r.scope == 'beacon_default':
                    try:
                        self._beacon_defaults[int(r.key)] = p
                    except (ValueError, TypeError):
                        pass
                elif r.scope == 'coverage' and r.key == 'singleton':
                    self._coverage_thresholds = p if isinstance(p, list) else []
                elif r.scope == 'kpi' and r.key == 'singleton':
                    self._kpi = p
                elif r.scope == 'floor_mapping':
                    try:
                        self._floor_mappings[int(r.key)] = p
                    except (ValueError, TypeError):
                        pass
            self._loaded_at = datetime.now(timezone.utc)
            logger.info('RulesCache loaded: %d scenes, %d floor_mappings',
                        len(self._scenes), len(self._floor_mappings))

    def invalidate(self):
        with self._lock:
            self._loaded_at = None

    def _ensure_loaded(self):
        if self._loaded_at is None:
            self.load()

    def global_settings(self) -> dict:
        self._ensure_loaded()
        return self._global or {}

    def scenes(self) -> dict:
        self._ensure_loaded()
        return self._scenes

    def beacon_defaults(self) -> dict:
        self._ensure_loaded()
        return self._beacon_defaults

    def coverage_thresholds(self) -> list:
        self._ensure_loaded()
        return self._coverage_thresholds

    def kpi(self) -> dict:
        self._ensure_loaded()
        return self._kpi or {}

    def floor_mappings(self) -> dict:
        self._ensure_loaded()
        return self._floor_mappings


_rules_cache = RulesCache()


def get_rules_cache() -> RulesCache:
    return _rules_cache
```

### 5.5 跨 worker 失效 (本 spec 不实现, Spec C 上)

- 当前单 worker `flask run` 内存 cache 够用
- gunicorn 多 worker 时各 worker 独立 cache, PUT 失效需 Redis pub-sub
- 本 spec 阶段每个 PUT 后调 `_rules_cache.invalidate()` 仅当前 worker 生效
- 文档明记: Spec C 升级跨 worker 时切 Redis

---

## §6 持久化层 (5 repo)

### 6.1 `current_repo` (UPSERT 快照)

```python
# app/positioning/storage/current_repo.py
def upsert(pos: DevicePosition) -> None:
    row = pos.to_db_row()
    row['last_update_at'] = db.func.now()
    row['is_stale'] = False
    stmt = insert(DevicePositionCurrent).values(**row)
    stmt = stmt.on_conflict_do_update(
        index_elements=['device_id'],
        set_={k: v for k, v in row.items() if k != 'device_id'},
    )
    try:
        db.session.execute(stmt)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        logger.warning('current_repo.upsert failed (device_id=%s): %s', pos.device_id, e)
```

### 6.2 `ts_repo` (时序追加)

```python
# app/positioning/storage/ts_repo.py
def insert(pos: DevicePosition) -> None:
    row = pos.to_db_row()
    try:
        db.session.add(DevicePositionTs(**row))
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        logger.warning('ts_repo.insert failed: %s', e)
```

### 6.3 `rules_repo` (LocationRule CRUD)

```python
# app/positioning/storage/rules_repo.py
def get_all() -> dict:
    """聚合 7 类 scope 返字典."""
    return {
        'global': _get_singleton('global'),
        'scenes': _list_by_scope('scene'),
        'walls': _list_by_scope('wall'),
        'beacon_defaults': _list_by_scope('beacon_default'),
        'coverage_thresholds': _get_singleton('coverage'),
        'kpi': _get_singleton('kpi'),
        'floor_mappings': _list_by_scope('floor_mapping'),
    }


def put_all(payload: dict, user_id: int) -> None:
    """全量写入 (AlarmRules 套路, 7 scope 一次性 UPSERT)."""
    SCOPE_HANDLERS = {
        'global': _put_singleton,
        'scenes': _put_list,
        'walls': _put_list,
        'beacon_defaults': _put_list,
        'coverage_thresholds': _put_singleton,
        'kpi': _put_singleton,
        'floor_mappings': _put_list,
    }
    SCOPE_MAP = {
        'global': 'global', 'scenes': 'scene', 'walls': 'wall',
        'beacon_defaults': 'beacon_default',
        'coverage_thresholds': 'coverage', 'kpi': 'kpi',
        'floor_mappings': 'floor_mapping',
    }
    try:
        for key, items in payload.items():
            scope = SCOPE_MAP.get(key)
            if not scope:
                continue
            handler = SCOPE_HANDLERS[key]
            handler(scope, items, user_id)
        db.session.commit()
        # 失效缓存
        from app.positioning.engine.rules.rules_cache import get_rules_cache
        get_rules_cache().invalidate()
    except Exception as e:
        db.session.rollback()
        raise


def _get_singleton(scope: str):
    from app.models import LocationRule
    r = LocationRule.query.filter_by(scope=scope, key='singleton', is_active=True).first()
    return r.parameters if r else None


def _list_by_scope(scope: str) -> list:
    from app.models import LocationRule
    rows = LocationRule.query.filter_by(scope=scope, is_active=True).all()
    return [{'key': r.key, 'name': r.name, 'parameters': r.parameters, 'id': r.id} for r in rows]


def _put_singleton(scope: str, params: dict, user_id: int):
    from app.models import LocationRule
    r = LocationRule.query.filter_by(scope=scope, key='singleton').first()
    if r is None:
        r = LocationRule(scope=scope, key='singleton', parameters=params,
                         updated_by=user_id, is_active=True)
        db.session.add(r)
    else:
        r.parameters = params
        r.updated_by = user_id
        r.updated_at = datetime.now(timezone.utc)


def _put_list(scope: str, items: list, user_id: int):
    """全量替换 list 类型 scope: 软删旧的 (is_active=false), 新写入."""
    from app.models import LocationRule
    LocationRule.query.filter_by(scope=scope).update({'is_active': False})
    for item in items or []:
        key = item.get('key')
        if not key:
            continue
        r = LocationRule(
            scope=scope, key=str(key), name=item.get('name'),
            parameters=item.get('parameters', {}),
            updated_by=user_id, is_active=True,
        )
        db.session.add(r)
```

### 6.4 `calibration_repo` + `zone_repo` (read-only)

```python
# app/positioning/storage/calibration_repo.py
def list_by_floor(floor_id: int) -> list:
    from app.models import LocationCalibration
    return [{
        'id': c.id, 'floor_id': c.floor_id,
        'x_m': c.x_m, 'y_m': c.y_m,
        'rssi_vector': c.rssi_vector,
        'sampled_at': c.sampled_at.isoformat() if c.sampled_at else None,
        'status': c.status, 'notes': c.notes,
    } for c in LocationCalibration.query.filter_by(floor_id=floor_id, status='active').all()]


# app/positioning/storage/zone_repo.py
def list_by_floor(floor_id: int) -> list:
    from app.models import FloorZone
    return [{
        'id': z.id, 'floor_id': z.floor_id, 'name': z.name,
        'polygon': z.polygon, 'scene_key': z.scene_key,
        'override_n': z.override_n,
    } for z in FloorZone.query.filter_by(floor_id=floor_id).all()]
```

---

## §7 推流通道 (1Hz broadcaster, 沿用 2026-05-29 spec)

### 7.1 position_broadcaster

```python
# app/positioning/broadcaster/position_broadcaster.py
class _PositionBroadcaster:
    """1Hz daemon, 仿 telemetry_broadcaster app_context push."""
    # 完整实现见 2026-05-29 spec §7 (本 spec 0 改动)

    def _tick(self):
        rows = DevicePositionCurrent.query.filter(DevicePositionCurrent.project_id.isnot(None)).all()
        # diff + stale 检测 + sse_hub.publish('position_update' / 'position_lost', ...)
```

**event_registry 双侧注册**:
- 后端 `app/services/event_registry.py` 加 `position_update` + `position_lost`
- 前端 `frontend/src/composables/useRealtimeStream.js KNOWN_EVENTS` Set 同步

### 7.2 SSE 路由

```python
# app/routes/positions.py
@bp.route('/api/projects/<int:pid>/positions/stream', methods=['GET'])
def stream_positions(pid):
    """SSE 推流. JWT 走 query (EventSource 不支持 header), 跟 telemetry_stream.py 同套路."""
    token = request.args.get('token', '').strip()
    if not token:
        return jsonify({'error': 'token required'}), 401
    try:
        decode_token(token)
    except Exception:
        return jsonify({'error': 'invalid token'}), 401

    return Response(stream_with_context(_sse_generator(pid)),
                    mimetype='text/event-stream',
                    headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})
```

---

## §8 API 契约 (16 endpoint)

### 8.1 中台位置 endpoints (7 个, 跟 2026-05-29 spec 完全一致)

| Endpoint | 用途 |
|---|---|
| `GET /api/devices/<did>/position` | 单设备当前位置 |
| `GET /api/projects/<pid>/positions/snapshot` | 项目全设备快照 (filter: area_id/floor_id/mode) |
| `GET /api/projects/<pid>/positions/stream` | **SSE 推流** (position_update / position_lost / keepalive) |
| `GET /api/devices/<did>/trajectory` | 单设备历史轨迹 + stats + stops (简化算法) |
| `GET /api/projects/<pid>/trajectories/batch` | 批量轨迹 |
| `GET /api/projects/<pid>/positions/stats` | 项目级统计 |
| `GET /api/projects/<pid>/areas/<aid>/positions/stats` | 区域级统计 (D6) |

JSON 序列化跟前端 `services/positions/types.js` 严格 1:1.

### 8.2 配置中心 endpoints (7 个, 新增, 沿用 BLE 文档 § 6 设计)

| Endpoint | 用途 |
|---|---|
| `GET /api/location-rules` | 全量读 (返 7 类聚合 dict) |
| `GET /api/location-rules?scope=<scope>` | 按 scope 读 (返 list 或 singleton) |
| `PUT /api/location-rules` | **全量保存** (AlarmRules 套路, 一次 PUT 7 类) |
| `POST /api/location-rules/<scope>` | 列表型 scope 新增单条 |
| `PUT /api/location-rules/<id>` | 更新单条 |
| `DELETE /api/location-rules/<id>` | 删除单条 (单例型禁止) |
| `POST /api/location-rules/restore-defaults` | 恢复默认 (body: `{scope: 'global'\|'all'}`) |

**RBAC**: 仅 `admin` / `service` 角色可写; 其他角色只读.

### 8.3 校准 + 分区 endpoints (2 read-only)

| Endpoint | 用途 |
|---|---|
| `GET /api/calibrations?floor_id=<id>` | 校准数据 read (Sprint 3+ POST 加) |
| `GET /api/floor-zones?floor_id=<id>` | 楼层分区 read (Sprint 3+ POST 加) |

### 8.4 错误响应规约

| HTTP | 场景 |
|---|---|
| 200 | 正常 |
| 400 | 参数错误 (start/end 格式 / device_ids 空 / scope 非法 / parameters 不合法) |
| 401 | 未登录 / token 失效 |
| 403 | 项目权限不足 / 非 admin/service 试图写 LocationRule |
| 404 | device_id / project_id / id 不存在 |
| 500 | 服务端异常 (log + 简化返回) |

---

## §9 配置中心 (7 类 scope 详细 schema)

### 9.1 § 1 全局参数 (`scope=global`, `key=singleton`)

```python
GLOBAL_PARAMS_SCHEMA = {
    # 物理模型
    'default_path_loss_n': 2.5,             # 全局兜底 n
    'rssi_min_threshold': -85,              # 接收阈值 (dBm)
    'grid_resolution_m': 1.0,               # 覆盖网格密度 (米)
    'min_beacons_for_trilateration': 3,     # 三角定位最少节点 (Spec C 用)
    # 校准
    'calibration_radius_m': 5.0,
    'min_calibration_samples': 3,
    'min_r_squared': 0.6,
    'max_rmse_db': 5.0,
    'n_value_min': 1.5,
    'n_value_max': 5.0,
    # 数据置信度
    'confidence_threshold_calibrated': 0.85,
    'confidence_threshold_zone': 0.65,
    'confidence_threshold_floor': 0.45,
    # 远期开关
    'enable_wall_attenuation': False,
}
```

### 9.2 § 2 环境场景库 (`scope=scene`, 多条)

预置 5 条种子:

| key | name | n | description |
|---|---|---|---|
| free_space | 自由空间 | 2.0 | 户外开阔 |
| outdoor_obstr | 室外有障碍 | 2.7 | 园区路 |
| open_indoor | 空旷室内 | 2.5 | 大堂中庭 |
| office | 办公室 | 3.0 | 隔断办公 |
| factory | 工厂厚墙 | 3.5 | 重工业 |

```python
SCENE_PARAMS_SCHEMA = {'name': str, 'n': float, 'description': str}
```

### 9.3 § 3 墙体衰减库 (`scope=wall`, 默认禁用)

预置 5 条种子 (id 但 enable_wall_attenuation=False 时不参与算法):

| key | name | extra_db | color |
|---|---|---|---|
| brick | 标准砖墙 | 8 | #999999 |
| concrete | 承重墙 | 15 | #333333 |
| glass | 玻璃 | 3 | #66CCFF |
| wood_door | 木门 | 2 | #B5651D |
| metal | 金属隔断 | 12 | #555555 |

### 9.4 § 4 蓝牙节点产品默认 (`scope=beacon_default`, key=`product_type_id`)

阶段预置 1 条 (实际 product_type 仅 id=121 '蓝牙定位信标'):

| key (product_type_id) | parameters |
|---|---|
| 121 | `{is_beacon_node: true, default_tx_power_dbm: -59, default_path_loss_n: 2.5, computed_max_range_m: 11.0, bluetooth_role: 'beacon'}` |

未来 Sprint 3+ 设备地图模块可加更多 product_type.

### 9.5 § 5 覆盖判定阈值 (`scope=coverage`, `key=singleton`, parameters 是 list)

```python
COVERAGE_THRESHOLDS_SCHEMA = [
    {'cover_count': 0, 'name': '盲区',         'color': '#FF0000', 'opacity': 0.30},
    {'cover_count': 1, 'name': '单点定位区',   'color': '#FFCC00', 'opacity': 0.30},
    {'cover_count': 2, 'name': '双点可定位',   'color': '#99FF66', 'opacity': 0.25},
    {'cover_count': '>=3', 'name': '三角可定位', 'color': '#33CC33', 'opacity': 0.20},
]
```

### 9.6 § 6 业务 KPI (`scope=kpi`, `key=singleton`)

```python
KPI_PARAMS_SCHEMA = {
    'target_coverage_ratio': 0.90,
    'max_blind_area_ratio': 0.05,
    'node_density_per_100m2': 1.0,
    'enable_auto_recommendation': True,
    'min_recommend_gain_m2': 30.0,
    'max_recommendations_per_floor': 5,
}
```

### 9.7 § 7 楼层场景映射 (`scope=floor_mapping`, key=`floor_id`)

```python
FLOOR_MAPPING_SCHEMA = {
    'scene_key': str,        # 引用 scope=scene 的 key
    'override_n': Optional[float],
    'notes': str,
}
```

**本 spec 阶段无种子** (用户配置或留 Sprint 3+ 业务方填).

### 9.8 默认种子 Migration

```python
# app/__init__.py _auto_migrate() 末尾追加 (S1-3 task)
# === 定位中台 Spec A: location_rules 默认种子 ===
try:
    # 1) global 单例
    db.session.execute(text("""
        INSERT INTO location_rules (scope, key, parameters, is_active, updated_at)
        SELECT 'global', 'singleton', :params::jsonb, true, now()
        WHERE NOT EXISTS (SELECT 1 FROM location_rules WHERE scope='global' AND key='singleton')
    """), {'params': json.dumps(GLOBAL_PARAMS_DEFAULTS)})

    # 2) scene 5 条 (free_space/outdoor_obstr/open_indoor/office/factory)
    for scene in SCENE_DEFAULTS:
        db.session.execute(text("""
            INSERT INTO location_rules (scope, key, name, parameters, is_active, updated_at)
            SELECT 'scene', :key, :name, :params::jsonb, true, now()
            WHERE NOT EXISTS (SELECT 1 FROM location_rules WHERE scope='scene' AND key=:key)
        """), {'key': scene['key'], 'name': scene['name'], 'params': json.dumps(scene)})

    # 3) wall 5 条
    # 4) beacon_default (id=121 蓝牙定位信标)
    # 5) coverage 单例
    # 6) kpi 单例
    # ...
    print('[migrate] location_rules seeds inserted')
except Exception as e:
    print(f'[migrate] location_rules seeds skipped: {e}')
```

### 9.9 配置变更触发的下游影响 (本 spec 仅 invalidate cache, 重算留 Spec C)

```python
def put_all(payload, user_id):
    # ... 写库
    db.session.commit()
    # 失效缓存
    get_rules_cache().invalidate()
    # 注: 配置变更触发重算 (Celery recompute_all_floors / recompute_floor) 留 Spec C
    # 当前 Spec A 算法 (nearest_beacon) 不依赖 n 值, 配置变更对算法行为无影响
```

---

## §10 Mock 推流器 (沿用 2026-05-29 spec §9)

跟 2026-05-29 spec 一致, 不重复. 关键点:
- `docker-compose.bundle.yml` 加 `profile: ["mock"]` service
- `scripts/mock_position/publisher.py` 模拟 PNR2000 走 `/api/talkie-reports` 真协议
- DB seed: `MOCK_PROJECT` 999 + 3 信标 + 2 对讲机 (device_code `MOCK_*` 前缀防混真实数据)
- Makefile: `make mock-up / mock-down / mock-logs`

---

## §11 子包代码组织

```
app/positioning/
├── __init__.py                                  # 对外: from app.positioning import pipeline
├── CONTRACT.md                                  # 中台对外契约 (Adapter/Strategy 扩展指南)
├── adapters/
│   ├── __init__.py
│   ├── base.py                                  # BaseAdapter
│   └── talkie_p1.py                             # TalkieP1Adapter (本 spec)
│   # (Spec B 加 terminal_p2.py)
├── engine/
│   ├── __init__.py
│   ├── observation.py                           # PositionObservation + BeaconObservation + GpsObservation
│   ├── result.py                                # DevicePosition + IndoorPosition + OutdoorPosition
│   ├── pipeline.py                              # PositioningEngine + process() 入口
│   ├── strategies/
│   │   ├── __init__.py
│   │   ├── base.py                              # BaseStrategy
│   │   ├── nearest_beacon_v1.py                 # 阶段主力
│   │   ├── gps_passthrough.py
│   │   └── static_from_device_master.py
│   │   # (Spec C 加 trilateration_v2.py + fingerprint_knn.py)
│   └── rules/                                   ★ 新增 (跟 2026-05-29 spec 比)
│       ├── __init__.py
│       ├── rules_cache.py                       # RulesCache 单例
│       └── location_estimator.py                # 三级降级算法
├── storage/
│   ├── __init__.py
│   ├── current_repo.py                          # UPSERT device_position_current
│   ├── ts_repo.py                               # INSERT device_positions_ts
│   ├── rules_repo.py                            ★ 新增: LocationRule CRUD
│   ├── calibration_repo.py                      ★ 新增: read-only
│   └── zone_repo.py                             ★ 新增: read-only
├── broadcaster/
│   ├── __init__.py
│   └── position_broadcaster.py                  # 1Hz daemon
└── observability.py                             # FrameLog
```

**CONTRACT.md 核心内容** (跟 2026-05-29 spec 一致 + 扩展):
- PositionObservation 输入契约
- DevicePosition 输出契约
- 加新 Adapter 步骤 (Spec B 用)
- 加新 Strategy 步骤 (Spec C 用)
- LocationRule scope 扩展规则
- RulesCache 失效约定 (PUT 后必 invalidate)

---

## §12 数据库 migration (5 表 + 1 列 + 默认种子)

### 12.1 Migration 风格

**自研 `_auto_migrate()` in `app/__init__.py`** (memory `migration_ordering_trap`), **不是 Alembic**. 用 `db.session.execute(text('ALTER TABLE ...'))` 风格 + 幂等检测.

### 12.2 Migration 顺序

```
1. devices.positioning_capability 列 + 数据回填 (信标/天线/对讲机)
2. device_position_current 表 + 3 索引
3. device_positions_ts hypertable + 2 索引 + 90 天 retention
4. location_rules 表 + 2 索引
5. location_calibrations 表 + 2 索引
6. floor_zones 表 + 1 索引
7. location_rules 默认种子 (global + 5 scene + 5 wall + 1 beacon_default + coverage + kpi)
```

每步用 `IF NOT EXISTS` / `WHERE NOT EXISTS` 保证幂等; restart 不破坏现有数据.

### 12.3 历史数据是否回填? (R7)

- `talkie_reports` 71K 行历史数据**不回填** `device_positions_ts` (memory `project_location_engine_planning` 已规划留 F7 Sprint 3+ 业务需要时再做)
- 新表上线后**正向新数据**走新表即可

---

## §13 Sprint 切片 (5 Sprint, ~2-2.5 周)

| Sprint | 周期 | 内容 |
|---|---|---|
| **S0 开工前核查** | 0.5 天 | Timescale extension / 信标 indoor 完整性 / bt_code 匹配方式 (devices.device_code vs ble_uuid) / event_registry / 子包目录占位 |
| **S1 Schema + Engine 骨架** | 4 天 | 5 表 + positioning_capability 字段 + Models + Adapter + 4 Strategy + LocationEstimator + RulesCache + 5 repo + talkie_reports handler 改造 |
| **S2 API endpoints** | 3 天 | 中台位置 7 endpoint + 配置 7 endpoint + 校准/分区 2 read-only + RBAC + JSON 序列化对齐前端 types.js |
| **S3 Broadcaster + SSE** | 2 天 | position_broadcaster 1Hz daemon + diff/stale 检测 + SSE 路由 + event_registry 双侧注册 (后端 + 前端 KNOWN_EVENTS) |
| **S4 Mock service** | 1 天 | docker profile=mock + DB seed + publisher.py + Makefile mock-up/down |
| **S5 联调收尾** | 1 天 | 前端切真路径验全功能 + 性能基线 + observability + CONTRACT.md |

**预估总工时**: ~11.5 工作日 ≈ **2-2.5 周**

详细 task 切到步骤级见 [writing-plans 产出].

---

## §14 风险与缓解 (沿用 + 新增)

| # | 风险 | 等级 | 缓解 |
|---|---|---|---|
| R1 | Timescale extension 未启用 | 中 | S0 验证 + S1 第一步 CREATE EXTENSION IF NOT EXISTS |
| R2 | broadcaster daemon 死锁/掉帧 (无 app_context) | 高 | 仿 telemetry_broadcaster 同套路 push app_context |
| R3 | 信标 device 缺 indoor_pos_x/y → NearestBeaconV1 输出空位置 | 高 | S0 SQL 审计信标 indoor 完整性, 写 algo_metadata reason 标记 |
| R4 | event_registry 未注册 position_* 事件名 → publish 被拦 | 高 | S3 第一步加注册 + 测 publish 返 >0 |
| R5 | Mock 数据污染真实数据 | 中 | profile 强隔离 + device_code 强制 MOCK_ 前缀 |
| R6 | talkie raw.blueTooth 匹配不到 devices (device_code vs ble_uuid) | 中 | NearestBeaconV1 用 OR 兜底 (device_code OR ble_uuid) |
| R7 | 历史 talkie_reports 数据是否回填 | 低 | 不回填, 留 F7 业务需要再做 |
| R8 | sse_hub 多 worker 推流丢失 | 中 | 当前单 worker, 文档明记 Spec C 上 Redis |
| R9 | LocationRule.parameters JSONB 字段不合规 (前端误填) | 中 | put_all 加 schema 校验 (jsonschema 或简单字典 walk) |
| R10 | RulesCache 启动加载失败导致 LocationEstimator 全降到兜底 | 中 | _ensure_loaded 加 try/except + log error, 仍返兜底 NEstimate |
| R11 | 5 表 migration 顺序错 (依赖 areas/floors/users) | 中 | _auto_migrate 严格按 §12.2 顺序 + 索引在表之后 |
| R12 | LocationEstimator 三级降级在空表期返回 'default' 占比 100%, 隐藏 bug | 低 | S5 联调日志看 source 分布; 当前阶段就是 default 100% 是 OK 的 |
| R13 | LocationRule 默认种子覆盖人工配置 | 中 | 种子 SQL 用 WHERE NOT EXISTS, 不覆盖已存在条目 |
| R14 | _put_list 全量替换策略损失 history | 低 | scope=scene 等列表型用 soft delete (is_active=false), 可恢复 |
| R15 | Spec B 接入时 LocationEstimator 需扩展支持新数据源 | 低 | Spec B 接 P2 Adapter, 不动 Engine 核心; LocationEstimator 是配置层算法, 跟数据源无关 |

---

## §15 验收标准

### 15.1 功能验收

1. **构建无 error**: `docker compose -f docker-compose.bundle.yml build --no-cache app` pass; migration 跑通无 SQL error
2. **5 表创建成功**: `\d device_position_current` / `\d device_positions_ts` / `\d location_rules` / `\d location_calibrations` / `\d floor_zones` 都返结构
3. **默认种子加载**: `SELECT scope, count(*) FROM location_rules GROUP BY scope` 返 global 1 / scene 5 / wall 5 / beacon_default 1 / coverage 1 / kpi 1 / floor_mapping 0
4. **数据回填**: 信标 14 + 天线 13 = 27 行 `positioning_capability='static'`; 对讲机 2 行 `single_beacon`
5. **PNR2000 ingest 端到端**: 真实/Mock POST → device_position_current 表新行
6. **LocationRule API**: GET/PUT/POST/DELETE 都返正常; 全量 PUT 后 GET 等价
7. **LocationEstimator 跑通**: 空表期 source='default' / floor_mapping 配置后命中 'floor_scene'
8. **SSE 推流**: curl SSE 端点 10s 内收到 ≥ 1 个 `event: position_update`
9. **Mock 端到端**: `make mock-up` 后 device_position_current 有 MOCK_PNR2000 行周期更新

### 15.2 性能基线

- snapshot endpoint (100 设备规模): < 100ms p99
- broadcaster tick (1Hz): < 50ms
- trajectory endpoint (1 小时, 3600 点): < 500ms
- SSE 连接首帧延迟 < 1s
- LocationRule GET 全量: < 50ms (走 cache)
- LocationRule PUT 全量: < 200ms (写库 + invalidate cache)

### 15.3 中台原则验收

- Adapter 层 `meta.source_*` 标签在 log_frame 输出
- 加 fake adapter `TestAdapter` 写测试, 核心模块 0 改 → 验证扩展点
- DDP 跟定位中台**互不为前置**: 关掉 device_facade.py 引用, 定位中台仍能 ingest + 推流 (理论验证)

---

## §16 未来扩展 (本 spec 衔接 Spec B/C)

### 16.1 Spec B 衔接点

- `POST /api/terminal/pnr2100/report/surround` + `/report/gps` + `/report/cell` endpoint 新建 (本 spec 不在范围)
- `TerminalP2Adapter` 继承 `BaseAdapter`, 转换 P2 payload → PositionObservation (RSSI 数组 + GPS)
- `sn ↔ device_code` 映射机制 (新表 `terminal_device_binding` 或 `devices.terminal_sn` 字段)
- TerminalP2Adapter 调 `pipeline.process(obs)` (复用本 spec Engine)
- 鉴权: 中间件签名 (key/createTime/sign MD5) 在平台侧如何校验 (service_account 配密钥?)

### 16.2 Spec C 衔接点

- Part J 5 阶段流水线:
  - Stage 1: Hampel 异常过滤 (在 Adapter 后 / Engine 入口前)
  - Stage 2: RSSI → 距离 (**调本 spec 的 LocationEstimator.get_n()**)
  - Stage 3: WLS 三角定位 (`trilateration_v2.py` 新 Strategy)
  - Stage 4: Kalman 滤波平滑 (Engine 内的状态机, 按 device_id 维护历史)
  - Stage 5: 输出 (x, y, floor_id, confidence)
- `trilateration_v2.py` Strategy + `fingerprint_knn.py` Strategy (路径 5 远期)
- 配置变更触发重算 (Celery / 直推)
- Redis pub-sub 跨 worker

### 16.3 跟 BLE 文档 § Part J.3 引擎接口契约的对齐

```
GET  /api/location-rules                  ✅ 本 spec
GET  /api/devices/beacons?floor_id=X      ✅ devices 表已有 (走 device_facade)
GET  /api/calibrations?floor_id=X         ✅ 本 spec read-only
GET  /api/floor-zones?floor_id=X          ✅ 本 spec read-only
POST /api/locations/realtime              📝 即 pipeline.process(obs) 内部链路 (本 spec 已通)
```

### 16.4 其他后续

- 历史 talkie_reports 数据反推填 device_positions_ts (F7, 业务需要时)
- Redis pub-sub 跨 worker (gunicorn 多 worker)
- 跨日 trajectory batch API 扩展 (HT spec F3)
- 性能优化 (snapshot 大规模 / trajectory 服务端聚合)

---

## §17 词汇表

| 术语 | 含义 |
|---|---|
| **位置服务中台** | `app/positioning/` 子包, 含 Adapter/Engine/Storage/Broadcaster + 配置中心 |
| **DDP** | Device Data Platform, alarm_facade/device_facade/personnel_facade |
| **P1** | PNR2000 + 信道机驱动 路径 (走 `/api/talkie-reports`) |
| **P2** | PNR2100 + 终端接入模块 (`Netflex_http2tcp`), 走 `/api/terminal/pnr2100/*` (Spec B) |
| **PositionObservation** | Adapter 输出 / Engine 输入的中间表达, 含 beacons/gps/meta |
| **DevicePosition** | Engine 输出 / 前端消费的标准模型 |
| **LocationRule** | 7 类 scope 配置 (global/scene/wall/beacon_default/coverage/kpi/floor_mapping) |
| **LocationEstimator** | 三级降级 n 值评估器 (calibrated/zone/floor_scene/default) |
| **RulesCache** | LocationRule 内存缓存 (启动 load, PUT 失效) |
| **Strategy** | 算法实现单元 (NearestBeaconV1 / GpsPassthrough / StaticFromDeviceMaster / TrilaterationV2-未来) |
| **能力声明** | `devices.positioning_capability` 字段, 规格属性 (上界) |
| **n** | 路径损耗指数 (Path Loss Exponent), 决定 RSSI→距离换算精度 |
| **NEstimate** | LocationEstimator.get_n() 返回值 `{n_value, source, confidence, metadata}` |
| **confidence** | 数据源可靠度 (calibrated 0.85 / zone 0.65 / floor_scene 0.45 / default 0.30) |

---

## §18 历史与备注

### 18.1 替代关系

本 spec **替代** `2026-05-29-location-engine-stage2-backend-design.md` (后简称"旧 spec"):
- 旧 spec 范围窄: 只 P1, 算法只 nearest_beacon, 没有 LocationRule, 没有配置中心
- 本 spec 是 v2: 加 LocationRule 7 类 + LocationEstimator 三级降级 + 5 表完整底盘
- **旧 spec 加 deprecation header** 标注 "Superseded by 2026-05-29-location-service-platform-spec-a-foundation.md (v2)"
- 旧 spec/plan 未实施 (服务器无 app/positioning/ 目录), 推翻成本为 0

### 18.2 决策修订日志

- **2026-05-29 凌晨**: 旧 spec brainstorming 完成 (6 决策点 + 3 中台原则)
- **2026-05-29 晚**: 用户提出深度评估 → 阅读 `定位规则模块方案.md` + `BLE 定位技术底层说明.md` + `Netflex_http2tcp` 项目 → scope 升级 → 拆 3 spec
- **2026-05-29 晚**: Q1 拆 3 spec / Q2 Spec A 含 LocationRule 后端 / Q3 5 表全建 / Spec A 整体设计 approved

### 18.3 验证清单 (开工 S0 前)

- [ ] Timescale extension 启用确认
- [ ] talkie_reports.raw.blueTooth 跟 devices 表关联方式确认 (device_code OR ble_uuid)
- [ ] 信标 14 个 indoor_pos_x/y 完整性 SQL 审计
- [ ] device_type 实际中文值确认 (信标/对讲机/天线)
- [ ] event_registry.py 接口跟 sse_hub.publish 对接确认
- [ ] frontend KNOWN_EVENTS Set 位置 ([useRealtimeStream.js:30](../../../frontend/src/composables/useRealtimeStream.js))

### 18.4 关联文档

- Master memory: [project_location_service_platform_v2](../../../memory/project_location_service_platform_v2.md)
- BLE 算法本体: [BLE 定位技术底层说明.md](../../BLE定位技术底层说明.md) (Part F/G/H/J)
- LocationRule 配置中心: [定位规则模块方案.md](../../定位规则模块方案.md)
- 设备地图模块: [设备地图模块方案.md](../../设备地图模块方案.md)
- 旧 spec (已 deprecate): [2026-05-29-location-engine-stage2-backend-design.md](2026-05-29-location-engine-stage2-backend-design.md)
- Spec B/C: 待 brainstorming

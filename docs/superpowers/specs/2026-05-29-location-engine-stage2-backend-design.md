> ⚠️ **DEPRECATED (2026-05-29 晚)**: 本 spec 已被 [2026-05-29-location-service-platform-spec-a-foundation.md](2026-05-29-location-service-platform-spec-a-foundation.md) (v2) 替代. 原 spec 范围窄 (只 P1 + nearest_beacon, 无 LocationRule 配置中心, 无三级降级算法). v2 拆 3 spec 串行实施 (A 底盘+配置+简易引擎 / B 终端接入对接 / C 算法升级). 旧 spec/plan 未实施, 推翻成本为 0. 保留作历史参考.

---

# 定位引擎阶段 2 后端设计 (Spec)

**spec id**: 2026-05-29-location-engine-stage2-backend-design
**作者**: brainstorming 2026-05-29
**触发**: [project_location_engine_planning](../../../memory/project_location_engine_planning.md) 阶段 2 入口
**前置**: 阶段 1 v2 沉浸式重构 ✅ (`867402b` RTP + `b935bd1` HT)
**关联**: [project_device_data_platform](../../../memory/project_device_data_platform.md) DDP S0-S4 ✅

---

## §0 决策摘要 (用户已签字)

### 核心决策 D1-D6

| # | 决策 | 选项 | 关键约束 |
|---|---|---|---|
| **D1** | 数据模型 | **B** Timescale 双表 | `device_positions_ts` (hypertable) + `device_position_current` (UPSERT 快照) |
| **D2** | 推流通道 | **B** 1Hz daemon | `position_broadcaster` 仿 [telemetry_broadcaster](../../../app/services/telemetry_broadcaster.py) + 复用 [sse_hub](../../../app/services/sse_hub.py) |
| **D3** | Ingest 协议 | **A** 收窄单入口 | `POST /api/talkie-reports` 协议 0 改；P2 新 endpoint 留未来 spec |
| **D4** | Mock 推流 | **A** docker service | compose `profile=mock`，独立进程走真 ingest |
| **D5** | 算法范围 | **nearest_beacon_v1 only** | P1 单点信标定位；P2 `trilateration_v2` 留未来 spec |
| **D6** | 区域统计 | **A** 实时 SQL | `GET /api/projects/{pid}/areas/{aid}/positions/stats` |

### 中台架构原则 Q1-Q3 (跨决策, 落 §2)

- **Q1** 数据源解耦 — 所有上游通过 Adapter 接入，`PositionObservation` 中间表达携带 source 元数据
- **Q2** 能力声明 + Strategy 自适应 — `devices.positioning_capability` 字段 + Engine 按 obs 数据现状路由 strategy
- **Q3** 中台平级 — 定位中台跟 DDP 物理对称，ingest 不串联，cross-facade 读允许

### 物理代码组织 (隐含决策)

新建 [app/positioning/](../../../app/positioning/) 子包，分 5 层 (adapters / engine / storage / broadcaster / observability)。后续 P2 路径 plug-in 不破坏现有调用。

---

## §1 目标与原则

### 1.1 目标

把"位置"作为独立数据中台落地，跟 DDP 平级：
1. 让前端 `services/positions/http.js` 的 6 个 endpoint + 3 个 SSE 事件**有真实后端**
2. PNR2000 (P1) 单点信标定位**真实可用**，区域/楼层级精度
3. 给 P2 (PNR2100 + 终端接入模块) 留扩展骨架，不预判接口细节
4. 跟 DDP 共享主数据 (devices/areas/floors)，不串联 ingest 链

### 1.2 原则

- **outside-in**：契约已在前端 [types.js](../../../frontend/src/services/positions/types.js) + [http.js](../../../frontend/src/services/positions/http.js) 钉死，后端反推实现
- **YAGNI**：阶段 2 只做 P1 单点 + 1 个策略，不做 RSSI 三角定位接口预留
- **中台化**：Adapter / Engine / Storage / Broadcaster 物理隔离，可演化为独立服务
- **故障隔离**：定位中台跟 DDP 互不为前置依赖
- **零边缘改动**：D3 收窄后，PNR2000 边缘驱动**协议 0 改**

### 1.3 不在范围

- **P2 路径**：PNR2100 + 终端接入模块的接口设计 + 多信标 RSSI 三角定位算法。备注："终端接入模块对接平台后还要有一层处理才能对接到前端展示" — 留独立 spec
- 前端代码改动 (阶段 1 v2 沉浸式重构已完成, 包括 contract types/http/mock)
- Redis pub-sub (单 worker 阶段不需要, 留 v1+)
- 算法 v2/v3 (trilateration / WiFi-RTT / UWB) — 占位接口都**不预留**, 真实需求来时设计
- DDP 内部演化 (alarm_facade/device_facade/... 不动)
- 阶段 1 sprint S4.x / F1-F5 (前端 UX 后续 ticket)

---

## §2 定位中台架构原则 (Q1/Q2/Q3 共识)

### 2.1 Q1: 数据源解耦 (Adapter 层 + meta 标签)

每个数据源**一个 Adapter 类**，输出统一 `PositionObservation` 中间表达：

```python
@dataclass
class PositionObservation:
    device_id: int
    device_code: str
    ts: datetime
    beacons: list[BeaconObservation]          # 0~N 个蓝牙信标
    gps: GpsObservation | None = None
    battery: int | None = None
    meta: ObservationMeta                     # 强制贴源标签
    raw: dict | None = None                   # 原始 payload 存档

@dataclass
class ObservationMeta:
    source_adapter: str                       # 'talkie_p1' / 'terminal_p2' / ...
    source_endpoint: str                      # '/api/talkie-reports' / ...
    source_message_id: str                    # uuid, 全链路追溯
    received_at: datetime
```

**Adapter 注册表**:

| Adapter 类 | 接什么 | 输出特征 |
|---|---|---|
| `TalkieP1Adapter` | `POST /api/talkie-reports` payload (信道机/PNR2000) | beacons=[1 个, rssi=None], gps=可选 (lng/lat 顶级字段) |
| `TerminalP2Adapter` (未来) | `POST /api/positions/ingest` payload | beacons=[N 个 + rssi], gps=有 |

**好处**：
- 数据源链路在 `meta.source_*` 全程可追溯，出问题秒定位到上报通道
- 阶段 2 只实现 `TalkieP1Adapter`，P2/其他源来时 plug-in
- 同源协议升级 (例: 信道机驱动 v2) 只改对应 Adapter

### 2.2 Q2: 能力声明 + Strategy 自适应 (双轨)

#### 数据层: `devices.positioning_capability` 字段

设备规格属性，入库/配对时声明，不动态变化：

| 取值 | 含义 | 示例 |
|---|---|---|
| `single_beacon` | 仅支持单蓝牙信标 | PNR2000 |
| `multi_beacon_rssi` | 多信标 + RSSI (无 GPS) | 部分 PNR2100 |
| `gps` | 仅 GPS (无信标) | 户外巡更 |
| `fusion` | 多源融合 (多信标 + RSSI + GPS) | 高规终端 |
| `static` | 静态固定位置 (信标本身) | BLE Beacon, 定位天线 |
| `NULL` | 未声明 → unknown 处理 | 老设备未配对 |

#### 算法层: Strategy 路由按实际 obs 数据

```python
class PositioningEngine:
    def locate(self, obs: PositionObservation, device: Device) -> DevicePosition:
        capability = device.positioning_capability   # 上界

        # 实际 obs 数据现状优先 (下界)
        if obs.has_multi_beacon_with_rssi():
            raise NotImplementedError('trilateration_v2 留 P2 spec')
        if obs.has_any_beacon():
            return NearestBeaconV1().locate(obs)          # 阶段 2 ⭐
        if obs.has_gps():
            return GpsPassthrough().locate(obs)           # 阶段 2

        # obs 不足 → 看能力兜底
        if capability == 'static':
            return StaticFromDeviceMaster().locate(device) # 静态信标本身

        return Unknown(reason='no_observation_data',
                       capability=capability)
```

#### 为什么双轨

- **能力声明 = 上界** (规格): PNR2100 在地下室收不到 GPS，能力 fusion 但实际只能 nearest_beacon — Strategy 降级
- **数据现状 = 下界** (运行时): 能力允许但数据不够，自动降级到能算的策略
- **能力字段还能给 SQL 用** ("项目里有多少 fusion 能力设备" / "PNR2000 在线数")

阶段 2 **不实现** `trilateration_v2`，但 `positioning_capability` 字段**先加好** migration，PNR2000 默认 `single_beacon`。

### 2.3 Q3: 中台平级 (跟 DDP 对称, 不串联 ingest)

#### 事实确认: 网关侧已分流

边缘网关 (`role_required('edge_gateway')`) 当前 ingest endpoints (~8 个)，每种业务数据走自己 endpoint：

| Endpoint | 业务 | 后端走向 |
|---|---|---|
| `POST /api/talkie-reports` | 对讲机位置/电量 (P1) | 写 [talkie_reports](../../../app/routes/talkie_reports.py) 表 |
| `POST /api/alarms/batch` | 告警批量 | → DDP `alarm_facade` |
| `POST /api/recordings` | 录音 | 录音表 |
| `POST /api/edge/channel-machine-health` | 信道机健康 | 健康表 |
| `POST /api/comm-logs/batch` | 通信日志 | 日志表 |
| `POST /api/devices` / `PATCH .../by-code/<code>` | 设备注册/状态 | DDP `device_facade` |
| `POST /api/devices/by-code/<code>/params` | 参数上报 | telemetry + **B10 即时触发告警** |
| `POST /api/edge-rejected-attempts/batch` | 拒接尝试 | 拒接表 |

#### 关系: 物理对称, 不串联

```
                  ┌─────────────────────────────────────┐
                  │ POST /api/talkie-reports             │
                  │ (handler, 并行分流)                   │
                  └─────────────────────────────────────┘
                                ↓ ↓
        ┌───────────────────────┘ └──────────────────────────┐
        ↓                                                      ↓
┌─────────────────┐                              ┌─────────────────────┐
│ DDP 数据中台      │                              │ 定位引擎中台          │
│ (read-side)     │                              │ (write+read 全栈)    │
├─────────────────┤                              ├─────────────────────┤
│ device_facade   │                              │ adapters/             │
│ alarm_facade    │                              │ engine/strategies/    │
│ personnel_facade│                              │ storage/              │
│                 │                              │ broadcaster/          │
│ 处理:            │                              │ 处理:                  │
│ - device 主数据  │                              │ - 信标 ID → 位置算法   │
│ - battery 写遥测 │                              │ - 写 position 表       │
│ - 触发参数告警    │                              │ - 推流 SSE              │
└─────────────────┘                              └─────────────────────┘
        ↑                                                      ↑
        │  Cross-facade 读 (允许, DDP 文化)                     │
        └────────────────────────────────────────────────────┘
        例: 定位中台读 devices.indoor_pos_* 拿信标静态位置
        例: 告警中台读 定位中台 snapshot 渲染告警位置
```

#### 关键边界

- **共享主数据**: `devices` / `areas` / `floors` 表 — 两个中台都读
- **写路径独立**: ingest handler 并行分流，DDP 写 `device_telemetry_ts`，定位中台写 `device_position_current/ts`
- **不互为前置依赖**: DDP 挂了不影响定位推流，反之亦然 — 故障隔离
- **Cross-facade 读允许**: 定位中台读 `devices.positioning_capability/indoor_pos_*`；告警中台/项目总览读定位中台 `getSnapshot/getAreaStats`

#### 为什么不走"DDP → 定位中台"

1. DDP 不是 ingest 总线，是 read facade
2. 位置数据跟"设备健康"性质不同，硬塞 DDP 扩大其边界违反单一职责
3. 延迟敏感: 1Hz 推流要求 ingest → broadcaster 链路尽可能短
4. 未来真有"统一事件总线"需求，那时两个中台对称重构，不是现在硬接

---

## §3 数据模型 (D1)

### 3.1 `device_positions_ts` (Timescale hypertable, 时序追加)

```sql
CREATE TABLE device_positions_ts (
  ts                    TIMESTAMPTZ      NOT NULL,
  device_id             INT              NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
  project_id            INT              NULL,                          -- 冗余加速 by-project 查询
  mode                  TEXT             NOT NULL,                      -- outdoor/indoor/static/unknown
  source                TEXT             NOT NULL,                      -- engine_v1_nearest_beacon/gps_passthrough/static/unknown
  accuracy_m            REAL             NULL,                          -- v1: 5.0 (信标覆盖半径估值)
  -- outdoor
  lng                   DOUBLE PRECISION NULL,
  lat                   DOUBLE PRECISION NULL,
  -- indoor
  area_id               INT              NULL REFERENCES areas(id) ON DELETE SET NULL,
  floor_id              INT              NULL REFERENCES floors(id) ON DELETE SET NULL,
  indoor_x              REAL             NULL,                          -- 米, 楼层图原点
  indoor_y              REAL             NULL,
  nearest_beacon_id     INT              NULL REFERENCES devices(id) ON DELETE SET NULL,
  -- 算法元数据
  algo_metadata         JSONB            NULL                           -- 留 P2 算法用 (anchor_rssi 数组等)
);

SELECT create_hypertable('device_positions_ts', 'ts', chunk_time_interval => INTERVAL '1 day');

CREATE INDEX ix_dpts_device_ts ON device_positions_ts (device_id, ts DESC);
CREATE INDEX ix_dpts_project_ts ON device_positions_ts (project_id, ts DESC);

-- retention: 默认 90 天 (后续按需调)
SELECT add_retention_policy('device_positions_ts', INTERVAL '90 days');
```

### 3.2 `device_position_current` (普通表, 1 row/device, UPSERT 快照)

```sql
CREATE TABLE device_position_current (
  device_id             INT              PRIMARY KEY REFERENCES devices(id) ON DELETE CASCADE,
  project_id            INT              NULL,
  ts                    TIMESTAMPTZ      NOT NULL,                      -- 最新一帧 ts
  mode                  TEXT             NOT NULL,
  source                TEXT             NOT NULL,
  accuracy_m            REAL             NULL,
  -- outdoor
  lng                   DOUBLE PRECISION NULL,
  lat                   DOUBLE PRECISION NULL,
  -- indoor
  area_id               INT              NULL REFERENCES areas(id) ON DELETE SET NULL,
  floor_id              INT              NULL REFERENCES floors(id) ON DELETE SET NULL,
  indoor_x              REAL             NULL,
  indoor_y              REAL             NULL,
  nearest_beacon_id     INT              NULL REFERENCES devices(id) ON DELETE SET NULL,
  algo_metadata         JSONB            NULL,
  -- broadcaster 维护
  last_update_at        TIMESTAMPTZ      NOT NULL DEFAULT now(),
  is_stale              BOOLEAN          NOT NULL DEFAULT false
);

CREATE INDEX ix_dpc_project_area ON device_position_current (project_id, area_id);
CREATE INDEX ix_dpc_project_floor ON device_position_current (project_id, floor_id);
CREATE INDEX ix_dpc_project_mode ON device_position_current (project_id, mode);
```

### 3.3 `devices` 表新增字段

```sql
ALTER TABLE devices ADD COLUMN positioning_capability TEXT NULL;
-- 取值枚举: single_beacon / multi_beacon_rssi / gps / fusion / static / NULL
COMMENT ON COLUMN devices.positioning_capability IS
  '设备定位能力声明 (规格属性). PNR2000=single_beacon, 信标自身=static. NULL=未声明.';

-- 数据回填 (S1 migration 一次性):
-- 1) BLE 信标设备 → static
UPDATE devices SET positioning_capability = 'static'
  WHERE product_type_id IN (SELECT id FROM product_types WHERE name LIKE '%BLE%' OR name LIKE '%信标%' OR name LIKE '%beacon%');
-- 2) PNR2000 → single_beacon (按 product_type_name 匹配, 具体规则 S1 实施时核)
UPDATE devices SET positioning_capability = 'single_beacon'
  WHERE product_type_id IN (SELECT id FROM product_types WHERE name LIKE '%PNR2000%');
-- 3) 其他保持 NULL
```

### 3.4 跟前端 `DevicePosition` (types.js) 的字段映射

| 前端字段 (DevicePosition) | 后端列 (device_position_current) |
|---|---|
| `device_id` | `device_id` |
| `mode` | `mode` |
| `ts` | `ts` (ISO 字符串化输出) |
| `outdoor.lng / .lat` | `lng / lat` |
| `indoor.area_id` | `area_id` |
| `indoor.area_name` | JOIN `areas.name` |
| `indoor.floor_id` | `floor_id` |
| `indoor.floor_label` | JOIN `floors.label` |
| `indoor.x / .y` | `indoor_x / indoor_y` |
| `indoor.nearest_beacon_id` | `nearest_beacon_id` |
| `indoor.nearest_beacon_name` | JOIN `devices.name` (via nearest_beacon_id) |
| `indoor.distance_to_beacon_m` | v1 固定 0 (设备贴在信标上); 未来填实际值 |
| `source` | `source` |
| `is_stale` | `is_stale` |

---

## §4 Ingest 与 Adapter 层 (D3 + Q1)

### 4.1 Ingest 入口 (D3 收窄: 单入口)

阶段 2 **只有一个 ingest 入口**: 现有 `POST /api/talkie-reports`，协议**0 改**。

P2 路径 (`POST /api/positions/ingest`) 留独立 spec。

### 4.2 Handler 改造 (talkie_reports.py)

```python
# app/routes/talkie_reports.py POST handler (现有, 增量改造)

@bp.route('/api/talkie-reports', methods=['POST'])
@role_required('admin', 'service', 'fire', 'operator', 'edge_gateway')
@log_edge_inbound
def create_talkie_report():
    data = request.get_json(silent=True) or {}
    items = data.get('items') if 'items' in data else [data]

    # ── 现有路径不动 ──
    created_ids = []
    for item in items:
        # ... 现有写 TalkieReport 表逻辑 ...
        created_ids.append(tr.id)
    db.session.commit()

    # ── 新增: 调定位中台 (D5 + Q1 + Q3) ──
    from app.positioning import pipeline
    from app.positioning.adapters.talkie_p1 import TalkieP1Adapter
    adapter = TalkieP1Adapter()
    for item in items:
        try:
            obs = adapter.to_observation(item)            # P1 payload → PositionObservation
            if obs is not None:
                pipeline.process(obs)                     # → Engine → Storage
        except Exception as e:
            logger.warning('positioning pipeline error (non-fatal): %s', e)
            # 不阻塞 ingest 响应; 老路径数据已落库

    return jsonify({'created': len(created_ids), 'ids': created_ids}), 201
```

**关键约束**:
- 定位中台**不阻塞** ingest 响应 (try/except 包裹, 记 log warn)
- 老路径写 TalkieReport 表先 commit, 再调定位中台
- pipeline 内部异步化 (S3 决定是否抽线程), 阶段 2 同步调即可 (估 <20ms)

### 4.3 TalkieP1Adapter 实现

```python
# app/positioning/adapters/talkie_p1.py

import uuid
from datetime import datetime, timezone
from app.positioning.engine.observation import PositionObservation, BeaconObservation, GpsObservation, ObservationMeta
from app.models import Device

class TalkieP1Adapter:
    """信道机/PNR2000 上报 → PositionObservation."""

    SOURCE_ADAPTER = 'talkie_p1'
    SOURCE_ENDPOINT = '/api/talkie-reports'

    def to_observation(self, payload: dict) -> PositionObservation | None:
        device_code = payload.get('device_code')
        if not device_code:
            return None
        device = Device.query.filter_by(device_code=device_code).first()
        if not device:
            return None     # 设备未配对, log warn 但不报错 (R6)

        # 蓝牙信标 (raw.blueTooth)
        raw = payload.get('raw') or payload
        beacon_code = raw.get('blueTooth')                 # 例 "2A31000148"
        beacons = []
        if beacon_code:
            beacons.append(BeaconObservation(beacon_code=beacon_code, rssi=None))

        # GPS (顶级 lng/lat, P1 基本为 NULL)
        gps = None
        if payload.get('lng') is not None and payload.get('lat') is not None:
            gps = GpsObservation(lng=payload['lng'], lat=payload['lat'], accuracy_m=None)

        # ts: payload.reported_at | now
        ts = _parse_reported_at(payload.get('reported_at')) or datetime.now(timezone.utc)

        return PositionObservation(
            device_id=device.id,
            device_code=device_code,
            ts=ts,
            beacons=beacons,
            gps=gps,
            battery=payload.get('battery'),
            meta=ObservationMeta(
                source_adapter=self.SOURCE_ADAPTER,
                source_endpoint=self.SOURCE_ENDPOINT,
                source_message_id=str(uuid.uuid4()),
                received_at=datetime.now(timezone.utc),
            ),
            raw=payload,
        )
```

### 4.4 Adapter 抽象基类 (留 P2 扩展)

```python
# app/positioning/adapters/base.py

from abc import ABC, abstractmethod

class BaseAdapter(ABC):
    SOURCE_ADAPTER: str
    SOURCE_ENDPOINT: str

    @abstractmethod
    def to_observation(self, payload: dict) -> 'PositionObservation | None':
        ...
```

P2 来时新增 `app/positioning/adapters/terminal_p2.py` 继承 `BaseAdapter`，**核心模块 0 改**。

---

## §5 算法引擎 (D5 + Q2)

### 5.1 PositioningEngine 协调器

```python
# app/positioning/engine/pipeline.py

import logging
from app.models import Device
from app.positioning.engine.observation import PositionObservation
from app.positioning.engine.result import DevicePosition
from app.positioning.engine.strategies import (
    NearestBeaconV1, GpsPassthrough, StaticFromDeviceMaster, Unknown
)
from app.positioning.storage import current_repo, ts_repo
from app.positioning.observability import log_frame

logger = logging.getLogger(__name__)

class PositioningEngine:
    def __init__(self):
        self.nearest_beacon = NearestBeaconV1()
        self.gps_passthrough = GpsPassthrough()
        self.static = StaticFromDeviceMaster()

    def locate(self, obs: PositionObservation, device: Device) -> DevicePosition:
        capability = device.positioning_capability

        # 1) 数据现状优先 (下界)
        if obs.has_multi_beacon_with_rssi():
            raise NotImplementedError('trilateration_v2 留 P2 spec')
        if obs.has_any_beacon():
            return self.nearest_beacon.locate(obs)
        if obs.has_gps():
            return self.gps_passthrough.locate(obs)

        # 2) 能力兜底 (上界)
        if capability == 'static':
            return self.static.locate(device)

        return Unknown(reason='no_observation_data', capability=capability)


_engine = PositioningEngine()

def process(obs: PositionObservation) -> None:
    """对外入口 — 协调器: locate → persist → log."""
    device = Device.query.get(obs.device_id)
    if device is None:
        logger.warning('positioning: device_id=%s not found', obs.device_id)
        return
    pos = _engine.locate(obs, device)
    current_repo.upsert(pos)
    ts_repo.insert(pos)
    log_frame(obs, pos)
```

### 5.2 NearestBeaconV1 策略 (阶段 2 主力)

```python
# app/positioning/engine/strategies/nearest_beacon_v1.py

from app.positioning.engine.result import DevicePosition, IndoorPosition, OutdoorPosition
from app.models import Device

class NearestBeaconV1:
    """单点信标 → 设备位置 = 信标静态位置.

    精度: 信标级 (5m 估值, 用 accuracy_m 表达).
    适用: PNR2000 上报 raw.blueTooth 单信标.
    """

    SOURCE = 'engine_v1_nearest_beacon'
    DEFAULT_ACCURACY_M = 5.0

    def locate(self, obs) -> DevicePosition:
        # 取第一个信标 (P1 永远只有 1 个)
        beacon_code = obs.beacons[0].beacon_code

        # SQL 关联 devices 表查信标静态位置
        beacon = Device.query.filter_by(device_code=beacon_code).first()
        if beacon is None:
            return DevicePosition(
                device_id=obs.device_id, ts=obs.ts, mode='unknown',
                source=self.SOURCE, is_stale=False,
                algo_metadata={'reason': 'beacon_not_found', 'beacon_code': beacon_code},
            )

        # 信标必须是 static + 有 indoor 位置才能定位
        has_indoor = (beacon.area_id and beacon.floor_id
                      and beacon.indoor_pos_x is not None and beacon.indoor_pos_y is not None)
        has_outdoor = beacon.lng is not None and beacon.lat is not None

        if has_indoor:
            return DevicePosition(
                device_id=obs.device_id, ts=obs.ts, mode='indoor',
                source=self.SOURCE,
                accuracy_m=self.DEFAULT_ACCURACY_M,
                is_stale=False,
                indoor=IndoorPosition(
                    area_id=beacon.area_id,
                    floor_id=beacon.floor_id,
                    x=beacon.indoor_pos_x,
                    y=beacon.indoor_pos_y,
                    nearest_beacon_id=beacon.id,
                    distance_to_beacon_m=0.0,             # v1: 贴在信标上
                ),
                algo_metadata={'beacon_code': beacon_code},
            )

        if has_outdoor:
            return DevicePosition(
                device_id=obs.device_id, ts=obs.ts, mode='outdoor',
                source=self.SOURCE,
                accuracy_m=self.DEFAULT_ACCURACY_M,
                is_stale=False,
                outdoor=OutdoorPosition(lng=beacon.lng, lat=beacon.lat),
                algo_metadata={'beacon_code': beacon_code},
            )

        # 信标无任何位置数据 → unknown
        return DevicePosition(
            device_id=obs.device_id, ts=obs.ts, mode='unknown',
            source=self.SOURCE, is_stale=False,
            algo_metadata={'reason': 'beacon_no_position', 'beacon_id': beacon.id},
        )
```

### 5.3 GpsPassthrough 策略

```python
class GpsPassthrough:
    SOURCE = 'gps_passthrough'

    def locate(self, obs) -> DevicePosition:
        return DevicePosition(
            device_id=obs.device_id, ts=obs.ts, mode='outdoor',
            source=self.SOURCE,
            accuracy_m=obs.gps.accuracy_m,
            is_stale=False,
            outdoor=OutdoorPosition(lng=obs.gps.lng, lat=obs.gps.lat),
        )
```

### 5.4 StaticFromDeviceMaster 策略

```python
class StaticFromDeviceMaster:
    """设备本身是静态的 (信标 / 固定天线), 位置取自 devices.indoor_pos_*.

    适用: devices.positioning_capability='static' 的设备 (本身就是信标 / 定位天线 / 固定设施),
    上报无 beacons 也无 gps 时, 按其主数据填位置.
    """
    SOURCE = 'static'

    def locate(self, device) -> DevicePosition:
        has_indoor = (device.area_id and device.floor_id
                      and device.indoor_pos_x is not None and device.indoor_pos_y is not None)
        if has_indoor:
            return DevicePosition(
                device_id=device.id, ts=datetime.now(timezone.utc), mode='static',
                source=self.SOURCE, accuracy_m=0.0, is_stale=False,
                indoor=IndoorPosition(
                    area_id=device.area_id, floor_id=device.floor_id,
                    x=device.indoor_pos_x, y=device.indoor_pos_y,
                    nearest_beacon_id=device.id, distance_to_beacon_m=0.0,
                ),
            )
        if device.lng is not None and device.lat is not None:
            return DevicePosition(
                device_id=device.id, ts=datetime.now(timezone.utc), mode='static',
                source=self.SOURCE, accuracy_m=0.0, is_stale=False,
                outdoor=OutdoorPosition(lng=device.lng, lat=device.lat),
            )
        return DevicePosition(
            device_id=device.id, ts=datetime.now(timezone.utc), mode='unknown',
            source=self.SOURCE, is_stale=True,
            algo_metadata={'reason': 'static_device_no_master_position'},
        )
```

### 5.5 Unknown 占位

```python
@dataclass
class Unknown:
    reason: str
    capability: str | None = None
    # 输出 DevicePosition(mode='unknown', is_stale=True, ...)
```

---

## §6 持久化 (Storage 层)

### 6.1 current_repo (UPSERT 快照)

```python
# app/positioning/storage/current_repo.py

from sqlalchemy.dialects.postgresql import insert
from app.extensions import db
from app.models.position import DevicePositionCurrent

def upsert(pos: DevicePosition) -> None:
    row = pos.to_db_row()                     # 字典: device_id/ts/mode/source/.../last_update_at=now()
    stmt = insert(DevicePositionCurrent).values(**row)
    stmt = stmt.on_conflict_do_update(
        index_elements=['device_id'],
        set_={**row, 'last_update_at': db.func.now(), 'is_stale': False},
    )
    db.session.execute(stmt)
    db.session.commit()
```

### 6.2 ts_repo (时序追加)

```python
# app/positioning/storage/ts_repo.py

def insert(pos: DevicePosition) -> None:
    row = pos.to_db_row()
    obj = DevicePositionTs(**row)
    db.session.add(obj)
    db.session.commit()
```

### 6.3 SQLAlchemy Models

```python
# app/models/position.py (新建)

class DevicePositionCurrent(db.Model):
    __tablename__ = 'device_position_current'
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='CASCADE'), primary_key=True)
    project_id = db.Column(db.Integer, nullable=True, index=True)
    ts = db.Column(db.DateTime(timezone=True), nullable=False)
    mode = db.Column(db.String(16), nullable=False)
    source = db.Column(db.String(64), nullable=False)
    accuracy_m = db.Column(db.Float, nullable=True)
    lng = db.Column(db.Float, nullable=True)
    lat = db.Column(db.Float, nullable=True)
    area_id = db.Column(db.Integer, db.ForeignKey('areas.id', ondelete='SET NULL'), nullable=True)
    floor_id = db.Column(db.Integer, db.ForeignKey('floors.id', ondelete='SET NULL'), nullable=True)
    indoor_x = db.Column(db.Float, nullable=True)
    indoor_y = db.Column(db.Float, nullable=True)
    nearest_beacon_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='SET NULL'), nullable=True)
    algo_metadata = db.Column(db.JSON, nullable=True)
    last_update_at = db.Column(db.DateTime(timezone=True), default=db.func.now(), nullable=False)
    is_stale = db.Column(db.Boolean, default=False, nullable=False)

class DevicePositionTs(db.Model):
    __tablename__ = 'device_positions_ts'
    # Timescale hypertable 不显式声明 PK, SQLAlchemy 用 __mapper_args__ 指定逻辑 PK 以便 ORM 工作
    __mapper_args__ = {'primary_key': ['device_id', 'ts']}

    ts = db.Column(db.DateTime(timezone=True), nullable=False)
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='CASCADE'), nullable=False)
    project_id = db.Column(db.Integer, nullable=True, index=True)
    mode = db.Column(db.String(16), nullable=False)
    source = db.Column(db.String(64), nullable=False)
    accuracy_m = db.Column(db.Float, nullable=True)
    lng = db.Column(db.Float, nullable=True)
    lat = db.Column(db.Float, nullable=True)
    area_id = db.Column(db.Integer, db.ForeignKey('areas.id', ondelete='SET NULL'), nullable=True)
    floor_id = db.Column(db.Integer, db.ForeignKey('floors.id', ondelete='SET NULL'), nullable=True)
    indoor_x = db.Column(db.Float, nullable=True)
    indoor_y = db.Column(db.Float, nullable=True)
    nearest_beacon_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='SET NULL'), nullable=True)
    algo_metadata = db.Column(db.JSON, nullable=True)
```

### 6.4 事务边界

- `upsert` 和 `insert` 各自 commit (短事务)
- 出错 rollback + log，不影响 ingest 响应路径
- DB 连接复用 Flask app.session (同进程)

---

## §7 推流通道 (D2)

### 7.1 position_broadcaster (1Hz daemon, 仿 telemetry_broadcaster)

```python
# app/positioning/broadcaster/position_broadcaster.py

import json
import threading
import time
import logging
from datetime import datetime, timezone, timedelta
from app.services.sse_hub import hub

logger = logging.getLogger(__name__)

STALE_THRESHOLD_S = 30

class _PositionBroadcaster:
    def __init__(self):
        self._app = None
        self._thread = None
        self._last_frame_by_device = {}       # cache for diff
        self._lost_pushed = set()             # 已推 lost 的 device, 避免重复

    def ensure_started(self, app):
        if self._app is None:
            self._app = app
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._loop, daemon=True, name='position-broadcaster')
        self._thread.start()

    def _loop(self):
        while True:
            time.sleep(1.0)
            if self._app is None:
                continue
            try:
                with self._app.app_context():
                    self._tick()
            except Exception as e:
                logger.error('position_broadcaster tick error: %s', e)

    def _tick(self):
        from app.models.position import DevicePositionCurrent
        # 拉全部活跃设备 (按 project_id 分组推送)
        now = datetime.now(timezone.utc)
        stale_cutoff = now - timedelta(seconds=STALE_THRESHOLD_S)

        rows = DevicePositionCurrent.query.all()
        per_project = {}
        for row in rows:
            pid = row.project_id
            if pid is None:
                continue
            per_project.setdefault(pid, []).append(row)

        for pid, devices in per_project.items():
            # 1) Diff: 跟上一帧比, 只推变化
            update_items = []
            lost_items = []
            for row in devices:
                key = row.device_id
                last = self._last_frame_by_device.get(key)
                current_frame = _row_to_dict(row)
                if last != current_frame:
                    update_items.append(current_frame)
                    self._last_frame_by_device[key] = current_frame

                # 2) Stale 检测
                if row.last_update_at < stale_cutoff and key not in self._lost_pushed:
                    lost_items.append({
                        'device_id': row.device_id,
                        'last_known': current_frame,
                    })
                    self._lost_pushed.add(key)
                elif row.last_update_at >= stale_cutoff and key in self._lost_pushed:
                    self._lost_pushed.discard(key)        # 恢复 → 移出 lost 集

            # 3) Publish
            if update_items:
                hub.publish(pid, 'position_update',
                            {'ts': now.isoformat(), 'items': update_items})
            for lost in lost_items:
                hub.publish(pid, 'position_lost',
                            {'ts': now.isoformat(), **lost})

_singleton = _PositionBroadcaster()

def get_position_broadcaster():
    return _singleton
```

### 7.2 启动时机

```python
# app/__init__.py (现有 create_app 最末尾, 跟 telemetry_broadcaster 同位置)

from app.positioning.broadcaster.position_broadcaster import get_position_broadcaster
get_position_broadcaster().ensure_started(app)
```

### 7.3 复用 sse_hub (Q3 中台对称)

- 走现有 [sse_hub.publish](../../../app/services/sse_hub.py) — by-project channel
- 事件名 `position_update` / `position_lost` 必须**先注册** [event_registry](../../../app/services/event_registry.py) (DDP-S3 加固)
- keepalive 走 sse_hub 现有 SSE comment 心跳

### 7.4 event_registry 注册

```python
# app/services/event_registry.py 加 (DDP-S3 校验机制)

EVENT_REGISTRY['position_update'] = {
    'required_fields': ['ts', 'items'],
    'description': '定位中台 1Hz 推送, 仅 diff 设备',
}
EVENT_REGISTRY['position_lost'] = {
    'required_fields': ['ts', 'device_id', 'last_known'],
    'description': '设备 last_update_at > 30s 时推送',
}
```

### 7.5 SSE 路由 (前端 contract 对接)

```python
# app/routes/positions.py (新建)

@bp.route('/api/projects/<int:pid>/positions/stream', methods=['GET'])
@login_required_sse_token                                # 复用 JWT-via-query token 套路
def stream_positions(pid):
    return Response(
        stream_with_context(_sse_generator(pid)),
        mimetype='text/event-stream',
        headers={'X-Accel-Buffering': 'no'},
    )

def _sse_generator(pid):
    q = hub.subscribe(pid)
    try:
        yield 'event: hello\ndata: {}\n\n'
        while True:
            try:
                msg = q.get(timeout=15.0)                # ms.format 见 sse_hub.publish payload
                # sse_hub.publish 已包好 type/data/ts, 这里转 SSE event
                payload = json.loads(msg)
                yield f"event: {payload['type']}\ndata: {json.dumps(payload['data'])}\n\n"
            except queue.Empty:
                yield ': keepalive\n\n'
    finally:
        hub.unsubscribe(pid, q)
```

---

## §8 API 契约 (含 D6)

### 8.1 七个 endpoint 实现

| Endpoint | 数据源 | 实现要点 |
|---|---|---|
| `GET /api/devices/{id}/position` | `device_position_current` | 单 PK 索引扫描 + JOIN areas/floors/beacon 拼字段 |
| `GET /api/projects/{pid}/positions/snapshot` | `device_position_current` | WHERE project_id=? + filter (area_id/floor_id/mode) |
| `GET /api/projects/{pid}/positions/stream` | sse_hub via broadcaster | §7.5 |
| `GET /api/devices/{id}/trajectory` | `device_positions_ts` | WHERE device_id=? AND ts BETWEEN ? AND ? ORDER BY ts |
| `GET /api/projects/{pid}/trajectories/batch` | `device_positions_ts` | device_ids 批量 IN + 同条件 |
| `GET /api/projects/{pid}/positions/stats` | `device_position_current` 聚合 | COUNT/GROUP BY mode/area/floor |
| `GET /api/projects/{pid}/areas/{aid}/positions/stats` | `device_position_current` 聚合 | 同上 + area_id 过滤 |

### 8.2 Snapshot 响应 schema (匹配前端 types.js)

```json
{
  "ts": "2026-05-29T10:00:00Z",
  "items": [
    {
      "device_id": 123,
      "mode": "indoor",
      "ts": "2026-05-29T09:59:58Z",
      "source": "engine_v1_nearest_beacon",
      "is_stale": false,
      "indoor": {
        "area_id": 5,
        "area_name": "1号楼",
        "floor_id": 12,
        "floor_label": "3F",
        "x": 12.5,
        "y": 8.0,
        "nearest_beacon_id": 42,
        "nearest_beacon_name": "BLE_B05",
        "distance_to_beacon_m": 0.0
      }
    },
    ...
  ],
  "total": 23
}
```

### 8.3 Trajectory 响应 schema

```json
{
  "device_id": 123,
  "start": "2026-05-29T08:00:00Z",
  "end":   "2026-05-29T10:00:00Z",
  "points": [
    {"ts": "...", "mode": "indoor", "indoor": {...}},
    {"ts": "...", "mode": "outdoor", "outdoor": {...}},
    ...
  ],
  "stats": {
    "total_distance_m": 245.3,        // 阶段 2: 简化算法 (相邻点欧氏距离总和)
    "total_duration_s": 7200,
    "floor_switches": 3,
    "area_dwell_top": [{"area_id": 5, "area_name": "1号楼", "duration_s": 3200}, ...],
    "avg_speed_mps": 0.034,
    "max_speed_mps": 1.2
  },
  "stops": [
    {"start_ts": "...", "end_ts": "...", "duration_s": 600, "mode": "indoor", "indoor": {...}}
  ]
}
```

**统计字段计算**:
- `total_distance_m` 简化: 相邻 indoor 点欧氏距离 + 相邻 outdoor 点 haversine (跨 mode 段不算)
- `stops` 定义: 连续 N 点位置变化 < 1m 持续 > 60s
- 阶段 2 不优化, 直接 SQL + Python 计算; 性能瓶颈留 v1+

### 8.4 Stats 响应 schema (D6)

```json
{
  "project_id": 5,
  "area_id": 5,                                // 仅 area-scoped 端点有
  "area_name": "1号楼",
  "device_count_in_scope": 23,
  "device_by_floor": [
    {"floor_id": 12, "floor_label": "3F", "count": 8},
    {"floor_id": 11, "floor_label": "2F", "count": 6}
  ],
  "device_by_mode": {"indoor": 18, "outdoor": 5, "static": 0, "unknown": 0},
  "device_by_capability": {"single_beacon": 20, "fusion": 0, "static": 3, "null": 0}
}
```

### 8.5 鉴权 + RBAC

- `GET` endpoints 走 `@login_required` (现有装饰器)
- SSE 走 `@login_required_sse_token` (query token, 因 EventSource 不支持 header)
- RBAC: project_id scope 校验 — 用户必须能访问该 project (复用现有 `apply_project_scope`)

### 8.6 错误响应规约

| HTTP | 场景 |
|---|---|
| 200 | 正常 |
| 401 | 未登录 / token 失效 |
| 403 | 项目权限不足 |
| 404 | device_id / project_id 不存在 |
| 400 | 查询参数错误 (start/end 格式 / device_ids 为空) |
| 500 | 服务端异常 (log + 简化返回) |

---

## §9 Mock 推流器 (D4)

### 9.1 docker compose service

```yaml
# docker-compose.bundle.yml 新增 (profile=mock)

services:
  mock-position-publisher:
    profiles: ["mock"]                                 # 默认不启
    build: ./scripts/mock_position
    depends_on: [app]
    environment:
      - INGEST_URL=http://app:5001/api/talkie-reports
      - INGEST_TOKEN=${MOCK_INGEST_TOKEN}              # 一次性 edge_gateway token
      - MOCK_CONFIG=/config/mock_devices.json
      - PUBLISH_INTERVAL_MS=1000
    volumes:
      - ./scripts/mock_position/config:/config:ro
    networks: [netflex]
```

### 9.2 Makefile 命令

```makefile
# Makefile 新增

mock-up:
	docker compose -f docker-compose.bundle.yml --profile mock up -d mock-position-publisher

mock-down:
	docker compose -f docker-compose.bundle.yml --profile mock down mock-position-publisher

mock-logs:
	docker logs -f mock-position-publisher
```

### 9.3 Mock 配置文件

```json
// scripts/mock_position/config/mock_devices.json
{
  "devices": [
    {
      "device_code": "MOCK_PNR2000_001",                // ⭐ MOCK_ 前缀 (R5)
      "trajectory": [
        {"beacon_code": "MOCK_BEACON_01", "duration_s": 30},
        {"beacon_code": "MOCK_BEACON_02", "duration_s": 60},
        {"beacon_code": "MOCK_BEACON_03", "duration_s": 45}
      ],
      "loop": true,
      "battery_start": 100,
      "battery_drain_per_min": 0.5
    },
    ...
  ]
}
```

### 9.4 mock 数据预置 (S1 配合)

- DB 预置 `MOCK_PROJECT` (project_id 999)
- DB 预置 3 个 `MOCK_BEACON_0*` 设备 (positioning_capability=static, indoor_pos_*已填)
- DB 预置 N 个 `MOCK_PNR2000_*` 移动设备 (positioning_capability=single_beacon, project_id=999)
- 配置文件指向这些 device_code

### 9.5 Publisher 脚本骨架

```python
# scripts/mock_position/publisher.py

import os, json, time, requests
from datetime import datetime, timezone

INGEST_URL = os.environ['INGEST_URL']
INGEST_TOKEN = os.environ['INGEST_TOKEN']
CONFIG_PATH = os.environ['MOCK_CONFIG']
INTERVAL_S = int(os.environ.get('PUBLISH_INTERVAL_MS', '1000')) / 1000.0

with open(CONFIG_PATH) as f:
    cfg = json.load(f)

state = {}                                                # per-device 走轨迹的位置
while True:
    for dev in cfg['devices']:
        beacon_code = _pick_beacon_for_now(dev, state)    # 按 trajectory + loop 配置算
        payload = {
            'device_code': dev['device_code'],
            'battery': _drain_battery(dev, state),
            'reported_at': datetime.now(timezone.utc).isoformat(),
            'raw': {
                'blueTooth': beacon_code,
                'paramType': '02',
                'createTime': datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S'),
                'channelMachineCode': 'MOCK_CHANNEL_MACHINE',
            }
        }
        requests.post(INGEST_URL, json=payload,
                      headers={'Authorization': f'Bearer {INGEST_TOKEN}'},
                      timeout=5)
    time.sleep(INTERVAL_S)
```

### 9.6 生产隔离

- `profiles: ["mock"]` — 生产 `make deploy` 不会启 mock service
- Mock 设备 `device_code` 强制 `MOCK_` 前缀 — backend 可选加 reject 逻辑 (生产 env 拒收 MOCK_*)
- Mock 配置文件在 repo 内, 不动 production DB

---

## §10 子包代码组织

### 10.1 `app/positioning/` 目录树

```
app/positioning/
├── __init__.py                            # 对外暴露 pipeline.process / get_position_broadcaster
├── CONTRACT.md                            # 对外契约文档 (Observation + DevicePosition + Adapter/Strategy 注册流程)
├── adapters/
│   ├── __init__.py
│   ├── base.py                            # BaseAdapter 抽象基类
│   └── talkie_p1.py                       # TalkieP1Adapter (阶段 2 唯一)
│   # (未来: terminal_p2.py)
├── engine/
│   ├── __init__.py
│   ├── observation.py                     # PositionObservation + BeaconObservation + GpsObservation + ObservationMeta
│   ├── result.py                          # DevicePosition + IndoorPosition + OutdoorPosition + Unknown
│   ├── pipeline.py                        # PositioningEngine 协调器 + process() 入口
│   └── strategies/
│       ├── __init__.py
│       ├── base.py                        # BaseStrategy 抽象基类
│       ├── nearest_beacon_v1.py           # 阶段 2 主力
│       ├── gps_passthrough.py             # 阶段 2 兜底
│       └── static_from_device_master.py   # 静态设备
│       # (未来: trilateration_v2.py)
├── storage/
│   ├── __init__.py
│   ├── current_repo.py                    # UPSERT device_position_current
│   └── ts_repo.py                         # INSERT device_positions_ts
├── broadcaster/
│   ├── __init__.py
│   └── position_broadcaster.py            # 1Hz daemon
└── observability.py                       # log_frame: {frame_id/adapter/strategy/latency}
```

### 10.2 对外契约 (`CONTRACT.md` 节选)

```markdown
# 定位中台契约 (app/positioning/)

## 输入: PositionObservation
所有 Adapter 必须吐出此类型. 字段定义见 engine/observation.py.

## 输出: DevicePosition
所有 Strategy 必须吐出此类型. 字段定义见 engine/result.py.
字段跟前端 services/positions/types.js DevicePosition 严格 1:1 (除 ts 序列化形式).

## 加新 Adapter (例 P2 终端接入模块)
1. 新建 adapters/<name>.py 继承 BaseAdapter
2. 实现 to_observation(payload) → PositionObservation
3. SOURCE_ADAPTER 唯一字符串
4. 新增 route handler 调 pipeline.process(adapter.to_observation(...))
5. 核心模块无需改

## 加新 Strategy (例 trilateration_v2)
1. 新建 engine/strategies/<name>.py 继承 BaseStrategy
2. 在 PositioningEngine.locate() 添加路由分支 (按 obs 特征)
3. SOURCE 唯一字符串
4. Storage / Broadcaster 无需改
```

---

## §11 数据库 migration (Alembic / SQL)

### 11.1 Migration 文件 (app/migration/versions/...)

```python
# app/migration/versions/YYYYMMDD_HHMMSS_add_positioning_tables.py
# (revision id 由 alembic 生成, 实施时 fill-in. down_revision 指向当前 HEAD 版本)

revision = '<gen-by-alembic>'
down_revision = '<current-head>'

def upgrade():
    # 1) 启用 Timescale (幂等)
    op.execute('CREATE EXTENSION IF NOT EXISTS timescaledb')

    # 2) device_position_current
    op.create_table('device_position_current', ...)
    op.create_index('ix_dpc_project_area', 'device_position_current', ['project_id', 'area_id'])
    ...

    # 3) device_positions_ts
    op.create_table('device_positions_ts', ...)
    op.execute("SELECT create_hypertable('device_positions_ts', 'ts', chunk_time_interval => INTERVAL '1 day')")
    op.execute("SELECT add_retention_policy('device_positions_ts', INTERVAL '90 days')")
    op.create_index('ix_dpts_device_ts', 'device_positions_ts', ['device_id', 'ts'], postgresql_using='btree')
    ...

    # 4) devices.positioning_capability
    op.add_column('devices', sa.Column('positioning_capability', sa.String(32), nullable=True))

    # 5) 数据回填 (信标 + PNR2000)
    op.execute("""
        UPDATE devices SET positioning_capability = 'static'
        WHERE product_type_id IN (
            SELECT id FROM product_types
            WHERE name ~* '(BLE|信标|beacon)'
        )
    """)
    op.execute("""
        UPDATE devices SET positioning_capability = 'single_beacon'
        WHERE product_type_id IN (
            SELECT id FROM product_types WHERE name LIKE '%PNR2000%'
        )
    """)

def downgrade():
    op.drop_column('devices', 'positioning_capability')
    op.drop_table('device_positions_ts')
    op.drop_table('device_position_current')
```

### 11.2 迁移顺序坑提醒

- ALTER `devices` 加列必须在 `app/__init__.py` bootstrap 之前 (memory [migration_ordering_trap](../../../memory/migration_ordering_trap.md))
- 不要在 migration 里 INSERT MOCK 数据 (mock 数据由 mock service 启动后通过真 ingest 写)

---

## §12 Sprint 切片

### S1: Schema + Engine 骨架 (2 天)

| 任务 |
|---|
| 1.1 migration 文件: `device_positions_ts` + `device_position_current` + `devices.positioning_capability` |
| 1.2 SQLAlchemy Model: `DevicePositionCurrent`, `DevicePositionTs` |
| 1.3 子包目录: `app/positioning/` 5 层骨架 (空类但接口签名完整) |
| 1.4 `PositioningEngine` + `NearestBeaconV1` + `GpsPassthrough` + `StaticFromDeviceMaster` + `Unknown` 实现 |
| 1.5 `current_repo.upsert` + `ts_repo.insert` |
| 1.6 `TalkieP1Adapter.to_observation` |
| 1.7 talkie_reports.py POST handler 加 pipeline.process 调用 (try/except 包裹) |
| 1.8 单元测试: Adapter / Strategy / Repo 各覆盖正常 + 边界 case |
| 1.9 集成测试: POST /api/talkie-reports → 验证 current + ts 表写入 |

**验收**: 真实 PNR2000 上报后, `SELECT * FROM device_position_current` 看到位置数据

### S2: API endpoints (2 天)

| 任务 |
|---|
| 2.1 `app/routes/positions.py` 新建 + 6 个 endpoint |
| 2.2 `GET /api/devices/{id}/position` + JSON 序列化 (字段跟前端 types.js 严格对齐) |
| 2.3 `GET /api/projects/{pid}/positions/snapshot` + filter (area_id/floor_id/mode) |
| 2.4 `GET /api/devices/{id}/trajectory` + start/end 参数 + JSON 序列化 |
| 2.5 `GET /api/projects/{pid}/trajectories/batch` + device_ids 批量 |
| 2.6 `GET /api/projects/{pid}/positions/stats` (D6 部分一) |
| 2.7 `GET /api/projects/{pid}/areas/{aid}/positions/stats` (D6 部分二) |
| 2.8 RBAC: `apply_project_scope` 统一加 |
| 2.9 接口集成测试: 用 S1 写入的数据查询验证 |

**验收**: 前端 `VITE_USE_POSITIONS_MOCK=0` 时, snapshot endpoint 返回非空数据 (S4 mock 启动后)

### S3: Broadcaster + SSE (2 天)

| 任务 |
|---|
| 3.1 `position_broadcaster` 1Hz daemon 实现 (diff + stale 检测) |
| 3.2 `event_registry` 注册 `position_update` + `position_lost` |
| 3.3 SSE 路由: `GET /api/projects/{pid}/positions/stream` |
| 3.4 复用 `@login_required_sse_token` (现有装饰器, 参考 telemetry_stream.py) |
| 3.5 `app/__init__.py` 启动 broadcaster (跟 telemetry 同位置) |
| 3.6 集成测试: SSE 客户端连接 → ingest 写数据 → 客户端收到 event |
| 3.7 trajectory `stats` 字段计算 (回头补 S2 简化的字段) |

**验收**: curl `Accept: text/event-stream` 连接, 看到周期性 `event: position_update`

### S4: Mock service (1 天)

| 任务 |
|---|
| 4.1 `scripts/mock_position/Dockerfile` + `publisher.py` |
| 4.2 `scripts/mock_position/config/mock_devices.json` (示例 3-5 设备) |
| 4.3 `docker-compose.bundle.yml` 加 service (profile=mock) |
| 4.4 `Makefile` 加 `mock-up` / `mock-down` / `mock-logs` |
| 4.5 DB 预置 `MOCK_PROJECT` + `MOCK_BEACON_0*` + `MOCK_PNR2000_*` (一次性 SQL 脚本) |
| 4.6 README 写 mock 模式使用文档 |
| 4.7 跑通 mock → ingest → DB → broadcaster → SSE 全链路 |

**验收**: `make mock-up` 后, 前端 RealtimePositioning 页面看到 mock 设备动起来

### S5: 联调 + 收尾 (1 天)

| 任务 |
|---|
| 5.1 前端切到 `VITE_USE_POSITIONS_MOCK=0`, 真走 HTTP / SSE 验证全功能 |
| 5.2 RealtimePositioning 页面 OK, HistoryTrajectory 页面查 trajectory 数据 OK |
| 5.3 性能基线: snapshot endpoint < 100ms (100 设备), broadcaster tick < 50ms |
| 5.4 监控日志: `observability.log_frame` 输出 frame_id/adapter/strategy/latency |
| 5.5 SERVER_CHANGELOG(3).md 写阶段 2 各 sprint 条目 |
| 5.6 文档: CONTRACT.md + DEPLOY.md 加 Timescale 启用说明 |

**预估总工时**: **~8 工作日** (不含联调反馈轮次和用户 review 时间)

---

## §13 风险与缓解

| # | 风险 | 等级 | 缓解 |
|---|---|---|---|
| R1 | Timescale extension 未在生产 DB 启用 | 中 | S1 migration 第一步 `CREATE EXTENSION IF NOT EXISTS timescaledb`; DEPLOY.md 标记; 部署前 ssh DB 容器手动确认 |
| R2 | broadcaster daemon 死锁/掉帧 (无 app_context) | 高 | 仿 telemetry_broadcaster 同套路 push app_context (memory broadcaster 2026-05-23 修过); 监控帧延迟日志 |
| R3 | 信标 device 没有 indoor_pos_x/y → NearestBeaconV1 输出 unknown 全是空位置 | 高 | S1 前 SQL 审计信标设备 indoor_pos_* 完整性, 写入文档; 缺位置的信标标记 `unknown reason='beacon_no_position'` log warn (R6) |
| R4 | event_registry 未注册 position_* 事件名 → publish 被拦 | 高 | S3 第一步加注册 + 单测覆盖 publish 返回值 >0 |
| R5 | Mock 数据污染真实数据 | 中 | profiles=mock 强隔离; 设备 device_code 强制 `MOCK_` 前缀; backend ingest handler 可选生产 env 拒收 `MOCK_*` |
| R6 | talkie raw.blueTooth 匹配不到 devices 表 | 中 | NearestBeaconV1 直接返回 mode=unknown + log warn + algo_metadata 记 reason; 不报 5xx |
| R7 | trajectory `stats` 计算复杂度 (100 点轨迹) | 低 | 阶段 2 简化算法, Python 端计算; 性能瓶颈留 v1+ 在 SQL 端优化 |
| R8 | 多 worker 部署 sse_hub 跨 worker 推送丢失 | 中 | 当前单 worker, 文档明记: 上多 worker 时换 Redis pub-sub (memory sse_hub 注释已记) |
| R9 | 现有 talkie_reports 老消费方依赖 (告警/巡更?) | 中 | grep 老 latest_per_device 接口消费方, 确认引擎写新表后老接口仍返老数据 (无回归) |
| R10 | `positioning_capability` 字段回填 SQL 命中规则不准 | 中 | S1 migration 后人工 SQL 抽查 + admin UI 后台手动校正; 字段允许 NULL |
| R11 | 现有 talkie_reports POST 性能下降 (新增引擎调用) | 中 | 引擎调用 try/except + 同步调 (估 <20ms); 不影响 ingest 响应 |
| R12 | 阶段 1 v2 沉浸式重构改了某些字段语义跟本 spec 假设不符 | 中 | S2 实施时 grep 前端实际字段名再 ship (memory [feedback_plan_field_name_trust](../../../memory/feedback_plan_field_name_trust.md)) |

---

## §14 验收标准 (Sprint 收尾)

### 14.1 功能验收

1. **构建无 error**: `docker compose -f docker-compose.bundle.yml build --no-cache app` pass; migration 跑通无 SQL error
2. **数据写入**: 真实 PNR2000 上报后, `SELECT count(*) FROM device_position_current WHERE source LIKE 'engine_v1_%'` > 0
3. **SSE 推流**: curl 连 SSE 端点, 10s 内收到至少一个 `event: position_update`
4. **前端切真路径**: `VITE_USE_POSITIONS_MOCK=0` build, RealtimePositioning + HistoryTrajectory 全功能跑通无 console error
5. **Mock 端到端**: `make mock-up` 后前端看到 mock 设备运动轨迹

### 14.2 性能基线

- snapshot endpoint (100 设备规模): < 100ms p99
- broadcaster tick (1Hz): < 50ms
- trajectory endpoint (1 小时, 3600 点): < 500ms
- SSE 连接首帧延迟 < 1s

### 14.3 中台原则验收

- Adapter 层数据源标签全部贴齐 (`meta.source_*` 在 log_frame 输出)
- 加 1 个 fake adapter `TestAdapter` 写单测, 核心模块 0 改动 → 验证扩展点
- DDP 跟定位中台**互不为前置**: 关掉 DDP 服务, 定位中台仍能正常 ingest + 推流 (理论验证, 不实操)

---

## §15 未来扩展 (Out of Scope, 已规划)

| # | 项 | 时机 |
|---|---|---|
| F1 | **P2 路径 spec**: PNR2100 + 终端接入模块对接平台. 含 `/api/positions/ingest` 协议 + `TerminalP2Adapter` + `trilateration_v2` 策略 + 多信标 RSSI schema. 备注: "终端接入模块对接平台后还要有一层处理才能对接到前端展示" — 这一层属于 P2 spec 范围 | 阶段 2 上线 + 终端接入模块对接需求明确时 |
| F2 | 跨日轨迹批量接口扩展 (HT spec F3) | 业务需求来时 |
| F3 | Redis pub-sub 跨 worker (sse_hub 注释已记) | gunicorn 上多 worker 时 |
| F4 | 算法 v3: UWB / WiFi-RTT / AoA | 设备能力 + 业务需求明确时 |
| F5 | 高频上报模式 (>1Hz) — broadcaster tick 可配置 | 业务需要时 |
| F6 | 轨迹回放优化 (服务端聚合 / 分段统计) | 性能瓶颈出现时 |
| F7 | 历史数据迁移: 把现有 71K 行 `talkie_reports` 反推填 `device_positions_ts` | 可选; 业务需要历史回看时 |
| F8 | `signal_strength` 字段单位规范 — 当前前端兼容 0-1 和 dBm 两套, 后端约定单位 | 设备协议升级时跟 device API 一起 |

---

## §16 词汇表

| 术语 | 含义 |
|------|------|
| **定位中台** | `app/positioning/` 子包, 含 Adapter/Engine/Storage/Broadcaster 4 层 |
| **DDP** | Device Data Platform, [project_device_data_platform](../../../memory/project_device_data_platform.md) S0-S4 已交付的设备数据中台 |
| **P1** | PNR2000 + 信道机驱动 路径 (走 `talkie_reports`) |
| **P2** | PNR2100 + 终端接入模块 路径 (走 `/api/positions/ingest`, 未实现) |
| **PositionObservation** | Adapter 输出 / Engine 输入的中间表达, 含 beacons/gps/meta |
| **DevicePosition** | Engine 输出 / 前端消费的标准模型, 见 [types.js](../../../frontend/src/services/positions/types.js) |
| **Strategy** | 算法实现单元 (NearestBeaconV1 / GpsPassthrough / StaticFromDeviceMaster / Unknown / 未来 TrilaterationV2) |
| **能力声明** | `devices.positioning_capability` 字段, 规格属性 (上界) |
| **lmg** | location-map-glass, 阶段 1 v2 沉浸式重构的 CSS 命名空间 (跟本 spec 无直接关系) |

---

## §17 历史与备注

### 17.1 阶段 1 v1 → v2 → 阶段 2 的演化

- **2026-05-26 ~ 27**: 阶段 1 v1 Sprint 0-2C 完整闭环 (前端业务呈现, 4b29624..213abeb)
- **2026-05-28**: 阶段 1 v2 沉浸式重构 (867402b RTP + b935bd1 HT). 关键约束: 后端 API / SSE 协议 0 改, 本 spec 不受 v2 影响, 但承接 v2 反推的 `getAreaStats` 接口需求 (D6)
- **2026-05-29**: 本 spec brainstorming + 落地

### 17.2 决策修订日志

- **D3 修订**: 原候选 "B 双入口分层" (包含新建 `/api/positions/ingest`), 用户明确 P2 路径需独立 spec, 收窄为 "A 单入口" (P2 留未来)
- **D5 重设计**: 原候选 A/B/C, 用户揭示双上报路径事实后, 升级为 "Adapter + Engine Strategy 两层架构" + 阶段 2 唯一策略 nearest_beacon_v1
- **物理代码组织** (隐含决策): 用户提中台剥离 + DDP 关系问题后, 升级为 `app/positioning/` 子包结构

### 17.3 一些没做的选择

- **不预留 `trilateration_v2` 接口 stub**: YAGNI, 真实 RSSI 数据上来时再设计 (Strategy.base 抽象基类足够扩展)
- **不引入 APScheduler**: broadcaster 走 daemon thread 同 telemetry_broadcaster 套路
- **不抽出独立 microservice**: 阶段 2 物理代码隔离已足够; 未来真要拆服务时, 搬子包到独立 repo + 改 API 协议 = O(局部) 工作量
- **不做 talkie_reports → device_positions_ts 历史数据迁移**: 留 F7, 业务需求来时再做; 阶段 2 上线后**正向新数据**走新表即可

### 17.4 验证清单 (开工前)

- [ ] Timescale extension 在 netflex-db 容器已 CREATE EXTENSION
- [ ] 现有 talkie_reports `latest_per_device` endpoint 消费方 grep 完毕 (R9)
- [ ] BLE 信标设备 `indoor_pos_*` 数据完整性 SQL 审计 (R3)
- [ ] `product_types.name` 实际值确认 PNR2000 / BLE 字符串 (用于 R10 capability 回填命中)
- [ ] event_registry 是否已支持新事件名注册机制 (R4)
- [ ] sse_hub `@login_required_sse_token` 装饰器实际名 (telemetry_stream.py 参考)

### 17.5 关联文档

- 阶段 1 v1 spec: `docs/superpowers/specs/2026-05-26-location-map-stage1-presentation-spec.md`
- 阶段 1 v2 RTP spec: [2026-05-28-realtime-positioning-immersive-redesign.md](2026-05-28-realtime-positioning-immersive-redesign.md)
- 阶段 1 v2 HT spec: [2026-05-28-history-trajectory-immersive-redesign.md](2026-05-28-history-trajectory-immersive-redesign.md)
- 前端 contract: [frontend/src/services/positions/](../../../frontend/src/services/positions/)
- DDP S0-S4 SERVER_CHANGELOG: [SERVER_CHANGELOG(3).md](../../../SERVER_CHANGELOG(3).md) 相关条目

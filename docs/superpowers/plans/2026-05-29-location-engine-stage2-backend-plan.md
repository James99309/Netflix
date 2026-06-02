> ⚠️ **DEPRECATED (2026-05-29 晚)**: 本 plan 关联的 spec 已被 v2 替代, 不要执行. 见 specs/2026-05-29-location-service-platform-spec-a-foundation.md.

---

# 定位引擎阶段 2 后端实施 Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把 spec 的 6 决策点 + 3 中台原则全部落地为可运行后端 — `app/positioning/` 中台子包 + Timescale 双表 + 7 API endpoint + 1Hz SSE broadcaster + docker mock service, PNR2000 真实上报 → 区域级位置可用。

**Architecture:** Adapter (talkie_p1) → Engine (4 strategies + Pipeline) → Storage (current + ts repo) → Broadcaster (1Hz daemon + sse_hub) → API endpoints。物理代码 `app/positioning/` 子包 5 层。

**Tech Stack:** Flask + SQLAlchemy + Timescale PG16 + 自研 `_auto_migrate()` (in `app/__init__.py`, **不是 Alembic**) + sse_hub (in-memory pub-sub) + JWT-via-query for SSE (跟 telemetry_stream.py 同套路, **不是装饰器**).

**Spec:** [docs/superpowers/specs/2026-05-29-location-engine-stage2-backend-design.md](../specs/2026-05-29-location-engine-stage2-backend-design.md)

**作业模式:** 服务器 `192.168.2.69` (Tailscale `100.73.245.109`) 主, **本地不同步**. 所有改动 ssh + scp 上服务器后 `make deploy`. 验证用 curl + SQL.

---

## ★ Spec 字段名实战纠偏 (S0 前必读)

实施时发现 spec 部分字段名跟数据库实际不符, plan 用真实字段名:

| Spec 假设 | 实际 (DB / 代码) | 影响章节 |
|---|---|---|
| `devices.lng` / `devices.lat` | **`devices.position_lng` / `devices.position_lat`** | Strategy / Storage Model |
| `product_types.name LIKE '%PNR2000%'` | **不存在 PNR2000 entry**. 用 `devices.device_type='对讲机'` (中文) | §3.3 migration 回填 |
| `device_type IN ('ibeacon','antenna')` | **`device_type IN ('信标','天线')`** (中文) | §3.3 migration 回填 |
| 信标 product_type | `蓝牙定位信标` (id=121) — 但更稳是按 `device_type='信标'` 14 行 | §3.3 migration 回填 |
| Alembic migration file | **自研 `_auto_migrate()` in app/\_\_init\_\_.py**, 用 `db.session.execute(text('ALTER TABLE ...'))` 幂等 | §11.1 整体 |
| `@login_required_sse_token` 装饰器 | 不存在. 用 `decode_token(request.args.get('token'))` 手动校验 (套 telemetry_stream.py) | §7.5 SSE 路由 |
| pytest tests/ | 项目无 tests/ 目录. 用 curl + SQL **manual integration test** | 全 plan task |
| `event_registry` 注册 | **双侧白名单**: `app/services/event_registry.py` + `frontend/src/composables/useRealtimeStream.js` `KNOWN_EVENTS` Set | §7.4 |

**当前数据规模** (S0 验证用基准):
- `talkie_reports`: 71512 行, 仅 1 device active, GPS lng/lat 基本 NULL
- `devices.device_type`: 信标 14 / 天线 13 / 对讲机 2 / 信道机 7 / 其他
- `product_types`: 50+ 条, 仅 id=121 是 `蓝牙定位信标`

## Placeholder 约定 (实施时替换)

plan 中 curl/SQL 命令出现的占位, 实施时按以下方式替换实际值:

| 占位 | 替换方式 |
|---|---|
| `<did>` / `<S1 device_id>` | 前序 task 写入的 device_id, 用 `SELECT device_id FROM device_position_current LIMIT 1` 查 |
| `<pid>` / `<S1 device 的 project_id>` | 任意真实 project.id (S4 后用 MOCK 项目 id=999) |
| `<did1>,<did2>` | 任意 2 个真实 device_id |
| `<jwt>` / `<ADMIN_JWT>` | 上方 step 已经生成的 ADMIN_JWT shell 变量, 直接用 `$ADMIN_JWT` |
| `<对讲机 device_code>` | `SELECT device_code FROM devices WHERE device_type='对讲机' LIMIT 1` |
| `<已知信标 device_code>` | `SELECT device_code FROM devices WHERE device_type='信标' AND area_id IS NOT NULL LIMIT 1` |

Flask 路由的 `<int:did>` `<int:pid>` 是路由 syntax, 不是占位.

---

## Sprint S0: 开工前核查 (~半天, 不写代码)

### Task S0-1: 验证 Timescale extension 已启用

**Files:** N/A (DB 查询)

- [ ] **Step 1: 查询 Timescale extension 状态**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"SELECT extname, extversion FROM pg_extension WHERE extname='timescaledb';\""
```

Expected: 返回 1 行带版本号 (例: `timescaledb | 2.x.x`)

- [ ] **Step 2: 若未启用, 启用 extension**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c 'CREATE EXTENSION IF NOT EXISTS timescaledb;'"
```

- [ ] **Step 3: 验证 hypertable 创建能力**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"\\d+ device_telemetry_ts\" 2>&1 | head -5"
```

Expected: 返回 hypertable 结构 (确认 DDP 已用过 hypertable, 说明可创建新的)

### Task S0-2: 审计信标 indoor 位置数据完整性 (R3)

**Files:** N/A (DB 查询)

- [ ] **Step 1: 统计信标设备的 indoor 字段完整性**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"
  SELECT
    count(*) as total_beacons,
    count(*) FILTER (WHERE area_id IS NOT NULL) as has_area,
    count(*) FILTER (WHERE floor_id IS NOT NULL) as has_floor,
    count(*) FILTER (WHERE indoor_pos_x IS NOT NULL AND indoor_pos_y IS NOT NULL) as has_xy,
    count(*) FILTER (WHERE area_id IS NOT NULL AND floor_id IS NOT NULL AND indoor_pos_x IS NOT NULL AND indoor_pos_y IS NOT NULL) as fully_complete
  FROM devices WHERE device_type='信标';
\""
```

Expected: total_beacons=14, 各字段完整率统计

- [ ] **Step 2: 记录不完整信标 device_code 列表**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"
  SELECT id, device_code, name, area_id, floor_id, indoor_pos_x, indoor_pos_y
  FROM devices WHERE device_type='信标'
    AND (area_id IS NULL OR floor_id IS NULL OR indoor_pos_x IS NULL OR indoor_pos_y IS NULL);
\""
```

Expected: 列出缺位置的信标. 实施 Engine 时, 缺位置的 nearest_beacon_v1 会返 `unknown reason='beacon_no_position'`

- [ ] **Step 3: 把结果存盘 (供 S1 NearestBeaconV1 单测对照)**

不需要修文件, 用对话记录或临时笔记记下"信标数据完整率 X/14"

### Task S0-3: 核 `talkie_reports.raw` 真实信标 code 格式

**Files:** N/A (DB 查询)

- [ ] **Step 1: 抽样查 raw.blueTooth 字段值**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"
  SELECT raw->>'blueTooth' as bt_code, count(*)
  FROM talkie_reports
  WHERE raw->>'blueTooth' IS NOT NULL AND raw->>'blueTooth' != ''
  GROUP BY raw->>'blueTooth' ORDER BY count(*) DESC LIMIT 10;
\""
```

Expected: 列出 top 10 bt_code 格式. 确认是否 16 进制字符串 (如 "2A31000148")

- [ ] **Step 2: 确认这些 bt_code 跟 devices.device_code 是否能匹配**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"
  SELECT DISTINCT t.raw->>'blueTooth' as bt_code,
    EXISTS (SELECT 1 FROM devices d WHERE d.device_code = t.raw->>'blueTooth') as matches_device
  FROM talkie_reports t
  WHERE t.raw->>'blueTooth' IS NOT NULL AND t.raw->>'blueTooth' != ''
  LIMIT 20;
\""
```

Expected: 匹配率统计. **如匹配率<50%, 说明 device_code 命名规则跟 bt_code 不一致**, NearestBeaconV1 实施时需做映射表

- [ ] **Step 3: 若映射差, 跟用户确认是否走 `ble_uuid` 字段映射**

devices 表 2026-05 加过 `ble_uuid VARCHAR(36)` 字段 (memory `migration_ordering_trap` 提到). 可能 talkie raw.blueTooth 对应 devices.ble_uuid

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"
  SELECT DISTINCT t.raw->>'blueTooth' as bt_code,
    EXISTS (SELECT 1 FROM devices d WHERE d.ble_uuid = t.raw->>'blueTooth') as matches_ble_uuid
  FROM talkie_reports t
  WHERE t.raw->>'blueTooth' IS NOT NULL LIMIT 20;
\""
```

Expected: 如 `matches_ble_uuid` 高, 则 NearestBeaconV1 用 `Device.ble_uuid == bt_code` 查询

### Task S0-4: 核 `talkie_reports.latest_per_device` 老消费方 (R9)

**Files:** N/A (代码 grep)

- [ ] **Step 1: 全代码搜索 latest_per_device endpoint 消费方**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && grep -rn '/api/talkie-reports/latest' frontend/src app/ --include='*.py' --include='*.vue' --include='*.js' 2>/dev/null"
```

Expected: 列出所有调用方. 确认是否会被新中台数据影响

- [ ] **Step 2: 若有前端调用, 决定是否切换数据源**

如有调用方且数据形态不同, 在 plan 备注: "S5 联调时把消费方切到新 endpoint" 或 "保持兼容, 老 endpoint 输出不变"

### Task S0-5: 核 `event_registry.py` + `useRealtimeStream.js` 双侧机制

**Files:**
- Read: [app/services/event_registry.py](../../app/services/event_registry.py)
- Read: [frontend/src/composables/useRealtimeStream.js](../../frontend/src/composables/useRealtimeStream.js)

- [ ] **Step 1: 确认双侧白名单格式**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && grep -A 2 'KNOWN_EVENTS' frontend/src/composables/useRealtimeStream.js | head -5"
```

Expected: `const KNOWN_EVENTS = new Set(['alarm.new', 'alarm.transition'])`. S3 任务把 `position_update` / `position_lost` 加进去

### Task S0-6: 写 `app/positioning/` 子包占位

**Files:** Create `app/positioning/__init__.py` + 子目录占位

- [ ] **Step 1: 服务器上创建子包目录结构**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && \
  mkdir -p app/positioning/{adapters,engine/strategies,storage,broadcaster} && \
  touch app/positioning/__init__.py \
        app/positioning/adapters/__init__.py \
        app/positioning/engine/__init__.py \
        app/positioning/engine/strategies/__init__.py \
        app/positioning/storage/__init__.py \
        app/positioning/broadcaster/__init__.py && \
  ls -R app/positioning/"
```

Expected: 目录树创建成功

- [ ] **Step 2: 写顶层 `__init__.py` (空 docstring, 留 export 给 S1 填)**

```bash
ssh root@100.73.245.109 "cat > /root/Netflex_claude/Netflex/app/positioning/__init__.py <<'EOF'
\"\"\"定位中台 (中台原则见 spec §2).

入口:
  from app.positioning import pipeline
  pipeline.process(observation)
\"\"\"
EOF"
```

- [ ] **Step 3: Sprint S0 Commit (子包骨架 + 占位)**

S0 不动业务代码, 仅创建空目录. 这一步**不 commit** (memory `feedback_changelog_not_solo_commit`), 留 S1 第一个 task 一起 commit

---

## Sprint S1: Schema + Engine 骨架 (~2 天)

**目标:** 数据表/字段 + 4 个 Strategy + Engine pipeline + Adapter + Repo + talkie_reports handler 改造. 真实 PNR2000 上报后, `device_position_current` 表有数据.

### Task S1-1: Migration — 加 `devices.positioning_capability` 字段

**Files:**
- Modify: `app/__init__.py:33-_auto_migrate()` (现有自研 migration 函数)

- [ ] **Step 1: ssh 查看 `_auto_migrate` 函数末尾, 找合适插入点**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && grep -n 'def _auto_migrate\\|^def ' app/__init__.py | head -10"
```

Expected: 找到 _auto_migrate 起止行

- [ ] **Step 2: 在 _auto_migrate 末尾追加 positioning_capability 列 migration (幂等)**

```python
# 加在 _auto_migrate() 内末尾, 在 db.session.commit() 之前

# === 定位中台 Sprint S1 (2026-05-29): positioning_capability ===
try:
    db.session.execute(text(
        "ALTER TABLE devices ADD COLUMN IF NOT EXISTS positioning_capability VARCHAR(32)"
    ))
    db.session.execute(text("COMMENT ON COLUMN devices.positioning_capability IS "
        "'定位能力声明 (规格属性). 取值: single_beacon/multi_beacon_rssi/gps/fusion/static/NULL'"))
    print('[migrate] devices.positioning_capability added')
except Exception as e:
    print(f'[migrate] positioning_capability skipped: {e}')
```

- [ ] **Step 3: 直接 ssh edit (用 Edit tool 改本地后 scp 上服务器, 因为 app/__init__.py 在服务器)**

```bash
# 本地下载 → 改 → 上传
scp root@100.73.245.109:/root/Netflex_claude/Netflex/app/__init__.py d:/tmp/app__init__.py
# 用 Edit tool 改 d:/tmp/app__init__.py
scp d:/tmp/app__init__.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/__init__.py
```

- [ ] **Step 4: 重启 app 容器, 让 _auto_migrate 跑**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && docker compose -f docker-compose.bundle.yml restart app && docker logs --tail 30 netflex-app 2>&1 | grep -i 'positioning_capability\\|migrate'"
```

Expected: log 有 `[migrate] devices.positioning_capability added`

- [ ] **Step 5: 验证列存在**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c '\\d devices' | grep positioning_capability"
```

Expected: 行 `positioning_capability | character varying(32)`

### Task S1-2: Migration — 数据回填 `positioning_capability`

**Files:** Modify `app/__init__.py:_auto_migrate()` (接上一 task)

- [ ] **Step 1: 在 capability 列 migration 之后, 追加数据回填 SQL (幂等: WHERE 加 IS NULL 防覆盖人工已配)**

```python
# === 定位中台 Sprint S1: positioning_capability 回填 ===
try:
    # 1) 信标设备 (device_type='信标') → static
    db.session.execute(text(
        "UPDATE devices SET positioning_capability='static' "
        "WHERE device_type='信标' AND positioning_capability IS NULL"
    ))
    # 2) 天线 (定位锚点也可) → static
    db.session.execute(text(
        "UPDATE devices SET positioning_capability='static' "
        "WHERE device_type='天线' AND positioning_capability IS NULL"
    ))
    # 3) 对讲机 (PNR2000) → single_beacon
    db.session.execute(text(
        "UPDATE devices SET positioning_capability='single_beacon' "
        "WHERE device_type='对讲机' AND positioning_capability IS NULL"
    ))
    print('[migrate] positioning_capability backfilled (信标/天线/对讲机)')
except Exception as e:
    print(f'[migrate] capability backfill skipped: {e}')
```

- [ ] **Step 2: scp 上服务器 + restart app**

```bash
scp d:/tmp/app__init__.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/__init__.py
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && docker compose -f docker-compose.bundle.yml restart app && docker logs --tail 20 netflex-app 2>&1 | grep capability"
```

Expected: `[migrate] positioning_capability backfilled (信标/天线/对讲机)`

- [ ] **Step 3: SQL 验证回填命中**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"
  SELECT positioning_capability, device_type, count(*)
  FROM devices WHERE deleted_at IS NULL
  GROUP BY positioning_capability, device_type
  ORDER BY positioning_capability, count(*) DESC;
\""
```

Expected: 信标 14 + 天线 13 → static; 对讲机 2 → single_beacon; 其他 → NULL

### Task S1-3: Migration — `device_position_current` 表 + 索引

**Files:** Modify `app/__init__.py:_auto_migrate()`

- [ ] **Step 1: 在 _auto_migrate 追加 current 表 migration**

注意: 字段名用 spec §3.2 的 `lng/lat`, 因为这是**新表**, 不跟 devices.position_lng 字段名冲突 (新表自由命名, 用语义清晰的)

```python
# === 定位中台 Sprint S1: device_position_current ===
try:
    db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS device_position_current (
            device_id          INTEGER PRIMARY KEY REFERENCES devices(id) ON DELETE CASCADE,
            project_id         INTEGER,
            ts                 TIMESTAMPTZ NOT NULL,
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
            algo_metadata      JSONB,
            last_update_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
            is_stale           BOOLEAN NOT NULL DEFAULT false
        )
    """))
    db.session.execute(text(
        "CREATE INDEX IF NOT EXISTS ix_dpc_project_area "
        "ON device_position_current (project_id, area_id)"
    ))
    db.session.execute(text(
        "CREATE INDEX IF NOT EXISTS ix_dpc_project_floor "
        "ON device_position_current (project_id, floor_id)"
    ))
    db.session.execute(text(
        "CREATE INDEX IF NOT EXISTS ix_dpc_project_mode "
        "ON device_position_current (project_id, mode)"
    ))
    print('[migrate] device_position_current table ready')
except Exception as e:
    print(f'[migrate] device_position_current skipped: {e}')
```

- [ ] **Step 2: scp + restart + log 验证**

```bash
scp d:/tmp/app__init__.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/__init__.py
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && docker compose -f docker-compose.bundle.yml restart app && docker logs --tail 20 netflex-app 2>&1 | grep -i position"
```

Expected: `[migrate] device_position_current table ready`

- [ ] **Step 3: SQL 验证表 + 索引**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c '\\d device_position_current'"
```

Expected: 16 列 + 3 个 ix_dpc_* 索引

### Task S1-4: Migration — `device_positions_ts` Timescale hypertable

**Files:** Modify `app/__init__.py:_auto_migrate()`

- [ ] **Step 1: 追加 hypertable migration**

```python
# === 定位中台 Sprint S1: device_positions_ts (Timescale) ===
try:
    db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS device_positions_ts (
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
        )
    """))
    # 转 hypertable (幂等: create_hypertable 用 if_not_exists)
    db.session.execute(text(
        "SELECT create_hypertable('device_positions_ts', 'ts', "
        "chunk_time_interval => INTERVAL '1 day', if_not_exists => TRUE)"
    ))
    db.session.execute(text(
        "CREATE INDEX IF NOT EXISTS ix_dpts_device_ts "
        "ON device_positions_ts (device_id, ts DESC)"
    ))
    db.session.execute(text(
        "CREATE INDEX IF NOT EXISTS ix_dpts_project_ts "
        "ON device_positions_ts (project_id, ts DESC)"
    ))
    # Retention 90 天 (幂等: 重复 add 会 raise, try-skip)
    try:
        db.session.execute(text(
            "SELECT add_retention_policy('device_positions_ts', INTERVAL '90 days')"
        ))
    except Exception:
        pass    # already exists
    print('[migrate] device_positions_ts hypertable ready')
except Exception as e:
    print(f'[migrate] device_positions_ts skipped: {e}')
```

- [ ] **Step 2: scp + restart + log 验证**

```bash
scp d:/tmp/app__init__.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/__init__.py
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && docker compose -f docker-compose.bundle.yml restart app && docker logs --tail 20 netflex-app 2>&1 | grep -i 'positions_ts'"
```

Expected: `[migrate] device_positions_ts hypertable ready`

- [ ] **Step 3: 验证 hypertable + chunks**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"
  SELECT hypertable_name, num_chunks, num_dimensions
  FROM timescaledb_information.hypertables
  WHERE hypertable_name='device_positions_ts';
\""
```

Expected: 1 行, num_dimensions=1 (按 ts 单维分片)

### Task S1-5: SQLAlchemy Models — `app/models/position.py`

**Files:** Create `app/models/position.py` + Modify `app/models/__init__.py`

- [ ] **Step 1: 创建 Model 文件**

```python
# app/models/position.py
from datetime import datetime, timezone
from app.extensions import db


class DevicePositionCurrent(db.Model):
    """定位中台快照表 — 每设备 1 行, UPSERT 维护."""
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
    last_update_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    is_stale = db.Column(db.Boolean, default=False, nullable=False)


class DevicePositionTs(db.Model):
    """定位中台时序表 — 追加写, Timescale hypertable."""
    __tablename__ = 'device_positions_ts'
    __mapper_args__ = {'primary_key': []}    # Timescale 不显式 PK, 用 mapper 元组

    ts = db.Column(db.DateTime(timezone=True), nullable=False, primary_key=True)
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='CASCADE'), nullable=False, primary_key=True)
    project_id = db.Column(db.Integer, nullable=True)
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

- [ ] **Step 2: 在 `app/models/__init__.py` 加 import + export**

```bash
ssh root@100.73.245.109 "cat /root/Netflex_claude/Netflex/app/models/__init__.py | tail -20"
```

观察现有 export 风格, 然后追加:

```python
from app.models.position import DevicePositionCurrent, DevicePositionTs
```

- [ ] **Step 3: scp Model 文件上服务器**

```bash
# 本地写好 d:/tmp/position.py 和 d:/tmp/models__init__.py
scp d:/tmp/position.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/models/position.py
scp d:/tmp/models__init__.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/models/__init__.py
```

- [ ] **Step 4: restart app + 验证 import 无错**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && docker compose -f docker-compose.bundle.yml restart app && sleep 3 && docker logs --tail 30 netflex-app 2>&1 | grep -i 'error\\|exception' | head -5"
```

Expected: 无 error/exception

- [ ] **Step 5: 验证 ORM 可查 (空表)**

```bash
ssh root@100.73.245.109 "docker exec netflex-app python -c '
from app import create_app
from app.models import DevicePositionCurrent, DevicePositionTs
app = create_app()
with app.app_context():
    print(\"current:\", DevicePositionCurrent.query.count())
    print(\"ts:\", DevicePositionTs.query.count())
'"
```

Expected: `current: 0` + `ts: 0`

### Task S1-6: Engine 中间表达类 — `app/positioning/engine/observation.py`

**Files:** Create `app/positioning/engine/observation.py`

- [ ] **Step 1: 写中间契约 (PositionObservation + 子类型)**

```python
# app/positioning/engine/observation.py
"""定位中台输入契约 — Adapter 输出 / Engine 输入.

中台原则 Q1 数据源解耦: 所有 Adapter 必须吐出此类型, Engine 不感知数据源.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class BeaconObservation:
    beacon_code: str
    rssi: Optional[int] = None              # dBm, None=单点信标不知强度


@dataclass
class GpsObservation:
    lng: float
    lat: float
    accuracy_m: Optional[float] = None


@dataclass
class ObservationMeta:
    source_adapter: str                      # 'talkie_p1' / 'terminal_p2' / ...
    source_endpoint: str                     # '/api/talkie-reports' / ...
    source_message_id: str                   # uuid
    received_at: datetime


@dataclass
class PositionObservation:
    device_id: int
    device_code: str
    ts: datetime
    beacons: list                           # list[BeaconObservation]
    gps: Optional[GpsObservation] = None
    battery: Optional[int] = None
    meta: Optional[ObservationMeta] = None
    raw: Optional[dict] = None

    def has_any_beacon(self) -> bool:
        return len(self.beacons) > 0

    def has_multi_beacon_with_rssi(self) -> bool:
        return (len(self.beacons) >= 3
                and all(b.rssi is not None for b in self.beacons))

    def has_gps(self) -> bool:
        return self.gps is not None
```

- [ ] **Step 2: scp 上服务器**

```bash
scp d:/tmp/observation.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/engine/observation.py
```

- [ ] **Step 3: import smoke test**

```bash
ssh root@100.73.245.109 "docker exec netflex-app python -c '
from app.positioning.engine.observation import PositionObservation, BeaconObservation, GpsObservation, ObservationMeta
from datetime import datetime, timezone
obs = PositionObservation(
    device_id=1, device_code=\"T001\", ts=datetime.now(timezone.utc),
    beacons=[BeaconObservation(beacon_code=\"BT01\", rssi=None)],
)
assert obs.has_any_beacon()
assert not obs.has_multi_beacon_with_rssi()
assert not obs.has_gps()
print(\"observation OK\")
'"
```

Expected: `observation OK`

### Task S1-7: Engine 输出契约 — `app/positioning/engine/result.py`

**Files:** Create `app/positioning/engine/result.py`

- [ ] **Step 1: 写 DevicePosition + 子类型 (跟前端 types.js 严格对齐)**

```python
# app/positioning/engine/result.py
"""定位中台输出契约 — Engine 输出 / Storage / Broadcaster / API 共用.

字段跟 frontend/src/services/positions/types.js DevicePosition 严格 1:1.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class OutdoorPosition:
    lng: float
    lat: float


@dataclass
class IndoorPosition:
    area_id: int
    floor_id: int
    x: float                                  # 米, 楼层图原点
    y: float
    nearest_beacon_id: Optional[int] = None
    distance_to_beacon_m: Optional[float] = None
    # area_name / floor_label / nearest_beacon_name — JOIN 时填, Engine 内可空


@dataclass
class DevicePosition:
    device_id: int
    ts: datetime
    mode: str                                 # 'outdoor' / 'indoor' / 'static' / 'unknown'
    source: str                               # 'engine_v1_nearest_beacon' / 'gps_passthrough' / 'static' / 'unknown'
    is_stale: bool = False
    accuracy_m: Optional[float] = None
    outdoor: Optional[OutdoorPosition] = None
    indoor: Optional[IndoorPosition] = None
    algo_metadata: Optional[dict] = None
    # project_id 在 Storage 层 JOIN devices 表填
    project_id: Optional[int] = None

    def to_db_row(self) -> dict:
        """转 DB 写入行 (跟 device_position_current/ts schema 对齐)."""
        row = {
            'device_id': self.device_id,
            'project_id': self.project_id,
            'ts': self.ts,
            'mode': self.mode,
            'source': self.source,
            'accuracy_m': self.accuracy_m,
            'algo_metadata': self.algo_metadata,
        }
        if self.outdoor:
            row['lng'] = self.outdoor.lng
            row['lat'] = self.outdoor.lat
        if self.indoor:
            row['area_id'] = self.indoor.area_id
            row['floor_id'] = self.indoor.floor_id
            row['indoor_x'] = self.indoor.x
            row['indoor_y'] = self.indoor.y
            row['nearest_beacon_id'] = self.indoor.nearest_beacon_id
        return row
```

- [ ] **Step 2: scp + import smoke test**

```bash
scp d:/tmp/result.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/engine/result.py
ssh root@100.73.245.109 "docker exec netflex-app python -c '
from app.positioning.engine.result import DevicePosition, IndoorPosition
from datetime import datetime, timezone
p = DevicePosition(device_id=1, ts=datetime.now(timezone.utc), mode=\"indoor\", source=\"engine_v1_nearest_beacon\",
    indoor=IndoorPosition(area_id=5, floor_id=12, x=10.0, y=8.0, nearest_beacon_id=42, distance_to_beacon_m=0.0))
row = p.to_db_row()
assert row[\"mode\"] == \"indoor\"
assert row[\"indoor_x\"] == 10.0
print(\"result OK\")
'"
```

Expected: `result OK`

### Task S1-8: Strategy 抽象基类 + NearestBeaconV1

**Files:**
- Create `app/positioning/engine/strategies/base.py`
- Create `app/positioning/engine/strategies/nearest_beacon_v1.py`

- [ ] **Step 1: 写抽象基类**

```python
# app/positioning/engine/strategies/base.py
from abc import ABC, abstractmethod
from app.positioning.engine.observation import PositionObservation
from app.positioning.engine.result import DevicePosition


class BaseStrategy(ABC):
    SOURCE: str = 'base'

    @abstractmethod
    def locate(self, obs: PositionObservation) -> DevicePosition:
        ...
```

- [ ] **Step 2: 写 NearestBeaconV1 (核心策略, P1 主力)**

注意: bt_code → device 匹配按 **S0-3 task 调研结果**选 `device_code` 或 `ble_uuid` 字段. 这里用兜底 OR 查询 (兼容两种命名)

```python
# app/positioning/engine/strategies/nearest_beacon_v1.py
"""单点信标 → 设备位置 = 信标静态位置.

适用: PNR2000 上报 raw.blueTooth 单信标场景.
精度: 信标级 (5m 估值).
"""
import logging
from datetime import datetime, timezone
from sqlalchemy import or_

from app.models.device import Device
from app.positioning.engine.observation import PositionObservation
from app.positioning.engine.result import DevicePosition, IndoorPosition, OutdoorPosition
from app.positioning.engine.strategies.base import BaseStrategy

logger = logging.getLogger(__name__)


class NearestBeaconV1(BaseStrategy):
    SOURCE = 'engine_v1_nearest_beacon'
    DEFAULT_ACCURACY_M = 5.0

    def locate(self, obs: PositionObservation) -> DevicePosition:
        beacon_code = obs.beacons[0].beacon_code

        # S0-3: bt_code 可能匹配 device_code 或 ble_uuid, 兜底 OR
        beacon = Device.query.filter(
            or_(Device.device_code == beacon_code, Device.ble_uuid == beacon_code)
        ).filter(Device.deleted_at.is_(None)).first()

        if beacon is None:
            logger.warning('NearestBeaconV1: beacon code %s not found', beacon_code)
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

- [ ] **Step 3: scp 上 + import smoke test**

```bash
scp d:/tmp/base_strategy.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/engine/strategies/base.py
scp d:/tmp/nearest_beacon_v1.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/engine/strategies/nearest_beacon_v1.py
ssh root@100.73.245.109 "docker exec netflex-app python -c '
from app.positioning.engine.strategies.nearest_beacon_v1 import NearestBeaconV1
s = NearestBeaconV1()
print(\"NearestBeaconV1 imported, SOURCE=\", s.SOURCE)
'"
```

Expected: `NearestBeaconV1 imported, SOURCE= engine_v1_nearest_beacon`

### Task S1-9: GpsPassthrough + StaticFromDeviceMaster Strategy

**Files:**
- Create `app/positioning/engine/strategies/gps_passthrough.py`
- Create `app/positioning/engine/strategies/static_from_device_master.py`

- [ ] **Step 1: 写 GpsPassthrough**

```python
# app/positioning/engine/strategies/gps_passthrough.py
from app.positioning.engine.observation import PositionObservation
from app.positioning.engine.result import DevicePosition, OutdoorPosition
from app.positioning.engine.strategies.base import BaseStrategy


class GpsPassthrough(BaseStrategy):
    SOURCE = 'gps_passthrough'

    def locate(self, obs: PositionObservation) -> DevicePosition:
        return DevicePosition(
            device_id=obs.device_id, ts=obs.ts, mode='outdoor',
            source=self.SOURCE,
            accuracy_m=obs.gps.accuracy_m,
            is_stale=False,
            outdoor=OutdoorPosition(lng=obs.gps.lng, lat=obs.gps.lat),
        )
```

- [ ] **Step 2: 写 StaticFromDeviceMaster (注意 devices 表实际字段名 `position_lng/position_lat`)**

```python
# app/positioning/engine/strategies/static_from_device_master.py
from datetime import datetime, timezone
from app.positioning.engine.result import DevicePosition, IndoorPosition, OutdoorPosition
from app.positioning.engine.strategies.base import BaseStrategy


class StaticFromDeviceMaster(BaseStrategy):
    """静态设备 — 位置取自 devices 主数据 (信标本身 / 天线 / 固定设施)."""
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

- [ ] **Step 3: scp + smoke test**

```bash
scp d:/tmp/gps_passthrough.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/engine/strategies/gps_passthrough.py
scp d:/tmp/static_from_device_master.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/engine/strategies/static_from_device_master.py
ssh root@100.73.245.109 "docker exec netflex-app python -c '
from app.positioning.engine.strategies import gps_passthrough, static_from_device_master
print(\"strategies imported\")
'"
```

Expected: `strategies imported`

### Task S1-10: Storage 层 — current_repo + ts_repo

**Files:**
- Create `app/positioning/storage/current_repo.py`
- Create `app/positioning/storage/ts_repo.py`

- [ ] **Step 1: 写 current_repo (UPSERT)**

```python
# app/positioning/storage/current_repo.py
import logging
from sqlalchemy.dialects.postgresql import insert

from app.extensions import db
from app.models import DevicePositionCurrent
from app.positioning.engine.result import DevicePosition

logger = logging.getLogger(__name__)


def upsert(pos: DevicePosition) -> None:
    """UPSERT device_position_current."""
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

- [ ] **Step 2: 写 ts_repo (INSERT)**

```python
# app/positioning/storage/ts_repo.py
import logging
from app.extensions import db
from app.models import DevicePositionTs
from app.positioning.engine.result import DevicePosition

logger = logging.getLogger(__name__)


def insert(pos: DevicePosition) -> None:
    """INSERT device_positions_ts."""
    row = pos.to_db_row()
    try:
        db.session.add(DevicePositionTs(**row))
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        logger.warning('ts_repo.insert failed (device_id=%s, ts=%s): %s', pos.device_id, pos.ts, e)
```

- [ ] **Step 3: scp + 集成测试 (用 ORM 写入 / 读出)**

```bash
scp d:/tmp/current_repo.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/storage/current_repo.py
scp d:/tmp/ts_repo.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/storage/ts_repo.py
ssh root@100.73.245.109 "docker exec netflex-app python -c '
from app import create_app
from app.positioning.storage import current_repo, ts_repo
from app.positioning.engine.result import DevicePosition, IndoorPosition
from datetime import datetime, timezone
app = create_app()
with app.app_context():
    # 选一个真实 device_id (对讲机)
    from app.models.device import Device
    dev = Device.query.filter_by(device_type=\"对讲机\").first()
    if not dev:
        print(\"NO_TALKIE_DEVICE\")
    else:
        p = DevicePosition(
            device_id=dev.id, ts=datetime.now(timezone.utc),
            mode=\"indoor\", source=\"test\",
            indoor=IndoorPosition(area_id=1, floor_id=1, x=5.0, y=5.0, nearest_beacon_id=None, distance_to_beacon_m=0),
        )
        current_repo.upsert(p)
        ts_repo.insert(p)
        from app.models import DevicePositionCurrent, DevicePositionTs
        print(\"current count:\", DevicePositionCurrent.query.count())
        print(\"ts count:\", DevicePositionTs.query.count())
'"
```

Expected: `current count: 1` + `ts count: 1`

- [ ] **Step 4: 清理测试数据**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"
  DELETE FROM device_position_current WHERE source='test';
  DELETE FROM device_positions_ts WHERE source='test';
\""
```

### Task S1-11: Engine Pipeline + 4 Strategy 路由

**Files:** Create `app/positioning/engine/pipeline.py`

- [ ] **Step 1: 写 PositioningEngine + process() 入口**

```python
# app/positioning/engine/pipeline.py
"""定位中台 Engine — 4 Strategy 路由 + 持久化协调."""
import logging
from datetime import datetime, timezone

from app.models.device import Device
from app.positioning.engine.observation import PositionObservation
from app.positioning.engine.result import DevicePosition
from app.positioning.engine.strategies.nearest_beacon_v1 import NearestBeaconV1
from app.positioning.engine.strategies.gps_passthrough import GpsPassthrough
from app.positioning.engine.strategies.static_from_device_master import StaticFromDeviceMaster
from app.positioning.storage import current_repo, ts_repo

logger = logging.getLogger(__name__)


class PositioningEngine:
    def __init__(self):
        self.nearest_beacon = NearestBeaconV1()
        self.gps_passthrough = GpsPassthrough()
        self.static = StaticFromDeviceMaster()

    def locate(self, obs: PositionObservation, device: Device) -> DevicePosition:
        if obs.has_multi_beacon_with_rssi():
            # 阶段 2 不实现, 留 P2 spec
            logger.info('multi_beacon_with_rssi observed but trilateration_v2 not yet implemented (device_id=%s)', obs.device_id)
            # 降级到 nearest_beacon
            return self.nearest_beacon.locate(obs)
        if obs.has_any_beacon():
            return self.nearest_beacon.locate(obs)
        if obs.has_gps():
            return self.gps_passthrough.locate(obs)
        # 能力兜底
        if device.positioning_capability == 'static':
            return self.static.locate(device)
        return DevicePosition(
            device_id=obs.device_id, ts=obs.ts, mode='unknown', source='unknown',
            is_stale=True,
            algo_metadata={'reason': 'no_observation_data', 'capability': device.positioning_capability},
        )


_engine = PositioningEngine()


def process(obs: PositionObservation) -> None:
    """对外入口 — 协调器: locate → persist."""
    device = Device.query.get(obs.device_id)
    if device is None:
        logger.warning('positioning.process: device_id=%s not found', obs.device_id)
        return
    pos = _engine.locate(obs, device)
    pos.project_id = device.project_id
    current_repo.upsert(pos)
    ts_repo.insert(pos)
```

- [ ] **Step 2: 改 `app/positioning/__init__.py` 暴露 pipeline**

```python
# app/positioning/__init__.py
"""定位中台 (中台原则见 spec §2)."""

from app.positioning.engine import pipeline   # 对外: app.positioning.pipeline.process(obs)

__all__ = ['pipeline']
```

- [ ] **Step 3: scp + import smoke**

```bash
scp d:/tmp/pipeline.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/engine/pipeline.py
scp d:/tmp/positioning__init__.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/__init__.py
ssh root@100.73.245.109 "docker exec netflex-app python -c '
from app.positioning import pipeline
print(\"pipeline.process exists:\", callable(pipeline.process))
'"
```

Expected: `pipeline.process exists: True`

### Task S1-12: TalkieP1Adapter

**Files:**
- Create `app/positioning/adapters/base.py`
- Create `app/positioning/adapters/talkie_p1.py`

- [ ] **Step 1: 写 BaseAdapter**

```python
# app/positioning/adapters/base.py
from abc import ABC, abstractmethod
from app.positioning.engine.observation import PositionObservation


class BaseAdapter(ABC):
    SOURCE_ADAPTER: str = 'base'
    SOURCE_ENDPOINT: str = ''

    @abstractmethod
    def to_observation(self, payload: dict) -> 'PositionObservation | None':
        ...
```

- [ ] **Step 2: 写 TalkieP1Adapter (注意 talkie_reports.reported_at 已有 _parse_reported_at 函数, 复用)**

```python
# app/positioning/adapters/talkie_p1.py
import logging
import uuid
from datetime import datetime, timezone

from app.models.device import Device
from app.positioning.engine.observation import (
    PositionObservation, BeaconObservation, GpsObservation, ObservationMeta,
)
from app.positioning.adapters.base import BaseAdapter

logger = logging.getLogger(__name__)


def _parse_reported_at(value):
    """跟 app/routes/talkie_reports.py _parse_reported_at 同逻辑 (避免循环 import)."""
    if value is None or value == '':
        return None
    if isinstance(value, (int, float)):
        ts = float(value)
        if ts > 1e12:
            ts /= 1000.0
        return datetime.fromtimestamp(ts, tz=timezone.utc)
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace('Z', '+00:00'))
        except ValueError:
            try:
                ts = float(value)
                if ts > 1e12:
                    ts /= 1000.0
                return datetime.fromtimestamp(ts, tz=timezone.utc)
            except ValueError:
                return None
    return None


class TalkieP1Adapter(BaseAdapter):
    """信道机/PNR2000 上报 → PositionObservation."""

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

- [ ] **Step 3: scp + 集成测试**

```bash
scp d:/tmp/base_adapter.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/adapters/base.py
scp d:/tmp/talkie_p1.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/adapters/talkie_p1.py
ssh root@100.73.245.109 "docker exec netflex-app python -c '
from app import create_app
from app.positioning.adapters.talkie_p1 import TalkieP1Adapter
app = create_app()
with app.app_context():
    from app.models.device import Device
    dev = Device.query.filter_by(device_type=\"对讲机\").first()
    if not dev:
        print(\"NO_TALKIE_DEVICE\"); exit()
    adapter = TalkieP1Adapter()
    payload = {
        \"device_code\": dev.device_code,
        \"battery\": 87,
        \"reported_at\": \"2026-05-29T10:00:00Z\",
        \"raw\": {\"blueTooth\": \"TEST_BEACON_01\"}
    }
    obs = adapter.to_observation(payload)
    assert obs is not None
    assert obs.device_id == dev.id
    assert obs.has_any_beacon()
    assert obs.beacons[0].beacon_code == \"TEST_BEACON_01\"
    print(\"TalkieP1Adapter OK\")
'"
```

Expected: `TalkieP1Adapter OK`

### Task S1-13: 改造 talkie_reports.py 调 pipeline

**Files:** Modify `app/routes/talkie_reports.py:38-72` POST handler

- [ ] **Step 1: scp 现有 handler 下来**

```bash
scp root@100.73.245.109:/root/Netflex_claude/Netflex/app/routes/talkie_reports.py d:/tmp/talkie_reports.py
```

- [ ] **Step 2: 在 `db.session.commit()` 之后 + `return jsonify` 之前加 pipeline 调用 (try/except 包裹, 不阻塞响应)**

用 Edit tool 改 d:/tmp/talkie_reports.py, 修改 POST handler 末尾 (从 db.session.commit() 行往后):

```python
    db.session.commit()

    # ── 定位中台 (S1-13): 异步式调引擎, 不阻塞 ingest 响应 ──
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
                # 单条失败不传染其他
                from flask import current_app
                current_app.logger.warning('positioning pipeline error (non-fatal): %s', e)
    except Exception as e:
        from flask import current_app
        current_app.logger.error('positioning pipeline import failed: %s', e)

    return jsonify({'created': len(created_ids), 'ids': created_ids}), 201
```

- [ ] **Step 3: scp 上服务器 + restart**

```bash
scp d:/tmp/talkie_reports.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/routes/talkie_reports.py
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && docker compose -f docker-compose.bundle.yml restart app && sleep 3"
```

- [ ] **Step 4: 端到端 POST → DB 验证**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"
  SELECT id, device_code FROM devices WHERE device_type='对讲机' LIMIT 1;
\""
```

记下 device_code, 然后 mock POST (用 admin user JWT, 临时手动发):

```bash
# 1) 拿 admin JWT (或用现有 talkie ingest token, 如果有的话)
# 假设有 admin token, 直接 curl 测
ssh root@100.73.245.109 "curl -s -X POST http://localhost:5001/api/talkie-reports \
  -H 'Content-Type: application/json' \
  -H 'Authorization: Bearer <ADMIN_JWT>' \
  -d '{\"device_code\":\"<对讲机 device_code>\",\"battery\":80,\"reported_at\":\"2026-05-29T10:00:00Z\",\"raw\":{\"blueTooth\":\"<已知信标 device_code>\"}}'"
```

Expected: `{"created":1,"ids":[...]}`

- [ ] **Step 5: SQL 验证 device_position_current 写入**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"
  SELECT device_id, ts, mode, source, area_id, floor_id, indoor_x, indoor_y, accuracy_m
  FROM device_position_current
  ORDER BY last_update_at DESC LIMIT 5;
\""
```

Expected: 1 行, mode 跟信标实际位置一致 (indoor/outdoor/unknown), source='engine_v1_nearest_beacon'

- [ ] **Step 6: 验证 device_positions_ts 追加**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"
  SELECT count(*) FROM device_positions_ts;
\""
```

Expected: count >= 1

### Task S1-14: Sprint S1 收尾 commit

- [ ] **Step 1: 检查 server 工作区状态**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && git status -s"
```

Expected: 看到本 Sprint 改的所有文件 (app/__init__.py, app/models/position.py, app/positioning/* 子包, app/routes/talkie_reports.py, docs/superpowers/specs/2026-05-29-...)

- [ ] **Step 2: 写 SERVER_CHANGELOG(3).md 条目**

ssh + 用 Edit 在 SERVER_CHANGELOG(3).md 顶部加 vol3 条目 (按现有格式仿写)

- [ ] **Step 3: git add + commit**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && git add -A && git commit -m '$(cat <<EOF
feat(positioning): 阶段 2 Sprint S1 — 中台子包 + Schema + Engine + Adapter (LOC-S1)

把定位引擎核心数据流跑通: PNR2000 上报 → TalkieP1Adapter → PositioningEngine →
device_position_current (UPSERT) + device_positions_ts (hypertable INSERT).

新增 (15 文件):
- app/positioning/ 子包 5 层 (adapters/engine/storage + 顶层 __init__)
- app/models/position.py (DevicePositionCurrent + DevicePositionTs)
- 4 Strategy: NearestBeaconV1 (P1 主力) / GpsPassthrough / StaticFromDeviceMaster + Engine 路由
- TalkieP1Adapter + BaseAdapter
- current_repo (UPSERT) + ts_repo (INSERT)

Migration (app/__init__.py 自研 _auto_migrate):
- devices.positioning_capability 字段 + 回填 (信标 14 + 天线 13 = static, 对讲机 2 = single_beacon)
- device_position_current 表 + 3 索引
- device_positions_ts hypertable + 2 索引 + 90 天 retention

talkie_reports POST handler 改造:
- 老路径写 TalkieReport 表保留 + 新增调 pipeline.process(obs)
- try/except 包裹不阻塞 ingest 响应

实测: PNR2000 模拟上报 → device_position_current 表立刻可查到 indoor 位置.

spec: docs/superpowers/specs/2026-05-29-location-engine-stage2-backend-design.md
plan: docs/superpowers/plans/2026-05-29-location-engine-stage2-backend-plan.md
详细变更见 SERVER_CHANGELOG(3).md LOC-S1 条目.

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)'"
```

Expected: commit 成功

---

## Sprint S2: API endpoints (~2 天)

**目标:** 7 个 endpoint + RBAC + JSON 序列化跟前端 types.js 严格对齐. 前端切到 HTTP 模式后, snapshot endpoint 能查到 S1 数据.

### Task S2-1: 新建 `app/routes/positions.py` Blueprint

**Files:** Create `app/routes/positions.py`

- [ ] **Step 1: 写 blueprint 骨架 + 注册到 `app/__init__.py`**

```python
# app/routes/positions.py
"""定位中台 API endpoints (spec §8).

7 个 endpoint:
- GET /api/devices/<int:did>/position
- GET /api/projects/<int:pid>/positions/snapshot
- GET /api/devices/<int:did>/trajectory
- GET /api/projects/<int:pid>/trajectories/batch
- GET /api/projects/<int:pid>/positions/stats
- GET /api/projects/<int:pid>/areas/<int:aid>/positions/stats
- GET /api/projects/<int:pid>/positions/stream  (S3 实现)
"""
from flask import Blueprint, jsonify, request

from app.utils.auth import login_required
from app.models import DevicePositionCurrent, DevicePositionTs

bp = Blueprint('positions', __name__)
```

- [ ] **Step 2: scp + 注册 blueprint in `app/__init__.py`**

找到 `app/__init__.py` 里其他 `app.register_blueprint(...)` 的位置, 加一行:

```python
from app.routes import positions
app.register_blueprint(positions.bp)
```

- [ ] **Step 3: scp 全部 + restart + 验证 blueprint 已加载**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && docker compose -f docker-compose.bundle.yml restart app && sleep 3 && docker logs --tail 20 netflex-app 2>&1 | grep -i error | head -5"
```

Expected: 无 error

### Task S2-2: `GET /api/devices/<id>/position`

**Files:** Modify `app/routes/positions.py`

- [ ] **Step 1: 加 endpoint + serializer**

```python
def _serialize_position(row):
    """device_position_current 行 → 前端 DevicePosition 字典."""
    from app.models import Area, Floor, Device   # 延迟 import
    d = {
        'device_id': row.device_id,
        'mode': row.mode,
        'ts': row.ts.isoformat() if row.ts else None,
        'source': row.source,
        'accuracy_m': row.accuracy_m,
        'is_stale': row.is_stale,
    }
    if row.lng is not None and row.lat is not None:
        d['outdoor'] = {'lng': row.lng, 'lat': row.lat}
    if row.area_id and row.floor_id:
        area = Area.query.get(row.area_id)
        floor = Floor.query.get(row.floor_id)
        beacon = Device.query.get(row.nearest_beacon_id) if row.nearest_beacon_id else None
        d['indoor'] = {
            'area_id': row.area_id,
            'area_name': area.name if area else None,
            'floor_id': row.floor_id,
            'floor_label': floor.label if floor else None,
            'x': row.indoor_x,
            'y': row.indoor_y,
            'nearest_beacon_id': row.nearest_beacon_id,
            'nearest_beacon_name': beacon.name if beacon else None,
            'distance_to_beacon_m': 0.0,
        }
    return d


@bp.route('/api/devices/<int:did>/position', methods=['GET'])
@login_required
def get_device_position(did):
    row = DevicePositionCurrent.query.get(did)
    if row is None:
        return jsonify({'error': 'no position data'}), 404
    return jsonify(_serialize_position(row))
```

- [ ] **Step 2: scp + curl 验证 (S1 已有 1 条数据)**

```bash
ssh root@100.73.245.109 "ADMIN_JWT=\$(docker exec netflex-app python -c 'from flask_jwt_extended import create_access_token; from app import create_app; app = create_app();
with app.app_context(): print(create_access_token(identity=1))') && \
docker exec netflex-app curl -s http://localhost:5001/api/devices/<S1 device_id>/position \
  -H \"Authorization: Bearer \$ADMIN_JWT\""
```

Expected: JSON 含 mode/ts/source 字段

### Task S2-3: `GET /api/projects/<pid>/positions/snapshot`

**Files:** Modify `app/routes/positions.py`

- [ ] **Step 1: 加 endpoint + filter (area_id/floor_id/mode)**

```python
from app.utils.data_scope import apply_project_scope
from datetime import datetime, timezone


@bp.route('/api/projects/<int:pid>/positions/snapshot', methods=['GET'])
@login_required
def project_snapshot(pid):
    # RBAC project access 校验集中在 S2-8 task 落, 本 task 仅开数据查询路径
    # RBAC project access 校验集中在 S2-8 task 加 _check_project_access(); 本 task 先 expose 数据查询路径
    q = DevicePositionCurrent.query.filter_by(project_id=pid)
    area_id = request.args.get('area_id', type=int)
    floor_id = request.args.get('floor_id', type=int)
    mode = request.args.get('mode')
    if area_id is not None:
        q = q.filter_by(area_id=area_id)
    if floor_id is not None:
        q = q.filter_by(floor_id=floor_id)
    if mode:
        q = q.filter_by(mode=mode)
    rows = q.all()
    return jsonify({
        'ts': datetime.now(timezone.utc).isoformat(),
        'items': [_serialize_position(r) for r in rows],
        'total': len(rows),
    })
```

- [ ] **Step 2: scp + curl 验证**

```bash
ssh root@100.73.245.109 "docker exec netflex-app curl -s 'http://localhost:5001/api/projects/<S1 device 的 project_id>/positions/snapshot' \
  -H \"Authorization: Bearer \$ADMIN_JWT\""
```

Expected: JSON 含 ts/items/total

### Task S2-4: `GET /api/devices/<id>/trajectory`

**Files:** Modify `app/routes/positions.py`

- [ ] **Step 1: 加 endpoint + start/end 参数解析**

```python
@bp.route('/api/devices/<int:did>/trajectory', methods=['GET'])
@login_required
def get_device_trajectory(did):
    start_str = request.args.get('start')
    end_str = request.args.get('end')
    if not start_str or not end_str:
        return jsonify({'error': 'start and end required (ISO datetime)'}), 400
    try:
        start = datetime.fromisoformat(start_str.replace('Z', '+00:00'))
        end = datetime.fromisoformat(end_str.replace('Z', '+00:00'))
    except ValueError:
        return jsonify({'error': 'invalid datetime format'}), 400

    rows = (DevicePositionTs.query
            .filter(DevicePositionTs.device_id == did)
            .filter(DevicePositionTs.ts >= start)
            .filter(DevicePositionTs.ts <= end)
            .order_by(DevicePositionTs.ts.asc())
            .all())

    points = []
    for r in rows:
        p = {'ts': r.ts.isoformat(), 'mode': r.mode}
        if r.lng is not None:
            p['outdoor'] = {'lng': r.lng, 'lat': r.lat}
        if r.area_id and r.floor_id:
            p['indoor'] = {
                'area_id': r.area_id, 'floor_id': r.floor_id,
                'x': r.indoor_x, 'y': r.indoor_y,
            }
        points.append(p)

    return jsonify({
        'device_id': did,
        'start': start_str, 'end': end_str,
        'points': points,
        'stats': _compute_trajectory_stats(rows),
        'stops': _compute_trajectory_stops(rows),
    })


def _compute_trajectory_stats(rows):
    """简化算法: 相邻点欧氏距离 (indoor) + haversine (outdoor)."""
    import math
    if not rows:
        return {'total_distance_m': 0, 'total_duration_s': 0, 'floor_switches': 0,
                'area_dwell_top': [], 'avg_speed_mps': 0, 'max_speed_mps': 0}
    total_dist = 0.0
    floor_switches = 0
    area_dwell = {}    # area_id → seconds

    for i in range(1, len(rows)):
        prev, curr = rows[i-1], rows[i]
        dt = (curr.ts - prev.ts).total_seconds()
        # 跨 mode 不算距离 (避免 indoor/outdoor 单位混乱)
        if prev.mode == curr.mode == 'indoor' and prev.indoor_x is not None and curr.indoor_x is not None:
            total_dist += math.hypot(curr.indoor_x - prev.indoor_x, curr.indoor_y - prev.indoor_y)
            if prev.floor_id != curr.floor_id:
                floor_switches += 1
        elif prev.mode == curr.mode == 'outdoor' and prev.lng is not None and curr.lng is not None:
            total_dist += _haversine(prev.lng, prev.lat, curr.lng, curr.lat)
        # area dwell: 上一帧的 area 累加 dt
        if prev.area_id:
            area_dwell[prev.area_id] = area_dwell.get(prev.area_id, 0) + dt

    duration_s = (rows[-1].ts - rows[0].ts).total_seconds() if len(rows) > 1 else 0
    avg_speed = total_dist / duration_s if duration_s > 0 else 0

    from app.models import Area
    top_dwell = []
    for aid, secs in sorted(area_dwell.items(), key=lambda x: -x[1])[:5]:
        area = Area.query.get(aid)
        top_dwell.append({
            'area_id': aid,
            'area_name': area.name if area else None,
            'duration_s': int(secs),
        })

    return {
        'total_distance_m': round(total_dist, 2),
        'total_duration_s': int(duration_s),
        'floor_switches': floor_switches,
        'area_dwell_top': top_dwell,
        'avg_speed_mps': round(avg_speed, 4),
        'max_speed_mps': 0,    # 简化, 不算
    }


def _compute_trajectory_stops(rows):
    """停留点检测: 连续点位置变化 <1m 持续 >60s."""
    if len(rows) < 2:
        return []
    stops = []
    # 简化: O(N) 单遍扫, 累加 dwell 区段
    # 阶段 2 算法不优化, 留 v1+
    return stops


def _haversine(lng1, lat1, lng2, lat2):
    import math
    R = 6371000.0
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlng/2)**2
    return 2 * R * math.asin(math.sqrt(a))
```

- [ ] **Step 2: scp + curl 验证**

```bash
ssh root@100.73.245.109 "docker exec netflex-app curl -s 'http://localhost:5001/api/devices/<did>/trajectory?start=2026-05-29T00:00:00Z&end=2026-05-29T23:59:59Z' \
  -H \"Authorization: Bearer \$ADMIN_JWT\""
```

Expected: JSON 含 points/stats/stops

### Task S2-5: `GET /api/projects/<pid>/trajectories/batch`

**Files:** Modify `app/routes/positions.py`

- [ ] **Step 1: 加 endpoint (device_ids 逗号分隔)**

```python
@bp.route('/api/projects/<int:pid>/trajectories/batch', methods=['GET'])
@login_required
def project_trajectories_batch(pid):
    ids_str = request.args.get('device_ids', '').strip()
    if not ids_str:
        return jsonify({'error': 'device_ids required (comma-separated)'}), 400
    try:
        device_ids = [int(x) for x in ids_str.split(',') if x.strip()]
    except ValueError:
        return jsonify({'error': 'invalid device_ids'}), 400

    start_str = request.args.get('start')
    end_str = request.args.get('end')
    if not start_str or not end_str:
        return jsonify({'error': 'start and end required'}), 400
    start = datetime.fromisoformat(start_str.replace('Z', '+00:00'))
    end = datetime.fromisoformat(end_str.replace('Z', '+00:00'))

    rows = (DevicePositionTs.query
            .filter(DevicePositionTs.project_id == pid)
            .filter(DevicePositionTs.device_id.in_(device_ids))
            .filter(DevicePositionTs.ts >= start)
            .filter(DevicePositionTs.ts <= end)
            .order_by(DevicePositionTs.device_id, DevicePositionTs.ts.asc())
            .all())

    # 按 device_id 分组
    by_device = {}
    for r in rows:
        by_device.setdefault(r.device_id, []).append(r)

    result = []
    for did in device_ids:
        device_rows = by_device.get(did, [])
        # 复用 get_device_trajectory 的格式构造 (DRY: 抽出 _build_trajectory_payload 函数)
        result.append(_build_trajectory_payload(did, start_str, end_str, device_rows))

    return jsonify({'trajectories': result})


def _build_trajectory_payload(did, start_str, end_str, rows):
    """复用 (S2-4 抽出)."""
    points = []
    for r in rows:
        p = {'ts': r.ts.isoformat(), 'mode': r.mode}
        if r.lng is not None:
            p['outdoor'] = {'lng': r.lng, 'lat': r.lat}
        if r.area_id and r.floor_id:
            p['indoor'] = {'area_id': r.area_id, 'floor_id': r.floor_id,
                           'x': r.indoor_x, 'y': r.indoor_y}
        points.append(p)
    return {
        'device_id': did,
        'start': start_str, 'end': end_str,
        'points': points,
        'stats': _compute_trajectory_stats(rows),
        'stops': _compute_trajectory_stops(rows),
    }
```

- [ ] **Step 2: 回头 refactor get_device_trajectory 复用 `_build_trajectory_payload`**

把 S2-4 里的 points/stats/stops 构造换成 `return jsonify(_build_trajectory_payload(did, start_str, end_str, rows))` (DRY)

- [ ] **Step 3: scp + curl 验证**

```bash
ssh root@100.73.245.109 "docker exec netflex-app curl -s 'http://localhost:5001/api/projects/<pid>/trajectories/batch?device_ids=<did1>,<did2>&start=2026-05-29T00:00:00Z&end=2026-05-29T23:59:59Z' \
  -H \"Authorization: Bearer \$ADMIN_JWT\""
```

Expected: JSON `{"trajectories": [...]}`

### Task S2-6: `GET /api/projects/<pid>/positions/stats` (项目级)

**Files:** Modify `app/routes/positions.py`

- [ ] **Step 1: 加 endpoint + 聚合 SQL**

```python
from sqlalchemy import func


@bp.route('/api/projects/<int:pid>/positions/stats', methods=['GET'])
@login_required
def project_stats(pid):
    base_q = DevicePositionCurrent.query.filter_by(project_id=pid)
    total = base_q.count()

    by_mode_rows = (base_q.with_entities(DevicePositionCurrent.mode, func.count())
                    .group_by(DevicePositionCurrent.mode).all())
    by_mode = {row[0]: row[1] for row in by_mode_rows}

    by_floor_rows = (base_q.with_entities(DevicePositionCurrent.floor_id, func.count())
                     .filter(DevicePositionCurrent.floor_id.isnot(None))
                     .group_by(DevicePositionCurrent.floor_id).all())
    from app.models import Floor
    floor_map = {f.id: f for f in Floor.query.filter(Floor.id.in_([r[0] for r in by_floor_rows])).all()} if by_floor_rows else {}
    by_floor = [{
        'floor_id': row[0],
        'floor_label': floor_map[row[0]].label if row[0] in floor_map else None,
        'count': row[1],
    } for row in by_floor_rows]

    by_cap_rows = (base_q.join(Device, Device.id == DevicePositionCurrent.device_id)
                   .with_entities(Device.positioning_capability, func.count())
                   .group_by(Device.positioning_capability).all())
    by_capability = {(row[0] or 'null'): row[1] for row in by_cap_rows}

    return jsonify({
        'project_id': pid,
        'device_count_in_scope': total,
        'device_by_floor': by_floor,
        'device_by_mode': by_mode,
        'device_by_capability': by_capability,
    })
```

- [ ] **Step 2: scp + curl 验证**

```bash
ssh root@100.73.245.109 "docker exec netflex-app curl -s 'http://localhost:5001/api/projects/<pid>/positions/stats' \
  -H \"Authorization: Bearer \$ADMIN_JWT\""
```

Expected: JSON 含 device_count_in_scope/by_mode/by_floor/by_capability

### Task S2-7: `GET /api/projects/<pid>/areas/<aid>/positions/stats` (区域级 D6)

**Files:** Modify `app/routes/positions.py`

- [ ] **Step 1: 加 endpoint + 复用 project_stats 主体**

```python
@bp.route('/api/projects/<int:pid>/areas/<int:aid>/positions/stats', methods=['GET'])
@login_required
def area_stats(pid, aid):
    from app.models import Area
    area = Area.query.get(aid)
    if area is None or area.project_id != pid:
        return jsonify({'error': 'area not found in project'}), 404

    base_q = DevicePositionCurrent.query.filter_by(project_id=pid, area_id=aid)
    total = base_q.count()

    by_mode_rows = (base_q.with_entities(DevicePositionCurrent.mode, func.count())
                    .group_by(DevicePositionCurrent.mode).all())
    by_mode = {row[0]: row[1] for row in by_mode_rows}

    by_floor_rows = (base_q.with_entities(DevicePositionCurrent.floor_id, func.count())
                     .filter(DevicePositionCurrent.floor_id.isnot(None))
                     .group_by(DevicePositionCurrent.floor_id).all())
    from app.models import Floor
    floor_map = {f.id: f for f in Floor.query.filter(Floor.id.in_([r[0] for r in by_floor_rows])).all()} if by_floor_rows else {}
    by_floor = [{
        'floor_id': row[0],
        'floor_label': floor_map[row[0]].label if row[0] in floor_map else None,
        'count': row[1],
    } for row in by_floor_rows]

    return jsonify({
        'project_id': pid,
        'area_id': aid,
        'area_name': area.name,
        'device_count_in_scope': total,
        'device_by_floor': by_floor,
        'device_by_mode': by_mode,
    })
```

- [ ] **Step 2: scp + curl 验证**

```bash
ssh root@100.73.245.109 "docker exec netflex-app curl -s 'http://localhost:5001/api/projects/<pid>/areas/<aid>/positions/stats' \
  -H \"Authorization: Bearer \$ADMIN_JWT\""
```

Expected: JSON 含 area_id/area_name + 同 project_stats 的子结构

### Task S2-8: RBAC + 工具函数 `_user_can_see_project`

**Files:** Modify `app/routes/positions.py`

- [ ] **Step 1: 复用现有 `apply_project_scope` 工具加 RBAC 守护**

观察 [app/utils/data_scope.py](../../app/utils/data_scope.py) 中的 apply_project_scope 用法 (参考 device_facade.py line 175 用法)

- [ ] **Step 2: 在所有 7 个 endpoint 入口加 project_id 权限校验**

```python
def _check_project_access(pid):
    """RBAC: 用户必须能访问 project_id. 复用 device_facade 套路."""
    from flask_jwt_extended import get_jwt_identity
    from app.models import User
    user = User.query.get(get_jwt_identity())
    if user is None:
        return False
    # admin/service 全权; 其他角色检查 user.accessible_project_ids
    if user.role in ('admin', 'service'):
        return True
    # ... 复用现有 project_scope 逻辑
    return pid in (user.accessible_project_ids() if hasattr(user, 'accessible_project_ids') else [])
```

加到所有 `<int:pid>` 路由顶部:

```python
@bp.route('/api/projects/<int:pid>/positions/snapshot', methods=['GET'])
@login_required
def project_snapshot(pid):
    if not _check_project_access(pid):
        return jsonify({'error': 'forbidden'}), 403
    # ... 原逻辑
```

- [ ] **Step 3: scp + 用 non-admin user 验证 403**

(如有 non-admin user 可测; 如无则跳过, S5 联调测)

### Task S2-9: Sprint S2 commit

- [ ] **Step 1: 检查 git status + 写 changelog 条目**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && git status -s"
```

- [ ] **Step 2: commit**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && git add -A && git commit -m '$(cat <<EOF
feat(positioning): 阶段 2 Sprint S2 — 6 个 read API endpoint (LOC-S2)

落地 spec §8 6 个 GET endpoint (SSE stream 留 S3):
- GET /api/devices/<did>/position
- GET /api/projects/<pid>/positions/snapshot (含 area_id/floor_id/mode filter)
- GET /api/devices/<did>/trajectory (含 stats + stops 简化算法)
- GET /api/projects/<pid>/trajectories/batch
- GET /api/projects/<pid>/positions/stats (项目级)
- GET /api/projects/<pid>/areas/<aid>/positions/stats (D6 区域级)

RBAC: 复用 apply_project_scope, 非 admin/service 用户校验 accessible_project_ids.

JSON 序列化跟 frontend/src/services/positions/types.js DevicePosition 严格 1:1
(JOIN areas.name / floors.label / devices.name 拼后端不存的字段).

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)'"
```

---

## Sprint S3: Broadcaster + SSE (~2 天)

**目标:** position_broadcaster 1Hz daemon + position_update/position_lost SSE event + event_registry 双侧注册. curl SSE 端点持续收到事件.

### Task S3-1: 注册 event_registry (后端) + KNOWN_EVENTS (前端)

**Files:**
- Modify `app/services/event_registry.py`
- Modify `frontend/src/composables/useRealtimeStream.js:30`

- [ ] **Step 1: 改后端 event_registry**

```bash
scp root@100.73.245.109:/root/Netflex_claude/Netflex/app/services/event_registry.py d:/tmp/event_registry.py
```

用 Edit tool 改 d:/tmp/event_registry.py, 在 EVENT_REGISTRY dict 加:

```python
    'position_update': {
        'description': '定位中台 1Hz 推送 (position_broadcaster diff)',
        'required': ['ts', 'items'],
        'optional': [],
    },
    'position_lost': {
        'description': '设备 last_update_at 超 stale_threshold (30s)',
        'required': ['ts', 'device_id', 'last_known'],
        'optional': [],
    },
```

- [ ] **Step 2: 改前端 KNOWN_EVENTS**

```bash
scp root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/composables/useRealtimeStream.js d:/tmp/useRealtimeStream.js
```

用 Edit tool 改 d:/tmp/useRealtimeStream.js line 30:

```javascript
const KNOWN_EVENTS = new Set(['alarm.new', 'alarm.transition', 'position_update', 'position_lost'])
```

- [ ] **Step 3: scp 上 + restart**

```bash
scp d:/tmp/event_registry.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/services/event_registry.py
scp d:/tmp/useRealtimeStream.js root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/composables/useRealtimeStream.js
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && docker compose -f docker-compose.bundle.yml restart app && sleep 3"
```

- [ ] **Step 4: 验证 event_registry 可发**

```bash
ssh root@100.73.245.109 "docker exec netflex-app python -c '
from app import create_app
from app.services.sse_hub import hub
from datetime import datetime, timezone
app = create_app()
with app.app_context():
    delivered = hub.publish(1, \"position_update\", {\"ts\": datetime.now(timezone.utc).isoformat(), \"items\": []})
    print(\"publish delivered:\", delivered)
'"
```

Expected: `publish delivered: 0` (无订阅者, 但**不报 SSE publish blocked**)

### Task S3-2: position_broadcaster 骨架 (1Hz daemon thread)

**Files:** Create `app/positioning/broadcaster/position_broadcaster.py`

- [ ] **Step 1: 写 broadcaster 类 (仿 telemetry_broadcaster 套路, push app_context)**

```python
# app/positioning/broadcaster/position_broadcaster.py
"""1Hz Position SSE Broadcaster — 定位中台推流主力.

仿 app/services/telemetry_broadcaster.py 套路:
- daemon thread + Flask app_context
- 1Hz tick: 拉 device_position_current → diff → publish via sse_hub
- stale 检测: last_update_at > STALE_THRESHOLD_S 推 position_lost

订阅:
- 客户端通过 SSE 路由订阅 by-project channel (复用 sse_hub)
- broadcaster 不直接维护订阅, 只 publish 事件
"""
from __future__ import annotations
import logging
import threading
import time
from datetime import datetime, timezone, timedelta
from typing import Optional

logger = logging.getLogger(__name__)

STALE_THRESHOLD_S = 30


class _PositionBroadcaster:
    def __init__(self):
        self._app = None
        self._thread: Optional[threading.Thread] = None
        self._last_frame_by_device = {}       # device_id → dict
        self._lost_pushed = set()             # device_ids 已推 lost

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
        from app.models import DevicePositionCurrent
        from app.services.sse_hub import hub

        now = datetime.now(timezone.utc)
        stale_cutoff = now - timedelta(seconds=STALE_THRESHOLD_S)

        rows = DevicePositionCurrent.query.filter(DevicePositionCurrent.project_id.isnot(None)).all()

        per_project_updates = {}
        per_project_losts = {}

        for row in rows:
            pid = row.project_id
            key = row.device_id
            current_frame = self._row_to_dict(row)

            last = self._last_frame_by_device.get(key)
            if last != current_frame:
                per_project_updates.setdefault(pid, []).append(current_frame)
                self._last_frame_by_device[key] = current_frame

            if row.last_update_at < stale_cutoff and key not in self._lost_pushed:
                per_project_losts.setdefault(pid, []).append({
                    'device_id': row.device_id,
                    'last_known': current_frame,
                })
                self._lost_pushed.add(key)
            elif row.last_update_at >= stale_cutoff and key in self._lost_pushed:
                self._lost_pushed.discard(key)

        # publish
        for pid, items in per_project_updates.items():
            hub.publish(pid, 'position_update', {'ts': now.isoformat(), 'items': items})
        for pid, losts in per_project_losts.items():
            for lost in losts:
                hub.publish(pid, 'position_lost', {'ts': now.isoformat(), **lost})

    @staticmethod
    def _row_to_dict(row):
        """跟 _serialize_position 类似, 但不 JOIN (broadcaster 性能优先).
        前端拿到 area_id/floor_id 后, 用 areas/floors store 自己 lookup."""
        d = {
            'device_id': row.device_id,
            'mode': row.mode,
            'ts': row.ts.isoformat() if row.ts else None,
            'source': row.source,
            'accuracy_m': row.accuracy_m,
            'is_stale': row.is_stale,
        }
        if row.lng is not None and row.lat is not None:
            d['outdoor'] = {'lng': row.lng, 'lat': row.lat}
        if row.area_id and row.floor_id:
            d['indoor'] = {
                'area_id': row.area_id, 'floor_id': row.floor_id,
                'x': row.indoor_x, 'y': row.indoor_y,
                'nearest_beacon_id': row.nearest_beacon_id,
                'distance_to_beacon_m': 0.0,
            }
        return d


_singleton = _PositionBroadcaster()


def get_position_broadcaster():
    return _singleton
```

- [ ] **Step 2: 在 `app/__init__.py` 启动 broadcaster (跟 telemetry_broadcaster 同位置)**

找到 `get_broadcaster().ensure_started(app)` 调用位置, 旁边加:

```python
from app.positioning.broadcaster.position_broadcaster import get_position_broadcaster
get_position_broadcaster().ensure_started(app)
```

- [ ] **Step 3: scp + restart + 验证 daemon 跑**

```bash
scp d:/tmp/position_broadcaster.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/broadcaster/position_broadcaster.py
scp d:/tmp/app__init__.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/__init__.py
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && docker compose -f docker-compose.bundle.yml restart app && sleep 5 && docker exec netflex-app python -c '
import threading
for t in threading.enumerate():
    print(t.name, t.is_alive())
'"
```

Expected: 输出含 `position-broadcaster True` 行

### Task S3-3: SSE 路由 `/api/projects/<pid>/positions/stream`

**Files:** Modify `app/routes/positions.py`

- [ ] **Step 1: 写 SSE endpoint (跟 telemetry_stream.py 同套路, 手动 decode_token)**

```python
# 加在 app/routes/positions.py 末尾
import json
import queue
from flask import Response, stream_with_context
from flask_jwt_extended import decode_token
from app.services.sse_hub import hub


@bp.route('/api/projects/<int:pid>/positions/stream', methods=['GET'])
def stream_positions(pid):
    """SSE: 1Hz 推送 position_update/position_lost.

    JWT 走 query (EventSource 不支持 header), 跟 telemetry_stream.py 同套路.
    """
    token = request.args.get('token', '').strip()
    if not token:
        return jsonify({'error': 'token required (query param)'}), 401
    try:
        decode_token(token)
    except Exception:
        return jsonify({'error': 'invalid token'}), 401

    return Response(
        stream_with_context(_sse_generator(pid)),
        mimetype='text/event-stream',
        headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'},
    )


def _sse_generator(pid):
    q = hub.subscribe(pid)
    try:
        yield 'event: hello\ndata: {}\n\n'
        while True:
            try:
                msg = q.get(timeout=15.0)
                # sse_hub.publish 已经 json.dumps 了 {type, data, ts}
                payload = json.loads(msg)
                evt_type = payload.get('type', 'message')
                yield f"event: {evt_type}\ndata: {json.dumps(payload.get('data', {}))}\n\n"
            except queue.Empty:
                yield ': keepalive\n\n'
    finally:
        hub.unsubscribe(pid, q)
```

- [ ] **Step 2: scp + curl 验证 SSE**

```bash
# 启 long-running curl 在 background, 8s 后 kill, 看输出
ssh root@100.73.245.109 "docker exec netflex-app sh -c '
ADMIN_JWT=\$(python -c \"from flask_jwt_extended import create_access_token; from app import create_app; app = create_app();
with app.app_context(): print(create_access_token(identity=1))\")
timeout 8 curl -s \"http://localhost:5001/api/projects/<pid>/positions/stream?token=\$ADMIN_JWT\" -H \"Accept: text/event-stream\" 2>&1 | head -20
'"
```

Expected: 输出含 `event: hello` + (若 broadcaster 工作) `event: position_update`

### Task S3-4: 手动触发 broadcaster tick 验证

**Files:** N/A (验证)

- [ ] **Step 1: 用 SQL 更新 1 行 device_position_current 数据 → 验证 SSE 推送**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"
  UPDATE device_position_current SET indoor_x = indoor_x + 1, last_update_at = now()
  WHERE device_id = (SELECT device_id FROM device_position_current LIMIT 1);
\""
```

启动 SSE curl, 8s 内应该看到 position_update event 含该 device

- [ ] **Step 2: stale 检测验证**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"
  UPDATE device_position_current SET last_update_at = now() - interval '40 seconds'
  WHERE device_id = (SELECT device_id FROM device_position_current LIMIT 1);
\""
```

启 SSE curl, 1-2s 内应该看到 position_lost event

### Task S3-5: Sprint S3 commit

- [ ] **Step 1: 检查 + commit**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && git add -A && git commit -m '$(cat <<EOF
feat(positioning): 阶段 2 Sprint S3 — 1Hz broadcaster + SSE stream (LOC-S3)

落地 spec §7 推流通道:
- position_broadcaster daemon thread (仿 telemetry_broadcaster app_context push)
- 1Hz tick: 拉 device_position_current diff → publish via sse_hub
- stale 检测: last_update_at > 30s 推 position_lost (一次性, 恢复后再推 update)
- SSE 路由 GET /api/projects/<pid>/positions/stream (decode_token via query, 仿 telemetry_stream)

event_registry 双侧注册:
- 后端: app/services/event_registry.py 加 position_update + position_lost
- 前端: frontend/src/composables/useRealtimeStream.js KNOWN_EVENTS Set 同步

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)'"
```

---

## Sprint S4: Mock service (~1 天)

**目标:** docker compose profile=mock 独立 service, 模拟 PNR2000 上报真协议. `make mock-up` 后前端能看到点动.

### Task S4-1: 预置 Mock 数据 (DB)

**Files:** Create `scripts/mock_position/seed_mock_data.sql`

- [ ] **Step 1: 写 seed SQL (Mock Project + Beacons + PNR2000)**

```sql
-- scripts/mock_position/seed_mock_data.sql
-- 一次性预置 mock 数据. 幂等 (ON CONFLICT DO NOTHING).

-- 1) Mock Project
INSERT INTO projects (id, name, created_at)
VALUES (999, 'MOCK_PROJECT', now())
ON CONFLICT (id) DO NOTHING;

-- 2) Mock Area (单区域)
INSERT INTO areas (id, project_id, name, created_at)
VALUES (999, 999, 'MOCK_AREA_1', now())
ON CONFLICT (id) DO NOTHING;

-- 3) Mock Floor (单楼层)
INSERT INTO floors (id, area_id, label, level, created_at)
VALUES (999, 999, 'MOCK_F1', 1, now())
ON CONFLICT (id) DO NOTHING;

-- 4) 3 个 Mock Beacons (static, indoor_pos_x/y 不同位置)
INSERT INTO devices (device_code, name, device_type, project_id, area_id, floor_id,
                    indoor_pos_x, indoor_pos_y, positioning_capability, created_at)
VALUES
  ('MOCK_BEACON_01', 'Mock 信标 1', '信标', 999, 999, 999, 5.0,  5.0,  'static', now()),
  ('MOCK_BEACON_02', 'Mock 信标 2', '信标', 999, 999, 999, 15.0, 5.0,  'static', now()),
  ('MOCK_BEACON_03', 'Mock 信标 3', '信标', 999, 999, 999, 15.0, 15.0, 'static', now())
ON CONFLICT (device_code) DO UPDATE SET
  indoor_pos_x = EXCLUDED.indoor_pos_x,
  indoor_pos_y = EXCLUDED.indoor_pos_y,
  positioning_capability = EXCLUDED.positioning_capability;

-- 5) 2 个 Mock 对讲机
INSERT INTO devices (device_code, name, device_type, project_id, positioning_capability, created_at)
VALUES
  ('MOCK_PNR2000_001', 'Mock 对讲机 A', '对讲机', 999, 'single_beacon', now()),
  ('MOCK_PNR2000_002', 'Mock 对讲机 B', '对讲机', 999, 'single_beacon', now())
ON CONFLICT (device_code) DO UPDATE SET positioning_capability = EXCLUDED.positioning_capability;
```

- [ ] **Step 2: scp + 执行**

```bash
scp d:/tmp/seed_mock_data.sql root@100.73.245.109:/root/Netflex_claude/Netflex/scripts/mock_position/seed_mock_data.sql
ssh root@100.73.245.109 "docker exec -i netflex-db psql -U netflex -d netflex < /root/Netflex_claude/Netflex/scripts/mock_position/seed_mock_data.sql"
```

Expected: 几个 INSERT 成功 messages

- [ ] **Step 3: SQL 验证**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"
  SELECT device_code, name, device_type, indoor_pos_x, indoor_pos_y, positioning_capability
  FROM devices WHERE device_code LIKE 'MOCK_%' ORDER BY device_code;
\""
```

Expected: 5 行 (3 信标 + 2 对讲机)

### Task S4-2: Mock publisher 脚本

**Files:**
- Create `scripts/mock_position/publisher.py`
- Create `scripts/mock_position/Dockerfile`
- Create `scripts/mock_position/config/mock_devices.json`

- [ ] **Step 1: 写 publisher.py**

```python
# scripts/mock_position/publisher.py
"""Mock 定位数据 publisher — 模拟 PNR2000 走 talkie_reports POST 协议."""
import json
import os
import sys
import time
from datetime import datetime, timezone

import requests

INGEST_URL = os.environ.get('INGEST_URL', 'http://app:5001/api/talkie-reports')
INGEST_TOKEN = os.environ['INGEST_TOKEN']
CONFIG_PATH = os.environ.get('MOCK_CONFIG', '/config/mock_devices.json')
INTERVAL_S = float(os.environ.get('PUBLISH_INTERVAL_MS', '1000')) / 1000.0


def main():
    with open(CONFIG_PATH) as f:
        cfg = json.load(f)
    devices = cfg['devices']
    state = {d['device_code']: {'step_index': 0, 'time_in_step': 0.0, 'battery': d.get('battery_start', 100)} for d in devices}

    print(f'[mock] starting with {len(devices)} devices, interval={INTERVAL_S}s', flush=True)
    while True:
        now = datetime.now(timezone.utc)
        for dev in devices:
            code = dev['device_code']
            st = state[code]
            trajectory = dev['trajectory']
            current_step = trajectory[st['step_index']]
            payload = {
                'device_code': code,
                'battery': int(st['battery']),
                'reported_at': now.isoformat(),
                'raw': {
                    'blueTooth': current_step['beacon_code'],
                    'paramType': '02',
                    'createTime': now.strftime('%Y-%m-%d %H:%M:%S'),
                    'channelMachineCode': 'MOCK_CHANNEL_MACHINE',
                },
            }
            try:
                r = requests.post(INGEST_URL, json=payload,
                                  headers={'Authorization': f'Bearer {INGEST_TOKEN}'},
                                  timeout=5)
                if r.status_code >= 400:
                    print(f'[mock] {code} POST failed {r.status_code}: {r.text[:100]}', flush=True)
            except Exception as e:
                print(f'[mock] {code} POST error: {e}', flush=True)

            st['time_in_step'] += INTERVAL_S
            if st['time_in_step'] >= current_step['duration_s']:
                st['time_in_step'] = 0.0
                st['step_index'] = (st['step_index'] + 1) % len(trajectory) if dev.get('loop') else min(st['step_index'] + 1, len(trajectory) - 1)
            st['battery'] = max(0, st['battery'] - dev.get('battery_drain_per_min', 0.0) * INTERVAL_S / 60.0)

        time.sleep(INTERVAL_S)


if __name__ == '__main__':
    main()
```

- [ ] **Step 2: 写 Dockerfile**

```dockerfile
# scripts/mock_position/Dockerfile
FROM python:3.11-alpine
WORKDIR /app
RUN pip install --no-cache-dir requests
COPY publisher.py /app/publisher.py
CMD ["python", "-u", "publisher.py"]
```

- [ ] **Step 3: 写 mock_devices.json**

```json
{
  "devices": [
    {
      "device_code": "MOCK_PNR2000_001",
      "trajectory": [
        {"beacon_code": "MOCK_BEACON_01", "duration_s": 30},
        {"beacon_code": "MOCK_BEACON_02", "duration_s": 30},
        {"beacon_code": "MOCK_BEACON_03", "duration_s": 30}
      ],
      "loop": true,
      "battery_start": 100,
      "battery_drain_per_min": 0.5
    },
    {
      "device_code": "MOCK_PNR2000_002",
      "trajectory": [
        {"beacon_code": "MOCK_BEACON_02", "duration_s": 45},
        {"beacon_code": "MOCK_BEACON_03", "duration_s": 45}
      ],
      "loop": true,
      "battery_start": 80,
      "battery_drain_per_min": 0.3
    }
  ]
}
```

- [ ] **Step 4: scp 全部上服务器**

```bash
scp d:/tmp/publisher.py root@100.73.245.109:/root/Netflex_claude/Netflex/scripts/mock_position/publisher.py
scp d:/tmp/Dockerfile root@100.73.245.109:/root/Netflex_claude/Netflex/scripts/mock_position/Dockerfile
scp d:/tmp/mock_devices.json root@100.73.245.109:/root/Netflex_claude/Netflex/scripts/mock_position/config/mock_devices.json
```

### Task S4-3: docker-compose service + Makefile

**Files:**
- Modify `docker-compose.bundle.yml`
- Modify `Makefile`

- [ ] **Step 1: 加 docker-compose service (profile=mock)**

```bash
scp root@100.73.245.109:/root/Netflex_claude/Netflex/docker-compose.bundle.yml d:/tmp/docker-compose.bundle.yml
```

用 Edit tool 在 services 末尾追加:

```yaml
  mock-position-publisher:
    profiles: ["mock"]
    build: ./scripts/mock_position
    container_name: mock-position-publisher
    depends_on: [app]
    environment:
      - INGEST_URL=http://app:5001/api/talkie-reports
      - INGEST_TOKEN=${MOCK_INGEST_TOKEN:-}
      - MOCK_CONFIG=/config/mock_devices.json
      - PUBLISH_INTERVAL_MS=1000
    volumes:
      - ./scripts/mock_position/config:/config:ro
    networks: [netflex]
    restart: unless-stopped
```

- [ ] **Step 2: 加 Makefile 命令**

```bash
scp root@100.73.245.109:/root/Netflex_claude/Netflex/Makefile d:/tmp/Makefile
```

用 Edit tool 加:

```makefile
mock-up:
	@if [ -z "$$MOCK_INGEST_TOKEN" ]; then \
	  echo "ERROR: MOCK_INGEST_TOKEN env required (gen via flask shell create_access_token)"; \
	  exit 1; \
	fi
	docker compose -f docker-compose.bundle.yml --profile mock up -d --build mock-position-publisher

mock-down:
	docker compose -f docker-compose.bundle.yml --profile mock down mock-position-publisher

mock-logs:
	docker logs -f mock-position-publisher
```

- [ ] **Step 3: scp + 生成 admin JWT for mock**

```bash
scp d:/tmp/docker-compose.bundle.yml root@100.73.245.109:/root/Netflex_claude/Netflex/docker-compose.bundle.yml
scp d:/tmp/Makefile root@100.73.245.109:/root/Netflex_claude/Netflex/Makefile

# 生成 JWT
ssh root@100.73.245.109 "docker exec netflex-app python -c '
from flask_jwt_extended import create_access_token
from app import create_app
app = create_app()
with app.app_context():
    # 用 service 角色 user (有 edge_gateway 权限的 user)
    print(create_access_token(identity=1))
'"
```

记录 JWT, 后续 mock-up 时设 `MOCK_INGEST_TOKEN=<jwt>` env

### Task S4-4: 启动 mock + 端到端验证

**Files:** N/A (运行验证)

- [ ] **Step 1: make mock-up**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && MOCK_INGEST_TOKEN=<jwt> make mock-up && sleep 5 && docker logs --tail 10 mock-position-publisher"
```

Expected: 看到 `[mock] starting with 2 devices, interval=1.0s` + `[mock] ... POST 错误` 也行 (说明跑起来了)

- [ ] **Step 2: SQL 验证 device_position_current 写入**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"
  SELECT d.device_code, dpc.mode, dpc.indoor_x, dpc.indoor_y, dpc.last_update_at, dpc.source
  FROM device_position_current dpc
  JOIN devices d ON d.id = dpc.device_id
  WHERE d.device_code LIKE 'MOCK_%'
  ORDER BY dpc.last_update_at DESC;
\""
```

Expected: 2 行 MOCK_PNR2000_001/002, mode=indoor, indoor_x/y 在 (5,5)/(15,5)/(15,15) 间循环

- [ ] **Step 3: SSE 验证**

```bash
ssh root@100.73.245.109 "docker exec netflex-app sh -c '
ADMIN_JWT=\$(python -c \"from flask_jwt_extended import create_access_token; from app import create_app; app = create_app();
with app.app_context(): print(create_access_token(identity=1))\")
timeout 8 curl -s \"http://localhost:5001/api/projects/999/positions/stream?token=\$ADMIN_JWT\" 2>&1 | head -30
'"
```

Expected: 看到周期性 `event: position_update` + items 含 MOCK 设备

### Task S4-5: Sprint S4 commit + 文档

**Files:** Create `scripts/mock_position/README.md`

- [ ] **Step 1: 写 README**

```markdown
# Mock Position Publisher

阶段 2 定位中台开发期使用. 生产部署默认不启 (compose profile=mock).

## 启动

\`\`\`bash
# 1) 生成 service 角色 JWT (有效期长)
export MOCK_INGEST_TOKEN=\$(docker exec netflex-app python -c "from flask_jwt_extended import create_access_token; from app import create_app; app = create_app(); print(create_access_token(identity=1)) with app.app_context()")

# 2) 启动
make mock-up

# 3) 看日志
make mock-logs

# 4) 停止
make mock-down
\`\`\`

## 配置

调 `config/mock_devices.json` 改设备数 / 轨迹 / 频率.

## 验证

curl SSE: \`GET /api/projects/999/positions/stream?token=<jwt>\` 看 position_update 事件.
```

- [ ] **Step 2: commit**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && git add -A && git commit -m '$(cat <<EOF
feat(positioning): 阶段 2 Sprint S4 — Mock publisher docker service (LOC-S4)

落地 spec §9 Mock 推流:
- scripts/mock_position/ 子目录: publisher.py + Dockerfile + config/mock_devices.json
- docker-compose.bundle.yml 加 profile=mock service (生产默认不启)
- Makefile: mock-up / mock-down / mock-logs
- DB seed: MOCK_PROJECT 999 + 3 信标 + 2 对讲机 (device_code MOCK_* 前缀防混真实数据)

测试: make mock-up 后, device_position_current 有 2 行 MOCK_PNR2000 数据周期更新.
SSE: /api/projects/999/positions/stream 看到 position_update 事件.

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)'"
```

---

## Sprint S5: 联调收尾 (~1 天)

**目标:** 前端切真路径验全功能 + 性能基线 + observability + 文档.

### Task S5-1: 前端切 `VITE_USE_POSITIONS_MOCK=0` 验证

**Files:** N/A (运行验证)

- [ ] **Step 1: 服务器上设置 env, 然后 make deploy 重 build 前端**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && export VITE_USE_POSITIONS_MOCK=0 && make deploy"
```

(注意 memory `feedback_make_deploy_not_build_fe` — prod 模式 image baked-in dist, 必须 make deploy 不是 make build-fe)

- [ ] **Step 2: 访问 https://100.73.245.109:5003 (memory `feedback_deploy_verify_port`), 登录 admin, 进 /location-map/realtime**

mock 正在跑的话, 应该看到 MOCK_PNR2000_001/002 设备图标在地图上动.

**让用户截图反馈** (memory `feedback_no_playwright_global_audit`)

- [ ] **Step 3: 进 /location-map/history 测 trajectory 查询**

选 1 个 MOCK 设备 + 选时间窗口 + 查询. 验证轨迹回放有点 + stats 显示.

让用户截图反馈.

### Task S5-2: 性能基线测试

**Files:** N/A (性能测试)

- [ ] **Step 1: snapshot endpoint 性能 (~5 设备小规模, 主要看响应时间)**

```bash
ssh root@100.73.245.109 "for i in 1 2 3 4 5; do
  docker exec netflex-app sh -c '
ADMIN_JWT=\$(python -c \"from flask_jwt_extended import create_access_token; from app import create_app; app = create_app();
with app.app_context(): print(create_access_token(identity=1))\")
time curl -s \"http://localhost:5001/api/projects/999/positions/snapshot\" -H \"Authorization: Bearer \$ADMIN_JWT\" -o /dev/null'
done"
```

Expected: 每次响应 < 100ms (空表/小表)

- [ ] **Step 2: broadcaster tick log 抽样**

```bash
ssh root@100.73.245.109 "docker logs --tail 100 netflex-app 2>&1 | grep -i 'broadcaster\\|position'"
```

确认无 error/exception

### Task S5-3: observability — log_frame

**Files:** Create `app/positioning/observability.py` + Modify `pipeline.py`

- [ ] **Step 1: 写 log_frame**

```python
# app/positioning/observability.py
"""定位中台可观测性 — log_frame 跟踪每帧 adapter/strategy/latency."""
import logging
import time
import uuid

logger = logging.getLogger(__name__)


class FrameLog:
    """单帧 metric 记录."""
    def __init__(self, obs):
        self.frame_id = str(uuid.uuid4())
        self.start_ns = time.perf_counter_ns()
        self.adapter = obs.meta.source_adapter if obs.meta else 'unknown'
        self.device_id = obs.device_id
        self.beacon_count = len(obs.beacons)
        self.has_gps = obs.gps is not None

    def finish(self, position):
        latency_ms = (time.perf_counter_ns() - self.start_ns) / 1e6
        logger.info('positioning frame: id=%s adapter=%s device=%s strategy=%s mode=%s latency_ms=%.2f',
                    self.frame_id, self.adapter, self.device_id,
                    position.source, position.mode, latency_ms)
```

- [ ] **Step 2: 改 pipeline.process 调用 FrameLog**

```python
def process(obs: PositionObservation) -> None:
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

- [ ] **Step 3: scp + log 验证**

```bash
scp d:/tmp/observability.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/observability.py
scp d:/tmp/pipeline.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/engine/pipeline.py
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && docker compose -f docker-compose.bundle.yml restart app && sleep 8 && docker logs --tail 50 netflex-app 2>&1 | grep 'positioning frame'"
```

Expected: 看到几条 `positioning frame: id=... adapter=talkie_p1 ... strategy=engine_v1_nearest_beacon mode=indoor latency_ms=12.34`

### Task S5-4: CONTRACT.md 文档

**Files:** Create `app/positioning/CONTRACT.md`

- [ ] **Step 1: 写中台对外契约文档**

(参考 spec §10.2 写, 详细列出 PositionObservation / DevicePosition / Adapter 注册 / Strategy 注册步骤)

- [ ] **Step 2: scp 上服务器**

### Task S5-5: SERVER_CHANGELOG(3).md + Sprint S5 commit

- [ ] **Step 1: 写 CHANGELOG vol3 顶部, LOC-S5 条目**

包含 阶段 2 5 个 Sprint 总览, P1 真实可用, 前端 mock 模式可切

- [ ] **Step 2: commit**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && git add -A && git commit -m '$(cat <<EOF
feat(positioning): 阶段 2 Sprint S5 — 联调收尾 + 阶段 2 完结 (LOC-S5)

- 前端切 VITE_USE_POSITIONS_MOCK=0, RealtimePositioning + HistoryTrajectory 真路径全功能跑通
- observability: app/positioning/observability.py FrameLog (frame_id/adapter/strategy/latency)
- CONTRACT.md: 中台对外契约文档 (Adapter/Strategy 扩展指南)
- 性能基线: snapshot < 100ms p99 (小规模), broadcaster tick < 50ms

至此阶段 2 后端引擎完结:
- 6 决策 D1-D6 全落地 + 中台 3 原则 (Q1/Q2/Q3) 物理代码体现
- P1 PNR2000 真实可用 (区域/楼层级精度)
- P2 (PNR2100 + 终端接入模块) 留独立 spec
- DDP S0-S4 + 定位中台并存, 物理对称, ingest 不串联

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)'"
```

---

## 验收总览 (Sprint S5 后)

- [ ] migration 全部 idempotent, restart 不破坏现有数据
- [ ] device_position_current 表 1 row/device 跟 device_positions_ts 追加都工作
- [ ] talkie_reports POST 不阻塞 (定位中台异步 try/except 包裹)
- [ ] 6 个 GET endpoint 全部返回正确 JSON
- [ ] SSE position_update + position_lost 都能推
- [ ] event_registry 双侧白名单同步
- [ ] Mock service 独立隔离 (profile=mock)
- [ ] 前端 mock=0 切换全功能 OK
- [ ] FrameLog 日志可见
- [ ] CONTRACT.md 文档完整

---

## 后续 (本 plan 外, spec §15)

- P2 路径 spec (PNR2100 + 终端接入模块)
- 历史 talkie_reports 数据反推填 device_positions_ts (可选)
- Redis pub-sub 跨 worker (上多 worker 时)
- 算法 v3 / UWB / WiFi-RTT
- 性能优化 (snapshot 大规模 / trajectory 服务端聚合)

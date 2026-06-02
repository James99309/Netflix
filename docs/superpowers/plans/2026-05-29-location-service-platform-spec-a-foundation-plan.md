# 位置服务中台 Spec A 实施 Plan (底盘 + 配置中心 + 简易引擎)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 落地 Spec A — `app/positioning/` 中台子包 (Adapter/Engine/Storage/Broadcaster + 配置中心) + 5 表 (双位置表 + location_rules/calibrations/zones) + 16 endpoint + 1Hz SSE + Mock service，使 PNR2000 (P1) 真实可用 (区域/楼层级)，且 LocationRule 7 类配置 + LocationEstimator 三级降级全部就绪 (为 Spec C 算法升级铺底盘)。

**Architecture:** Adapter (talkie_p1) → Engine (3 Strategy 路由 + RulesCache + LocationEstimator) → Storage (5 repo) → Broadcaster (1Hz daemon + sse_hub) → API (位置 7 + 配置 7 + 校准/分区 2)。物理代码全在 `app/positioning/` 子包 6 层。配置中心走 AlarmRules 套路 (全量 PUT + 内存 cache + PUT 失效)。

**Tech Stack:** Flask + SQLAlchemy + Timescale PG16 + 自研 `_auto_migrate()` (in `app/__init__.py`，**不是 Alembic**) + sse_hub (in-memory pub-sub) + JWT-via-query for SSE (套 telemetry_stream.py，**不是装饰器**)。

**Spec:** [docs/superpowers/specs/2026-05-29-location-service-platform-spec-a-foundation.md](../specs/2026-05-29-location-service-platform-spec-a-foundation.md)

**作业模式:** 服务器 `192.168.2.69` (Tailscale `100.73.245.109`) 主，**本地不同步**。所有改动 ssh + scp 上服务器。

**替代关系:** 本 plan 替代已 deprecate 的 `2026-05-29-location-engine-stage2-backend-plan.md` (旧 spec 范围窄、无 LocationRule)。旧 plan 未执行，推翻成本 0。

---

## ★★ 部署机制纠偏 (开工前必读 — 比旧 plan 最大的变化)

**实测服务器配置** (2026-06-02 核查):

| 模式 | compose | app 源码 | 用途 |
|---|---|---|---|
| **prod (默认运行态)** | `docker-compose.bundle.yml` (`build: .`) | **baked-in image**，只挂 `./uploads` | 当前线上跑的就是这个 |
| **dev** | `+ docker-compose.dev.yml` (`make dev`) | **热挂 `./app:/app/app` + Flask reload** | 开发迭代用 |

**致命陷阱** (memory [[feedback_make_deploy_not_build_fe]] / [[feedback_host_source_vs_container]]):
- prod 模式下 `scp 改 .py + docker restart` **不生效** — 容器跑的是 image 里 baked 的旧代码，host 文件改了白改。
- `make smoke` 会比对 `container app/models/area.py SHA1` vs `host SHA1`，二者不一致就是这个坑。

**本 plan 统一部署约定** (每个写代码 task 默认遵守，不再逐条重复):

1. **S0 第一步先 `make dev`** 切到 dev 模式 (源码热挂)，整个 S1-S4 都在 dev 模式迭代。
2. **改 .py 文件**: `scp` 到 host `./app/...` → Flask 自动 reload，**无需重启**。
3. **改 migration (app/__init__.py) / Model**: `scp` 后 `docker restart netflex-app` 触发 `_auto_migrate()` 重跑 (Flask reload 不一定重跑 create_app，所以显式 restart)。
4. **smoke / curl 验证**: `docker exec netflex-app ...` (dev/prod 容器名都是 `netflex-app`；容器内端口恒为 `:5001`，外部为 `:5003`)。
5. **每个 Sprint 末** (commit 之前): `make deploy` 把代码烤进 prod image + `make smoke` 验 container/host SHA1 一致 + beacons API 200。这一步保证 dev 改的东西真能上 prod。
6. **绝不**在 prod 模式下 scp+restart 当作"已部署"。

> 占位 `<...>` (如 `<did>` / `<pid>` / `$ADMIN_JWT`) 统一在 §"占位约定" 解释；Flask 路由的 `<int:did>` 是 syntax 不是占位。

---

## ★ Spec 字段名实战纠偏 (S0 前必读)

旧 plan 实施经验沉淀，本 plan 直接用真实字段名：

| Spec 写法 | 实际 (DB / 代码) | 影响 |
|---|---|---|
| `devices.lng` / `devices.lat` | **`devices.position_lng` / `devices.position_lat`** | Strategy / StaticFromDeviceMaster |
| `product_types.name LIKE '%PNR2000%'` | **不存在 PNR2000 entry**，用 `devices.device_type='对讲机'` (中文) | capability 回填 |
| `device_type IN ('ibeacon','antenna')` | **`device_type IN ('信标','天线')`** (中文) | capability 回填 |
| 信标 product_type | `蓝牙定位信标` (id=121)，但回填按 `device_type='信标'` 更稳 | capability 回填 / beacon_default seed |
| Alembic migration | **自研 `_auto_migrate()` in `app/__init__.py`**，`db.session.execute(text('...'))` 幂等 | 全 migration |
| `@login_required_sse_token` 装饰器 | 不存在，用 `decode_token(request.args.get('token'))` 手动校验 (套 telemetry_stream.py) | SSE 路由 |
| pytest tests/ | **项目无 tests/ 目录**，用 `docker exec python -c` + curl + SQL 做 manual integration test | 全 plan |
| `event_registry` | **双侧白名单**: `app/services/event_registry.py` + 前端 `useRealtimeStream.js KNOWN_EVENTS` Set | S3 |

**当前数据规模** (S0 验证基准): `talkie_reports` ~71512 行/仅 1 device active；`devices.device_type` 信标 14 / 天线 13 / 对讲机 2 / 信道机 7；`product_types` 仅 id=121 是 `蓝牙定位信标`。

**JSONB seed 注意** (memory [[feedback_sqlalchemy_text_json]]): location_rules 种子用 `:params` bindparam + `json.dumps()` + `::jsonb` cast，**不要**把 JSON 字面值内联进 SQL (冒号会被当 `:named` 参数)。

---

## 占位约定 (实施时替换)

| 占位 | 替换方式 |
|---|---|
| `<did>` / `<S1 device_id>` | `SELECT device_id FROM device_position_current LIMIT 1` |
| `<pid>` | 任意真实 project.id；S4 后用 MOCK 项目 `999` |
| `<did1>,<did2>` | 任意 2 个真实 device_id |
| `$ADMIN_JWT` | 上方 step 已生成的 shell 变量，直接用 |
| `<对讲机 device_code>` | `SELECT device_code FROM devices WHERE device_type='对讲机' LIMIT 1` |
| `<已知信标 device_code>` | `SELECT device_code FROM devices WHERE device_type='信标' AND area_id IS NOT NULL LIMIT 1` |

**提交策略** (memory [[feedback_no_auto_commit]] + [[feedback_changelog_local_on_request]]): 每个 Sprint 的 commit task 仅在**用户显式下达提交指令**后执行；SERVER_CHANGELOG **不写服务器、不入 git**，仅用户要求时写本地。commit message 末尾用 `Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>`。

---

## Sprint S0: 开工前核查 (~半天, 不写业务代码)

### Task S0-1: 切 dev 模式 + 验证 Timescale extension

**Files:** N/A

- [ ] **Step 1: 启动 dev 模式 (源码热挂)**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && make dev && sleep 5 && make status"
```

Expected: `netflex-app` 容器 running (dev 模式，FLASK_DEBUG=1)

- [ ] **Step 2: 验证热挂生效 (改 host 文件，容器内立刻可见)**

```bash
ssh root@100.73.245.109 "echo '# dev-mount-probe' >> /root/Netflex_claude/Netflex/app/__init__.py && docker exec netflex-app tail -1 /app/app/__init__.py && sed -i '\$ d' /root/Netflex_claude/Netflex/app/__init__.py"
```

Expected: 输出 `# dev-mount-probe` (证明 `./app` 已热挂进容器)；末行随后被删掉

- [ ] **Step 3: 验证 Timescale extension**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"SELECT extname, extversion FROM pg_extension WHERE extname='timescaledb';\""
```

Expected: 返回 1 行带版本号 (例 `timescaledb | 2.x.x`)；若空，执行 `docker exec netflex-db psql -U netflex -d netflex -c 'CREATE EXTENSION IF NOT EXISTS timescaledb;'`

- [ ] **Step 4: 确认已有 hypertable 能力 (DDP 已用过)**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"SELECT hypertable_name FROM timescaledb_information.hypertables;\""
```

Expected: 列出 DDP 的 hypertable (如 `device_telemetry_ts`)，证明可创建新 hypertable

### Task S0-2: 审计设备主数据字段 + 信标 indoor 完整性 (R3)

**Files:** N/A

- [ ] **Step 1: 确认 devices 表关键列存在**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c '\\d devices' | grep -E 'position_lng|position_lat|indoor_pos_x|indoor_pos_y|ble_uuid|device_type|area_id|floor_id|project_id|deleted_at'"
```

Expected: 上述列全部存在 (本 plan Strategy/Adapter 全依赖这些真实列名)

- [ ] **Step 2: 确认 Floor 有 label 列 / Area 有 name 列 (serializer 用)**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c '\\d floors' | grep -E 'label|level'; docker exec netflex-db psql -U netflex -d netflex -c '\\d areas' | grep -E 'name|project_id'"
```

Expected: `floors.label` + `areas.name` + `areas.project_id` 存在。若 floor 用别的列名 (如 `name`)，记下来，S2 serializer 用真实列名

- [ ] **Step 3: 统计信标 indoor 完整性**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"
  SELECT count(*) total_beacons,
    count(*) FILTER (WHERE area_id IS NOT NULL AND floor_id IS NOT NULL
                       AND indoor_pos_x IS NOT NULL AND indoor_pos_y IS NOT NULL) fully_complete
  FROM devices WHERE device_type='信标' AND deleted_at IS NULL;
\""
```

Expected: total_beacons≈14；记录 fully_complete 数 (缺位置的信标会让 NearestBeaconV1 返 `beacon_no_position`)

### Task S0-3: 核 talkie_reports.raw.blueTooth 匹配方式 (R6)

**Files:** N/A

- [ ] **Step 1: 抽样 raw.blueTooth 值格式**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"
  SELECT raw->>'blueTooth' bt_code, count(*) FROM talkie_reports
  WHERE raw->>'blueTooth' IS NOT NULL AND raw->>'blueTooth' != ''
  GROUP BY raw->>'blueTooth' ORDER BY count(*) DESC LIMIT 10;
\""
```

Expected: top 10 bt_code (确认是否 16 进制字符串如 `2A31000148`)

- [ ] **Step 2: 比对 device_code vs ble_uuid 匹配率**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"
  SELECT
    count(*) FILTER (WHERE EXISTS (SELECT 1 FROM devices d WHERE d.device_code = bt)) match_code,
    count(*) FILTER (WHERE EXISTS (SELECT 1 FROM devices d WHERE d.ble_uuid = bt)) match_uuid,
    count(*) total
  FROM (SELECT DISTINCT raw->>'blueTooth' bt FROM talkie_reports
        WHERE raw->>'blueTooth' IS NOT NULL AND raw->>'blueTooth' != '') s;
\""
```

Expected: 哪个匹配率高就是真匹配键。NearestBeaconV1 用 `or_(device_code==bt, ble_uuid==bt)` 兜底兼容两者，**本 task 仅确认至少一个能匹配** (否则 P1 端到端会全 `beacon_not_found`，需跟用户确认映射方案)

### Task S0-4: 核 event_registry + KNOWN_EVENTS 双侧机制

**Files:** Read `app/services/event_registry.py`, `frontend/src/composables/useRealtimeStream.js`

- [ ] **Step 1: 看后端 registry 现有结构**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && grep -nE 'EVENT_REGISTRY|alarm.new|=\\s*\\{' app/services/event_registry.py | head -10"
```

Expected: 找到 EVENT_REGISTRY dict 定义位置 + 现有 alarm 事件格式 (S3 仿照加 position_*)

- [ ] **Step 2: 看前端 KNOWN_EVENTS**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && grep -n 'KNOWN_EVENTS' frontend/src/composables/useRealtimeStream.js"
```

Expected: `const KNOWN_EVENTS = new Set([...])` 行号 (S3 加 `position_update`/`position_lost`)

### Task S0-5: 看 sse_hub + telemetry_broadcaster + login_required 现有套路

**Files:** Read `app/services/sse_hub.py`, `app/services/telemetry_broadcaster.py`, `app/utils/auth.py`

- [ ] **Step 1: 确认 sse_hub publish/subscribe 签名**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && grep -nE 'def publish|def subscribe|def unsubscribe' app/services/sse_hub.py"
```

Expected: 确认 `hub.publish(channel, event_type, data)` / `hub.subscribe(channel)` / `hub.unsubscribe(channel, q)` 的真实签名 (S3 SSE 路由 + broadcaster 依赖)

- [ ] **Step 2: 确认 telemetry_broadcaster app_context 套路 + login_required import 路径**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && grep -nE 'app_context|ensure_started|def _loop|def _tick' app/services/telemetry_broadcaster.py | head; grep -rn 'def login_required' app/utils/"
```

Expected: 确认 broadcaster daemon 套路 (S3 仿写) + `login_required` 真实位置 (本 plan 假设 `from app.utils.auth import login_required`，若不同则改 import)

### Task S0-6: 写 `app/positioning/` 子包目录骨架

**Files:** Create `app/positioning/` 子包空目录

- [ ] **Step 1: 服务器创建 6 层目录结构**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && \
  mkdir -p app/positioning/adapters app/positioning/engine/strategies app/positioning/engine/rules app/positioning/storage app/positioning/broadcaster && \
  touch app/positioning/adapters/__init__.py \
        app/positioning/engine/__init__.py \
        app/positioning/engine/strategies/__init__.py \
        app/positioning/engine/rules/__init__.py \
        app/positioning/storage/__init__.py \
        app/positioning/broadcaster/__init__.py && \
  ls -R app/positioning/"
```

Expected: 目录树创建成功 (注意比旧 plan 多 `engine/rules/`)

- [ ] **Step 2: 写顶层 `__init__.py` (export 留 S1 填)**

```bash
ssh root@100.73.245.109 "cat > /root/Netflex_claude/Netflex/app/positioning/__init__.py <<'EOF'
\"\"\"位置服务中台 (架构原则见 spec §2).

入口:
  from app.positioning import pipeline
  pipeline.process(observation)
\"\"\"
EOF"
```

- [ ] **Step 3: 不 commit** (S0 仅空目录，留 S1 末统一处理)

---

## Sprint S1: Schema + Engine 骨架 + 配置中心后端 (~4 天)

**目标:** 5 表 + positioning_capability 列 + Models + Adapter + 3 Strategy + RulesCache + LocationEstimator + 5 repo + talkie_reports handler 改造。真实 PNR2000 上报后 `device_position_current` 有数据；location_rules 默认种子加载完成；LocationEstimator 可独立跑通 (空表期返 default)。

> **migration task 通用流程**: scp `app/__init__.py` → `docker restart netflex-app` → `docker logs --tail 30 netflex-app | grep -i migrate` 看日志。本 sprint 所有 ALTER/CREATE 追加到 `_auto_migrate()` 内、**严格按 §12.2 顺序** (先 capability，再双位置表，再 location_rules/calibrations/zones，最后种子)，每条 `IF NOT EXISTS` / `WHERE NOT EXISTS` 幂等。

### Task S1-1: Migration — `devices.positioning_capability` 列 + 回填

**Files:** Modify `app/__init__.py:_auto_migrate()`

- [ ] **Step 1: 定位 `_auto_migrate` 插入点**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && grep -n 'def _auto_migrate\\|db.session.commit()' app/__init__.py | head -10"
```

Expected: 找到 `_auto_migrate` 函数体 + 末尾 commit 行 (所有定位 migration 追加在最后一条业务 migration 之后、函数末 commit 之前)

- [ ] **Step 2: scp 下来本地改**

```bash
scp root@100.73.245.109:/root/Netflex_claude/Netflex/app/__init__.py d:/tmp/app__init__.py
```

- [ ] **Step 3: 用 Edit tool 在 `_auto_migrate()` 末尾追加 (确认文件顶部已有 `import json` 和 `from sqlalchemy import text`，没有就加)**

```python
# === 定位中台 Spec A (LOC-A): devices.positioning_capability ===
try:
    db.session.execute(text(
        "ALTER TABLE devices ADD COLUMN IF NOT EXISTS positioning_capability VARCHAR(32)"))
    db.session.execute(text(
        "COMMENT ON COLUMN devices.positioning_capability IS "
        "'定位能力声明 (规格属性). 取值: single_beacon/multi_beacon_rssi/gps/fusion/static/NULL'"))
    # 回填 (幂等: 仅填 NULL, 不覆盖人工已配)
    db.session.execute(text(
        "UPDATE devices SET positioning_capability='static' "
        "WHERE device_type IN ('信标','天线') AND positioning_capability IS NULL"))
    db.session.execute(text(
        "UPDATE devices SET positioning_capability='single_beacon' "
        "WHERE device_type='对讲机' AND positioning_capability IS NULL"))
    print('[migrate] LOC-A positioning_capability added + backfilled')
except Exception as e:
    print(f'[migrate] LOC-A positioning_capability skipped: {e}')
```

- [ ] **Step 4: scp 回 + restart 触发 migrate**

```bash
scp d:/tmp/app__init__.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/__init__.py
ssh root@100.73.245.109 "docker restart netflex-app && sleep 4 && docker logs --tail 30 netflex-app 2>&1 | grep -i 'LOC-A\\|positioning_capability'"
```

Expected: `[migrate] LOC-A positioning_capability added + backfilled`

- [ ] **Step 5: SQL 验证回填命中**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"
  SELECT positioning_capability, device_type, count(*) FROM devices WHERE deleted_at IS NULL
  GROUP BY positioning_capability, device_type ORDER BY positioning_capability;
\""
```

Expected: 信标 14 + 天线 13 → static；对讲机 2 → single_beacon；其余 NULL

### Task S1-2: Migration — `device_position_current` 表 + 3 索引

**Files:** Modify `app/__init__.py:_auto_migrate()` (接上)

- [ ] **Step 1: Edit d:/tmp/app__init__.py，在 capability 之后追加**

```python
# === LOC-A: device_position_current (UPSERT 快照) ===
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
    db.session.execute(text("CREATE INDEX IF NOT EXISTS ix_dpc_project_area ON device_position_current (project_id, area_id)"))
    db.session.execute(text("CREATE INDEX IF NOT EXISTS ix_dpc_project_floor ON device_position_current (project_id, floor_id)"))
    db.session.execute(text("CREATE INDEX IF NOT EXISTS ix_dpc_project_mode ON device_position_current (project_id, mode)"))
    print('[migrate] LOC-A device_position_current ready')
except Exception as e:
    print(f'[migrate] LOC-A device_position_current skipped: {e}')
```

> 注: 新表内部用 `lng/lat` 列名 (新表自由命名)，跟 devices 表的 `position_lng/position_lat` 无关。

- [ ] **Step 2: scp + restart + log 验证**

```bash
scp d:/tmp/app__init__.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/__init__.py
ssh root@100.73.245.109 "docker restart netflex-app && sleep 4 && docker logs --tail 20 netflex-app 2>&1 | grep 'device_position_current'"
```

Expected: `[migrate] LOC-A device_position_current ready`

- [ ] **Step 3: SQL 验证结构**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c '\\d device_position_current'"
```

Expected: 16 列 + 3 个 ix_dpc_* 索引

### Task S1-3: Migration — `device_positions_ts` Timescale hypertable

**Files:** Modify `app/__init__.py:_auto_migrate()` (接上)

- [ ] **Step 1: Edit 追加**

```python
# === LOC-A: device_positions_ts (Timescale hypertable) ===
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
    db.session.execute(text(
        "SELECT create_hypertable('device_positions_ts', 'ts', "
        "chunk_time_interval => INTERVAL '1 day', if_not_exists => TRUE)"))
    db.session.execute(text("CREATE INDEX IF NOT EXISTS ix_dpts_device_ts ON device_positions_ts (device_id, ts DESC)"))
    db.session.execute(text("CREATE INDEX IF NOT EXISTS ix_dpts_project_ts ON device_positions_ts (project_id, ts DESC)"))
    try:
        db.session.execute(text("SELECT add_retention_policy('device_positions_ts', INTERVAL '90 days')"))
    except Exception:
        pass    # already exists
    print('[migrate] LOC-A device_positions_ts hypertable ready')
except Exception as e:
    print(f'[migrate] LOC-A device_positions_ts skipped: {e}')
```

- [ ] **Step 2: scp + restart + 验证 hypertable**

```bash
scp d:/tmp/app__init__.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/__init__.py
ssh root@100.73.245.109 "docker restart netflex-app && sleep 4 && docker exec netflex-db psql -U netflex -d netflex -c \"
  SELECT hypertable_name, num_dimensions FROM timescaledb_information.hypertables WHERE hypertable_name='device_positions_ts';\""
```

Expected: 1 行，num_dimensions=1

### Task S1-4: Migration — `location_rules` + `location_calibrations` + `floor_zones`

**Files:** Modify `app/__init__.py:_auto_migrate()` (接上)

> **关键设计纠偏 (相对 spec §3.3)**: `location_rules` 唯一索引必须是**部分索引 `WHERE is_active`**。因为 rules_repo 列表型 scope (scene/wall/...) 用 soft-delete (is_active=false) + 新插入同 (scope,key) 的策略 (spec §6.3 `_put_list`)，若唯一索引不带 `WHERE is_active`，软删旧行会跟新行冲突 IntegrityError。

- [ ] **Step 1: Edit 追加 (3 表 + 索引)**

```python
# === LOC-A: location_rules / location_calibrations / floor_zones ===
try:
    db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS location_rules (
            id           SERIAL PRIMARY KEY,
            scope        VARCHAR(32) NOT NULL,
            key          VARCHAR(64),
            name         VARCHAR(128),
            parameters   JSONB NOT NULL,
            is_active    BOOLEAN NOT NULL DEFAULT true,
            updated_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
            updated_by   INTEGER REFERENCES users(id) ON DELETE SET NULL
        )
    """))
    # 部分唯一索引: 仅 active 行唯一 (允许 soft-deleted 同 scope/key 历史行)
    db.session.execute(text(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_location_rules_scope_key "
        "ON location_rules (scope, key) WHERE is_active"))
    db.session.execute(text("CREATE INDEX IF NOT EXISTS ix_location_rules_scope ON location_rules (scope)"))

    db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS location_calibrations (
            id           SERIAL PRIMARY KEY,
            floor_id     INTEGER NOT NULL REFERENCES floors(id) ON DELETE CASCADE,
            x_m          REAL NOT NULL,
            y_m          REAL NOT NULL,
            rssi_vector  JSONB NOT NULL,
            sampled_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
            sampled_by   INTEGER REFERENCES users(id) ON DELETE SET NULL,
            status       VARCHAR(16) NOT NULL DEFAULT 'active',
            notes        TEXT
        )
    """))
    db.session.execute(text("CREATE INDEX IF NOT EXISTS ix_lc_floor_xy ON location_calibrations (floor_id, x_m, y_m)"))
    db.session.execute(text("CREATE INDEX IF NOT EXISTS ix_lc_floor_status ON location_calibrations (floor_id, status)"))

    db.session.execute(text("""
        CREATE TABLE IF NOT EXISTS floor_zones (
            id           SERIAL PRIMARY KEY,
            floor_id     INTEGER NOT NULL REFERENCES floors(id) ON DELETE CASCADE,
            name         VARCHAR(128),
            polygon      JSONB NOT NULL,
            scene_key    VARCHAR(64) NOT NULL,
            override_n   REAL,
            created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
        )
    """))
    db.session.execute(text("CREATE INDEX IF NOT EXISTS ix_fz_floor ON floor_zones (floor_id)"))
    print('[migrate] LOC-A location_rules/calibrations/zones ready')
except Exception as e:
    print(f'[migrate] LOC-A config tables skipped: {e}')
```

- [ ] **Step 2: scp + restart + 验证 3 表**

```bash
scp d:/tmp/app__init__.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/__init__.py
ssh root@100.73.245.109 "docker restart netflex-app && sleep 4 && docker exec netflex-db psql -U netflex -d netflex -c \"\\dt location_rules\" -c \"\\dt location_calibrations\" -c \"\\dt floor_zones\""
```

Expected: 3 表都存在

### Task S1-5: 配置默认值模块 `app/positioning/engine/rules/defaults.py`

**Files:** Create `app/positioning/engine/rules/defaults.py`

> 种子 migration (S1-6) + restore-defaults endpoint (S2-11) 共用，DRY 抽成纯常量模块 (无 db import，可被 `app/__init__` 安全 import)。

- [ ] **Step 1: 写 defaults.py (spec §9 全部默认值)**

```python
# app/positioning/engine/rules/defaults.py
"""LocationRule 7 类 scope 默认值 (spec §9). 种子 migration + restore-defaults 共用."""

GLOBAL_PARAMS_DEFAULTS = {
    'default_path_loss_n': 2.5,
    'rssi_min_threshold': -85,
    'grid_resolution_m': 1.0,
    'min_beacons_for_trilateration': 3,
    'calibration_radius_m': 5.0,
    'min_calibration_samples': 3,
    'min_r_squared': 0.6,
    'max_rmse_db': 5.0,
    'n_value_min': 1.5,
    'n_value_max': 5.0,
    'confidence_threshold_calibrated': 0.85,
    'confidence_threshold_zone': 0.65,
    'confidence_threshold_floor': 0.45,
    'enable_wall_attenuation': False,
}

# scope=scene: key 是列，parameters 存 {name, n, description}
SCENE_DEFAULTS = [
    {'key': 'free_space',    'name': '自由空间',   'n': 2.0, 'description': '户外开阔'},
    {'key': 'outdoor_obstr', 'name': '室外有障碍', 'n': 2.7, 'description': '园区路'},
    {'key': 'open_indoor',   'name': '空旷室内',   'n': 2.5, 'description': '大堂中庭'},
    {'key': 'office',        'name': '办公室',     'n': 3.0, 'description': '隔断办公'},
    {'key': 'factory',       'name': '工厂厚墙',   'n': 3.5, 'description': '重工业'},
]

# scope=wall: parameters 存 {name, extra_db, color}
WALL_DEFAULTS = [
    {'key': 'brick',     'name': '标准砖墙', 'extra_db': 8,  'color': '#999999'},
    {'key': 'concrete',  'name': '承重墙',   'extra_db': 15, 'color': '#333333'},
    {'key': 'glass',     'name': '玻璃',     'extra_db': 3,  'color': '#66CCFF'},
    {'key': 'wood_door', 'name': '木门',     'extra_db': 2,  'color': '#B5651D'},
    {'key': 'metal',     'name': '金属隔断', 'extra_db': 12, 'color': '#555555'},
]

# scope=beacon_default: key=product_type_id
BEACON_DEFAULTS = [
    {'key': '121', 'name': '蓝牙定位信标', 'parameters': {
        'is_beacon_node': True,
        'default_tx_power_dbm': -59,
        'default_path_loss_n': 2.5,
        'computed_max_range_m': 11.0,
        'bluetooth_role': 'beacon',
    }},
]

# scope=coverage, key=singleton, parameters 是 list
COVERAGE_THRESHOLDS_DEFAULT = [
    {'cover_count': 0,     'name': '盲区',       'color': '#FF0000', 'opacity': 0.30},
    {'cover_count': 1,     'name': '单点定位区', 'color': '#FFCC00', 'opacity': 0.30},
    {'cover_count': 2,     'name': '双点可定位', 'color': '#99FF66', 'opacity': 0.25},
    {'cover_count': '>=3', 'name': '三角可定位', 'color': '#33CC33', 'opacity': 0.20},
]

KPI_PARAMS_DEFAULTS = {
    'target_coverage_ratio': 0.90,
    'max_blind_area_ratio': 0.05,
    'node_density_per_100m2': 1.0,
    'enable_auto_recommendation': True,
    'min_recommend_gain_m2': 30.0,
    'max_recommendations_per_floor': 5,
}
```

- [ ] **Step 2: scp + import smoke**

```bash
scp d:/tmp/defaults.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/engine/rules/defaults.py
ssh root@100.73.245.109 "docker exec netflex-app python -c '
from app.positioning.engine.rules.defaults import SCENE_DEFAULTS, GLOBAL_PARAMS_DEFAULTS
assert len(SCENE_DEFAULTS) == 5
assert GLOBAL_PARAMS_DEFAULTS[\"default_path_loss_n\"] == 2.5
print(\"defaults OK\")
'"
```

Expected: `defaults OK`

### Task S1-6: Migration — location_rules 默认种子

**Files:** Modify `app/__init__.py:_auto_migrate()` (接 S1-4 之后)

- [ ] **Step 1: Edit 追加种子 (用 bindparam + ::jsonb，幂等 WHERE NOT EXISTS)**

```python
# === LOC-A: location_rules 默认种子 (幂等) ===
try:
    from app.positioning.engine.rules.defaults import (
        GLOBAL_PARAMS_DEFAULTS, SCENE_DEFAULTS, WALL_DEFAULTS,
        BEACON_DEFAULTS, COVERAGE_THRESHOLDS_DEFAULT, KPI_PARAMS_DEFAULTS,
    )
    def _seed_singleton(scope, name, params):
        db.session.execute(text("""
            INSERT INTO location_rules (scope, key, name, parameters, is_active, updated_at)
            SELECT :scope, 'singleton', :name, :params::jsonb, true, now()
            WHERE NOT EXISTS (SELECT 1 FROM location_rules WHERE scope=:scope AND key='singleton')
        """), {'scope': scope, 'name': name, 'params': json.dumps(params)})

    def _seed_list_item(scope, key, name, params):
        db.session.execute(text("""
            INSERT INTO location_rules (scope, key, name, parameters, is_active, updated_at)
            SELECT :scope, :key, :name, :params::jsonb, true, now()
            WHERE NOT EXISTS (SELECT 1 FROM location_rules WHERE scope=:scope AND key=:key AND is_active)
        """), {'scope': scope, 'key': key, 'name': name, 'params': json.dumps(params)})

    _seed_singleton('global', '全局参数', GLOBAL_PARAMS_DEFAULTS)
    for s in SCENE_DEFAULTS:
        _seed_list_item('scene', s['key'], s['name'],
                        {'name': s['name'], 'n': s['n'], 'description': s['description']})
    for w in WALL_DEFAULTS:
        _seed_list_item('wall', w['key'], w['name'],
                        {'name': w['name'], 'extra_db': w['extra_db'], 'color': w['color']})
    for b in BEACON_DEFAULTS:
        _seed_list_item('beacon_default', b['key'], b['name'], b['parameters'])
    _seed_singleton('coverage', '覆盖判定阈值', COVERAGE_THRESHOLDS_DEFAULT)
    _seed_singleton('kpi', '业务 KPI', KPI_PARAMS_DEFAULTS)
    print('[migrate] LOC-A location_rules seeds inserted')
except Exception as e:
    print(f'[migrate] LOC-A location_rules seeds skipped: {e}')
```

- [ ] **Step 2: scp + restart + 验证种子计数**

```bash
scp d:/tmp/app__init__.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/__init__.py
ssh root@100.73.245.109 "docker restart netflex-app && sleep 4 && docker exec netflex-db psql -U netflex -d netflex -c \"
  SELECT scope, count(*) FROM location_rules WHERE is_active GROUP BY scope ORDER BY scope;\""
```

Expected: beacon_default 1 / coverage 1 / global 1 / kpi 1 / scene 5 / wall 5 (floor_mapping 0)

- [ ] **Step 3: 验证幂等 (再 restart 一次，计数不变)**

```bash
ssh root@100.73.245.109 "docker restart netflex-app && sleep 4 && docker exec netflex-db psql -U netflex -d netflex -c \"SELECT count(*) FROM location_rules;\""
```

Expected: 13 (不翻倍)

### Task S1-7: SQLAlchemy Models — `app/models/position.py`

**Files:** Create `app/models/position.py` + Modify `app/models/__init__.py`

- [ ] **Step 1: 写 5 个 Model (2 位置 + 3 配置)**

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


class LocationRule(db.Model):
    """配置中心 — 7 类 scope (global/scene/wall/beacon_default/coverage/kpi/floor_mapping)."""
    __tablename__ = 'location_rules'

    id = db.Column(db.Integer, primary_key=True)
    scope = db.Column(db.String(32), nullable=False, index=True)
    key = db.Column(db.String(64), nullable=True)
    name = db.Column(db.String(128), nullable=True)
    parameters = db.Column(db.JSON, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)


class LocationCalibration(db.Model):
    """校准采样 (本 spec 阶段空表, Sprint 3+ MapManagement 录入)."""
    __tablename__ = 'location_calibrations'

    id = db.Column(db.Integer, primary_key=True)
    floor_id = db.Column(db.Integer, db.ForeignKey('floors.id', ondelete='CASCADE'), nullable=False)
    x_m = db.Column(db.Float, nullable=False)
    y_m = db.Column(db.Float, nullable=False)
    rssi_vector = db.Column(db.JSON, nullable=False)
    sampled_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    sampled_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    status = db.Column(db.String(16), default='active', nullable=False)
    notes = db.Column(db.Text, nullable=True)


class FloorZone(db.Model):
    """楼层多边形分区 (本 spec 阶段空表, Sprint 3+ MapManagement 编辑)."""
    __tablename__ = 'floor_zones'

    id = db.Column(db.Integer, primary_key=True)
    floor_id = db.Column(db.Integer, db.ForeignKey('floors.id', ondelete='CASCADE'), nullable=False)
    name = db.Column(db.String(128), nullable=True)
    polygon = db.Column(db.JSON, nullable=False)
    scene_key = db.Column(db.String(64), nullable=False)
    override_n = db.Column(db.Float, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
```

- [ ] **Step 2: 在 `app/models/__init__.py` 加 export**

```bash
scp root@100.73.245.109:/root/Netflex_claude/Netflex/app/models/__init__.py d:/tmp/models__init__.py
ssh root@100.73.245.109 "tail -15 /root/Netflex_claude/Netflex/app/models/__init__.py"
```

观察现有 export 风格，用 Edit tool 在 d:/tmp/models__init__.py 追加：

```python
from app.models.position import (
    DevicePositionCurrent, DevicePositionTs,
    LocationRule, LocationCalibration, FloorZone,
)
```

> 若 `__init__.py` 有 `__all__` list，把这 5 个名字也加进去。

- [ ] **Step 3: scp + restart + ORM 验证**

```bash
scp d:/tmp/position.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/models/position.py
scp d:/tmp/models__init__.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/models/__init__.py
ssh root@100.73.245.109 "docker restart netflex-app && sleep 4 && docker exec netflex-app python -c '
from app import create_app
from app.models import DevicePositionCurrent, DevicePositionTs, LocationRule, LocationCalibration, FloorZone
app = create_app()
with app.app_context():
    print(\"current:\", DevicePositionCurrent.query.count())
    print(\"ts:\", DevicePositionTs.query.count())
    print(\"rules:\", LocationRule.query.count())
    print(\"calib:\", LocationCalibration.query.count())
    print(\"zones:\", FloorZone.query.count())
'"
```

Expected: current 0 / ts 0 / rules 13 / calib 0 / zones 0

### Task S1-8: Engine 输入契约 — `observation.py`

**Files:** Create `app/positioning/engine/observation.py`

- [ ] **Step 1: 写 PositionObservation + 子类型**

```python
# app/positioning/engine/observation.py
"""定位中台输入契约 — Adapter 输出 / Engine 输入 (架构原则 Q1 数据源解耦)."""
from __future__ import annotations

from dataclasses import dataclass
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
    source_endpoint: str
    source_message_id: str
    received_at: datetime


@dataclass
class PositionObservation:
    device_id: int
    device_code: str
    ts: datetime
    beacons: list                            # list[BeaconObservation]
    gps: Optional[GpsObservation] = None
    battery: Optional[int] = None
    meta: Optional[ObservationMeta] = None
    raw: Optional[dict] = None

    def has_any_beacon(self) -> bool:
        return len(self.beacons) > 0

    def has_multi_beacon_with_rssi(self) -> bool:
        return len(self.beacons) >= 3 and all(b.rssi is not None for b in self.beacons)

    def has_gps(self) -> bool:
        return self.gps is not None
```

- [ ] **Step 2: scp + smoke**

```bash
scp d:/tmp/observation.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/engine/observation.py
ssh root@100.73.245.109 "docker exec netflex-app python -c '
from app.positioning.engine.observation import PositionObservation, BeaconObservation
from datetime import datetime, timezone
obs = PositionObservation(device_id=1, device_code=\"T\", ts=datetime.now(timezone.utc),
    beacons=[BeaconObservation(beacon_code=\"BT\", rssi=None)])
assert obs.has_any_beacon() and not obs.has_multi_beacon_with_rssi() and not obs.has_gps()
print(\"observation OK\")
'"
```

Expected: `observation OK`

### Task S1-9: Engine 输出契约 — `result.py`

**Files:** Create `app/positioning/engine/result.py`

- [ ] **Step 1: 写 DevicePosition + 子类型 (字段跟前端 types.js 对齐)**

```python
# app/positioning/engine/result.py
"""定位中台输出契约 — Engine/Storage/Broadcaster/API 共用. 跟 frontend services/positions/types.js 1:1."""
from __future__ import annotations

from dataclasses import dataclass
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
    x: float
    y: float
    nearest_beacon_id: Optional[int] = None
    distance_to_beacon_m: Optional[float] = None


@dataclass
class DevicePosition:
    device_id: int
    ts: datetime
    mode: str                                 # outdoor/indoor/static/unknown
    source: str
    is_stale: bool = False
    accuracy_m: Optional[float] = None
    outdoor: Optional[OutdoorPosition] = None
    indoor: Optional[IndoorPosition] = None
    algo_metadata: Optional[dict] = None
    project_id: Optional[int] = None          # Storage 层 JOIN devices 填

    def to_db_row(self) -> dict:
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

- [ ] **Step 2: scp + smoke**

```bash
scp d:/tmp/result.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/engine/result.py
ssh root@100.73.245.109 "docker exec netflex-app python -c '
from app.positioning.engine.result import DevicePosition, IndoorPosition
from datetime import datetime, timezone
p = DevicePosition(device_id=1, ts=datetime.now(timezone.utc), mode=\"indoor\", source=\"x\",
    indoor=IndoorPosition(area_id=5, floor_id=12, x=10.0, y=8.0, nearest_beacon_id=42, distance_to_beacon_m=0.0))
r = p.to_db_row()
assert r[\"mode\"]==\"indoor\" and r[\"indoor_x\"]==10.0
print(\"result OK\")
'"
```

Expected: `result OK`

### Task S1-10: Strategy 基类 + NearestBeaconV1

**Files:** Create `app/positioning/engine/strategies/base.py` + `nearest_beacon_v1.py`

- [ ] **Step 1: 写 BaseStrategy**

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

- [ ] **Step 2: 写 NearestBeaconV1 (P1 主力, bt_code OR 兜底 — S0-3 结论)**

```python
# app/positioning/engine/strategies/nearest_beacon_v1.py
"""单点信标 → 设备位置 = 信标静态位置. 适用 PNR2000 raw.blueTooth 单信标. 精度信标级 (5m)."""
import logging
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
        beacon = Device.query.filter(
            or_(Device.device_code == beacon_code, Device.ble_uuid == beacon_code)
        ).filter(Device.deleted_at.is_(None)).first()

        if beacon is None:
            logger.warning('NearestBeaconV1: beacon code %s not found', beacon_code)
            return DevicePosition(
                device_id=obs.device_id, ts=obs.ts, mode='unknown', source=self.SOURCE,
                is_stale=False, algo_metadata={'reason': 'beacon_not_found', 'beacon_code': beacon_code})

        has_indoor = (beacon.area_id and beacon.floor_id
                      and beacon.indoor_pos_x is not None and beacon.indoor_pos_y is not None)
        has_outdoor = beacon.position_lng is not None and beacon.position_lat is not None

        if has_indoor:
            return DevicePosition(
                device_id=obs.device_id, ts=obs.ts, mode='indoor', source=self.SOURCE,
                accuracy_m=self.DEFAULT_ACCURACY_M, is_stale=False,
                indoor=IndoorPosition(
                    area_id=beacon.area_id, floor_id=beacon.floor_id,
                    x=beacon.indoor_pos_x, y=beacon.indoor_pos_y,
                    nearest_beacon_id=beacon.id, distance_to_beacon_m=0.0),
                algo_metadata={'beacon_code': beacon_code})

        if has_outdoor:
            return DevicePosition(
                device_id=obs.device_id, ts=obs.ts, mode='outdoor', source=self.SOURCE,
                accuracy_m=self.DEFAULT_ACCURACY_M, is_stale=False,
                outdoor=OutdoorPosition(lng=beacon.position_lng, lat=beacon.position_lat),
                algo_metadata={'beacon_code': beacon_code})

        return DevicePosition(
            device_id=obs.device_id, ts=obs.ts, mode='unknown', source=self.SOURCE,
            is_stale=False, algo_metadata={'reason': 'beacon_no_position', 'beacon_id': beacon.id})
```

- [ ] **Step 3: scp + smoke**

```bash
scp d:/tmp/base_strategy.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/engine/strategies/base.py
scp d:/tmp/nearest_beacon_v1.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/engine/strategies/nearest_beacon_v1.py
ssh root@100.73.245.109 "docker exec netflex-app python -c '
from app.positioning.engine.strategies.nearest_beacon_v1 import NearestBeaconV1
print(\"NearestBeaconV1 SOURCE=\", NearestBeaconV1().SOURCE)
'"
```

Expected: `NearestBeaconV1 SOURCE= engine_v1_nearest_beacon`

### Task S1-11: GpsPassthrough + StaticFromDeviceMaster

**Files:** Create `gps_passthrough.py` + `static_from_device_master.py`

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
            device_id=obs.device_id, ts=obs.ts, mode='outdoor', source=self.SOURCE,
            accuracy_m=obs.gps.accuracy_m, is_stale=False,
            outdoor=OutdoorPosition(lng=obs.gps.lng, lat=obs.gps.lat))
```

- [ ] **Step 2: 写 StaticFromDeviceMaster (注意 `position_lng/position_lat`)**

```python
# app/positioning/engine/strategies/static_from_device_master.py
from datetime import datetime, timezone
from app.positioning.engine.result import DevicePosition, IndoorPosition, OutdoorPosition
from app.positioning.engine.strategies.base import BaseStrategy


class StaticFromDeviceMaster(BaseStrategy):
    """静态设备 — 位置取自 devices 主数据 (信标本身/天线/固定设施)."""
    SOURCE = 'static'

    def locate(self, device) -> DevicePosition:
        ts = datetime.now(timezone.utc)
        has_indoor = (device.area_id and device.floor_id
                      and device.indoor_pos_x is not None and device.indoor_pos_y is not None)
        if has_indoor:
            return DevicePosition(
                device_id=device.id, ts=ts, mode='static', source=self.SOURCE,
                accuracy_m=0.0, is_stale=False,
                indoor=IndoorPosition(
                    area_id=device.area_id, floor_id=device.floor_id,
                    x=device.indoor_pos_x, y=device.indoor_pos_y,
                    nearest_beacon_id=device.id, distance_to_beacon_m=0.0))
        if device.position_lng is not None and device.position_lat is not None:
            return DevicePosition(
                device_id=device.id, ts=ts, mode='static', source=self.SOURCE,
                accuracy_m=0.0, is_stale=False,
                outdoor=OutdoorPosition(lng=device.position_lng, lat=device.position_lat))
        return DevicePosition(
            device_id=device.id, ts=ts, mode='unknown', source=self.SOURCE,
            is_stale=True, algo_metadata={'reason': 'static_device_no_master_position'})
```

- [ ] **Step 3: scp + smoke**

```bash
scp d:/tmp/gps_passthrough.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/engine/strategies/gps_passthrough.py
scp d:/tmp/static_from_device_master.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/engine/strategies/static_from_device_master.py
ssh root@100.73.245.109 "docker exec netflex-app python -c 'from app.positioning.engine.strategies import gps_passthrough, static_from_device_master; print(\"strategies OK\")'"
```

Expected: `strategies OK`

### Task S1-12: RulesCache (启动加载 + PUT 失效)

**Files:** Create `app/positioning/engine/rules/rules_cache.py`

- [ ] **Step 1: 写 RulesCache (spec §5.4, 单 worker 内存 cache)**

```python
# app/positioning/engine/rules/rules_cache.py
"""7 类配置内存缓存. 启动 load, PUT 后 invalidate. 单 worker (跨 worker 留 Spec C Redis)."""
import logging
import threading
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


class RulesCache:
    def __init__(self):
        self._lock = threading.Lock()
        self._global = None
        self._scenes = {}
        self._walls = {}
        self._beacon_defaults = {}
        self._coverage_thresholds = []
        self._kpi = None
        self._floor_mappings = {}
        self._loaded_at = None

    def load(self):
        from app.models import LocationRule
        with self._lock:
            self._global = None
            self._scenes = {}
            self._walls = {}
            self._beacon_defaults = {}
            self._coverage_thresholds = []
            self._kpi = None
            self._floor_mappings = {}
            try:
                rules = LocationRule.query.filter_by(is_active=True).all()
            except Exception as e:
                logger.error('RulesCache load failed: %s', e)
                self._loaded_at = datetime.now(timezone.utc)
                return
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

- [ ] **Step 2: scp + smoke (load 后 global default_path_loss_n=2.5)**

```bash
scp d:/tmp/rules_cache.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/engine/rules/rules_cache.py
ssh root@100.73.245.109 "docker exec netflex-app python -c '
from app import create_app
from app.positioning.engine.rules.rules_cache import get_rules_cache
app = create_app()
with app.app_context():
    c = get_rules_cache()
    print(\"global n:\", c.global_settings().get(\"default_path_loss_n\"))
    print(\"scenes:\", sorted(c.scenes().keys()))
'"
```

Expected: `global n: 2.5` + `scenes: ['factory','free_space','office','open_indoor','outdoor_obstr']`

### Task S1-13: LocationEstimator (三级降级 n 值评估)

**Files:** Create `app/positioning/engine/rules/location_estimator.py`

> 本 spec 阶段 Strategy **不调用** (nearest_beacon 不需 n)，但 Spec C Part J Stage 2 强依赖。空表期返 `default` (confidence 0.30) 是预期行为 (R12)。

- [ ] **Step 1: 写 LocationEstimator (spec §5.3 完整)**

```python
# app/positioning/engine/rules/location_estimator.py
"""三级降级 n 值评估 (BLE 文档 § H). calibrated → zone → floor_scene → default."""
from typing import Literal
from dataclasses import dataclass

DataSource = Literal['calibrated', 'zone', 'floor_scene', 'default']


@dataclass
class NEstimate:
    n_value: float
    source: DataSource
    confidence: float
    metadata: dict


class LocationEstimator:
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
        g = self.rules.global_settings()
        return NEstimate(
            n_value=g.get('default_path_loss_n', 2.5),
            source='default', confidence=0.30,
            metadata={'reason': 'no rule configured'})

    def _try_calibration(self, x, y, floor_id):
        from app.models import LocationCalibration
        g = self.rules.global_settings()
        radius = g.get('calibration_radius_m', 5.0)
        min_samples = g.get('min_calibration_samples', 3)
        nearby = (LocationCalibration.query
                  .filter_by(floor_id=floor_id, status='active')
                  .filter((LocationCalibration.x_m - x) * (LocationCalibration.x_m - x)
                          + (LocationCalibration.y_m - y) * (LocationCalibration.y_m - y) <= radius * radius)
                  .all())
        if len(nearby) < min_samples:
            return None
        n_fit, r2 = self._fit_n_log_distance(nearby)
        if r2 < g.get('min_r_squared', 0.6):
            return None
        return NEstimate(n_value=n_fit, source='calibrated',
                         confidence=g.get('confidence_threshold_calibrated', 0.85),
                         metadata={'sample_count': len(nearby), 'r_squared': r2})

    def _try_zone(self, x, y, floor_id):
        from app.models import FloorZone
        for zone in FloorZone.query.filter_by(floor_id=floor_id).all():
            if self._point_in_polygon(x, y, zone.polygon):
                if zone.override_n is not None:
                    n = zone.override_n
                else:
                    scene = self.rules.scenes().get(zone.scene_key)
                    if not scene:
                        continue
                    n = scene['n']
                return NEstimate(n_value=n, source='zone',
                                 confidence=self.rules.global_settings().get('confidence_threshold_zone', 0.65),
                                 metadata={'zone_id': zone.id, 'scene_key': zone.scene_key})
        return None

    def _try_floor_scene(self, floor_id):
        fmap = self.rules.floor_mappings().get(floor_id)
        if not fmap:
            return None
        scene = self.rules.scenes().get(fmap.get('scene_key'))
        if not scene:
            return None
        n = fmap.get('override_n') or scene['n']
        return NEstimate(n_value=n, source='floor_scene',
                         confidence=self.rules.global_settings().get('confidence_threshold_floor', 0.45),
                         metadata={'scene_key': fmap.get('scene_key')})

    @staticmethod
    def _fit_n_log_distance(calibrations):
        """对数距离模型反算 n: RSSI(d)=TxPower-10n*log10(d). 返 (n, R²). 简化版, 全功能留 Spec C."""
        import math
        from app.models.device import Device
        points = []
        for cal in calibrations:
            for beacon_id_str, rssi in (cal.rssi_vector or {}).items():
                beacon = Device.query.get(int(beacon_id_str))
                if beacon is None or beacon.indoor_pos_x is None:
                    continue
                d = math.hypot(cal.x_m - beacon.indoor_pos_x, cal.y_m - beacon.indoor_pos_y)
                if d <= 0.1:
                    continue
                tx_power = -59  # 默认 iBeacon, 配置可覆盖 (Spec C)
                points.append((d, rssi, tx_power))
        if len(points) < 3:
            return 2.5, 0.0
        sum_x = sum_y = sum_xx = sum_xy = 0.0
        for d, rssi, tx in points:
            x_val = math.log10(d)
            y_val = (tx - rssi) / 10.0
            sum_x += x_val; sum_y += y_val; sum_xx += x_val * x_val; sum_xy += x_val * y_val
        n = len(points)
        denom = sum_xx * n - sum_x * sum_x
        if abs(denom) < 1e-9:
            return 2.5, 0.0
        n_fit = (sum_xy * n - sum_x * sum_y) / denom
        mean_y = sum_y / n
        ss_tot = ss_res = 0.0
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
        """ray casting. polygon=[[x1,y1],...]."""
        n = len(polygon)
        if n < 3:
            return False
        inside = False
        j = n - 1
        for i in range(n):
            xi, yi = polygon[i][0], polygon[i][1]
            xj, yj = polygon[j][0], polygon[j][1]
            if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi):
                inside = not inside
            j = i
        return inside
```

- [ ] **Step 2: scp + smoke (空表 → default 0.30；point_in_polygon 单测)**

```bash
scp d:/tmp/location_estimator.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/engine/rules/location_estimator.py
ssh root@100.73.245.109 "docker exec netflex-app python -c '
from app import create_app
from app.positioning.engine.rules.rules_cache import get_rules_cache
from app.positioning.engine.rules.location_estimator import LocationEstimator
app = create_app()
with app.app_context():
    est = LocationEstimator(get_rules_cache())
    r = est.get_n(5.0, 5.0, floor_id=1)
    print(\"source=\", r.source, \"n=\", r.n_value, \"conf=\", r.confidence)
    assert r.source == \"default\" and r.confidence == 0.30
    assert LocationEstimator._point_in_polygon(1, 1, [[0,0],[2,0],[2,2],[0,2]]) is True
    assert LocationEstimator._point_in_polygon(3, 3, [[0,0],[2,0],[2,2],[0,2]]) is False
    print(\"estimator OK\")
'"
```

Expected: `source= default n= 2.5 conf= 0.3` + `estimator OK`

### Task S1-14: Storage — current_repo + ts_repo

**Files:** Create `app/positioning/storage/current_repo.py` + `ts_repo.py`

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
    row = pos.to_db_row()
    row['last_update_at'] = db.func.now()
    row['is_stale'] = False
    stmt = insert(DevicePositionCurrent).values(**row)
    stmt = stmt.on_conflict_do_update(
        index_elements=['device_id'],
        set_={k: v for k, v in row.items() if k != 'device_id'})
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
    row = pos.to_db_row()
    try:
        db.session.add(DevicePositionTs(**row))
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        logger.warning('ts_repo.insert failed (device_id=%s, ts=%s): %s', pos.device_id, pos.ts, e)
```

- [ ] **Step 3: scp + 集成测试 (写 1 条 / 读 / 清理)**

```bash
scp d:/tmp/current_repo.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/storage/current_repo.py
scp d:/tmp/ts_repo.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/storage/ts_repo.py
ssh root@100.73.245.109 "docker exec netflex-app python -c '
from app import create_app
from app.positioning.storage import current_repo, ts_repo
from app.positioning.engine.result import DevicePosition, IndoorPosition
from app.models.device import Device
from app.models import DevicePositionCurrent, DevicePositionTs
from datetime import datetime, timezone
app = create_app()
with app.app_context():
    dev = Device.query.filter_by(device_type=\"对讲机\").first()
    assert dev, \"NO_TALKIE_DEVICE\"
    p = DevicePosition(device_id=dev.id, ts=datetime.now(timezone.utc), mode=\"indoor\", source=\"test\",
        indoor=IndoorPosition(area_id=1, floor_id=1, x=5.0, y=5.0, nearest_beacon_id=None, distance_to_beacon_m=0))
    current_repo.upsert(p); ts_repo.insert(p)
    print(\"current:\", DevicePositionCurrent.query.count(), \"ts:\", DevicePositionTs.query.count())
'"
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"DELETE FROM device_position_current WHERE source='test'; DELETE FROM device_positions_ts WHERE source='test';\""
```

Expected: `current: 1 ts: 1`，清理后无残留

### Task S1-15: Storage — rules_repo + calibration_repo + zone_repo

**Files:** Create `rules_repo.py` + `calibration_repo.py` + `zone_repo.py`

- [ ] **Step 1: 写 rules_repo (get_all/put_all + 单条 CRUD + restore_defaults)**

```python
# app/positioning/storage/rules_repo.py
"""LocationRule CRUD (配置中心). 全量 PUT 走 AlarmRules 套路."""
from datetime import datetime, timezone
from app.extensions import db


def _invalidate():
    from app.positioning.engine.rules.rules_cache import get_rules_cache
    get_rules_cache().invalidate()


def get_all() -> dict:
    return {
        'global': _get_singleton('global'),
        'scenes': _list_by_scope('scene'),
        'walls': _list_by_scope('wall'),
        'beacon_defaults': _list_by_scope('beacon_default'),
        'coverage_thresholds': _get_singleton('coverage'),
        'kpi': _get_singleton('kpi'),
        'floor_mappings': _list_by_scope('floor_mapping'),
    }


def get_by_scope(scope: str):
    if scope in ('global', 'coverage', 'kpi'):
        return _get_singleton(scope)
    return _list_by_scope(scope)


# === 全量 PUT (7 scope 一次写) ===
_SCOPE_MAP = {
    'global': 'global', 'scenes': 'scene', 'walls': 'wall',
    'beacon_defaults': 'beacon_default', 'coverage_thresholds': 'coverage',
    'kpi': 'kpi', 'floor_mappings': 'floor_mapping',
}
_SINGLETON_KEYS = {'global', 'coverage_thresholds', 'kpi'}


def put_all(payload: dict, user_id: int) -> None:
    try:
        for key, items in payload.items():
            scope = _SCOPE_MAP.get(key)
            if not scope:
                continue
            if key in _SINGLETON_KEYS:
                _put_singleton(scope, items, user_id)
            else:
                _put_list(scope, items, user_id)
        db.session.commit()
        _invalidate()
    except Exception:
        db.session.rollback()
        raise


# === 单条 CRUD ===
def create_one(scope: str, item: dict, user_id: int) -> int:
    from app.models import LocationRule
    key = item.get('key')
    r = LocationRule(scope=scope, key=str(key) if key is not None else None,
                     name=item.get('name'), parameters=item.get('parameters', {}),
                     updated_by=user_id, is_active=True)
    db.session.add(r)
    db.session.commit()
    _invalidate()
    return r.id


def update_one(rid: int, item: dict, user_id: int) -> bool:
    from app.models import LocationRule
    r = LocationRule.query.get(rid)
    if r is None:
        return False
    if 'name' in item:
        r.name = item['name']
    if 'parameters' in item:
        r.parameters = item['parameters']
    if 'key' in item and item['key'] is not None:
        r.key = str(item['key'])
    if 'is_active' in item:
        r.is_active = bool(item['is_active'])
    r.updated_by = user_id
    r.updated_at = datetime.now(timezone.utc)
    db.session.commit()
    _invalidate()
    return True


def delete_one(rid: int) -> bool:
    from app.models import LocationRule
    r = LocationRule.query.get(rid)
    if r is None:
        return False
    if r.key == 'singleton':
        raise ValueError('singleton rule cannot be deleted')
    db.session.delete(r)
    db.session.commit()
    _invalidate()
    return True


def restore_defaults(scope: str, user_id: int) -> None:
    from app.models import LocationRule
    from app.positioning.engine.rules.defaults import (
        GLOBAL_PARAMS_DEFAULTS, SCENE_DEFAULTS, WALL_DEFAULTS,
        BEACON_DEFAULTS, COVERAGE_THRESHOLDS_DEFAULT, KPI_PARAMS_DEFAULTS,
    )
    targets = (['global', 'scene', 'wall', 'beacon_default', 'coverage', 'kpi']
               if scope == 'all' else [scope])
    for sc in targets:
        LocationRule.query.filter_by(scope=sc).delete()
        if sc == 'global':
            db.session.add(LocationRule(scope='global', key='singleton', name='全局参数',
                parameters=GLOBAL_PARAMS_DEFAULTS, updated_by=user_id, is_active=True))
        elif sc == 'scene':
            for s in SCENE_DEFAULTS:
                db.session.add(LocationRule(scope='scene', key=s['key'], name=s['name'],
                    parameters={'name': s['name'], 'n': s['n'], 'description': s['description']},
                    updated_by=user_id, is_active=True))
        elif sc == 'wall':
            for w in WALL_DEFAULTS:
                db.session.add(LocationRule(scope='wall', key=w['key'], name=w['name'],
                    parameters={'name': w['name'], 'extra_db': w['extra_db'], 'color': w['color']},
                    updated_by=user_id, is_active=True))
        elif sc == 'beacon_default':
            for b in BEACON_DEFAULTS:
                db.session.add(LocationRule(scope='beacon_default', key=b['key'], name=b['name'],
                    parameters=b['parameters'], updated_by=user_id, is_active=True))
        elif sc == 'coverage':
            db.session.add(LocationRule(scope='coverage', key='singleton', name='覆盖判定阈值',
                parameters=COVERAGE_THRESHOLDS_DEFAULT, updated_by=user_id, is_active=True))
        elif sc == 'kpi':
            db.session.add(LocationRule(scope='kpi', key='singleton', name='业务 KPI',
                parameters=KPI_PARAMS_DEFAULTS, updated_by=user_id, is_active=True))
    db.session.commit()
    _invalidate()


# === helpers ===
def _get_singleton(scope: str):
    from app.models import LocationRule
    r = LocationRule.query.filter_by(scope=scope, key='singleton', is_active=True).first()
    return r.parameters if r else None


def _list_by_scope(scope: str) -> list:
    from app.models import LocationRule
    rows = LocationRule.query.filter_by(scope=scope, is_active=True).all()
    return [{'id': r.id, 'key': r.key, 'name': r.name, 'parameters': r.parameters} for r in rows]


def _put_singleton(scope: str, params, user_id: int):
    from app.models import LocationRule
    r = LocationRule.query.filter_by(scope=scope, key='singleton').first()
    if r is None:
        db.session.add(LocationRule(scope=scope, key='singleton', parameters=params,
                                    updated_by=user_id, is_active=True))
    else:
        r.parameters = params
        r.updated_by = user_id
        r.updated_at = datetime.now(timezone.utc)
        r.is_active = True


def _put_list(scope: str, items: list, user_id: int):
    """全量替换: 软删旧 active (is_active=false) + 新写入 (部分唯一索引允许历史行)."""
    from app.models import LocationRule
    LocationRule.query.filter_by(scope=scope, is_active=True).update({'is_active': False})
    for item in items or []:
        key = item.get('key')
        if not key:
            continue
        db.session.add(LocationRule(scope=scope, key=str(key), name=item.get('name'),
            parameters=item.get('parameters', {}), updated_by=user_id, is_active=True))
```

- [ ] **Step 2: 写 calibration_repo + zone_repo (read-only)**

```python
# app/positioning/storage/calibration_repo.py
def list_by_floor(floor_id: int) -> list:
    from app.models import LocationCalibration
    return [{
        'id': c.id, 'floor_id': c.floor_id, 'x_m': c.x_m, 'y_m': c.y_m,
        'rssi_vector': c.rssi_vector,
        'sampled_at': c.sampled_at.isoformat() if c.sampled_at else None,
        'status': c.status, 'notes': c.notes,
    } for c in LocationCalibration.query.filter_by(floor_id=floor_id, status='active').all()]
```

```python
# app/positioning/storage/zone_repo.py
def list_by_floor(floor_id: int) -> list:
    from app.models import FloorZone
    return [{
        'id': z.id, 'floor_id': z.floor_id, 'name': z.name,
        'polygon': z.polygon, 'scene_key': z.scene_key, 'override_n': z.override_n,
    } for z in FloorZone.query.filter_by(floor_id=floor_id).all()]
```

- [ ] **Step 3: scp + 集成测试 (get_all 返 13 行结构 + put_all round-trip)**

```bash
scp d:/tmp/rules_repo.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/storage/rules_repo.py
scp d:/tmp/calibration_repo.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/storage/calibration_repo.py
scp d:/tmp/zone_repo.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/storage/zone_repo.py
ssh root@100.73.245.109 "docker exec netflex-app python -c '
from app import create_app
from app.positioning.storage import rules_repo, calibration_repo, zone_repo
app = create_app()
with app.app_context():
    allr = rules_repo.get_all()
    print(\"scenes:\", len(allr[\"scenes\"]), \"global n:\", allr[\"global\"][\"default_path_loss_n\"])
    assert len(allr[\"scenes\"]) == 5 and len(allr[\"walls\"]) == 5
    # put_all round-trip: 改一个 scene name 再读回
    payload = {\"scenes\": [dict(key=s[\"key\"], name=s[\"name\"]+\"X\" if s[\"key\"]==\"office\" else s[\"name\"], parameters=s[\"parameters\"]) for s in allr[\"scenes\"]]}
    rules_repo.put_all(payload, user_id=1)
    after = {s[\"key\"]: s[\"name\"] for s in rules_repo.get_all()[\"scenes\"]}
    print(\"office after:\", after.get(\"office\"))
    assert after.get(\"office\") == \"办公室X\" and len(after) == 5
    # 还原
    rules_repo.restore_defaults(\"scene\", 1)
    assert rules_repo.get_all()[\"scenes\"].__len__() == 5
    print(\"calib:\", calibration_repo.list_by_floor(1), \"zones:\", zone_repo.list_by_floor(1))
    print(\"rules_repo OK\")
'"
```

Expected: `scenes: 5 global n: 2.5` / `office after: 办公室X` / `calib: [] zones: []` / `rules_repo OK` (验证 put_all 软删+新增不撞唯一索引)

### Task S1-16: Engine Pipeline + process() 入口

**Files:** Create `app/positioning/engine/pipeline.py` + Modify `app/positioning/__init__.py`

- [ ] **Step 1: 写 PositioningEngine + process()**

```python
# app/positioning/engine/pipeline.py
"""定位中台 Engine — Strategy 路由 + 持久化协调."""
import logging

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
            logger.info('multi_beacon_with_rssi observed but trilateration_v2 not yet (device_id=%s)', obs.device_id)
            return self.nearest_beacon.locate(obs)
        if obs.has_any_beacon():
            return self.nearest_beacon.locate(obs)
        if obs.has_gps():
            return self.gps_passthrough.locate(obs)
        if device.positioning_capability == 'static':
            return self.static.locate(device)
        return DevicePosition(
            device_id=obs.device_id, ts=obs.ts, mode='unknown', source='unknown', is_stale=True,
            algo_metadata={'reason': 'no_observation_data', 'capability': device.positioning_capability})


_engine = PositioningEngine()


def process(obs: PositionObservation) -> None:
    """对外入口 — 协调器: locate → persist. (S5 会包 FrameLog)."""
    device = Device.query.get(obs.device_id)
    if device is None:
        logger.warning('positioning.process: device_id=%s not found', obs.device_id)
        return
    pos = _engine.locate(obs, device)
    pos.project_id = device.project_id
    current_repo.upsert(pos)
    ts_repo.insert(pos)
```

- [ ] **Step 2: 改 `app/positioning/__init__.py` export pipeline**

```python
# app/positioning/__init__.py
"""位置服务中台 (架构原则见 spec §2)."""
from app.positioning.engine import pipeline

__all__ = ['pipeline']
```

- [ ] **Step 3: scp + smoke**

```bash
scp d:/tmp/pipeline.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/engine/pipeline.py
scp d:/tmp/positioning__init__.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/__init__.py
ssh root@100.73.245.109 "docker exec netflex-app python -c 'from app.positioning import pipeline; print(\"process callable:\", callable(pipeline.process))'"
```

Expected: `process callable: True`

### Task S1-17: TalkieP1Adapter

**Files:** Create `app/positioning/adapters/base.py` + `talkie_p1.py`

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

- [ ] **Step 2: 写 TalkieP1Adapter (自带 _parse_reported_at 防循环 import)**

```python
# app/positioning/adapters/talkie_p1.py
import logging
import uuid
from datetime import datetime, timezone

from app.models.device import Device
from app.positioning.engine.observation import (
    PositionObservation, BeaconObservation, GpsObservation, ObservationMeta)
from app.positioning.adapters.base import BaseAdapter

logger = logging.getLogger(__name__)


def _parse_reported_at(value):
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
                source_adapter=self.SOURCE_ADAPTER, source_endpoint=self.SOURCE_ENDPOINT,
                source_message_id=str(uuid.uuid4()), received_at=datetime.now(timezone.utc)),
            raw=payload)
```

- [ ] **Step 3: scp + 集成测试**

```bash
scp d:/tmp/base_adapter.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/adapters/base.py
scp d:/tmp/talkie_p1.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/adapters/talkie_p1.py
ssh root@100.73.245.109 "docker exec netflex-app python -c '
from app import create_app
from app.positioning.adapters.talkie_p1 import TalkieP1Adapter
from app.models.device import Device
app = create_app()
with app.app_context():
    dev = Device.query.filter_by(device_type=\"对讲机\").first(); assert dev
    obs = TalkieP1Adapter().to_observation({\"device_code\": dev.device_code, \"battery\": 87,
        \"reported_at\": \"2026-05-29T10:00:00Z\", \"raw\": {\"blueTooth\": \"TEST_BEACON_01\"}})
    assert obs and obs.device_id == dev.id and obs.beacons[0].beacon_code == \"TEST_BEACON_01\"
    print(\"TalkieP1Adapter OK\")
'"
```

Expected: `TalkieP1Adapter OK`

### Task S1-18: 改造 talkie_reports.py POST handler 调 pipeline

**Files:** Modify `app/routes/talkie_reports.py` POST handler

- [ ] **Step 1: scp 现有 handler，确认 commit + return 行**

```bash
scp root@100.73.245.109:/root/Netflex_claude/Netflex/app/routes/talkie_reports.py d:/tmp/talkie_reports.py
ssh root@100.73.245.109 "grep -n 'db.session.commit()\\|return jsonify\\|items =\\|created_ids' /root/Netflex_claude/Netflex/app/routes/talkie_reports.py | head"
```

> 确认 handler 里 `items` 与 `created_ids` 变量名 (若不同，下面代码按真实变量名改)。

- [ ] **Step 2: 用 Edit tool 在 `db.session.commit()` 之后、`return jsonify(...)` 之前插入**

```python
    # ── 位置服务中台 (LOC-A): 调引擎, try/except 不阻塞 ingest 响应 ──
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
                from flask import current_app
                current_app.logger.warning('positioning pipeline error (non-fatal): %s', e)
    except Exception as e:
        from flask import current_app
        current_app.logger.error('positioning pipeline import failed: %s', e)
```

- [ ] **Step 3: scp + (dev 自动 reload) + 端到端验证**

```bash
scp d:/tmp/talkie_reports.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/routes/talkie_reports.py
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"SELECT device_code FROM devices WHERE device_type='对讲机' LIMIT 1;\" -c \"SELECT device_code FROM devices WHERE device_type='信标' AND area_id IS NOT NULL LIMIT 1;\""
```

记下对讲机 code 和信标 code，POST (admin JWT)：

```bash
ssh root@100.73.245.109 "docker exec netflex-app sh -c '
ADMIN_JWT=\$(python -c \"from flask_jwt_extended import create_access_token; from app import create_app; app=create_app();
import sys
with app.app_context(): sys.stdout.write(create_access_token(identity=1))\")
curl -s -X POST http://localhost:5001/api/talkie-reports -H \"Content-Type: application/json\" -H \"Authorization: Bearer \$ADMIN_JWT\" \
  -d \"{\\\"device_code\\\":\\\"<对讲机 device_code>\\\",\\\"battery\\\":80,\\\"reported_at\\\":\\\"2026-05-29T10:00:00Z\\\",\\\"raw\\\":{\\\"blueTooth\\\":\\\"<已知信标 device_code>\\\"}}\"
'"
```

Expected: `{"created":1,...}` (或真实 handler 返回结构)

- [ ] **Step 4: SQL 验证 current + ts 写入**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"
  SELECT device_id, mode, source, area_id, floor_id, indoor_x, indoor_y FROM device_position_current ORDER BY last_update_at DESC LIMIT 3;
  SELECT count(*) FROM device_positions_ts;\""
```

Expected: ≥1 行 current (mode 跟信标实际位置一致, source=engine_v1_nearest_beacon) + ts count≥1

### Task S1-19: Sprint S1 deploy 验证 + commit

- [ ] **Step 1: `make deploy` 烤进 prod image + `make smoke` 验 SHA1 一致**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && make deploy 2>&1 | tail -20"
```

Expected: build 成功 + smoke 输出 `容器 SHA1 == Host SHA1` + beacons API HTTP 200 + app create OK。**若 SHA1 不一致 → image 没烤进新代码，排查后重 deploy**。

> 部署后切回 dev 继续: `make dev` (S2 还要迭代)。

- [ ] **Step 2: git status 检查**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && git status -s"
```

Expected: app/__init__.py + app/models/position.py + app/models/__init__.py + app/positioning/* + app/routes/talkie_reports.py 改动

- [ ] **Step 3: commit (仅在用户显式提交指令后执行)**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && git add -A && git commit -m '$(cat <<'EOF'
feat(positioning): 位置中台 Spec A Sprint S1 — 5 表 + Engine + 配置中心后端 (LOC-A-S1)

PNR2000 上报 → TalkieP1Adapter → PositioningEngine → device_position_current (UPSERT) +
device_positions_ts (hypertable). 配置中心 location_rules 7 类种子 + RulesCache + LocationEstimator 三级降级就绪.

Migration (_auto_migrate 自研):
- devices.positioning_capability + 回填 (信标14+天线13=static, 对讲机2=single_beacon)
- device_position_current (3 索引) + device_positions_ts hypertable (90d retention)
- location_rules (部分唯一索引 WHERE is_active) + location_calibrations + floor_zones
- location_rules 默认种子 13 行 (global+coverage+kpi 单例 / scene5 / wall5 / beacon_default1)

子包 app/positioning/ 6 层:
- adapters: BaseAdapter + TalkieP1Adapter
- engine: observation/result 契约 + 3 Strategy + pipeline
- engine/rules: defaults + RulesCache + LocationEstimator (calibrated/zone/floor_scene/default)
- storage: current_repo(UPSERT) + ts_repo + rules_repo(全量PUT+CRUD) + calibration_repo + zone_repo
- 5 Model (DevicePositionCurrent/Ts + LocationRule/Calibration/FloorZone)

talkie_reports POST: 老路径保留 + 新增 pipeline.process (try/except 不阻塞).

spec: docs/superpowers/specs/2026-05-29-location-service-platform-spec-a-foundation.md

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>
EOF
)'"
```

---

## Sprint S2: API endpoints (位置 7 + 配置 7 + 校准/分区 2) (~3 天)

**目标:** 16 endpoint + RBAC。位置 endpoint JSON 跟前端 `services/positions/types.js` 对齐；配置中心走全量 GET/PUT + 单条 CRUD + restore-defaults，admin/service 才能写。

### Task S2-1: 新建 `app/routes/positions.py` Blueprint + 注册

**Files:** Create `app/routes/positions.py` + Modify `app/__init__.py`

- [ ] **Step 1: 写 blueprint 骨架**

```python
# app/routes/positions.py
"""位置中台 API (spec §8.1). 7 endpoint (含 S3 SSE stream)."""
from datetime import datetime, timezone
from flask import Blueprint, jsonify, request
from sqlalchemy import func

from app.utils.auth import login_required
from app.models import DevicePositionCurrent, DevicePositionTs, Device

bp = Blueprint('positions', __name__)
```

- [ ] **Step 2: 注册 blueprint (找 app/__init__ 其他 register_blueprint 处加)**

```python
from app.routes import positions
app.register_blueprint(positions.bp)
```

- [ ] **Step 3: scp + (reload) + 无 error**

```bash
scp d:/tmp/positions.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/routes/positions.py
scp d:/tmp/app__init__.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/__init__.py
ssh root@100.73.245.109 "docker restart netflex-app && sleep 4 && docker logs --tail 20 netflex-app 2>&1 | grep -i error | head -5"
```

Expected: 无 error

### Task S2-2: `GET /api/devices/<did>/position` + serializer

**Files:** Modify `app/routes/positions.py`

- [ ] **Step 1: 加 _serialize_position + endpoint**

```python
def _serialize_position(row):
    """device_position_current 行 → 前端 DevicePosition dict."""
    from app.models import Area, Floor
    d = {
        'device_id': row.device_id, 'mode': row.mode,
        'ts': row.ts.isoformat() if row.ts else None,
        'source': row.source, 'accuracy_m': row.accuracy_m, 'is_stale': row.is_stale,
    }
    if row.lng is not None and row.lat is not None:
        d['outdoor'] = {'lng': row.lng, 'lat': row.lat}
    if row.area_id and row.floor_id:
        area = Area.query.get(row.area_id)
        floor = Floor.query.get(row.floor_id)
        beacon = Device.query.get(row.nearest_beacon_id) if row.nearest_beacon_id else None
        d['indoor'] = {
            'area_id': row.area_id, 'area_name': area.name if area else None,
            'floor_id': row.floor_id, 'floor_label': getattr(floor, 'label', None) if floor else None,
            'x': row.indoor_x, 'y': row.indoor_y,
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

> S0-2 若确认 floor 列名不是 `label`，把 `getattr(floor, 'label', None)` 改成真实列名。

- [ ] **Step 2: scp + curl 验证 (用 S1 数据)**

```bash
scp d:/tmp/positions.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/routes/positions.py
ssh root@100.73.245.109 "docker exec netflex-app sh -c '
ADMIN_JWT=\$(python -c \"from flask_jwt_extended import create_access_token; from app import create_app; app=create_app();
import sys
with app.app_context(): sys.stdout.write(create_access_token(identity=1))\")
curl -s http://localhost:5001/api/devices/<S1 device_id>/position -H \"Authorization: Bearer \$ADMIN_JWT\"
'"
```

Expected: JSON 含 mode/ts/source

### Task S2-3: `GET /api/projects/<pid>/positions/snapshot`

**Files:** Modify `app/routes/positions.py`

- [ ] **Step 1: 加 endpoint + filter**

```python
@bp.route('/api/projects/<int:pid>/positions/snapshot', methods=['GET'])
@login_required
def project_snapshot(pid):
    if not _check_project_access(pid):
        return jsonify({'error': 'forbidden'}), 403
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

> `_check_project_access` 在 S2-8 定义；本 task 引用即可 (subagent 按顺序执行时 S2-8 在同文件后段，Python 函数运行时解析无前向问题)。

- [ ] **Step 2: scp + curl**

```bash
scp d:/tmp/positions.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/routes/positions.py
# 注: _check_project_access 未定义前此 endpoint 会 NameError; 本 task 先写好, S2-8 补齐后再整体验证.
```

Expected: 文件 scp 成功 (功能验证在 S2-8 后)

### Task S2-4: `GET /api/devices/<did>/trajectory` + stats/stops

**Files:** Modify `app/routes/positions.py`

- [ ] **Step 1: 加 endpoint + 辅助函数**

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
            .filter(DevicePositionTs.ts >= start, DevicePositionTs.ts <= end)
            .order_by(DevicePositionTs.ts.asc()).all())
    return jsonify(_build_trajectory_payload(did, start_str, end_str, rows))


def _build_trajectory_payload(did, start_str, end_str, rows):
    points = []
    for r in rows:
        p = {'ts': r.ts.isoformat(), 'mode': r.mode}
        if r.lng is not None:
            p['outdoor'] = {'lng': r.lng, 'lat': r.lat}
        if r.area_id and r.floor_id:
            p['indoor'] = {'area_id': r.area_id, 'floor_id': r.floor_id, 'x': r.indoor_x, 'y': r.indoor_y}
        points.append(p)
    return {'device_id': did, 'start': start_str, 'end': end_str, 'points': points,
            'stats': _compute_trajectory_stats(rows), 'stops': _compute_trajectory_stops(rows)}


def _compute_trajectory_stats(rows):
    import math
    if not rows:
        return {'total_distance_m': 0, 'total_duration_s': 0, 'floor_switches': 0,
                'area_dwell_top': [], 'avg_speed_mps': 0, 'max_speed_mps': 0}
    total_dist = 0.0
    floor_switches = 0
    area_dwell = {}
    for i in range(1, len(rows)):
        prev, curr = rows[i-1], rows[i]
        dt = (curr.ts - prev.ts).total_seconds()
        if prev.mode == curr.mode == 'indoor' and prev.indoor_x is not None and curr.indoor_x is not None:
            total_dist += math.hypot(curr.indoor_x - prev.indoor_x, curr.indoor_y - prev.indoor_y)
            if prev.floor_id != curr.floor_id:
                floor_switches += 1
        elif prev.mode == curr.mode == 'outdoor' and prev.lng is not None and curr.lng is not None:
            total_dist += _haversine(prev.lng, prev.lat, curr.lng, curr.lat)
        if prev.area_id:
            area_dwell[prev.area_id] = area_dwell.get(prev.area_id, 0) + dt
    duration_s = (rows[-1].ts - rows[0].ts).total_seconds() if len(rows) > 1 else 0
    avg_speed = total_dist / duration_s if duration_s > 0 else 0
    from app.models import Area
    top_dwell = []
    for aid, secs in sorted(area_dwell.items(), key=lambda x: -x[1])[:5]:
        area = Area.query.get(aid)
        top_dwell.append({'area_id': aid, 'area_name': area.name if area else None, 'duration_s': int(secs)})
    return {'total_distance_m': round(total_dist, 2), 'total_duration_s': int(duration_s),
            'floor_switches': floor_switches, 'area_dwell_top': top_dwell,
            'avg_speed_mps': round(avg_speed, 4), 'max_speed_mps': 0}


def _compute_trajectory_stops(rows):
    """停留点检测留 v1+ (简化返空)."""
    return []


def _haversine(lng1, lat1, lng2, lat2):
    import math
    R = 6371000.0
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlng/2)**2
    return 2 * R * math.asin(math.sqrt(a))
```

- [ ] **Step 2: scp**

```bash
scp d:/tmp/positions.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/routes/positions.py
```

Expected: scp 成功 (验证 S2-8 后)

### Task S2-5: `GET /api/projects/<pid>/trajectories/batch`

**Files:** Modify `app/routes/positions.py`

- [ ] **Step 1: 加 endpoint (复用 _build_trajectory_payload)**

```python
@bp.route('/api/projects/<int:pid>/trajectories/batch', methods=['GET'])
@login_required
def project_trajectories_batch(pid):
    if not _check_project_access(pid):
        return jsonify({'error': 'forbidden'}), 403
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
            .filter(DevicePositionTs.ts >= start, DevicePositionTs.ts <= end)
            .order_by(DevicePositionTs.device_id, DevicePositionTs.ts.asc()).all())
    by_device = {}
    for r in rows:
        by_device.setdefault(r.device_id, []).append(r)
    result = [_build_trajectory_payload(did, start_str, end_str, by_device.get(did, [])) for did in device_ids]
    return jsonify({'trajectories': result})
```

- [ ] **Step 2: scp**

```bash
scp d:/tmp/positions.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/routes/positions.py
```

### Task S2-6: `GET /api/projects/<pid>/positions/stats`

**Files:** Modify `app/routes/positions.py`

- [ ] **Step 1: 加 endpoint**

```python
@bp.route('/api/projects/<int:pid>/positions/stats', methods=['GET'])
@login_required
def project_stats(pid):
    if not _check_project_access(pid):
        return jsonify({'error': 'forbidden'}), 403
    from app.models import Floor
    base_q = DevicePositionCurrent.query.filter_by(project_id=pid)
    total = base_q.count()
    by_mode = {row[0]: row[1] for row in
               base_q.with_entities(DevicePositionCurrent.mode, func.count()).group_by(DevicePositionCurrent.mode).all()}
    by_floor_rows = (base_q.with_entities(DevicePositionCurrent.floor_id, func.count())
                     .filter(DevicePositionCurrent.floor_id.isnot(None))
                     .group_by(DevicePositionCurrent.floor_id).all())
    floor_map = {f.id: f for f in Floor.query.filter(Floor.id.in_([r[0] for r in by_floor_rows])).all()} if by_floor_rows else {}
    by_floor = [{'floor_id': r[0], 'floor_label': getattr(floor_map.get(r[0]), 'label', None), 'count': r[1]} for r in by_floor_rows]
    by_cap = {(r[0] or 'null'): r[1] for r in
              base_q.join(Device, Device.id == DevicePositionCurrent.device_id)
              .with_entities(Device.positioning_capability, func.count())
              .group_by(Device.positioning_capability).all()}
    return jsonify({'project_id': pid, 'device_count_in_scope': total,
                    'device_by_floor': by_floor, 'device_by_mode': by_mode, 'device_by_capability': by_cap})
```

- [ ] **Step 2: scp**

```bash
scp d:/tmp/positions.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/routes/positions.py
```

### Task S2-7: `GET /api/projects/<pid>/areas/<aid>/positions/stats` (D6)

**Files:** Modify `app/routes/positions.py`

- [ ] **Step 1: 加 endpoint**

```python
@bp.route('/api/projects/<int:pid>/areas/<int:aid>/positions/stats', methods=['GET'])
@login_required
def area_stats(pid, aid):
    if not _check_project_access(pid):
        return jsonify({'error': 'forbidden'}), 403
    from app.models import Area, Floor
    area = Area.query.get(aid)
    if area is None or area.project_id != pid:
        return jsonify({'error': 'area not found in project'}), 404
    base_q = DevicePositionCurrent.query.filter_by(project_id=pid, area_id=aid)
    total = base_q.count()
    by_mode = {row[0]: row[1] for row in
               base_q.with_entities(DevicePositionCurrent.mode, func.count()).group_by(DevicePositionCurrent.mode).all()}
    by_floor_rows = (base_q.with_entities(DevicePositionCurrent.floor_id, func.count())
                     .filter(DevicePositionCurrent.floor_id.isnot(None))
                     .group_by(DevicePositionCurrent.floor_id).all())
    floor_map = {f.id: f for f in Floor.query.filter(Floor.id.in_([r[0] for r in by_floor_rows])).all()} if by_floor_rows else {}
    by_floor = [{'floor_id': r[0], 'floor_label': getattr(floor_map.get(r[0]), 'label', None), 'count': r[1]} for r in by_floor_rows]
    return jsonify({'project_id': pid, 'area_id': aid, 'area_name': area.name,
                    'device_count_in_scope': total, 'device_by_floor': by_floor, 'device_by_mode': by_mode})
```

- [ ] **Step 2: scp**

```bash
scp d:/tmp/positions.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/routes/positions.py
```

### Task S2-8: RBAC `_check_project_access` + 全 endpoint 验证

**Files:** Modify `app/routes/positions.py`

- [ ] **Step 1: 看现有项目权限套路**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && grep -rnE 'accessible_project_ids|apply_project_scope|def .*project.*access' app/utils app/services app/routes/device_facade.py 2>/dev/null | head"
```

记录真实的项目权限工具 (本 plan 用 `user.role` + `accessible_project_ids()`，按真实 API 调整)。

- [ ] **Step 2: 在 positions.py 顶部加 _check_project_access**

```python
def _check_project_access(pid):
    """RBAC: admin/service 全权; 其他角色查 accessible_project_ids."""
    from flask_jwt_extended import get_jwt_identity
    from app.models import User
    user = User.query.get(get_jwt_identity())
    if user is None:
        return False
    if user.role in ('admin', 'service'):
        return True
    if hasattr(user, 'accessible_project_ids'):
        return pid in user.accessible_project_ids()
    return False
```

- [ ] **Step 3: scp + restart + curl 验证全部 6 个 read endpoint**

```bash
scp d:/tmp/positions.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/routes/positions.py
ssh root@100.73.245.109 "docker restart netflex-app && sleep 4 && docker exec netflex-app sh -c '
ADMIN_JWT=\$(python -c \"from flask_jwt_extended import create_access_token; from app import create_app; app=create_app();
import sys
with app.app_context(): sys.stdout.write(create_access_token(identity=1))\")
echo \"-- position:\"; curl -s http://localhost:5001/api/devices/<S1 device_id>/position -H \"Authorization: Bearer \$ADMIN_JWT\" | head -c 200
echo; echo \"-- snapshot:\"; curl -s \"http://localhost:5001/api/projects/<pid>/positions/snapshot\" -H \"Authorization: Bearer \$ADMIN_JWT\" | head -c 200
echo; echo \"-- stats:\"; curl -s \"http://localhost:5001/api/projects/<pid>/positions/stats\" -H \"Authorization: Bearer \$ADMIN_JWT\" | head -c 200
'"
```

Expected: 3 个 endpoint 都返合法 JSON (snapshot 含 items/total, stats 含 device_by_mode)

### Task S2-9: 配置中心 Blueprint + GET `/api/location-rules`

**Files:** Create `app/routes/location_rules.py` + Modify `app/__init__.py`

- [ ] **Step 1: 写 blueprint + GET (全量 / 按 scope)**

```python
# app/routes/location_rules.py
"""定位配置中心 API (spec §8.2 + §8.3). 7 config + 2 read-only. admin/service 写, 其他只读."""
from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity

from app.utils.auth import login_required
from app.positioning.storage import rules_repo, calibration_repo, zone_repo

bp = Blueprint('location_rules', __name__)
_WRITE_ROLES = ('admin', 'service')


def _can_write():
    from app.models import User
    u = User.query.get(get_jwt_identity())
    return u is not None and getattr(u, 'role', None) in _WRITE_ROLES


@bp.route('/api/location-rules', methods=['GET'])
@login_required
def get_location_rules():
    scope = request.args.get('scope')
    if scope:
        return jsonify(rules_repo.get_by_scope(scope))
    return jsonify(rules_repo.get_all())
```

- [ ] **Step 2: 注册 blueprint in app/__init__**

```python
from app.routes import location_rules
app.register_blueprint(location_rules.bp)
```

- [ ] **Step 3: scp + restart + curl 验证 GET**

```bash
scp d:/tmp/location_rules.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/routes/location_rules.py
scp d:/tmp/app__init__.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/__init__.py
ssh root@100.73.245.109 "docker restart netflex-app && sleep 4 && docker exec netflex-app sh -c '
ADMIN_JWT=\$(python -c \"from flask_jwt_extended import create_access_token; from app import create_app; app=create_app();
import sys
with app.app_context(): sys.stdout.write(create_access_token(identity=1))\")
echo \"-- all:\"; curl -s http://localhost:5001/api/location-rules -H \"Authorization: Bearer \$ADMIN_JWT\" | head -c 300
echo; echo \"-- scene:\"; curl -s \"http://localhost:5001/api/location-rules?scope=scene\" -H \"Authorization: Bearer \$ADMIN_JWT\" | head -c 300
'"
```

Expected: 全量返 7 键 dict (global/scenes/walls/...)；scope=scene 返 5 条 list

### Task S2-10: 配置中心写 endpoint (PUT/POST/PUT id/DELETE/restore)

**Files:** Modify `app/routes/location_rules.py`

- [ ] **Step 1: 加 5 个写 endpoint**

```python
@bp.route('/api/location-rules', methods=['PUT'])
@login_required
def put_location_rules():
    if not _can_write():
        return jsonify({'error': 'forbidden'}), 403
    payload = request.get_json(silent=True) or {}
    try:
        rules_repo.put_all(payload, get_jwt_identity())
    except Exception as e:
        return jsonify({'error': str(e)}), 400
    return jsonify(rules_repo.get_all())


@bp.route('/api/location-rules/<scope>', methods=['POST'])
@login_required
def create_location_rule(scope):
    if not _can_write():
        return jsonify({'error': 'forbidden'}), 403
    item = request.get_json(silent=True) or {}
    try:
        rid = rules_repo.create_one(scope, item, get_jwt_identity())
    except Exception as e:
        return jsonify({'error': str(e)}), 400
    return jsonify({'id': rid}), 201


@bp.route('/api/location-rules/<int:rid>', methods=['PUT'])
@login_required
def update_location_rule(rid):
    if not _can_write():
        return jsonify({'error': 'forbidden'}), 403
    item = request.get_json(silent=True) or {}
    if not rules_repo.update_one(rid, item, get_jwt_identity()):
        return jsonify({'error': 'not found'}), 404
    return jsonify({'id': rid})


@bp.route('/api/location-rules/<int:rid>', methods=['DELETE'])
@login_required
def delete_location_rule(rid):
    if not _can_write():
        return jsonify({'error': 'forbidden'}), 403
    try:
        ok = rules_repo.delete_one(rid)
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    if not ok:
        return jsonify({'error': 'not found'}), 404
    return jsonify({'deleted': rid})


@bp.route('/api/location-rules/restore-defaults', methods=['POST'])
@login_required
def restore_location_rule_defaults():
    if not _can_write():
        return jsonify({'error': 'forbidden'}), 403
    scope = (request.get_json(silent=True) or {}).get('scope', 'all')
    rules_repo.restore_defaults(scope, get_jwt_identity())
    return jsonify(rules_repo.get_all())
```

> **路由顺序注意**: `POST /api/location-rules/<scope>` (string) vs `PUT/DELETE /api/location-rules/<int:rid>` — Flask 按 method 区分，POST 只匹配 string converter、PUT/DELETE 匹配 int converter，不冲突 (但 `POST /api/location-rules/restore-defaults` 必须能匹配，`<scope>` 是 string 会吞掉 `restore-defaults`)。**因此 restore-defaults 路由必须在 `create_location_rule` 之前注册**，或确认 Flask 优先匹配静态规则。Flask URL map 默认静态规则 (`/restore-defaults`) 优先级高于动态 (`/<scope>`)，所以顺序无关、`restore-defaults` 不会被 `<scope>` 吞。已验证规则: Werkzeug 静态 > 动态。

- [ ] **Step 2: scp + restart + curl 验证 (PUT round-trip + restore + RBAC)**

```bash
scp d:/tmp/location_rules.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/routes/location_rules.py
ssh root@100.73.245.109 "docker restart netflex-app && sleep 4 && docker exec netflex-app sh -c '
ADMIN_JWT=\$(python -c \"from flask_jwt_extended import create_access_token; from app import create_app; app=create_app();
import sys
with app.app_context(): sys.stdout.write(create_access_token(identity=1))\")
echo \"-- restore all:\"; curl -s -X POST http://localhost:5001/api/location-rules/restore-defaults -H \"Authorization: Bearer \$ADMIN_JWT\" -H \"Content-Type: application/json\" -d \"{\\\"scope\\\":\\\"all\\\"}\" | head -c 120
echo; echo \"-- create scene:\"; curl -s -X POST http://localhost:5001/api/location-rules/scene -H \"Authorization: Bearer \$ADMIN_JWT\" -H \"Content-Type: application/json\" -d \"{\\\"key\\\":\\\"tmp_test\\\",\\\"name\\\":\\\"临时\\\",\\\"parameters\\\":{\\\"name\\\":\\\"临时\\\",\\\"n\\\":2.8,\\\"description\\\":\\\"t\\\"}}\"
'"
```

Expected: restore 返 7 键 dict；create 返 `{"id": N}`

- [ ] **Step 3: 清理测试条 + 验种子完好**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"DELETE FROM location_rules WHERE key='tmp_test'; SELECT scope, count(*) FROM location_rules WHERE is_active GROUP BY scope ORDER BY scope;\""
```

Expected: 回到 beacon_default 1 / coverage 1 / global 1 / kpi 1 / scene 5 / wall 5

### Task S2-11: 校准 + 分区 read-only endpoint

**Files:** Modify `app/routes/location_rules.py`

- [ ] **Step 1: 加 2 个 GET**

```python
@bp.route('/api/calibrations', methods=['GET'])
@login_required
def get_calibrations():
    floor_id = request.args.get('floor_id', type=int)
    if floor_id is None:
        return jsonify({'error': 'floor_id required'}), 400
    return jsonify({'items': calibration_repo.list_by_floor(floor_id)})


@bp.route('/api/floor-zones', methods=['GET'])
@login_required
def get_floor_zones():
    floor_id = request.args.get('floor_id', type=int)
    if floor_id is None:
        return jsonify({'error': 'floor_id required'}), 400
    return jsonify({'items': zone_repo.list_by_floor(floor_id)})
```

- [ ] **Step 2: scp + restart + curl (空表返 items:[])**

```bash
scp d:/tmp/location_rules.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/routes/location_rules.py
ssh root@100.73.245.109 "docker restart netflex-app && sleep 4 && docker exec netflex-app sh -c '
ADMIN_JWT=\$(python -c \"from flask_jwt_extended import create_access_token; from app import create_app; app=create_app();
import sys
with app.app_context(): sys.stdout.write(create_access_token(identity=1))\")
curl -s \"http://localhost:5001/api/calibrations?floor_id=1\" -H \"Authorization: Bearer \$ADMIN_JWT\"
echo; curl -s \"http://localhost:5001/api/floor-zones?floor_id=1\" -H \"Authorization: Bearer \$ADMIN_JWT\"
'"
```

Expected: 两个都返 `{"items":[]}`

### Task S2-12: Sprint S2 deploy + commit

- [ ] **Step 1: make deploy + make smoke**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && make deploy 2>&1 | tail -15 && make dev"
```

Expected: smoke SHA1 一致 + beacons 200；随后切回 dev

- [ ] **Step 2: commit (用户显式指令后)**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && git add -A && git commit -m '$(cat <<'EOF'
feat(positioning): 位置中台 Spec A Sprint S2 — 16 endpoint (位置7+配置7+读2) (LOC-A-S2)

位置 (7): device position / snapshot(filter) / trajectory(stats+stops) / batch / project stats / area stats(D6) / [stream 留 S3]
配置中心 (7): GET 全量+scope / PUT 全量 / POST scope / PUT id / DELETE id / restore-defaults
校准+分区 (2 read-only): GET /api/calibrations / /api/floor-zones

RBAC: 位置 endpoint _check_project_access; 配置写 endpoint 仅 admin/service.
位置 JSON 跟 frontend services/positions/types.js 对齐.

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>
EOF
)'"
```

---

## Sprint S3: Broadcaster + SSE (~2 天)

**目标:** position_broadcaster 1Hz daemon + position_update/position_lost SSE + event_registry 双侧注册。curl SSE 端点持续收到事件。

### Task S3-1: event_registry (后端) + KNOWN_EVENTS (前端) 双侧注册

**Files:** Modify `app/services/event_registry.py` + `frontend/src/composables/useRealtimeStream.js`

- [ ] **Step 1: 改后端 registry (按 S0-4 看到的真实结构追加)**

```bash
scp root@100.73.245.109:/root/Netflex_claude/Netflex/app/services/event_registry.py d:/tmp/event_registry.py
```

用 Edit tool 在 EVENT_REGISTRY dict 加 (字段名按现有 alarm 条目格式)：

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

- [ ] **Step 2: 改前端 KNOWN_EVENTS (S0-4 看到的行号)**

```bash
scp root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/composables/useRealtimeStream.js d:/tmp/useRealtimeStream.js
```

用 Edit tool 把 KNOWN_EVENTS Set 加上两个事件名：

```javascript
const KNOWN_EVENTS = new Set(['alarm.new', 'alarm.transition', 'position_update', 'position_lost'])
```

- [ ] **Step 3: scp + restart + 验证 publish 不被拦**

```bash
scp d:/tmp/event_registry.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/services/event_registry.py
scp d:/tmp/useRealtimeStream.js root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/composables/useRealtimeStream.js
ssh root@100.73.245.109 "docker restart netflex-app && sleep 4 && docker exec netflex-app python -c '
from app import create_app
from app.services.sse_hub import hub
from datetime import datetime, timezone
app = create_app()
with app.app_context():
    print(\"delivered:\", hub.publish(1, \"position_update\", {\"ts\": datetime.now(timezone.utc).isoformat(), \"items\": []}))
'"
```

Expected: `delivered: 0` (无订阅者但不抛 "event not registered")

### Task S3-2: position_broadcaster 1Hz daemon

**Files:** Create `app/positioning/broadcaster/position_broadcaster.py` + Modify `app/__init__.py`

- [ ] **Step 1: 写 broadcaster (仿 telemetry_broadcaster app_context；hub 签名按 S0-5)**

```python
# app/positioning/broadcaster/position_broadcaster.py
"""1Hz Position SSE Broadcaster. 仿 telemetry_broadcaster: daemon + app_context.
1Hz tick: 拉 device_position_current → diff → publish; stale (>30s) 推 position_lost."""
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
        self._last_frame_by_device = {}
        self._lost_pushed = set()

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
            if self._last_frame_by_device.get(key) != current_frame:
                per_project_updates.setdefault(pid, []).append(current_frame)
                self._last_frame_by_device[key] = current_frame
            if row.last_update_at < stale_cutoff and key not in self._lost_pushed:
                per_project_losts.setdefault(pid, []).append({'device_id': row.device_id, 'last_known': current_frame})
                self._lost_pushed.add(key)
            elif row.last_update_at >= stale_cutoff and key in self._lost_pushed:
                self._lost_pushed.discard(key)
        for pid, items in per_project_updates.items():
            hub.publish(pid, 'position_update', {'ts': now.isoformat(), 'items': items})
        for pid, losts in per_project_losts.items():
            for lost in losts:
                hub.publish(pid, 'position_lost', {'ts': now.isoformat(), **lost})

    @staticmethod
    def _row_to_dict(row):
        d = {'device_id': row.device_id, 'mode': row.mode,
             'ts': row.ts.isoformat() if row.ts else None,
             'source': row.source, 'accuracy_m': row.accuracy_m, 'is_stale': row.is_stale}
        if row.lng is not None and row.lat is not None:
            d['outdoor'] = {'lng': row.lng, 'lat': row.lat}
        if row.area_id and row.floor_id:
            d['indoor'] = {'area_id': row.area_id, 'floor_id': row.floor_id,
                           'x': row.indoor_x, 'y': row.indoor_y,
                           'nearest_beacon_id': row.nearest_beacon_id, 'distance_to_beacon_m': 0.0}
        return d


_singleton = _PositionBroadcaster()


def get_position_broadcaster():
    return _singleton
```

- [ ] **Step 2: 在 app/__init__ 启动 (找 telemetry broadcaster ensure_started 旁边加)**

```python
from app.positioning.broadcaster.position_broadcaster import get_position_broadcaster
get_position_broadcaster().ensure_started(app)
```

- [ ] **Step 3: scp + restart + 验证 daemon thread 活着**

```bash
scp d:/tmp/position_broadcaster.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/broadcaster/position_broadcaster.py
scp d:/tmp/app__init__.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/__init__.py
ssh root@100.73.245.109 "docker restart netflex-app && sleep 6 && docker exec netflex-app python -c '
import threading
print([t.name for t in threading.enumerate() if \"position\" in t.name])
'"
```

Expected: 输出含 `position-broadcaster`

### Task S3-3: SSE 路由 `/api/projects/<pid>/positions/stream`

**Files:** Modify `app/routes/positions.py`

- [ ] **Step 1: 加 SSE endpoint (手动 decode_token，套 telemetry_stream)**

```python
# 加在 app/routes/positions.py 末尾
import json
import queue
from flask import Response, stream_with_context
from flask_jwt_extended import decode_token
from app.services.sse_hub import hub


@bp.route('/api/projects/<int:pid>/positions/stream', methods=['GET'])
def stream_positions(pid):
    """SSE: 1Hz position_update/position_lost. JWT 走 query (EventSource 无 header)."""
    token = request.args.get('token', '').strip()
    if not token:
        return jsonify({'error': 'token required (query param)'}), 401
    try:
        decode_token(token)
    except Exception:
        return jsonify({'error': 'invalid token'}), 401
    return Response(stream_with_context(_sse_generator(pid)),
                    mimetype='text/event-stream',
                    headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})


def _sse_generator(pid):
    q = hub.subscribe(pid)
    try:
        yield 'event: hello\ndata: {}\n\n'
        while True:
            try:
                msg = q.get(timeout=15.0)
                payload = json.loads(msg) if isinstance(msg, str) else msg
                evt_type = payload.get('type', 'message')
                yield f"event: {evt_type}\ndata: {json.dumps(payload.get('data', {}))}\n\n"
            except queue.Empty:
                yield ': keepalive\n\n'
    finally:
        hub.unsubscribe(pid, q)
```

> SSE 消息格式按 S0-5 看到的 sse_hub.publish 实际封装调整 (上面假设 publish 入队 `{type, data, ts}` JSON；若 hub 直接入队 dict 则去掉 json.loads)。

- [ ] **Step 2: scp + curl SSE (8s timeout)**

```bash
scp d:/tmp/positions.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/routes/positions.py
ssh root@100.73.245.109 "docker exec netflex-app sh -c '
ADMIN_JWT=\$(python -c \"from flask_jwt_extended import create_access_token; from app import create_app; app=create_app();
import sys
with app.app_context(): sys.stdout.write(create_access_token(identity=1))\")
timeout 8 curl -s \"http://localhost:5001/api/projects/<pid>/positions/stream?token=\$ADMIN_JWT\" -H \"Accept: text/event-stream\" 2>&1 | head -20
'"
```

Expected: 至少 `event: hello`；有数据时含 `event: position_update`

### Task S3-4: broadcaster diff + stale 手动验证

**Files:** N/A

- [ ] **Step 1: SQL 改 1 行 → SSE 应推 position_update**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"
  UPDATE device_position_current SET indoor_x = COALESCE(indoor_x,0)+1, last_update_at=now()
  WHERE device_id=(SELECT device_id FROM device_position_current LIMIT 1);\""
```

立刻起 SSE curl (同 S3-3)，8s 内应见 `position_update` 含该 device。

- [ ] **Step 2: stale 验证**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"
  UPDATE device_position_current SET last_update_at=now()-interval '40 seconds'
  WHERE device_id=(SELECT device_id FROM device_position_current LIMIT 1);\""
```

起 SSE curl，2s 内应见 `position_lost`。

### Task S3-5: Sprint S3 deploy + commit

- [ ] **Step 1: make deploy + smoke + 回 dev**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && make deploy 2>&1 | tail -15 && make dev"
```

- [ ] **Step 2: commit (用户显式指令后)**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && git add -A && git commit -m '$(cat <<'EOF'
feat(positioning): 位置中台 Spec A Sprint S3 — 1Hz broadcaster + SSE (LOC-A-S3)

- position_broadcaster daemon (仿 telemetry_broadcaster app_context push)
- 1Hz tick: device_position_current diff → publish; stale>30s 推 position_lost
- SSE GET /api/projects/<pid>/positions/stream (decode_token via query)
- event_registry 双侧: 后端 EVENT_REGISTRY + 前端 KNOWN_EVENTS Set

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>
EOF
)'"
```

---

## Sprint S4: Mock service (~1 天)

**目标:** docker compose profile=mock 独立 service 模拟 PNR2000 真协议。`make mock-up` 后前端能看到点动。

### Task S4-1: 预置 Mock 数据 (DB seed)

**Files:** Create `scripts/mock_position/seed_mock_data.sql`

- [ ] **Step 1: 写 seed SQL (幂等)**

```sql
-- scripts/mock_position/seed_mock_data.sql
INSERT INTO projects (id, name, created_at) VALUES (999, 'MOCK_PROJECT', now())
ON CONFLICT (id) DO NOTHING;
INSERT INTO areas (id, project_id, name, created_at) VALUES (999, 999, 'MOCK_AREA_1', now())
ON CONFLICT (id) DO NOTHING;
INSERT INTO floors (id, area_id, label, level, created_at) VALUES (999, 999, 'MOCK_F1', 1, now())
ON CONFLICT (id) DO NOTHING;
INSERT INTO devices (device_code, name, device_type, project_id, area_id, floor_id,
                     indoor_pos_x, indoor_pos_y, positioning_capability, created_at)
VALUES
  ('MOCK_BEACON_01', 'Mock 信标 1', '信标', 999, 999, 999, 5.0,  5.0,  'static', now()),
  ('MOCK_BEACON_02', 'Mock 信标 2', '信标', 999, 999, 999, 15.0, 5.0,  'static', now()),
  ('MOCK_BEACON_03', 'Mock 信标 3', '信标', 999, 999, 999, 15.0, 15.0, 'static', now())
ON CONFLICT (device_code) DO UPDATE SET
  indoor_pos_x=EXCLUDED.indoor_pos_x, indoor_pos_y=EXCLUDED.indoor_pos_y,
  positioning_capability=EXCLUDED.positioning_capability;
INSERT INTO devices (device_code, name, device_type, project_id, positioning_capability, created_at)
VALUES
  ('MOCK_PNR2000_001', 'Mock 对讲机 A', '对讲机', 999, 'single_beacon', now()),
  ('MOCK_PNR2000_002', 'Mock 对讲机 B', '对讲机', 999, 'single_beacon', now())
ON CONFLICT (device_code) DO UPDATE SET positioning_capability=EXCLUDED.positioning_capability;
```

> 若 projects/areas/floors 表有 NOT NULL 列未给值导致 INSERT 失败，S4-1 执行时按报错补列 (S0 已确认 floors.label/level、areas.name/project_id 存在)。

- [ ] **Step 2: scp + 执行 + 验证**

```bash
ssh root@100.73.245.109 "mkdir -p /root/Netflex_claude/Netflex/scripts/mock_position/config"
scp d:/tmp/seed_mock_data.sql root@100.73.245.109:/root/Netflex_claude/Netflex/scripts/mock_position/seed_mock_data.sql
ssh root@100.73.245.109 "docker exec -i netflex-db psql -U netflex -d netflex < /root/Netflex_claude/Netflex/scripts/mock_position/seed_mock_data.sql && docker exec netflex-db psql -U netflex -d netflex -c \"SELECT device_code, device_type FROM devices WHERE device_code LIKE 'MOCK_%' ORDER BY device_code;\""
```

Expected: 5 行 (3 信标 + 2 对讲机)

### Task S4-2: Mock publisher 脚本 + Dockerfile + config

**Files:** Create `scripts/mock_position/publisher.py` + `Dockerfile` + `config/mock_devices.json`

- [ ] **Step 1: 写 publisher.py**

```python
# scripts/mock_position/publisher.py
"""Mock 定位 publisher — 模拟 PNR2000 走 talkie_reports POST 协议."""
import json
import os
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
            traj = dev['trajectory']
            step = traj[st['step_index']]
            payload = {'device_code': code, 'battery': int(st['battery']), 'reported_at': now.isoformat(),
                       'raw': {'blueTooth': step['beacon_code'], 'paramType': '02',
                               'createTime': now.strftime('%Y-%m-%d %H:%M:%S'),
                               'channelMachineCode': 'MOCK_CHANNEL_MACHINE'}}
            try:
                r = requests.post(INGEST_URL, json=payload, headers={'Authorization': f'Bearer {INGEST_TOKEN}'}, timeout=5)
                if r.status_code >= 400:
                    print(f'[mock] {code} POST {r.status_code}: {r.text[:100]}', flush=True)
            except Exception as e:
                print(f'[mock] {code} POST error: {e}', flush=True)
            st['time_in_step'] += INTERVAL_S
            if st['time_in_step'] >= step['duration_s']:
                st['time_in_step'] = 0.0
                st['step_index'] = (st['step_index'] + 1) % len(traj) if dev.get('loop') else min(st['step_index'] + 1, len(traj) - 1)
            st['battery'] = max(0, st['battery'] - dev.get('battery_drain_per_min', 0.0) * INTERVAL_S / 60.0)
        time.sleep(INTERVAL_S)


if __name__ == '__main__':
    main()
```

- [ ] **Step 2: 写 Dockerfile + mock_devices.json**

```dockerfile
# scripts/mock_position/Dockerfile
FROM python:3.11-alpine
WORKDIR /app
RUN pip install --no-cache-dir requests
COPY publisher.py /app/publisher.py
CMD ["python", "-u", "publisher.py"]
```

```json
{
  "devices": [
    {"device_code": "MOCK_PNR2000_001",
     "trajectory": [{"beacon_code": "MOCK_BEACON_01", "duration_s": 30},
                    {"beacon_code": "MOCK_BEACON_02", "duration_s": 30},
                    {"beacon_code": "MOCK_BEACON_03", "duration_s": 30}],
     "loop": true, "battery_start": 100, "battery_drain_per_min": 0.5},
    {"device_code": "MOCK_PNR2000_002",
     "trajectory": [{"beacon_code": "MOCK_BEACON_02", "duration_s": 45},
                    {"beacon_code": "MOCK_BEACON_03", "duration_s": 45}],
     "loop": true, "battery_start": 80, "battery_drain_per_min": 0.3}
  ]
}
```

- [ ] **Step 3: scp 全部**

```bash
scp d:/tmp/publisher.py root@100.73.245.109:/root/Netflex_claude/Netflex/scripts/mock_position/publisher.py
scp d:/tmp/Dockerfile root@100.73.245.109:/root/Netflex_claude/Netflex/scripts/mock_position/Dockerfile
scp d:/tmp/mock_devices.json root@100.73.245.109:/root/Netflex_claude/Netflex/scripts/mock_position/config/mock_devices.json
```

### Task S4-3: docker-compose service + Makefile

**Files:** Modify `docker-compose.bundle.yml` + `Makefile`

- [ ] **Step 1: 加 service (profile=mock)**

```bash
scp root@100.73.245.109:/root/Netflex_claude/Netflex/docker-compose.bundle.yml d:/tmp/docker-compose.bundle.yml
```

用 Edit tool 在 services 段追加 (注意 networks 名按文件里 app 服务实际用的)：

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
    restart: unless-stopped
```

> app 服务没显式 networks (用 compose 默认网络)，mock service 也不写 networks，同网即可互通 `http://app:5001`。

- [ ] **Step 2: 加 Makefile mock-up/down/logs**

```bash
scp root@100.73.245.109:/root/Netflex_claude/Netflex/Makefile d:/tmp/Makefile
```

用 Edit tool 加 (并把 `mock-up mock-down mock-logs` 加进 `.PHONY`)：

```makefile
mock-up:
	@if [ -z "$$MOCK_INGEST_TOKEN" ]; then echo "ERROR: MOCK_INGEST_TOKEN env required"; exit 1; fi
	$(COMPOSE) --profile mock up -d --build mock-position-publisher

mock-down:
	$(COMPOSE) --profile mock rm -sf mock-position-publisher

mock-logs:
	docker logs -f mock-position-publisher
```

- [ ] **Step 3: scp**

```bash
scp d:/tmp/docker-compose.bundle.yml root@100.73.245.109:/root/Netflex_claude/Netflex/docker-compose.bundle.yml
scp d:/tmp/Makefile root@100.73.245.109:/root/Netflex_claude/Netflex/Makefile
```

### Task S4-4: 启动 mock + 端到端验证

**Files:** N/A

- [ ] **Step 1: 生成长效 JWT + make mock-up**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && MOCK_INGEST_TOKEN=\$(docker exec netflex-app python -c 'from flask_jwt_extended import create_access_token; from app import create_app; app=create_app();
import sys
with app.app_context(): sys.stdout.write(create_access_token(identity=1))') make mock-up && sleep 6 && docker logs --tail 10 mock-position-publisher"
```

Expected: `[mock] starting with 2 devices, interval=1.0s`，无连续 POST 4xx

- [ ] **Step 2: SQL 验证 MOCK 设备位置周期更新**

```bash
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"
  SELECT d.device_code, dpc.mode, dpc.indoor_x, dpc.indoor_y, dpc.source
  FROM device_position_current dpc JOIN devices d ON d.id=dpc.device_id
  WHERE d.device_code LIKE 'MOCK_PNR2000_%' ORDER BY dpc.last_update_at DESC;\""
```

Expected: 2 行，mode=indoor，indoor_x/y 在 (5,5)/(15,5)/(15,15) 间循环，source=engine_v1_nearest_beacon

- [ ] **Step 3: SSE 验证 project 999**

```bash
ssh root@100.73.245.109 "docker exec netflex-app sh -c '
ADMIN_JWT=\$(python -c \"from flask_jwt_extended import create_access_token; from app import create_app; app=create_app();
import sys
with app.app_context(): sys.stdout.write(create_access_token(identity=1))\")
timeout 8 curl -s \"http://localhost:5001/api/projects/999/positions/stream?token=\$ADMIN_JWT\" 2>&1 | head -30
'"
```

Expected: 周期性 `event: position_update` 含 MOCK 设备

### Task S4-5: Mock README + Sprint S4 commit

**Files:** Create `scripts/mock_position/README.md`

- [ ] **Step 1: 写 README (启动/配置/验证)**

```markdown
# Mock Position Publisher
Spec A 开发期使用. 生产默认不启 (compose profile=mock).

## 启动
\`\`\`bash
export MOCK_INGEST_TOKEN=$(docker exec netflex-app python -c "from flask_jwt_extended import create_access_token; from app import create_app; app=create_app();
import sys
with app.app_context(): sys.stdout.write(create_access_token(identity=1))")
make mock-up     # 启动
make mock-logs   # 日志
make mock-down   # 停止
\`\`\`

## 配置
改 config/mock_devices.json 调设备数/轨迹/频率.

## 验证
curl SSE: GET /api/projects/999/positions/stream?token=<jwt>
```

- [ ] **Step 2: scp + commit (用户指令后)**

```bash
scp d:/tmp/mock_README.md root@100.73.245.109:/root/Netflex_claude/Netflex/scripts/mock_position/README.md
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && git add -A && git commit -m '$(cat <<'EOF'
feat(positioning): 位置中台 Spec A Sprint S4 — Mock publisher docker service (LOC-A-S4)

- scripts/mock_position/: publisher.py + Dockerfile + config/mock_devices.json + seed SQL + README
- docker-compose.bundle.yml profile=mock service (生产默认不启)
- Makefile mock-up/down/logs
- DB seed: MOCK_PROJECT 999 + 3 信标 + 2 对讲机 (MOCK_ 前缀防混真实数据)

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>
EOF
)'"
```

---

## Sprint S5: 联调收尾 (~1 天)

**目标:** 前端切真路径 + 性能基线 + observability + CONTRACT.md + LocationEstimator source 分布核查。

### Task S5-1: observability — FrameLog

**Files:** Create `app/positioning/observability.py` + Modify `app/positioning/engine/pipeline.py`

- [ ] **Step 1: 写 observability.py**

```python
# app/positioning/observability.py
"""定位中台可观测性 — FrameLog 跟踪每帧 adapter/strategy/latency."""
import logging
import time
import uuid

logger = logging.getLogger(__name__)


class FrameLog:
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
                    self.frame_id, self.adapter, self.device_id, position.source, position.mode, latency_ms)
```

- [ ] **Step 2: 改 pipeline.process 包 FrameLog**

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

- [ ] **Step 3: scp + 验证 log (mock 跑着时)**

```bash
scp d:/tmp/observability.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/observability.py
scp d:/tmp/pipeline.py root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/engine/pipeline.py
ssh root@100.73.245.109 "docker restart netflex-app && sleep 8 && docker logs --tail 50 netflex-app 2>&1 | grep 'positioning frame' | head -5"
```

Expected: `positioning frame: id=... adapter=talkie_p1 ... strategy=engine_v1_nearest_beacon mode=indoor latency_ms=...`

### Task S5-2: LocationEstimator source 分布 + 性能基线

**Files:** N/A

- [ ] **Step 1: 验证 LocationEstimator 空表期全 default (R12 预期)**

```bash
ssh root@100.73.245.109 "docker exec netflex-app python -c '
from app import create_app
from app.positioning.engine.rules.rules_cache import get_rules_cache
from app.positioning.engine.rules.location_estimator import LocationEstimator
app = create_app()
with app.app_context():
    est = LocationEstimator(get_rules_cache())
    # 配一个 floor_mapping 后命中 floor_scene (验证三级降级活着)
    from app.positioning.storage import rules_repo
    rules_repo.put_all({\"floor_mappings\":[{\"key\":\"999\",\"name\":\"mockf\",\"parameters\":{\"scene_key\":\"office\",\"override_n\":None,\"notes\":\"\"}}]}, 1)
    r = est.get_n(5.0, 5.0, floor_id=999)
    print(\"floor 999 source:\", r.source, \"n:\", r.n_value)
    rules_repo.restore_defaults(\"all\", 1)   # 还原 (floor_mapping 不在 restore 范围, 手动删)
'"
ssh root@100.73.245.109 "docker exec netflex-db psql -U netflex -d netflex -c \"DELETE FROM location_rules WHERE scope='floor_mapping';\""
```

Expected: `floor 999 source: floor_scene n: 3.0` (office scene 的 n)，证明三级降级链路通

- [ ] **Step 2: snapshot endpoint 性能 (project 999)**

```bash
ssh root@100.73.245.109 "docker exec netflex-app sh -c '
ADMIN_JWT=\$(python -c \"from flask_jwt_extended import create_access_token; from app import create_app; app=create_app();
import sys
with app.app_context(): sys.stdout.write(create_access_token(identity=1))\")
for i in 1 2 3; do time curl -s \"http://localhost:5001/api/projects/999/positions/snapshot\" -H \"Authorization: Bearer \$ADMIN_JWT\" -o /dev/null; done
'"
```

Expected: 每次 < 100ms

- [ ] **Step 3: location-rules GET 性能 (走 cache)**

```bash
ssh root@100.73.245.109 "docker exec netflex-app sh -c '
ADMIN_JWT=\$(python -c \"from flask_jwt_extended import create_access_token; from app import create_app; app=create_app();
import sys
with app.app_context(): sys.stdout.write(create_access_token(identity=1))\")
for i in 1 2 3; do time curl -s http://localhost:5001/api/location-rules -H \"Authorization: Bearer \$ADMIN_JWT\" -o /dev/null; done
'"
```

Expected: < 50ms

### Task S5-3: 前端切真路径 + make deploy

**Files:** N/A (前端 env + 部署)

- [ ] **Step 1: 看前端位置数据 mock 开关 (S0 没看的话现在看)**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && grep -rn 'USE_POSITIONS_MOCK\\|positionsMock\\|VITE_USE_POSITIONS' frontend/src | head"
```

记录真实开关名 (下面假设 `VITE_USE_POSITIONS_MOCK`)。

- [ ] **Step 2: 关 mock + make deploy (烤前端+后端进 prod image)**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && export VITE_USE_POSITIONS_MOCK=0 && make build-fe && make deploy 2>&1 | tail -15"
```

> 前端 build-time env 要在 vite build 前设 (memory [[feedback_make_deploy_not_build_fe]])。若开关在运行时读则相应调整。

- [ ] **Step 3: 让用户截图反馈** (memory [[feedback_no_playwright_global_audit]])

访问 `https://100.73.245.109:5003` (memory [[feedback_deploy_verify_port]]) → 登录 admin → 进 location-map/realtime。mock 跑着应看到 MOCK_PNR2000_001/002 在地图动。**让用户截图确认**，不主动用 Playwright。

### Task S5-4: CONTRACT.md

**Files:** Create `app/positioning/CONTRACT.md`

- [ ] **Step 1: 写中台对外契约 (按 spec §11)**

内容: PositionObservation 输入契约 / DevicePosition 输出契约 / 加新 Adapter 步骤 (Spec B 用) / 加新 Strategy 步骤 (Spec C 用) / LocationRule scope 扩展规则 / RulesCache 失效约定 (PUT 后必 invalidate)。

```bash
scp d:/tmp/CONTRACT.md root@100.73.245.109:/root/Netflex_claude/Netflex/app/positioning/CONTRACT.md
```

### Task S5-5: 最终 deploy 验证 + Sprint S5 commit

- [ ] **Step 1: make deploy + make smoke (最终 prod 态)**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && make deploy 2>&1 | tail -15"
```

Expected: smoke 全绿 (container/host SHA1 一致 + beacons 200 + app create OK)

- [ ] **Step 2: commit (用户指令后)**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && git add -A && git commit -m '$(cat <<'EOF'
feat(positioning): 位置中台 Spec A Sprint S5 — 联调收尾 + Spec A 完结 (LOC-A-S5)

- observability: FrameLog (frame_id/adapter/strategy/latency)
- LocationEstimator 三级降级链路验证 (floor_mapping → floor_scene 命中)
- 性能基线: snapshot <100ms / location-rules GET <50ms (走 cache)
- 前端切 VITE_USE_POSITIONS_MOCK=0 真路径
- CONTRACT.md 中台对外契约

Spec A 完结: P1 PNR2000 真实可用 + 配置中心 7 类 + LocationEstimator 三级降级就绪.
衔接 Spec B (P2 终端接入) / Spec C (Part J 算法升级).

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>
EOF
)'"
```

---

## 验收总览 (Spec A 全部 Sprint 后, 对照 spec §15)

- [ ] **构建**: `make deploy` build pass + migration 无 SQL error
- [ ] **5 表**: `\d device_position_current/device_positions_ts/location_rules/location_calibrations/floor_zones` 都返结构
- [ ] **种子**: `SELECT scope,count(*) FROM location_rules GROUP BY scope` = global1/scene5/wall5/beacon_default1/coverage1/kpi1/floor_mapping0
- [ ] **回填**: 信标14+天线13=static / 对讲机2=single_beacon
- [ ] **PNR2000 端到端**: POST → device_position_current 新行 (S1-18 / S4-4)
- [ ] **配置 API**: GET/PUT/POST/DELETE/restore 全通；全量 PUT 后 GET 等价 (软删不撞唯一索引)
- [ ] **LocationEstimator**: 空表 source='default'；配 floor_mapping 命中 'floor_scene'
- [ ] **SSE**: curl 10s 内 ≥1 个 position_update
- [ ] **Mock**: make mock-up 后 device_position_current 有 MOCK_PNR2000 周期更新
- [ ] **中台原则**: meta.source_* 在 FrameLog 输出；DDP 跟定位中台互不为前置
- [ ] **性能**: snapshot <100ms / location-rules GET <50ms / broadcaster tick 无 error
- [ ] **部署一致性**: `make smoke` container/host SHA1 一致 (没踩 baked-image 坑)

---

## 后续 (本 plan 外)

- **Spec B** (终端接入对接): `/api/terminal/pnr2100/*` endpoint + TerminalP2Adapter + sn↔device_code 映射，跟 `D:\ETC_project\Netflex_http2tcp` 联调
- **Spec C** (Part J 算法升级): Hampel/WLS(trilateration_v2)/Kalman + LocationEstimator.get_n() 接入 + 配置变更触发重算 (Celery) + Redis pub-sub 跨 worker
- **Sprint 3+ (设备地图模块)**: LocationRules.vue 7 Tab 配置 UI + 校准录入 + Zone 编辑 + BeaconRecommendation
- 历史 talkie_reports 反推填 device_positions_ts (F7, 业务需要时)

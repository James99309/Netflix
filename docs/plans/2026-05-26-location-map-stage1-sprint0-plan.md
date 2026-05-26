# 定位地图阶段 1 — Sprint 0: 基础骨架 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把现有"定位地图" 一级菜单 (单页 `/location-map`) 扩成**父级菜单 + 2 个二级菜单** (实时定位 + 历史轨迹), 抽出公共 `LocationMapBase` 组件, 落地新的 RBAC 权限 + 前端 service 抽象层, 为 Sprint 1/2 实施铺好骨架.

**Architecture:**
- 后端只动一个文件 (`permissions_catalog.py`) 加 2 个 permission code + 角色映射, 重启 app 自动 seed
- 前端引入 service 层抽象 (`services/positions/`), Mock 实现先就位, HTTP 实现等阶段 2 后端
- 路由从平铺 `/location-map` → 父子 (`/location-map/realtime` + `/location-map/history`), 旧路径全兼容重定向
- 把现有 LocationMap.vue 818 行**机械拆分** (不改业务逻辑) 为 LocationMapBase (公共地图渲染) + 2 个二级 shell 视图

**Tech Stack:**
- 后端: Flask + SQLAlchemy (现有 RBAC bootstrap 模式)
- 前端: Vue 3.5 + vue-router 4 + Pinia + Vite (现有 stack)
- 部署: docker cp dist + curl md5 验证 (memory feedback_deploy_verify_port)

**Sprint context:**
- 本 Sprint = 阶段 1 实施 Sprint 0 (基础骨架). Sprint 1 (实时定位 14 组件) 和 Sprint 2 (历史轨迹 + 旧 Trajectory.vue 废弃) 在本 Sprint 落地后单独写 plan.
- 阶段 2 (后端引擎) + 阶段 3 (真实数据对接) 不在本 Sprint 范围.

**Spec 引用:** [docs/superpowers/specs/2026-05-26-location-map-stage1-presentation-spec.md](../specs/2026-05-26-location-map-stage1-presentation-spec.md)

**关键 Memory 约束:**
- `feedback_frontend_build_first` — 大块前端改动必须 build 再 commit
- `feedback_deploy_verify_port` — curl 验 `:5003` 端口, 不是 `:80`
- `feedback_no_playwright_global_audit` — 视觉验证全部让用户截图, 不主动 Playwright
- `feedback_no_auto_commit` — build + deploy 后停下等用户验证, 显式指令再 commit
- `feedback_silent_class_hotpatch` — docker cp 后立即 git status 确认回写
- `feedback_windows_tmp_edit_path` — Win `bash /tmp/x ≠ Edit tool /tmp/x`

---

## File Structure (Sprint 0 改动清单)

### 后端 (1 文件)
- **修改** `app/utils/permissions_catalog.py` — 在 `PERMISSION_CATALOG` 加 2 行 + 在 `BUILTIN_ROLES` 的 engineer/operator 加 2 个 code

### 前端 (新增)
- **新建目录** `frontend/src/services/positions/`
  - `types.js` — JSDoc 类型定义 (Position / Snapshot / SSE Event)
  - `mock.js` — 假数据生成 (snapshot + simulated SSE)
  - `http.js` — HTTP 实现 (调 `/api/devices/<id>/position` 等)
  - `index.js` — Factory + env toggle
- **新建目录** `frontend/src/views/location-map/`
  - `LocationMapLayout.vue` — 父级路由壳子 (`<router-view />` + 公共 header)
  - `RealtimePositioning.vue` — 二级 A shell (Sprint 1 占位 banner)
  - `HistoryTrajectory.vue` — 二级 B shell (Sprint 2 占位 banner)
  - `components/LocationMapBase.vue` — 抽取自现 LocationMap.vue 的地图基础逻辑

### 前端 (修改)
- **修改** `frontend/src/router/index.js`:
  - 删 `{ path: 'location-map', component: LocationMap.vue }` 单条
  - 加 `{ path: 'location-map', children: [...] }` 父子结构
  - 加 `/trajectory` → `/location-map/history` 重定向
  - `beforeEach` guard 加 `meta.requiresPermission` 检查
- **修改** `frontend/src/layouts/MainLayout.vue`:
  - 把单条 `{ path: '/location-map', label: '定位地图', icon: Map }` 改为带 `children` 数组

### 前端 (删除)
- **删除** `frontend/src/views/LocationMap.vue` (818 行, 内容已抽到 LocationMapBase + RealtimePositioning)
- **延迟删除** `frontend/src/views/Trajectory.vue` (353 行, Sprint 2 落地后再删, Sprint 0 仅加重定向但保留文件以防回滚)

---

## Task 1: 后端权限码迁移

**Files:**
- Modify: `app/utils/permissions_catalog.py` (在线 ~80, ~135, ~155)

- [ ] **Step 1.1: SSH 到服务器, 查看当前 catalog 现状, 确认上下文**

```bash
ssh root@192.168.2.69 'docker exec netflex-app grep -n "area:view\|floor:delete\|engineer.*permissions" /app/app/utils/permissions_catalog.py | head -10'
```

Expected output: 显示当前 `area:view`, `area:create`, `floor:delete` 等行号, 以及 `engineer` 角色定义起始行号 (用于后续 Edit 精准定位).

- [ ] **Step 1.2: 把容器内文件拉回本地 (确保改动同步)**

```bash
ssh root@192.168.2.69 'docker cp netflex-app:/app/app/utils/permissions_catalog.py /tmp/permissions_catalog.py && cat /tmp/permissions_catalog.py' > /tmp/permissions_catalog_remote.py
```

(本地 windows 实际落到 `D:\tmp\permissions_catalog_remote.py`, 但 ssh 子命令在远端执行不受 Win 路径影响)

- [ ] **Step 1.3: Edit 加 2 行到 `PERMISSION_CATALOG` (地图模块 section 末尾, `floor:delete` 行后)**

文件: `app/utils/permissions_catalog.py`

old_string:
```python
    ('floor:create',         'map',     '创建楼层',        None),
    ('floor:edit',           'map',     '编辑楼层',        '含图片/标尺'),
    ('floor:delete',         'map',     '删除楼层',        None),
```

new_string:
```python
    ('floor:create',         'map',     '创建楼层',        None),
    ('floor:edit',           'map',     '编辑楼层',        '含图片/标尺'),
    ('floor:delete',         'map',     '删除楼层',        None),
    ('location:view',        'map',     '查看定位地图',    '进入定位地图模块, 看实时定位, 进行目标跟踪'),
    ('location:history',     'map',     '查看历史轨迹',    '查询/回放他人的历史轨迹'),
```

- [ ] **Step 1.4: 给 engineer 角色加 2 个权限**

文件: `app/utils/permissions_catalog.py`

old_string:
```python
            'floor:create', 'floor:edit', 'floor:delete',
            'alarm:view', 'alarm_rule:view', 'alarm_rule:edit_template', 'alarm_rule:bind_system',
```

new_string:
```python
            'floor:create', 'floor:edit', 'floor:delete',
            'location:view', 'location:history',
            'alarm:view', 'alarm_rule:view', 'alarm_rule:edit_template', 'alarm_rule:bind_system',
```

- [ ] **Step 1.5: 给 operator 角色加 2 个权限**

文件: `app/utils/permissions_catalog.py`

old_string:
```python
            'area:view',
            'alarm:view', 'alarm:handle', 'alarm:export',
```

new_string:
```python
            'area:view',
            'location:view', 'location:history',
            'alarm:view', 'alarm:handle', 'alarm:export',
```

注意: viewer 角色自动获得所有 `:view` 后缀的权限 (见 BUILTIN_ROLES[3] 的 `permissions: [p[0] for p in PERMISSION_CATALOG if p[0].endswith(':view')]`), 所以 `location:view` 会被自动包含, 但 `location:history` 不会 — 符合 spec §6.2 决策.

- [ ] **Step 1.6: scp 改后文件到服务器 + 容器**

```bash
scp /tmp/permissions_catalog.py root@192.168.2.69:/tmp/permissions_catalog.py && \
ssh root@192.168.2.69 'docker cp /tmp/permissions_catalog.py netflex-app:/app/app/utils/permissions_catalog.py'
```

注意 Win 实际本地路径 `D:\tmp\permissions_catalog.py`, scp 命令应改为:

```bash
scp "D:/tmp/permissions_catalog.py" root@192.168.2.69:/tmp/permissions_catalog.py && \
ssh root@192.168.2.69 'docker cp /tmp/permissions_catalog.py netflex-app:/app/app/utils/permissions_catalog.py'
```

- [ ] **Step 1.7: 重启 netflex-app 容器触发 bootstrap_rbac**

```bash
ssh root@192.168.2.69 'docker restart netflex-app'
```

等 ~10s 让 app 启动完成.

- [ ] **Step 1.8: SQL 验证 2 个新权限码已 INSERT**

```bash
ssh root@192.168.2.69 'docker exec netflex-db psql -U netflex -d netflex -c "SELECT code, module, label FROM permissions WHERE code IN (\$\$location:view\$\$, \$\$location:history\$\$);"'
```

Expected output:
```
       code        | module |    label     
-------------------+--------+--------------
 location:view     | map    | 查看定位地图
 location:history  | map    | 查看历史轨迹
(2 rows)
```

- [ ] **Step 1.9: SQL 验证 engineer/operator 角色已绑定**

```bash
ssh root@192.168.2.69 'docker exec netflex-db psql -U netflex -d netflex -c "SELECT r.slug, p.code FROM role_permissions rp JOIN roles r ON r.id=rp.role_id JOIN permissions p ON p.id=rp.permission_id WHERE p.code IN (\$\$location:view\$\$, \$\$location:history\$\$) ORDER BY r.slug, p.code;"'
```

Expected output:
```
   slug   |       code        
----------+-------------------
 engineer | location:history
 engineer | location:view
 operator | location:history
 operator | location:view
 viewer   | location:view
(5 rows)
```

(admin 不进 role_permissions, 它隐式全权.)

- [ ] **Step 1.10: 服务器日志验证 bootstrap_rbac 输出 "seeded 2 permissions"**

```bash
ssh root@192.168.2.69 'docker logs --since 1m netflex-app 2>&1 | grep -E "rbac:|permissions" | head -5'
```

Expected: 看到 `rbac: seeded 2 permissions` + 2 条 `rbac: added X perms to role "engineer/operator"`.

- [ ] **Step 1.11: 把改动同步回本地 git mirror (memory feedback_silent_class_hotpatch)**

```bash
scp root@192.168.2.69:/tmp/permissions_catalog.py "D:/ETC_project/Netflex_claude_ni_dev_backup/app/utils/permissions_catalog.py"
```

(如果本地 mirror 路径不同, 用实际项目路径. 没有 mirror 则跳过.)

不要 git commit — 等所有 Sprint 0 task 完成后用户授权再 commit (memory feedback_no_auto_commit).

---

## Task 2: 前端 service 抽象层 — 类型 + Mock 实现

**Files:**
- Create: `frontend/src/services/positions/types.js`
- Create: `frontend/src/services/positions/mock.js`

- [ ] **Step 2.1: 新建 services/positions/types.js (JSDoc 类型定义)**

文件: `frontend/src/services/positions/types.js` (新建)

```js
/**
 * 定位 service 层的类型契约 (JSDoc, 跟 spec §5 一致).
 * 不强制运行时校验, 仅给 IDE / 阅读者参考.
 */

/**
 * @typedef {Object} OutdoorPosition
 * @property {number} lng
 * @property {number} lat
 */

/**
 * @typedef {Object} IndoorPosition
 * @property {number} area_id
 * @property {string} area_name
 * @property {number} floor_id
 * @property {string} floor_label
 * @property {number} x  - 米, 楼层图原点
 * @property {number} y
 * @property {number} [nearest_beacon_id]
 * @property {string} [nearest_beacon_name]
 * @property {number} [distance_to_beacon_m]
 */

/**
 * @typedef {Object} DevicePosition
 * @property {number} device_id
 * @property {'outdoor'|'indoor'|'static'|'unknown'} mode
 * @property {string} ts                  - ISO timestamp
 * @property {OutdoorPosition} [outdoor]
 * @property {IndoorPosition} [indoor]
 * @property {'engine'|'static'} source
 * @property {boolean} is_stale
 */

/**
 * @typedef {Object} PositionSnapshot
 * @property {string} ts
 * @property {DevicePosition[]} items
 * @property {number} total
 */

/**
 * @typedef {Object} TrajectoryStats
 * @property {number} total_distance_m
 * @property {number} total_duration_s
 * @property {number} floor_switches
 * @property {{area_id:number, area_name:string, duration_s:number}[]} area_dwell_top
 * @property {number} avg_speed_mps
 * @property {number} max_speed_mps
 */

/**
 * @typedef {Object} TrajectoryStop
 * @property {string} start_ts
 * @property {string} end_ts
 * @property {number} duration_s
 * @property {'outdoor'|'indoor'} mode
 * @property {OutdoorPosition} [outdoor]
 * @property {IndoorPosition} [indoor]
 */

/**
 * @typedef {Object} TrajectoryResponse
 * @property {number} device_id
 * @property {string} start
 * @property {string} end
 * @property {Array<{ts:string, mode:string, outdoor?:OutdoorPosition, indoor?:IndoorPosition}>} points
 * @property {TrajectoryStats} stats
 * @property {TrajectoryStop[]} stops
 */

/**
 * SSE 事件类型 (跟 spec §5.1 一致):
 *   - position_update: { ts, items: DevicePosition[] }
 *   - position_lost:   { ts, device_id, last_known: DevicePosition }
 *   - keepalive:       (无 payload, SSE comment)
 */

export {} // 仅类型, 无运行时导出
```

- [ ] **Step 2.2: 新建 services/positions/mock.js (Mock 实现)**

文件: `frontend/src/services/positions/mock.js` (新建)

```js
/**
 * 定位 service Mock 实现 — Sprint 0 阶段为前端 Sprint 1/2 开发提供假数据.
 * 阶段 2 后端 Mock 推流器落地后, 通过 VITE_USE_POSITIONS_MOCK=0 切到 http.js 实现.
 */

const MOCK_DEVICES = [
  { device_id: 101, name: '对讲机-A-01', mode: 'outdoor', base: { lng: 121.4737, lat: 31.2304 } },
  { device_id: 102, name: '对讲机-A-02', mode: 'outdoor', base: { lng: 121.4742, lat: 31.2308 } },
  { device_id: 103, name: '对讲机-B-01', mode: 'indoor', base: { area_id: 5, area_name: 'A 楼', floor_id: 12, floor_label: 'F3', x: 23.5, y: 17.8 } },
  { device_id: 104, name: '对讲机-B-02', mode: 'indoor', base: { area_id: 5, area_name: 'A 楼', floor_id: 12, floor_label: 'F3', x: 18.2, y: 25.3 } },
]

function _jitter(value, amplitude) {
  return value + (Math.random() - 0.5) * amplitude
}

function _generateOne(mock) {
  if (mock.mode === 'outdoor') {
    return {
      device_id: mock.device_id,
      mode: 'outdoor',
      ts: new Date().toISOString(),
      outdoor: {
        lng: _jitter(mock.base.lng, 0.0005),
        lat: _jitter(mock.base.lat, 0.0005),
      },
      source: 'engine',
      is_stale: false,
    }
  }
  return {
    device_id: mock.device_id,
    mode: 'indoor',
    ts: new Date().toISOString(),
    indoor: {
      area_id: mock.base.area_id,
      area_name: mock.base.area_name,
      floor_id: mock.base.floor_id,
      floor_label: mock.base.floor_label,
      x: _jitter(mock.base.x, 1.5),
      y: _jitter(mock.base.y, 1.5),
      nearest_beacon_id: 88,
      nearest_beacon_name: '信标-A3-08',
      distance_to_beacon_m: 3.2 + Math.random() * 2,
    },
    source: 'engine',
    is_stale: false,
  }
}

/** @returns {Promise<import('./types').DevicePosition>} */
async function getPosition(deviceId) {
  const mock = MOCK_DEVICES.find(d => d.device_id === deviceId)
  if (!mock) {
    return {
      device_id: deviceId,
      mode: 'unknown',
      ts: new Date().toISOString(),
      source: 'engine',
      is_stale: true,
    }
  }
  return _generateOne(mock)
}

/** @returns {Promise<import('./types').PositionSnapshot>} */
async function getSnapshot(projectId, params = {}) {
  const items = MOCK_DEVICES.map(_generateOne)
  return {
    ts: new Date().toISOString(),
    items,
    total: items.length,
  }
}

/**
 * 模拟 SSE: 返回一个 EventTarget-like 对象, 1Hz 发 position_update 事件.
 * 接口跟原生 EventSource 兼容: addEventListener / close.
 */
function streamPositions(projectId, { onUpdate, onLost, onError } = {}) {
  let timer = null
  let alive = true

  const tick = () => {
    if (!alive) return
    const items = MOCK_DEVICES.map(_generateOne)
    onUpdate?.({ ts: new Date().toISOString(), items })
  }

  timer = setInterval(tick, 1000)
  tick()  // 立即推一次

  return {
    close() {
      alive = false
      if (timer) { clearInterval(timer); timer = null }
    },
  }
}

/** @returns {Promise<import('./types').TrajectoryResponse>} */
async function getTrajectory(deviceId, { start, end, simplify = true, epsilon_m = 1.0 } = {}) {
  // 生成假轨迹: 起点 outdoor, 中段 indoor F3, 结尾回 outdoor
  const startTs = new Date(start).getTime()
  const endTs = new Date(end).getTime()
  const span = endTs - startTs
  const N = 60
  const points = []
  for (let i = 0; i < N; i++) {
    const ts = new Date(startTs + (span * i) / N).toISOString()
    if (i < N / 3) {
      points.push({
        ts,
        mode: 'outdoor',
        outdoor: { lng: 121.4737 + i * 0.0001, lat: 31.2304 + i * 0.0001 },
      })
    } else if (i < (2 * N) / 3) {
      points.push({
        ts,
        mode: 'indoor',
        indoor: {
          area_id: 5, area_name: 'A 楼',
          floor_id: 12, floor_label: 'F3',
          x: 10 + (i - N / 3) * 0.5,
          y: 10 + (i - N / 3) * 0.3,
        },
      })
    } else {
      points.push({
        ts,
        mode: 'outdoor',
        outdoor: {
          lng: 121.4737 + (N - i) * 0.0001,
          lat: 31.2304 + (N - i) * 0.0001,
        },
      })
    }
  }
  return {
    device_id: deviceId,
    start, end,
    points,
    stats: {
      total_distance_m: 1234.5,
      total_duration_s: Math.floor((endTs - startTs) / 1000),
      floor_switches: 2,
      area_dwell_top: [
        { area_id: 5, area_name: 'A 楼', duration_s: Math.floor((endTs - startTs) / 3000) },
      ],
      avg_speed_mps: 0.8,
      max_speed_mps: 3.2,
    },
    stops: [
      {
        start_ts: new Date(startTs + span * 0.4).toISOString(),
        end_ts: new Date(startTs + span * 0.5).toISOString(),
        duration_s: Math.floor((span * 0.1) / 1000),
        mode: 'indoor',
        indoor: { area_id: 5, area_name: 'A 楼', floor_id: 12, floor_label: 'F3', x: 23, y: 18 },
      },
    ],
  }
}

/** 项目级统计 */
async function getProjectStats(projectId) {
  return {
    ts: new Date().toISOString(),
    overview: { online: 3, offline: 1, alarm: 0 },
    areas: [
      { area_id: 5, area_name: 'A 楼', device_count: 2, alarm_count: 0, online_rate: 1.0, alarm_severity: 'normal' },
    ],
    timeseries_1h: [],
  }
}

export const mockPositionsService = {
  getPosition,
  getSnapshot,
  streamPositions,
  getTrajectory,
  getProjectStats,
}
```

- [ ] **Step 2.3: 浏览器手动验证 Mock service (借助 Vite dev server 临时调用)**

(Sprint 0 还没把 Mock 接入任何 UI, 故无法直接 visual 验证. 改为代码 review 验证.)

```bash
grep -n "MOCK_DEVICES\|_generateOne\|streamPositions" "D:/ETC_project/Netflex_claude_ni/frontend/src/services/positions/mock.js"
```

Expected: 看到 4 个 device 定义, 5 个导出方法 (`getPosition`, `getSnapshot`, `streamPositions`, `getTrajectory`, `getProjectStats`).

注: Mock 数据点的运动幅度 (`_jitter` 中 0.0005 经纬度 ≈ 50m, indoor x/y 1.5m) 是 visual demo-friendly 范围. Sprint 1/2 调试不顺时可改大. 完整验证留 Sprint 1 第一个集成测试时.

---

## Task 3: 前端 service HTTP 实现 + Factory

**Files:**
- Create: `frontend/src/services/positions/http.js`
- Create: `frontend/src/services/positions/index.js`

- [ ] **Step 3.1: 新建 services/positions/http.js (HTTP 实现, 阶段 2 后端落地后才工作)**

文件: `frontend/src/services/positions/http.js` (新建)

```js
/**
 * 定位 service HTTP 实现 — 调用真实后端 API.
 * 阶段 2 后端 Mock 推流器落地后切到这个实现.
 * Sprint 0 默认不用 (env VITE_USE_POSITIONS_MOCK=1 启 mock).
 */

import { api } from '../../api'

async function getPosition(deviceId) {
  return api.get(`/api/devices/${deviceId}/position`)
}

async function getSnapshot(projectId, params = {}) {
  const qs = new URLSearchParams(params).toString()
  const suffix = qs ? `?${qs}` : ''
  return api.get(`/api/projects/${projectId}/positions/snapshot${suffix}`)
}

function streamPositions(projectId, { onUpdate, onLost, onError } = {}) {
  const token = localStorage.getItem('netflex_token')
  // EventSource 不支持自定义 header, 用 query 参数传 token (后端 SSE 路由要适配)
  const url = `/api/projects/${projectId}/positions/stream?token=${encodeURIComponent(token || '')}`
  const es = new EventSource(url)

  es.addEventListener('position_update', (ev) => {
    try { onUpdate?.(JSON.parse(ev.data)) } catch (err) { onError?.(err) }
  })
  es.addEventListener('position_lost', (ev) => {
    try { onLost?.(JSON.parse(ev.data)) } catch (err) { onError?.(err) }
  })
  es.onerror = (err) => { onError?.(err) }

  return {
    close() { es.close() },
  }
}

async function getTrajectory(deviceId, params) {
  const qs = new URLSearchParams(params).toString()
  return api.get(`/api/devices/${deviceId}/trajectory?${qs}`)
}

async function getProjectStats(projectId) {
  return api.get(`/api/projects/${projectId}/positions/stats`)
}

export const httpPositionsService = {
  getPosition,
  getSnapshot,
  streamPositions,
  getTrajectory,
  getProjectStats,
}
```

- [ ] **Step 3.2: 新建 services/positions/index.js (Factory + env toggle)**

文件: `frontend/src/services/positions/index.js` (新建)

```js
/**
 * 定位 service 工厂 — 按 env 切 Mock / HTTP 实现.
 *
 * Sprint 0 默认 Mock (后端未落地). 阶段 2 后端 Mock 推流器落地后, 设置
 *   VITE_USE_POSITIONS_MOCK=0 切到 HTTP 实现.
 */

import { mockPositionsService } from './mock'
import { httpPositionsService } from './http'

// Vite env: 字符串 '0' 视为 false, 其他 (含空 / undefined) 视为 true
const useMock = import.meta.env.VITE_USE_POSITIONS_MOCK !== '0'

export const positionsService = useMock ? mockPositionsService : httpPositionsService

// 调试用 — 控制台可以临时切换
if (typeof window !== 'undefined' && import.meta.env.DEV) {
  window.__positionsService = positionsService
  window.__positionsServiceMode = useMock ? 'mock' : 'http'
}
```

- [ ] **Step 3.3: 代码 review 验证 factory 行为**

```bash
grep -n "useMock\|VITE_USE_POSITIONS_MOCK\|mockPositionsService\|httpPositionsService" "D:/ETC_project/Netflex_claude_ni/frontend/src/services/positions/index.js"
```

Expected: 看到 `useMock` 变量 + `import.meta.env.VITE_USE_POSITIONS_MOCK` 引用 + 两个 service 都被 import.

注: 阶段 2 在 `frontend/.env.production` 加 `VITE_USE_POSITIONS_MOCK=0` 即可切换. Sprint 0 不需要建该 file.

---

## Task 4: 路由重构 — `/location-map` 父级 + 2 children

**Files:**
- Modify: `frontend/src/router/index.js` (line ~76 `location-map` 单条 + 路由 beforeEach guard)

- [ ] **Step 4.1: 把容器内 router/index.js 拉到本地, 看全文**

```bash
ssh root@192.168.2.69 'docker cp netflex-app:/app/frontend/src/router/index.js /tmp/router_index.js' && \
scp root@192.168.2.69:/tmp/router_index.js "D:/tmp/router_index.js"
```

打开 `D:/tmp/router_index.js` 找到:
- 现 `path: 'location-map'` 单条 (约 line 59)
- 现 `{ path: 'personnel-locations', redirect: '/location-map' }` (约 line 60)
- 现 `path: 'trajectory'` 单条 (约 line 51, 在 'devices' 之下)
- 现 `router.beforeEach` (在文件末尾, 看 `meta.role` 检查模式)

- [ ] **Step 4.2: Edit — 替换 `path: 'location-map'` 单条为父子结构**

文件: `frontend/src/router/index.js`

old_string:
```js
      { path: 'location-map', name: 'LocationMap', component: () => import('../views/LocationMap.vue'), meta: { title: '定位地图' } },
      { path: 'personnel-locations', redirect: '/location-map' },
```

new_string:
```js
      {
        path: 'location-map',
        component: () => import('../views/location-map/LocationMapLayout.vue'),
        meta: { title: '定位地图', requiresPermission: 'location:view' },
        children: [
          { path: '', redirect: '/location-map/realtime' },
          { path: 'realtime', name: 'LocationRealtime', component: () => import('../views/location-map/RealtimePositioning.vue'), meta: { title: '实时定位', requiresPermission: 'location:view' } },
          { path: 'history',  name: 'LocationHistory',  component: () => import('../views/location-map/HistoryTrajectory.vue'),  meta: { title: '历史轨迹', requiresPermission: 'location:history' } },
        ],
      },
      { path: 'personnel-locations', redirect: '/location-map/realtime' },
```

- [ ] **Step 4.3: Edit — 把旧 `/trajectory` 重定向到新 history**

文件: `frontend/src/router/index.js`

old_string:
```js
      { path: 'trajectory', name: 'Trajectory', component: () => import('../views/Trajectory.vue'), meta: { title: '历史轨迹' } },
```

new_string:
```js
      // Sprint 0 (2026-05-26): 旧历史轨迹页废弃, 重定向到 /location-map/history (新二级菜单)
      // Trajectory.vue 文件 Sprint 2 落地后删除, 暂时保留以防回滚
      { path: 'trajectory', redirect: '/location-map/history' },
```

- [ ] **Step 4.4: scp 改后文件回服务器 + 容器**

```bash
scp "D:/tmp/router_index.js" root@192.168.2.69:/tmp/router_index.js && \
ssh root@192.168.2.69 'docker cp /tmp/router_index.js netflex-app:/app/frontend/src/router/index.js'
```

注意: 此时只是源代码同步, 还需 build 才能生效. Build 留到 Task 11.

- [ ] **Step 4.5: 验证 Edit 落地正确**

```bash
ssh root@192.168.2.69 'docker exec netflex-app grep -n "LocationMapLayout\|RealtimePositioning\|HistoryTrajectory\|/location-map/realtime" /app/frontend/src/router/index.js'
```

Expected: 看到 4 个引用 (1 Layout import, 2 children component, 1 redirect target).

---

## Task 5: 路由 guard — `meta.requiresPermission` 检查

**Files:**
- Modify: `frontend/src/router/index.js` (`beforeEach`)

- [ ] **Step 5.1: 查现有 beforeEach 内容**

```bash
ssh root@192.168.2.69 'docker exec netflex-app grep -n "beforeEach\|requiresAuth\|meta.role" /app/frontend/src/router/index.js'
```

记下 `beforeEach` 起始行号, 看现有 guard 长啥样.

- [ ] **Step 5.2: 拉本地 + 阅读 beforeEach 全文**

```bash
ssh root@192.168.2.69 'docker exec netflex-app sed -n "$(docker exec netflex-app grep -n beforeEach /app/frontend/src/router/index.js | head -1 | cut -d: -f1),\$p" /app/frontend/src/router/index.js'
```

记下 guard 现有写法 (admin 检查模式, 跳登录页逻辑等).

- [ ] **Step 5.3: Edit — 在 beforeEach 内加 permission 检查**

文件: `frontend/src/router/index.js`

(具体 old_string/new_string 取决于 Step 5.2 的实际内容. 通用模式: 在已有 `meta.role` 检查之后, 加 `meta.requiresPermission` 检查.)

示例 (假设现 guard 是这样):
```js
router.beforeEach((to, from, next) => {
  const auth = useAuthStore()
  if (to.meta.public) return next()
  if (!auth.isLoggedIn) return next('/login')
  // 现有 role 检查
  if (to.meta.role === 'admin' && !auth.isAdmin) return next('/')
  next()
})
```

old_string (举例):
```js
  if (to.meta.role === 'admin' && !auth.isAdmin) return next('/')
  next()
```

new_string:
```js
  if (to.meta.role === 'admin' && !auth.isAdmin) return next('/')
  // Sprint 0 (2026-05-26): permission-based guard, 兼容旧 role-based 检查
  if (to.meta.requiresPermission && !auth.hasPermission(to.meta.requiresPermission)) {
    console.warn('[router] denied:', to.fullPath, 'requires', to.meta.requiresPermission)
    return next('/')
  }
  next()
```

(如果 beforeEach 实际写法跟假设不同, 按实际调整 — 关键点是: `to.meta.requiresPermission` 字段存在则调 `auth.hasPermission()` 检查, 失败重定向到 `/`.)

- [ ] **Step 5.4: scp + docker cp 同步**

(Step 4.4 已经 cp 过 router_index.js, 但 Step 5.3 又 edit 了. 重新 cp:)

```bash
scp "D:/tmp/router_index.js" root@192.168.2.69:/tmp/router_index.js && \
ssh root@192.168.2.69 'docker cp /tmp/router_index.js netflex-app:/app/frontend/src/router/index.js'
```

- [ ] **Step 5.5: 验证 Edit 落地**

```bash
ssh root@192.168.2.69 'docker exec netflex-app grep -n "requiresPermission\|hasPermission" /app/frontend/src/router/index.js'
```

Expected: 看到 `requiresPermission` 至少 4 处 (3 个 route meta + 1 个 guard 检查) + `hasPermission` 1 处.

---

## Task 6: 菜单重构 — `定位地图` 加 children

**Files:**
- Modify: `frontend/src/layouts/MainLayout.vue` (line ~286 单条菜单)

- [ ] **Step 6.1: 拉本地查现有菜单写法**

```bash
ssh root@192.168.2.69 'docker exec netflex-app grep -B2 -A2 "/location-map.*定位地图" /app/frontend/src/layouts/MainLayout.vue'
```

Expected: 看到单条 `{ path: '/location-map', label: '定位地图', icon: Map }`.

- [ ] **Step 6.2: 拉文件本地**

```bash
ssh root@192.168.2.69 'docker cp netflex-app:/app/frontend/src/layouts/MainLayout.vue /tmp/MainLayout.vue' && \
scp root@192.168.2.69:/tmp/MainLayout.vue "D:/tmp/MainLayout.vue"
```

- [ ] **Step 6.3: Edit — 替换单条为带 children 形态**

文件: `frontend/src/layouts/MainLayout.vue`

old_string:
```js
        { path: '/location-map',  label: '定位地图', icon: Map },
```

new_string:
```js
        {
          path: '/location-map', label: '定位地图', icon: Map,
          children: [
            { path: '/location-map/realtime', label: '实时定位', icon: Activity },
            { path: '/location-map/history',  label: '历史轨迹', icon: History },
          ],
        },
```

注意: 确认 `Activity` 和 `History` lucide icon 已经 import (alarm-center 和 device-center 已经在用). 在文件头部 import 块:

- [ ] **Step 6.4: 验证 lucide icon import**

```bash
grep -n "Activity\|History" "D:/tmp/MainLayout.vue" | head -10
```

Expected: 看到 `Activity` 和 `History` 都已经在 `import { ... } from 'lucide-vue-next'` 块出现 (已被 device-center / alarm-center 用). 若**没有**, 需在 import 块加入. (大概率两者都已经有, alarm-center children 用了 `History`.)

如果某个 icon 没 import, Edit 加:

old_string (示例):
```js
import { LayoutDashboard, ... } from 'lucide-vue-next'
```

new_string:
```js
import { LayoutDashboard, Activity, History, ... } from 'lucide-vue-next'
```

- [ ] **Step 6.5: scp + docker cp**

```bash
scp "D:/tmp/MainLayout.vue" root@192.168.2.69:/tmp/MainLayout.vue && \
ssh root@192.168.2.69 'docker cp /tmp/MainLayout.vue netflex-app:/app/frontend/src/layouts/MainLayout.vue'
```

- [ ] **Step 6.6: 验证菜单条目数 + children**

```bash
ssh root@192.168.2.69 'docker exec netflex-app grep -A6 "定位地图" /app/frontend/src/layouts/MainLayout.vue | head -10'
```

Expected: 看到 `定位地图` 行后跟 `children: [ ... { 实时定位 } ... { 历史轨迹 } ... ]`.

---

## Task 7: 创建 location-map/ 目录骨架 + LocationMapBase 抽取

**Files:**
- Create: `frontend/src/views/location-map/LocationMapLayout.vue`
- Create: `frontend/src/views/location-map/components/LocationMapBase.vue`
- Original: `frontend/src/views/LocationMap.vue` (818 行, 内容拆分到上述 2 个新文件)

- [ ] **Step 7.1: 拉现有 LocationMap.vue 本地, 全文阅读**

```bash
ssh root@192.168.2.69 'docker cp netflex-app:/app/frontend/src/views/LocationMap.vue /tmp/LocationMap.vue' && \
scp root@192.168.2.69:/tmp/LocationMap.vue "D:/tmp/LocationMap.vue"
```

打开 `D:/tmp/LocationMap.vue` (818 行), 识别以下区块:
- `<template>` 部分: PageLayout / NfBreadcrumb / map-wrap div 容器 / indoor 指示器
- `<script setup>` 部分: 状态变量 / 地图初始化 / 区域 polygon 渲染 / indoor 楼层切换逻辑 / 双击事件
- `<style>` 部分: 地图容器样式 + indoor 雾覆盖 + 楼层平面图 overlay

抽取规则:
- **LocationMapBase 拿走**: 地图核心 (高德 init / polygon / indoor 雾覆盖 / 平面图 overlay / marker 容器 ref). 接受 props: `areas`, `projectId`, `readOnly`. emit: `area:dblclick`, `indoor:enter`, `indoor:exit`, `floor:change`, `map:ready`.
- **LocationMapLayout 拿走**: PageLayout / NfBreadcrumb / `<router-view />` (二级 children 在此 render). **不**包含地图本体 — 因为实时定位 + 历史轨迹需要各自管 markers/抽屉/工具栏, 地图本体放在各自 view 内.

- [ ] **Step 7.2: 新建 LocationMapLayout.vue (父级 router 壳子, 不含地图)**

文件: `frontend/src/views/location-map/LocationMapLayout.vue` (新建)

```vue
<!--
  LocationMapLayout.vue — 定位地图父级路由壳子.
  Sprint 0 创建. 只承载面包屑 + 标题 + <router-view />.
  地图本体 (LocationMapBase) 在各 child view (RealtimePositioning / HistoryTrajectory) 里渲染.
-->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="breadcrumb" />
    </template>
    <router-view />
  </PageLayout>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import PageLayout from '../../components/PageLayout.vue'
import NfBreadcrumb from '../../components/NfBreadcrumb.vue'

const route = useRoute()
const breadcrumb = computed(() => {
  const last = route.meta?.title || ''
  return [
    { label: 'NetFlex', to: '/' },
    { label: '定位地图', to: '/location-map' },
    ...(last && last !== '定位地图' ? [{ label: last }] : []),
  ]
})
</script>
```

- [ ] **Step 7.3: 新建 LocationMapBase.vue 骨架 (Sprint 0: 把 LocationMap.vue 的地图本体逻辑搬过来)**

文件: `frontend/src/views/location-map/components/LocationMapBase.vue` (新建)

抽取规则 — **从 `D:/tmp/LocationMap.vue` 复制以下内容**:
- `<template>` 内 `<div class="map-wrap">` 整块 (含 ref `mapEl`, fog, floor boundary, plan overlay, indoor marker layer, indoor indicator, map-state)
- `<script setup>` 内除"breadcrumb / page tip" 之外的全部状态和函数 (地图实例 / 区域加载 / polygon 绘制 / 双击进 indoor / 退出 indoor / floor 切换 / cleanup)
- `<style>` 内所有 `.map-wrap`, `.map-container`, `.map-fog`, `.floor-boundary`, `.floor-plan-overlay`, `.indoor-marker-layer`, `.indoor-indicator`, `.exit-indoor-btn`, `.map-state` 规则

**改造点 (相比原 LocationMap.vue)**:
1. `projectId` 从 `useRoute().query.project_id || useProjectStore().currentProjectId` 改为接收 **prop**:
   ```js
   const props = defineProps({
     projectId: { type: Number, required: true },
     readOnly: { type: Boolean, default: false },   // 大屏复用模式
   })
   ```
2. 双击 polygon 进 indoor 时, 原来内部直接切 indoor state — 改为 `emit('area:dblclick', area)`, 并把 indoor 切换逻辑挪到 `enterIndoor(area)` 公共方法, 通过 `defineExpose` 暴露给父:
   ```js
   const emit = defineEmits(['area:dblclick', 'indoor:enter', 'indoor:exit', 'floor:change', 'map:ready'])
   defineExpose({ enterIndoor, exitIndoor, switchFloor, getMarkerLayer })
   ```
3. `readOnly=true` 时禁所有交互 (双击 / 缩放 / 拖拽).
4. **不要**保留原 LocationMap.vue 的 PageLayout / NfBreadcrumb / page-head — 父级 LocationMapLayout 已经管这些.

**完整实现示例** (此为 Sprint 0 骨架最简版, Sprint 1 会扩展):

```vue
<!--
  LocationMapBase.vue — 定位地图公共基础组件.
  Sprint 0 抽取自 LocationMap.vue. 后续 RealtimePositioning + HistoryTrajectory 复用.
  大屏 OverviewScreen 后续也可通过 :readOnly="true" 复用.
-->
<template>
  <div class="map-wrap">
    <div ref="mapEl" class="map-container"></div>

    <!-- 室内态雾覆盖 -->
    <div ref="mapFogEl" class="map-fog" :class="{ visible: indoorMode }"></div>

    <!-- 室内楼层边界 / 平面图 / 室内标记层 -->
    <div ref="floorBoundaryEl" class="floor-boundary"
         :class="{ visible: boundaryVisible, 'has-polygon': boundaryHasPolygon }"></div>
    <div ref="floorPlanOverlayEl" class="floor-plan-overlay"
         :class="{ visible: floorPlanVisible, 'has-polygon': floorPlanHasPolygon }"></div>
    <div ref="indoorMarkerLayerEl" class="indoor-marker-layer"></div>

    <!-- 室内指示器 + 退出按钮 -->
    <div v-if="indoorMode" class="indoor-indicator">
      <span class="indoor-name">{{ indoorBuildingName }}</span>
      <span class="indoor-floor">{{ indoorFloorLabel }}</span>
      <button v-if="!readOnly" class="exit-indoor-btn" @click="exitIndoor">退出室内</button>
    </div>

    <div v-if="mapLoading" class="map-state">加载中…</div>
    <div v-else-if="!mapLoading && !areas.length" class="map-state">该项目暂无区域</div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, defineProps, defineEmits, defineExpose } from 'vue'
import { api } from '../../../api'

const props = defineProps({
  projectId: { type: Number, required: true },
  readOnly: { type: Boolean, default: false },
})

const emit = defineEmits(['area:dblclick', 'indoor:enter', 'indoor:exit', 'floor:change', 'map:ready'])

// ===== AMap state =====
const mapEl = ref(null)
const mapFogEl = ref(null)
const floorBoundaryEl = ref(null)
const floorPlanOverlayEl = ref(null)
const indoorMarkerLayerEl = ref(null)

const areas = ref([])
const mapLoading = ref(true)
const indoorMode = ref(false)
const boundaryVisible = ref(false)
const boundaryHasPolygon = ref(false)
const floorPlanVisible = ref(false)
const floorPlanHasPolygon = ref(false)
const indoorBuildingName = ref('')
const indoorFloorLabel = ref('')

let map = null

// ===== 完整地图初始化 / polygon 绘制 / indoor 切换逻辑 =====
// (从 D:/tmp/LocationMap.vue 原文复制, 替换以下变量引用:
//   - route.query.project_id / useProjectStore().currentProjectId  →  props.projectId
//   - 双击 polygon 内部直接 setIndoorMode  →  emit('area:dblclick', area) 后再 enterIndoor(area)
//   - readOnly=true 时跳过 map.setStatus({ dragEnable: true, zoomEnable: true, ... }) 等交互配置)

function enterIndoor(area) {
  // 把原 LocationMap.vue 的 setIndoorMode 逻辑搬过来
  indoorMode.value = true
  indoorBuildingName.value = area.name
  // ... (剩下逻辑搬运)
  emit('indoor:enter', area)
}

function exitIndoor() {
  indoorMode.value = false
  // ... (搬运)
  emit('indoor:exit')
}

function switchFloor(floorId) {
  // ... (搬运, 含异步加载该层平面图)
  emit('floor:change', floorId)
}

function getMarkerLayer() {
  return indoorMarkerLayerEl.value
}

onMounted(async () => {
  // 1. AMap script load
  // 2. new AMap.Map(mapEl.value, { pitch: 50, mapStyle: 'amap://styles/light' })
  // 3. 若 readOnly: map.setStatus({ dragEnable: false, zoomEnable: false, doubleClickZoom: false })
  // 4. fetch areas: const data = await api.get(`/api/areas?project_id=${props.projectId}`)
  //    areas.value = data.items
  // 5. 渲染 polygons (复用 SEVERITY_STYLE 三色)
  // 6. 双击 polygon 触发 emit('area:dblclick', area), 若 !readOnly 则同时 enterIndoor(area)
  // 7. map.on('ready', ...) → emit('map:ready', map)
  mapLoading.value = false
})

onUnmounted(() => {
  if (map) { map.destroy(); map = null }
})

defineExpose({ enterIndoor, exitIndoor, switchFloor, getMarkerLayer })
</script>

<style scoped>
.map-wrap { position: relative; width: 100%; height: 100%; }
.map-container { width: 100%; height: 100%; }

/* ↓ 完整 style 从 D:/tmp/LocationMap.vue 原文搬运: */
.map-fog { /* ... */ }
.floor-boundary { /* ... */ }
.floor-plan-overlay { /* ... */ }
.indoor-marker-layer { /* ... */ }
.indoor-indicator { /* ... */ }
.exit-indoor-btn { /* ... */ }
.map-state { /* ... */ }
</style>
```

**重要**: 上述代码是骨架. 实施时**完整复制** `D:/tmp/LocationMap.vue` 的 script setup 内容到此处, 仅替换上述 3 处改造点. 复制时保留原作者注释和 `[LocationMap]` 日志前缀 (改名为 `[LocationMapBase]` 防混淆).

- [ ] **Step 7.4: 完整搬运 LocationMap.vue script / style 到 LocationMapBase.vue**

(这一步在编辑器里完成. 文件: `D:/ETC_project/Netflex_claude_ni/_srv_mirror` 或本地 mirror 的 `LocationMap.vue`. 用 Read + Write 完成.)

完成判定:
- LocationMapBase.vue 总行数应在 700-800 行 (相比原 LocationMap.vue 818 行少 ~80-120 行, 因为去掉了 PageLayout/breadcrumb/page-head 模板 + 改写了几个地方)
- 所有 console.log 前缀从 `[LocationMap]` 改为 `[LocationMapBase]`

- [ ] **Step 7.5: scp + docker cp 2 个新文件**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/LocationMapLayout.vue" root@192.168.2.69:/tmp/LocationMapLayout.vue && \
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/LocationMapBase.vue" root@192.168.2.69:/tmp/LocationMapBase.vue && \
ssh root@192.168.2.69 'docker exec netflex-app mkdir -p /app/frontend/src/views/location-map/components /app/frontend/src/services/positions && \
  docker cp /tmp/LocationMapLayout.vue netflex-app:/app/frontend/src/views/location-map/LocationMapLayout.vue && \
  docker cp /tmp/LocationMapBase.vue netflex-app:/app/frontend/src/views/location-map/components/LocationMapBase.vue'
```

(注: services/positions/ 目录也在这里一起 mkdir, 后面 Task 2/3 的文件用同样模式 cp.)

- [ ] **Step 7.6: scp services/positions/ 3 个文件 (types/mock/http/index)**

```bash
ssh root@192.168.2.69 'docker exec netflex-app mkdir -p /app/frontend/src/services/positions' && \
for f in types.js mock.js http.js index.js; do \
  scp "D:/ETC_project/Netflex_claude_ni/frontend/src/services/positions/$f" root@192.168.2.69:/tmp/$f && \
  ssh root@192.168.2.69 "docker cp /tmp/$f netflex-app:/app/frontend/src/services/positions/$f"
done
```

(注意: Windows bash 的 for 循环写法可能要调, 改用单独 4 行也行.)

---

## Task 8: 创建 RealtimePositioning.vue shell

**Files:**
- Create: `frontend/src/views/location-map/RealtimePositioning.vue`

- [ ] **Step 8.1: 新建 shell, 渲染 LocationMapBase + Sprint 1 占位 banner**

文件: `frontend/src/views/location-map/RealtimePositioning.vue` (新建)

```vue
<!--
  RealtimePositioning.vue — 定位地图二级菜单 A: 实时定位.
  Sprint 0 创建 shell. Sprint 1 落地完整功能 (markers / cluster / 跟踪 / 详情抽屉 / 楼层立面图 / 室外统计浮卡 / 设备列表 / chip filters / 模式切换 tab).

  当前 Sprint 0 状态: 渲染 LocationMapBase + 顶部 banner "Sprint 1 待实施"
-->
<template>
  <div class="realtime-positioning">
    <div class="sprint-banner">
      <strong>Sprint 1 待实施</strong> — 实时定位完整功能 (顶部 tab + selector / 跟踪 / 详情抽屉 / 楼层立面图 / 设备列表) 正在开发中. 当前页面仅显示底层地图骨架.
    </div>

    <div class="map-area">
      <LocationMapBase
        :project-id="projectId"
        :read-only="false"
        @area:dblclick="onAreaDblclick"
        @indoor:enter="onIndoorEnter"
        @indoor:exit="onIndoorExit"
        @map:ready="onMapReady"
      />
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import LocationMapBase from './components/LocationMapBase.vue'
import { useProjectStore } from '../../stores/project'

const route = useRoute()
const projectStore = useProjectStore()
const projectId = computed(() =>
  Number(route.query.project_id) || projectStore.currentProjectId || null
)

function onAreaDblclick(area) {
  console.log('[RealtimePositioning] area dblclick:', area)
}
function onIndoorEnter(area) {
  console.log('[RealtimePositioning] indoor enter:', area)
}
function onIndoorExit() {
  console.log('[RealtimePositioning] indoor exit')
}
function onMapReady(map) {
  console.log('[RealtimePositioning] map ready')
}
</script>

<style scoped>
.realtime-positioning {
  position: relative;
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
}
.sprint-banner {
  padding: 10px 16px;
  background: #fff3cd;
  border-bottom: 1px solid #ffe69c;
  color: #664d03;
  font-size: 13px;
}
.map-area {
  flex: 1;
  position: relative;
  overflow: hidden;
}
</style>
```

- [ ] **Step 8.2: scp + docker cp**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/RealtimePositioning.vue" root@192.168.2.69:/tmp/RealtimePositioning.vue && \
ssh root@192.168.2.69 'docker cp /tmp/RealtimePositioning.vue netflex-app:/app/frontend/src/views/location-map/RealtimePositioning.vue'
```

---

## Task 9: 创建 HistoryTrajectory.vue shell

**Files:**
- Create: `frontend/src/views/location-map/HistoryTrajectory.vue`

- [ ] **Step 9.1: 新建 shell, 渲染 LocationMapBase + Sprint 2 占位 banner**

文件: `frontend/src/views/location-map/HistoryTrajectory.vue` (新建)

```vue
<!--
  HistoryTrajectory.vue — 定位地图二级菜单 B: 历史轨迹.
  Sprint 0 创建 shell. Sprint 2 落地完整功能 (查询条 / 回放控件 / 轨迹渐变色 / 停留点 / 跨楼层箭头 / 幽灵延续).

  当前 Sprint 0 状态: 渲染 LocationMapBase + 顶部 banner "Sprint 2 待实施"
-->
<template>
  <div class="history-trajectory">
    <div class="sprint-banner">
      <strong>Sprint 2 待实施</strong> — 历史轨迹完整功能 (查询条 / 回放控件 / 轨迹渐变色 / 停留点 / 跨楼层箭头 / 幽灵延续) 正在开发中. 当前页面仅显示底层地图骨架. 旧 /trajectory 已重定向至此.
    </div>

    <div class="map-area">
      <LocationMapBase
        :project-id="projectId"
        :read-only="false"
        @area:dblclick="onAreaDblclick"
        @indoor:enter="onIndoorEnter"
        @indoor:exit="onIndoorExit"
      />
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import LocationMapBase from './components/LocationMapBase.vue'
import { useProjectStore } from '../../stores/project'

const route = useRoute()
const projectStore = useProjectStore()
const projectId = computed(() =>
  Number(route.query.project_id) || projectStore.currentProjectId || null
)

function onAreaDblclick(area) {
  console.log('[HistoryTrajectory] area dblclick:', area)
}
function onIndoorEnter(area) {
  console.log('[HistoryTrajectory] indoor enter:', area)
}
function onIndoorExit() {
  console.log('[HistoryTrajectory] indoor exit')
}
</script>

<style scoped>
.history-trajectory {
  position: relative;
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
}
.sprint-banner {
  padding: 10px 16px;
  background: #cfe2ff;
  border-bottom: 1px solid #9ec5fe;
  color: #052c65;
  font-size: 13px;
}
.map-area {
  flex: 1;
  position: relative;
  overflow: hidden;
}
</style>
```

- [ ] **Step 9.2: scp + docker cp**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryTrajectory.vue" root@192.168.2.69:/tmp/HistoryTrajectory.vue && \
ssh root@192.168.2.69 'docker cp /tmp/HistoryTrajectory.vue netflex-app:/app/frontend/src/views/location-map/HistoryTrajectory.vue'
```

---

## Task 10: 旧 LocationMap.vue 处理 (Sprint 0 暂留, Sprint 1 删)

**Files:**
- Keep (Sprint 0): `frontend/src/views/LocationMap.vue` (818 行, 路由已不引, 但保留文件防回滚)
- Keep (Sprint 0): `frontend/src/views/Trajectory.vue` (353 行, 路由已重定向, 文件保留)

- [ ] **Step 10.1: 确认两文件没有任何 import 引用**

```bash
ssh root@192.168.2.69 'docker exec netflex-app grep -rn "from.*[\"\\x27]\.\./LocationMap[\"\\x27]\|from.*[\"\\x27]\.\./views/LocationMap[\"\\x27]\|from.*[\"\\x27]\.\./Trajectory[\"\\x27]" /app/frontend/src 2>&1 | grep -v "location-map/" | head -10'
```

Expected: 0 行输出 (除了 location-map/ 目录里的 LocationMapBase 不算).

如果有遗留 import (比如 ProjectInfo.vue 用 `<LocationMap />` 当 tab), 把那个引用也改掉或迁到新组件.

- [ ] **Step 10.2: 添加废弃标记注释到旧 LocationMap.vue 头部**

文件: `frontend/src/views/LocationMap.vue` (修改文件头, 不删文件)

old_string:
```html
<!--
  LocationMap.vue — 定位地图 (2026-05-24 重构: 原 PersonnelLocations + MapView 合并重写)
```

new_string:
```html
<!--
  [DEPRECATED 2026-05-26] 本文件已被 location-map/ 目录替代 (LocationMapBase + RealtimePositioning + HistoryTrajectory).
  路由 /location-map 已经指向 location-map/LocationMapLayout.vue, 不再引用本文件.
  Sprint 1 落地后本文件将删除. Sprint 0 阶段保留以防回滚.

  原 description:
  LocationMap.vue — 定位地图 (2026-05-24 重构: 原 PersonnelLocations + MapView 合并重写)
```

- [ ] **Step 10.3: 添加废弃标记到旧 Trajectory.vue 头部**

文件: `frontend/src/views/Trajectory.vue`

old_string:
```html
<!--
  Trajectory.vue — 历史轨迹回放 (Sprint D)
```

new_string:
```html
<!--
  [DEPRECATED 2026-05-26] 本文件已被 location-map/HistoryTrajectory.vue 替代.
  路由 /trajectory 已重定向到 /location-map/history, 不再引用本文件.
  Sprint 2 落地后本文件将删除. Sprint 0 阶段保留以防回滚.

  原 description:
  Trajectory.vue — 历史轨迹回放 (Sprint D)
```

- [ ] **Step 10.4: scp + docker cp 两个旧文件**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/LocationMap.vue" root@192.168.2.69:/tmp/LocationMap.vue && \
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/Trajectory.vue" root@192.168.2.69:/tmp/Trajectory.vue && \
ssh root@192.168.2.69 'docker cp /tmp/LocationMap.vue netflex-app:/app/frontend/src/views/LocationMap.vue && docker cp /tmp/Trajectory.vue netflex-app:/app/frontend/src/views/Trajectory.vue'
```

---

## Task 11: Build + Deploy + 验证

**Files:** none (build artifact)

- [ ] **Step 11.1: docker run node:20-slim 容器内 vite build (memory feedback_frontend_build_first)**

```bash
ssh root@192.168.2.69 'cd /home/docker/netflex-mount && \
  docker run --rm -v $(pwd)/frontend:/work -w /work node:20-slim sh -c "npm install --silent && npx vite build"'
```

(如果 Makefile 已有 `make build-frontend` target, 改用 `make build-frontend`. memory 里 feedback_frontend_build_first 提到 host node 不合适, 用 node:20-slim docker.)

Expected: 看到 `vite v8.x.x building for production...` + `✓ built in Ns` + 输出文件列表.

如果 build 失败, 看错误日志精准定位是哪个文件 (常见: import 路径错 / icon 没 import / Vue template 语法错).

- [ ] **Step 11.2: 拷贝新 dist 到容器**

```bash
ssh root@192.168.2.69 'cd /home/docker/netflex-mount && docker cp frontend/dist/. netflex-app:/app/frontend/dist/'
```

- [ ] **Step 11.3: curl 验证 dist md5 vs 容器内 md5 (memory feedback_deploy_verify_port)**

```bash
ssh root@192.168.2.69 'docker exec netflex-app md5sum /app/frontend/dist/index.html && curl -s http://localhost:5003/ -o /tmp/index.html && md5sum /tmp/index.html'
```

Expected: 两个 md5 一致.

- [ ] **Step 11.4: 用户视觉验证 (memory feedback_no_playwright_global_audit)**

**告知用户**:
- 访问 `http://100.73.245.109:5003/location-map` (or `:5003/location-map/realtime` 或 `:5003/location-map/history`)
- Sprint 0 完成状态判定:
  - [ ] 左侧 sidebar "定位地图" 展开有 2 个 children "实时定位" 和 "历史轨迹"
  - [ ] 进入 `/location-map/realtime` 看到黄色 banner "Sprint 1 待实施" + 底下是高德地图 (区域 polygon)
  - [ ] 进入 `/location-map/history` 看到蓝色 banner "Sprint 2 待实施" + 底下是同款地图
  - [ ] 双击区域 polygon 可以进 indoor 楼层模式 (沿用现有行为)
  - [ ] 访问旧 `/personnel-locations` 自动跳 `/location-map/realtime`
  - [ ] 访问旧 `/trajectory` 自动跳 `/location-map/history`
  - [ ] 用 viewer 角色登录, 访问 `/location-map/history` 应被拒 (redirect 到 `/`); `/location-map/realtime` 应能进

请用户截图 3-4 张反馈:
1. sidebar 展开 "定位地图" 看到 2 个 children
2. RealtimePositioning 页面 (含 banner + 地图)
3. HistoryTrajectory 页面 (含 banner + 地图)
4. (可选) viewer 登录访问 history 被拒的现象 (console 应该有 `[router] denied: ...location:history` 日志)

**关于 viewer 测试账号** (第 4 张依赖项):
- 若项目已有 viewer 角色测试账号 → 用其登录验证 permission guard
- 若**没有** viewer 测试账号 → 跳过此步, 改用 admin 账号登录但用 DevTools console 临时执行:
  ```js
  // 模拟 viewer 权限集 (临时, 不需 DB 操作)
  const auth = window.__pinia.state.value.auth
  auth.user = { ...auth.user, permissions: auth.user.permissions.filter(p => p !== 'location:history') }
  // 然后访问 /location-map/history 应被拒
  ```
- 若 console 命令也不便 → Sprint 0 跳过 viewer 验证, 在 Sprint 1 / 2 落地后补 (届时已经有更多 user 角色覆盖测试需求)

如有 visual 问题 (banner 错位 / 地图不渲染 / icon 缺失 / 双击不响应), 根据用户反馈精准修复.

- [ ] **Step 11.5: 用户确认 Sprint 0 OK 之后, git status 看本地 mirror 改动**

```bash
cd "D:/ETC_project/Netflex_claude_ni" && git status
```

Expected: 看到改动文件列表:
- `app/utils/permissions_catalog.py` (modified)
- `frontend/src/services/positions/types.js` (new)
- `frontend/src/services/positions/mock.js` (new)
- `frontend/src/services/positions/http.js` (new)
- `frontend/src/services/positions/index.js` (new)
- `frontend/src/views/location-map/LocationMapLayout.vue` (new)
- `frontend/src/views/location-map/RealtimePositioning.vue` (new)
- `frontend/src/views/location-map/HistoryTrajectory.vue` (new)
- `frontend/src/views/location-map/components/LocationMapBase.vue` (new)
- `frontend/src/views/LocationMap.vue` (modified — deprecation header)
- `frontend/src/views/Trajectory.vue` (modified — deprecation header)
- `frontend/src/router/index.js` (modified)
- `frontend/src/layouts/MainLayout.vue` (modified)

如果本地 mirror 跟服务器不同步 (memory feedback_silent_class_hotpatch), 用 scp 从服务器拉回每个文件到本地 mirror.

- [ ] **Step 11.6: 等用户显式指令 commit (memory feedback_no_auto_commit)**

**不要主动 commit**. 等用户说"commit Sprint 0" 或类似指令再执行:

```bash
cd "D:/ETC_project/Netflex_claude_ni" && \
git add app/utils/permissions_catalog.py \
        frontend/src/services/positions/ \
        frontend/src/views/location-map/ \
        frontend/src/views/LocationMap.vue \
        frontend/src/views/Trajectory.vue \
        frontend/src/router/index.js \
        frontend/src/layouts/MainLayout.vue && \
git commit -m "$(cat <<'EOF'
feat: 定位地图阶段 1 Sprint 0 — 基础骨架 (父级菜单 + 2 二级 shell + LocationMapBase 抽取 + RBAC 权限)

- 后端: permissions_catalog 加 location:view + location:history, engineer/operator 分配
- 前端: services/positions/ 抽象层 (mock/http/factory) + types JSDoc
- 前端: views/location-map/ 新目录 (LocationMapLayout + RealtimePositioning shell + HistoryTrajectory shell + components/LocationMapBase)
- 前端: 路由父子结构 /location-map → realtime + history + 旧路径全兼容 + permission guard
- 前端: 菜单父级 + 2 children (跟 alarm-center / device-center 风格一致)
- 旧 LocationMap.vue + Trajectory.vue 标 deprecated 但保留, Sprint 1/2 落地后删

Sprint 1 (实时定位完整功能) + Sprint 2 (历史轨迹完整功能) 待后续 plan 落地.

spec: docs/superpowers/specs/2026-05-26-location-map-stage1-presentation-spec.md
plan: docs/superpowers/plans/2026-05-26-location-map-stage1-sprint0-foundation.md

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)"
```

- [ ] **Step 11.7: 等用户显式指令写 SERVER_CHANGELOG (memory feedback_no_auto_commit)**

**不要主动写 changelog**. 等用户说"写 changelog" 再在 `SERVER_CHANGELOG(3).md` 加一条 (单独 task, 跟 git commit 用户授权同步).

---

## Self-Review Checklist

### 1. Spec coverage

| Spec 章节 | Sprint 0 Task | 覆盖? |
|---|---|---|
| §2.1 菜单结构变化 | T6 | ✓ |
| §2.2 代码架构 location-map/ 目录 | T7-T9 | ✓ |
| §2.3 LocationMapBase 职责边界 | T7 | ✓ |
| §3.x 实时定位 10 子规格 | (T8 shell only, Sprint 1 plan 落地) | ⚠ 仅 shell, 完整待 Sprint 1 |
| §4.x 历史轨迹 5 子规格 | (T9 shell only, Sprint 2 plan 落地) | ⚠ 仅 shell, 完整待 Sprint 2 |
| §5 API 契约 (5 端点) | T2-T3 (前端 service 抽象, 真后端待阶段 2) | ⚠ 仅前端契约定义 + Mock |
| §6 权限模型 | T1 + T5 | ✓ |
| §7 路由变更 | T4 + T5 | ✓ |
| §8 阶段 2 反推提示 | (留阶段 2 brainstorming 时回查 spec) | — |

**结论**: Sprint 0 覆盖 spec 的**架构基础 + 权限 + 路由 + service 层**, 完整功能 (markers/cluster/跟踪/详情抽屉/楼层立面图/历史轨迹回放) 留 Sprint 1/2 单独 plan.

### 2. Placeholder scan

逐 Task 自检, 无 "TBD / TODO / implement later". 唯一接近 placeholder 的是 Task 7 LocationMapBase 实现 — script setup 内容标注"从原 LocationMap.vue 搬运 + 3 处改造点", 但**改造点具体写明** (props/emit/defineExpose/readOnly 行为), 不算 placeholder.

### 3. Type consistency

- `LocationMapBase` props: `projectId` (number), `readOnly` (boolean) — Task 7 / 8 / 9 引用一致
- `LocationMapBase` emit: `area:dblclick` / `indoor:enter` / `indoor:exit` / `floor:change` / `map:ready` — Task 7 定义, Task 8 / 9 都引用前 4 个 ✓
- `positionsService` 方法签名: `getPosition(deviceId)` / `getSnapshot(projectId, params)` / `streamPositions(projectId, {onUpdate,onLost,onError})` / `getTrajectory(deviceId, {start,end,...})` / `getProjectStats(projectId)` — Task 2 / 3 mock + http 实现一致 ✓
- 权限 code: `location:view`, `location:history` — Task 1 (catalog) + Task 4 (route meta) + Task 5 (guard) 一致 ✓

### 4. Ambiguity check

- Task 7 Step 7.3 LocationMapBase 完整实现是骨架, 但说明文字"完整复制 D:/tmp/LocationMap.vue 的 script setup 内容到此处, 仅替换 3 处改造点" — 改造点明确 (props 化 projectId / emit area:dblclick / readOnly 禁交互). Executor 阅读后能完全照做.
- Task 11.4 "viewer 角色登录" — 假设有 viewer 测试账号. 如果没有, executor 需要建一个. 这是 Sprint 0 执行的依赖, 应当 explicit 标出: **若无 viewer 测试账号, 跳过 viewer 权限验证步**, 改在 Sprint 1 / 2 落地后补.

修补 Step 11.4 (inline):

---

## Execution Handoff

**Plan complete and saved to `docs/superpowers/plans/2026-05-26-location-map-stage1-sprint0-foundation.md`.**

**Sprint 0 范围**: 11 tasks, 后端 1 文件 + 前端新增 6 文件 + 修改 5 文件. 估时 1-2 天.

**Sprint 1/2 范围** (待后续 plan 文档, 本 Sprint 0 不动):
- Sprint 1: 实时定位 14 子组件实施 (ModeSwitcher / FloorElevation / DeviceListPanel / DeviceDetailDrawer / OutdoorStatsPanel / markers + cluster + status visual / 智能跟随 / 多目标跟踪 / 详情抽屉 / 室外浮卡 / RealtimePositioning assembly + chip filters)
- Sprint 2: 历史轨迹 6 子组件实施 (TrajectoryPlayer / 轨迹视觉渐变色 / 停留点 / 幽灵延续 / 跨楼层箭头 / 统计面板 / HistoryTrajectory assembly) + 旧 Trajectory.vue 删除

**Two execution options for Sprint 0**:

**1. Subagent-Driven (recommended)** — 我每个 Task 派一个独立 subagent (fresh context), Task 之间我 review diff 并签字, 错的话纠偏不污染主线 context. 适合本 plan (11 task 较大).

**2. Inline Execution** — 在本 session 顺序执行所有 Task, 我自己跑代码 + verify, 主 context 会膨胀但流程顺畅. 适合简单 plan, 本 plan 偏大不推荐.

**Which approach?**

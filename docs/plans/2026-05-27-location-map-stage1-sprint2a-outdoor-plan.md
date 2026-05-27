# 定位地图阶段 1 — Sprint 2A: 历史轨迹 outdoor 完整可用 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把 Sprint 0 交付的 `HistoryTrajectory.vue` 占位 shell 扩成 spec §4 的 outdoor 完整可用业务页 — 查询条 + 设备列表(复用 Sprint 1) + 中央地图(LocationMapBase outdoor) + 轨迹层(按目标分色) + 右侧统计/目标卡片 + 底部 TrajectoryPlayer (含 indoor 段灰条). 数据走扩展后的 mock.js getTrajectory.

**Architecture:**
- 主整合页 `HistoryTrajectory.vue` 串联 4 个新子组件 (QueryBar / Player / StatsCard) + 3 个业务模块 (trajectoryRenderer / trajectoryStats / douglasPeucker)
- 轨迹渲染走"AMap.Polyline 多段分时切片"模式 (已播实线 / 未播虚线), 每条 polyline 一个 device.color 颜色, 不再做时间渐变 (颜色维度已被目标分色用掉)
- 当前位置 marker 复用 Sprint 1 `markerRenderer.createMarkerEl`, 颜色环用 device.color
- TrajectoryPlayer 共享时间轴, 各目标按各自 trajectory.points 推进渲染, 无数据期 marker 自动 hide
- indoor 段 (mode==='indoor') Sprint 2A 跳过渲染 — 时间轴标灰 + marker hide + toast 提示, 等 Sprint 2B 抽 IndoorMapRenderer 补全

**Tech Stack:**
- 前端: Vue 3.5 + Pinia (不需要新 store) + vue-router 4 (现有路由 `/location-map/history`) + Vite
- 地图: AMap JS API 2.0 (`AMap.Polyline` + `AMap.CircleMarker` 停留点 + `AMap.Marker` 当前位置)
- 数据源: Sprint 0 已建的 `services/positions/mock.js` getTrajectory 骨架扩展 (4 device 模板 + 停留点注入 + 批量接口)
- 复用 Sprint 1: `LocationMapBase` (outdoor 模式), `DeviceListPanel` (加 mode prop 区分 'realtime'|'history'), `markerRenderer.createMarkerEl`
- 部署: docker cp dist + curl md5 验证

**Sprint context:**
- 本 Sprint = Sprint 2A. Sprint 2B (indoor 接入 + 抽 IndoorMapRenderer + 跨界 / 跨楼层 + 删旧 Trajectory.vue) 单独 plan, 本 Sprint 不动.
- 阶段 2/3 后端引擎不在本 Sprint 范围 (mock 仍是数据源).
- 本 Sprint 完成后 `/location-map/history` 的 Sprint 0 占位 banner 消失, 整页变成功能页.

**Spec 引用:** [docs/superpowers/specs/2026-05-26-location-map-stage1-sprint2-design.md](../specs/2026-05-26-location-map-stage1-sprint2-design.md) §2 (Sprint 2A 详细设计)

**Sprint 0/1/1.5 已交付 (依赖前提):**
- `LocationMapBase.vue` (outdoor 模式 props/emit/expose 完备)
- `services/positions/mock.js` (`getTrajectory(deviceId, {start, end, simplify, epsilon_m})` 骨架已存在)
- `services/positions/index.js` (factory mockPositionsService / httpPositionsService, env 切换)
- `markerRenderer.createMarkerEl` (icon + 状态环 + 跟踪环)
- `DeviceListPanel.vue` (左 280px 列表 + chip filter + 搜索)
- `RealtimePositioning.vue` mock 数据扩展 + ghost device 合成模式

**关键 Memory 约束 (必读, 全部按 Sprint 1 学到的执行):**
- `feedback_host_source_vs_container` — ★★ 改完先 scp 到 host `/root/Netflex_claude/Netflex/frontend/`, 而非 docker cp 进容器 (vite build 从 host 拉源)
- `feedback_frontend_build_first` — 大块改动必须 build 再 commit; 用 `node:20-slim` docker run
- `feedback_deploy_verify_port` — curl 验 `:5003`
- `feedback_no_playwright_global_audit` — 视觉验证全部让用户截图反馈
- `feedback_no_auto_commit` — build + deploy 后等用户验证 + 显式指令再 commit
- `feedback_silent_class_hotpatch` — 改完同步本地 mirror + git status
- `feedback_windows_tmp_edit_path` — Win `bash /tmp/x ≠ Edit tool /tmp/x` (Edit 落 `D:\tmp\`)
- `feedback_lucide_map_shadow` — lucide `Map` icon 别遮 `globalThis.Map`; trajectoryRenderer 用 `new globalThis.Map()` 显式

---

## File Structure (Sprint 2A 改动清单)

### 新增 (7 文件)

```
frontend/src/views/location-map/
  ├── HistoryTrajectory.vue                    ← Sprint 0 已建 shell, Sprint 2A 完整重写 (~620 行)
  └── components/
      ├── TrajectoryQueryBar.vue               (新, ~170 行) §4.2 顶部查询条
      ├── TrajectoryPlayer.vue                 (新, ~240 行) §4.4 底部回放控件 dock
      └── TrajectoryStatsCard.vue              (新, ~180 行) §4.5 右侧统计 + 多目标 tabs

frontend/src/views/location-map/history/        (新子目录, 跟 realtime/ 同级)
  ├── trajectoryRenderer.js                    (新, ~210 行) AMap.Polyline 分段渲染 + marker + 停留点
  ├── trajectoryStats.js                       (新, ~110 行) 总距离 / 时长 / 速度 / 停留点检测
  └── douglasPeucker.js                        (新, ~60 行) 抽稀算法
```

### 修改 (2 文件)

- **修改** `frontend/src/services/positions/mock.js`:
  - 扩展 `getTrajectory(deviceId, {...})` — 改用 device-specific 模板 (4 个 mock 设备 101-104 各自的轨迹脚本), 加停留点注入
  - 新增 `getTrajectoriesBatch(projectId, deviceIds, {start, end})` 一次返回多目标

- **修改** `frontend/src/views/location-map/components/DeviceListPanel.vue`:
  - 加 prop `clickAction: 'addToTrack' | 'addToQuery'` (default 'addToTrack')
  - emit 改为根据 clickAction 触发不同含义 (Sprint 1 RealtimePositioning 传 'addToTrack', Sprint 2A HistoryTrajectory 传 'addToQuery')

### 不变 / 复用

- `LocationMapBase.vue` (outdoor 模式直接复用)
- `markerRenderer.createMarkerEl` (当前位置 marker)
- `services/positions/http.js` (走 mock, 阶段 2 切真不在本 Sprint)
- 旧 `Trajectory.vue` (Sprint 0 已 deprecated, Sprint 2B 删)

---

## 总览 Tasks 顺序与依赖

| # | Task | 依赖 | 估时 |
|---|---|---|---|
| 1 | mock.js 扩展 (4 设备模板 + batch + 停留点) | — | 1-1.5h |
| 2 | douglasPeucker.js (纯算法, 独立) | — | 30min |
| 3 | trajectoryStats.js (距离/时长/速度/停留点检测) | — | 1h |
| 4 | trajectoryRenderer.js (AMap.Polyline 分段 + marker) | T2/T3 | 2-2.5h |
| 5 | TrajectoryQueryBar.vue | — | 1h |
| 6 | TrajectoryPlayer.vue | — | 1.5-2h |
| 7 | TrajectoryStatsCard.vue | — | 1h |
| 8 | DeviceListPanel.vue 加 clickAction prop | — | 30min |
| 9 | HistoryTrajectory.vue 主整合 (重写 Sprint 0 shell) | T1-T8 | 3-4h |
| 10 | Build + scp 到 host + deploy + 用户视觉验证 | T9 | 1h |

**总估时**: 12-15h, 单人 1.5-2 天, 派 subagent 并行 T2/T3/T5/T6/T7/T8 后续合并到 T9 可压 1 天.

**依赖图**:
```
T1 mock --------↓
                ↓
T2 douglasPeucker → T4 trajectoryRenderer ↓
T3 trajectoryStats ----↑                    ↓
T5 QueryBar ↓                                ↓
T6 Player ↓                                  ↓
T7 StatsCard ↓                               ↓
T8 DeviceListPanel ↓                         ↓
                                       T9 HistoryTrajectory → T10 Deploy
```

---

## Task 1: mock.js 扩展 (4 设备模板 + 批量接口 + 停留点)

**Files:**
- Modify: `frontend/src/services/positions/mock.js` (现 ~210 行, Sprint 2A 后约 380 行)

**Why first**: 后续所有 task (T4 renderer / T6 player / T9 整合) 都要从 mock 拉真实数据测试. 没有真数据 mock 后续都是空跑.

- [ ] **Step 1.1: 拉本地 mirror 当前 mock.js**

```bash
ssh root@100.73.245.109 'cat /root/Netflex_claude/Netflex/frontend/src/services/positions/mock.js' > "D:/tmp/mock-current.js"
diff "D:/ETC_project/Netflex_claude_ni/frontend/src/services/positions/mock.js" "D:/tmp/mock-current.js"
```

Expected: 本地 mirror 跟 server 一致 (无 diff 输出). 若有 diff 先用 server 版覆盖本地.

- [ ] **Step 1.2: Edit — 扩展 MOCK_DEVICES 数组为 4 个 device-specific 轨迹模板配置**

定位 `const MOCK_DEVICES = [...]` (~Line 7-12).

old_string:
```js
// Sprint 1 修订: outdoor 坐标对齐真实"测试区域" (area_id=8) 周边, indoor 设备绑定 area_id=8/floor_id=18 (Default1)
const MOCK_DEVICES = [
  { device_id: 101, name: 'Mock 对讲机-A-01', product_type_id: 0, icon_asset: null, is_alive: true, alarm_active: false, mode: 'outdoor', base: { lng: 121.3770, lat: 31.2783 } },
  { device_id: 102, name: 'Mock 对讲机-A-02', product_type_id: 0, icon_asset: null, is_alive: true, alarm_active: false, mode: 'outdoor', base: { lng: 121.3775, lat: 31.2780 } },
  // Default1 楼层 3200x2000 px / scale 12.1 px/m = 264m x 165m. 放在中心区域 (130, 80) 显眼些
  { device_id: 103, name: 'Mock 对讲机-B-01', product_type_id: 0, icon_asset: null, is_alive: true, alarm_active: false, mode: 'indoor', base: { area_id: 8, area_name: '测试区域', floor_id: 18, floor_label: 'Default1', x: 130.0, y: 80.0 } },
  { device_id: 104, name: 'Mock 对讲机-B-02', product_type_id: 0, icon_asset: null, is_alive: true, alarm_active: false, mode: 'indoor', base: { area_id: 8, area_name: '测试区域', floor_id: 18, floor_label: 'Default1', x: 140.0, y: 90.0 } },
]
```

new_string:
```js
// Sprint 1 修订: outdoor 坐标对齐真实"测试区域" (area_id=8) 周边, indoor 设备绑定 area_id=8/floor_id=18 (Default1)
// Sprint 2A 修订: 每个 device 加 trajectoryTemplate, 用于 getTrajectory 生成多模式衔接轨迹
const MOCK_DEVICES = [
  { device_id: 101, name: 'Mock 对讲机-A-01', product_type_id: 0, icon_asset: null, is_alive: true, alarm_active: false, mode: 'outdoor',
    base: { lng: 121.3770, lat: 31.2783 },
    trajectoryTemplate: 'outdoor-loop'   // 全程 outdoor 在测试区域附近巡回
  },
  { device_id: 102, name: 'Mock 对讲机-A-02', product_type_id: 0, icon_asset: null, is_alive: true, alarm_active: false, mode: 'outdoor',
    base: { lng: 121.3775, lat: 31.2780 },
    trajectoryTemplate: 'out-in-out'     // outdoor → indoor (测试区域 Default1) → outdoor
  },
  { device_id: 103, name: 'Mock 对讲机-B-01', product_type_id: 0, icon_asset: null, is_alive: true, alarm_active: false, mode: 'indoor',
    base: { area_id: 8, area_name: '测试区域', floor_id: 18, floor_label: 'Default1', x: 130.0, y: 80.0 },
    trajectoryTemplate: 'indoor-cross-floor'  // indoor 跨 3 楼层 (18→19→20, Default1→2→3)
  },
  { device_id: 104, name: 'Mock 对讲机-B-02', product_type_id: 0, icon_asset: null, is_alive: true, alarm_active: false, mode: 'indoor',
    base: { area_id: 8, area_name: '测试区域', floor_id: 18, floor_label: 'Default1', x: 140.0, y: 90.0 },
    trajectoryTemplate: 'long-dwell'     // outdoor 短 → indoor 长停 30min → outdoor 短
  },
]
```

- [ ] **Step 1.3: Edit — 重写 getTrajectory 函数使用模板生成轨迹**

定位 `async function getTrajectory(deviceId, {...})` (~Line 100-160).

old_string:
```js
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
```

new_string:
```js
/** @returns {Promise<import('./types').TrajectoryResponse>} */
async function getTrajectory(deviceId, { start, end, simplify = true, epsilon_m = 1.0 } = {}) {
  const startTs = new Date(start).getTime()
  const endTs = new Date(end).getTime()
  const span = endTs - startTs
  const mock = MOCK_DEVICES.find(d => d.device_id === deviceId)
  if (!mock) {
    return { device_id: deviceId, start, end, points: [], stats: _emptyStats(span), stops: [] }
  }
  const template = mock.trajectoryTemplate || 'outdoor-loop'
  const points = _generateTemplate(template, mock, startTs, endTs)
  const stops = _detectStopsInPoints(points)
  const stats = _computeStats(points, span, stops)
  return { device_id: deviceId, start, end, points, stats, stops }
}

function _emptyStats(span) {
  return {
    total_distance_m: 0,
    total_duration_s: Math.floor(span / 1000),
    floor_switches: 0,
    area_dwell_top: [],
    avg_speed_mps: 0,
    max_speed_mps: 0,
  }
}

/**
 * 按模板生成 trajectory points.
 * 4 个模板对应 mock 4 个设备的演示场景, spec §4.2.
 */
function _generateTemplate(template, mock, startTs, endTs) {
  const span = endTs - startTs
  const N = 80  // 总点数
  const points = []

  if (template === 'outdoor-loop') {
    // 全程 outdoor, 在 mock.base 附近巡回 (圆形 radius ~80m)
    const cx = mock.base.lng, cy = mock.base.lat
    for (let i = 0; i < N; i++) {
      const ts = new Date(startTs + (span * i) / N).toISOString()
      const angle = (i / N) * Math.PI * 2
      points.push({
        ts,
        mode: 'outdoor',
        outdoor: {
          lng: cx + Math.cos(angle) * 0.0008,
          lat: cy + Math.sin(angle) * 0.0008,
        },
      })
    }
  } else if (template === 'out-in-out') {
    // outdoor 5min → indoor (area 8 floor 18) 长停 → outdoor 5min
    // 比例: outdoor 25% / indoor 50% / outdoor 25%
    const outdoorCx = mock.base.lng, outdoorCy = mock.base.lat
    for (let i = 0; i < N; i++) {
      const ts = new Date(startTs + (span * i) / N).toISOString()
      const t = i / N
      if (t < 0.25) {
        // outdoor 段 1: 向 area 8 走
        const p = t / 0.25
        points.push({
          ts,
          mode: 'outdoor',
          outdoor: {
            lng: outdoorCx + p * 0.0004,
            lat: outdoorCy - p * 0.0003,
          },
        })
      } else if (t < 0.75) {
        // indoor 段
        const p = (t - 0.25) / 0.5
        points.push({
          ts,
          mode: 'indoor',
          indoor: {
            area_id: 8, area_name: '测试区域',
            floor_id: 18, floor_label: 'Default1',
            x: 50 + p * 100,   // 50→150 m (264m 总宽)
            y: 40 + Math.sin(p * Math.PI * 2) * 20,  // 上下波动
          },
        })
      } else {
        // outdoor 段 2: 出来回程
        const p = (t - 0.75) / 0.25
        points.push({
          ts,
          mode: 'outdoor',
          outdoor: {
            lng: outdoorCx + 0.0004 - p * 0.0006,
            lat: outdoorCy - 0.0003 + p * 0.0005,
          },
        })
      }
    }
  } else if (template === 'indoor-cross-floor') {
    // 全程 indoor (area 8), 跨 3 楼层 (Default1 18 → Default2 19 → Default3 20)
    const floors = [
      { id: 18, label: 'Default1' },
      { id: 19, label: 'Default2' },
      { id: 20, label: 'Default3' },
    ]
    for (let i = 0; i < N; i++) {
      const ts = new Date(startTs + (span * i) / N).toISOString()
      const t = i / N
      const floorIdx = Math.min(2, Math.floor(t * 3))
      const fp = (t * 3) - floorIdx  // 0-1 within floor
      points.push({
        ts,
        mode: 'indoor',
        indoor: {
          area_id: 8, area_name: '测试区域',
          floor_id: floors[floorIdx].id,
          floor_label: floors[floorIdx].label,
          x: 80 + fp * 100,
          y: 50 + Math.cos(fp * Math.PI * 2) * 25,
        },
      })
    }
  } else if (template === 'long-dwell') {
    // outdoor 短(10%) → indoor 长停 (60%) → outdoor 短(30%)
    const outdoorCx = mock.base.lng || 121.3775
    const outdoorCy = mock.base.lat || 31.2780
    const dwellX = 140, dwellY = 90
    for (let i = 0; i < N; i++) {
      const ts = new Date(startTs + (span * i) / N).toISOString()
      const t = i / N
      if (t < 0.1) {
        const p = t / 0.1
        points.push({
          ts,
          mode: 'outdoor',
          outdoor: {
            lng: outdoorCx + p * 0.0002,
            lat: outdoorCy + p * 0.0001,
          },
        })
      } else if (t < 0.7) {
        // 长停: 几乎不动 + 微抖
        points.push({
          ts,
          mode: 'indoor',
          indoor: {
            area_id: 8, area_name: '测试区域',
            floor_id: 18, floor_label: 'Default1',
            x: dwellX + (Math.random() - 0.5) * 2,
            y: dwellY + (Math.random() - 0.5) * 2,
          },
        })
      } else {
        const p = (t - 0.7) / 0.3
        points.push({
          ts,
          mode: 'outdoor',
          outdoor: {
            lng: outdoorCx + 0.0002 + p * 0.0005,
            lat: outdoorCy + 0.0001 - p * 0.0002,
          },
        })
      }
    }
  }

  return points
}

/**
 * Mock 简化停留点检测: 找连续 ≥ 8 个点位置变化 <3m 的区段.
 * 真实 detection 在 trajectoryStats.js (客户端做), 此处 mock 内置避免空 stops 数组.
 */
function _detectStopsInPoints(points) {
  const stops = []
  let i = 0
  while (i < points.length) {
    if (points[i].mode !== 'indoor') { i++; continue }
    const startI = i
    let j = i + 1
    while (j < points.length && points[j].mode === 'indoor' &&
      Math.abs(points[j].indoor.x - points[startI].indoor.x) < 3 &&
      Math.abs(points[j].indoor.y - points[startI].indoor.y) < 3) {
      j++
    }
    if (j - startI >= 8) {
      stops.push({
        start_ts: points[startI].ts,
        end_ts: points[j - 1].ts,
        duration_s: Math.floor((new Date(points[j - 1].ts) - new Date(points[startI].ts)) / 1000),
        mode: 'indoor',
        indoor: { ...points[startI].indoor },
      })
    }
    i = j
  }
  return stops
}

/**
 * Mock 简化统计: 真实 stats 在 trajectoryStats.js 算, 这里给个粗略值.
 */
function _computeStats(points, span, stops) {
  // 总距离: outdoor 段 Haversine 逐对累加 (km/m), indoor 段 米坐标欧氏距离累加
  let total_distance_m = 0
  let max_speed = 0
  for (let i = 1; i < points.length; i++) {
    const p1 = points[i - 1], p2 = points[i]
    if (p1.mode !== p2.mode) continue
    let d = 0
    if (p1.mode === 'outdoor' && p1.outdoor && p2.outdoor) {
      d = _haversine(p1.outdoor, p2.outdoor)
    } else if (p1.mode === 'indoor' && p1.indoor && p2.indoor && p1.indoor.floor_id === p2.indoor.floor_id) {
      d = Math.hypot(p2.indoor.x - p1.indoor.x, p2.indoor.y - p1.indoor.y)
    }
    total_distance_m += d
    const dt = (new Date(p2.ts) - new Date(p1.ts)) / 1000
    if (dt > 0) max_speed = Math.max(max_speed, d / dt)
  }
  const total_duration_s = Math.floor(span / 1000)
  // 跨楼层
  let floor_switches = 0
  for (let i = 1; i < points.length; i++) {
    if (points[i - 1].mode === 'indoor' && points[i].mode === 'indoor'
      && points[i - 1].indoor.floor_id !== points[i].indoor.floor_id) {
      floor_switches++
    }
  }
  // 区域停留 (按 area_id 累计时长)
  const dwell = {}
  for (let i = 1; i < points.length; i++) {
    if (points[i].mode !== 'indoor') continue
    const aid = points[i].indoor.area_id
    const dt = (new Date(points[i].ts) - new Date(points[i - 1].ts)) / 1000
    dwell[aid] = (dwell[aid] || { area_id: aid, area_name: points[i].indoor.area_name, duration_s: 0 })
    dwell[aid].duration_s += dt
  }
  const area_dwell_top = Object.values(dwell).sort((a, b) => b.duration_s - a.duration_s).slice(0, 5)
  return {
    total_distance_m,
    total_duration_s,
    floor_switches,
    area_dwell_top,
    avg_speed_mps: total_duration_s ? total_distance_m / total_duration_s : 0,
    max_speed_mps: max_speed,
  }
}

function _haversine(a, b) {
  const R = 6371000  // 地球半径 m
  const dLat = (b.lat - a.lat) * Math.PI / 180
  const dLng = (b.lng - a.lng) * Math.PI / 180
  const A = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * Math.PI / 180) * Math.cos(b.lat * Math.PI / 180) * Math.sin(dLng / 2) ** 2
  return R * 2 * Math.atan2(Math.sqrt(A), Math.sqrt(1 - A))
}
```

- [ ] **Step 1.4: Edit — 新增 getTrajectoriesBatch 函数**

在 `getTrajectory` 函数之后(`async function getProjectStats(projectId)` 之前)插入:

old_string:
```js
/** 项目级统计 — 从 MOCK_DEVICES 派生, 避免硬编码不一致 */
async function getProjectStats(projectId) {
```

new_string:
```js
/**
 * Sprint 2A: 批量查询多目标 trajectory.
 * 走 Promise.all 并发拉, 等真后端 batch 端点落地无缝切.
 */
async function getTrajectoriesBatch(projectId, deviceIds, { start, end, simplify = true, epsilon_m = 1.0 } = {}) {
  const trajectories = await Promise.all(
    (deviceIds || []).map(id => getTrajectory(id, { start, end, simplify, epsilon_m }))
  )
  return { start, end, results: trajectories }
}

/** 项目级统计 — 从 MOCK_DEVICES 派生, 避免硬编码不一致 */
async function getProjectStats(projectId) {
```

- [ ] **Step 1.5: Edit — 加 getTrajectoriesBatch 到 export**

old_string:
```js
export const mockPositionsService = {
  getPosition,
  getSnapshot,
  streamPositions,
  getTrajectory,
  getProjectStats,
}
```

new_string:
```js
export const mockPositionsService = {
  getPosition,
  getSnapshot,
  streamPositions,
  getTrajectory,
  getTrajectoriesBatch,
  getProjectStats,
}
```

- [ ] **Step 1.6: 同步加 http.js 占位 (避免 http 模式切换时缺方法)**

修改 `frontend/src/services/positions/http.js`. 在 `async function getTrajectory(...)` 之后加:

old_string:
```js
async function getTrajectory(deviceId, params) {
  const qs = new URLSearchParams(params).toString()
  return api.get(`/api/devices/${deviceId}/trajectory?${qs}`)
}

async function getProjectStats(projectId) {
```

new_string:
```js
async function getTrajectory(deviceId, params) {
  const qs = new URLSearchParams(params).toString()
  return api.get(`/api/devices/${deviceId}/trajectory?${qs}`)
}

async function getTrajectoriesBatch(projectId, deviceIds, params) {
  // Sprint 2A: 占位 HTTP 实现, 阶段 2 后端落地后真实 endpoint /api/projects/<pid>/trajectories/batch
  const ids = (deviceIds || []).join(',')
  const qs = new URLSearchParams({ device_ids: ids, ...params }).toString()
  return api.get(`/api/projects/${projectId}/trajectories/batch?${qs}`)
}

async function getProjectStats(projectId) {
```

并把 `getTrajectoriesBatch` 加到 export:

old_string:
```js
export const httpPositionsService = {
  getPosition,
  getSnapshot,
  streamPositions,
  getTrajectory,
  getProjectStats,
}
```

new_string:
```js
export const httpPositionsService = {
  getPosition,
  getSnapshot,
  streamPositions,
  getTrajectory,
  getTrajectoriesBatch,
  getProjectStats,
}
```

- [ ] **Step 1.7: scp 到 host, docker cp 同步容器 (供 grep 调试)**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/services/positions/mock.js" root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/services/positions/mock.js
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/services/positions/http.js" root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/services/positions/http.js
ssh root@100.73.245.109 'docker cp /root/Netflex_claude/Netflex/frontend/src/services/positions/mock.js netflex-app:/app/frontend/src/services/positions/mock.js && docker cp /root/Netflex_claude/Netflex/frontend/src/services/positions/http.js netflex-app:/app/frontend/src/services/positions/http.js'
```

- [ ] **Step 1.8: 静态验证**

```bash
ssh root@100.73.245.109 'grep -n "trajectoryTemplate\|getTrajectoriesBatch\|_generateTemplate\|_detectStopsInPoints\|_computeStats\|_haversine" /root/Netflex_claude/Netflex/frontend/src/services/positions/mock.js | head -20'
```

Expected: 4 设备的 trajectoryTemplate + getTrajectoriesBatch export + 4 个 helper 函数都命中.

不要 git commit — 等所有 task 完成后用户授权.

---

## Task 2: douglasPeucker.js (轨迹抽稀算法)

**Files:**
- Create: `frontend/src/views/location-map/history/douglasPeucker.js`

- [ ] **Step 2.1: 新建 douglasPeucker.js**

文件: `frontend/src/views/location-map/history/douglasPeucker.js` (新建)

```js
/**
 * douglasPeucker.js — 轨迹抽稀算法.
 *
 * spec §2.6: outdoor 用 Haversine, indoor 用 (x,y) 米直接距离.
 *
 * 经典 Ramer-Douglas-Peucker:
 *   - 在 points[start..end] 中找到与 (start,end) 直线距离最远的点 farIdx
 *   - 若 farDist > epsilon: 递归处理 (start..farIdx) + (farIdx..end), 合并
 *   - 否则: 仅保留 start 和 end
 *
 * 性能: O(n log n) 平均, 最坏 O(n²) (退化为长链)
 */

const R = 6371000  // 地球半径 m

/**
 * 抽稀 outdoor 轨迹点.
 * @param {Array<{ts, mode, outdoor:{lng,lat}}>} points
 * @param {number} epsilonMeters
 */
export function simplifyOutdoor(points, epsilonMeters = 1.0) {
  if (!points || points.length < 3) return points || []
  return _rdpOutdoor(points, 0, points.length - 1, epsilonMeters)
}

function _rdpOutdoor(points, startIdx, endIdx, epsilon) {
  let farIdx = -1, farDist = 0
  for (let i = startIdx + 1; i < endIdx; i++) {
    const d = _perpDistOutdoor(points[i], points[startIdx], points[endIdx])
    if (d > farDist) { farDist = d; farIdx = i }
  }
  if (farDist > epsilon && farIdx >= 0) {
    const left = _rdpOutdoor(points, startIdx, farIdx, epsilon)
    const right = _rdpOutdoor(points, farIdx, endIdx, epsilon)
    return [...left, ...right.slice(1)]
  }
  return [points[startIdx], points[endIdx]]
}

function _perpDistOutdoor(p, a, b) {
  // 简化: 把经纬度转米平面 (近似), 再算点到线段距离
  // 地球小区域内 1° lat ≈ 111000m, 1° lng ≈ 111000 * cos(lat)
  const ax = a.outdoor.lng * 111000 * Math.cos(a.outdoor.lat * Math.PI / 180)
  const ay = a.outdoor.lat * 111000
  const bx = b.outdoor.lng * 111000 * Math.cos(a.outdoor.lat * Math.PI / 180)
  const by = b.outdoor.lat * 111000
  const px = p.outdoor.lng * 111000 * Math.cos(a.outdoor.lat * Math.PI / 180)
  const py = p.outdoor.lat * 111000
  return _pointToSegment(px, py, ax, ay, bx, by)
}

function _pointToSegment(px, py, ax, ay, bx, by) {
  const dx = bx - ax, dy = by - ay
  if (dx === 0 && dy === 0) return Math.hypot(px - ax, py - ay)
  const t = Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
  const cx = ax + t * dx, cy = ay + t * dy
  return Math.hypot(px - cx, py - cy)
}

/**
 * 抽稀 indoor 轨迹点 (米坐标直接欧氏).
 * @param {Array<{ts, mode, indoor:{x,y,floor_id}}>} points
 * @param {number} epsilonMeters
 */
export function simplifyIndoor(points, epsilonMeters = 1.0) {
  if (!points || points.length < 3) return points || []
  return _rdpIndoor(points, 0, points.length - 1, epsilonMeters)
}

function _rdpIndoor(points, startIdx, endIdx, epsilon) {
  let farIdx = -1, farDist = 0
  for (let i = startIdx + 1; i < endIdx; i++) {
    // 不同楼层不简化 (跨楼层段必须保留)
    if (points[i].indoor.floor_id !== points[startIdx].indoor.floor_id ||
        points[i].indoor.floor_id !== points[endIdx].indoor.floor_id) {
      farIdx = i; farDist = epsilon + 1; break
    }
    const d = _pointToSegment(
      points[i].indoor.x, points[i].indoor.y,
      points[startIdx].indoor.x, points[startIdx].indoor.y,
      points[endIdx].indoor.x, points[endIdx].indoor.y,
    )
    if (d > farDist) { farDist = d; farIdx = i }
  }
  if (farDist > epsilon && farIdx >= 0) {
    const left = _rdpIndoor(points, startIdx, farIdx, epsilon)
    const right = _rdpIndoor(points, farIdx, endIdx, epsilon)
    return [...left, ...right.slice(1)]
  }
  return [points[startIdx], points[endIdx]]
}

/**
 * 复合抽稀: 按 mode 分段 + 各段独立抽稀, 保留模式切换边界点.
 * @param {Array} points
 * @param {number} epsilonMeters
 * @returns {Array}
 */
export function simplifyTrajectory(points, epsilonMeters = 1.0) {
  if (!points || points.length < 3) return points || []
  const segments = []  // [{mode, points}]
  let curMode = points[0].mode
  let segStart = 0
  for (let i = 1; i < points.length; i++) {
    if (points[i].mode !== curMode) {
      segments.push({ mode: curMode, points: points.slice(segStart, i + 1) })  // 含交界点
      curMode = points[i].mode
      segStart = i
    }
  }
  segments.push({ mode: curMode, points: points.slice(segStart) })

  const simplified = []
  for (let i = 0; i < segments.length; i++) {
    const seg = segments[i]
    const result = seg.mode === 'outdoor' ? simplifyOutdoor(seg.points, epsilonMeters) : simplifyIndoor(seg.points, epsilonMeters)
    // 避免段间重复点
    if (i === 0) simplified.push(...result)
    else simplified.push(...result.slice(1))
  }
  return simplified
}
```

- [ ] **Step 2.2: 创建目录 + scp + docker cp**

```bash
ssh root@100.73.245.109 'mkdir -p /root/Netflex_claude/Netflex/frontend/src/views/location-map/history'
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/history/douglasPeucker.js" root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/history/douglasPeucker.js
ssh root@100.73.245.109 'docker exec netflex-app mkdir -p /app/frontend/src/views/location-map/history && docker cp /root/Netflex_claude/Netflex/frontend/src/views/location-map/history/douglasPeucker.js netflex-app:/app/frontend/src/views/location-map/history/douglasPeucker.js'
```

(注: 本地 Win mirror 也要先 `mkdir D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/history/` 再 Write 文件.)

- [ ] **Step 2.3: 静态验证 + 简单单测 (调试用)**

```bash
ssh root@100.73.245.109 'grep -n "^export" /root/Netflex_claude/Netflex/frontend/src/views/location-map/history/douglasPeucker.js'
```

Expected: 3 个 export — `simplifyOutdoor`, `simplifyIndoor`, `simplifyTrajectory`.

可选 node 测试 (本地无 vitest 环境):
```bash
ssh root@100.73.245.109 'docker exec netflex-app node -e "
const { simplifyOutdoor } = require(\"/app/frontend/src/views/location-map/history/douglasPeucker.js\")
console.log(\"Cannot directly run ES module via node CLI without setup. Skip.\")
"' 2>&1 | tail -3
```

(实际测试在 T9 整页运行时校验.)

---

## Task 3: trajectoryStats.js (距离/时长/速度/停留点检测)

**Files:**
- Create: `frontend/src/views/location-map/history/trajectoryStats.js`

- [ ] **Step 3.1: 新建 trajectoryStats.js**

文件: `frontend/src/views/location-map/history/trajectoryStats.js` (新建)

```js
/**
 * trajectoryStats.js — 轨迹统计 + 停留点检测.
 *
 * spec §4.5 + §2.5:
 *   - 总距离: outdoor Haversine + indoor (x,y) 米, 跨段不连
 *   - 总时长: end - start
 *   - 平均/最大速度: 段内 (相邻点距/时长)
 *   - 停留点: 连续 ≥ 5min 所有点位置在 < 5m radius (outdoor Haversine / indoor 米)
 *
 * Sprint 2A 不算: 楼层切换次数 / 区域停留 Top (留 Sprint 2B)
 */

const EARTH_R = 6371000

const STOP_DURATION_MS = 5 * 60 * 1000  // 5min
const STOP_RADIUS_M = 5

/**
 * 计算轨迹总距离 (米).
 */
export function totalDistance(points) {
  let d = 0
  for (let i = 1; i < points.length; i++) {
    const p1 = points[i - 1], p2 = points[i]
    if (p1.mode !== p2.mode) continue  // 跨段不连
    d += _pairDist(p1, p2)
  }
  return d
}

/**
 * 计算 avg/max 速度 (m/s).
 * 段内: 距/时长. 跨段: 跳过.
 */
export function speedStats(points) {
  let totalDist = 0, totalDt = 0, maxSpeed = 0
  for (let i = 1; i < points.length; i++) {
    const p1 = points[i - 1], p2 = points[i]
    if (p1.mode !== p2.mode) continue
    const d = _pairDist(p1, p2)
    const dt = (new Date(p2.ts) - new Date(p1.ts)) / 1000
    if (dt <= 0) continue
    totalDist += d
    totalDt += dt
    maxSpeed = Math.max(maxSpeed, d / dt)
  }
  return {
    avg_mps: totalDt ? totalDist / totalDt : 0,
    max_mps: maxSpeed,
  }
}

/**
 * 客户端停留点检测.
 * 用 sliding window: 找 ≥ STOP_DURATION_MS 跨度内, 所有点距首点 < STOP_RADIUS_M 的连续段.
 */
export function detectStops(points) {
  const stops = []
  let i = 0
  while (i < points.length) {
    const startP = points[i]
    let j = i + 1
    while (j < points.length) {
      // 跨段或跨楼层中断
      if (points[j].mode !== startP.mode) break
      if (startP.mode === 'indoor' && points[j].indoor.floor_id !== startP.indoor.floor_id) break
      const d = _pairDist(startP, points[j])
      if (d > STOP_RADIUS_M) break
      j++
    }
    const dur = j > i + 1 ? (new Date(points[j - 1].ts) - new Date(startP.ts)) : 0
    if (dur >= STOP_DURATION_MS) {
      const centroid = _centroid(points.slice(i, j))
      stops.push({
        start_ts: startP.ts,
        end_ts: points[j - 1].ts,
        duration_s: Math.floor(dur / 1000),
        mode: startP.mode,
        ...(startP.mode === 'outdoor'
          ? { outdoor: centroid }
          : { indoor: { ...startP.indoor, x: centroid.x, y: centroid.y } }
        ),
      })
      i = j
    } else {
      i++
    }
  }
  return stops
}

/**
 * 通用一对点距 (米).
 */
function _pairDist(p1, p2) {
  if (p1.mode === 'outdoor' && p1.outdoor && p2.outdoor) {
    return _haversine(p1.outdoor, p2.outdoor)
  }
  if (p1.mode === 'indoor' && p1.indoor && p2.indoor) {
    if (p1.indoor.floor_id !== p2.indoor.floor_id) return 0  // 跨楼层不算水平距
    return Math.hypot(p2.indoor.x - p1.indoor.x, p2.indoor.y - p1.indoor.y)
  }
  return 0
}

function _haversine(a, b) {
  const dLat = (b.lat - a.lat) * Math.PI / 180
  const dLng = (b.lng - a.lng) * Math.PI / 180
  const A = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * Math.PI / 180) * Math.cos(b.lat * Math.PI / 180) * Math.sin(dLng / 2) ** 2
  return EARTH_R * 2 * Math.atan2(Math.sqrt(A), Math.sqrt(1 - A))
}

function _centroid(group) {
  const mode = group[0].mode
  if (mode === 'outdoor') {
    let lng = 0, lat = 0
    for (const p of group) { lng += p.outdoor.lng; lat += p.outdoor.lat }
    return { lng: lng / group.length, lat: lat / group.length }
  }
  let x = 0, y = 0
  for (const p of group) { x += p.indoor.x; y += p.indoor.y }
  return { x: x / group.length, y: y / group.length }
}

/**
 * 一站式: 给 trajectory points 返回完整 stats + stops (Sprint 2A 客户端算).
 * 若 mock 已带 stats/stops, 调用方可优先用 mock 的, 此 helper 是兜底.
 */
export function computeFullStats(points, queryStartTs, queryEndTs) {
  const totalDist = totalDistance(points)
  const speed = speedStats(points)
  const stops = detectStops(points)
  return {
    total_distance_m: totalDist,
    total_duration_s: Math.floor((queryEndTs - queryStartTs) / 1000),
    floor_switches: 0,    // Sprint 2B 计算
    area_dwell_top: [],   // Sprint 2B 计算
    avg_speed_mps: speed.avg_mps,
    max_speed_mps: speed.max_mps,
    _stops: stops,
  }
}
```

- [ ] **Step 3.2: scp + docker cp**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/history/trajectoryStats.js" root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/history/trajectoryStats.js
ssh root@100.73.245.109 'docker cp /root/Netflex_claude/Netflex/frontend/src/views/location-map/history/trajectoryStats.js netflex-app:/app/frontend/src/views/location-map/history/trajectoryStats.js'
```

- [ ] **Step 3.3: 静态验证**

```bash
ssh root@100.73.245.109 'grep -n "^export" /root/Netflex_claude/Netflex/frontend/src/views/location-map/history/trajectoryStats.js'
```

Expected: 4 export — `totalDistance`, `speedStats`, `detectStops`, `computeFullStats`.

---

## Task 4: trajectoryRenderer.js (AMap.Polyline 分段 + 当前 marker)

**Files:**
- Create: `frontend/src/views/location-map/history/trajectoryRenderer.js`

- [ ] **Step 4.1: 新建 trajectoryRenderer.js**

文件: `frontend/src/views/location-map/history/trajectoryRenderer.js` (新建)

```js
/**
 * trajectoryRenderer.js — 历史轨迹 AMap 渲染器.
 *
 * spec §2.4:
 *   - 每个 device 一组 AMap.Polyline 分段 (按时间切片, ~10 点一段)
 *     - 已播段: strokeOpacity=1.0 实线 (color = device.color)
 *     - 未播段: strokeOpacity=0.3 虚线 strokeStyle='dashed'
 *   - 停留点: AMap.CircleMarker (固定 px) + duration label
 *   - 当前位置 marker: createMarkerEl(device, status='online', selected=true, isPrimary=true) + 颜色环重写为 device.color
 *
 * API:
 *   createTrajectoryRenderer(map) → { setTrajectories, setPlaybackProgress, destroy }
 *
 * indoor 段 (Sprint 2A) 跳过渲染 (mode==='indoor' 的点不画 polyline 也不放 marker).
 */

import { createMarkerEl } from '../realtime/markerRenderer'

const SEG_SIZE = 8  // 每段 N 个点 (越小色块越细致 / 性能越差)

export function createTrajectoryRenderer(map) {
  /** @type {Map<number, {color, points, polylines, stops, marker, stopMarkers}>} */
  const devices = new globalThis.Map()
  let currentPlaybackTs = 0

  function setTrajectories(trajectoriesByDevice) {
    // trajectoriesByDevice: Map<deviceId, { device_id, color, points, stops, _device }>
    // 清旧
    clear()
    for (const [deviceId, t] of trajectoriesByDevice) {
      _setOne(deviceId, t)
    }
    setPlaybackProgress(currentPlaybackTs)
  }

  function _setOne(deviceId, t) {
    const polylines = _buildPolylines(t.points, t.color)
    polylines.forEach(p => map.add(p))
    const stopMarkers = _buildStopMarkers(t.stops || [])
    stopMarkers.forEach(s => map.add(s))
    const marker = _buildCurrentMarker(t._device, t.color)
    if (marker) map.add(marker)
    devices.set(deviceId, { ...t, polylines, stopMarkers, marker })
  }

  /**
   * 按时间切片切成 N 段 polyline. 每段一个 AMap.Polyline.
   * indoor 段跳过 (Sprint 2A).
   */
  function _buildPolylines(points, color) {
    const segments = []
    const outdoorOnly = points.filter(p => p.mode === 'outdoor' && p.outdoor)
    for (let i = 0; i < outdoorOnly.length; i += SEG_SIZE) {
      const segPoints = outdoorOnly.slice(i, Math.min(i + SEG_SIZE + 1, outdoorOnly.length))  // 多 1 个点保段间连续
      if (segPoints.length < 2) break
      const path = segPoints.map(p => [p.outdoor.lng, p.outdoor.lat])
      const startTs = new Date(segPoints[0].ts).getTime()
      const endTs = new Date(segPoints[segPoints.length - 1].ts).getTime()
      const poly = new window.AMap.Polyline({
        path,
        strokeColor: color,
        strokeWeight: 4,
        strokeOpacity: 0.3,        // 默认未播
        strokeStyle: 'dashed',
        zIndex: 80,
        extData: { startTs, endTs },
      })
      segments.push(poly)
    }
    return segments
  }

  /**
   * AMap.CircleMarker (锚定 lng/lat, 固定 px 半径).
   */
  function _buildStopMarkers(stops) {
    const list = []
    for (const stop of stops) {
      if (stop.mode !== 'outdoor' || !stop.outdoor) continue  // Sprint 2A 仅 outdoor 停留点
      const cm = new window.AMap.CircleMarker({
        center: [stop.outdoor.lng, stop.outdoor.lat],
        radius: 14,
        strokeColor: '#f59e0b',
        strokeWeight: 2,
        fillColor: '#fef3c7',
        fillOpacity: 0.8,
        zIndex: 60,
        extData: { stop },
      })
      list.push(cm)
      // 时长 label (小数字 marker 叠在上面)
      const div = document.createElement('div')
      div.style.cssText = 'background:#f59e0b; color:#fff; font-size:10px; padding:1px 5px; border-radius:8px; font-weight:600; pointer-events:none;'
      div.textContent = `${Math.floor(stop.duration_s / 60)}m`
      const labelMk = new window.AMap.Marker({
        position: [stop.outdoor.lng, stop.outdoor.lat],
        content: div,
        offset: new window.AMap.Pixel(-12, 8),
        zIndex: 70,
      })
      list.push(labelMk)
    }
    return list
  }

  function _buildCurrentMarker(device, color) {
    if (!device) return null
    const el = createMarkerEl({ device, status: 'online', selected: true, isPrimary: true, stale: false })
    // 覆盖 status ring + track ring 颜色为 device.color
    const sr = el.querySelector('.rt-marker__status-ring')
    const tr = el.querySelector('.rt-marker__track-ring')
    if (sr) sr.style.borderColor = color
    if (tr) { tr.style.borderColor = color; tr.style.boxShadow = `inset 0 0 0 2px #fff` }
    return new window.AMap.Marker({
      position: [0, 0],  // 占位, setPlaybackProgress 内更新
      content: el,
      offset: new window.AMap.Pixel(-14, -28),
      zIndex: 200,
      extData: { device_id: device.device_id, color },
    })
  }

  /**
   * 按 currentTs 调整: 每条 polyline 的 opacity/style + 当前 marker 位置.
   */
  function setPlaybackProgress(playbackTs) {
    currentPlaybackTs = playbackTs
    for (const [, d] of devices) {
      // polyline opacity
      for (const poly of d.polylines) {
        const ext = poly.getExtData()
        if (ext.endTs <= playbackTs) {
          poly.setOptions({ strokeOpacity: 1.0, strokeStyle: 'solid' })
        } else if (ext.startTs >= playbackTs) {
          poly.setOptions({ strokeOpacity: 0.3, strokeStyle: 'dashed' })
        } else {
          // 段内插值 — 简化: 整段实线显示, 不分割
          poly.setOptions({ strokeOpacity: 0.8, strokeStyle: 'solid' })
        }
      }
      // 当前 marker 位置插值
      _updateCurrentMarker(d, playbackTs)
    }
  }

  function _updateCurrentMarker(d, ts) {
    if (!d.marker || !d.points || !d.points.length) return
    // 找最近的两个 outdoor 点夹住 ts (indoor 段 hide)
    const points = d.points
    let prev = null, next = null
    for (let i = 0; i < points.length; i++) {
      const pTs = new Date(points[i].ts).getTime()
      if (pTs <= ts) prev = points[i]
      else { next = points[i]; break }
    }
    if (!prev) {
      d.marker.hide?.()
      return
    }
    if (prev.mode !== 'outdoor') {
      // indoor 段 → Sprint 2A 不渲染
      d.marker.hide?.()
      return
    }
    let position
    if (next && next.mode === 'outdoor') {
      const t1 = new Date(prev.ts).getTime(), t2 = new Date(next.ts).getTime()
      const r = t2 > t1 ? (ts - t1) / (t2 - t1) : 0
      position = [
        prev.outdoor.lng + (next.outdoor.lng - prev.outdoor.lng) * r,
        prev.outdoor.lat + (next.outdoor.lat - prev.outdoor.lat) * r,
      ]
    } else {
      position = [prev.outdoor.lng, prev.outdoor.lat]
    }
    d.marker.setPosition(position)
    d.marker.show?.()
  }

  function clear() {
    for (const [, d] of devices) {
      d.polylines?.forEach(p => map.remove(p))
      d.stopMarkers?.forEach(s => map.remove(s))
      if (d.marker) map.remove(d.marker)
    }
    devices.clear()
  }

  function destroy() {
    clear()
  }

  return { setTrajectories, setPlaybackProgress, destroy }
}
```

- [ ] **Step 4.2: scp + docker cp**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/history/trajectoryRenderer.js" root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/history/trajectoryRenderer.js
ssh root@100.73.245.109 'docker cp /root/Netflex_claude/Netflex/frontend/src/views/location-map/history/trajectoryRenderer.js netflex-app:/app/frontend/src/views/location-map/history/trajectoryRenderer.js'
```

- [ ] **Step 4.3: 静态验证**

```bash
ssh root@100.73.245.109 'grep -n "createTrajectoryRenderer\|setTrajectories\|setPlaybackProgress\|^export\|import.*markerRenderer" /root/Netflex_claude/Netflex/frontend/src/views/location-map/history/trajectoryRenderer.js'
```

Expected: 1 export `createTrajectoryRenderer` + markerRenderer 跨目录 import (`'../realtime/markerRenderer'`).

---

## Task 5: TrajectoryQueryBar.vue (顶部查询条)

**Files:**
- Create: `frontend/src/views/location-map/components/TrajectoryQueryBar.vue`

- [ ] **Step 5.1: 新建 TrajectoryQueryBar.vue**

文件: `frontend/src/views/location-map/components/TrajectoryQueryBar.vue` (新建)

```vue
<!--
  TrajectoryQueryBar.vue — 历史轨迹顶部查询条.
  spec §2.3

  Props:
    selectedDeviceIds: number[]                  受控目标 ≤3
    timeRange: { mode, preset?, start?, end? }   受控时间范围
    devices: Array<Device>                        全设备列表 (供"+"按钮搜索, 名称解析)

  Emits:
    update:selectedDeviceIds (ids)
    update:timeRange (range)
    query  ()                                     用户点查询按钮
-->
<template>
  <div class="trajectory-query-bar">
    <div class="qb-section qb-targets">
      <label class="qb-label">目标:</label>
      <div class="qb-chips">
        <span v-for="id in selectedDeviceIds" :key="id" class="qb-chip">
          <span class="qb-chip-name">{{ deviceName(id) }}</span>
          <button class="qb-chip-x" @click="removeTarget(id)" title="移除">×</button>
        </span>
        <button class="qb-add" v-if="selectedDeviceIds.length < 3" @click="addOpen = !addOpen">+ 添加</button>
        <small v-else class="qb-full">已达 3 个上限</small>
        <div v-if="addOpen" class="qb-add-dropdown" @click.stop>
          <input v-model="addSearch" placeholder="搜索设备..." class="qb-add-search" />
          <ul class="qb-add-list">
            <li v-for="d in addCandidates" :key="d.device_id" @click="addTarget(d.device_id)">
              {{ d.name }} <small>{{ d.device_code }}</small>
            </li>
            <li v-if="!addCandidates.length" class="qb-add-empty">无匹配</li>
          </ul>
        </div>
      </div>
    </div>

    <div class="qb-section qb-time">
      <label class="qb-label">时间:</label>
      <div class="qb-presets">
        <button v-for="p in PRESETS" :key="p.value"
                class="qb-preset"
                :class="{ active: timeRange.mode === 'preset' && timeRange.preset === p.value }"
                @click="selectPreset(p.value)">{{ p.label }}</button>
        <button class="qb-preset" :class="{ active: timeRange.mode === 'custom' }" @click="customOpen = !customOpen">自定义</button>
      </div>
      <div v-if="customOpen" class="qb-custom">
        <input type="datetime-local" v-model="customStart" />
        <span>—</span>
        <input type="datetime-local" v-model="customEnd" />
        <button class="qb-custom-apply" @click="applyCustom">应用</button>
      </div>
    </div>

    <button class="qb-go" :disabled="!canQuery" @click="$emit('query')">查询</button>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'

const props = defineProps({
  selectedDeviceIds: { type: Array, default: () => [] },
  timeRange: { type: Object, default: () => ({ mode: 'preset', preset: '24h' }) },
  devices: { type: Array, default: () => [] },
})

const emit = defineEmits(['update:selectedDeviceIds', 'update:timeRange', 'query'])

const PRESETS = [
  { value: '1h', label: '近 1h' },
  { value: '6h', label: '近 6h' },
  { value: '24h', label: '近 24h' },
  { value: '7d', label: '近 7d' },
]

const addOpen = ref(false)
const addSearch = ref('')
const customOpen = ref(false)
const customStart = ref('')
const customEnd = ref('')

const deviceMap = computed(() => {
  const m = new globalThis.Map()
  for (const d of props.devices) m.set(d.device_id, d)
  return m
})

function deviceName(id) {
  return deviceMap.value.get(id)?.name || `设备 ${id}`
}

const addCandidates = computed(() => {
  const q = addSearch.value.trim().toLowerCase()
  return props.devices.filter(d => {
    if (props.selectedDeviceIds.includes(d.device_id)) return false
    if (!q) return true
    return (`${d.name || ''} ${d.device_code || ''}`).toLowerCase().includes(q)
  }).slice(0, 20)
})

function addTarget(id) {
  if (props.selectedDeviceIds.length >= 3) return
  emit('update:selectedDeviceIds', [...props.selectedDeviceIds, id])
  addOpen.value = false
  addSearch.value = ''
}

function removeTarget(id) {
  emit('update:selectedDeviceIds', props.selectedDeviceIds.filter(x => x !== id))
}

function selectPreset(preset) {
  emit('update:timeRange', { mode: 'preset', preset })
  customOpen.value = false
}

function applyCustom() {
  if (!customStart.value || !customEnd.value) return
  emit('update:timeRange', {
    mode: 'custom',
    start: new Date(customStart.value).toISOString(),
    end: new Date(customEnd.value).toISOString(),
  })
  customOpen.value = false
}

const canQuery = computed(() => props.selectedDeviceIds.length > 0 && props.timeRange?.mode)
</script>

<style scoped>
.trajectory-query-bar {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 8px 16px;
  background: #fff;
  border-bottom: 1px solid #e5e7eb;
  font-size: 13px;
  position: relative;
}

.qb-section { display: inline-flex; align-items: center; gap: 8px; position: relative; }
.qb-label { color: #6b7280; font-size: 12px; }

.qb-chips { display: inline-flex; gap: 4px; align-items: center; }
.qb-chip {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 4px 8px; background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 4px;
  font-size: 12px; color: #1e40af;
}
.qb-chip-x {
  border: 0; background: transparent; color: #1e40af; cursor: pointer; font-size: 14px;
  padding: 0 2px;
}
.qb-add {
  padding: 4px 10px; border: 1px dashed #93c5fd; background: #fff; color: #2563eb;
  border-radius: 4px; cursor: pointer; font-size: 12px;
}
.qb-full { color: #9ca3af; font-size: 11px; }
.qb-add-dropdown {
  position: absolute; top: 38px; left: 60px;
  width: 240px; background: #fff; border: 1px solid #e5e7eb; border-radius: 6px;
  box-shadow: 0 4px 12px rgba(0,0,0,0.1); z-index: 50;
}
.qb-add-search {
  width: 100%; padding: 6px 10px; border: 0; border-bottom: 1px solid #f3f4f6;
  font-size: 13px; box-sizing: border-box;
}
.qb-add-list { list-style: none; margin: 0; padding: 4px 0; max-height: 240px; overflow-y: auto; }
.qb-add-list li {
  padding: 6px 12px; cursor: pointer; font-size: 13px;
}
.qb-add-list li:hover { background: #f3f4f6; }
.qb-add-list li small { color: #9ca3af; font-size: 11px; margin-left: 6px; }
.qb-add-empty { color: #9ca3af; text-align: center; cursor: default; }

.qb-presets { display: inline-flex; gap: 4px; }
.qb-preset {
  padding: 4px 10px; border: 1px solid #d1d5db; background: #fff; border-radius: 4px;
  font-size: 12px; cursor: pointer;
}
.qb-preset.active { background: #2563eb; color: #fff; border-color: #2563eb; }
.qb-custom {
  display: inline-flex; gap: 4px; align-items: center; margin-left: 8px;
}
.qb-custom input { font-size: 12px; padding: 3px 6px; border: 1px solid #d1d5db; border-radius: 4px; }
.qb-custom-apply {
  padding: 4px 10px; background: #10b981; color: #fff; border: 0; border-radius: 4px;
  cursor: pointer; font-size: 12px;
}

.qb-go {
  margin-left: auto;
  padding: 6px 18px; background: #2563eb; color: #fff; border: 0; border-radius: 6px;
  font-size: 13px; cursor: pointer;
}
.qb-go:disabled { background: #d1d5db; cursor: not-allowed; }
</style>
```

- [ ] **Step 5.2: scp + docker cp**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/TrajectoryQueryBar.vue" root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/components/TrajectoryQueryBar.vue
ssh root@100.73.245.109 'docker cp /root/Netflex_claude/Netflex/frontend/src/views/location-map/components/TrajectoryQueryBar.vue netflex-app:/app/frontend/src/views/location-map/components/TrajectoryQueryBar.vue'
```

- [ ] **Step 5.3: 静态验证**

```bash
ssh root@100.73.245.109 'grep -n "trajectory-query-bar\|update:selectedDeviceIds\|update:timeRange\|@query\|PRESETS" /root/Netflex_claude/Netflex/frontend/src/views/location-map/components/TrajectoryQueryBar.vue | head -10'
```

Expected: emit 命名命中.

---

## Task 6: TrajectoryPlayer.vue (底部回放控件)

**Files:**
- Create: `frontend/src/views/location-map/components/TrajectoryPlayer.vue`

- [ ] **Step 6.1: 新建 TrajectoryPlayer.vue**

文件: `frontend/src/views/location-map/components/TrajectoryPlayer.vue` (新建)

```vue
<!--
  TrajectoryPlayer.vue — 底部回放控件 dock.
  spec §2.7

  Props:
    startTs:        number(ms)
    endTs:          number(ms)
    currentTs:      number(ms)  受控
    playing:        boolean     受控
    speed:          0.5|1|2|4|8 受控
    indoorSegments: Array<{start_ts, end_ts}>   时间轴灰条 (Sprint 2A 标识 indoor 段)

  Emits:
    update:currentTs   (ts)
    update:playing     (bool)
    update:speed       (speed)
    frame:prev   ()
    frame:next   ()
-->
<template>
  <div class="trajectory-player">
    <button class="tp-play" @click="$emit('update:playing', !playing)" :title="playing ? '暂停' : '播放'">
      <span v-if="!playing">▶</span>
      <span v-else>❚❚</span>
    </button>

    <div class="tp-speeds">
      <button v-for="s in SPEEDS" :key="s"
              class="tp-speed"
              :class="{ active: speed === s }"
              @click="$emit('update:speed', s)">{{ s }}x</button>
    </div>

    <div class="tp-track" ref="trackEl" @click="onTrackClick" @mousemove="onHover" @mouseleave="hoverTs = 0">
      <!-- 时间轴底色 -->
      <div class="tp-track-bg"></div>
      <!-- 已播部分 -->
      <div class="tp-track-played" :style="{ width: progressPct + '%' }"></div>
      <!-- indoor 灰条覆盖 (Sprint 2A) -->
      <div
        v-for="seg in indoorBars"
        :key="seg.key"
        class="tp-track-indoor"
        :style="{ left: seg.leftPct + '%', width: seg.widthPct + '%' }"
        title="indoor 段 (Sprint 2B 渲染)"
      ></div>
      <!-- 播放头 -->
      <div class="tp-track-head" :style="{ left: progressPct + '%' }"></div>
      <!-- hover tooltip -->
      <div v-if="hoverTs" class="tp-hover-tip" :style="{ left: hoverLeftPct + '%' }">{{ fmtTime(hoverTs) }}</div>
    </div>

    <div class="tp-time">{{ fmtTime(currentTs) }} <small>/ {{ fmtTime(endTs) }}</small></div>

    <div class="tp-frame">
      <button class="tp-frame-btn" @click="$emit('frame:prev')" title="上一帧">⋘</button>
      <button class="tp-frame-btn" @click="$emit('frame:next')" title="下一帧">⋙</button>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  startTs: { type: Number, default: 0 },
  endTs: { type: Number, default: 0 },
  currentTs: { type: Number, default: 0 },
  playing: { type: Boolean, default: false },
  speed: { type: Number, default: 1 },
  indoorSegments: { type: Array, default: () => [] },
})

const emit = defineEmits(['update:currentTs', 'update:playing', 'update:speed', 'frame:prev', 'frame:next'])

const SPEEDS = [0.5, 1, 2, 4, 8]
const trackEl = ref(null)
const hoverTs = ref(0)
const hoverLeftPct = ref(0)

const totalSpan = computed(() => Math.max(0, props.endTs - props.startTs))
const progressPct = computed(() => totalSpan.value ? Math.max(0, Math.min(100, ((props.currentTs - props.startTs) / totalSpan.value) * 100)) : 0)

const indoorBars = computed(() => {
  if (!totalSpan.value) return []
  return props.indoorSegments.map((s, i) => {
    const left = ((s.start_ts - props.startTs) / totalSpan.value) * 100
    const width = ((s.end_ts - s.start_ts) / totalSpan.value) * 100
    return { key: `${s.start_ts}-${i}`, leftPct: Math.max(0, left), widthPct: Math.min(100 - left, width) }
  })
})

function onTrackClick(e) {
  if (!trackEl.value || !totalSpan.value) return
  const rect = trackEl.value.getBoundingClientRect()
  const r = (e.clientX - rect.left) / rect.width
  const ts = props.startTs + r * totalSpan.value
  emit('update:currentTs', ts)
}

function onHover(e) {
  if (!trackEl.value || !totalSpan.value) return
  const rect = trackEl.value.getBoundingClientRect()
  const r = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width))
  hoverTs.value = props.startTs + r * totalSpan.value
  hoverLeftPct.value = r * 100
}

function fmtTime(ts) {
  if (!ts) return '--:--:--'
  const d = new Date(ts)
  const h = String(d.getHours()).padStart(2, '0')
  const m = String(d.getMinutes()).padStart(2, '0')
  const s = String(d.getSeconds()).padStart(2, '0')
  return `${h}:${m}:${s}`
}
</script>

<style scoped>
.trajectory-player {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 16px;
  background: #fff;
  border-top: 1px solid #e5e7eb;
  box-shadow: 0 -2px 8px rgba(0,0,0,0.04);
  font-size: 12px;
}

.tp-play {
  width: 36px; height: 36px;
  border-radius: 50%; border: 0;
  background: #2563eb; color: #fff; cursor: pointer;
  font-size: 14px; flex-shrink: 0;
}

.tp-speeds { display: inline-flex; gap: 2px; background: #f3f4f6; border-radius: 4px; padding: 2px; }
.tp-speed {
  padding: 4px 8px; border: 0; background: transparent; cursor: pointer; font-size: 11px;
  color: #4b5563; border-radius: 3px;
}
.tp-speed.active { background: #fff; color: #2563eb; font-weight: 600; box-shadow: 0 1px 2px rgba(0,0,0,0.06); }

.tp-track {
  flex: 1; height: 22px; position: relative; cursor: pointer;
  display: flex; align-items: center;
}
.tp-track-bg {
  position: absolute; left: 0; right: 0; top: 50%; transform: translateY(-50%);
  height: 6px; background: #e5e7eb; border-radius: 3px;
}
.tp-track-played {
  position: absolute; left: 0; top: 50%; transform: translateY(-50%);
  height: 6px; background: #2563eb; border-radius: 3px; transition: width 0.05s linear;
}
.tp-track-indoor {
  position: absolute; top: 50%; transform: translateY(-50%);
  height: 6px; background: repeating-linear-gradient(45deg, #9ca3af, #9ca3af 3px, #d1d5db 3px, #d1d5db 6px);
  border-radius: 3px; opacity: 0.7;
}
.tp-track-head {
  position: absolute; top: 50%; transform: translate(-50%, -50%);
  width: 14px; height: 14px; border-radius: 50%; background: #2563eb;
  border: 2px solid #fff; box-shadow: 0 0 0 1px #2563eb;
}
.tp-hover-tip {
  position: absolute; bottom: 24px; transform: translateX(-50%);
  padding: 2px 6px; background: rgba(17,24,39,0.9); color: #fff;
  font-size: 10px; border-radius: 3px; pointer-events: none; white-space: nowrap;
}

.tp-time { font-family: monospace; color: #1f2937; font-size: 13px; min-width: 90px; }
.tp-time small { color: #9ca3af; font-size: 11px; }

.tp-frame { display: inline-flex; gap: 2px; }
.tp-frame-btn {
  width: 28px; height: 28px; border: 1px solid #d1d5db; background: #fff;
  border-radius: 4px; cursor: pointer; font-size: 14px;
}
.tp-frame-btn:hover { background: #f3f4f6; }
</style>
```

- [ ] **Step 6.2: scp + docker cp**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/TrajectoryPlayer.vue" root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/components/TrajectoryPlayer.vue
ssh root@100.73.245.109 'docker cp /root/Netflex_claude/Netflex/frontend/src/views/location-map/components/TrajectoryPlayer.vue netflex-app:/app/frontend/src/views/location-map/components/TrajectoryPlayer.vue'
```

- [ ] **Step 6.3: 静态验证**

```bash
ssh root@100.73.245.109 'grep -n "trajectory-player\|update:currentTs\|update:playing\|frame:prev\|frame:next\|SPEEDS" /root/Netflex_claude/Netflex/frontend/src/views/location-map/components/TrajectoryPlayer.vue | head -10'
```

Expected: emits + SPEEDS const 都命中.

---

## Task 7: TrajectoryStatsCard.vue (右侧统计面板)

**Files:**
- Create: `frontend/src/views/location-map/components/TrajectoryStatsCard.vue`

- [ ] **Step 7.1: 新建 TrajectoryStatsCard.vue**

文件: `frontend/src/views/location-map/components/TrajectoryStatsCard.vue` (新建)

```vue
<!--
  TrajectoryStatsCard.vue — 右侧统计 + 多目标 tabs.
  spec §2.8

  Props:
    trajectories: Map<deviceId, { device_id, color, points, stats, stops, _device }>
    activeId:     number | null              当前 tab 选中的 device_id
    mode:         'outdoor' (Sprint 2A) — Sprint 2B 加 indoor 段统计

  Emits:
    update:activeId  (id)
-->
<template>
  <aside class="trajectory-stats-card">
    <header class="tsc-tabs">
      <button v-for="t in tabs" :key="t.id"
              class="tsc-tab"
              :class="{ active: t.id === activeId }"
              @click="$emit('update:activeId', t.id)">
        <span class="tsc-tab-dot" :style="{ background: t.color }"></span>
        {{ t.name }}
      </button>
    </header>

    <div v-if="active" class="tsc-body">
      <div class="row">
        <div class="row__label">总距离</div>
        <div class="row__value">{{ fmtDist(active.stats?.total_distance_m) }}</div>
      </div>
      <div class="row">
        <div class="row__label">总时长</div>
        <div class="row__value">{{ fmtDuration(active.stats?.total_duration_s) }}</div>
      </div>
      <div class="row">
        <div class="row__label">平均速度</div>
        <div class="row__value">{{ fmtSpeed(active.stats?.avg_speed_mps) }}</div>
      </div>
      <div class="row">
        <div class="row__label">最大速度</div>
        <div class="row__value">{{ fmtSpeed(active.stats?.max_speed_mps) }}</div>
      </div>
      <div class="row">
        <div class="row__label">停留点</div>
        <div class="row__value">{{ active.stops?.length || 0 }} 处</div>
      </div>

      <details v-if="active.stops?.length" class="stops">
        <summary>停留点详情 (前 5)</summary>
        <ul class="stops-list">
          <li v-for="(s, i) in active.stops.slice(0, 5)" :key="i" class="stops-item">
            <span class="stops-dur">{{ Math.floor((s.duration_s || 0) / 60) }}min</span>
            <span class="stops-loc">
              <template v-if="s.mode === 'outdoor' && s.outdoor">
                <code>{{ s.outdoor.lng.toFixed(5) }}, {{ s.outdoor.lat.toFixed(5) }}</code>
              </template>
              <template v-else-if="s.mode === 'indoor' && s.indoor">
                {{ s.indoor.area_name }} / {{ s.indoor.floor_label }}
              </template>
            </span>
          </li>
        </ul>
      </details>

      <small v-if="mode === 'outdoor'" class="tsc-note">
        Sprint 2A: 楼层切换 / 区域停留 Top 留 Sprint 2B 补
      </small>
    </div>
    <div v-else class="tsc-empty">选目标查看统计</div>
  </aside>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  trajectories: { type: Object, default: () => new globalThis.Map() },
  activeId: { type: Number, default: null },
  mode: { type: String, default: 'outdoor' },
})

defineEmits(['update:activeId'])

const tabs = computed(() => {
  const arr = []
  for (const [id, t] of props.trajectories) {
    arr.push({ id, color: t.color, name: t._device?.name || `设备 ${id}` })
  }
  return arr
})

const active = computed(() => props.trajectories.get(props.activeId))

function fmtDist(m) {
  if (m == null) return '-'
  if (m >= 1000) return `${(m / 1000).toFixed(2)} km`
  return `${Math.round(m)} m`
}
function fmtDuration(s) {
  if (s == null) return '-'
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  const ss = Math.floor(s % 60)
  return `${String(h).padStart(2,'0')}:${String(m).padStart(2,'0')}:${String(ss).padStart(2,'0')}`
}
function fmtSpeed(mps) {
  if (mps == null) return '-'
  return `${mps.toFixed(2)} m/s`
}
</script>

<style scoped>
.trajectory-stats-card {
  width: 320px;
  background: #fff;
  border-left: 1px solid #e5e7eb;
  display: flex; flex-direction: column;
  flex-shrink: 0;
}

.tsc-tabs {
  display: flex; gap: 4px;
  padding: 8px; border-bottom: 1px solid #e5e7eb;
  overflow-x: auto;
}
.tsc-tab {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 6px 10px; border: 1px solid #e5e7eb; background: #f9fafb;
  border-radius: 4px; cursor: pointer; font-size: 12px;
  white-space: nowrap;
}
.tsc-tab.active { background: #fff; color: #1f2937; border-color: #2563eb; box-shadow: 0 0 0 1px #2563eb; }
.tsc-tab-dot { width: 8px; height: 8px; border-radius: 50%; }

.tsc-body { padding: 12px 16px; flex: 1; overflow-y: auto; font-size: 13px; }
.row { display: flex; padding: 8px 0; border-bottom: 1px solid #f3f4f6; }
.row__label { width: 80px; color: #6b7280; font-size: 12px; }
.row__value { flex: 1; color: #1f2937; }

.stops { margin-top: 12px; }
.stops summary { cursor: pointer; color: #6b7280; font-size: 12px; padding: 6px 0; }
.stops-list { list-style: none; margin: 0; padding: 0; }
.stops-item { display: flex; gap: 8px; padding: 4px 0; font-size: 12px; }
.stops-dur { color: #d97706; font-weight: 600; min-width: 50px; }
.stops-loc { color: #4b5563; font-size: 11px; }
.stops-loc code { font-family: monospace; font-size: 11px; }

.tsc-note {
  display: block; margin-top: 16px; padding: 8px;
  background: #fff7ed; color: #c2410c; font-size: 11px; border-radius: 4px;
}

.tsc-empty {
  flex: 1; display: flex; align-items: center; justify-content: center;
  color: #9ca3af; font-size: 13px;
}
</style>
```

- [ ] **Step 7.2: scp + docker cp**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/TrajectoryStatsCard.vue" root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/components/TrajectoryStatsCard.vue
ssh root@100.73.245.109 'docker cp /root/Netflex_claude/Netflex/frontend/src/views/location-map/components/TrajectoryStatsCard.vue netflex-app:/app/frontend/src/views/location-map/components/TrajectoryStatsCard.vue'
```

- [ ] **Step 7.3: 静态验证**

```bash
ssh root@100.73.245.109 'grep -n "trajectory-stats-card\|update:activeId\|fmtDist\|fmtDuration\|fmtSpeed" /root/Netflex_claude/Netflex/frontend/src/views/location-map/components/TrajectoryStatsCard.vue | head -10'
```

Expected: 3 fmt helper + emit + class 都命中.

---

## Task 8: DeviceListPanel.vue 加 clickAction prop

**Files:**
- Modify: `frontend/src/views/location-map/components/DeviceListPanel.vue` (现 ~346 行)

- [ ] **Step 8.1: 拉本地最新版**

```bash
ssh root@100.73.245.109 'cat /root/Netflex_claude/Netflex/frontend/src/views/location-map/components/DeviceListPanel.vue' > "D:/tmp/DeviceListPanel-current.vue"
diff "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/DeviceListPanel.vue" "D:/tmp/DeviceListPanel-current.vue"
```

Expected: 本地 mirror 跟 server 一致.

- [ ] **Step 8.2: Edit — 加 clickAction prop + 调整 toggleTrack 逻辑**

定位 `<script setup>` 中 props 定义.

old_string:
```js
const props = defineProps({
  devices: { type: Array, default: () => [] },
  mode: { type: String, default: 'outdoor' },
  productTypes: { type: Array, default: () => [] },
  systems: { type: Array, default: () => [] },
  areas: { type: Array, default: () => [] },
  collapsed: { type: Boolean, default: false },
})
```

new_string:
```js
const props = defineProps({
  devices: { type: Array, default: () => [] },
  mode: { type: String, default: 'outdoor' },
  productTypes: { type: Array, default: () => [] },
  systems: { type: Array, default: () => [] },
  areas: { type: Array, default: () => [] },
  collapsed: { type: Boolean, default: false },
  // Sprint 2A: realtime 模式下 checkbox/单击 = addToTrack (Pinia useTrackingStore);
  //           history 模式下 = addToQuery (父组件通过 click-device emit 接收, 加到查询目标)
  clickAction: { type: String, default: 'addToTrack' }, // 'addToTrack' | 'addToQuery'
})
```

- [ ] **Step 8.3: Edit — 调整 toggleTrack 函数支持两种 clickAction**

old_string:
```js
function toggleTrack(d) {
  if (tracking.isTracked(d.device_id)) {
    tracking.untrack(d.device_id)
  } else {
    tracking.track(d.device_id)
    // 满了由 store 触发 lastFullError, 父组件 watch 后弹 toast
  }
}
```

new_string:
```js
function toggleTrack(d) {
  if (props.clickAction === 'addToTrack') {
    if (tracking.isTracked(d.device_id)) {
      tracking.untrack(d.device_id)
    } else {
      tracking.track(d.device_id)
      // 满了由 store 触发 lastFullError, 父组件 watch 后弹 toast
    }
  } else if (props.clickAction === 'addToQuery') {
    // history 模式: checkbox 等价于 click-device emit, 父组件管理 selectedDeviceIds
    emit('click-device', d.device_id)
  }
}
```

- [ ] **Step 8.4: Edit — 调整 checkbox 显示规则 (history 模式不显示 isTracked 状态)**

定位模板内 `<input type="checkbox" ...>`.

old_string:
```html
          <input
            type="checkbox"
            class="device-list__checkbox"
            :checked="tracking.isTracked(d.device_id)"
            :disabled="!tracking.isTracked(d.device_id) && tracking.isFull"
            @change="toggleTrack(d)"
            @click.stop
          />
```

new_string:
```html
          <input
            type="checkbox"
            class="device-list__checkbox"
            :checked="isItemChecked(d)"
            :disabled="!isItemChecked(d) && isItemDisabled(d)"
            @change="toggleTrack(d)"
            @click.stop
          />
```

- [ ] **Step 8.5: Edit — 加 isItemChecked + isItemDisabled 计算函数 (clickAction 感知)**

在 `function toggleTrack(d)` 之前加:

old_string:
```js
function toggleTrack(d) {
  if (props.clickAction === 'addToTrack') {
```

new_string:
```js
// Sprint 2A: checkbox 状态因 clickAction 而异
function isItemChecked(d) {
  if (props.clickAction === 'addToTrack') return tracking.isTracked(d.device_id)
  // addToQuery: 由父组件 selectedDeviceIds 决定, 通过 prop 暗示. 这里简化用 hover-device 不存; 真正状态在父组件
  return false
}
function isItemDisabled(d) {
  if (props.clickAction === 'addToTrack') return tracking.isFull
  return false  // history 模式上限由父组件 (TrajectoryQueryBar) 判断 + 提示
}

function toggleTrack(d) {
  if (props.clickAction === 'addToTrack') {
```

- [ ] **Step 8.6: scp + docker cp**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/DeviceListPanel.vue" root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/components/DeviceListPanel.vue
ssh root@100.73.245.109 'docker cp /root/Netflex_claude/Netflex/frontend/src/views/location-map/components/DeviceListPanel.vue netflex-app:/app/frontend/src/views/location-map/components/DeviceListPanel.vue'
```

- [ ] **Step 8.7: 静态验证**

```bash
ssh root@100.73.245.109 'grep -n "clickAction\|isItemChecked\|isItemDisabled\|addToQuery" /root/Netflex_claude/Netflex/frontend/src/views/location-map/components/DeviceListPanel.vue'
```

Expected: clickAction prop + 2 helper + addToQuery 分支都命中.

---

## Task 9: HistoryTrajectory.vue 主整合 (重写)

**Files:**
- Modify (重写): `frontend/src/views/location-map/HistoryTrajectory.vue` (Sprint 0 shell ~2KB → ~22KB)

- [ ] **Step 9.1: 整页重写**

文件: `frontend/src/views/location-map/HistoryTrajectory.vue` (覆盖)

```vue
<!--
  HistoryTrajectory.vue — 定位地图二级菜单 B: 历史轨迹.
  Sprint 2A 重写 (替换 Sprint 0 占位 shell).

  整合:
    - LocationMapBase (outdoor 模式, 复用 Sprint 0)
    - TrajectoryQueryBar (Sprint 2A 新)
    - DeviceListPanel (复用 Sprint 1, clickAction='addToQuery')
    - TrajectoryStatsCard (Sprint 2A 新)
    - TrajectoryPlayer (Sprint 2A 新)
    - trajectoryRenderer (Sprint 2A 新)
    - mock positionsService.getTrajectoriesBatch (Sprint 2A 扩展)

  Sprint 2B 待补:
    - indoor 段渲染 (现 indoor 段时间轴标灰 + marker hide + toast)
    - 跨界自动 flip
    - 楼层切换计数 / 区域停留 Top 统计
-->
<template>
  <div class="history-trajectory">
    <TrajectoryQueryBar
      v-model:selected-device-ids="selectedDeviceIds"
      v-model:time-range="timeRange"
      :devices="enrichedDevices"
      @query="onQuery"
    />

    <div class="history__body">
      <DeviceListPanel
        :devices="enrichedDevices"
        :mode="'outdoor'"
        :product-types="productTypes"
        :systems="systems"
        :areas="areas"
        v-model:collapsed="listCollapsed"
        :click-action="'addToQuery'"
        @click-device="onClickDeviceListItem"
      />

      <div class="history__map-wrap">
        <LocationMapBase
          ref="baseRef"
          :project-id="projectId"
          :read-only="false"
          @map:ready="onMapReady"
        />

        <div v-if="!hasQueried" class="history__placeholder">
          <p>选择目标 + 时间范围, 点击"查询"按钮开始</p>
        </div>
      </div>

      <TrajectoryStatsCard
        :trajectories="trajectoriesMap"
        v-model:active-id="statsActiveId"
        :mode="'outdoor'"
      />
    </div>

    <TrajectoryPlayer
      v-if="hasQueried"
      :start-ts="windowStartTs"
      :end-ts="windowEndTs"
      v-model:current-ts="currentTs"
      v-model:playing="playing"
      v-model:speed="speed"
      :indoor-segments="indoorSegments"
      @frame:prev="onFramePrev"
      @frame:next="onFrameNext"
    />

    <transition name="toast-fade">
      <div v-if="toastMessage" class="ht-toast">{{ toastMessage }}</div>
    </transition>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useProjectStore } from '../../stores/project'
import { positionsService } from '../../services/positions'
import { getMockDeviceMeta } from '../../services/positions/mock'
import { api } from '../../api'

import LocationMapBase from './components/LocationMapBase.vue'
import DeviceListPanel from './components/DeviceListPanel.vue'
import TrajectoryQueryBar from './components/TrajectoryQueryBar.vue'
import TrajectoryStatsCard from './components/TrajectoryStatsCard.vue'
import TrajectoryPlayer from './components/TrajectoryPlayer.vue'

import { createTrajectoryRenderer } from './history/trajectoryRenderer'
import { simplifyTrajectory } from './history/douglasPeucker'
import { detectStops, computeFullStats } from './history/trajectoryStats'

// ===== 路由 / project =====
const route = useRoute()
const projectStore = useProjectStore()
const projectId = computed(() =>
  Number(route.query.project_id) || projectStore.currentProjectId || null
)

// ===== UI 状态 =====
const selectedDeviceIds = ref([])
const timeRange = ref({ mode: 'preset', preset: '24h' })
const listCollapsed = ref(false)
const statsActiveId = ref(null)
const hasQueried = ref(false)
const playing = ref(false)
const speed = ref(1)
const currentTs = ref(0)
const windowStartTs = ref(0)
const windowEndTs = ref(0)
const toastMessage = ref('')
let toastTimer = null

function toast(msg, ms = 2500) {
  toastMessage.value = msg
  if (toastTimer) clearTimeout(toastTimer)
  toastTimer = setTimeout(() => { toastMessage.value = '' }, ms)
}

// ===== 业务数据 =====
const baseRef = ref(null)
const map = ref(null)
const devices = ref([])
const areas = ref([])
const productTypes = ref([])
const systems = ref([])
/** @type {Map<number, {device_id, color, points, stats, stops, _device}>} */
const trajectoriesMap = ref(new globalThis.Map())
let trajectoryRenderer = null
let playLoopRaf = null
let lastFrameTime = 0

const COLOR_POOL = ['#3b82f6', '#a855f7', '#f59e0b']  // 蓝 / 紫 / 橙

// ===== Derived =====
const MOCK_DEVICE_META = getMockDeviceMeta()
const enrichedDevices = computed(() => {
  // 跟 RealtimePositioning 同款: 合并真实 devices + mock ghost
  const realIds = new Set(devices.value.map(d => d.device_id))
  const ghost = MOCK_DEVICE_META.filter(m => !realIds.has(m.device_id))
  return [...devices.value, ...ghost]
})

const indoorSegments = computed(() => {
  // 从 trajectoriesMap 抽出所有 indoor 段, 合并显示在 player 时间轴
  const segs = []
  for (const [, t] of trajectoriesMap.value) {
    if (!t.points) continue
    let segStart = null
    for (let i = 0; i < t.points.length; i++) {
      const p = t.points[i]
      const isIndoor = p.mode === 'indoor'
      if (isIndoor && segStart == null) segStart = new Date(p.ts).getTime()
      if ((!isIndoor || i === t.points.length - 1) && segStart != null) {
        const segEnd = new Date(t.points[isIndoor ? i : i - 1].ts).getTime()
        segs.push({ start_ts: segStart, end_ts: segEnd })
        segStart = null
      }
    }
  }
  return segs
})

// ===== 初始加载 (devices/areas/projectTypes/systems) =====
async function loadInitial() {
  if (!projectId.value) return
  try {
    const r = await api.get(`/api/devices?project_id=${projectId.value}`)
    const items = Array.isArray(r) ? r : (r.items || [])
    devices.value = items.filter(d => !d.suppressed)
  } catch (e) { console.error('[HistoryTrajectory] devices', e) }
  try {
    const [a, pt, sys] = await Promise.all([
      api.get(`/api/areas?project_id=${projectId.value}`),
      api.get(`/api/product-types`),
      api.get(`/api/systems?project_id=${projectId.value}`),
    ])
    areas.value = Array.isArray(a) ? a : (a.items || [])
    productTypes.value = Array.isArray(pt) ? pt : (pt.items || [])
    systems.value = Array.isArray(sys) ? sys : (sys.items || [])
  } catch (e) { console.error('[HistoryTrajectory] meta', e) }
}

// ===== 设备列表单击 = 加入/移除查询目标 =====
function onClickDeviceListItem(deviceId) {
  if (selectedDeviceIds.value.includes(deviceId)) {
    selectedDeviceIds.value = selectedDeviceIds.value.filter(x => x !== deviceId)
  } else {
    if (selectedDeviceIds.value.length >= 3) {
      toast('最多 3 个目标')
      return
    }
    selectedDeviceIds.value = [...selectedDeviceIds.value, deviceId]
  }
}

// ===== map ready =====
function onMapReady(mapInst) {
  map.value = mapInst
  trajectoryRenderer = createTrajectoryRenderer(mapInst)
}

// ===== 查询 =====
async function onQuery() {
  if (!projectId.value || !selectedDeviceIds.value.length) return
  // 解析时间窗
  let start, end
  if (timeRange.value.mode === 'preset') {
    const now = Date.now()
    const offsets = { '1h': 3600e3, '6h': 6 * 3600e3, '24h': 24 * 3600e3, '7d': 7 * 24 * 3600e3 }
    const off = offsets[timeRange.value.preset] || 24 * 3600e3
    start = new Date(now - off).toISOString()
    end = new Date(now).toISOString()
  } else {
    start = timeRange.value.start
    end = timeRange.value.end
  }
  windowStartTs.value = new Date(start).getTime()
  windowEndTs.value = new Date(end).getTime()
  currentTs.value = windowStartTs.value
  playing.value = false

  try {
    const batch = await positionsService.getTrajectoriesBatch(
      projectId.value,
      selectedDeviceIds.value,
      { start, end, simplify: true, epsilon_m: 1.0 }
    )
    const newMap = new globalThis.Map()
    selectedDeviceIds.value.forEach((id, idx) => {
      const r = batch.results.find(x => x.device_id === id)
      if (!r) return
      const device = enrichedDevices.value.find(d => d.device_id === id) || { device_id: id, name: `设备 ${id}` }
      // 客户端再过一遍抽稀 (mock 已生成 80 点, 一般不触发, > 1000 才有意义)
      const points = r.points.length > 1000 ? simplifyTrajectory(r.points, 1.0) : r.points
      // stops/stats 用 mock 自带 (mock 内已算), 后续切真后端时同款
      const trajectory = {
        device_id: id,
        color: COLOR_POOL[idx % COLOR_POOL.length],
        points,
        stats: r.stats,
        stops: r.stops || detectStops(points),
        _device: device,
      }
      newMap.set(id, trajectory)
    })
    trajectoriesMap.value = newMap
    statsActiveId.value = selectedDeviceIds.value[0] || null
    hasQueried.value = true
    // 喂给 renderer
    trajectoryRenderer?.setTrajectories(newMap)
    trajectoryRenderer?.setPlaybackProgress(windowStartTs.value)
    // viewport fit (粗略: outdoor 段 lng/lat 包围盒)
    _fitOutdoorBounds()
  } catch (e) {
    console.error('[HistoryTrajectory] batch query failed', e)
    toast('查询失败')
  }
}

function _fitOutdoorBounds() {
  if (!map.value) return
  let minLng = 999, minLat = 999, maxLng = -999, maxLat = -999
  let any = false
  for (const [, t] of trajectoriesMap.value) {
    for (const p of t.points) {
      if (p.mode === 'outdoor' && p.outdoor) {
        minLng = Math.min(minLng, p.outdoor.lng); maxLng = Math.max(maxLng, p.outdoor.lng)
        minLat = Math.min(minLat, p.outdoor.lat); maxLat = Math.max(maxLat, p.outdoor.lat)
        any = true
      }
    }
  }
  if (!any) return
  try {
    map.value.setBounds(new window.AMap.Bounds(
      [minLng - 0.0005, minLat - 0.0005],
      [maxLng + 0.0005, maxLat + 0.0005],
    ))
  } catch (_) {}
}

// ===== 播放循环 =====
function startPlayLoop() {
  if (playLoopRaf) return
  lastFrameTime = performance.now()
  const tick = (now) => {
    if (!playing.value) { playLoopRaf = null; return }
    const dt = now - lastFrameTime
    lastFrameTime = now
    const next = currentTs.value + dt * speed.value
    if (next >= windowEndTs.value) {
      currentTs.value = windowEndTs.value
      playing.value = false
      playLoopRaf = null
      return
    }
    currentTs.value = next
    playLoopRaf = requestAnimationFrame(tick)
  }
  playLoopRaf = requestAnimationFrame(tick)
}

watch(playing, (v) => {
  if (v) startPlayLoop()
})
watch(currentTs, (ts) => {
  trajectoryRenderer?.setPlaybackProgress(ts)
  _checkIndoorToast(ts)
})

let lastIndoorToastTs = 0
function _checkIndoorToast(ts) {
  // 任一 trajectory 当前点位 mode='indoor', 节流 toast
  for (const [, t] of trajectoriesMap.value) {
    const points = t.points
    if (!points || !points.length) continue
    let prev = null
    for (const p of points) {
      if (new Date(p.ts).getTime() <= ts) prev = p
      else break
    }
    if (prev?.mode === 'indoor' && Date.now() - lastIndoorToastTs > 5000) {
      toast(`${t._device?.name || '设备'} 进入 indoor (Sprint 2B 渲染)`, 2500)
      lastIndoorToastTs = Date.now()
      break
    }
  }
}

// ===== 逐帧 =====
function onFramePrev() {
  if (!trajectoriesMap.value.size) return
  const active = trajectoriesMap.value.get(statsActiveId.value) || trajectoriesMap.value.values().next().value
  if (!active?.points) return
  const ts = currentTs.value
  for (let i = active.points.length - 1; i >= 0; i--) {
    const pTs = new Date(active.points[i].ts).getTime()
    if (pTs < ts) { currentTs.value = pTs; return }
  }
}
function onFrameNext() {
  if (!trajectoriesMap.value.size) return
  const active = trajectoriesMap.value.get(statsActiveId.value) || trajectoriesMap.value.values().next().value
  if (!active?.points) return
  const ts = currentTs.value
  for (const p of active.points) {
    const pTs = new Date(p.ts).getTime()
    if (pTs > ts) { currentTs.value = pTs; return }
  }
}

// ===== 生命周期 =====
onMounted(async () => {
  await loadInitial()
})
onUnmounted(() => {
  if (playLoopRaf) cancelAnimationFrame(playLoopRaf)
  if (toastTimer) clearTimeout(toastTimer)
  trajectoryRenderer?.destroy?.()
})
</script>

<style scoped>
.history-trajectory {
  display: flex; flex-direction: column;
  width: 100%; height: 100%;
  overflow: hidden;
}
.history__body {
  flex: 1; display: flex; overflow: hidden; position: relative;
}
.history__map-wrap {
  flex: 1; position: relative; overflow: hidden;
}

.history__placeholder {
  position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%);
  padding: 20px 32px;
  background: rgba(255,255,255,0.95);
  border: 1px dashed #d1d5db;
  border-radius: 8px;
  color: #6b7280; font-size: 14px;
  pointer-events: none;
  z-index: 10;
}

.ht-toast {
  position: absolute; top: 72px; left: 50%;
  transform: translateX(-50%);
  background: rgba(17,24,39,0.92);
  color: #fff;
  padding: 8px 16px;
  border-radius: 6px;
  font-size: 13px;
  z-index: 1200;
  box-shadow: 0 4px 12px rgba(0,0,0,0.2);
}
.toast-fade-enter-active, .toast-fade-leave-active { transition: opacity 0.2s; }
.toast-fade-enter-from, .toast-fade-leave-to { opacity: 0; }
</style>
```

- [ ] **Step 9.2: scp + docker cp**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryTrajectory.vue" root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/HistoryTrajectory.vue
ssh root@100.73.245.109 'docker cp /root/Netflex_claude/Netflex/frontend/src/views/location-map/HistoryTrajectory.vue netflex-app:/app/frontend/src/views/location-map/HistoryTrajectory.vue'
```

- [ ] **Step 9.3: 静态验证**

```bash
ssh root@100.73.245.109 'grep -nE "^import|TrajectoryQueryBar|TrajectoryPlayer|TrajectoryStatsCard|createTrajectoryRenderer|simplifyTrajectory|detectStops|getTrajectoriesBatch" /root/Netflex_claude/Netflex/frontend/src/views/location-map/HistoryTrajectory.vue | head -20'
```

Expected: 全部 import + 关键引用都命中.

确认 NO `getDeviceIconSvg` (跟 Sprint 1 路线一致, 用 markerRenderer.createMarkerEl):
```bash
ssh root@100.73.245.109 'grep -n "getDeviceIconSvg" /root/Netflex_claude/Netflex/frontend/src/views/location-map/HistoryTrajectory.vue'
```

Expected: 无匹配.

---

## Task 10: Build + Deploy + 用户视觉验证

**Files:** none (build artifact)

- [ ] **Step 10.1: vite build via node:20-slim**

```bash
ssh root@100.73.245.109 'cd /root/Netflex_claude/Netflex && docker run --rm -v $(pwd)/frontend:/work -w /work node:20-slim sh -c "npx vite build 2>&1" 2>&1 | grep -E "HistoryTrajectory|Trajectory|built in|error|warning" | head -10'
```

Expected: 看到 `HistoryTrajectory-*.js` chunk + `built in Ns` + 无 error.

若有 `Cannot find module` 等错, 重看 import 路径 (尤其 `'../realtime/markerRenderer'` 跨目录 + `'./history/...'`).

- [ ] **Step 10.2: 拷 dist + curl md5 verify**

```bash
ssh root@100.73.245.109 'cd /root/Netflex_claude/Netflex && docker cp frontend/dist/. netflex-app:/app/frontend/dist/ && docker exec netflex-app md5sum /app/frontend/dist/index.html && curl -s http://localhost:5003/ -o /tmp/idx.html && md5sum /tmp/idx.html'
```

Expected: 两 md5 一致.

- [ ] **Step 10.3: 看 HistoryTrajectory chunk 大小确认编译成功**

```bash
ssh root@100.73.245.109 'docker exec netflex-app ls -la /app/frontend/dist/assets/ | grep -iE "HistoryTrajectory|Trajectory" | head -5'
```

Expected: 看到 `HistoryTrajectory-*.js` 至少 15 KB (~22KB 源码 minified)

- [ ] **Step 10.4: 用户视觉验证 (memory feedback_no_playwright_global_audit)**

**告知用户**:
- 访问 `http://100.73.245.109:5003/location-map/history`
- Sprint 2A 验证清单:
  - [ ] 顶部查询条: 目标 chip 区 + "+" 添加按钮 + 时间预设 (近 1h/6h/24h/7d) + 自定义 + 查询按钮
  - [ ] 默认页面: 左侧设备列表 + 中地图 + 右侧"选目标查看统计" + 中央"选择目标 + 时间范围, 点击查询"提示
  - [ ] 单击左列表设备 → 顶部 chip 区添加该设备 (跟 RealtimePositioning 不同, 这里是 addToQuery 不是 addToTrack)
  - [ ] 选 3 个 mock 设备 (Mock 对讲机-A-01 / A-02 / B-01) + "近 24h" + 查询
  - [ ] 中地图: 3 条不同色 (蓝/紫/橙) 的 outdoor 轨迹线 + 黄色停留点圆圈 + 当前位置 marker (颜色环跟轨迹色一致)
  - [ ] 右上侧统计面板: 多目标 tabs 切换显示各目标 (总距离/时长/速度/停留点数)
  - [ ] 底部 TrajectoryPlayer: 播放按钮 + 0.5x/1x/2x/4x/8x 速度档 + 时间轴 + indoor 段灰色斜纹覆盖 + 当前时间显示
  - [ ] 点击播放: marker 沿轨迹移动, polyline 已播段从虚线变实线, 时间轴推进
  - [ ] 速度档 8x: 跑得快
  - [ ] 时间轴拖拽: 跳到指定时间
  - [ ] 逐帧 ⋘ ⋙: 按 active 目标的轨迹点前后一帧
  - [ ] indoor 段 (Mock B-01 跨楼层全程 indoor) 时: marker 消失 + toast "Mock 对讲机-B-01 进入 indoor (Sprint 2B 渲染)"

请用户截图反馈 3-5 张:
1. 查询页初始状态 (查询条 + 三栏 + 中央 placeholder)
2. 查询 3 个目标后, 主地图显 3 条不同色轨迹 + 停留点
3. 统计面板 tabs 切换 + 各目标统计数据
4. Player 播放中, marker 移动 + 时间轴推进
5. (可选) Mock B-01 indoor 段时 toast 出现

如有问题截图 + DevTools console 反馈.

- [ ] **Step 10.5: 等用户确认 OK 后, git add + commit**

(memory feedback_no_auto_commit: 等用户显式指令再 commit)

```bash
ssh root@100.73.245.109 'cd /root/Netflex_claude/Netflex && git status --short'
```

Expected 文件列表:
- frontend/src/services/positions/mock.js (modified)
- frontend/src/services/positions/http.js (modified)
- frontend/src/views/location-map/components/DeviceListPanel.vue (modified)
- frontend/src/views/location-map/HistoryTrajectory.vue (modified, 整页重写)
- frontend/src/views/location-map/components/TrajectoryQueryBar.vue (new)
- frontend/src/views/location-map/components/TrajectoryPlayer.vue (new)
- frontend/src/views/location-map/components/TrajectoryStatsCard.vue (new)
- frontend/src/views/location-map/history/trajectoryRenderer.js (new)
- frontend/src/views/location-map/history/trajectoryStats.js (new)
- frontend/src/views/location-map/history/douglasPeucker.js (new)

如本地 mirror 跟 server 不同步, scp 拉回:
```bash
# 关键 modified 文件 (如果本地 mirror 还是旧版)
ssh root@100.73.245.109 'cat /root/Netflex_claude/Netflex/frontend/src/services/positions/mock.js' > "D:/ETC_project/Netflex_claude_ni/frontend/src/services/positions/mock.js"
# ... 其余文件类似
```

Append SERVER_CHANGELOG(3).md (跟 Sprint 1/1.5 同款模板):

(具体 changelog 内容由 executor 在 commit 时写, 模板见 Sprint 1.5 commit. 关键: 列 10 个 task 改动 + Sprint 2B 待办 + spec/plan 引用.)

```bash
ssh root@100.73.245.109 'cd /root/Netflex_claude/Netflex && git add frontend/src/services/positions/mock.js frontend/src/services/positions/http.js frontend/src/views/location-map/HistoryTrajectory.vue frontend/src/views/location-map/components/DeviceListPanel.vue frontend/src/views/location-map/components/TrajectoryQueryBar.vue frontend/src/views/location-map/components/TrajectoryPlayer.vue frontend/src/views/location-map/components/TrajectoryStatsCard.vue frontend/src/views/location-map/history/ SERVER_CHANGELOG\(3\).md && git commit -m "$(cat <<'"'"'EOF'"'"'
feat(location-map): 阶段 1 Sprint 2A — 历史轨迹 outdoor 完整 (TrajectoryPlayer / 多目标分色 / 停留点 / 统计)

HistoryTrajectory.vue 从 Sprint 0 占位 shell 重写为 spec §4 outdoor 完整业务页. 串联:
- TrajectoryQueryBar (顶部查询条, 多目标 ≤3, 时间预设/自定义)
- DeviceListPanel (Sprint 1 复用, 加 clickAction='addToQuery' 区分模式)
- LocationMapBase (outdoor 模式, 复用 Sprint 0)
- trajectoryRenderer (AMap.Polyline 分段 + 停留点 CircleMarker + 当前位置 marker)
- TrajectoryStatsCard (右侧多目标 tabs + 总距离/时长/速度/停留点)
- TrajectoryPlayer (底部回放 dock, 0.5x-8x, 时间轴 indoor 段灰条, 逐帧)

新增模块 (frontend/src/views/location-map/history/):
- trajectoryRenderer.js — AMap.Polyline 切段渲染 + 已播实线/未播虚线 + 当前 marker 时间插值
- trajectoryStats.js — totalDistance/speedStats/detectStops/computeFullStats
- douglasPeucker.js — outdoor Haversine + indoor (x,y) 米抽稀 + 跨段保边界

mock.js 扩展: 4 个 device 轨迹模板 (outdoor-loop/out-in-out/indoor-cross-floor/long-dwell) + getTrajectoriesBatch 接口. http.js 占位.

按目标分色 (蓝/紫/橙) 替代 spec 原"时间渐变色" — 多目标 ≤3 时颜色已用掉维度. 时间信息靠 player 时间轴 + 已播实线/未播虚线表达.

indoor 段 Sprint 2A 不渲染: 时间轴标灰 + marker hide + toast "Sprint 2B 渲染". Sprint 2B 抽 IndoorMapRenderer + indoor 段补全 + 跨界 flip + 楼层切换计数 + 删旧 Trajectory.vue.

部署: dist hot-patch (跟 Sprint 1.5 同款, 等 Sprint 2B 稳定一起 make deploy 烘 image).

spec: docs/plans/2026-05-26-location-map-stage1-sprint2-design.md (§2 Sprint 2A 详细)
plan: docs/plans/2026-05-27-location-map-stage1-sprint2a-outdoor-plan.md
changelog: SERVER_CHANGELOG(3).md @ 2026-05-27 Sprint 2A

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)" && git log --oneline -5'
```

- [ ] **Step 10.6: 等用户进一步指令做 make deploy (memory feedback_rebuild_image_reminder)**

dist hot-patch 完成. 等用户说 "make deploy" 再烘 image. 推荐 Sprint 2B 稳定后一起做.

---

## Self-Review

### 1. Spec coverage

| Spec §2 子节 | Sprint 2A Task | 覆盖? |
|---|---|---|
| §2.1 文件结构 (7 新 + 2 修) | T1-T9 | ✓ |
| §2.2 页面布局 | T9 整合 | ✓ |
| §2.3 TrajectoryQueryBar | T5 | ✓ |
| §2.4 trajectoryRenderer 多段 polyline / 停留点 / 当前 marker | T4 | ✓ |
| §2.5 停留点检测 (5min/5m) | T3 trajectoryStats.detectStops | ✓ |
| §2.6 道格拉斯-普克抽稀 | T2 douglasPeucker | ✓ |
| §2.7 TrajectoryPlayer (速度 / 时间轴 / 逐帧 / indoor 灰条) | T6 | ✓ |
| §2.8 TrajectoryStatsCard | T7 | ✓ |
| §2.9 数据流 (查询 → batch → 渲染 → 播放) | T9 | ✓ |
| §2.10 mock 扩展 (4 模板 + batch) | T1 | ✓ |
| §2.2 设备列表 click-device → addToQuery | T8 DeviceListPanel.clickAction prop | ✓ |
| Sprint 2A indoor 段 灰条 + toast | T6 indoorBars / T9 _checkIndoorToast | ✓ |
| §4.4 多目标共享时间轴 | T9 windowStartTs/windowEndTs | ✓ |

### 2. Placeholder scan

- 无 "TBD/TODO/implement later". Sprint 2B 工作明确标记 "(Sprint 2B)", 不算 placeholder.
- 所有代码块完整, 无 "implement here".
- Step 10.5 commit message 模板的 changelog 内容由 executor 写 — 这是 commit 时的工作, 不算 plan placeholder.

### 3. Type consistency

- `trajectoriesMap` 类型: `Map<deviceId, {device_id, color, points, stats, stops, _device}>` — T4 创建, T7 消费, T9 wire. 一致 ✓
- `createTrajectoryRenderer(map) → {setTrajectories, setPlaybackProgress, destroy}` — T4 export, T9 用. 一致 ✓
- `simplifyTrajectory(points, epsilon) → points` — T2 export, T9 用. 一致 ✓
- `detectStops(points) → stops[]` — T3 export, T9 fallback 用. 一致 ✓
- `computeFullStats(points, start, end) → {...}` — T3 export, T9 备用. 一致 ✓
- TrajectoryQueryBar emit `update:selectedDeviceIds / update:timeRange / query` — T5 定义, T9 用 ✓
- TrajectoryPlayer emit `update:currentTs / update:playing / update:speed / frame:prev / frame:next` — T6 定义, T9 用 ✓
- TrajectoryStatsCard emit `update:activeId` — T7 定义, T9 用 ✓
- DeviceListPanel prop `clickAction: 'addToTrack' | 'addToQuery'` — T8 定义, T9 用 'addToQuery' / Sprint 1 用 default 'addToTrack' ✓
- COLOR_POOL `['#3b82f6', '#a855f7', '#f59e0b']` — T9 定义, 跟决策表 #2 (蓝/紫/橙) 一致 ✓

### 4. Ambiguity check

- Step 9.1 `_fitOutdoorBounds` viewport fit: 用 setBounds, 若 outdoor 点 0 个 (全 indoor) 不调. Sprint 2A 仅 outdoor 场景这个 OK; Sprint 2B 含 indoor 自动 flip 时再扩.
- Step 9.1 `_checkIndoorToast` 节流 5s: 用户播放过快可能多目标交替进 indoor, 5s 一个 toast 即可, 防刷屏.
- Step 4.1 trajectoryRenderer `_updateCurrentMarker` 跨段插值: prev 是 outdoor / next 是 indoor 时, marker hide (不在 indoor 段上画). 显式判定 prev.mode==='outdoor' 才显. 跨段过渡用户视觉是 marker 突然消失/出现, 跟 toast 配合可以接受. Sprint 2B 加幽灵延续美化.
- Step 1.3 mock template `long-dwell` 用 Math.random 抖动 — 同一查询多次回放轨迹会变. 用户视觉可能困惑. 实际 demo 影响小, Sprint 2B 改 deterministic seed.

## Execution Handoff

**Plan complete and saved to `docs/superpowers/plans/2026-05-27-location-map-stage1-sprint2a-outdoor-plan.md`.**

**Sprint 2A 范围**: 10 tasks, 前端新增 6 文件 + 修改 3 文件 + 1 build/deploy. 估时单人 1.5-2 天, 派 subagent 并行 T2/T3/T5/T6/T7/T8 后续合并到 T9 可压 1 天.

**Sprint 2B 范围** (待后续 plan 文档, 本 Sprint 2A 不动):
- 抽 IndoorMapRenderer.vue 从 IndoorView 中央 (~800-900 行新组件)
- 三处接入 (大屏 IndoorView / Sprint 1 IndoorViewEmbedded / Sprint 2 HistoryTrajectory indoor 段)
- HistoryTrajectory indoor 段渲染 (SVG/Canvas overlay 叠加轨迹)
- 跨界自动 flip (outdoor ↔ indoor 整页 fade 300ms + 幽灵延续 1-2s)
- 跨楼层垂直箭头
- 统计补齐 (floor_switches / area_dwell_top)
- 删旧 Trajectory.vue

**Two execution options for Sprint 2A**:

**1. Subagent-Driven (recommended)** — 我每个 Task 派一个独立 subagent (fresh context), Task 之间 review diff 并签字. T2/T3/T5/T6/T7/T8 之间互不依赖, 可并行 6 个 subagent. T4 等 T2/T3. T9 等所有前置. 适合本 plan (10 task 中型).

**2. Inline Execution** — 在本 session 顺序执行所有 Task, 主 context 会膨胀. 不推荐.

**Which approach?**

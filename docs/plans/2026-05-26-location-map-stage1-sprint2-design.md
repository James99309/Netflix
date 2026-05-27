# 定位地图阶段 1 — Sprint 2 设计 spec (历史轨迹)

**日期**: 2026-05-26
**状态**: brainstorming 完成, 待用户复审签字
**作者**: Claude (Opus 4.7 1M) + 用户对话沉淀

**项目位置**: 定位引擎三阶段路线 → 阶段 1 (业务呈现) → Sprint 2 (历史轨迹回放)

**前驱**:
- spec §4 (`2026-05-26-location-map-stage1-presentation-spec.md` §4 HistoryTrajectory) — 写于 Sprint 1 启动前, 跟 Sprint 1.5 IndoorView 接管路线**有冲突, 本 spec 补订**
- Sprint 1 (commit `ce10d17` + Round 2 `5777b0f`): 实时定位 14 子组件 + Pinia tracking + Mock SSE
- Sprint 1.5 (commit `74bb2d0`): indoor 改用大屏 IndoorView embed, 弃 AMap-based indoor
- 大屏: `IndoorView.vue` 2288 行, /indoor-screen 路由, CSS 3D 透视 + markers + cluster + spider

**Memory**:
- `project_location_engine_planning.md` — 路线骨架
- `feedback_host_source_vs_container.md` — 部署边界教训
- `feedback_no_auto_commit.md` — 不主动 commit, 等用户指令

---

## 1. 范围

### 1.1 本 Sprint 产出

Sprint 2 拆**两阶段交付**:

- **Sprint 2A** (~2-3 天): outdoor 完整可用. HistoryTrajectory 重写, 查询条 + 左设备列表 (复用 Sprint 1) + 中地图 (LocationMapBase outdoor 模式) + 轨迹层 + 右统计/目标卡片 + 底部 TrajectoryPlayer. indoor 段时间轴标灰 + marker 消失 + toast 提示. 数据走 mock.js getTrajectory.
- **Sprint 2B** (~3-4 天): indoor 接入 + 抽 `IndoorMapRenderer.vue` 组件 (从 IndoorView 抽渲染核心), 三处复用 (大屏 / Sprint 1 RealtimePositioning indoor / Sprint 2 HistoryTrajectory indoor). HistoryTrajectory indoor 段渲染 + 跨界自动切 + 幽灵延续 + 跨楼层箭头 + 统计补齐 + 删旧 Trajectory.vue.

### 1.2 本 Sprint **不**做

- 不动 Sprint 1 RealtimePositioning 已交付部分 (Sprint 2B 抽件时重新接 IndoorViewEmbedded → IndoorMapRenderer, 但功能不变)
- 不切真后端 trajectory API (留阶段 2/3 后端推流引擎落地一起切)
- 不重做 IndoorView 外壳 (大屏 `/indoor-screen` 入口保留, Sprint 2B 抽件后只替换 IndoorView 中央渲染逻辑)
- 不动 Sprint 1.5 暗色/浅色主题问题 (Sprint 2 HistoryTrajectory indoor 段沿用 IndoorMapRenderer 自带主题, 跟 Sprint 1.5 一致)
- 不实现告警时轴回放 (跟 AlarmCenter 历史告警耦合, 单独 Sprint)

---

## 2. Sprint 2A 详细设计 (outdoor 完整)

### 2.1 文件结构

```
frontend/src/views/location-map/
  ├── HistoryTrajectory.vue                 ← 重写 (替换 Sprint 0 shell, ~600 行)
  └── components/
      ├── TrajectoryPlayer.vue              (新) 底部回放控件 dock
      ├── TrajectoryQueryBar.vue            (新) 顶部查询条 (目标 + 时间)
      ├── TrajectoryStatsCard.vue           (新) 右上统计面板 + 多目标 tabs
      └── TrajectoryMarker.vue              (可选, 跟 markerRenderer.js 同款抽件)

frontend/src/views/location-map/history/    (新子目录, 跟 realtime/ 同级)
  ├── trajectoryRenderer.js                 (新) AMap.Polyline 多段渐变 + 停留点 + marker
  ├── trajectoryStats.js                    (新) 客户端计算: 总距离 (Haversine) / 时长 / 速度 / 停留点检测
  └── douglasPeucker.js                     (新) 抽稀算法 (轨迹点 > 1000 时启用)
```

### 2.2 页面布局

```
┌─────────────────────────────────────────────────────────────┐
│ 查询条 (TrajectoryQueryBar)                                 │
│   目标: [设备A ×][设备B ×][+]  时间: [近24h▼][自定义]  [查询]│
├──────┬─────────────────────────────────────────┬──────────┤
│设备  │                                          │统计 +    │
│列表  │  LocationMapBase (outdoor)              │目标卡片  │
│(复用 │  + AMap.Polyline 轨迹层 (按目标分色)   │多目标 tab│
│Sprint│  + 停留点 (大圆圈 + 时长 label)         │          │
│1)    │  + 当前位置 marker (复用 markerRenderer) │          │
│      │                                          │          │
├──────┴─────────────────────────────────────────┴──────────┤
│ TrajectoryPlayer (底部 full-width dock)                     │
│ [▶/❚❚] 0.5x|1x|2x|4x|8x  [─────●─────] 14:23:05  逐帧 ←→  │
└─────────────────────────────────────────────────────────────┘
```

布局规格:
- 顶部查询条: 高 48px, 白底 + border-bottom
- 左设备列表: 复用 `DeviceListPanel.vue`, 改 prop `clickAction='addToQuery'` (单击 = 加入查询目标 ≤3, 跟 RealtimePositioning 的 'addToTrack' 区分)
- 中地图: 复用 `LocationMapBase` outdoor 模式 (props `readOnly=false`, 不进 indoor)
- 右统计/目标卡片: 320px 固定宽, 多目标 tabs 切换显示各目标统计
- 底部 Player: 高 56px, white-bg + box-shadow up

### 2.3 查询条 `TrajectoryQueryBar.vue`

**Props**:
- `selectedDeviceIds: number[]` (受控)
- `timeRange: { mode: 'preset'|'custom', preset?: '1h'|'6h'|'24h'|'7d', start?: ISO, end?: ISO }`

**Emits**:
- `update:selectedDeviceIds` `(ids)`
- `update:timeRange` `(range)`
- `query` `()` — 用户点击"查询"按钮

**字段**:
- 目标选择: 已选目标 chip (≤3) + "+" 加号按钮调起设备搜索弹窗 (或从左侧列表点击加入)
- 时间范围: 预设 (1h / 6h / 24h / 7d) + 自定义 (起止 datetimepicker)
- 查询按钮: 触发 `query` 事件, 父组件调 trajectory API

**约束**:
- 目标 ≤ 3, 满了再点 "+" 弹 toast "最多 3 个目标"
- 时间范围必填, 默认 "近 24h"
- 自定义时间起止跨度 > 7 天弹警告 (mock 性能保护)

### 2.4 主地图轨迹层 `trajectoryRenderer.js`

**API**:
```js
export function createTrajectoryRenderer(map) {
  return {
    setTrajectories(trajectoriesByDevice: Map<deviceId, TrajectoryData>),
    setPlaybackProgress(progressTimestamp: number),  // 当前回放时间 (ms)
    destroy(),
  }
}
```

**TrajectoryData 结构**:
```js
{
  device_id: number,
  color: string,           // '#3b82f6' | '#a855f7' | '#f59e0b' (按目标分配)
  points: [
    { ts: number(ms), mode: 'outdoor'|'indoor', outdoor?: {lng,lat}, indoor?: {area_id,floor_id,x,y} }
  ],
  stops: [
    { start_ts, end_ts, duration_s, mode, outdoor?/indoor? }
  ],
}
```

**渲染规则**:
- 每个 device 一组 AMap.Polyline 分段 (按时间切片, 2-5s 一段)
  - 已播段: strokeOpacity=1.0 实线
  - 未播段: strokeOpacity=0.3 虚线 (`strokeStyle: 'dashed'`)
  - **不再做时间渐变色** (按目标分色已用掉颜色维度)
- 停留点: AMap.CircleMarker 半径 ~30px (固定 px, 不缩放) + label `${duration}min`
- 当前位置 marker: 复用 `markerRenderer.createMarkerEl({device, status:'online', selected:true, isPrimary:true, stale:false})`, 大小标准 marker, color ring = 目标的轨迹色

**indoor 段处理 (Sprint 2A)**:
- indoor 段 polyline 不画 (mode==='indoor' 的点跳过)
- 当前 marker 在 indoor 段时 hide
- 等 Sprint 2B IndoorMapRenderer 抽件落地后补全

### 2.5 停留点检测 `trajectoryStats.js`

输入: trajectory points
输出: stops array

算法:
- 滑窗扫描, 连续 ≥5 分钟所有点在半径 <5m (outdoor 用 Haversine, indoor 用 (x,y) 米距离)
- 命中阈值则记一个停留点 (start_ts, end_ts, centroid, duration_s)

(其他统计: 总距离 = Haversine 逐段累加 (outdoor) + (x,y) 米累加 (indoor) + 跨段衔接距离 0; 总时长 = end - start; avg/max 速度 = 各段速度 sample)

### 2.6 道格拉斯-普克抽稀 `douglasPeucker.js`

输入: points (>1000 时启用), epsilon (默认 1m)
输出: 抽稀后 points

经典 RDP 实现, outdoor 用米距离 (Haversine), indoor 用 (x,y) 米直接距离.

### 2.7 TrajectoryPlayer.vue 回放控件

**Props**:
- `startTs: number(ms)`, `endTs: number(ms)` (查询窗口)
- `currentTs: number(ms)` (受控播放头)
- `playing: boolean` (受控)
- `speed: 0.5|1|2|4|8`
- `indoorSegments: Array<{start_ts, end_ts}>` (灰条标记区, mock 数据带过来)

**Emits**:
- `update:currentTs`
- `update:playing`
- `update:speed`
- `frame:prev / frame:next` (逐帧)

**视觉**:
```
[▶/❚❚]  0.5x | 1x | 2x | 4x | 8x  [████████████░░░░░░░] 14:23:05  ⋘ ⋙
                                   ↑              ↑
                                   已播            indoor 灰段
```
- 播放按钮: 圆形 40×40 蓝色
- 速度档位: pill 风格, active 蓝底白字
- 时间轴: 100% 宽 progress bar
  - 已播段实色蓝 (#3b82f6)
  - 未播段浅灰
  - indoor 段叠加灰色斜纹覆盖 (Sprint 2A 标识)
  - hover 显示 tooltip "14:23:05" 当前位置时间
  - 可拖拽
- 当前时间标签: 14:23:05 (24h ISO 局部)
- 逐帧按钮: ⋘ ⋙ 各前后一个轨迹点

**多目标同步**:
- 共享时间轴 startTs-endTs (= max(各目标 start) → min(各目标 end), 或 query 窗口本身)
- 各目标无数据期 marker 消失, 不影响时间轴推进

### 2.8 统计面板 `TrajectoryStatsCard.vue`

**Props**:
- `device: enrichedDevice` (含 color, stats, stops)

**字段** (Sprint 2A outdoor 段统计):
- 设备名 + color chip
- 总距离: `1.23 km` (米/km 自适应)
- 总时长: `02:34:15`
- 平均速度: `0.8 m/s`
- 最大速度: `3.2 m/s`
- 停留点数: `3 处`, 列表 (前 5 个: 时长 + outdoor coords / indoor location_desc 简略)

**多目标 tab 切换**:
- 顶部 tab 选当前查看哪个目标的统计
- 切 tab 不影响 player (player 共享时间轴, 不绑定特定目标)

**Sprint 2B 补齐**: 楼层切换次数 / 区域停留 Top N (依赖 indoor 段数据)

### 2.9 数据流 (Sprint 2A)

```
用户操作:
  1. 进入 /location-map/history
  2. 默认无目标, 左列表显示真实 devices (复用 Sprint 1 ghostDevices 也合并 mock 4 个)
  3. 用户点设备列表项 → @click-device → 加到 selectedDeviceIds (TrajectoryQueryBar 显示 chip)
  4. 用户选时间范围 (预设 24h)
  5. 用户点"查询" → fetchTrajectories()

fetchTrajectories():
  for each deviceId in selectedDeviceIds:
    trajectory = await positionsService.getTrajectory(deviceId, { start, end, simplify: true, epsilon_m: 1.0 })
    color = COLOR_POOL[i]  // ['#3b82f6', '#a855f7', '#f59e0b'] 按选中顺序分配
    trajectories.set(deviceId, { ...trajectory, color })

  trajectoryRenderer.setTrajectories(trajectories)
  computeIndoorSegments(trajectories) → 全局 indoorSegments[] 用于 Player 灰条
  resetPlayback(): currentTs = startTs, playing = false

播放:
  当 playing = true, 每 frame (60Hz?)  currentTs += deltaMs * speed
  trajectoryRenderer.setPlaybackProgress(currentTs)
  → 重新计算每条 polyline 的"已播/未播"分段
  → 当前位置 marker 重定位 (插值: 找到最近的两个点, 线性插值 lng/lat)
  → indoorSegments 命中时 marker hide + toast (debounced)
  当 currentTs >= endTs, playing = false (自动停)

逐帧:
  prev: currentTs = max(startTs, points 中 < currentTs 的最近 ts)
  next: currentTs = min(endTs, points 中 > currentTs 的最近 ts)
```

### 2.10 Mock 数据扩展 (mock.js)

现有 `getTrajectory` 返回单目标 outdoor/indoor 混合假轨迹 (60 点, 1/3 outdoor + 1/3 indoor + 1/3 outdoor). Sprint 2A 需要:

1. **批量查询**: 新增 `getTrajectoriesBatch(deviceIds, { start, end })` 一次返回多目标
2. **停留点注入**: 每条轨迹随机加 1-2 个停留点 (≥5min, < 5m radius)
3. **多种轨迹模式**: 不止"出门→进楼→回家"模板, 加几个 device-specific 假轨迹脚本
4. **真实时间范围**: 当前 mock getTrajectory 用 query start/end 生成假数据, 已 ok, 保持
5. **抽稀**: 客户端做即可, mock 不需要预抽稀

**API 契约保持** (跟 spec §5.2 一致, 阶段 2 后端落地无缝切):
```js
GET /api/devices/<id>/trajectory?start=...&end=...&simplify=true&epsilon_m=1.0
→ { device_id, start, end, points: [...], stats: {...}, stops: [...] }
```

---

## 3. Sprint 2B 详细设计 (indoor + 抽件)

### 3.1 `IndoorMapRenderer.vue` 抽件

**职责**: 单一 indoor 楼层的渲染核心 — image + 3D 透视 + markers + cluster + spider + cross-floor badges.

**抽离边界 (从 IndoorView 中央)**:
- 抽: 中央渲染 (`.indoor-center / .floor-stage / .floor-orbit / .floor-board / .floor-img / .markers-layer / 所有 marker / cluster / spider 子树`)
- 不抽: 左栏 (区域树 / 楼层列表 / 业态网格) / 右栏 (设备详情面板) / 顶部 (搜索 / 退出) / 底部 (平面/透视/缩放) — 这些是"外壳", 各 consumer 自管
- 不抽: data 加载 (`loadAreas` / `loadFloorDevices`) — 各 consumer 按场景拉数据后 props 传入

**Props**:
```js
{
  floor: Object,            // { id, name, image_path, image_width, image_height, scale, rulerData, ... }
  devices: Array,           // [{ id, name, indoor_pos_x, indoor_pos_y, ... }]
  persons: Array,           // (可选) 人员 markers
  highlightedDeviceId: Number | null,
  highlightedPersonId: Number | null,
  crossFloorMap: Object,    // { [deviceId]: { cross_count } } 跨层关联角标
  // 3D / 视图控制
  viewMode: '2D'|'3D',      // 平面 / 透视
  initialZoom: Number,      // 1.0 默认
  // 渲染选项
  showClusters: Boolean,    // 默认 true
  showSpider: Boolean,      // 默认 true (单击 cluster 展开)
  showLabels: Boolean,      // marker 名称 label 默认 true
  showCrossFloorBadges: Boolean, // 默认 true
  // 主题 (Sprint 2B 暂不实现 light/dark 切换, 沿用 IndoorView 暗色)
  theme: 'dark',            // 预留 'light' 后续做
  // Sprint 2B HistoryTrajectory 新增: 自定义 overlay 槽位 (画轨迹用)
  overlaySlot: null | (vnode | renderFn),  // SVG/Canvas 自由叠加
}
```

**Emits**:
```
device:click      (device)
person:click      (person)
marker:hover      (item, position)
viewport:change   ({ zoom, panX, panY, rotation })  // 让 overlaySlot 同步变换
cluster:expand    (cluster)
cluster:collapse  ()
cross-floor:open  (device)
```

**Slot**:
- `overlay` (default scoped slot) — Sprint 2B HistoryTrajectory 在此画轨迹 SVG. 跟随主图 transform 同步 (通过 viewport:change emit 协调)

**实现复制源**: `IndoorView.vue` 中央部分 (line 127-260 template + 660-850 script + 1745-2120 styles, ~600 行 net), 抽件大小约 800-900 行 (含覆盖层 API).

### 3.2 三处接入改造

**大屏 `IndoorView.vue`**:
- 移除中央渲染代码, 改 `<IndoorMapRenderer :floor="..." :devices="..." :persons="..." @device:click="..." />`
- 左/右/顶/底 外壳保留
- 行数预计 2288 → 1600

**Sprint 1 `IndoorViewEmbedded.vue`** (RealtimePositioning indoor):
- 同 IndoorView, 改用 IndoorMapRenderer
- 移除"exit / props.embedded"那一处 (改新位置)
- 行数预计 2291 → 1600

**Sprint 2 `HistoryTrajectory.vue` indoor 段**:
- 当 trajectory 当前播放点 mode=='indoor', 整页 flip 到 indoor 视图
- 显示 `<IndoorMapRenderer :floor="currentIndoorFloor" :devices="[currentTracked]" :overlay="trajectoryOverlay" />`
- trajectoryOverlay 是 SVG 画"该 indoor 段的轨迹折线" + 当前 marker
- 离开 indoor 段 (回 outdoor 或时间轴拖出该 indoor 段) → flip 回 outdoor LocationMapBase

### 3.3 跨界自动切换 + 幽灵延续

**时机**:
- player 播放推进 currentTs, 监听 trajectory points 当前所在 mode
- mode 由 outdoor → indoor: 整页 flip (透明 fade 300ms) 到 IndoorMapRenderer + outdoor 末点保留半透明圆点 1-2s 后渐隐
- mode 由 indoor → outdoor: flip 回 LocationMapBase outdoor + indoor 末点保留半透明圆点 1-2s 渐隐
- mode 由 indoor → indoor (不同 floor): 切楼层 + 加垂直箭头标方向 (B1F→1F 上箭头, F2→F1 下箭头), 见 §3.4

**flip 实现**:
- HistoryTrajectory.vue 内有 `currentMode: 'outdoor'|'indoor'` ref
- `<LocationMapBase v-if="currentMode==='outdoor'" />` / `<IndoorMapRenderer v-else-if="currentMode==='indoor'" />`
- 切换时父组件加 `<transition name="mode-flip">` 300ms fade

### 3.4 跨楼层垂直箭头

**视觉**:
- 切楼层时, 在 IndoorMapRenderer overlay 上画一个垂直箭头 (固定 right: 80px, top center)
- ↑ 红色 (上行 floor_num 增大)
- ↓ 蓝色 (下行 floor_num 减小)
- 显示 1-2 秒后渐隐
- 同时上一层最后一个轨迹点保留半透明 1-2s 渐隐 (跟跨界幽灵延续同款)

**实现**: 用 `<transition>` + 一次性 v-show + setTimeout 自隐.

### 3.5 统计补齐 (Sprint 2B)

**新增字段**:
- `floor_switches: number` — 跨楼层切换次数 (从 trajectory points 扫描相邻 indoor 点 floor_id 变化)
- `area_dwell_top: [{ area_id, area_name, duration_s }]` — 区域停留 Top 5 (按 area_id 分组累加时长)

**统计面板 TrajectoryStatsCard.vue** 加这两行显示.

### 3.6 删旧 Trajectory.vue

- 当前 `/trajectory` 路由已重定向到 `/location-map/history` (Sprint 0 做的)
- `views/Trajectory.vue` 文件标 deprecated header 在 Sprint 0
- Sprint 2B 完成后 `rm` 文件, commit 时一起

---

## 4. 数据契约

### 4.1 后端 API (mock 模拟 + 阶段 2 真后端)

**`GET /api/devices/<id>/trajectory`** (跟 spec §5.2 一致):
```
?start=...&end=...&simplify=true&epsilon_m=1.0
→ {
  device_id, start, end,
  points: [{ ts, mode, outdoor?, indoor? }],
  stats: { total_distance_m, total_duration_s, floor_switches, area_dwell_top, avg_speed_mps, max_speed_mps },
  stops: [{ start_ts, end_ts, duration_s, mode, outdoor?/indoor? }]
}
```

**`GET /api/projects/<pid>/trajectories/batch`** (新, Sprint 2A 引入):
```
?device_ids=1,2,3&start=...&end=...
→ {
  start, end,
  results: [trajectory, trajectory, ...]  // 跟单条 trajectory 同构
}
```

mock 实现: 走 `Promise.all(deviceIds.map(id => mockGetTrajectory(id, opts)))` 即可.

### 4.2 mock 数据轨迹模板

为演示多目标多模式衔接, mock 内置 4 个 device-specific 轨迹脚本:

- **device 101** (outdoor 主): 全程 outdoor, 在测试区域附近巡回 (约 200m × 200m 范围)
- **device 102** (out→in→out): 路上 outdoor 5min → 进入测试区域 area_id=8 indoor floor_id=18 停 10min → 出来 outdoor 5min
- **device 103** (indoor 跨楼层): 测试区域 area_id=8 indoor, floor 18 → 19 → 20 (1F→2F→3F) 跨 3 层
- **device 104** (停留长): outdoor 5min → 进入 indoor 长时间停 (30min) → 出来

每条轨迹生成 ~60-120 点, 含 1-2 个停留点.

---

## 5. 决策点速览

| # | 决策 | 选择 |
|---|---|---|
| 1 | Sprint 2 拆分 | 2A outdoor 完整 / 2B indoor + 抽件 |
| 2 | 多目标颜色 | 按目标分色 (蓝/紫/橙) + 已播实线/未播虚线 (不再时间渐变) |
| 3 | 整体布局 | 混合: 顶查询条 / 左设备列表 (Sprint 1 复用) / 中地图 / 右统计 + 目标卡片 / 底 Player |
| 4 | 2A indoor 段 | 时间轴标灰 + marker 消失 + toast |
| 5 | indoor 渲染 | 2B 抽 IndoorMapRenderer (三处复用) |
| 6 | 数据源 | mock.js 扩展 (现有 getTrajectory 骨架够), 阶段 2 后端推流落地一起切 |
| 7 | 跨界切换 | 2B 整页 flip 300ms fade + 幽灵延续 1-2s 渐隐 |
| 8 | 跨楼层 | 2B 垂直箭头 + 幽灵延续 |
| 9 | 旧 Trajectory.vue | 2B 落地时 rm |
| 10 | 主题 | 2A 浅色 (跟 RealtimePositioning outdoor 一致) / 2B indoor 沿 IndoorMapRenderer 暗色 |

---

## 6. 验证 (post-deploy)

**Sprint 2A 完成时**:
- 访问 `/location-map/history`
- 选 device 101 + 102 + 103 三个目标
- 时间范围 24h, 查询
- 看到: 3 条不同色的 outdoor 轨迹 + 停留点 + 当前 marker; Player 时间轴 + indoor 段灰条
- 播放: 0.5x/1x/2x/4x/8x 速度切; 时间轴拖拽; 逐帧
- 进入 indoor 段时: marker 消失 + toast "device 102 进入 indoor (Sprint 2B 渲染)"
- 统计面板: 总距离 / 总时长 / 速度 / 停留点列表

**Sprint 2B 完成时**:
- 同上 + indoor 段轨迹可见 (3D 透视 floor plan + 轨迹 SVG 叠加)
- 进 indoor 时 fade 切换 + outdoor 末点 1-2s 幽灵渐隐
- device 103 跨楼层时 floor 切换 + 垂直箭头标方向
- 统计补齐: 楼层切换次数 / 区域停留 Top
- 大屏 `/indoor-screen` 跟 Sprint 1 RealtimePositioning indoor 同时用上抽件, 视觉跟原版一致

---

## 7. 后续

- 本 spec 签字后 → 写 Sprint 2A plan (`docs/plans/2026-05-26-location-map-stage1-sprint2a-plan.md`)
- Sprint 2A 实施 → 验证 → commit + make deploy
- 写 Sprint 2B plan (含抽件设计 + 三处接入改造)
- Sprint 2B 实施 → 验证 → commit + make deploy → 阶段 1 整体收尾
- 然后阶段 2 (后端定位引擎 brainstorming) 开启

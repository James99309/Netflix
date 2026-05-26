# 定位地图模块 — 阶段 1: 业务呈现 spec

**日期**: 2026-05-26
**状态**: brainstorming 完成, 待用户复审
**作者**: Claude (Opus 4.7 1M) + 用户对话沉淀

**项目位置**: 定位引擎三阶段路线之**阶段 1**
- 阶段 1 (当前): 业务呈现 spec — 产出 API 契约 + 视觉规范, **不写代码**
- 阶段 2 (待开启): 后端引擎设计 — 数据模型 + ingest + 推流 + Mock
- 阶段 3 (待开启): 真实数据对接 — 算法 + 网关上报扩展

**前驱文档**:
- `docs/superpowers/specs/2026-05-24-location-map-module-redesign.md` — 当前 LocationMap.vue (818 行) 的重构 spec, 已实现
- `docs/BLE定位技术底层说明.md` — 蓝牙定位物理/算法/参数底盘 (阶段 2/3 算法侧契约)
- `docs/定位规则模块方案.md` — 定位规则配置模块设计
- `memory/project_location_engine_planning.md` — 三阶段路线决策骨架
- `memory/project_pending_features.md` 第 2/5 条 — 设备详情位置 4 规则 / 室内人员定位接入

---

## 1. 范围与不范围

### 1.1 本阶段产出
- 新建 2 个前端模块 (实时定位 + 历史轨迹) 的**业务呈现规格**
- 拆 `LocationMapBase` 公共组件的**职责边界**
- **API 契约草案** (供阶段 2 后端反推 schema 实现)
- 视觉规范 (markers / 卡片 / 楼层立面图 / 跨楼层视觉)
- 路由 / 菜单 / 权限模型变更

### 1.2 本阶段**不**做
- 不写任何前端代码 (本 spec 完成后转 writing-plans 写实施计划, 在阶段 1 的实施子项目里才写代码)
- 不设计后端 schema / 推流通道 / ingest 协议 — 留阶段 2
- 不实现算法 (RSSI 三角定位 / 加权) — 留阶段 3
- 不改造设备详情页 "位置信息" section — 留"定位成果应用阶段"
- 不重做巡更 `PatrolRoutes.vue` — 留后续
- 不改 AlarmCenter 地图视图 — 留后续
- 不重做大屏 `OverviewScreen.vue` — 仅 `LocationMapBase` 让大屏可后续复用

### 1.3 强依赖项 (本 spec 假设这些会落地, 但本期不实施)
- [[project_pending_features]] 第 1 条: 对讲机判活机制 (`device.is_alive` 派生字段) — 离线判定 (决策 13/G4) 依赖此
- [[project_pending_features]] 第 13 条: 权限系统全面清理 — 本期新路由直接走新 RBAC, 不背历史包袱

---

## 2. 模块清单与信息架构

### 2.1 菜单结构变化

```
变更前 (sidebar):
└── 定位地图 → /location-map (LocationMap.vue, 双击进 indoor)

变更后:
└── 定位地图 (父级菜单, 不可直接点击, 点击展开二级)
    ├── 实时定位 → /location-map/realtime
    └── 历史轨迹 → /location-map/history

兼容: /location-map 重定向到 /location-map/realtime
```

### 2.2 代码架构 (决策 1: A 拆公共组件)

```
src/views/location-map/
  ├── RealtimePositioning.vue      ← 二级 A
  ├── HistoryTrajectory.vue        ← 二级 B
  └── components/
      ├── LocationMapBase.vue      ← 公共: 高德 3D + 区域 polygon + indoor 楼层平面图 + marker 容器
      ├── ModeSwitcher.vue         ← 顶部 outdoor/indoor tab + 区域 selector (决策 2)
      ├── FloorElevation.vue       ← 右下楼层立面图 (决策 9)
      ├── DeviceListPanel.vue      ← 左侧设备列表 + chip filters (决策 10)
      ├── DeviceDetailDrawer.vue   ← 右侧详情抽屉 (决策 6) ※ 跟现有设备中心抽屉区分命名
      ├── OutdoorStatsPanel.vue    ← 右上浮卡 + 区域热度 (决策 7)
      └── TrajectoryPlayer.vue     ← 历史轨迹回放控件 (决策 11)
```

### 2.3 LocationMapBase 职责边界 (决策 1)

**LocationMapBase 提供**:
- 高德 3D 地图初始化 (pitch:50, 浅色样式)
- 区域 polygon 绘制 (复用现有 SEVERITY_STYLE 三色)
- indoor 模式切换 (雾覆盖 / 楼层边界 / 平面图 overlay)
- marker 容器 (`indoorMarkerLayerEl`, outdoor marker 也由 Base 管 layer)
- 双击 polygon 进 indoor 事件 (向外抛, 不内含业务逻辑)
- props: `readOnly` (大屏复用时禁交互)

**LocationMapBase 不管**:
- markers 数据来源 (RealtimePositioning / HistoryTrajectory 各自传入)
- 跟踪 / 选中状态 (业务层管)
- 楼层立面图 / 设备列表 / 详情抽屉 (业务层组件)
- 顶部 tab + selector (业务层 ModeSwitcher 组件)

**大屏复用路径 (决策 G3)**: `OverviewScreen.vue` 可在后续重做时通过 `<LocationMapBase :readOnly="true" :areas="..." :markers="..." />` 复用. 大屏端零修改通过 props 传 readOnly=true.

---

## 3. 实时定位 (RealtimePositioning.vue)

### 3.1 布局总览

```
┌─────────────────────────────────────────────────────────────┐
│ [室外][室内]  区域: [▼XXX]  ⌚ 1Hz live  ⊞ 概览(右上浮卡)   │ ← ModeSwitcher (决策 2)
├──┬──────────────────────────────────────────────────────┬──┤
│设│                                                       │详│
│备│              主地图视图                                │情│
│列│              (markers / cluster)                      │抽│
│表│                                                       │屉│
│过│                                          ┌────┐       │  │
│滤│                                          │楼层│       │  │
│  │                                          │立面│       │  │
│  │                                          └────┘       │  │
└──┴──────────────────────────────────────────────────────┴──┘
   左 ~280px (可折叠)              右下立面图               右 ~360px
   (决策 10)                       (决策 9, 仅 indoor)      (决策 6, 选中时)
```

### 3.2 模式切换 (决策 2: B 顶部 tab + selector + 双击辅助)

- 顶部一行: `[室外] [室内]` 大 tab + 区域 selector (下拉)
- 双击 polygon 保留作为快捷入口 (沿用现有 LocationMap.vue 行为)
- 切换状态行为 (决策 3: C 智能跟随):
  - **outdoor 选了室内人员** → 切 indoor 时**自动跳该人员楼层** + viewport 聚焦 marker
  - **outdoor 选了室外人员** → 强制切 indoor 时清空选中, 显式提示 "目标在室外, 已取消跟踪"
  - **indoor 选了人员** → 切 outdoor 保留选中, viewport 飞到该人员**所属区域**

### 3.3 markers 视觉 (决策 5: B icon + 状态环)

层叠规范 (从内到外):
1. **本体**: 设备类型 SVG icon (复用 `icon_assets` 库)
2. **status 环** (外圈一道 color ring):
   - 在线 → 绿色静态
   - 告警 → 红色 + **呼吸 pulse 动画** (CSS keyframes scale 1.0→1.1→1.0, 1.5s loop)
   - 离线 → 灰色 + opacity 0.4 (决策 G4: 15min 内保留, 之后隐藏)
3. **跟踪高亮环** (仅选中时, 在 status 环外):
   - 蓝色 + 较粗描边 (3px)
4. **拖尾** (仅跟踪时, 决策 4):
   - 历史轨迹点 3-10s 渐隐 (opacity 1.0→0.0 over 5s)
   - 5-10 个点连成线 (实线渐变 alpha)

### 3.4 目标跟踪 (决策 4: B 多目标 ≤5 + 单 follow + 群体视图)

- 多选上限: **5 个** (超过提示 "已达 5 个上限, 请先取消其他")
- 选中方式 (3 种入口):
  - **列表 checkbox** (左侧 DeviceListPanel)
  - **marker 单击** (单选, 按 Ctrl/Cmd 多选)
  - **抽屉按钮** "开始跟踪"
- **Primary follow** 概念:
  - 选中目标列表中, 1 个为 "primary" (默认: 最新选中的)
  - primary 高亮环额外加白色内描边
  - viewport 默认 follow primary
  - 用户可点击其他选中项的"⭐" 切换 primary
- **群体视图**: 右上角"⊞ 全部框选" 按钮, 一键 bounding box auto-fit 全部选中目标
- **拖尾**: 仅选中目标显示, 默认时长 5s (实施 plan 阶段可在 3-10s 范围内定终值)

### 3.5 详情抽屉 (决策 6: B tooltip + 抽屉)

- **触发**:
  - hover marker → 简略 tooltip ("设备名 + 状态" 两行, ~150ms 延迟)
  - 单击 marker → 选中 + 右侧抽屉打开 (NfDrawer 形态, 宽 360px)
- **多目标 (≤5) 时**: 抽屉顶部 tabs 切换显示各目标
- **字段** (从上到下):
  | 字段 | 来源 |
  |---|---|
  | 设备名 + ID (可复制 icon) | `devices.name`, `devices.device_code` |
  | 类型 icon + 类型名 | `devices.product_type_id` → `product_types.name` |
  | 在线状态徽章 (大色块) + 最后心跳时间 | `device.is_alive` (依赖 pending_features #1), `device.last_heartbeat_at` |
  | 位置 (按当前模式):  |  |
  |  - outdoor: `lng, lat` (+ 项目内位置描述) | 实时位置接口 (见 §5) |
  |  - indoor: 区域 → 楼层 → `(x, y) m` + 最近信标点 | 实时位置接口 |
  | 电量 (条形 0-100%) | `device.battery_percent` |
  | 信号强度 (条形, 如数据源有) | `device.signal_strength` (可空) |
  | 所属系统 + 网关 | `device.system_id`, `device.gateway_id` |
  | 快捷按钮区: | |
  |  [开始跟踪] / [停止跟踪] | 改本地选中状态 |
  |  [查看历史轨迹] | 跳 `/location-map/history?device_id=X&range=24h` |
  |  [跳到该楼层] (仅 outdoor 选中室内设备时显示) | 触发智能跟随逻辑 |
  |  [设备详情] | 跳现有 DeviceDetailDrawer (设备中心抽屉) |

### 3.6 室外统计面板 (决策 7: B 右上浮卡 + 区域热度)

- **位置**: 右上角浮卡, 可折叠 (默认展开). 详情抽屉打开时被遮可接受
- **浮卡内容** (从上到下):
  1. 概览徽章: `在线 X / 离线 Y / 告警 Z` 三个大数字 + 色块
  2. 区域分布列表 (折叠卡片):
     - 各区域设备数 + 告警数 + 在线率
     - 点击区域 → viewport 飞到该区域中心
  3. (可选) 时序小图: 最近 1h 在线数 + 告警数双线 sparkline
- **地图叠加**: 区域 polygon 按 `alarm_severity` 染色 (沿用现有 SEVERITY_STYLE 三色)

### 3.7 markers cluster (决策 8: B zoom 自动)

- zoom < 14 (区域级以上) → 聚合
- zoom ≥ 14 (建筑级) → 散开
- 用 `AMap.MarkerCluster`
- cluster marker = 圆形数字徽章 (设备数)
- cluster 色环 = 该 cluster 内**最严重的设备状态** (含告警则红, 否则绿)
- 点击 cluster → zoom in 到能展开的级别

### 3.8 室内楼层切换 + 跨楼层 (决策 9: B 楼层立面图)

**位置**: 右下角, 详情抽屉打开时压到左下角自适应.

**视觉**: vertical stack 小立面图, 每层一个色块:
- 色块高度: 模拟楼层位置 (F1 在最下)
- 色块叠加:
  - 该层人员数 badge (右下角小数字)
  - 告警色边 (有告警则该层色块红边)
- 当前楼层: 实色高亮
- 选中目标所在层: 蓝色高亮 + 闪烁 (CSS opacity 1.0↔0.4, 1s loop)
- 当前层 ≠ 目标层时: **主视图浮提示**: "已选目标在 F3 [点击跳转]"

**点击**: 切换楼层 (异步加载该层平面图)

### 3.9 快速查找 + 过滤 (决策 10: B 左侧列表 + chip filters)

**左侧 DeviceListPanel** (可折叠面板):
- 默认展开/折叠规则:
  - outdoor: 折叠 (省视野)
  - indoor: 展开 (快速查找重点)
  - 用户可手动 toggle (折叠按钮 在 panel 头部)
- **顶部**: 全局搜索框 (按设备名/code 模糊匹配)
- **chip filters** (多选, 可组合):
  - 类型 (对讲机 / 信道机 / 远端机 / 信标 / ...)
  - 状态 (在线 / 离线 / 告警)
  - 系统
  - 区域
- **列表项**:
  - icon (类型) + 名 + 状态 dot + 楼层标签 (indoor 时)
  - hover 高亮地图上对应 marker
  - 单击: viewport 飞到 marker + 选中 + 自动开抽屉
  - checkbox (左侧): 多选加入跟踪

### 3.10 数据刷新 (决策 G4 + 实时性)

- **实时位置**: 1Hz SSE 推送 (具体复用 `telemetry_broadcaster` 还是 `sse_hub` 还是新建 channel 由阶段 2 决定; 本 spec 仅要求**契约稳定**: 接口形如 §5.1)
- **设备列表**: 初始 HTTP GET, 之后增量更新 (SSE 同源)
- **离线设备**: 灰色 + opacity 0.4 保留最后位置; **N=15min 后隐藏** (N spec 可调, 写 config)
- **跨标签同步**: 不要求 (单标签会话即可)

---

## 4. 历史轨迹 (HistoryTrajectory.vue)

### 4.1 布局总览

```
┌─────────────────────────────────────────────────────────────┐
│ 目标: [设备A] [设备B] [+]  时间: [近24h▼] [起▼-止▼]  [查询] │ ← 查询条
├──┬──────────────────────────────────────────────────────┬──┤
│统│                                                       │目│
│计│              主地图视图                                │标│
│面│              (轨迹 渐变色线)                           │卡│
│板│                                          ┌────┐       │片│
│  │                                          │楼层│       │  │
│  │                                          │立面│       │  │
│  │                                          └────┘       │  │
├──┴──────────────────────────────────────────────────────┴──┤
│ [▶] 0.5x 1x 2x 4x 8x  [─────●──] 时间轴 14:23:05  逐帧 ←→  │ ← TrajectoryPlayer (决策 11)
└─────────────────────────────────────────────────────────────┘
```

### 4.2 查询 (决策 11: B 完整多目标)

- **目标选择**: 多选 ≤3 (UX 上比实时定位的 5 紧, 历史叠加更乱)
  - 入口: 顶部 chip + 点击设备列表添加 (跟实时定位共享 DeviceListPanel, 但单击=添加不是选中跟踪)
- **时间范围**:
  - 预设: 最近 1h / 6h / 24h / 7d
  - 自定义: 起止时间 picker
- **密度**:
  - 自动抽稀 (轨迹点 > 1000 时启用)
  - 道格拉斯-普克平滑 (epsilon 默认 1m, spec 可调)

### 4.3 视觉 (决策 11: B + 决策 12: B 幽灵延续)

- **轨迹本体**:
  - 按时间渐变色: 蓝 (旧) → 红 (新), 沿时间轴线性
  - 已播部分: 实线 (alpha 1.0)
  - 未播部分: 虚线 (alpha 0.3)
- **当前位置 marker**: 跟实时定位同款 (决策 5: icon + 状态环) + 播放指示动画 (光圈)
- **停留点**:
  - 阈值: 连续 ≥5min 在 < 5m 半径内
  - 视觉: 大圆圈 + 时长 label ("12min")
- **室外 ↔ 室内切换 (决策 12: B 幽灵延续)**:
  - 回放经过边界点时: 主视图 zoom in 进建筑 (~500ms 动画), 切到 indoor
  - **室外段尾保留半透明"幽灵" 1-2s** 然后渐隐 (能看到"刚才从哪进来")
  - 反向同理
- **跨楼层切换 (决策 12: B 幽灵延续)**:
  - 立面图: **垂直箭头连线** 显示 F1→F2 (上行) 或 F2→F1 (下行) 方向
  - 主视图: 上一层最后一个轨迹点保留半透明 1-2s 后渐隐
  - 当前层轨迹起点闪烁 (CSS pulse 2 次)

### 4.4 回放控件 (TrajectoryPlayer)

- **底部 dock** (整页底部, full-width):
  - 播放/暂停按钮
  - 速度档位: 0.5x / 1x / 2x / 4x / 8x
  - 时间轴 progress bar (可拖动)
  - 当前时间显示 (绝对时间, e.g. "2026-05-25 14:23:05")
  - 逐帧: 键盘 ← → 按帧前进/后退 (1 frame = 1 个轨迹点)
- **多目标同步**:
  - 时间轴**共享**, 所有目标按同一时间轴同步播放
  - 各目标按自己的时间范围有/无轨迹点 (无则不显示当前 marker)

### 4.5 统计面板 (左侧)

- 顶部 tab 切换"当前目标"  (多目标时)
- 内容:
  - 总距离 (km / m 自适应单位; 室内段按 (x,y) 米直接累加, 室外段按 Haversine 转米累加, 跨模式分段算总和)
  - 总时长 (HH:MM:SS)
  - 楼层切换次数
  - 区域停留时长 Top N (饼图或条形, Top 5)
  - 平均速度 / 最大速度 (km/h)
- 多目标时: 各目标独立统计 (tab 切换)

---

## 5. API 契约草案 (阶段 2 后端反推)

### 5.1 实时位置接口

#### `GET /api/devices/<id>/position`
派生接口, 返回设备**实时位置**.

请求参数: 无 (路径参数 device_id).

响应 (200):
```json
{
  "device_id": 123,
  "mode": "indoor",            // "outdoor" | "indoor" | "static" | "unknown"
  "ts": "2026-05-26T14:23:05Z",
  "outdoor": {
    "lng": 121.4737,
    "lat": 31.2304
  },
  "indoor": {
    "area_id": 5,
    "area_name": "A 楼",
    "floor_id": 12,
    "floor_label": "F3",
    "x": 23.5,                  // 米, 楼层图原点
    "y": 17.8,
    "nearest_beacon_id": 88,    // 最近信标点 device id
    "nearest_beacon_name": "信标-A3-08",
    "distance_to_beacon_m": 3.2
  },
  "source": "engine",           // "engine" | "static" (静态设备直接走 device.location_*)
  "is_stale": false             // 心跳超时则 true
}
```

`mode` 决定哪一块字段有效:
- `outdoor`: 只 `outdoor` 字段
- `indoor`: 只 `indoor` 字段
- `static`: 静态设备 (信道机/信标点本身), `indoor` 或 `outdoor` 之一, 来自 `device.location_*` 字段
- `unknown`: 无定位能力或无数据

#### `GET /api/projects/<pid>/positions/snapshot`
项目级位置快照, 用于初始加载主视图所有设备.

请求参数:
- `device_type` (可选, 多选): 过滤设备类型
- `floor_id` (可选): 仅 indoor 模式用
- `mode` (可选): "outdoor" | "indoor"

响应 (200):
```json
{
  "ts": "2026-05-26T14:23:05Z",
  "items": [
    { "device_id": 123, "mode": "indoor", "indoor": { ... } },
    ...
  ],
  "total": 45
}
```

#### `SSE /api/projects/<pid>/positions/stream`
实时位置推送通道.

事件类型:
- `event: position_update`
  ```json
  {
    "ts": "2026-05-26T14:23:05Z",
    "items": [
      { "device_id": 123, "mode": "indoor", "indoor": { ... } },
      ...
    ]
  }
  ```
- `event: position_lost` (设备离线达到判定阈值)
  ```json
  {
    "ts": "...",
    "device_id": 123,
    "last_known": { "mode": "indoor", "indoor": { ... }, "ts": "..." }
  }
  ```
- `event: keepalive` (15s 无更新, SSE comment)

### 5.2 历史轨迹接口

#### `GET /api/devices/<id>/trajectory`
单设备历史轨迹.

请求参数:
- `start` (必, ISO timestamp)
- `end` (必, ISO timestamp)
- `simplify` (可选, bool, default true): 是否做道格拉斯-普克平滑
- `epsilon_m` (可选, float, default 1.0): 平滑参数

响应 (200):
```json
{
  "device_id": 123,
  "start": "2026-05-25T00:00:00Z",
  "end": "2026-05-26T00:00:00Z",
  "points": [
    {
      "ts": "2026-05-25T08:12:34Z",
      "mode": "outdoor",
      "outdoor": { "lng": 121.47, "lat": 31.23 }
    },
    {
      "ts": "2026-05-25T08:13:01Z",
      "mode": "indoor",
      "indoor": { "area_id": 5, "floor_id": 12, "x": 23.5, "y": 17.8 }
    },
    ...
  ],
  "stats": {
    "total_distance_m": 1234.5,
    "total_duration_s": 86400,
    "floor_switches": 5,
    "area_dwell_top": [
      { "area_id": 5, "area_name": "A楼", "duration_s": 36000 },
      ...
    ],
    "avg_speed_mps": 0.8,
    "max_speed_mps": 3.2
  },
  "stops": [
    {
      "start_ts": "...",
      "end_ts": "...",
      "duration_s": 720,
      "mode": "indoor",
      "indoor": { "area_id": 5, "floor_id": 12, "x": 23.5, "y": 17.8 }
    }
  ]
}
```

### 5.3 项目级统计接口

#### `GET /api/projects/<pid>/positions/stats`
实时定位的右上浮卡数据.

响应 (200):
```json
{
  "ts": "...",
  "overview": {
    "online": 42,
    "offline": 8,
    "alarm": 3
  },
  "areas": [
    {
      "area_id": 5,
      "area_name": "A楼",
      "device_count": 18,
      "alarm_count": 1,
      "online_rate": 0.94,
      "alarm_severity": "warning"  // 复用现有 SEVERITY 模型
    }
  ],
  "timeseries_1h": [    // 可选 (浮卡 sparkline)
    { "ts": "...", "online": 42, "alarm": 3 }
  ]
}
```

### 5.4 静态设备说明

静态设备 (信标点 / 定位天线 / 信道机 / 远端机等 `fixed_position=true`):
- 不进入定位引擎
- `GET /api/devices/<id>/position` 返回 `mode: "static"`, 字段来自 `devices.location_*` (`area_id`, `floor_id`, `indoor_pos_x/y` 或 `lng/lat`)
- 在 SSE stream 中**不会推送** (位置永不变), 初始 snapshot 包含

---

## 6. 权限模型 (决策 13/G2: B 双权限)

### 6.1 新增 permissions

| code | module | label | description |
|---|---|---|---|
| `location:view` | map | 查看定位地图 | 进入定位地图模块, 看实时定位, 进行目标跟踪 |
| `location:history` | map | 查看历史轨迹 | 进入历史轨迹二级菜单, 查询/回放他人轨迹 |

### 6.2 4 个内置角色默认分配

| Role | location:view | location:history |
|---|---|---|
| admin | ✓ | ✓ |
| engineer | ✓ | ✓ |
| operator | ✓ | ✓ |
| viewer | ✓ | ✗ |

(用户复审可调)

### 6.3 路由层

所有新增路由用 `@permission_required('location:view')` 或 `@permission_required('location:history')`, **不沿用旧 `@role_required` 模式** (避免本期把权限清理债增加).

---

## 7. 路由变更

`src/router/index.js`:
```js
{ path: '/location-map', component: () => import('@/views/location-map/Layout.vue'),
  meta: { title: '定位地图', requiresPermission: 'location:view' },
  children: [
    { path: '', redirect: '/location-map/realtime' },
    { path: 'realtime', name: 'LocationRealtime',
      component: () => import('@/views/location-map/RealtimePositioning.vue'),
      meta: { title: '实时定位', requiresPermission: 'location:view' } },
    { path: 'history', name: 'LocationHistory',
      component: () => import('@/views/location-map/HistoryTrajectory.vue'),
      meta: { title: '历史轨迹', requiresPermission: 'location:history' } },
  ]
}
```

旧路由兼容:
- `/personnel-locations` → `/location-map/realtime`
- `/my-project/locations` → `/location-map/realtime`

菜单 (`MainLayout.vue`):
```js
{ label: '定位地图', icon: Map, children: [
  { path: '/location-map/realtime', label: '实时定位' },
  { path: '/location-map/history', label: '历史轨迹' },
]}
```

---

## 8. 阶段 2 后端 schema 反推提示

本 spec 在阶段 2 brainstorming 时供后端设计参考, 关键反推:

| 接口 / 字段 | 后端 schema 暗示 |
|---|---|
| `position_update` 1Hz 推送, 每个 device 一帧 | 需要 "当前位置" 摘要表 (覆盖式 UPSERT), 不是只往时序表插 |
| `mode: outdoor/indoor` 区分 | 需要单字段表达, 不能用两个独立位置字段 |
| `indoor.nearest_beacon_id` + `distance_to_beacon_m` | 算法输出需保留最近信标信息 |
| `trajectory` 接口含 `stats` + `stops` | 历史接口需算 stats 和 stops, 不能只 SELECT raw 点; 或在 ingest 时预算落库 |
| `is_stale` 字段 | 心跳超时判定逻辑, 依赖 pending_features #1 |
| `simplify` + `epsilon_m` | 历史接口需服务端做道格拉斯-普克, 不是前端做 |
| SSE `position_lost` 事件 | 需要心跳超时检测 (定时器 + 阈值) |
| 静态设备 `mode: static` 不进引擎 | ingest 路径需区分: 信标点的位置不写实时位置表 |
| Mock 推流器需输出真实 SSE 帧 | 阶段 2 Mock 服务实现要严格按本契约, 否则前端切真后端会破 |

---

## 9. 决策点速览 (13 决策, 用户全签)

| # | 决策点 | 选择 |
|---|---|---|
| 1 | LocationMap.vue 处置 | A 拆 `LocationMapBase` 公共组件 |
| 2 | 室内外切换 | B 顶部 tab + selector + 双击辅助 |
| 3 | 切换状态保留 | C 智能跟随 (选中目标驱动) |
| 4 | 目标跟踪 | B 多目标 ≤5 + 单 follow + 群体视图 |
| 5 | markers 视觉 | B icon + 状态环 + pulse/灰透/蓝高亮 |
| 6 | 详情卡片 | B tooltip + 右侧抽屉 |
| 7 | 室外面板 | B 右上浮卡 + 区域热度染色 |
| 8 | markers cluster | B zoom 自动 cluster |
| 9 | 楼层切换 | B 右下角立面图 + 跨楼层闪烁 |
| 10 | 查找过滤 | B 左侧列表 + chip filters |
| 11 | 历史轨迹整体 | B 完整多目标 (≤3) + 渐变色 + 停留点 5min + 完整统计 |
| 12 | 室内外/跨楼层视觉 | B 单视图 + 幽灵延续 1-2s + 立面图垂直箭头 |
| 13 | 权限 (G2) | B 双权限 `location:view` + `location:history` |
| -  | 大屏关系 (G3) | B 共享 `LocationMapBase` (大屏 readOnly props) |
| -  | 离线策略 (G4) | C 灰透 15min + 之后隐藏 (N 可配置) |

---

## 10. 后续

- 用户复审本 spec → 如有调整, 修订 → 再签
- spec 签字后, 转 `superpowers:writing-plans` 写**阶段 1 实施计划** (即真正的前端代码改动 plan)
- 阶段 1 落地完成后, 开启阶段 2 brainstorming (后端引擎)

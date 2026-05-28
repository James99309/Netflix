# 历史轨迹模块沉浸式重构设计 (Spec)

**日期**: 2026-05-28
**蓝本**: [2026-05-28-realtime-positioning-immersive-redesign.md](2026-05-28-realtime-positioning-immersive-redesign.md) (RTP-IMMERSIVE, 已交付 commit 867402b)
**适用范围**: 仅历史轨迹模块 (`/location-map/history`)
**关联模块**: 大屏 / 实时定位 (本轮不动, 仅可能因共享组件被动微调)

---

## §0 决策摘要 (用户已签字)

| # | 决策 | 选定 |
|---|------|------|
| D1 | 重构范围 | **适中: 主体浮窗化** (HistoryIndoorView 浅色+浮窗 + HistoryTrajectory 主框架沉浸式重排 + outdoor 玻璃主题 + Trajectory* 3 组件浮窗位调整) — 工作量 8-12 task |
| D2 | 7 浮窗位映射 | 全照 RTP-IMMERSIVE 套餐 + 底部新增 TrajectoryPlayer 全宽浮窗 (替代 TrackingChipBar 位) + 抽屉位放 TrajectoryStatsCard + 右上"概览"换成"查询配置" |
| D3 | mode 切换驱动 | 保留**自动 flip** (`_evaluateModeFlip(ts)` 由播放进度触发), 不加 ModeCapsule 手动 toggle (自动+手动会打架) |
| D4 | mode 切换过渡 | 保留现状 `.mode-flip` 1.5s opacity crossfade, **不接 cinematicTransition** (历史 flip 是被动播放触发, 不是用户体感动作) |
| D5 | MapToolbar 内容 | 简化版 3 icon: ⟲ 复位 (fit outdoor bounds) / ⌖ 回到当前播放点 (单次 panTo active 目标当前 ts) / ⛶ 全屏; 去掉图层+测距 placeholder |
| D6 | 三方独立 | 改 HistoryIndoorView 不影响大屏 IndoorView / 实时定位 IndoorViewEmbedded; 共享 LocationMapBase 已含 RTP-IMMERSIVE 的扩展 hook |
| D7 | DeviceListPanel 复用 | 已通过 RTP-IMMERSIVE 升级 (分组/视图/popover/收起), 本 sprint **不再动**, `clickAction='addToQuery'` 行为保持 |

---

## §1 目标与原则

### 1.1 目标

1. **视觉跟实时定位对齐** — 玻璃浮窗 + 浅色 indoor + 7 浮窗位框架, 同一模块两个子页面体感一致
2. **保留历史轨迹独有交互** — 时间轴回放 / 自动 mode-flip / 多目标统计 / 抽稀
3. **共享组件不冗余** — DeviceListPanel/LocationMapBase 直接复用 RTP-IMMERSIVE 成果

### 1.2 原则

- **沉浸式优先**: 删除 chrome bars (顶部 TrajectoryQueryBar 横条 + history-toolbar), 全部浮窗化
- **玻璃质感贯穿**: 共用 `--lmg-*` token + `.lmg-panel`
- **三方独立**: HistoryIndoorView 改动不传染大屏/实时定位 (它本来就是 Sprint 2B Plan B 复制的独立副本)
- **YAGNI**: 不加跟踪/marker hover tooltip/cinematic 等历史轨迹场景下无意义的元素
- **不动后端**: positionsService.getTrajectoriesBatch 接口契约保持

### 1.3 不在范围

- 大屏 `/overview-screen` 和 `/indoor-screen` 完全不动
- 实时定位 `/location-map/realtime` 完全不动 (RTP-IMMERSIVE 已交付)
- DeviceListPanel 本轮**不再修改** (已通过 RTP-IMMERSIVE 升级, 历史轨迹自动跟齐)
- markerRenderer / cinematicTransition / TrackingChipBar / DeviceMarkerTooltip / DeviceDetailDrawer (实时定位专属, 历史轨迹不引用)
- 后端 API 与 positionsService 协议
- 增加新功能 (例如轨迹分段统计 / 速度热力图 / 多日叠加 — 都是后续 ticket)

---

## §2 视口分区与浮窗布局

### 2.1 红框范围

历史轨迹路由内容区 (`PageLayout` 内部, 跟实时定位同等的红框范围, 不动全局 sidebar / header)。

### 2.2 浮窗 6 区位 (含 1 新增)

区位编号沿用 RTP-IMMERSIVE (方便对照查), 跳过的号是历史轨迹不需要的:
- (4) DeviceMarkerTooltip — 历史轨迹的 marker 是 ts-driven 播放头, 不用 hover tooltip
- (6) TrackingChipBar — 历史轨迹无 tracking 概念
- (8) 新增 TrajectoryPlayer 全宽底部 — RTP-IMMERSIVE 这位是 (6) 左下小芯片条

```
┌────────────────────────────────────────────────────────────────────────┐
│ ┌──────────────────┐                        ┌────────────────────┐ │
│ │ 历史轨迹          │ ← (1) 左上标题胶囊     │ 查询配置           │ │ ← (2) 右上查询配置
│ │ ●●  上海中心 ▾   │                        │ 设备: ✓张三✓李四  │ │
│ │ auto-flip indicator│                        │ 时间: [24h ▾]     │ │
│ └──────────────────┘                        │ [▶ 查询]   清空    │ │
│                                              └────────────────────┘ │
│ ┌─┐                                                                  │
│ │设│ ← (3) 左设备列表                       ┌──────────────────┐ │
│ │备│   (复用 DeviceListPanel,                │ 统计              │ │ ← (5) 右抽屉
│ │列│    clickAction='addToQuery')            │ 张三 12km 2h30m   │ │   TrajectoryStatsCard
│ │表│   默认收起 36px 竖条                    │ 李四 8km 1h50m    │ │
│ │ ▶│                                          │ 王五 ...           │ │
│ └─┘                                          └──────────────────┘ │
│                                                                      │
│                                                  ┌──────────────┐  │
│                                                  │ ⟲ ⌖ ⛶        │  │ ← (7) 右下 MapToolbar
│                                                  │ 100% zoom    │  │   简化版
│                                                  └──────────────┘  │
│                                                                      │
│ ┌──────────────────────────────────────────────────────────────────┐ │
│ │ ⏵ 00:00 ━━━━●━━━━━━━━━━━━━━━━━ 23:59  [1x▾] ⏮⏯⏭             │ │ ← (8) 底部全宽
│ │       indoor 段标灰 ████  ██  ██                                 │ │   TrajectoryPlayer
│ └──────────────────────────────────────────────────────────────────┘ │
└────────────────────────────────────────────────────────────────────────┘
```

| 区位 | 浮窗 | RTP-IMMERSIVE 对应 | 默认状态 |
|------|------|---|---|
| (1) 左上 | TitleCapsule | ModeCapsule | 永久, 含模式指示 (无手动切) |
| (2) 右上 | TrajectoryQueryBar 浮窗化 | OverviewPanel | 查询前展开, 查询后可折叠 head |
| (3) 左中 | DeviceListPanel | DeviceListPanel | 默认收起 36px 竖条 (跟 outdoor 模式 RTP-IMMERSIVE 一致) |
| (5) 右中 | TrajectoryStatsCard 浮窗化 | DeviceDetailDrawer | 仅 hasQueried=true 时显示 |
| (7) 右下 | MapToolbar 简化版 | MapToolbar | 永久, 3 icon |
| (8) 底部 | TrajectoryPlayer 浮窗化 | (新增, RTP-IMMERSIVE 这位是左下 TrackingChipBar) | 仅 hasQueried=true 时显示 |
| (overlay) | HistoryIndoorView | IndoorViewEmbedded | 仅 currentMode='indoor' 时挂载 |

### 2.3 z-index 复用

沿用 `styles/location-map-glass.css` 的 lmg-z-* (已在 RTP-IMMERSIVE 建立):
- (1) `lmg-z-capsule` (40)
- (2) `lmg-z-overview` (30) — query bar 占这位
- (3) `lmg-z-list` (50)
- (5) `lmg-z-drawer` (60) — stats card 占这位
- (7) `lmg-z-toolbar` (45)
- (8) `lmg-z-tracking` (45) — player 占这位
- (overlay) HistoryIndoorView 浮窗化后内部 z-index 跟 IndoorViewEmbedded 一致 (50/60 for left/right panels)
- transition 现有 mode-flip CSS 走默认 z, 不冲突

---

## §3 (1) 左上标题胶囊 (TitleCapsule)

### 3.1 跟 ModeCapsule 的差异

ModeCapsule (RTP-IMMERSIVE) 是 "页面标题 + 室外/室内 segment + 区域 select", 用户可手动切 mode。

TitleCapsule (历史轨迹) 是 "页面标题 + 模式指示器 + 区域 select", **不允许手动切 mode**:
- 自动 flip 在播放过程中由 `_evaluateModeFlip(ts)` 触发, 用户手动 toggle 会跟自动机制打架, 反而不直观
- 模式指示器: `●●` 双圆点 cyan→amber 表示当前是 outdoor / indoor (按当前 currentMode 显)
- 区域 select 保留: outdoor 时可点击 panTo, indoor 时可点击切区域

### 3.2 实现选择

| 选项 | 评价 |
|------|------|
| A. 复用 ModeCapsule 加 `disabled` prop | 简单但 ModeCapsule 是实时定位专用语义 |
| B. **新建 TitleCapsule.vue** | 推荐 — 干净分离, 跟 ModeCapsule 各演化 |
| C. 把 TitleCapsule 跟 ModeCapsule 抽公共底层组件 | 过度抽象, YAGNI |

**选 B**.

### 3.3 Props/Emits

```
props:
  mode: 'outdoor' | 'indoor'       // 只读, 显示当前 mode
  selectedAreaId: number | null
  areas: Array<{id, name}>
  pageTitle: string                // 默认 "历史轨迹"
emits:
  update:selectedAreaId (id)
```

### 3.4 布局草图

```
┌─────────────────────────────────────────────┐
│ 历史轨迹  ●● outdoor   上海中心 ▾          │  height 40px
└─────────────────────────────────────────────┘
```

- `●●` 双圆点: outdoor 时左圆 cyan + 右圆灰; indoor 时左圆灰 + 右圆 cyan (1.5s 切换有 transition)
- "outdoor/indoor" 文字小字提示 + 切换有 fade
- 不显示 segment toggle (按 D3 不允许手动)

---

## §4 (2) 右上"查询配置"浮窗

### 4.1 现状

`TrajectoryQueryBar.vue` (199 行) 当前是顶部一行 chrome:
```
[设备 ✓张三 ✓李四] [时间 24h ▾] [开始-结束 datetime 输入] [查询] [清空]
```

### 4.2 浮窗化后

复用 `TrajectoryQueryBar.vue` 现有结构, 仅:
- 改根元素 class 为浮窗形态 (`position: absolute; top:16; right:16; lmg-panel`)
- 玻璃化 (移除 chrome 风格 `background: #fff; border-bottom`)
- 加 head 折叠 ▾ (查询前默认展开, 查询后折叠为 head 一行 "查询配置 ✓张三 ✓李四 · 24h")
- 设备勾选行从横向滚动改成 chip wrap

### 4.3 折叠后内容示例

```
┌────────────────────────────┐
│ 查询配置  ✓2 · 24h    ▾   │  仅 head, 40px
└────────────────────────────┘
```

### 4.4 关键改动

- TrajectoryQueryBar template/script 主体不动 (设备勾选/时间范围/查询逻辑全部保留)
- 仅外壳 CSS + 加 collapsed state 控制
- 跟 HistoryTrajectory 父级的 `v-model:selected-device-ids` / `v-model:time-range` / `@query` 接口完全不变

---

## §5 (5) 右抽屉 TrajectoryStatsCard 浮窗化

### 5.1 现状

`TrajectoryStatsCard.vue` (175 行) 当前在三栏右栏 (`position: relative`), 显示 3 目标 tabs + 距离/时长/速度/停留统计。

### 5.2 浮窗化

跟 RTP-IMMERSIVE 抽屉同套路:
- 外壳 absolute (`top: 72px + 概览高; right: 16; bottom: 底部 player 高 + 16`)
- 玻璃化
- 仅 `trajectoriesMap.size > 0` 显示 (查询前隐藏)
- 内容 + tabs 完全不动

### 5.3 内部样式微调

- chrome 风格 `background: #fff; border-left` → 玻璃 panel
- 行内边框跟着主题 token

---

## §6 (8) 底部全宽 TrajectoryPlayer 浮窗化

### 6.1 现状

`TrajectoryPlayer.vue` (182 行) 当前底部 chrome bar:
```
[⏮][⏯ ▶][⏭] [▰▰▰●━━━━━━] [00:00/23:59] [1x▾]
indoor 段标记 ████  ██
```

### 6.2 浮窗化

```
┌──────────────────────────────────────────────────────────────────┐
│ ⏵  00:00 ━━━━●━━━━━━━━━━━━━━━━ 23:59  [1x▾] ⏮ ⏯ ⏭          │ 56px
│       indoor 段标灰 ████  ██  ██                                 │ 距左/右/底 各 16px
└──────────────────────────────────────────────────────────────────┘
```

- 外壳 `position: absolute; left: 16; right: 16; bottom: 16` (全宽减 32px)
- 玻璃化 + 0.96 不透明 (时间轴信息是核心, 跟 tooltip 同优先级要求高可读)
- 仅 `hasQueried=true` 显示
- 时间轴/控制/indoor 段标记 内容不变
- 跟 DeviceListPanel/TrajectoryStatsCard 的 z-index/位置无冲突 (player 在底, list 在左中, stats 在右中, 互不重叠)

### 6.3 跟左下/右下其他浮窗的距离规则

- TrajectoryPlayer 占 (8) 底部全宽位
- (7) MapToolbar 占 (右下) — 但 player 也占底部全宽, **player 在 z-index 上低于 toolbar 让 toolbar 浮在 player 上**? 还是 toolbar 偏移到 player 上方?
- **选择**: toolbar 偏移到 player 上方 (`bottom: 16 + player-h + 8` = 80px), 不重叠

---

## §7 (7) 右下 MapToolbar (简化版)

### 7.1 跟 RTP-IMMERSIVE MapToolbar 的差异

- 删 ┃图层 / 📏测距 (都是 placeholder, 历史轨迹更不需要)
- 改 ⌖跟随 → ⌖回到当前播放点 (单次飞跟随 active 目标在 currentTs 的 position)
- ⟲复位: 调用 `_fitOutdoorBounds()` (HistoryTrajectory 内部函数, 需要新 expose 出来或 emit 让 MapToolbar 用)
- ⛶ 全屏 保留

### 7.2 Props/Emits

```
props:
  canFollow: boolean              // hasQueried && trajectoriesMap.size > 0
  zoomLevel: number | null
emits:
  reset-view ()
  follow-playback ()              // panTo active 目标在 currentTs 的 position
  toggle-fullscreen ()
```

### 7.3 实现选择

| 选项 | 评价 |
|------|------|
| A. 复用 RTP-IMMERSIVE 的 MapToolbar.vue + prop 控显隐 | 推荐 — 历史轨迹只暴露需要的 emit; 删的 icon 通过 `show*` props 关闭 |
| B. 新建 HistoryMapToolbar.vue | 重复代码 |

**选 A**: 给 MapToolbar 加 `showLayers: Boolean default true`, `showRuler: Boolean default true`, `followLabel: String default "跟随"` 等 props, 历史轨迹传 `:show-layers="false" :show-ruler="false" :follow-label="'回到当前播放点'"`. 复用最大化。

⚠ 副作用: 改 MapToolbar 会影响实时定位渲染. 测试时验证实时定位 MapToolbar 不变 (默认 props 跟现状一致即可)。

---

## §8 (overlay) HistoryIndoorView 重构

### 8.1 现状

`HistoryIndoorView.vue` (2196 行) — Sprint 2B Plan B 从 IndoorViewEmbedded 复制出的独立第 3 副本。跟 IndoorViewEmbedded 主要差异:
- 接收额外 props: `trajectoriesMap`, `currentPlaybackTs`, `playing`, `dwellLabelVisible`
- 内部多了 trajectory markers (按 currentTs 计算当前位置点) + dwell 标签
- 不接收 `embedded` prop (始终视为嵌入)

### 8.2 重构 (跟 IndoorViewEmbedded S2.5+S2.6 同套路)

**Step A: 浅色化** (约 45 处 token 替换):
- 沿用 RTP-IMMERSIVE 同样的 token 映射表 (`rgba(15, 20, 36, *)` → 玻璃; `#e5e7eb/#94a3b8/...` → `var(--lmg-text-*)` 等)
- **不动** trajectory marker / dwell label 相关 CSS (业务色保留)

**Step B: 浮窗化**:
- 加 `floatingLayout: Boolean default false` prop
- HistoryTrajectory 传 `:floating-layout="true"`
- 加 `.indoor-screen.indoor-floating` 系列 override (跟 IndoorViewEmbedded 完全相同的浮窗化 CSS, 可 copy 后微调)
- 三栏拆为左/右浮窗 + 中央 100%

**Step C: HistoryTrajectory 改用 overlay 模式**:
- 当前 `<transition><HistoryIndoorView v-else>` 是替换式 (LocationMapBase / HistoryIndoorView 互斥)
- 跟 RTP-IMMERSIVE 同方案: LocationMapBase **始终 mount**, HistoryIndoorView 作为 overlay (`v-if="currentMode === 'indoor'"`), 避免重 init "加载中" 提示
- LocationMapBase 传 `:external-indoor-mount="true"` (避免内部 dblclick 跟 onAreaDblclick 双触发, 现有 onAreaDblclick 仍 emit 给 HistoryTrajectory 做 mode 切换)

### 8.3 mode-flip transition

保留现状 `.mode-flip-enter-active 0.3s` + `.mode-flip-leave-active 1.5s` opacity crossfade:
- 改 RTP-IMMERSIVE 模式 (LocationMapBase 始终 mount + overlay v-if) 后, transition 应用于 `.realtime__indoor-overlay` 等价的 history 容器 (例如 `.history__indoor-overlay`), 而非现状的 `<transition mode="out-in">` 在 LocationMapBase/HistoryIndoorView 两个组件 swap
- 现状 swap 模式会强制 unmount LocationMapBase 引发"加载中" — overlay 模式可消除此问题
- transition 时长保持 (1.5s 慢离场 / 0.3s 快进场), 视觉延续

---

## §9 mode-flip 行为 (D3 + D4)

- 自动 flip: `_evaluateModeFlip(ts)` 由 `watch(currentTs)` + play loop 同步调用 (现状)
- 不允许手动 toggle (TitleCapsule 不带 segment)
- transition: 现状 `.mode-flip` 1.5s opacity 保留
- 不接 cinematicTransition (历史的 flip 是被动播放触发, 不是用户体感动作)
- LocationMapBase 始终 mount (跟 RTP-IMMERSIVE 同方案), 避免重 init

---

## §10 共享组件协议

| 组件 | 改动 | 影响范围 |
|------|------|---------|
| LocationMapBase | 不动 (RTP-IMMERSIVE 已 expose 需要的 hook) | 跨页面安全 |
| DeviceListPanel | 不动 (RTP-IMMERSIVE 升级已包含 clickAction 兼容) | 历史轨迹自动跟齐, 跨页面安全 |
| MapToolbar | 加 3 个 `show*` / `*Label` props (默认值保持现状行为) | 实时定位无感知 |
| styles/location-map-glass.css | 不动 | — |
| trajectoryRenderer / douglasPeucker / trajectoryStats / trajectoryInterp | 不动 | 历史轨迹独占 |

---

## §11 影响文件清单

### 11.1 新建

```
frontend/src/views/location-map/components/TitleCapsule.vue                标题胶囊 (历史轨迹专用)
```

### 11.2 修改

```
frontend/src/views/location-map/HistoryTrajectory.vue                       主框架沉浸式重排 + LocationMapBase 始终 mount + HistoryIndoorView overlay + 7 浮窗位 + 删 chrome bars + 新 handlers
frontend/src/views/location-map/HistoryIndoorView.vue                       浅色化 ~45 处 token + 浮窗化 (floatingLayout prop) + 三栏拆浮窗
frontend/src/views/location-map/components/TrajectoryQueryBar.vue           浮窗化外壳 + 玻璃 + head 折叠
frontend/src/views/location-map/components/TrajectoryStatsCard.vue          浮窗化外壳 + 玻璃
frontend/src/views/location-map/components/TrajectoryPlayer.vue             浮窗化外壳 + 玻璃 + 0.96 不透明
frontend/src/views/location-map/components/MapToolbar.vue                   加 showLayers/showRuler/followLabel props (跨页面复用)
```

### 11.3 不动

```
frontend/src/views/location-map/components/LocationMapBase.vue              (RTP-IMMERSIVE 已 ready)
frontend/src/views/location-map/components/DeviceListPanel.vue              (RTP-IMMERSIVE 已 ready)
frontend/src/views/location-map/components/ModeCapsule.vue                  (实时定位专用, 历史轨迹用新 TitleCapsule)
frontend/src/views/location-map/components/OverviewPanel.vue                (实时定位专用, 历史轨迹用 TrajectoryQueryBar)
frontend/src/views/location-map/components/DeviceDetailDrawer.vue           (实时定位专用)
frontend/src/views/location-map/components/DeviceMarkerTooltip.vue          (实时定位专用)
frontend/src/views/location-map/components/TrackingChipBar.vue              (实时定位专用)
frontend/src/views/location-map/realtime/*                                  (实时定位独占)
frontend/src/styles/location-map-glass.css                                  (主题 token 共用, 不改)
大屏 IndoorView.vue / OverviewScreen.vue                                    (三方独立)
实时定位 IndoorViewEmbedded.vue                                              (三方独立)
RealtimePositioning.vue                                                     (三方独立)
后端 / API                                                                   (不动)
```

### 11.4 删除

(无 — 历史轨迹的现有组件都改造保留, 不需删旧文件)

---

## §12 Sprint 切片 (4 个)

| Sprint | 周期 | 内容 | 可见成果 |
|--------|------|------|---------|
| **HT-S1 主框架沉浸式** | 1 周 | TitleCapsule.vue 新建 + HistoryTrajectory 模板重排 (删 chrome bars + 7 浮窗位) + LocationMapBase 始终 mount + HistoryIndoorView 改 overlay + MapToolbar 加 props + outdoor 玻璃主题应用 | 历史轨迹"换皮"完成: 玻璃浮窗, 100% 地图视口; indoor 暂时维持现状 (HT-S2 才浅色化) |
| **HT-S2 Indoor 浅色化** | 0.5 周 | HistoryIndoorView ~45 处 token 替换 (照 IndoorViewEmbedded 同表) | indoor 跟 outdoor 视觉统一 |
| **HT-S3 Indoor 浮窗化** | 0.5 周 | HistoryIndoorView 加 `floatingLayout` prop + `.indoor-screen.indoor-floating` 系列 CSS (照 IndoorViewEmbedded 复制) | indoor 三栏拆为左右浮窗 + 中央 100% |
| **HT-S4 内容浮窗化 + 收尾** | 1 周 | TrajectoryQueryBar / TrajectoryStatsCard / TrajectoryPlayer 各自外壳浮窗化 + 折叠态 + MapToolbar 接入 + 收尾打磨 | 全部就位, 可发布 |

每 Sprint 结束部署到测试服, 等用户截图反馈再开下一 Sprint (参照 [feedback_no_playwright_global_audit](../../../memory/feedback_no_playwright_global_audit.md))。

---

## §13 风险与缓解

| # | 风险 | 等级 | 缓解 |
|---|------|------|------|
| R1 | HistoryIndoorView 2196 行重构跟 IndoorViewEmbedded 同等量级, 但含 trajectory marker / dwellLabel 渲染逻辑特殊 | 高 | 浅色化时用 sed 半自动 + 手动 review marker 相关 CSS (`.traj-*` / `.dwell-*` 类不动); HT-S2 完成后单独 build 验证 trajectory 渲染没坏 |
| R2 | mode-flip transition 改 overlay 模式后时序变化 | 中 | HT-S1 单独 spike 测试 LocationMapBase 始终 mount + HistoryIndoorView v-if overlay 的 transition 行为, 必要时调时长 |
| R3 | MapToolbar 加 props 后实时定位无感知验证 | 中 | 默认 props 跟现状一致即可; deploy 后让用户截图实时定位 MapToolbar 确认 0 差异 |
| R4 | docker cache 翻车 | 中 | 沿用 `--no-cache` 强制重建 (memory `feedback_make_deploy_not_build_fe`) |
| R5 | 跨区域影响验证 (改 HistoryIndoorView 是否传染大屏/实时定位) | 高 | 每 Sprint 后截大屏 `/indoor-screen` + 实时定位 `/location-map/realtime` 跟改前对比, sanity check |
| R6 | spec 字段名跟实际代码不符 | 中 | 实施时 grep 验证字段名 (参照 `feedback_plan_field_name_trust`) |
| R7 | TrajectoryQueryBar/Player/StatsCard 浮窗化时父子 props/emits 接口被改坏 | 中 | 父级 HistoryTrajectory 跟子组件接口**严格不动**, 仅改外壳 CSS + 加 collapsed state, props/emits 一字不改 |

---

## §14 验收标准 (Sprint 结束)

每 Sprint 结束需满足:

1. **构建无 error** (`docker compose -f docker-compose.bundle.yml build --no-cache app` pass)
2. **页面 console 无 critical error** (warning 可接受)
3. **三方独立验证**: 改完截大屏 `/indoor-screen` + 实时定位 `/location-map/realtime` 跟改前 pixel-level 不变
4. **关键路径手测**:
   - 查询前 UI: 设备列表 / 标题胶囊 / 查询配置浮窗 显示正确
   - 查询后 UI: TrajectoryPlayer / TrajectoryStatsCard 滑入显示, 复位/全屏可用
   - 自动 mode-flip: 播放到 indoor 段, indoor overlay 滑入 (1.5s crossfade) + indoor 浮窗各就位; 播放出 indoor 段反向
   - MapToolbar 回到当前播放点: 单击后 panTo active 目标当前 ts 的 position
5. **性能基线**: outdoor 模式空闲帧率 ≥ 50fps; indoor mode-flip transition 顺畅无 jank

---

## §15 后续 (Out of Scope, 已规划)

| # | 项 | 时机 |
|---|---|---|
| F1 | TrajectoryPlayer 增强 (倍速 0.25x/0.5x/2x/4x 全档 + 拖拽时间轴 + 关键帧标注) | HT-S4 后单独 sprint |
| F2 | 多目标速度/距离热力图叠加 | 独立 ticket |
| F3 | 跨日轨迹叠加 (多日合并展示) | 跟后端 batch API 扩展一起做 |
| F4 | 大屏可选同步浅色化 (本 spec 不动大屏) | 用户明确需求时, 独立 spec |
| F5 | 实时定位 + 历史轨迹 主题集中化 (location-map-glass.css 抽出更多复用变量) | 用到第三个 location-map 子页面时再考虑 |

---

## §16 词汇表

| 术语 | 含义 |
|------|------|
| **沉浸式** | 地图占满路由内容区, 所有 UI 控件浮窗叠加 (跟 RTP-IMMERSIVE 同定义) |
| **浮窗 (.lmg-panel)** | 玻璃拟态浮面板 (RTP-IMMERSIVE 已建立) |
| **自动 mode-flip** | 历史轨迹独有: 播放到 indoor 点时 `_evaluateModeFlip(ts)` 自动切 outdoor↔indoor 模式 |
| **active 目标** | TrajectoryStatsCard 当前高亮的设备 (`statsActiveId`), MapToolbar "回到当前播放点" 按它来计算 |
| **HT-S*** | 历史轨迹 sprint 缩写 (跟 RTP-IMMERSIVE 的 S1-S4 区分, 这里是 HT-S1 ~ HT-S4) |

---

## §17 历史与备注

- **2026-05-28**: 初版, 基于 RTP-IMMERSIVE (commit 867402b) 已交付经验, brainstorming 收口 7 项决策 (D1-D7)
- 本 spec 涉及的具体实施步骤、模板示意 等在后续 writing-plans 阶段展开

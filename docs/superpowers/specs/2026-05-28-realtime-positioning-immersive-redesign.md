# 实时定位模块沉浸式重构设计 (Spec)

**日期**: 2026-05-28
**作者**: 与 Claude 协同 brainstorming
**适用范围**: 仅实时定位模块 (`/location-map/realtime`)
**关联模块**: 大屏 (不动) / 历史轨迹 (本轮不动, 后续 sprint 参考本 spec)

---

## §0 决策摘要 (用户已签字)

| # | 决策 | 选定 |
|---|------|------|
| D1 | outdoor↔indoor 框架走向 | **沉浸式 + 浮窗 + 影院过渡** (地图永远 100% 视口铺底, 所有控件浮窗叠加, 进出 indoor 走 cinematic transition) |
| D2 | 浮窗视觉语言 | **玻璃拟态** (半透明白 + backdrop-blur, 跟浅色底图融合) |
| D3 | indoor 模式功能保留范围 | **完整对齐大屏内容**, 视觉换浅色 (先看效果, 后续迭代精简) |
| D4 | 大屏 (`/indoor-screen`, `/overview-screen`) 是否同步变化 | **不变**, 大屏 / 实时定位 / 历史轨迹 三方独立演化 |
| D5 | 本轮重构范围 | **C. 全面一次到位** (框架 + marker + 抽屉 + 列表 + 跟踪条 + 工具栏 + Indoor 浮窗化与浅色化) |
| D6 | 沉浸式作用域 | 路由内容区 (`PageLayout` 内部) **全部** 作为地图视口, 控件 100% 浮窗 |
| D7 | 面包屑处置 | **合并进模式胶囊** (`实时定位 [室外][室内] 区域▾` 一个胶囊承担) |

---

## §1 目标与原则

### 1.1 目标

1. **强化地图本体的视觉主体地位** — 地图是实时定位的核心信息载体, 不应被任何 UI 控件分割视口
2. **现代化交互语言** — 跟齐 Mapbox / Apple Maps / Google Maps Web 等同类产品的沉浸式 + 浮窗 + 玻璃拟态趋势
3. **outdoor↔indoor 体验连贯** — 通过 cinematic transition 让用户感受"走进/走出建筑", 而非"换页"
4. **为历史轨迹提供蓝本** — 本 spec 完成后, 历史轨迹按相同框架二期迁移

### 1.2 原则

- **沉浸式优先**: 控件密度让位地图可视面积, 默认收起非必需控件
- **玻璃质感贯穿**: 所有浮窗共用一套 `.lmg-panel` 玻璃基线, 无白底硬边
- **三方独立**: 大屏 `IndoorView.vue` + 实时定位 `IndoorViewEmbedded.vue` + 历史轨迹 `HistoryIndoorView.vue` 各自演化, **本 spec 仅改 IndoorViewEmbedded**, 大屏与历史轨迹完全不动
- **共享低层模块改动需谨慎**: 涉及 `realtime/markerRenderer.js`, `composables/useDeviceClustering.js`, `stores/clusterSettings.js` 等共用模块时, 改前先 grep 其他使用方, 必要时就地 fork
- **YAGNI**: 不为大屏才需要的功能 (业态 chip 网格等) 提前优化; 本轮先保留全部 indoor 功能, 视后续观察再精简

### 1.3 不在范围

- 大屏 `/overview-screen` 和 `/indoor-screen` 完全不动 (视觉风格、组件、路由都不动)
- 历史轨迹 `HistoryTrajectory.vue` + `HistoryIndoorView.vue` 本轮不动
- 后端 API 与 SSE 协议不动 (`positionsService` 接口契约保持)
- 移动端深度适配 (S4 仅做评估, 必要时为 `<768px` 切换"经典抽屉模式")
- 权限菜单 / 路由配置调整 (跟项目第 13 项待办权限清理无关)

---

## §2 视口分区与浮窗布局

### 2.1 红框范围确认

```
[Sidebar 全局菜单|240px]  ┃  [Header 全局头|60px - NetFlex/管理员/通知/主题/...]
                          ┃ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
                          ┃   红框 = 路由内容区 (PageLayout 内部)
                          ┃   ↓ 本 spec 全部作用域
                          ┃   ┌─────────────────────────────────────────┐
                          ┃   │                                          │
                          ┃   │     地图 100% 视口 + 浮窗叠加            │
                          ┃   │                                          │
                          ┃   └─────────────────────────────────────────┘
```

- **红框外**: 全局 Sidebar + 全局 Header 不动
- **红框内**: 全部归本 spec 重构, 地图铺底, 控件全部浮窗

### 2.2 浮窗 7 区位与默认状态

```
┌─────────────────────────────────────────────────────────────────────┐
│ ┌──────────────────────────┐                ┌────────────────────┐ │
│ │ 实时定位 [室外][室内]    │                │ 室外概览 ●1Hz live │ │ ← (1) 左上模式胶囊
│ │ 上海中心 ▾               │                │ ▾                  │ │ ← (2) 右上概览
│ └──────────────────────────┘                │ 在线 4  告警 0     │ │
│                                              │ 离线 0             │ │
│ ┌──┐                                         │ 区域分布 ...       │ │
│ │设│                                         └────────────────────┘ │
│ │备│                                                                 │
│ │5 │                                                                 │
│ │▶ │                              ┌──────────────────────────────┐ │
│ └──┘                              │                              │ │ ← (5) 右抽屉 (默认隐藏)
│ ← (3) 左设备列表                  │   ● 张三对讲机    × 关闭     │ │   选中目标时滑入
│   默认收起 36px 竖条              │   ⊕ 主目标  ✓ 跟踪中         │ │
│   显示已跟踪数                    │   状态/位置/电量/信号 ...    │ │
│                                   │   [历史] [详情] [跳楼层]     │ │
│                                   └──────────────────────────────┘ │
│                                                                     │
│ ┌──────────────────────────────┐  ┌─────────────────────────────┐ │
│ │ ⓘ 4/5 │ ●张三★●李四●王五 [+]│  │ ⟲ 复位│⌖跟随│┃图层│📏测距│⛶│ │
│ └──────────────────────────────┘  │     100%  ✦ 比例尺 200m     │ │
│ ← (6) 左下跟踪条 (永久可见)       └─────────────────────────────┘ │
│                                   ← (7) 右下地图工具栏              │
└─────────────────────────────────────────────────────────────────────┘
```

| 区位 | 浮窗 | 默认状态 | 触发展开 | 收起态尺寸 |
|------|------|---------|---------|------------|
| 左上 (1) | 模式胶囊 + 区域选择器 | 展开 | 永久 | — |
| 右上 (2) | 室外/室内 概览面板 | 展开 | head 点击 ▾ 切换 | 140×40px (仅 head) |
| 左中 (3) | 设备列表 | **收起** | 点 toggle / hover 2s | 36×260px 竖条 |
| 右中 (5) | 设备详情抽屉 | **隐藏** | 选中跟踪目标时滑入 | 0 (完全隐藏) |
| 左下 (6) | 跟踪芯片条 | 永久可见 | — | — (有跟踪显 chips, 无则显空提示) |
| 右下 (7) | 地图工具栏 | 展开 | 工具按钮 popover | 折叠为 32px 圆按钮可选 |

### 2.3 z-index 层级表

| z | 层 |
|---|----|
| 0 | AMap 容器 / 楼层图 |
| 5 | `.map-fog` 影院过渡雾 (transition 期间提到 100) |
| 6-8 | 楼层 boundary / floor-plan-overlay / indoor-marker-layer |
| 30 | (2) 右上概览 |
| 40 | (1) 左上模式胶囊 |
| 45 | (6) 左下跟踪条, (7) 右下工具栏 |
| 50 | (3) 左设备列表 |
| 60 | (5) 右详情抽屉 |
| 80 | hover tooltip |
| 100 | popover (跨层关联 / 图层切换 / 滤镜) |
| 200 | toast |
| 999 | cinematic transition 全屏遮罩层 |

---

## §3 玻璃拟态主题 token

### 3.1 新建 `frontend/src/styles/location-map-glass.css`

```css
:root {
  /* 浮窗基线 */
  --lmg-panel-bg: rgba(255,255,255,0.72);
  --lmg-panel-bg-strong: rgba(255,255,255,0.88);
  --lmg-panel-border: rgba(255,255,255,0.45);
  --lmg-panel-radius: 14px;
  --lmg-panel-shadow:
    0 6px 28px rgba(8,15,40,0.10),
    0 1px 0 rgba(255,255,255,0.55) inset;
  --lmg-panel-backdrop: blur(14px) saturate(140%);

  /* 文字 */
  --lmg-text-primary: #0f172a;
  --lmg-text-secondary: #475569;
  --lmg-text-muted: #94a3b8;
  --lmg-text-on-accent: #ffffff;

  /* 强调色 (跟现有 area-pin cyan 呼应) */
  --lmg-accent: #06b6d4;
  --lmg-accent-soft: rgba(6,182,212,0.15);
  --lmg-accent-ring: rgba(6,182,212,0.5);
  --lmg-accent-strong: #0891b2;

  /* 状态色 */
  --lmg-status-online: #10b981;
  --lmg-status-offline: #94a3b8;
  --lmg-status-alarm: #ef4444;
  --lmg-status-tracking: #06b6d4;
  --lmg-status-primary: #0891b2;
  --lmg-status-warning: #f59e0b;

  /* hover / active 叠加 */
  --lmg-hover-bg: rgba(15,23,42,0.04);
  --lmg-active-bg: rgba(6,182,212,0.10);
}

.lmg-panel {
  background: var(--lmg-panel-bg);
  backdrop-filter: var(--lmg-panel-backdrop);
  -webkit-backdrop-filter: var(--lmg-panel-backdrop);
  border: 1px solid var(--lmg-panel-border);
  border-radius: var(--lmg-panel-radius);
  box-shadow: var(--lmg-panel-shadow);
  color: var(--lmg-text-primary);
}

/* backdrop-filter 不支持时降级 */
@supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px))) {
  .lmg-panel { background: rgba(255,255,255,0.95); }
}
```

### 3.2 在 `LocationMapLayout.vue` 全局 import

`frontend/src/views/location-map/LocationMapLayout.vue` 顶部加:

```vue
<script setup>
import '../../styles/location-map-glass.css'
// ... 已有 import
</script>
```

所有浮窗组件统一用 `class="lmg-panel"` 作为基线, 局部样式继承并覆盖必要属性 (例如 width / padding)。

### 3.3 Indoor 浅色化 (IndoorViewEmbedded)

`IndoorViewEmbedded.vue` 内 ~80 处深色 token 替换:

| 原 | 改后 |
|----|------|
| `background: rgba(15,20,36,0.92)` | `background: var(--lmg-panel-bg-strong)` |
| `background: rgba(11,15,30,0.85)` | `background: var(--lmg-panel-bg)` |
| `color: #e5e7eb` / `#cbd5e1` / `#94a3b8` (作为主文本) | `color: var(--lmg-text-primary)` / `secondary` |
| `border: 1px solid rgba(255,255,255,0.08)` | `border: 1px solid var(--lmg-panel-border)` |
| 深色按钮 hover `rgba(255,255,255,0.06)` | `var(--lmg-hover-bg)` |
| 暗色文字阴影 | 移除或改 light shadow |

执行方式: 用 sed/grep 半自动 + 手工 review (避免误改 marker 的 dot 颜色等需保留语义的色)。

---

## §4 影院过渡 (outdoor ↔ indoor)

### 4.1 新建 `frontend/src/views/location-map/realtime/cinematicTransition.js`

提供 `enterIndoorWithTransition(opts)` / `exitIndoorWithTransition(opts)` 两个高阶函数, 编排 AMap zoom + .map-fog opacity + IndoorView mount/unmount + 浮窗 in/out 时序。

### 4.2 进入时序 (双击 polygon → indoor)

| t (ms) | outdoor 层 | indoor 层 | 浮窗 |
|--------|-----------|-----------|------|
| 0 | polygon 高亮锁定 (cyan ring) | — | 当前 outdoor 浮窗冻结输入 |
| 0-400 | `map.setZoomAndCenter(19, areaCenter, false)` 平滑飞入 | IndoorView 容器挂载, `opacity:0 transform:scale(0.85)` | outdoor 列表/详情 fade out 0.3s |
| 400-600 | markers fade out (`opacity 1→0` 0.2s) | `.map-fog` opacity 0→0.85, blur 8px | — |
| 600-800 | (隐藏, 仅保留 polygon "遗影" 30% 衬底) | floor-plan `opacity 0→1 + scale 0.85→1` (300ms ease-out) | indoor 浮窗 slide-in from edges |
| 800+ | — | 楼层 marker 渲染 | indoor 浮窗交互就绪 |

### 4.3 退出时序

反向: 浮窗 slide-out → floor-plan 缩+淡出 → .map-fog 散 → outdoor markers 淡入 → AMap zoom out 到原视野, 总时长 500ms。

### 4.4 触发入口

| 入口 | 调用 |
|------|------|
| 双击区域 polygon | `LocationMapBase` 现有 `enterIndoorViaPolygon` → 改走 `enterIndoorWithTransition` |
| 模式胶囊点 "室内" + 选区域 | 同上, 但起点为当前 viewport center |
| 详情抽屉点 "跳楼层" 按钮 | `onJumpFloor(deviceId)` → `enterIndoorWithTransition({ areaId, floorId })` |
| 右上概览面板点区域 | `flyToArea(areaId)` 仅平移, **不进 indoor** (现状保持) |
| 退出 | indoor 模式右上 × 按钮 / ESC / 双击空白 / 模式胶囊点 "室外" → `exitIndoorWithTransition()` |

### 4.5 技术依赖

- AMap `setZoomAndCenter(level, center, immediately=false)` 平滑动画 (已有, 实测 ~400ms)
- CSS `transform + opacity + transition` 处理浮窗 / floor-plan
- 现有 `.map-fog` 已带 backdrop-blur, 复用其 opacity transition
- `LocationMapBase` 已有 `_savedPitch` 保存进入前的 pitch, 退出时复位 (现状保持)

---

## §5 顶部浮窗: 左上模式胶囊

### 5.1 替代什么

- 删除现有 `ModeSwitcher.vue` 的 outdoor 模式 placeholder (室外/室内 + 区域 + live + 全部框选)
- 删除 `LocationMapLayout.vue` 顶部独立面包屑
- "1Hz live" 指示 → 移至 (2) 右上概览
- "全部框选" 按钮 → 移至 (7) 右下地图工具栏
- 面包屑 3 级路径 → 合并为胶囊的"标题"部分

### 5.2 新建 `frontend/src/views/location-map/components/ModeCapsule.vue`

```
┌──────────────────────────────────────────────┐
│ 实时定位   [室外 │ 室内]   上海中心 ▾       │
└──────────────────────────────────────────────┘
高 40px, 圆角 14px, lmg-panel 玻璃底
```

| 区 | 内容 | 行为 |
|----|------|------|
| 标题 | 路由 meta.title 动态显示 (例 "实时定位") | hover 时显示 tooltip "返回定位地图" |
| Segment | [室外][室内] 两段 toggle | 点室外 → 触发 `exitIndoorWithTransition`; 点室内 → 触发 `enterIndoorWithTransition({ areaId: selectedAreaId || firstWithFloor })` |
| 区域选择器 | `<select>` 区域下拉 | outdoor: 触发 `map.panTo(area.center)`; indoor: 触发 `switchArea(areaId)` 走过渡 |

### 5.3 Props / Emits

```
props:
  mode: 'outdoor' | 'indoor'
  selectedAreaId: number | null
  areas: Array<{id, name, hasFloorPlans}>
  pageTitle: string  // 默认从 route.meta.title 推导
emits:
  update:mode (mode)
  update:selectedAreaId (id)
```

---

## §6 右上浮窗: 概览面板 (OutdoorStatsPanel 升级)

### 6.1 改造范围

`OutdoorStatsPanel.vue` 升级为 `OverviewPanel.vue` (改名以避免 outdoor 暗示, indoor 模式也用), 内容随 mode 切换。

### 6.2 outdoor 模式内容

| 区 | 内容 |
|----|------|
| Head | "室外概览" + `●1Hz live` 指示 (live 从顶栏挪来) + 折叠 ▾ |
| Body §1 | 3 宫格: 在线 / 告警 / 离线 (现有) |
| Body §2 | Tabs `[区域 \| 类型 \| 系统]` 分布列表 (**新增 type/system 维度**) |
| Body §3 | 1h sparkline (现有) |

### 6.3 indoor 模式内容

| 区 | 内容 |
|----|------|
| Head | "{区域名} · {楼层名}" + `●1Hz live` + 折叠 ▾ |
| Body §1 | 3 宫格: 当前楼层 在线 / 告警 / 离线 设备数 |
| Body §2 | Tabs `[楼层 \| 业态 \| 类型]` 分布列表 |
| Body §3 | 该区域设备分布 sparkline (1h) |

### 6.4 默认状态

- 展开 = 280×360px
- 折叠 = 140×40px (仅 head)
- 折叠状态持久化到 `localStorage('lmg.overview.collapsed')`

### 6.5 数据源

- outdoor: `positionsService.getProjectStats(projectId)` (现有)
- indoor: 新增 `positionsService.getAreaStats(projectId, areaId)` (本 spec 范围内可临时用前端 client-side aggregate, 后端接口跟进)

---

## §7 左侧浮窗: 设备列表 (DeviceListPanel 升级)

### 7.1 展开态 (320px × full-height-minus-tracking-bar)

```
┌─────────────────────────────────────┐
│ 🔍 搜索设备名/编号…              ⊗ │ ← 搜索 + 清空
│                                     │
│ [分组方式 ▾] [视图: ⊟列表 ▦卡片]  │ ← 视图控制条
│                                     │
│ [类型] [状态] [系统] [区域]         │ ← chip filter (改 popover 触发)
├─────────────────────────────────────┤
│ ▾ 1F 大堂 (12)                    │ ← 分组 header (按当前分组方式)
│   ✓ ● 张三对讲机   📶60%  ●在线   │ ← 设备行
│     ● 李四对讲机   📶85%  🔴告警  │
│   ✓ ● 王五定位天线   📶0%  ●离线  │
│ ▾ 2F 办公区 (8)                   │
│   ● 赵六对讲机   📶72%  ●在线     │
│   ...                              │
└─────────────────────────────────────┘
```

### 7.2 收起态 (36px × full)

```
┌──┐
│≡5│ ← 总计已跟踪数, 点击/hover 展开
│——│
│👤│
│👤│ ← 已跟踪设备图标 stack (最多 5, 跟踪上限)
│👤│
│👤│
│👤│
└──┘
```

### 7.3 新增能力

**(A) 分组方式 dropdown**:

| 选项 | 分组键 |
|------|--------|
| 扁平 (默认 = 现状) | 无 |
| 按区域 | `device.area_id` → `area.name` |
| 按楼层 | `device._position?.indoor?.floor_label` (室外设备归 "室外" 组) |
| 按类型 | `device.product_type_name` |
| 按系统 | `device.system_name` |

**(B) 视图模式 toggle**:

| 模式 | 行高 | 含字段 |
|------|------|--------|
| ⊟ 列表 | 32px | icon + name + status dot + (mode='indoor' 时 floor tag) — **现状** |
| ▦ 卡片 | 56px | icon + name + status dot + 位置一行 (区域/楼层/坐标) + 电量/信号 mini bar |

**(C) Chip filter 改 popover**:

原 4 个 `<details>` 并排 → 改成 4 个 chip 按钮一排, 点击展开 popover (lmg-panel) 含原 chip 列表。节省垂直空间, 避免列表区被挤压。

**(D) 持久化**:
- 分组方式 → `localStorage('lmg.list.groupBy')`
- 视图模式 → `localStorage('lmg.list.viewMode')`
- 收起/展开 → `localStorage('lmg.list.collapsed')`

### 7.4 行为约定

- 设备行单击名称: 飞至设备 + 打开右抽屉 (现有)
- 设备行单击 ✓ checkbox: 加入/移出跟踪 (现有)
- 设备行 hover: 地图上高亮该 marker (现有)
- 跟踪状态 / 主目标 行级视觉强化 (跟踪 = 浅 cyan 底; 主目标 = cyan 底 + 加粗)

---

## §8 右侧浮窗: 详情抽屉 (DeviceDetailDrawer 重排)

### 8.1 布局

```
┌──────────────────────────────────────┐
│ ● 张三对讲机     ID: T-001 ⎘    × │ ← Head
├──────────────────────────────────────┤
│ ●张三★ ●李四 ●王五  +2 ▾           │ ← 多目标 tabs (溢出 ▾ popover)
├──────────────────────────────────────┤
│ ⊕ 设为主目标          ✓ 跟踪中    │ ← 主操作区 (大按钮组, 互斥)
├──────────────────────────────────────┤
│ 状态     🟢 在线 · 心跳 2 秒前      │
│ 位置     2F 办公区 (12.5, 8.0)m    │ ← 关键指标区 (4-5 行)
│ 电量     ▓▓▓▓▓▓▓░░░ 65%          │
│ 信号     ▓▓▓▓▓▓▓▓▓░ -52dBm       │
├──────────────────────────────────────┤
│ ▾ 详细字段                          │ ← 折叠 (默认收起)
│   类型 / 系统 / 网关 / 注册时间 ... │
├──────────────────────────────────────┤
│ [查看历史] [设备详情] [跳楼层]    │ ← 次要操作
└──────────────────────────────────────┘
高 = full-height-minus-toolbar, 宽 400px
```

### 8.2 关键改动

| # | 项 | 改动 |
|---|---|------|
| C1 | 主操作 | 现状 4 个平等按钮 → 改成 "设为主目标 / 跟踪中" 互斥大按钮 + 次要操作降级到底部 |
| C2 | 关键指标分区 | 状态/位置/电量/信号 4-5 行 highlight; 类型/系统/网关等折叠 |
| C3 | 信号单位 | `signal_strength * 100` → 改成 dBm (后端若返回 0-1 归一化, 前端按 `-100 + 70*v` 估算映射, 否则直接显示后端 dBm) |
| C4 | 多目标 tabs 溢出 | 超 5 个改 `+N ▾` popover (实际上跟踪上限 5, 但 UI 防御性处理) |
| C5 | 主目标标识 | tab 上的 ★ + tab 高亮 cyan |

### 8.3 多目标 tabs 移位

现状: tabs 在 head 下方一行
新: tabs 在 head 下方独立一行, 跟主操作之间用 1px divider 分隔

### 8.4 触发开关

- 选中跟踪目标 (列表点击 / marker 点击) → 抽屉滑入并切到该 device tab
- 关闭 × → 抽屉滑出 (但跟踪保留, 用左下跟踪条管理)
- 跟踪清空 → 抽屉自动隐藏

---

## §9 左下浮窗: 跟踪芯片条 (TrackingChipBar 新增组件)

### 9.1 布局

```
有跟踪状态:
┌──────────────────────────────────────────────────────┐
│ ⓘ 跟踪 4/5 │ ●张三★ ●李四 ●王五告警 ●赵六  [＋]   │
└──────────────────────────────────────────────────────┘

无跟踪状态:
┌──────────────────────────────────────────────────────┐
│ 未跟踪任何设备 │ 从设备列表勾选添加 [＋打开列表]  │
└──────────────────────────────────────────────────────┘
高 40px, lmg-panel, 自适应宽度
```

### 9.2 每个 chip

```
┌─────────────────┐
│ ● 张三 ★        │  ← icon + 状态点 + 名称 + 角标 (★主目标/⚠告警/💤离线)
└─────────────────┘
高 28px, 圆角 14px
```

| 状态 | 视觉 |
|------|------|
| 普通跟踪 | 浅灰底 + 黑字 |
| 主目标 | cyan 底 + 白字 + ★ |
| 告警 | red 底 + 白字 + pulse |
| 离线 | 灰底 + 灰字 + 50% opacity |

### 9.3 交互

| 操作 | 效果 |
|------|------|
| 单击 chip | 设为主目标 + map.flyTo + 打开右抽屉 |
| Ctrl/⌘ + 单击 | 取消跟踪 (从列表移除该 chip) |
| 右键 chip | 显示 mini menu (设为主目标 / 跳历史 / 取消跟踪) |
| 单击 [＋] | 触发左侧列表展开 (若已展开则聚焦搜索框) |

### 9.4 状态同步源

`stores/tracking.js` 是 SSOT。三处 UI (chip 条 / 抽屉 tabs / 列表 checkbox) 都读同一 store, watch 同步。

---

## §10 右下浮窗: 地图工具栏 (MapToolbar 新增组件)

### 10.1 布局

```
┌──────────────────────────────────────────┐
│ ⟲ 复位 │ ⌖ 跟随 │ ┃ 图层 │ 📏 测距 │ ⛶ │ ← 5 icon
│         ────────────                      │
│         100% zoom 17  ━━ 200m            │ ← 元数据条
└──────────────────────────────────────────┘
高 64px, lmg-panel
```

### 10.2 5 个工具

| icon | 功能 | 现状 |
|------|------|------|
| ⟲ 复位 | outdoor: `fitMapToAreas()`; indoor: 楼层图 fit-to-view | 部分现有 (LocationMapBase 已有 fit) |
| ⌖ 跟随 | 跟随主目标 (toggle); 多目标时改 "全部框选" (现状 ModeSwitcher 的按钮挪来) | 现有 `fitAllTracked` |
| ┃ 图层 | popover 切换显示开关: 区域多边形 / 区域标签 / marker / cluster / trail / 告警脉冲 | 新增 |
| 📏 测距 | AMap.MouseTool ruler (室外); 室内楼层尺规 | 新增, 室内可用 floorWorldToPixel 反推 |
| ⛶ 全屏 | `document.documentElement.requestFullscreen()` | 新增 |

### 10.3 底部元数据条

- zoom 数值 (跟随 AMap zoom 实时更新)
- 比例尺 (AMap.Scale 已内置, 改自定义渲染以匹配玻璃风)

---

## §11 Marker 视觉 5 档明确化

### 11.1 现状

`realtime/markerRenderer.js` 的 `createMarkerEl({ status, selected, isPrimary, stale })` 已能渲染区分, 但视觉差异不明显 (单 status dot)。

### 11.2 新规则 (5 档)

| L | 名称 | 触发条件 | 视觉特征 |
|---|------|---------|---------|
| L1 | 普通在线 | `status=online && !selected && !stale` | 现状: emoji/img + 绿色 dot |
| L2 | 跟踪中 | `selected && !isPrimary` | + cyan 描边 ring 2px |
| L3 | **主目标** | `isPrimary` | + cyan ring + cyan pulse halo 1.5s + scale(1.15) + zIndex 200 |
| L4 | 告警 | `status=alarm` (优先级高于 selected) | + red pulse halo + emoji 抖动 0.5s 周期 |
| L5 | 离线/stale | `status=offline \|\| stale` | 灰度 60% + 虚线 ring + dot 用半透明灰 |

### 11.3 实现位置

`frontend/src/views/location-map/realtime/markerRenderer.js`:
- `createMarkerEl` 增加返回结构, root el class 带 `rt-marker--L1` / `--L2` ... 等
- `markerRenderer.css` 新增 L1-L5 CSS rules (跟现有 `.rt-marker` 共生)
- `updateMarkerEl` 在 selected / isPrimary / stale / status 变化时 toggle class

### 11.4 共享模块改动评估

`markerRenderer.js` 被 `RealtimePositioning.vue` 引用 (实时定位), grep 历史轨迹和大屏:
- 历史轨迹 `HistoryTrajectory.vue` / `HistoryIndoorView.vue`: **不引用** (它们用 `trajectoryRenderer.js`)
- 大屏: **不引用**

→ 改动安全, 不需 fork。

---

## §12 Tooltip 富化 (DeviceMarkerTooltip 升级)

### 12.1 现状

`DeviceMarkerTooltip.vue` 仅 2 行 (name + status), 跟随鼠标 fixed 位置。

### 12.2 新内容

```
┌─────────────────────────────────────┐
│ ● 张三对讲机           ★主目标    │ ← 标题 + 角标
│ 类型: DMR 数字智能信道机           │
│ 状态: 在线 · 心跳 2 秒前           │
│ 位置: 2F 办公区 (12.5, 8.0)m       │
│ ▓▓▓▓▓▓▓░░░ 65%  📶 -52dBm         │ ← 电量/信号 mini bar
└─────────────────────────────────────┘
```

### 12.3 钉位策略

不再 fixed 跟随鼠标, 改钉 marker 上方 (CSS `transform: translateY(-100% - markerHeight)`)。

实现: `LocationMapBase` 上 marker 的 hover 事件传 `marker.getPosition()` 转 container pixel 给 tooltip。

### 12.4 出现/消失延迟

- hover marker 100ms 后出现 (避免快速划过频繁触发)
- mouseleave 200ms 后消失 (允许鼠标移到 tooltip 上点击操作)

---

## §13 Indoor 浮窗化 (IndoorViewEmbedded 大重构)

### 13.1 现状结构

`IndoorViewEmbedded.vue` 2306 行, 三栏布局:
- 左栏 (20%): 搜索 + 退出 + 区域树 + 业态 chip 网格 + 楼层列表
- 中栏 (60%): 楼层图 + markers (含透视/平面切换 / 楼栋迷你 / spider / 跨层 popover)
- 右栏 (20%): 人员 / 设备 tabs 表格 (选中设备时换 DeviceDetailPanel)

### 13.2 重构后结构

| 原区 | 新区 | 浮窗 |
|------|------|------|
| 三栏左 · 搜索 | 合并入左设备列表 (本 spec §7) 的搜索 | (3) 左设备列表 |
| 三栏左 · 退出 | 移至右上 × 按钮 (近概览面板) 或左上模式胶囊"室外"按钮 | (1) / (2) |
| 三栏左 · 区域树 | 合并入左上模式胶囊的"区域"下拉; 现有 IndoorViewEmbedded 的"区域树"实际是 flat list, 跟 ModeCapsule 的 `<select>` 语义等价, 无需 popover | (1) |
| 三栏左 · 业态 chip | 改 popover, 触发按钮放左下"分类筛选"按钮; 默认不展开 | popover |
| 三栏左 · 楼层列表 | 独立左侧"楼层条"浮窗 (跟设备列表共存, 在其上方) | 新增浮窗 (3.5) 左侧楼层条 |
| 三栏中 · 楼层图 | 100% 视口铺底 | (0 层) |
| 三栏中 · 楼栋迷你 | 保留, 左下角浮窗 (跟跟踪条共存或上下排) | 新增浮窗 (8) |
| 三栏中 · 跨层 popover | 保留, 点 ↕N 角标时 popover | 现有保持 |
| 三栏中 · 透视/平面 | 移至右下地图工具栏 (本 spec §10) 的图层 popover 一项 | (7) |
| 三栏中 · spider | 保留, marker level | — |
| 三栏右 · tabs 表格 | 移至右抽屉 (本 spec §8) 的 mode-aware 内容 (indoor 模式时显楼层级人员/设备 list) | (5) |
| 选中时的 DeviceDetailPanel | 保留, 但融入右抽屉 §8 主框架 | (5) |

### 13.3 新增浮窗: 左侧楼层条 (3.5)

```
┌────────────┐
│   ─────    │
│ 30F 商业  │ ← 当前层高亮
│ 29F 商业  │
│ ─────    │
│ ...        │
│  3F 办公  │
│  2F 办公  │
│  1F 大堂  │ ← 基准层标识
│ B1 停车场 │
└────────────┘
高 = (full - 顶部留白 64px) × 0.6, 宽 80px, lmg-panel
```

- **垂直位置**: 距顶 64px (避开模式胶囊), 占左侧上 60% 高度; 设备列表 (3) 改占左侧下 40% 高度 (仅 indoor 模式下的高度让步, outdoor 模式仍 full-height)
- **水平位置**: 紧贴左屏边 12px gap, 跟设备列表 (3) 并列 (FloorRibbon 80px + 8px gap + DeviceListPanel 36px 收起态 = 124px 左侧总占用)
- 内容: 现有 `floor-list` 业态色条按楼标识 + 当前楼高亮 + 基准层标识
- 点击切楼层 → 触发 cinematic-lite transition (50ms 内换图, 不走完整 §4 过渡)
- outdoor 模式不显示该浮窗

### 13.4 楼栋迷你视图位置

现状: indoor center 左下角浮起
新: 改贴左下角, 跟跟踪条 (6) 上下排 (跟踪条优先级高靠下, 楼栋迷你在其上方; 同时 ≥6 层才显示, 不冲突时不挤)

### 13.5 主题浅色化

按 §3.3 替换所有深色 token (~80 处)。重点关注:
- `.indoor-screen` 根元素背景 (从 `radial-gradient(深蓝)` 改 `var(--lmg-panel-bg)` 或 浅灰 #f0f4f8 跟室外 .map-wrap 一致)
- `.bg-map` + `.bg-overlay` (现有作为模糊背景的室外缩略, 在浅色主题下改成淡灰半透明)
- `.left-section`, `.indoor-search`, `.left-title`, `.area-item`, `.floor-item` 等所有面板背景与文字
- `.cluster-bubble`, `.dev-marker`, `.dev-pin-cap`, `.dev-pin-glow` 等 marker 级样式 (注意: marker 颜色按业务 status 保留, 仅文字/底色改浅)
- `.cf-popover`, `.cf-pop-head` 等跨层 popover
- `.building-mini-floating`, `.bm-stack`, `.bm-floor` 楼栋迷你
- `.right-tabs`, `.right-table` 表格

执行原则: 用 sed 全替换 + 手 review marker/dot 系颜色 (避免误伤业务语义色)。

### 13.6 退出 indoor 路径

- 右上 × → `$emit('exit')` → `RealtimePositioning` 走 `exitIndoorWithTransition`
- ESC 键 → 同上
- 模式胶囊点 "室外" → 同上
- 双击空白楼层区 (新增) → 同上

### 13.7 大屏 IndoorView.vue 完全不动

任何修改限于 `IndoorViewEmbedded.vue`。如发现部分逻辑实际可共用, 不动大屏代码, 抽出 helper 到独立 utility 文件双方各自 import。

### 13.8 共享低层模块改动评估

| 模块 | 用方 | 改动建议 |
|------|------|---------|
| `composables/useDeviceClustering.js` | IndoorViewEmbedded + 大屏 IndoorView + HistoryIndoorView | **不动**, 仅 IndoorViewEmbedded 内部使用方调整 |
| `stores/clusterSettings.js` | 同上 + FloorCalibrationView | **不动** |
| `realtime/markerRenderer.js` | RealtimePositioning (outdoor) | 改 L1-L5 安全 (见 §11.4) |
| `components/DeviceDetailPanel.vue` | IndoorViewEmbedded + DeviceCenter + 大屏 | **不动**, indoor 模式继续 async-import |

---

## §14 影响文件清单

### 14.1 新建

```
frontend/src/styles/location-map-glass.css                    主题 token
frontend/src/views/location-map/components/ModeCapsule.vue    左上模式胶囊
frontend/src/views/location-map/components/OverviewPanel.vue  右上概览 (改名 + 升级)
frontend/src/views/location-map/components/TrackingChipBar.vue 左下跟踪条
frontend/src/views/location-map/components/MapToolbar.vue     右下工具栏
frontend/src/views/location-map/components/FloorRibbon.vue    左侧楼层条 (indoor)
frontend/src/views/location-map/components/FilterPopover.vue  滤镜 popover
frontend/src/views/location-map/realtime/cinematicTransition.js 影院过渡 orchestrator
```

### 14.2 修改

```
frontend/src/views/location-map/LocationMapLayout.vue         去掉独立面包屑, import 主题 css
frontend/src/views/location-map/RealtimePositioning.vue       重排浮窗组件, 接入 cinematic transition
frontend/src/views/location-map/IndoorViewEmbedded.vue        ★大重构: 三栏拆为浮窗 + 浅色化
frontend/src/views/location-map/components/DeviceListPanel.vue  分组+视图模式+收起态升级
frontend/src/views/location-map/components/DeviceDetailDrawer.vue 信息分区重排
frontend/src/views/location-map/components/DeviceMarkerTooltip.vue 富化 + 钉位
frontend/src/views/location-map/components/LocationMapBase.vue  marker hover 传 position 给 tooltip
frontend/src/views/location-map/realtime/markerRenderer.js    L1-L5 视觉档
frontend/src/views/location-map/realtime/markerRenderer.css   L1-L5 CSS
```

### 14.3 删除

```
frontend/src/views/location-map/components/ModeSwitcher.vue     合并到 ModeCapsule
frontend/src/views/location-map/components/OutdoorStatsPanel.vue 改名为 OverviewPanel
```

(注: 删除是逻辑替换; 实际操作可保留旧文件直到新组件全部上线后再 cleanup)

### 14.4 完全不动

```
frontend/src/views/IndoorView.vue                              大屏
frontend/src/views/OverviewScreen.vue                          大屏
frontend/src/views/location-map/HistoryTrajectory.vue          历史轨迹
frontend/src/views/location-map/HistoryIndoorView.vue          历史轨迹
frontend/src/composables/useDeviceClustering.js                共享
frontend/src/stores/clusterSettings.js                         共享
frontend/src/services/positions/*                              数据层
后端 / API / SSE 协议                                          后端
```

---

## §15 Sprint 切片建议 (4 个)

| Sprint | 周期 | 内容 | 可见成果 / 验收 |
|--------|------|------|----------------|
| **S1 主题与浮窗壳子** | 1-2 周 | §3 主题 token + LocationMapLayout 注入 + §2 浮窗壳子骨架 + §5 ModeCapsule + §6 OverviewPanel 改名升级 + outdoor 现有控件搬到玻璃容器 + 删除独立面包屑 | 室外页面"换皮"完成: 玻璃浮窗, 100% 地图视口; indoor 暂时维持现状 (双击/胶囊点"室内" 仍走老 IndoorViewEmbedded 全屏接管, 无过渡 — S2 才接入过渡) |
| **S2 影院过渡 + Indoor 重构** | 2 周 | §4 cinematicTransition 模块 + §13 IndoorViewEmbedded 三栏拆浮窗 + 浅色化 + §13.3 FloorRibbon + indoor 模式的 OverviewPanel 切换内容 | 进入/退出 indoor 有 cinematic 效果; indoor 跟 outdoor 视觉统一 |
| **S3 内容升级** | 1 周 | §7 设备列表分组树/视图切换/滤镜 popover/收起态 + §8 抽屉重排 + §9 TrackingChipBar + §10 MapToolbar + §12 Tooltip 富化 | 列表/详情/跟踪/工具栏全部就位, 抽屉信息分区清晰 |
| **S4 Marker + 收尾** | 0.5-1 周 | §11 Marker 5 档视觉 + S1-S3 联调打磨 + 性能测试 (backdrop-filter on/off 帧率对比) + 移动适配评估 + bug 清单 | 像素级完成, 可发布 |

每 Sprint 结束部署到测试服, 等用户截图反馈再开下一 Sprint (参照 [feedback_no_playwright_global_audit](memory/feedback_no_playwright_global_audit.md))。

---

## §16 风险与缓解

| # | 风险 | 影响等级 | 缓解 |
|---|------|---------|------|
| R1 | backdrop-filter 多浮窗 + 地图渲染并行掉帧 | 中 | S4 性能测试; `@supports not (backdrop-filter)` 降级为 rgba 实色; 浮窗 ≤7 个不堆叠超过 2 层 |
| R2 | AMap zoom + CSS transform 协同时序撕裂 | 高 | S2 单独 spike 调试; 必要时双层渲染 (新 indoor 容器与 AMap 容器 sibling, 用 opacity 切换而非 mount/unmount) |
| R3 | IndoorViewEmbedded 重构破坏现有功能 | 高 | 增量 git diff 友好重构 (按 §13.2 表逐区域改, 每改 1 区先 build); 改前先用 grep 找出该区相关的 CSS class 和 JS 引用; 配合用户截图验收 |
| R4 | 浮窗 z-index 体系混乱 | 中 | §2.3 z-index 表为唯一源, 所有新组件遵循; PR 时 grep 自查 |
| R5 | 共享低层模块改动连累历史/大屏 | 高 | §11.4 / §13.8 评估清单, 改动共享前必须 grep 全部使用方; 若动则就地 fork 而非修改源 |
| R6 | spec 字段名跟实际代码不符 | 中 | 实施时所有提到字段名 (例 `device._position`, `area.boundary_polygon`) 先 grep 验证存在再用 (参照 [feedback_plan_field_name_trust](memory/feedback_plan_field_name_trust.md)) |
| R7 | 移动端浮窗挤压 | 低 | S4 评估; `<768px` 切"经典抽屉" (浮窗化退化为全屏抽屉) 作为后续 sprint |
| R8 | 玻璃拟态影响 marker 可读性 | 低 | 浮窗 hover 时背景 strong 化; tooltip 与 marker 直接 pin 不被浮窗遮挡 |
| R9 | 影院过渡占用关键时间打断操作 | 低 | 过渡期 input 锁定; 提供 fast-path skip (按住 Shift 进 indoor 不走过渡, 直接 mount) |
| R10 | 用户后续可能反悔 indoor 内容全保留 | 低 | 本 spec 已声明 "先对齐后迭代", 后续 sprint 评估精简; 拆 popover 而非全删, 便于关 / 开 |

---

## §17 验收标准

每 Sprint 结束需满足:

1. **构建无 error** (`cd frontend && npm run build`)
2. **页面 console 无 critical error** (warning 可接受)
3. **三方独立验证**: 改完截图大屏 `/indoor-screen` + 历史轨迹 `/location-map/history` 跟改前 pixel-level 不变
4. **关键路径手测**:
   - 实时定位首屏渲染 < 1.5s
   - 双击 polygon 进入 indoor 过渡顺滑 (主观, 用户验收)
   - 跟踪 5 个设备无 console error, chip 条/抽屉/列表三处状态同步
   - SSE 持续推送 60s 内 marker 位置更新无错位
5. **性能基线**: outdoor 模式空闲帧率 ≥ 50fps (Chrome DevTools Performance 抓 10s)
6. **关键 UX 流验证**:
   - 首屏 → 左设备列表点设备 → 抽屉滑入, 列表行高亮, marker 飞至
   - 双击 polygon → cinematic 进入 indoor (S2+) → indoor 浮窗就位 → 点设备 → indoor 抽屉显示
   - indoor 切楼层 → 楼层条点击 → 楼层图无闪烁更换
   - 跟踪 3 个设备 → 左下 chip 条显示 3 个 chip → 单击 chip 切主目标 → 抽屉 tab 切换
   - 退出 indoor (× / ESC) → cinematic 退出 (S2+) → 回 outdoor 视野

---

## §18 后续 (Out of Scope, 但已规划)

| # | 项 | 时机 |
|---|---|------|
| F1 | 历史轨迹模块按本 spec 重构 | 本 spec 全部 S1-S4 上线后立刻启动 |
| F2 | indoor 内容精简 (业态 chip / 透视模式 / 右栏表格 评估去留) | F1 后 2-4 周, 看实际使用反馈 |
| F3 | 移动端深度适配 | F1-F2 完成后 |
| F4 | indoor 多区域无缝切换 (现状切换需退出再进) | F2 后, 跟"室内多建筑"需求合并 |
| F5 | 大屏可选同步浅色化 | 用户提出明确需求时, 独立 spec |
| F6 | 告警脉冲动画跟告警中心 v0.6 联动 | 独立 ticket, 跟告警中心团队对齐 |

---

## §19 词汇表

| 术语 | 含义 |
|------|------|
| **沉浸式** | 地图占满路由内容区 (红框), 所有 UI 控件浮窗叠加, 无独立 chrome bar |
| **浮窗 (.lmg-panel)** | 玻璃拟态 半透明白底 + backdrop-blur 的悬浮面板 |
| **玻璃拟态** | Glassmorphism: 模糊背景 + 半透明 + 细描边 + 软阴影的视觉语言 |
| **影院过渡** | outdoor↔indoor 切换时的 zoom + crossfade + scale 组合动画, 600-800ms |
| **主目标** | tracking store 中 `primaryId` 指向的设备, 多目标跟踪中地图 panTo 跟随的对象 |
| **lmg** | Location-Map-Glass 的 CSS 命名空间前缀 |

---

## §20 历史与备注

- **2026-05-28**: 初版, 由 brainstorming session 收口 7 项决策落地 (D1-D7)
- 本 spec 涉及的具体实施步骤、API 信号、单元/集成测试用例等, 在后续 writing-plans 阶段展开

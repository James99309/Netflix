> **⚠️ DEPRECATED 2026-05-27**: 此 plan (Plan A 抽 IndoorMapRenderer 件路线) 执行中翻车 — floor.image_path 字段不存在导致三处同时挂. 已被 Plan B 复制路线替代: see `2026-05-27-location-map-stage1-sprint2b-plan-b-copy-plan.md`. 仅作历史参考保留.
# 定位地图阶段 1 — Sprint 2B: indoor 接入 + 抽 IndoorMapRenderer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 从大屏 `IndoorView.vue` (2288 行) 抽出 `IndoorMapRenderer.vue` 渲染核心 (~900 行), 接入三处 (大屏 IndoorView / Sprint 1 IndoorViewEmbedded / Sprint 2 HistoryTrajectory). 补 HistoryTrajectory indoor 段轨迹渲染 + 跨界 outdoor↔indoor flip + 末点幽灵延续 + 跨楼层箭头 + 统计补齐 + 删旧 Trajectory.vue.

**Architecture:**
- 抽件路线 (用户拍板): 不"提前抽出件 + 整洁抽象", 走"先大屏整页复制 (Sprint 1.5 已做) → 后抽渲染核心 (Sprint 2B 现在做)" 实务路线. IndoorMapRenderer 是 IndoorView 中央渲染部分 (image + 3D 透视 + markers + cluster + spider + cross-floor badge) 的 props-driven 提取
- 3 个 consumer 同步切换: 大屏 IndoorView 外壳保留 + 中央改用抽件 / Sprint 1 IndoorViewEmbedded 同款改造 / Sprint 2 HistoryTrajectory 在 IndoorMapRenderer overlay slot 上叠加轨迹 SVG
- 跨界 flip: HistoryTrajectory 内部 `currentMode: 'outdoor'|'indoor'` ref, 监听 trajectory player 当前点 mode 自动切. `<transition name="mode-flip">` 300ms fade
- 主题: Sprint 2B 暂沿 IndoorView 暗色 (CSS 变量化但不切 light, 后期单独工作)

**Tech Stack:**
- Vue 3.5 + Pinia (现有, 无新 store)
- CSS 3D transform (orbit + board), preserve-3d
- AMap JS API 2.0 (LocationMapBase outdoor 沿用; IndoorMapRenderer 不依赖 AMap, 纯 DOM/CSS)
- 复用现有 composables: `useClusterSettings`, `useDeviceClustering`, `spiderfyOffsets`
- 复用 Sprint 1 模块: `markerRenderer.createMarkerEl` (outdoor 用) — indoor 用 IndoorView 既有的 pin 形态 (dev-marker DOM)

**Sprint context:**
- 本 Sprint = Sprint 2B (Sprint 2 的第二半). Sprint 2A (历史轨迹 outdoor) 已交付 (commit `f32d2a2`).
- Sprint 2B 完成后阶段 1 (业务呈现) 收尾, 阶段 2 (后端引擎 brainstorming) 启动.
- 不切真后端 trajectory API (留阶段 2/3 一起切)

**Spec 引用:** [docs/superpowers/specs/2026-05-26-location-map-stage1-sprint2-design.md](../specs/2026-05-26-location-map-stage1-sprint2-design.md) §3 (Sprint 2B 详细设计) — 含 IndoorMapRenderer props/emits/slot 契约

**前置已交付:**
- Sprint 1 (`ce10d17` + Round 2 `5777b0f`): RealtimePositioning 14 子组件
- Sprint 1.5 (`74bb2d0`, image `33d0c510`): IndoorViewEmbedded.vue 整页复制大屏 IndoorView, 跑通 indoor 接管
- Sprint 2A (`f32d2a2`): HistoryTrajectory outdoor 完整 + 8 个 history/ 模块 + Player + StatsCard

**关键 Memory 约束 (Sprint 1/2A 同款, 全部按学到的执行):**
- `feedback_host_source_vs_container` — ★★ 改完先 scp 到 host `/root/Netflex_claude/Netflex/frontend/`, 不能只 docker cp
- `feedback_frontend_build_first` — 用 `node:20-slim` docker run build
- `feedback_deploy_verify_port` — curl 验 `:5003`
- `feedback_no_playwright_global_audit` — 视觉验证全部用户截图反馈
- `feedback_no_auto_commit` — 等显式指令再 commit
- `feedback_silent_class_hotpatch` — 改完同步本地 mirror + git status
- `feedback_lucide_map_shadow` — lucide `Map` icon 别遮 `globalThis.Map`
- `feedback_windows_tmp_edit_path` — Win Edit 落 D:\tmp\

---

## File Structure (Sprint 2B 改动清单)

### 新增 (1 + 子件)

```
frontend/src/views/location-map/components/
  └── IndoorMapRenderer.vue                     (新, ~900 行) 中央渲染核心抽件
                                                 props-driven (无 route 读取, 无 data 加载, 纯渲染)

frontend/src/views/location-map/history/         (Sprint 2A 已建子目录)
  └── indoorTrajectoryOverlay.js                (新, ~120 行) HistoryTrajectory indoor 段 SVG overlay 工厂
```

### 修改 (5 文件)

- **修改** `frontend/src/views/IndoorView.vue` (大屏入口, 2288 → ~1500 行):
  - 移除中央渲染部分 (template 127-260 + 相关 script 约 600 行 + style 约 400 行)
  - 改用 `<IndoorMapRenderer ... />` 配置接入
  - 保留: 左栏 (area tree / 楼层列表 / 业态网格) / 右栏 (DeviceDetailPanel) / 顶部 (search / 退出) / 底部 (viewMode 控制)
  - 数据加载逻辑保留 (route reading / loadAreas / loadFloorDevices)

- **修改** `frontend/src/views/location-map/IndoorViewEmbedded.vue` (Sprint 1.5 副本, 2291 → ~1500 行):
  - 同步 IndoorView 改造 (复制 IndoorView 改完后的版本, 保留 props 接收 / exit emit)

- **修改** `frontend/src/views/location-map/HistoryTrajectory.vue` (Sprint 2A 落地 404 行, Sprint 2B 后约 580 行):
  - 加 `currentMode: 'outdoor'|'indoor'` ref + watch trajectory 播放点切换
  - `<template v-if="currentMode === 'outdoor'">` 保 Sprint 2A 全套
  - `<template v-else>` 新增 indoor 模式: `<IndoorMapRenderer ... ><template #overlay><IndoorTrajectoryOverlay ... /></template></IndoorMapRenderer>`
  - 加跨界 flip transition + 幽灵延续 1-2s 渐隐 outdoor 末点 / indoor 末点
  - 加跨楼层箭头 (复用 Sprint 1 FloorIndicator.vue 或新建 simpler indicator)
  - 加 floor_switches / area_dwell_top 统计 (Sprint 2A 留空)
  - 删 indoor 段时间轴灰条 + toast (现 indoor 段真渲染)

- **修改** `frontend/src/views/location-map/components/TrajectoryPlayer.vue`:
  - `indoorSegments` prop 不再需要 (Sprint 2B 不显示 indoor 灰条, 因为 indoor 真渲染)
  - 保留接口但允许传空 (兼容 Sprint 2A 行为, Sprint 2B 不传)

- **修改** `frontend/src/views/location-map/components/TrajectoryStatsCard.vue`:
  - 加 floor_switches / area_dwell_top 两行显示
  - 删 `Sprint 2A: 楼层切换 / 区域停留 Top 留 Sprint 2B 补` 提示

### 删除 (1 文件)

- **删除** `frontend/src/views/Trajectory.vue` (Sprint 0 标 deprecated, 路由 /trajectory 重定向已稳)

---

## 总览 Tasks 顺序与依赖

| # | Task | 依赖 | 估时 |
|---|---|---|---|
| 1 | IndoorMapRenderer.vue 抽件 (~900 行新组件) | — | 6-8h (最大) |
| 2 | 大屏 IndoorView.vue 改用 IndoorMapRenderer | T1 | 2-3h |
| 3 | Sprint 1 IndoorViewEmbedded.vue 改用 IndoorMapRenderer | T1 | 1-2h |
| 4 | indoorTrajectoryOverlay.js + HistoryTrajectory indoor 段渲染 | T1 | 2-3h |
| 5 | HistoryTrajectory 跨界 flip (outdoor↔indoor) | T4 | 1-2h |
| 6 | 末点幽灵延续 (1-2s 渐隐) | T5 | 1h |
| 7 | 跨楼层垂直箭头 | T4 | 1h |
| 8 | 统计补齐 (floor_switches / area_dwell_top) | T4 | 1h |
| 9 | 删旧 Trajectory.vue + 收尾 (TrajectoryPlayer 清理 indoorSegments prop) | T5-T8 | 30min |
| 10 | Build + scp 到 host + deploy + 用户视觉验证 | T9 | 1-2h |
| 11 | make deploy 烘 image (Sprint 2A + 2B 一起持久化) | T10 | 5-10min |

**总估时**: 17-25h, 单人 2.5-4 天.

**依赖图**:
```
T1 IndoorMapRenderer (抽件) ────┬─→ T2 IndoorView 接入
                                  ├─→ T3 IndoorViewEmbedded 接入
                                  └─→ T4 HistoryTrajectory indoor 段
                                           ├─→ T5 跨界 flip ─→ T6 幽灵延续
                                           ├─→ T7 跨楼层箭头
                                           └─→ T8 统计补齐
                                                              │
                                                              ↓
                                                          T9 删旧 + 收尾
                                                              │
                                                              ↓
                                                  T10 Build + Deploy + Verify
                                                              │
                                                              ↓
                                                       T11 make deploy
```

---

## Task 1: IndoorMapRenderer.vue 抽件 (最大风险)

**Files:**
- Create: `frontend/src/views/location-map/components/IndoorMapRenderer.vue` (~900 行)
- Reference: `frontend/src/views/IndoorView.vue` (2288 行, T2 不改 直到 T2)

**Goal:** 从 IndoorView 抽出"中央渲染" — image + 3D 透视 + markers + cluster + spider + cross-floor badges, props-driven (无 route 依赖, 无内部 data 加载).

**API 契约** (spec §3.1, 三处 consumer 共用):

**Props**:
```js
{
  floor: { type: Object, default: null },         // { id, name, image_path, image_width, image_height, scale, rulerData, ... }
  devices: { type: Array, default: () => [] },    // [{ id, name, indoor_pos_x, indoor_pos_y, ... }]
  persons: { type: Array, default: () => [] },
  highlightedDeviceId: { type: Number, default: null },
  highlightedPersonId: { type: Number, default: null },
  crossFloorMap: { type: Object, default: () => ({}) },  // { [deviceId]: { cross_count } }
  viewMode: { type: String, default: '3D' },      // '2D' | '3D'
  initialZoom: { type: Number, default: 1.0 },
  showClusters: { type: Boolean, default: true },
  showSpider: { type: Boolean, default: true },
  showLabels: { type: Boolean, default: true },
  showCrossFloorBadges: { type: Boolean, default: true },
  theme: { type: String, default: 'dark' },       // 'dark' 暂支持 (light 留后期)
}
```

**Emits**:
```
device:click       (device)
person:click       (person)
marker:hover       (item, position)
viewport:change    ({ zoom, panX, panY, rotation })  // 让 overlay slot 同步 transform
cluster:expand     (cluster)
cluster:collapse   ()
cross-floor:open   (device)
```

**Slot**:
- default scoped slot named `overlay` — caller 在 floor-board 上画自定义 overlay (SVG/Canvas), 跟随 transform

---

- [ ] **Step 1.1: 拉本地 IndoorView.vue 全文 + 关键 section grep**

```bash
ssh root@100.73.245.109 'cat /root/Netflex_claude/Netflex/frontend/src/views/IndoorView.vue' > "D:/tmp/IndoorView-source.vue"
ssh root@100.73.245.109 'grep -nE "<main class=\"indoor-center|<div class=\"center-floor|<div class=\"floor-stage|<div class=\"floor-orbit|<div class=\"floor-board|<img.*floor-img|<div class=\"markers-layer|<div v-for.*dev-marker|<div v-for.*personSingles|<div v-for.*devClusters|<div v-for.*personClusters|<template v-if=\"expandedCluster\"|orbitTransform|boardTransform|capBillboard|clusterBillboard|markerStyle|personMarkerStyle|posStyle|onMarkerClick|onClusterClick|onSpiderMemberClick|openCrossPopover|onWheelOnTrack" /root/Netflex_claude/Netflex/frontend/src/views/IndoorView.vue'
```

Expected: 列出抽件需要复制的 template / function 行号. 用此为抽件骨架.

- [ ] **Step 1.2: 新建 IndoorMapRenderer.vue 骨架**

文件: `D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/IndoorMapRenderer.vue` (新建)

骨架内容 (template + script setup props/emits + 空 styles):

```vue
<!--
  IndoorMapRenderer.vue — indoor 楼层渲染核心抽件.
  Sprint 2B (2026-05-27): 从大屏 IndoorView 中央部分抽出.

  职责 (单一渲染):
    - 楼层图片 (image_path) + clipPath 裁切 (rulerData.cropPolygon)
    - CSS 3D 透视: orbit (绕视口旋转) + board (平移缩放), preserve-3d
    - markers (设备 + 人员) DOM 定位, 跟随 transform
    - cluster bubble (聚合显示) + spider 展开
    - cross-floor 角标
    - overlay slot (caller 自由叠加 SVG/Canvas, 跟随 transform)

  不做:
    - 不读 route, 不拉 data — 全 props 驱动
    - 不管 area 选择 / floor 列表 (caller 外壳管)
    - 不管搜索 / 退出 / DeviceDetailPanel (caller 外壳管)

  Consumer:
    1. 大屏 IndoorView.vue (route /indoor-screen) — caller 外壳=左 area/楼层树 + 右 DeviceDetailPanel + 顶 search + 底 viewMode 控制
    2. Sprint 1 IndoorViewEmbedded.vue (嵌入 RealtimePositioning) — caller 外壳=同上
    3. Sprint 2 HistoryTrajectory.vue indoor 段 — caller 外壳=Sprint 2A 已有 (查询条/列表/Player/Stats), overlay slot 画 trajectory SVG
-->
<template>
  <div class="indoor-map-renderer" :data-theme="theme" :class="`view-${viewMode}`" ref="rootEl">
    <div v-if="!floor" class="imr-state">无楼层数据</div>
    <div v-else-if="!floor.image_path" class="imr-state">该楼层未上传图纸 (floor_id: {{ floor.id }})</div>
    <div v-else class="center-floor">
      <div class="floor-stage">
        <div
          class="floor-orbit"
          :class="{ interacting: isInteracting }"
          :style="{ transform: orbitTransform }"
        >
          <div
            class="floor-board"
            :class="{ interacting: isInteracting }"
            :style="{ transform: boardTransform }"
          >
            <img
              :src="floorImgUrl"
              class="floor-img"
              :style="cropPath ? { clipPath: cropPath, WebkitClipPath: cropPath } : null"
              @load="onFloorImgLoad" @error="onFloorImgError"
            />
            <!-- markers / clusters / spider 各 v-for -->
            <div class="markers-layer" v-if="canRenderMarkers">
              <!-- 单设备 marker -->
              <div v-for="d in devSingles" :key="d.id"
                   class="dev-marker"
                   :class="[`mk-${devKind(d)}`, { highlighted: d.id === highlightedDeviceId }]"
                   :style="markerStyle(d)"
                   :title="`${d.name || d.device_type} (${devKind(d)}) · 单击查看详情`"
                   @pointerdown.stop @mousedown.stop @mouseup.stop
                   @click.stop="onMarkerClick(d)">
                <div class="dev-pin-line"></div>
                <div class="dev-pin-cap" :style="capBillboard">
                  <span class="dev-pin-label" v-if="showLabels">{{ devShort(d) }}</span>
                </div>
                <div class="dev-pin-glow"></div>
                <button v-if="showCrossFloorBadges && crossFloorMap[d.id]"
                        type="button"
                        class="cf-badge"
                        :title="`${crossFloorMap[d.id].cross_count} 个跨层关联设备 · 点击查看`"
                        @pointerdown.stop @pointerup.stop @mousedown.stop @mouseup.stop
                        @click.stop.prevent="$emit('cross-floor:open', d)">
                  ↕{{ crossFloorMap[d.id].cross_count }}
                </button>
              </div>
              <!-- 人员 marker -->
              <div v-for="p in personSingles" :key="`p${p.id}`"
                   class="dev-marker mk-person"
                   :class="{ highlighted: p.id === highlightedPersonId }"
                   :style="personMarkerStyle(p)"
                   :title="`${p.name || '人员'} (${p.department_name || '未分组'})`"
                   @click.stop="$emit('person:click', p)">
                <div class="dev-pin-line"></div>
                <div class="dev-pin-cap" :style="capBillboard">
                  <span class="dev-pin-label" v-if="showLabels">{{ personShort(p) }}</span>
                </div>
                <div class="dev-pin-glow"></div>
              </div>
              <!-- cluster bubble + spider 展开 (代码从 IndoorView 复制) -->
              <!-- ... 在 Step 1.4 / 1.5 详细补全 -->
            </div>

            <!-- Sprint 2B 新增: overlay slot (scoped, caller 接收 viewport 信息以同步 transform) -->
            <div class="imr-overlay" v-if="$slots.overlay">
              <slot name="overlay" :viewport="viewportData" :floor="floor"></slot>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { useClusterSettings } from '../../../stores/clusterSettings'
import { useDeviceClustering, spiderfyOffsets } from '../../../composables/useDeviceClustering'

const props = defineProps({
  floor: { type: Object, default: null },
  devices: { type: Array, default: () => [] },
  persons: { type: Array, default: () => [] },
  highlightedDeviceId: { type: Number, default: null },
  highlightedPersonId: { type: Number, default: null },
  crossFloorMap: { type: Object, default: () => ({}) },
  viewMode: { type: String, default: '3D' },
  initialZoom: { type: Number, default: 1.0 },
  showClusters: { type: Boolean, default: true },
  showSpider: { type: Boolean, default: true },
  showLabels: { type: Boolean, default: true },
  showCrossFloorBadges: { type: Boolean, default: true },
  theme: { type: String, default: 'dark' },
})

const emit = defineEmits([
  'device:click', 'person:click', 'marker:hover',
  'viewport:change',
  'cluster:expand', 'cluster:collapse',
  'cross-floor:open',
])

const rootEl = ref(null)
const isInteracting = ref(false)
const rotation = ref(0)
const panX = ref(0)
const panY = ref(0)
const zoom = ref(props.initialZoom)
const expandedCluster = ref(null)

// ===== Transforms =====
const orbitTransform = computed(() => `rotateX(${props.viewMode === '3D' ? 50 : 0}deg) rotateZ(${rotation.value}deg)`)
const boardTransform = computed(() => `translate(${panX.value}px, ${panY.value}px) scale(${zoom.value})`)
const capBillboard = computed(() => `rotateZ(${-rotation.value}deg) rotateX(${props.viewMode === '3D' ? -50 : 0}deg)`)
const clusterBillboard = computed(() => `rotateZ(${-rotation.value}deg) rotateX(${props.viewMode === '3D' ? -50 : 0}deg)`)

const viewportData = computed(() => ({
  zoom: zoom.value,
  panX: panX.value,
  panY: panY.value,
  rotation: rotation.value,
  viewMode: props.viewMode,
}))

watch(viewportData, (v) => emit('viewport:change', v))

// ===== Floor image =====
const floorImgUrl = computed(() => props.floor?.image_path ? `/api/floors/${props.floor.id}/image` : '')
const cropPath = computed(() => {
  const poly = props.floor?.rulerData?.cropPolygon
  const iw = props.floor?.rulerData?._imgW || props.floor?.image_width || 0
  const ih = props.floor?.rulerData?._imgH || props.floor?.image_height || 0
  if (!poly || poly.length < 3 || !iw || !ih) return null
  const pts = poly.map(p => `${(p.x/iw*100).toFixed(2)}% ${(p.y/ih*100).toFixed(2)}%`).join(', ')
  return `polygon(${pts})`
})

function onFloorImgLoad() { /* 可选: emit 'floor:loaded' */ }
function onFloorImgError() { console.error('[IndoorMapRenderer] floor image load failed:', floorImgUrl.value) }

// ===== Markers & Clustering =====
const clusterSettings = useClusterSettings()
const canRenderMarkers = computed(() => !!props.floor && props.devices.length + props.persons.length > 0)

// useDeviceClustering composable: 返回 { singles, clusters }
const devClustering = useDeviceClustering(
  computed(() => props.devices.filter(d => d.indoor_pos_x != null && d.indoor_pos_y != null)),
  computed(() => props.floor),
  computed(() => props.showClusters && clusterSettings.enabled)
)
const personClustering = useDeviceClustering(
  computed(() => props.persons.filter(p => p.indoor_pos_x != null && p.indoor_pos_y != null)),
  computed(() => props.floor),
  computed(() => props.showClusters && clusterSettings.enabled)
)

const devSingles = computed(() => devClustering.value?.singles || [])
const devClusters = computed(() => devClustering.value?.clusters || [])
const personSingles = computed(() => personClustering.value?.singles || [])
const personClusters = computed(() => personClustering.value?.clusters || [])

const spiderfyMembers = computed(() => {
  if (!expandedCluster.value) return []
  return spiderfyOffsets(expandedCluster.value.members || []).map((offset, i) => ({
    ...offset,
    item: expandedCluster.value.members[i],
    kind: expandedCluster.value._kind,
  }))
})
const spiderHaloR = computed(() => {
  if (!expandedCluster.value) return 0
  const scale = props.floor?.scale || 1
  return Math.max(60, Math.sqrt(expandedCluster.value.count) * 30) * scale
})

// ===== Marker DOM 定位 =====
function posStyle(cx, cy) {
  const scale = props.floor?.scale || 1
  return {
    position: 'absolute',
    left: (cx * scale) + 'px',
    top: (cy * scale) + 'px',
    transform: 'translate(-50%, -100%)',
  }
}

function markerStyle(d) {
  return posStyle(d.indoor_pos_x, d.indoor_pos_y)
}
function personMarkerStyle(p) {
  return posStyle(p.indoor_pos_x, p.indoor_pos_y)
}

// ===== marker helpers =====
function devKind(d) {
  if (d._status === 'alarm' || d.alarm_active) return 'alarm'
  if (d._status === 'offline' || d.is_alive === false) return 'offline'
  return 'online'
}
function devShort(d) {
  return (d.name || d.device_type || '').slice(0, 6)
}
function personShort(p) {
  return (p.name || '').slice(0, 4)
}

// ===== Handlers =====
function onMarkerClick(d) { emit('device:click', d) }

function onClusterClick(cluster, kind, ev) {
  if (!props.showSpider) {
    emit('cluster:expand', cluster)
    return
  }
  if (expandedCluster.value && expandedCluster.value.id === cluster.id) {
    expandedCluster.value = null
    emit('cluster:collapse')
  } else {
    expandedCluster.value = { ...cluster, _kind: kind }
    emit('cluster:expand', cluster)
  }
}

function onSpiderMemberClick(m) {
  if (m.kind === 'person') emit('person:click', m.item)
  else emit('device:click', m.item)
  expandedCluster.value = null
  emit('cluster:collapse')
}

// ===== Pan / Zoom / Rotate (interaction) =====
// Sprint 2B: 简化复制 IndoorView 的鼠标 drag / wheel zoom 逻辑
let dragStartX = 0, dragStartY = 0, dragPanX = 0, dragPanY = 0
function onMouseDown(e) {
  isInteracting.value = true
  dragStartX = e.clientX; dragStartY = e.clientY
  dragPanX = panX.value; dragPanY = panY.value
  document.addEventListener('mousemove', onMouseMove)
  document.addEventListener('mouseup', onMouseUp)
}
function onMouseMove(e) {
  panX.value = dragPanX + (e.clientX - dragStartX)
  panY.value = dragPanY + (e.clientY - dragStartY)
}
function onMouseUp() {
  isInteracting.value = false
  document.removeEventListener('mousemove', onMouseMove)
  document.removeEventListener('mouseup', onMouseUp)
}

function onWheel(e) {
  e.preventDefault()
  const delta = e.deltaY > 0 ? 0.95 : 1.05
  zoom.value = Math.max(0.5, Math.min(4, zoom.value * delta))
}

onMounted(() => {
  if (rootEl.value) {
    rootEl.value.addEventListener('mousedown', onMouseDown)
    rootEl.value.addEventListener('wheel', onWheel, { passive: false })
  }
})
onUnmounted(() => {
  if (rootEl.value) {
    rootEl.value.removeEventListener('mousedown', onMouseDown)
    rootEl.value.removeEventListener('wheel', onWheel)
  }
  document.removeEventListener('mousemove', onMouseMove)
  document.removeEventListener('mouseup', onMouseUp)
})

// Expose API for consumer external control (optional)
defineExpose({
  resetView() {
    rotation.value = 0; panX.value = 0; panY.value = 0; zoom.value = props.initialZoom
  },
  collapseSpider() {
    if (expandedCluster.value) { expandedCluster.value = null; emit('cluster:collapse') }
  },
})
</script>

<style scoped>
.indoor-map-renderer {
  position: relative;
  width: 100%; height: 100%;
  overflow: hidden;
  perspective: 1500px;
  perspective-origin: 50% 50%;
  background: #0a0e1a;  /* dark theme default, Sprint 2B 不切 light */
}
.imr-state {
  position: absolute; inset: 0;
  display: flex; align-items: center; justify-content: center;
  color: #94a3b8; font-size: 14px;
}
.center-floor { position: relative; width: 100%; height: 100%; }
.floor-stage { position: absolute; inset: 0; transform-style: preserve-3d; }
.floor-orbit {
  position: absolute; left: 50%; top: 50%;
  transform-style: preserve-3d;
  transform-origin: center center;
  transition: transform 0.3s ease;
}
.floor-orbit.interacting { transition: none; }
.floor-board {
  position: relative;
  transform-style: preserve-3d;
  transform-origin: center center;
  transition: transform 0.2s ease;
}
.floor-board.interacting { transition: none; }
.floor-img {
  display: block;
  max-width: none;
  user-select: none;
  pointer-events: none;
}
.markers-layer {
  position: absolute; left: 0; top: 0;
  width: 100%; height: 100%;
  pointer-events: none;
  transform-style: preserve-3d;
}
.dev-marker {
  position: absolute;
  pointer-events: auto;
  transform-style: preserve-3d;
  cursor: pointer;
  --mk-color: #06b6d4;
}
.dev-marker.mk-online  { --mk-color: #06b6d4; }
.dev-marker.mk-person  { --mk-color: #fcd34d; }
.dev-marker.mk-offline { --mk-color: #64748b; }
.dev-marker.mk-alarm   { --mk-color: #ef4444; }
.dev-marker.highlighted {
  filter: drop-shadow(0 0 8px var(--mk-color));
}

.dev-pin-line {
  width: 2px; height: 30px;
  background: linear-gradient(to top, transparent, var(--mk-color));
  margin: 0 auto;
}
.dev-pin-cap {
  position: absolute; bottom: 30px; left: 50%;
  transform: translateX(-50%);
  background: var(--mk-color);
  color: #fff;
  padding: 4px 8px;
  border-radius: 4px;
  font-size: 11px;
  white-space: nowrap;
}
.dev-pin-glow {
  position: absolute; bottom: 0; left: 50%;
  transform: translateX(-50%);
  width: 12px; height: 12px;
  border-radius: 50%;
  background: radial-gradient(ellipse, var(--mk-color) 0%, transparent 70%);
  opacity: 0.6;
}
.cf-badge {
  position: absolute;
  top: -8px; right: -16px;
  background: linear-gradient(135deg, #06b6d4, #a855f7);
  color: #fff;
  border: 0;
  border-radius: 12px;
  padding: 2px 6px;
  font-size: 10px;
  font-weight: 700;
  cursor: pointer;
  z-index: 5;
}

.cluster-bubble {
  position: absolute;
  width: 40px; height: 40px;
  border-radius: 50%;
  background: rgba(6, 182, 212, 0.85);
  color: #fff;
  font-weight: 700;
  font-size: 14px;
  display: flex; align-items: center; justify-content: center;
  cursor: pointer;
  pointer-events: auto;
  transform-style: preserve-3d;
}
.cluster-bubble.cluster-person { background: rgba(245, 158, 11, 0.85); }
.cluster-bubble.cluster-pulse { animation: cluster-pulse 0.6s ease; }
.spider-lines-indoor { position: absolute; left: 0; top: 0; pointer-events: none; }
.spider-member {
  position: absolute;
  width: 24px; height: 24px;
  border-radius: 50%;
  background: var(--mk-color, #06b6d4);
  pointer-events: auto;
  cursor: pointer;
}

.imr-overlay {
  position: absolute; inset: 0;
  pointer-events: none;
  transform-style: preserve-3d;
}

@keyframes cluster-pulse {
  0%   { transform: translate(-50%, -50%) scale(1); }
  50%  { transform: translate(-50%, -50%) scale(1.4); }
  100% { transform: translate(-50%, -50%) scale(1); }
}
</style>
```

- [ ] **Step 1.3: 复制 cluster + spider 子树 template 从 IndoorView (sed -n 抽 line range)**

```bash
# IndoorView 中 cluster + spider 子树大约在 line 200-260 (用 Step 1.1 grep 结果定位精确行)
ssh root@100.73.245.109 'sed -n "200,260p" /root/Netflex_claude/Netflex/frontend/src/views/IndoorView.vue'
```

把"5.13: 设备聚合 bubble" / "5.13: 人员聚合 bubble" / "5.13: 蜘蛛式展开" 三段 template 复制到 IndoorMapRenderer.vue 的 `<div class="markers-layer">` 内, 替换"<!-- ... 在 Step 1.4 / 1.5 详细补全 -->" 注释:

```html
              <!-- cluster bubble (设备) -->
              <div v-for="c in devClusters" :key="`dc-${c.id}`"
                   class="cluster-bubble cluster-dev"
                   :class="{
                     'cluster-expanded': expandedCluster && expandedCluster.id === c.id,
                   }"
                   :style="posStyle(c.cx, c.cy)"
                   :title="`聚合 ${c.count} 个设备 — 点击展开`"
                   @click.stop="onClusterClick(c, 'dev', $event)"
                   @pointerdown.stop @mousedown.stop @mouseup.stop>
                <div class="cluster-inner" :style="clusterBillboard">{{ c.count }}</div>
              </div>
              <!-- cluster bubble (人员) -->
              <div v-for="c in personClusters" :key="`pc-${c.id}`"
                   class="cluster-bubble cluster-person"
                   :class="{
                     'cluster-expanded': expandedCluster && expandedCluster.id === c.id,
                   }"
                   :style="posStyle(c.cx, c.cy)"
                   :title="`聚合 ${c.count} 个人员 — 点击展开`"
                   @click.stop="onClusterClick(c, 'person', $event)"
                   @pointerdown.stop @mousedown.stop @mouseup.stop>
                <div class="cluster-inner" :style="clusterBillboard">{{ c.count }}</div>
              </div>
              <!-- spider 展开成员 + halo + 引线 -->
              <template v-if="expandedCluster && showSpider">
                <svg class="spider-lines-indoor" v-if="floor" preserveAspectRatio="none"
                     :viewBox="`0 0 ${floor.image_width||1} ${floor.image_height||1}`">
                  <circle :cx="(expandedCluster.cx) * (floor.scale||1)"
                          :cy="(expandedCluster.cy) * (floor.scale||1)"
                          :r="spiderHaloR"
                          :fill="expandedCluster._kind === 'person' ? 'rgba(245,158,11,0.18)' : 'rgba(6,182,212,0.18)'"
                          :stroke="expandedCluster._kind === 'person' ? 'rgba(245,158,11,0.6)' : 'rgba(6,182,212,0.6)'"
                          stroke-width="2"
                          stroke-dasharray="6 4" />
                  <line v-for="(m, mi) in spiderfyMembers" :key="`sl-${mi}`"
                        :x1="(expandedCluster.cx) * (floor.scale||1)"
                        :y1="(expandedCluster.cy) * (floor.scale||1)"
                        :x2="(expandedCluster.cx + m.dx) * (floor.scale||1)"
                        :y2="(expandedCluster.cy + m.dy) * (floor.scale||1)"
                        :stroke="expandedCluster._kind === 'person' ? 'rgba(245,158,11,0.85)' : 'rgba(6,182,212,0.85)'"
                        stroke-width="2" />
                </svg>
                <div v-for="(m, mi) in spiderfyMembers" :key="`sm-${mi}`"
                     class="spider-member"
                     :class="m.kind === 'person' ? 'spider-person' : `spider-dev mk-${devKind(m.item)}`"
                     :style="posStyle(expandedCluster.cx + m.dx, expandedCluster.cy + m.dy)"
                     :title="m.item.name || m.item.device_type || ''"
                     @click.stop="onSpiderMemberClick(m)"
                     @pointerdown.stop @mousedown.stop @mouseup.stop>
                  <div class="spider-inner" :style="clusterBillboard"></div>
                </div>
              </template>
```

- [ ] **Step 1.4: scp + docker cp + 静态验证**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/IndoorMapRenderer.vue" root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/components/IndoorMapRenderer.vue
ssh root@100.73.245.109 'docker cp /root/Netflex_claude/Netflex/frontend/src/views/location-map/components/IndoorMapRenderer.vue netflex-app:/app/frontend/src/views/location-map/components/IndoorMapRenderer.vue'
ssh root@100.73.245.109 'grep -nE "defineProps|defineEmits|defineExpose|^import|orbitTransform|boardTransform|posStyle|devClusters|spiderfyMembers|imr-overlay" /root/Netflex_claude/Netflex/frontend/src/views/location-map/components/IndoorMapRenderer.vue | head -20'
```

Expected: import composables + props + emits + 关键 helper 都命中.

- [ ] **Step 1.5: 临时挂载到 RealtimePositioning 验证抽件可独立工作 (调试)**

由于 T1 没 consumer, 不易验证. 临时方案: 在 RealtimePositioning.vue 加一个 dev-only 路径 `?indoor-renderer-test=1` 时直接挂 `<IndoorMapRenderer floor="..."/>` (用 mock floor) 看红色 marker 是否出现. 默认不开. T2/T3/T4 接入后此调试代码可删.

(此 Step 视具体实施情况选做; 若 T2/T3 紧跟着做就直接跳过此 step, 等 T2/T3 验证.)

---

## Task 2: 大屏 IndoorView.vue 改用 IndoorMapRenderer

**Files:**
- Modify: `frontend/src/views/IndoorView.vue` (2288 → ~1500 行)

**Goal:** 移除 IndoorView 中央渲染部分, 改用 `<IndoorMapRenderer>`. 保留外壳 (左 area/楼层树 / 右 DeviceDetailPanel / 顶 search / 底 viewMode 控制).

- [ ] **Step 2.1: 拉 IndoorView 当前内容**

```bash
ssh root@100.73.245.109 'cat /root/Netflex_claude/Netflex/frontend/src/views/IndoorView.vue' > "D:/tmp/IndoorView-T2.vue"
```

- [ ] **Step 2.2: Edit — 删除中央渲染 template (lines ~127-260 — 'indoor-center' main + 子树)**

定位 `<main class="indoor-center" ref="centerEl"` 起到 markers-layer / spider 结束的 `</main>`. 整块替换为 `<IndoorMapRenderer />`:

old_string (示例, 实际边界以文件为准):
```html
      <!-- T4_FLOORPLAN_3D: 楼层平面图 + CSS 3D 透视 -->
      <!-- P3_WHEEL_AXIS_FIX: 事件挂稳定父 -->
      <main class="indoor-center" ref="centerEl"
            @mousedown="onMouseDown"
            @contextmenu.prevent>
        ...所有中央渲染子节点 (loading / state / center-floor / floor-stage / orbit / board / floor-img / markers-layer / dev-marker / personMarker / cluster / spider 等)...
      </main>
```

new_string:
```html
      <main class="indoor-center">
        <IndoorMapRenderer
          :floor="currentFloor"
          :devices="floorDevices"
          :persons="floorPersons"
          :highlighted-device-id="highlightedDeviceId"
          :highlighted-person-id="highlightedPersonId"
          :cross-floor-map="crossFloorMap"
          :view-mode="viewMode"
          :show-clusters="clusterSettings.enabled"
          :show-spider="true"
          :show-labels="true"
          :show-cross-floor-badges="true"
          :theme="'dark'"
          @device:click="onDeviceClick"
          @person:click="onPersonClick"
          @cluster:expand="onClusterExpand"
          @cluster:collapse="onClusterCollapse"
          @cross-floor:open="openCrossPopover"
        />
      </main>
```

- [ ] **Step 2.3: Edit — 删除被抽走的 script 函数 + state**

删除 IndoorView 内 `orbitTransform / boardTransform / capBillboard / clusterBillboard / posStyle / markerStyle / personMarkerStyle / devKind / devShort / personShort / spiderfyMembers / spiderHaloR / onMouseDown / onClusterClick / onSpiderMemberClick / 等` 已经迁到 IndoorMapRenderer 的函数和 computed.

保留 IndoorView 自己用的: `loadAreas / loadFloorDevices / selectArea / switchFloor / 选 device 联动 / 搜索 / exit / DeviceDetailPanel 状态` 等.

(具体函数清单较多, executor 用 grep 找 IndoorView 内有但 IndoorMapRenderer 已有同名的, 全删. 跨 1-2 文件对比清单.)

- [ ] **Step 2.4: Edit — 加 IndoorMapRenderer import + 顶部 viewMode 控制保留**

在 `<script setup>` import 块加:
```js
import IndoorMapRenderer from '../location-map/components/IndoorMapRenderer.vue'
```

底部 viewMode 控制 (2D/透视 切换) 跟 IndoorMapRenderer 通过 prop 联动:
```html
<!-- 底部 viewMode 控制 (已存在, 检查 viewMode ref 还在 IndoorView script) -->
<div class="bottom-controls">
  <button @click="viewMode = '2D'" :class="{ active: viewMode === '2D' }">平面</button>
  <button @click="viewMode = '3D'" :class="{ active: viewMode === '3D' }">透视</button>
</div>
```

- [ ] **Step 2.5: scp + docker cp + grep 验证**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/IndoorView.vue" root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/IndoorView.vue
ssh root@100.73.245.109 'docker cp /root/Netflex_claude/Netflex/frontend/src/views/IndoorView.vue netflex-app:/app/frontend/src/views/IndoorView.vue'
ssh root@100.73.245.109 'wc -l /root/Netflex_claude/Netflex/frontend/src/views/IndoorView.vue && grep -c "IndoorMapRenderer" /root/Netflex_claude/Netflex/frontend/src/views/IndoorView.vue'
```

Expected: 行数从 2288 → ~1500 (-700 行), IndoorMapRenderer 出现 ≥ 2 次 (import + template).

---

## Task 3: Sprint 1 IndoorViewEmbedded.vue 改用 IndoorMapRenderer

**Files:**
- Modify: `frontend/src/views/location-map/IndoorViewEmbedded.vue` (Sprint 1.5 copy, 2291 → ~1500 行)

**Goal:** 跟 IndoorView 同步改造, 但保留 Sprint 1.5 加的 `embedded` prop + `exit` emit + position:relative.

- [ ] **Step 3.1: 把 T2 改完的 IndoorView 内容作为参考, 同步移植到 IndoorViewEmbedded**

由于 IndoorViewEmbedded 是 IndoorView 复制 + 3 处适配 (props/exit/CSS), T2 改完后的"删中央 + 用 IndoorMapRenderer"改造对 IndoorViewEmbedded 是等价的. 步骤:

1. 拉 T2 改完的 IndoorView.vue 内容到 `/tmp/IndoorView-T2-done.vue`
2. 拉当前 IndoorViewEmbedded.vue 到 `/tmp/IndoorViewEmbedded-current.vue`
3. Edit IndoorViewEmbedded: 跟 IndoorView 同款的"删中央 + 换 IndoorMapRenderer"改动套用
4. **不要碰** Sprint 1.5 的 3 处适配:
   - `defineProps` 含 `embedded / projectId / initialAreaId / initialFloorId / focusDeviceId`
   - `exit()` 内 `if (props.embedded) { emit('exit'); return }`
   - `.indoor-screen` CSS `position:relative; flex:1; min-height:0`

```bash
ssh root@100.73.245.109 'cat /root/Netflex_claude/Netflex/frontend/src/views/IndoorView.vue' > "D:/tmp/IndoorView-T2-done.vue"
ssh root@100.73.245.109 'cat /root/Netflex_claude/Netflex/frontend/src/views/location-map/IndoorViewEmbedded.vue' > "D:/tmp/IndoorViewEmbedded-current.vue"
```

- [ ] **Step 3.2: 用 IndoorView 改造模板套到 IndoorViewEmbedded**

在 `D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/IndoorViewEmbedded.vue` 上做跟 T2 同款 4 个 Edit:
1. 删中央渲染 template, 换 `<IndoorMapRenderer ... />` block (跟 T2 Step 2.2 同款)
2. 删被抽走的 script (跟 T2 Step 2.3 同款)
3. import IndoorMapRenderer — 路径是 `'./components/IndoorMapRenderer.vue'` (同级 components/)
4. **保留** Sprint 1.5 的 embedded prop + exit emit + CSS 适配

- [ ] **Step 3.3: scp + docker cp + grep 验证**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/IndoorViewEmbedded.vue" root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/IndoorViewEmbedded.vue
ssh root@100.73.245.109 'docker cp /root/Netflex_claude/Netflex/frontend/src/views/location-map/IndoorViewEmbedded.vue netflex-app:/app/frontend/src/views/location-map/IndoorViewEmbedded.vue'
ssh root@100.73.245.109 'wc -l /root/Netflex_claude/Netflex/frontend/src/views/location-map/IndoorViewEmbedded.vue && grep -nE "IndoorMapRenderer|props.embedded|emit\(.exit.\)|position: relative" /root/Netflex_claude/Netflex/frontend/src/views/location-map/IndoorViewEmbedded.vue'
```

Expected: 行数从 2291 → ~1500, IndoorMapRenderer + embedded + exit emit + position:relative 全部命中.

---

## Task 4: indoorTrajectoryOverlay.js + HistoryTrajectory indoor 段渲染

**Files:**
- Create: `frontend/src/views/location-map/history/indoorTrajectoryOverlay.js` (~120 行)
- Modify: `frontend/src/views/location-map/HistoryTrajectory.vue` (含 indoor 状态 + 接 IndoorMapRenderer)

- [ ] **Step 4.1: 新建 indoorTrajectoryOverlay.js**

文件: `D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/history/indoorTrajectoryOverlay.js`

```js
/**
 * indoorTrajectoryOverlay.js — HistoryTrajectory indoor 段轨迹 SVG overlay 工厂.
 *
 * 用法: 在 IndoorMapRenderer 的 #overlay slot 内画 SVG, 跟随 transform.
 *
 * 输入: trajectoriesByDevice (Map<id, {color, points}>) + currentTs + currentFloorId
 * 输出: SVG path strings (按 device 一条 path, indoor 段且 floor_id 匹配当前楼层)
 */

/**
 * 按当前 floor 过滤 indoor points, 按 device 分组生成 SVG path data.
 * @param {Map<deviceId, {color, points, _device}>} trajectoriesByDevice
 * @param {number} currentFloorId
 * @param {number} currentTs  - 当前回放时间 (ms)
 * @param {Object} floor      - { scale, image_width, image_height }
 * @returns {Array<{device_id, color, playedPath, futurePath, currentPos}>}
 */
export function computeIndoorOverlay(trajectoriesByDevice, currentFloorId, currentTs, floor) {
  if (!floor || !currentFloorId) return []
  const scale = floor.scale || 1
  const out = []
  for (const [deviceId, t] of trajectoriesByDevice) {
    if (!t.points || !t.points.length) continue
    // 按 indoor 段切片: 找出该 device 在 currentFloorId 上的所有连续 indoor points
    const segments = []
    let cur = null
    for (const p of t.points) {
      if (p.mode === 'indoor' && p.indoor && p.indoor.floor_id === currentFloorId) {
        if (!cur) cur = []
        cur.push(p)
      } else if (cur) {
        if (cur.length >= 2) segments.push(cur)
        cur = null
      }
    }
    if (cur && cur.length >= 2) segments.push(cur)

    if (!segments.length) continue

    // 合并所有 segments 为 played/future path (按 currentTs 切分)
    const playedPts = []
    const futurePts = []
    let currentPos = null
    for (const seg of segments) {
      for (let i = 0; i < seg.length; i++) {
        const p = seg[i]
        const pTs = new Date(p.ts).getTime()
        const px = p.indoor.x * scale
        const py = p.indoor.y * scale
        if (pTs <= currentTs) {
          playedPts.push([px, py])
          // 找到最后一个已播点作为当前位置
          if (!currentPos || pTs > currentPos.ts) {
            currentPos = { x: px, y: py, ts: pTs }
          }
        } else {
          futurePts.push([px, py])
        }
      }
    }

    out.push({
      device_id: deviceId,
      color: t.color,
      playedPath: _toSvgPath(playedPts),
      futurePath: _toSvgPath(futurePts),
      currentPos,
    })
  }
  return out
}

function _toSvgPath(pts) {
  if (!pts || pts.length < 2) return ''
  return pts.map((p, i) => `${i === 0 ? 'M' : 'L'} ${p[0]} ${p[1]}`).join(' ')
}
```

- [ ] **Step 4.2: scp + docker cp**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/history/indoorTrajectoryOverlay.js" root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/history/indoorTrajectoryOverlay.js
ssh root@100.73.245.109 'docker cp /root/Netflex_claude/Netflex/frontend/src/views/location-map/history/indoorTrajectoryOverlay.js netflex-app:/app/frontend/src/views/location-map/history/indoorTrajectoryOverlay.js'
```

- [ ] **Step 4.3: Edit HistoryTrajectory.vue — 加 currentMode ref + indoor 状态接入**

定位 HistoryTrajectory.vue 的 `// ===== UI 状态 =====` 块.

Edit, 在 `playing` ref 之前加:

old_string:
```js
const hasQueried = ref(false)
const playing = ref(false)
```

new_string:
```js
const hasQueried = ref(false)
// Sprint 2B: 跨界 outdoor/indoor 自动切换
const currentMode = ref('outdoor')   // 'outdoor' | 'indoor'
const currentIndoorFloor = ref(null) // Sprint 2B: 当前播放点在 indoor 时, 这是它所在的 floor 对象
const playing = ref(false)
```

- [ ] **Step 4.4: Edit HistoryTrajectory.vue — template 加 indoor 模式 + IndoorMapRenderer**

定位 template 中 `<div class="history__map-wrap">` 块.

old_string:
```html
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
```

new_string:
```html
      <div class="history__map-wrap">
        <transition name="mode-flip" mode="out-in">
          <template v-if="currentMode === 'outdoor'">
            <LocationMapBase
              ref="baseRef"
              :project-id="projectId"
              :read-only="false"
              @map:ready="onMapReady"
              key="outdoor"
            />
          </template>
          <template v-else>
            <IndoorMapRenderer
              :floor="currentIndoorFloor"
              :devices="indoorDevicesAtCurrentFloor"
              :persons="[]"
              :highlighted-device-id="statsActiveId"
              :view-mode="'3D'"
              :show-clusters="false"
              :show-spider="false"
              :show-labels="false"
              :show-cross-floor-badges="false"
              key="indoor"
            >
              <template #overlay="{ viewport, floor }">
                <svg class="indoor-traj-svg" preserveAspectRatio="none"
                     :viewBox="`0 0 ${floor.image_width||1} ${floor.image_height||1}`">
                  <g v-for="o in indoorOverlayData" :key="o.device_id">
                    <path v-if="o.playedPath" :d="o.playedPath" :stroke="o.color" stroke-width="3" fill="none" />
                    <path v-if="o.futurePath" :d="o.futurePath" :stroke="o.color" stroke-width="2" fill="none" stroke-dasharray="6 4" opacity="0.4" />
                    <circle v-if="o.currentPos" :cx="o.currentPos.x" :cy="o.currentPos.y" r="8"
                            :fill="o.color" stroke="#fff" stroke-width="2" />
                  </g>
                </svg>
              </template>
            </IndoorMapRenderer>
          </template>
        </transition>

        <div v-if="!hasQueried" class="history__placeholder">
          <p>选择目标 + 时间范围, 点击"查询"按钮开始</p>
        </div>
      </div>
```

- [ ] **Step 4.5: Edit HistoryTrajectory.vue — import IndoorMapRenderer + indoorTrajectoryOverlay**

定位 import 块.

old_string:
```js
import LocationMapBase from './components/LocationMapBase.vue'
import DeviceListPanel from './components/DeviceListPanel.vue'
import TrajectoryQueryBar from './components/TrajectoryQueryBar.vue'
import TrajectoryStatsCard from './components/TrajectoryStatsCard.vue'
import TrajectoryPlayer from './components/TrajectoryPlayer.vue'

import { createTrajectoryRenderer } from './history/trajectoryRenderer'
import { simplifyTrajectory } from './history/douglasPeucker'
import { detectStops, computeFullStats } from './history/trajectoryStats'
```

new_string:
```js
import LocationMapBase from './components/LocationMapBase.vue'
import DeviceListPanel from './components/DeviceListPanel.vue'
import TrajectoryQueryBar from './components/TrajectoryQueryBar.vue'
import TrajectoryStatsCard from './components/TrajectoryStatsCard.vue'
import TrajectoryPlayer from './components/TrajectoryPlayer.vue'
import IndoorMapRenderer from './components/IndoorMapRenderer.vue'  // Sprint 2B

import { createTrajectoryRenderer } from './history/trajectoryRenderer'
import { simplifyTrajectory } from './history/douglasPeucker'
import { detectStops, computeFullStats } from './history/trajectoryStats'
import { computeIndoorOverlay } from './history/indoorTrajectoryOverlay'  // Sprint 2B
```

- [ ] **Step 4.6: Edit HistoryTrajectory.vue — 加 indoor 段 computed (indoorOverlayData / indoorDevicesAtCurrentFloor)**

定位 `// ===== Derived =====` 块, 在 `indoorSegments` computed 之后加:

old_string:
```js
const indoorSegments = computed(() => {
```

new_string:
```js
// Sprint 2B: 当前播放点所在的 indoor floor data + 设备过滤
const indoorOverlayData = computed(() => {
  if (currentMode.value !== 'indoor' || !currentIndoorFloor.value) return []
  return computeIndoorOverlay(trajectoriesMap.value, currentIndoorFloor.value.id, currentTs.value, currentIndoorFloor.value)
})

const indoorDevicesAtCurrentFloor = computed(() => {
  // 只显示当前 floor 上的 mock 设备 (与当前 currentTs 对应的位置)
  if (currentMode.value !== 'indoor' || !currentIndoorFloor.value) return []
  const out = []
  for (const [deviceId, t] of trajectoriesMap.value) {
    let lastIndoor = null
    for (const p of t.points) {
      if (new Date(p.ts).getTime() > currentTs.value) break
      if (p.mode === 'indoor' && p.indoor && p.indoor.floor_id === currentIndoorFloor.value.id) {
        lastIndoor = p
      }
    }
    if (lastIndoor) {
      const device = t._device || { id: deviceId, name: `设备 ${deviceId}` }
      out.push({
        ...device,
        id: deviceId,
        indoor_pos_x: lastIndoor.indoor.x,
        indoor_pos_y: lastIndoor.indoor.y,
        _status: 'online',
      })
    }
  }
  return out
})

const indoorSegments = computed(() => {
```

- [ ] **Step 4.7: Edit HistoryTrajectory.vue — currentTs watcher 加 indoor mode 切换逻辑**

定位 `watch(currentTs, (ts) => {` 块.

old_string:
```js
watch(currentTs, (ts) => {
  trajectoryRenderer?.setPlaybackProgress(ts)
  _checkIndoorToast(ts)
})
```

new_string:
```js
watch(currentTs, async (ts) => {
  trajectoryRenderer?.setPlaybackProgress(ts)
  await _updateCurrentMode(ts)
})

// Sprint 2B: 根据当前播放点 mode 自动 outdoor ↔ indoor 切换
async function _updateCurrentMode(ts) {
  // 找 statsActiveId 目标 (或第一个 trajectory) 当前点的 mode
  const activeTraj = trajectoriesMap.value.get(statsActiveId.value) || trajectoriesMap.value.values().next().value
  if (!activeTraj?.points || !activeTraj.points.length) return

  let prev = null
  for (const p of activeTraj.points) {
    if (new Date(p.ts).getTime() <= ts) prev = p
    else break
  }
  if (!prev) {
    currentMode.value = 'outdoor'
    return
  }
  if (prev.mode === 'indoor' && prev.indoor) {
    // 找该 area 的 floor 数据
    const floor = await _findFloorById(prev.indoor.floor_id)
    if (floor) {
      currentIndoorFloor.value = floor
      currentMode.value = 'indoor'
    } else {
      currentMode.value = 'outdoor'
    }
  } else {
    currentMode.value = 'outdoor'
  }
}

const _floorCache = new globalThis.Map()
async function _findFloorById(floorId) {
  if (!floorId) return null
  if (_floorCache.has(floorId)) return _floorCache.get(floorId)
  // 从已加载的 areas 拿 (Sprint 0/1 loadAreas 已挂 floors 数组)
  for (const a of areas.value) {
    if (!a.floors) continue
    const f = a.floors.find(x => x.id === floorId)
    if (f) { _floorCache.set(floorId, f); return f }
  }
  return null
}
```

并删 `_checkIndoorToast` 函数 (Sprint 2B 不再 toast, indoor 真渲染):

old_string:
```js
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
```

new_string:
```js
// Sprint 2B: indoor 真渲染, 去掉 toast
```

- [ ] **Step 4.8: Edit HistoryTrajectory.vue — `<style>` 加 mode-flip transition + indoor-traj-svg**

定位 `<style scoped>` 块, 在结尾 `</style>` 之前加:

old_string:
```css
.toast-fade-enter-active, .toast-fade-leave-active { transition: opacity 0.2s; }
.toast-fade-enter-from, .toast-fade-leave-to { opacity: 0; }
</style>
```

new_string:
```css
.toast-fade-enter-active, .toast-fade-leave-active { transition: opacity 0.2s; }
.toast-fade-enter-from, .toast-fade-leave-to { opacity: 0; }

/* Sprint 2B: outdoor ↔ indoor 整页 flip 300ms fade */
.mode-flip-enter-active, .mode-flip-leave-active {
  transition: opacity 0.3s ease;
  position: absolute; inset: 0;
}
.mode-flip-enter-from, .mode-flip-leave-to { opacity: 0; }

/* Sprint 2B: indoor 轨迹 SVG overlay */
.indoor-traj-svg {
  position: absolute; left: 0; top: 0;
  width: 100%; height: 100%;
  pointer-events: none;
  overflow: visible;
}
</style>
```

- [ ] **Step 4.9: scp + docker cp + grep 验证**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryTrajectory.vue" root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/HistoryTrajectory.vue
ssh root@100.73.245.109 'docker cp /root/Netflex_claude/Netflex/frontend/src/views/location-map/HistoryTrajectory.vue netflex-app:/app/frontend/src/views/location-map/HistoryTrajectory.vue'
ssh root@100.73.245.109 'grep -nE "IndoorMapRenderer|currentMode|currentIndoorFloor|computeIndoorOverlay|mode-flip|indoor-traj-svg" /root/Netflex_claude/Netflex/frontend/src/views/location-map/HistoryTrajectory.vue | head -15'
```

Expected: 全部命中.

---

## Task 5: HistoryTrajectory 跨界 flip (outdoor↔indoor) 完善

T4 已加了 `<transition name="mode-flip">` + currentMode 切换逻辑. Task 5 验证 + 修边缘情况.

- [ ] **Step 5.1: 边缘情况修复 — viewport fit 在 mode 切换时**

定位 `_fitOutdoorBounds()` 函数 (Sprint 2A 写的). 加 mode 守护:

old_string:
```js
function _fitOutdoorBounds() {
  if (!map.value) return
```

new_string:
```js
function _fitOutdoorBounds() {
  if (!map.value || currentMode.value !== 'outdoor') return
```

- [ ] **Step 5.2: 边缘情况修复 — mode 切换时 baseRef 不存在/IndoorMapRenderer 还没 mount**

确认 `watch(currentTs)` 的 `_updateCurrentMode` 不会跑在 player 启动前. `if (!hasQueried.value) return` 守护加在 `_updateCurrentMode` 顶部:

old_string:
```js
async function _updateCurrentMode(ts) {
  // 找 statsActiveId 目标 (或第一个 trajectory) 当前点的 mode
  const activeTraj = trajectoriesMap.value.get(statsActiveId.value) || trajectoriesMap.value.values().next().value
  if (!activeTraj?.points || !activeTraj.points.length) return
```

new_string:
```js
async function _updateCurrentMode(ts) {
  if (!hasQueried.value) return
  // 找 statsActiveId 目标 (或第一个 trajectory) 当前点的 mode
  const activeTraj = trajectoriesMap.value.get(statsActiveId.value) || trajectoriesMap.value.values().next().value
  if (!activeTraj?.points || !activeTraj.points.length) return
```

- [ ] **Step 5.3: scp + docker cp**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryTrajectory.vue" root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/HistoryTrajectory.vue
ssh root@100.73.245.109 'docker cp /root/Netflex_claude/Netflex/frontend/src/views/location-map/HistoryTrajectory.vue netflex-app:/app/frontend/src/views/location-map/HistoryTrajectory.vue'
```

---

## Task 6: 末点幽灵延续 (1-2s 渐隐)

**Files:**
- Modify: `frontend/src/views/location-map/HistoryTrajectory.vue`

**Goal:** outdoor → indoor 切换时, outdoor 末点保留半透明圆点 1-2s 渐隐 (反之亦然).

- [ ] **Step 6.1: Edit HistoryTrajectory.vue — 加 ghostPoints 状态 + watch currentMode**

定位 script setup 内. 在 `_updateCurrentMode` 函数之后加:

```js
// Sprint 2B: 跨界幽灵延续 — currentMode 切换时, 在末点位置画半透明渐隐圆点 1.5s
const ghostPoints = ref([])  // Array<{ id, mode, pos, color, ts }>
let _ghostCleanupTimer = null

watch(currentMode, (newMode, oldMode) => {
  if (!oldMode || newMode === oldMode) return
  // 找 oldMode 的最后一个有效点 (来源 statsActiveId 或第一个 trajectory)
  const traj = trajectoriesMap.value.get(statsActiveId.value) || trajectoriesMap.value.values().next().value
  if (!traj?.points) return
  let lastInOldMode = null
  for (const p of traj.points) {
    if (new Date(p.ts).getTime() > currentTs.value) break
    if (p.mode === oldMode) lastInOldMode = p
  }
  if (!lastInOldMode) return
  // 画 ghost
  const id = `${oldMode}-${Date.now()}`
  ghostPoints.value.push({
    id,
    mode: oldMode,
    pos: oldMode === 'outdoor'
      ? { lng: lastInOldMode.outdoor.lng, lat: lastInOldMode.outdoor.lat }
      : { x: lastInOldMode.indoor.x, y: lastInOldMode.indoor.y, floor_id: lastInOldMode.indoor.floor_id },
    color: traj.color,
    ts: Date.now(),
  })
  // 1.5s 后清掉
  if (_ghostCleanupTimer) clearTimeout(_ghostCleanupTimer)
  _ghostCleanupTimer = setTimeout(() => {
    ghostPoints.value = ghostPoints.value.filter(g => Date.now() - g.ts < 1500)
  }, 1500)
})
```

- [ ] **Step 6.2: Edit HistoryTrajectory.vue — template 加 ghost 渲染 (outdoor + indoor 两个分支)**

定位 `<div class="history__map-wrap">` 内.

在 `<LocationMapBase>` 之后加 outdoor ghost div:
```html
        <!-- Sprint 2B: outdoor 末点幽灵 (mode 从 outdoor → indoor 时显示, 1.5s 渐隐) -->
        <div
          v-if="currentMode === 'outdoor'"
          v-for="g in ghostPoints.filter(x => x.mode === 'outdoor')"
          :key="g.id"
          class="ghost-point ghost-point--outdoor"
          :style="ghostOutdoorStyle(g)"
        ></div>
```

并加 ghost 计算 + CSS. 在 script setup 加 helper:

```js
// Sprint 2B: ghost outdoor 渲染 helper (lng/lat → 屏幕像素)
function ghostOutdoorStyle(g) {
  if (!map.value) return { display: 'none' }
  try {
    const px = map.value.lngLatToContainer(new window.AMap.LngLat(g.pos.lng, g.pos.lat))
    return {
      left: `${px.x}px`,
      top: `${px.y}px`,
      background: g.color,
      animationDuration: '1.5s',
    }
  } catch (_) {
    return { display: 'none' }
  }
}
```

style:
```css
.ghost-point {
  position: absolute;
  width: 16px; height: 16px;
  border-radius: 50%;
  transform: translate(-50%, -50%);
  pointer-events: none;
  animation: ghost-fade 1.5s ease-out forwards;
  box-shadow: 0 0 12px currentColor;
  z-index: 50;
}
@keyframes ghost-fade {
  0%   { opacity: 0.8; transform: translate(-50%, -50%) scale(1); }
  100% { opacity: 0; transform: translate(-50%, -50%) scale(1.6); }
}
```

(indoor ghost 在 IndoorMapRenderer overlay slot 内通过 SVG 画 — 跟轨迹同一 SVG. 可在 `indoorOverlayData` 后追加 ghost circle, 用 ghostPoints filter mode==='indoor' && floor_id==currentIndoorFloor.id.)

- [ ] **Step 6.3: scp + docker cp + 验证**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryTrajectory.vue" root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/HistoryTrajectory.vue
ssh root@100.73.245.109 'docker cp /root/Netflex_claude/Netflex/frontend/src/views/location-map/HistoryTrajectory.vue netflex-app:/app/frontend/src/views/location-map/HistoryTrajectory.vue'
ssh root@100.73.245.109 'grep -n "ghostPoints\|ghost-point\|ghost-fade\|ghostOutdoorStyle" /root/Netflex_claude/Netflex/frontend/src/views/location-map/HistoryTrajectory.vue | head -10'
```

Expected: 全部命中.

---

## Task 7: 跨楼层垂直箭头

**Files:**
- Modify: `frontend/src/views/location-map/HistoryTrajectory.vue`

**Goal:** indoor 段切楼层 (例: B1F→1F 或 F3→F4) 时, 短暂显示垂直箭头标方向 (↑ 红 / ↓ 蓝), 1.5s 渐隐.

- [ ] **Step 7.1: Edit HistoryTrajectory.vue — 加 floorSwitchArrow state + watch currentIndoorFloor**

定位 script setup, 在 ghost watch 之后加:

```js
// Sprint 2B: 跨楼层垂直箭头 (currentIndoorFloor 切换且新旧都是 indoor 时)
const floorSwitchArrow = ref(null)  // { direction: 'up'|'down', ts } | null
let _arrowCleanupTimer = null

watch(currentIndoorFloor, (newFloor, oldFloor) => {
  if (!oldFloor || !newFloor) return
  if (newFloor.id === oldFloor.id) return
  const newNum = newFloor.floor_num ?? 0
  const oldNum = oldFloor.floor_num ?? 0
  if (newNum === oldNum) return
  floorSwitchArrow.value = {
    direction: newNum > oldNum ? 'up' : 'down',
    ts: Date.now(),
  }
  if (_arrowCleanupTimer) clearTimeout(_arrowCleanupTimer)
  _arrowCleanupTimer = setTimeout(() => { floorSwitchArrow.value = null }, 1500)
})
```

- [ ] **Step 7.2: Edit HistoryTrajectory.vue — template 加箭头浮层 (仅 indoor mode 显示)**

在 indoor template 块 (IndoorMapRenderer) 内的同级 (sibling), 加:

```html
            <transition name="arrow-fade">
              <div v-if="floorSwitchArrow" class="floor-switch-arrow" :class="`arrow-${floorSwitchArrow.direction}`">
                <span v-if="floorSwitchArrow.direction === 'up'">↑</span>
                <span v-else>↓</span>
              </div>
            </transition>
```

(放在 IndoorMapRenderer 紧贴外侧, 通过 absolute positioning 覆盖.)

- [ ] **Step 7.3: Edit HistoryTrajectory.vue — style 加箭头样式**

```css
/* Sprint 2B: 跨楼层垂直箭头 */
.floor-switch-arrow {
  position: absolute;
  top: 50%; right: 80px;
  transform: translateY(-50%);
  font-size: 48px; font-weight: 700;
  z-index: 100;
  pointer-events: none;
}
.floor-switch-arrow.arrow-up   { color: #ef4444; }
.floor-switch-arrow.arrow-down { color: #3b82f6; }
.arrow-fade-enter-active, .arrow-fade-leave-active { transition: opacity 0.4s, transform 0.4s; }
.arrow-fade-enter-from { opacity: 0; transform: translateY(-50%) scale(0.5); }
.arrow-fade-leave-to   { opacity: 0; transform: translateY(-50%) scale(1.5); }
```

- [ ] **Step 7.4: scp + docker cp + 验证**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryTrajectory.vue" root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/HistoryTrajectory.vue
ssh root@100.73.245.109 'docker cp /root/Netflex_claude/Netflex/frontend/src/views/location-map/HistoryTrajectory.vue netflex-app:/app/frontend/src/views/location-map/HistoryTrajectory.vue'
ssh root@100.73.245.109 'grep -n "floorSwitchArrow\|floor-switch-arrow\|arrow-up\|arrow-down" /root/Netflex_claude/Netflex/frontend/src/views/location-map/HistoryTrajectory.vue | head -8'
```

---

## Task 8: 统计补齐 (floor_switches / area_dwell_top)

**Files:**
- Modify: `frontend/src/views/location-map/history/trajectoryStats.js` (扩展 `computeFullStats`)
- Modify: `frontend/src/views/location-map/components/TrajectoryStatsCard.vue` (加 2 行显示)
- Modify: `frontend/src/views/location-map/HistoryTrajectory.vue` (查询时调用补齐 stats)

- [ ] **Step 8.1: Edit trajectoryStats.js — 加 floorSwitches + areaDwellTop 函数**

定位 `computeFullStats` 函数前.

old_string:
```js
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

new_string:
```js
/**
 * Sprint 2B: 跨楼层切换次数.
 * 扫描相邻 indoor points, floor_id 不同 = +1.
 */
export function countFloorSwitches(points) {
  let n = 0
  for (let i = 1; i < points.length; i++) {
    const p1 = points[i - 1], p2 = points[i]
    if (p1.mode === 'indoor' && p2.mode === 'indoor' &&
        p1.indoor && p2.indoor && p1.indoor.floor_id !== p2.indoor.floor_id) {
      n++
    }
  }
  return n
}

/**
 * Sprint 2B: 区域停留时长 Top N.
 * 按 area_id 累加 indoor 段相邻点的时长差.
 */
export function computeAreaDwellTop(points, n = 5) {
  const dwell = {}
  for (let i = 1; i < points.length; i++) {
    const p1 = points[i - 1], p2 = points[i]
    if (p2.mode !== 'indoor' || !p2.indoor) continue
    const aid = p2.indoor.area_id
    if (!aid) continue
    const dt = (new Date(p2.ts) - new Date(p1.ts)) / 1000
    if (dt <= 0) continue
    if (!dwell[aid]) dwell[aid] = { area_id: aid, area_name: p2.indoor.area_name, duration_s: 0 }
    dwell[aid].duration_s += dt
  }
  return Object.values(dwell).sort((a, b) => b.duration_s - a.duration_s).slice(0, n)
}

/**
 * 一站式: 给 trajectory points 返回完整 stats + stops.
 * Sprint 2B: floor_switches / area_dwell_top 补齐.
 */
export function computeFullStats(points, queryStartTs, queryEndTs) {
  const totalDist = totalDistance(points)
  const speed = speedStats(points)
  const stops = detectStops(points)
  return {
    total_distance_m: totalDist,
    total_duration_s: Math.floor((queryEndTs - queryStartTs) / 1000),
    floor_switches: countFloorSwitches(points),
    area_dwell_top: computeAreaDwellTop(points),
    avg_speed_mps: speed.avg_mps,
    max_speed_mps: speed.max_mps,
    _stops: stops,
  }
}
```

- [ ] **Step 8.2: Edit TrajectoryStatsCard.vue — 加 floor_switches + area_dwell_top 显示**

定位 `<div class="row">` 块, 在最后一个 row (停留点) 之后加:

old_string:
```html
      <div class="row">
        <div class="row__label">停留点</div>
        <div class="row__value">{{ active.stops?.length || 0 }} 处</div>
      </div>

      <details v-if="active.stops?.length" class="stops">
```

new_string:
```html
      <div class="row">
        <div class="row__label">停留点</div>
        <div class="row__value">{{ active.stops?.length || 0 }} 处</div>
      </div>

      <!-- Sprint 2B: 跨楼层 + 区域停留 -->
      <div class="row">
        <div class="row__label">跨楼层</div>
        <div class="row__value">{{ active.stats?.floor_switches || 0 }} 次</div>
      </div>
      <div v-if="active.stats?.area_dwell_top?.length" class="row">
        <div class="row__label">区域停留</div>
        <div class="row__value">
          <div v-for="a in active.stats.area_dwell_top.slice(0, 3)" :key="a.area_id" class="dwell-row">
            <span>{{ a.area_name }}</span>
            <small>{{ fmtDuration(a.duration_s) }}</small>
          </div>
        </div>
      </div>

      <details v-if="active.stops?.length" class="stops">
```

并删 `tsc-note` (Sprint 2A 留的 "楼层切换 / 区域停留 Top 留 Sprint 2B 补" 提示):

old_string:
```html
      <small v-if="mode === 'outdoor'" class="tsc-note">
        Sprint 2A: 楼层切换 / 区域停留 Top 留 Sprint 2B 补
      </small>
    </div>
```

new_string:
```html
    </div>
```

加 style:
```css
.dwell-row {
  display: flex; justify-content: space-between;
  padding: 2px 0;
  font-size: 12px;
}
.dwell-row small { color: #9ca3af; }
```

- [ ] **Step 8.3: Edit HistoryTrajectory.vue — onQuery 用 computeFullStats 补齐 stats**

定位 `onQuery()` 函数内的 trajectory 构造逻辑.

old_string:
```js
      const trajectory = {
        device_id: id,
        color: COLOR_POOL[idx % COLOR_POOL.length],
        points,
        stats: r.stats,
        stops: r.stops || detectStops(points),
        _device: device,
      }
```

new_string:
```js
      // Sprint 2B: 用 computeFullStats 补齐 floor_switches / area_dwell_top (mock stats 不够)
      const fullStats = computeFullStats(points, windowStartTs.value, windowEndTs.value)
      const trajectory = {
        device_id: id,
        color: COLOR_POOL[idx % COLOR_POOL.length],
        points,
        stats: { ...r.stats, ...fullStats },  // mock 字段优先, computeFullStats 补缺
        stops: r.stops || detectStops(points),
        _device: device,
      }
```

- [ ] **Step 8.4: scp + docker cp 3 files**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/history/trajectoryStats.js" root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/history/trajectoryStats.js
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/TrajectoryStatsCard.vue" root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/components/TrajectoryStatsCard.vue
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryTrajectory.vue" root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/HistoryTrajectory.vue
ssh root@100.73.245.109 'docker cp /root/Netflex_claude/Netflex/frontend/src/views/location-map/history/trajectoryStats.js netflex-app:/app/frontend/src/views/location-map/history/trajectoryStats.js && docker cp /root/Netflex_claude/Netflex/frontend/src/views/location-map/components/TrajectoryStatsCard.vue netflex-app:/app/frontend/src/views/location-map/components/TrajectoryStatsCard.vue && docker cp /root/Netflex_claude/Netflex/frontend/src/views/location-map/HistoryTrajectory.vue netflex-app:/app/frontend/src/views/location-map/HistoryTrajectory.vue'
```

---

## Task 9: 删旧 Trajectory.vue + 收尾

**Files:**
- Delete: `frontend/src/views/Trajectory.vue` (Sprint 0 deprecated)
- Modify: `frontend/src/views/location-map/components/TrajectoryPlayer.vue` (indoorSegments prop 现 unused, 加注释推荐外部传空)

- [ ] **Step 9.1: 删除 Trajectory.vue**

```bash
ssh root@100.73.245.109 'rm /root/Netflex_claude/Netflex/frontend/src/views/Trajectory.vue && docker exec netflex-app rm -f /app/frontend/src/views/Trajectory.vue'
rm "D:/ETC_project/Netflex_claude_ni/frontend/src/views/Trajectory.vue"
```

确认无引用残留:
```bash
ssh root@100.73.245.109 'grep -rn "views/Trajectory.vue\|from.*\"./Trajectory\"\|import.*Trajectory.vue" /root/Netflex_claude/Netflex/frontend/src/ 2>&1 | head -5'
```

Expected: 0 行 (除 router/index.js 的 redirect 已不引用文件本身).

- [ ] **Step 9.2: Edit TrajectoryPlayer.vue — indoorSegments prop 加 deprecated 注释**

(可选, 不必动. indoorSegments 在 Sprint 2B HistoryTrajectory 不再传, 但 prop 接口保留以防 Sprint 2A 旧 history 测试需要复现. default `[]` 已经够.)

跳过 Step 9.2 (不改).

- [ ] **Step 9.3: Edit HistoryTrajectory.vue — 删 player 的 indoor-segments prop 传参**

定位 `<TrajectoryPlayer>` 块.

old_string:
```html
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
```

new_string:
```html
    <TrajectoryPlayer
      v-if="hasQueried"
      :start-ts="windowStartTs"
      :end-ts="windowEndTs"
      v-model:current-ts="currentTs"
      v-model:playing="playing"
      v-model:speed="speed"
      :indoor-segments="[]"
      @frame:prev="onFramePrev"
      @frame:next="onFrameNext"
    />
```

(Sprint 2B: indoor 真渲染, 不再灰条标. 传空数组关掉.)

- [ ] **Step 9.4: scp HistoryTrajectory.vue**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryTrajectory.vue" root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/HistoryTrajectory.vue
ssh root@100.73.245.109 'docker cp /root/Netflex_claude/Netflex/frontend/src/views/location-map/HistoryTrajectory.vue netflex-app:/app/frontend/src/views/location-map/HistoryTrajectory.vue'
```

---

## Task 10: Build + Deploy + 用户视觉验证

**Files:** none (build artifact)

- [ ] **Step 10.1: vite build**

```bash
ssh root@100.73.245.109 'cd /root/Netflex_claude/Netflex && docker run --rm -v $(pwd)/frontend:/work -w /work node:20-slim sh -c "npx vite build 2>&1" 2>&1 | grep -E "IndoorView|IndoorMapRenderer|HistoryTrajectory|built in|error" | head -10'
```

Expected: chunk `IndoorMapRenderer-*.js` (新), `IndoorView-*.js` (改小后约 12KB), `HistoryTrajectory-*.js` (改大约 25-30KB), 无 error.

- [ ] **Step 10.2: 拷 dist + curl md5**

```bash
ssh root@100.73.245.109 'cd /root/Netflex_claude/Netflex && docker cp frontend/dist/. netflex-app:/app/frontend/dist/ && docker exec netflex-app md5sum /app/frontend/dist/index.html && curl -s http://localhost:5003/ -o /tmp/idx.html && md5sum /tmp/idx.html'
```

Expected: 两 md5 一致.

- [ ] **Step 10.3: 用户视觉验证**

告知用户:
- 访问 `http://100.73.245.109:5003/location-map/history`
- Sprint 2B 验证清单:
  - [ ] 选 Mock 101 (outdoor-loop) + Mock 102 (out-in-out) + Mock 103 (indoor-cross-floor) + 近 24h + 查询
  - [ ] outdoor 段: 3 条色 (蓝/紫/橙) 轨迹线 + 停留点 + 当前 marker 跟 Sprint 2A 一致
  - [ ] 播放: 进 Mock 102 的 indoor 段时, 主视图 300ms fade 切到 indoor 楼层平面图 + 看到 SVG 轨迹 (蓝色 path 已播实线 / 灰虚线 未播)
  - [ ] outdoor → indoor 切换时, 主视图 outdoor 末点位置画 1.5s 渐隐圆点 (与 mock 102 的离开点一致)
  - [ ] Mock 103 indoor-cross-floor: 播放跨 1F → 2F → 3F 时, 右侧出现垂直箭头 (↑ 红色, 1.5s 渐隐)
  - [ ] indoor → outdoor 切换时反向同样幽灵延续
  - [ ] 统计面板: Mock 103 显示 "跨楼层 2 次" + 区域停留 "测试区域 XX:XX"
  - [ ] 访问 `http://100.73.245.109:5003/indoor-screen?project_id=1`: 大屏 IndoorView 仍正常 (跟改造前视觉一致, 因为 IndoorMapRenderer 是抽出来 props-driven, IndoorView 外壳不变)
  - [ ] 访问 `http://100.73.245.109:5003/location-map/realtime`: Sprint 1.5 IndoorViewEmbedded 双击区域进 indoor, 仍正常 (验证抽件三处接入都没破坏)

请用户截图反馈 4-7 张:
1. Mock 102 播放到 indoor 段切换瞬间 (含 outdoor 末点幽灵)
2. indoor 模式下 SVG 轨迹 (含已播实线 / 未播虚线 / 当前圆点)
3. Mock 103 跨楼层箭头 (↑ 红)
4. 统计面板含跨楼层 / 区域停留
5. 大屏 IndoorView 仍正常 (抽件没破坏)
6. RealtimePositioning indoor (Sprint 1.5 同样验证)
7. (可选) outdoor → indoor → outdoor 完整切换序列

如有问题截图 + DevTools console 反馈.

- [ ] **Step 10.4: 等用户确认后 git add + commit**

(memory feedback_no_auto_commit)

```bash
ssh root@100.73.245.109 'cd /root/Netflex_claude/Netflex && git status --short'
```

Expected 文件:
- frontend/src/views/IndoorView.vue (modified, 重大 -700 行)
- frontend/src/views/location-map/IndoorViewEmbedded.vue (modified, 重大 -700 行)
- frontend/src/views/location-map/HistoryTrajectory.vue (modified, +200 行)
- frontend/src/views/location-map/components/IndoorMapRenderer.vue (new, 900 行)
- frontend/src/views/location-map/components/TrajectoryStatsCard.vue (modified, +30 行)
- frontend/src/views/location-map/history/trajectoryStats.js (modified, +30 行)
- frontend/src/views/location-map/history/indoorTrajectoryOverlay.js (new, 120 行)
- frontend/src/views/Trajectory.vue (deleted)

```bash
ssh root@100.73.245.109 'cd /root/Netflex_claude/Netflex && git add frontend/src/views/IndoorView.vue frontend/src/views/location-map/IndoorViewEmbedded.vue frontend/src/views/location-map/HistoryTrajectory.vue frontend/src/views/location-map/components/IndoorMapRenderer.vue frontend/src/views/location-map/components/TrajectoryStatsCard.vue frontend/src/views/location-map/history/trajectoryStats.js frontend/src/views/location-map/history/indoorTrajectoryOverlay.js SERVER_CHANGELOG\(3\).md && git rm frontend/src/views/Trajectory.vue && git commit -m "$(cat <<'"'"'EOF'"'"'
feat(location-map): 阶段 1 Sprint 2B — IndoorMapRenderer 抽件 + indoor 接入 + 跨界过渡

抽 IndoorMapRenderer.vue (~900 行) 从大屏 IndoorView 中央渲染. 三处接入:
- 大屏 IndoorView.vue: 移除中央 -700 行, 用 <IndoorMapRenderer> 接入. 外壳 (area tree / device panel / search / 退出) 保留
- Sprint 1.5 IndoorViewEmbedded.vue: 同款改造, 保 Sprint 1.5 适配 (embedded / exit / position:relative)
- Sprint 2 HistoryTrajectory.vue: indoor 段渲染走 IndoorMapRenderer + overlay slot 画 SVG 轨迹

HistoryTrajectory 新增:
- currentMode ref + watch currentTs 自动 outdoor ↔ indoor 切换
- 跨界 300ms fade transition + outdoor/indoor 末点 1.5s 幽灵延续
- 跨楼层垂直箭头 (↑红 ↓蓝, 1.5s 渐隐)
- 统计补齐 floor_switches + area_dwell_top

新文件:
- IndoorMapRenderer.vue (~900 行, props-driven, slot overlay 支持自定义叠加)
- history/indoorTrajectoryOverlay.js (~120 行, computeIndoorOverlay 计算 SVG path)
- trajectoryStats.js 加 countFloorSwitches + computeAreaDwellTop

删:
- frontend/src/views/Trajectory.vue (Sprint 0 deprecated, /trajectory redirect 已稳定无引用)
- HistoryTrajectory 内 _checkIndoorToast (indoor 真渲染了, 不需 toast)
- HistoryTrajectory 给 player 的 indoor-segments 传空 (Sprint 2A 灰条不再需要)
- TrajectoryStatsCard 的 "Sprint 2B 补" 提示

阶段 1 业务呈现收尾. 阶段 2 后端定位引擎 brainstorming 待开启.

spec: docs/plans/2026-05-26-location-map-stage1-sprint2-design.md (§3 Sprint 2B 详细)
plan: docs/plans/2026-05-27-location-map-stage1-sprint2b-indoor-extract-plan.md (11 task)
changelog: SERVER_CHANGELOG(3).md @ 2026-05-27 Sprint 2B

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)" && git log --oneline -6'
```

---

## Task 11: make deploy 烘 image (Sprint 2A + 2B 一起持久化)

- [ ] **Step 11.1: make deploy**

```bash
ssh root@100.73.245.109 'cd /root/Netflex_claude/Netflex && make deploy 2>&1 | tail -30'
```

Expected: image 重建 + container recreate + smoke pass.

- [ ] **Step 11.2: 验证 image 跟代码一致**

```bash
ssh root@100.73.245.109 'docker exec netflex-app md5sum /app/frontend/dist/index.html && curl -s http://localhost:5003/ -o /tmp/idx.html && md5sum /tmp/idx.html && docker exec netflex-app ls /app/frontend/dist/assets/ | grep -iE "IndoorMap|IndoorView|HistoryTrajectory" | head -5'
```

Expected: md5 一致, chunk 文件齐.

---

## Self-Review

### 1. Spec coverage

| Spec §3 子节 | Sprint 2B Task | 覆盖? |
|---|---|---|
| §3.1 IndoorMapRenderer 抽件 (props/emits/slot 契约) | T1 | ✓ |
| §3.2 三处接入改造 (大屏 / Sprint 1 / Sprint 2) | T2/T3/T4 | ✓ |
| §3.3 跨界 outdoor↔indoor flip 300ms fade + 幽灵延续 | T5+T6 | ✓ |
| §3.4 跨楼层垂直箭头 | T7 | ✓ |
| §3.5 统计补齐 (floor_switches / area_dwell_top) | T8 | ✓ |
| §3.6 删旧 Trajectory.vue | T9 | ✓ |
| 验证 (大屏/Sprint 1/Sprint 2 三处指纹) | T10 Step 10.3 | ✓ |

### 2. Placeholder scan

- T1 Step 1.5 "临时挂载到 RealtimePositioning 验证抽件可独立工作 (调试)" — 标记为可选, 实际由 T2 实施时验证, 非 placeholder
- T9 Step 9.2 "(可选, 不必动. ...)" — 显式跳过, 非 placeholder
- 无其他 TBD/TODO

### 3. Type consistency

- IndoorMapRenderer props: `floor / devices / persons / highlightedDeviceId / highlightedPersonId / crossFloorMap / viewMode / initialZoom / showClusters / showSpider / showLabels / showCrossFloorBadges / theme` — T2/T3/T4 三处接入全部按此 prop 名传, 一致 ✓
- emits: `device:click / person:click / marker:hover / viewport:change / cluster:expand / cluster:collapse / cross-floor:open` — T2 接入用全部 7 个 emit handler ✓
- HistoryTrajectory 新 ref: `currentMode / currentIndoorFloor / ghostPoints / floorSwitchArrow` — T4-T7 一致引用 ✓
- trajectoryStats 新 export: `countFloorSwitches / computeAreaDwellTop` — T8 内部跟 computeFullStats 引用一致 ✓

### 4. Ambiguity check

- IndoorMapRenderer pan/zoom/rotate: Sprint 2B 简化只实现 wheel zoom + mouse drag pan, 不实现 rotate (IndoorView 的 rotate 复杂, 推后到 Sprint 3). T1 Step 1.2 已显式注释.
- T4 indoor SVG overlay 跟随 transform: 通过 IndoorMapRenderer 的 `<slot name="overlay" :viewport>` scoped slot 传 viewport 给 caller. 但 SVG 内 g 元素本身在 floor-board (preserve-3d) 内, 跟 transform 自动同步. caller 不需要手动算 transform. T4 Step 4.4 已写正确.
- T6 indoor ghost 渲染: 留在 IndoorMapRenderer overlay slot 内的 SVG g 上画 (跟轨迹同一 SVG). 已在 Step 6.2 末尾 "(indoor ghost 在 IndoorMapRenderer overlay slot 内通过 SVG 画...)" 注释. 实际实施时在 indoorOverlayData computed 后追加 ghost circle. 不算 placeholder, 是细化说明.
- T7 跨楼层箭头位置: 当前 `right: 80px` 是绝对 px, indoor mode 切换时父容器有 transform fade. 可能视觉效果略乱. 验证时观察, Sprint 2B 不阻塞.

---

## Execution Handoff

**Plan complete and saved to `docs/superpowers/plans/2026-05-27-location-map-stage1-sprint2b-indoor-extract-plan.md`.**

**Sprint 2B 范围**: 11 tasks, 前端新增 2 文件 + 修改 5 文件 + 删 1 文件 + build/deploy + make deploy. 总估时 17-25h (2.5-4 天).

**最大风险**: T1 IndoorMapRenderer 抽件 (~900 行). IndoorView 2288 行的中央渲染逻辑要精确分离, props 化 + emits 化. 三处 consumer 共用接口, 一旦 API 变化要同步三处.

**阶段 1 收尾**: Sprint 2B 完成后定位地图阶段 1 (业务呈现) 整体落地. 阶段 2 (后端定位引擎 brainstorming) 待启动.

**Two execution options**:

**1. Subagent-Driven (recommended)** — 每个 Task 派独立 subagent (fresh context). T2/T3 互相平行 (都依赖 T1), T4-T8 依赖 T4 后顺序. T1 是最大 task 单独严格审核 (spec + code 双 review).

**2. Inline Execution** — 顺序执行所有 Task. 主 context 会膨胀 (~3000 行新代码 + 多次 scp/docker cp). 不推荐.

**Which approach?**

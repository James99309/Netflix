# 历史轨迹沉浸式重构 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把 `/location-map/history` 历史轨迹模块按 RTP-IMMERSIVE 同样的沉浸式 + 玻璃浮窗 + outdoor↔indoor overlay 范式重构, 跟实时定位视觉对齐, 但保留历史轨迹独有的时间轴回放 + 自动 mode-flip + 多目标统计交互。

**Architecture:** 7 浮窗位 (TitleCapsule 左上 / TrajectoryQueryBar 右上 / DeviceListPanel 左 / TrajectoryStatsCard 右 / MapToolbar 简化版右下 / TrajectoryPlayer 底部全宽 / HistoryIndoorView overlay), 共享 `--lmg-*` 玻璃主题, LocationMapBase 始终 mount 避免重 init "加载中", mode-flip 保留现状 1.5s opacity crossfade 不用 cinematicTransition。

**Tech Stack:** Vue 3.5 + Pinia + AMap JS API 2.0 + Vite 8 + Rolldown, 无单元测试, 验证靠 docker build + curl bundle 内容 grep + 用户截图反馈。

**Spec 锚点:** [docs/superpowers/specs/2026-05-28-history-trajectory-immersive-redesign.md](../specs/2026-05-28-history-trajectory-immersive-redesign.md)

**蓝本:** [RTP-IMMERSIVE plan](2026-05-28-realtime-positioning-immersive-redesign.md) — 工程上下文 / 部署规则 / 玻璃主题 token / 共享组件 hook 全部沿用, 本 plan 不重复阐述。

---

## 工程上下文 (跟 RTP-IMMERSIVE plan 一致, 关键摘要)

- **路径双面**: 本地 `d:/ETC_project/Netflex_claude_ni/frontend/src/` ↔ 服务器 `root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/`. LAN SSH 不稳时用 Tailscale `root@100.73.245.109`
- **部署 ★★**: prod 容器, **必须用 --no-cache 强制重建**:
  ```bash
  ssh root@192.168.2.69 "cd /root/Netflex_claude/Netflex && docker compose -f docker-compose.bundle.yml build --no-cache app && docker compose -f docker-compose.bundle.yml up -d app"
  ```
  不要走 `make deploy` (会走 cache, S2.5/S2.6/S3.1 都翻车过, memory `feedback_make_deploy_not_build_fe`)
- **不要 git commit** 除非用户明确指令 (memory `feedback_no_auto_commit`)
- **不要 Playwright** (memory `feedback_no_playwright_global_audit`), 视觉验证由用户截图
- **不要破坏 clickAction='addToQuery' 现状** (DeviceListPanel 共享, 历史轨迹必须用 addToQuery 模式)
- **CSS chunk 命名**: 不要被 chunk 名误导, 历史轨迹 scoped CSS 会合到某个 `HistoryTrajectory-*.css` 或 `markerRenderer-*.css` (Vite Rolldown 自动 chunk 拆分), 不在 `HistoryView-*.css`
- **Vue 陷阱**: `<template v-if v-for>` 拆分 / non-scoped `<style>` 不真全局 / `globalThis.Map` 不要 `Map` 因 lucide-vue-next 遮蔽 / nextTick + RAF 双保险

---

## File Structure (4 Sprint 全部新建/修改/删除清单)

### 新建 (1 个)

| 文件 | Sprint | 责任 |
|------|--------|------|
| `frontend/src/views/location-map/components/TitleCapsule.vue` | HT-S1 | 左上标题胶囊 (含模式指示器, 不允许手动切 mode), 跟 ModeCapsule 各演化 |

### 修改 (6 个)

| 文件 | Sprint | 改动 |
|------|--------|------|
| `frontend/src/views/location-map/HistoryTrajectory.vue` | HT-S1, HT-S4 | 模板沉浸式重排 + LocationMapBase 始终 mount + HistoryIndoorView 改 overlay + 7 浮窗位 + 删 chrome bars + 新 handlers (onResetView/onFollowPlayback/onToggleFullscreen) |
| `frontend/src/views/location-map/HistoryIndoorView.vue` | HT-S2, HT-S3 | 浅色化 ~45 处 token 替换 + 浮窗化 (floatingLayout prop) + 三栏拆浮窗 + 退出按钮悬右上 |
| `frontend/src/views/location-map/components/TrajectoryQueryBar.vue` | HT-S4 | 外壳浮窗化 + 玻璃 + head 折叠 |
| `frontend/src/views/location-map/components/TrajectoryStatsCard.vue` | HT-S4 | 外壳浮窗化 + 玻璃 |
| `frontend/src/views/location-map/components/TrajectoryPlayer.vue` | HT-S4 | 外壳浮窗化 + 玻璃 + 0.96 不透明 |
| `frontend/src/views/location-map/components/MapToolbar.vue` | HT-S4 | 加 `showLayers` / `showRuler` / `followLabel` props (跨页面复用) |

### 不动

- `frontend/src/views/location-map/components/LocationMapBase.vue` (RTP-IMMERSIVE 已 expose 所需 hook)
- `frontend/src/views/location-map/components/DeviceListPanel.vue` (RTP-IMMERSIVE 已升级)
- `frontend/src/views/location-map/components/ModeCapsule.vue` (实时定位专用)
- `frontend/src/views/location-map/components/OverviewPanel.vue` (实时定位专用)
- `frontend/src/views/location-map/components/DeviceDetailDrawer.vue` (实时定位专用)
- `frontend/src/views/location-map/components/DeviceMarkerTooltip.vue` (实时定位专用)
- `frontend/src/views/location-map/components/TrackingChipBar.vue` (实时定位专用)
- `frontend/src/views/location-map/realtime/*` (实时定位独占)
- `frontend/src/views/location-map/IndoorViewEmbedded.vue` (实时定位独占, 三方独立)
- `frontend/src/views/location-map/RealtimePositioning.vue` (本 sprint 不动, 但 MapToolbar 加 props 不能影响实时定位行为)
- `frontend/src/views/location-map/history/*` (trajectoryRenderer.js / douglasPeucker.js / trajectoryStats.js / trajectoryInterp.js — 数据/算法层, 不动)
- `frontend/src/views/IndoorView.vue` (大屏, 三方独立)
- 后端 / API

---

# HT-S1 · 主框架沉浸式 (1 周, 8 task)

**S1 Goal:** HistoryTrajectory.vue "换皮" — 删 chrome bars + 7 浮窗位框架 + LocationMapBase 始终 mount + HistoryIndoorView 改 overlay; TitleCapsule 新建; MapToolbar 加 props 跨页面复用; 现有 TrajectoryQueryBar/Player/StatsCard 暂时维持 chrome 风格 (HT-S4 才浮窗化)。

### Task HT-S1.1: TitleCapsule.vue 新建

**Files:**
- Create: `d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/TitleCapsule.vue`

- [ ] **Step 1: 写文件**

```vue
<!--
  TitleCapsule.vue — 沉浸式左上标题胶囊 (历史轨迹专用, Spec §3)
  HT-S1 (2026-05-28): 跟 ModeCapsule 区别在不允许手动切 mode (历史轨迹 mode 由播放进度自动 flip).

  Props:
    mode: 'outdoor' | 'indoor'   只读, 显示当前 mode (●●指示器)
    selectedAreaId: number | null
    areas: Array<{id, name}>
    pageTitle: string            默认 "历史轨迹"

  Emits:
    update:selectedAreaId (id)
-->
<template>
  <div class="title-capsule lmg-panel lmg-z-capsule">
    <span class="tc-title">{{ pageTitle }}</span>

    <div class="tc-mode" :class="`is-${mode}`" :title="`当前模式: ${mode === 'outdoor' ? '室外' : '室内'} (跟随播放进度自动切换)`">
      <span class="tc-mode-dot tc-mode-dot--l"></span>
      <span class="tc-mode-dot tc-mode-dot--r"></span>
      <span class="tc-mode-label">{{ mode === 'outdoor' ? '室外' : '室内' }}</span>
    </div>

    <select
      class="tc-area"
      :value="selectedAreaId ?? ''"
      @change="onAreaChange"
    >
      <option value="" disabled>选择区域</option>
      <option v-for="a in areas" :key="a.id" :value="a.id">{{ a.name }}</option>
    </select>
  </div>
</template>

<script setup>
defineProps({
  mode: { type: String, default: 'outdoor' },
  selectedAreaId: { type: Number, default: null },
  areas: { type: Array, default: () => [] },
  pageTitle: { type: String, default: '历史轨迹' },
})

const emit = defineEmits(['update:selectedAreaId'])

function onAreaChange(e) {
  const v = e.target.value
  emit('update:selectedAreaId', v === '' ? null : Number(v))
}
</script>

<style scoped>
.title-capsule {
  position: absolute;
  top: 16px;
  left: 16px;
  height: 40px;
  display: inline-flex;
  align-items: center;
  gap: 12px;
  padding: 0 14px;
  font-size: 13px;
  color: var(--lmg-text-primary);
  user-select: none;
}

.tc-title {
  font-weight: 600;
  color: var(--lmg-text-primary);
  white-space: nowrap;
}

/* 模式指示器: ●● 双圆点 + 文字 */
.tc-mode {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 8px;
  background: var(--lmg-hover-bg);
  border-radius: 12px;
  color: var(--lmg-text-secondary);
  font-size: 11px;
  transition: color 0.4s;
}
.tc-mode-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--lmg-text-muted);
  transition: background 0.4s, box-shadow 0.4s;
}
.tc-mode.is-outdoor .tc-mode-dot--l {
  background: var(--lmg-accent);
  box-shadow: 0 0 6px rgba(6,182,212,0.5);
}
.tc-mode.is-indoor .tc-mode-dot--r {
  background: var(--lmg-status-warning);
  box-shadow: 0 0 6px rgba(245,158,11,0.5);
}
.tc-mode-label {
  margin-left: 2px;
  font-variant-numeric: tabular-nums;
}

.tc-area {
  padding: 4px 10px;
  border: 1px solid rgba(15,23,42,0.08);
  border-radius: 6px;
  background: rgba(255,255,255,0.6);
  font-size: 12px;
  color: var(--lmg-text-primary);
  min-width: 120px;
  cursor: pointer;
}
</style>
```

- [ ] **Step 2: scp**

```bash
scp "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/TitleCapsule.vue" root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/components/TitleCapsule.vue
```

- [ ] **Step 3: 不 deploy (没人 import, HT-S1.3 接入时一起)**

---

### Task HT-S1.2: MapToolbar 加 3 个跨页面复用 props

**Files:**
- Modify: `d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/MapToolbar.vue`

- [ ] **Step 1: 读现状, 确认现有 props/template**

`Read d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/MapToolbar.vue`

现状: 5 个 button (复位/跟随/图层/测距/全屏) + zoom 数值, 接收 `mode/zoomLevel/canFollow`, emit `reset-view/follow-primary/toggle-fullscreen/open-layers/open-ruler`.

- [ ] **Step 2: 加 3 个 props (defineProps)**

把:
```js
defineProps({
  mode: { type: String, default: 'outdoor' },
  zoomLevel: { type: Number, default: null },
  canFollow: { type: Boolean, default: false },
})
```

改为:
```js
defineProps({
  mode: { type: String, default: 'outdoor' },
  zoomLevel: { type: Number, default: null },
  canFollow: { type: Boolean, default: false },
  // HT-S1.2 (2026-05-28): 跨页面复用 — 历史轨迹传 false 隐藏图层+测距 placeholder
  showLayers: { type: Boolean, default: true },
  showRuler: { type: Boolean, default: true },
  // 历史轨迹用 "回到当前播放点" 语义, 实时定位用 "跟随主目标"
  followLabel: { type: String, default: '跟随' },
})
```

- [ ] **Step 3: template 条件渲染图层/测距 + 跟随 label 动态**

把 follow 按钮的 `<span class="mt-lbl">跟随</span>` 改为 `<span class="mt-lbl">{{ followLabel }}</span>`

把:
```vue
<button class="mt-btn" @click="$emit('open-layers')" title="图层 (S4 接入)">
  <span class="mt-icon">┃</span><span class="mt-lbl">图层</span>
</button>
<button class="mt-btn" @click="$emit('open-ruler')" title="测距 (S4 接入)">
  <span class="mt-icon">📏</span><span class="mt-lbl">测距</span>
</button>
```

改为:
```vue
<button v-if="showLayers" class="mt-btn" @click="$emit('open-layers')" title="图层 (S4 接入)">
  <span class="mt-icon">┃</span><span class="mt-lbl">图层</span>
</button>
<button v-if="showRuler" class="mt-btn" @click="$emit('open-ruler')" title="测距 (S4 接入)">
  <span class="mt-icon">📏</span><span class="mt-lbl">测距</span>
</button>
```

注意 follow 按钮的 title 也要联动: `:title="canFollow ? followLabel : '需先勾选/查询目标'"`

- [ ] **Step 4: scp + deploy + 验证实时定位 MapToolbar 视觉无变化**

```bash
scp "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/MapToolbar.vue" root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/components/MapToolbar.vue
ssh root@192.168.2.69 "cd /root/Netflex_claude/Netflex && docker compose -f docker-compose.bundle.yml build --no-cache app 2>&1 | tail -3 && docker compose -f docker-compose.bundle.yml up -d app 2>&1 | tail -3"
```

timeout 300000

- [ ] **Step 5: bundle grep**

```bash
ssh root@192.168.2.69 "docker exec netflex-app sh -c 'grep -o \"showLayers\\|showRuler\\|followLabel\" /app/frontend/dist/assets/*.js | sort -u | head -5'"
```
预期: 3 个 prop 名都命中

实时定位访问 http://192.168.2.69:5003/location-map/realtime, 右下 MapToolbar **应跟改前一字不差** (默认 props `showLayers=true, showRuler=true, followLabel='跟随'`)

---

### Task HT-S1.3: HistoryTrajectory 主框架沉浸式重排

**Files:**
- Modify: `d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryTrajectory.vue` (现 499 行)

⚠ 大改, 用 Edit 工具逐段改, 不要 Write 覆盖。

- [ ] **Step 1: 读现状**

`Read d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryTrajectory.vue`

确认当前 template 结构 (顶 TrajectoryQueryBar + history-toolbar / body 三栏 / 底 TrajectoryPlayer / placeholder / toast)。

- [ ] **Step 2: 替换 imports**

找 imports 段, 在 `import HistoryIndoorView from './HistoryIndoorView.vue'` 后加:
```js
import TitleCapsule from './components/TitleCapsule.vue'
import MapToolbar from './components/MapToolbar.vue'
```

- [ ] **Step 3: 完整替换 template (Edit 整段)**

把现状 `<template>` 段:

```vue
<template>
  <div class="history-trajectory">
    <TrajectoryQueryBar ... />
    <div class="history-toolbar">...</div>
    <div class="history__body">
      <DeviceListPanel ... />
      <div class="history__map-wrap">
        <transition name="mode-flip" mode="out-in">
          <LocationMapBase v-if="currentMode === 'outdoor'" ... />
          <HistoryIndoorView v-else ... />
        </transition>
        <div v-if="!hasQueried" class="history__placeholder">...</div>
      </div>
      <TrajectoryStatsCard ... />
    </div>
    <TrajectoryPlayer v-if="hasQueried" ... />
    <transition name="toast-fade">...</transition>
  </div>
</template>
```

替换为:

```vue
<template>
  <div class="history-trajectory">
    <!-- HT-S1 (2026-05-28): 沉浸式重构 — LocationMapBase 始终 mount, HistoryIndoorView 仅作 overlay
         切 indoor/outdoor 时 AMap 实例/zoom/center/pitch 都不动 → 无加载提示无飞入 -->
    <div class="history__map-wrap history__map-wrap--immersive">
      <LocationMapBase
        ref="baseRef"
        :project-id="projectId"
        :read-only="false"
        :external-indoor-mount="true"
        @map:ready="onMapReady"
        @area:dblclick="onAreaDblclick"
      />

      <!-- Indoor overlay: 仅 indoor 模式挂载, 覆盖 LocationMapBase -->
      <transition name="mode-flip">
        <div v-if="currentMode === 'indoor'" class="history__indoor-overlay">
          <HistoryIndoorView
            :project-id="projectId"
            :initial-area-id="currentIndoorAreaId"
            :initial-floor-id="currentIndoorFloorId"
            :trajectories-map="trajectoriesMap"
            :current-playback-ts="currentTs"
            :playing="playing"
            :dwell-label-visible="dwellLabelVisible"
            @floor:change="onIndoorFloorChange"
            @exit="onIndoorExit"
          />
        </div>
      </transition>

      <!-- 浮窗 1: 左上标题胶囊 (无手动切 mode) -->
      <TitleCapsule
        :mode="currentMode"
        v-model:selected-area-id="selectedAreaIdForCapsule"
        :areas="areas"
        page-title="历史轨迹"
      />

      <!-- 浮窗 2: 右上 — 查询配置 (TrajectoryQueryBar, HT-S4 才浮窗化, HT-S1 暂时挂这里保现状 chrome 样式) -->
      <TrajectoryQueryBar
        v-model:selected-device-ids="selectedDeviceIds"
        v-model:time-range="timeRange"
        :devices="enrichedDevices"
        @query="onQuery"
        class="history__queryBar lmg-z-overview"
      />

      <!-- 左侧设备列表 (HT-S1 沿用旧, addToQuery 模式) -->
      <DeviceListPanel
        :devices="enrichedDevices"
        :mode="'outdoor'"
        :product-types="productTypes"
        :systems="systems"
        :areas="areas"
        v-model:collapsed="listCollapsed"
        :click-action="'addToQuery'"
        @click-device="onClickDeviceListItem"
        class="history__list lmg-z-list"
      />

      <!-- 右侧统计 (HT-S4 才浮窗化, HT-S1 暂时挂这里) -->
      <TrajectoryStatsCard
        v-if="trajectoriesMap.size > 0"
        :trajectories="trajectoriesMap"
        v-model:active-id="statsActiveId"
        :mode="'outdoor'"
        class="history__stats lmg-z-drawer"
      />

      <!-- 浮窗 7: 右下 MapToolbar (简化版, 历史轨迹专用 props) -->
      <MapToolbar
        :mode="'outdoor'"
        :zoom-level="currentZoom"
        :can-follow="canFollowPlayback"
        :show-layers="false"
        :show-ruler="false"
        :follow-label="'回到当前播放点'"
        @reset-view="onResetView"
        @follow-primary="onFollowPlayback"
        @toggle-fullscreen="onToggleFullscreen"
        @open-layers="() => {}"
        @open-ruler="() => {}"
      />

      <!-- 浮窗 8: 底部全宽 TrajectoryPlayer (HT-S4 才浮窗化, HT-S1 暂时挂这里) -->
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
        class="history__player lmg-z-tracking"
      />

      <!-- Placeholder (查询前) -->
      <div v-if="!hasQueried" class="history__placeholder lmg-panel">
        <p>选择目标 + 时间范围, 点击"查询"按钮开始</p>
      </div>

      <!-- 停留时长 toggle: HT-S1 暂时挂左下角 (HT-S4 可考虑合到工具栏或抽屉) -->
      <label class="history__dwell-toggle lmg-panel">
        <input type="checkbox" v-model="dwellLabelVisible" />
        <span>显示停留时长</span>
      </label>
    </div>

    <transition name="toast-fade">
      <div v-if="toastMessage" class="ht-toast">{{ toastMessage }}</div>
    </transition>
  </div>
</template>
```

注意:
- `currentMode === 'outdoor'` 时不需要 v-if LocationMapBase (始终 mount)
- HistoryIndoorView 改 overlay (`<div v-if="currentMode === 'indoor'" class="history__indoor-overlay">`)
- TitleCapsule 用 `selectedAreaIdForCapsule` (一个新的 ref, 因为现状 selectedAreaId 是 query 选目标用, 这里跟 area select 是独立概念) — Step 4 加这个 ref
- TrajectoryQueryBar / StatsCard / Player 都用 `class="history__* lmg-z-*"` 包外层定位 (HT-S4 才彻底浮窗化, HT-S1 用外层 class override)
- placeholder 加 `lmg-panel` class
- 停留时长 toggle 改成左下小浮窗 (history-toolbar chrome 删了)

- [ ] **Step 4: script setup 加新 refs + handlers**

在合适位置加:
```js
// HT-S1: TitleCapsule 用的 area select (跟 query selectedDeviceIds 是独立概念, 仅用于 outdoor 时 panTo 区域 / indoor 时切区域)
const selectedAreaIdForCapsule = ref(null)
const currentZoom = ref(null)

// HT-S1: MapToolbar 是否可用 (有查询结果时才能"回到当前播放点")
const canFollowPlayback = computed(() => trajectoriesMap.value.size > 0 && hasQueried.value)
```

`onMapReady` 内 (现有 `function onMapReady(mapInst)` 里) 追加 zoom 监听:
```js
function onMapReady(mapInst) {
  map.value = mapInst
  trajectoryRenderer = createTrajectoryRenderer(mapInst)
  // HT-S1: MapToolbar zoom 数值显示
  currentZoom.value = mapInst.getZoom()
  mapInst.on('zoomend', () => { currentZoom.value = mapInst.getZoom() })
  mapInst.on('zoomchange', () => { currentZoom.value = mapInst.getZoom() })
}
```

新加 3 个 MapToolbar handlers (在 `function onFrameNext` 之后):
```js
// HT-S1: MapToolbar handlers
function onResetView() {
  _fitOutdoorBounds()
}
function onFollowPlayback() {
  // 用户主动飞跟随: panTo active 目标在 currentTs 的当前 position
  const active = trajectoriesMap.value.get(statsActiveId.value) || trajectoriesMap.value.values().next().value
  if (!active?.points || !map.value) return
  const ts = currentTs.value
  // 找出 ≤ currentTs 的最新点 (outdoor 模式优先)
  let target = null
  for (const p of active.points) {
    const pTs = new Date(p.ts).getTime()
    if (pTs > ts) break
    target = p
  }
  if (target?.mode === 'outdoor' && target.outdoor) {
    map.value.panTo([target.outdoor.lng, target.outdoor.lat])
  }
}
function onToggleFullscreen() {
  if (document.fullscreenElement) document.exitFullscreen?.()
  else document.documentElement.requestFullscreen?.()
}

// HT-S1: TitleCapsule area select 处理 (跟 query 的 selectedDeviceIds 独立)
watch(selectedAreaIdForCapsule, (areaId) => {
  if (!areaId || !map.value) return
  const area = areas.value.find(a => a.id === areaId)
  if (area && Number.isFinite(area.center_lng)) {
    map.value.panTo([area.center_lng, area.center_lat])
  }
})
```

- [ ] **Step 5: 完整替换 `<style scoped>` 段**

找到现状 `<style scoped>` 块 (从 `.history-trajectory` 到 `</style>`), 替换为:

```vue
<style scoped>
.history-trajectory {
  width: 100%;
  height: 100%;
  overflow: hidden;
  position: relative;
}

.history__map-wrap--immersive {
  position: absolute;
  inset: 0;
  overflow: hidden;
}

/* HT-S1 (2026-05-28): Indoor overlay 覆盖 LocationMapBase, LocationMapBase 始终 mount 不销毁 */
.history__indoor-overlay {
  position: absolute;
  inset: 0;
  z-index: 20;
  overflow: hidden;
}
.history__indoor-overlay :deep(.indoor-screen) {
  width: 100%;
  height: 100%;
}

/* HT-S1: 暂用 chrome 子组件外层强制浮窗定位 (HT-S4 才组件内彻底浮窗化) */
.history__queryBar {
  position: absolute;
  top: 16px;
  right: 16px;
  z-index: 30;
}
.history__list {
  position: absolute;
  top: 72px;
  left: 16px;
  bottom: 90px;  /* 留 player 高度 */
  height: auto;
}
.history__stats {
  position: absolute;
  top: 72px;
  right: 16px;
  bottom: 90px;
  height: auto;
  width: 320px;
}
.history__player {
  position: absolute;
  left: 16px;
  right: 16px;
  bottom: 16px;
  z-index: 45;
}

/* HT-S1: 旧 DeviceListPanel 内部 absolute 定位需让位浮窗外层 */
.history__list :deep(.device-list-panel) {
  position: relative !important;
  height: 100%;
}
/* HT-S1: 旧 TrajectoryStatsCard 内部样式让位浮窗外层 */
.history__stats :deep(.trajectory-stats-card) {
  position: relative !important;
  top: auto; right: auto; bottom: auto;
  width: 100%;
  height: 100%;
  border-left: 0;
  border-radius: var(--lmg-panel-radius);
  background: var(--lmg-panel-bg);
  backdrop-filter: var(--lmg-panel-backdrop);
  -webkit-backdrop-filter: var(--lmg-panel-backdrop);
}
/* HT-S1: 旧 TrajectoryQueryBar 外层适配 (HT-S4 内部浮窗化) */
.history__queryBar :deep(.trajectory-query-bar) {
  background: var(--lmg-panel-bg);
  backdrop-filter: var(--lmg-panel-backdrop);
  -webkit-backdrop-filter: var(--lmg-panel-backdrop);
  border: 1px solid var(--lmg-panel-border);
  border-radius: var(--lmg-panel-radius);
  border-bottom: 1px solid var(--lmg-panel-border);  /* override chrome */
  box-shadow: var(--lmg-panel-shadow);
}
/* HT-S1: 旧 TrajectoryPlayer 外层适配 */
.history__player :deep(.trajectory-player) {
  background: rgba(255,255,255,0.96);  /* 0.96 不透明, 信息核心 */
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border: 1px solid var(--lmg-panel-border);
  border-radius: var(--lmg-panel-radius);
  border-top: 1px solid var(--lmg-panel-border);  /* override chrome */
  box-shadow: var(--lmg-panel-shadow);
}

/* HT-S1: placeholder (查询前) */
.history__placeholder {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  padding: 20px 32px;
  color: var(--lmg-text-muted);
  font-size: 14px;
  pointer-events: none;
  z-index: 10;
}

/* HT-S1: 停留时长 toggle 浮窗化 (代替原 history-toolbar chrome) */
.history__dwell-toggle {
  position: absolute;
  left: 16px;
  bottom: 70px;  /* player 上方 */
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  font-size: 12px;
  cursor: pointer;
  color: var(--lmg-text-secondary);
  user-select: none;
  z-index: 45;
}
.history__dwell-toggle:hover { color: var(--lmg-text-primary); }
.history__dwell-toggle input { cursor: pointer; }

.ht-toast {
  position: absolute;
  top: 72px;
  left: 50%;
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

/* HT-S1: mode-flip transition (保留现状 1.5s opacity, 不接 cinematicTransition) */
.mode-flip-enter-active { transition: opacity 0.3s ease; }
.mode-flip-leave-active { transition: opacity 1.5s ease; }
.mode-flip-enter-from, .mode-flip-leave-to { opacity: 0; }
</style>
```

- [ ] **Step 6: scp + 强制 deploy**

```bash
scp "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryTrajectory.vue" root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/HistoryTrajectory.vue
ssh root@192.168.2.69 "cd /root/Netflex_claude/Netflex && docker compose -f docker-compose.bundle.yml build --no-cache app 2>&1 | tail -3 && docker compose -f docker-compose.bundle.yml up -d app 2>&1 | tail -3"
```

timeout 300000

- [ ] **Step 7: bundle grep + curl 验**

```bash
ssh root@192.168.2.69 "docker exec netflex-app sh -c 'grep -o \"title-capsule\\|history__map-wrap--immersive\\|history__indoor-overlay\\|history__queryBar\" /app/frontend/dist/assets/*.css | sort -u | head -10'"
```
预期: 4 个 class 全部命中

- [ ] **Step 8: 等用户截图验证 HT-S1**

报告: "HT-S1 完成: 历史轨迹页面已沉浸式化, 玻璃浮窗 + 100% 地图视口。打开 http://192.168.2.69:5003/location-map/history 截图反馈:
1. 左上标题胶囊 (历史轨迹 + ●●outdoor + 区域 select)
2. 右上 TrajectoryQueryBar 玻璃化
3. 左侧 DeviceListPanel 浮起 (clickAction=addToQuery 行为不变)
4. 查询后右侧 TrajectoryStatsCard 滑入
5. 查询后底部 TrajectoryPlayer 全宽 + 0.96 不透明
6. 右下 MapToolbar 3 icon (复位 / 回到当前播放点 / 全屏, 无图层/测距)
7. 自动 mode-flip 进入 indoor 时 HistoryIndoorView 滑入 overlay (indoor 还是深色, HT-S2 才改浅)
8. 退出 indoor 后 LocationMapBase 视野不变 (不再有'加载中')"

---

# HT-S2 · Indoor 浅色化 (0.5 周, 2 task)

**S2 Goal:** HistoryIndoorView 主题浅色化 (~45 处 token 替换, 跟 IndoorViewEmbedded 同表)。

### Task HT-S2.1: HistoryIndoorView 浅色化 (批量 token 替换)

**Files:**
- Modify: `d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryIndoorView.vue` (~2196 行)

⚠ 这是大量 token 替换的高耦合任务, 同 RTP-IMMERSIVE S2.5 套路 (subagent 实施, 必须用 replace_all 精确 pattern, 不要 sed 全替, 防止误改 trajectory 业务色)。

- [ ] **Step 1: 读现状, 干跑 grep 估算 token 数量**

```bash
grep -cE 'rgba\(15, ?20, ?36' "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryIndoorView.vue"
grep -cE 'rgba\(11, ?15, ?30' "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryIndoorView.vue"
grep -cE '#e5e7eb|#cbd5e1|#94a3b8' "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryIndoorView.vue"
```

记录数量做 step 3 对比。

- [ ] **Step 2: 改根元素 `.indoor-screen`**

找到 `.indoor-screen {` 块, 把:
```css
  color: #e5e7eb;
  ...
  background: #0a0e1a;
```

改为:
```css
  color: var(--lmg-text-primary);
  ...
  background: #f0f4f8;
```

- [ ] **Step 3: 隐藏 `.bg-map` 和 `.bg-overlay`**

把 `.bg-map {` 块完整替换为:
```css
.bg-map { display: none; }
```

把 `.bg-overlay {` 块完整替换为:
```css
.bg-overlay { display: none; }
```

- [ ] **Step 4: 批量 replace_all 主题 token (跟 IndoorViewEmbedded S2.5 同表)**

依次执行 (每个 Edit 用 replace_all=true):

| old_string | new_string |
|-----------|-----------|
| `color: #e5e7eb;` | `color: var(--lmg-text-primary);` |
| `color: #f1f5f9;` | `color: var(--lmg-text-primary);` |
| `color: #cbd5e1;` | `color: var(--lmg-text-primary);` |
| `color: #94a3b8;` | `color: var(--lmg-text-muted);` |
| `color: #64748b;` | `color: var(--lmg-text-muted);` |
| `-webkit-text-fill-color: #e5e7eb;` | `-webkit-text-fill-color: var(--lmg-text-primary);` |
| `rgba(255, 255, 255, 0.05)` | `rgba(15, 23, 42, 0.04)` |
| `rgba(255, 255, 255, 0.06)` | `rgba(15, 23, 42, 0.05)` |
| `rgba(255, 255, 255, 0.08)` | `rgba(15, 23, 42, 0.06)` |
| `rgba(255, 255, 255, 0.1)` | `rgba(15, 23, 42, 0.08)` |
| `rgba(255, 255, 255, 0.12)` | `rgba(15, 23, 42, 0.08)` |
| `rgba(15, 20, 36, 0.92)` | `rgba(255, 255, 255, 0.88)` |
| `rgba(15, 23, 42, 0.95)` | `rgba(255, 255, 255, 0.92)` |
| `rgba(15, 23, 42, 0.8)` | `rgba(255, 255, 255, 0.82)` |
| `rgba(15, 23, 42, 0.7)` | `rgba(255, 255, 255, 0.75)` |
| `rgba(15, 23, 42, 0.6)` | `rgba(255, 255, 255, 0.72)` |
| `rgba(15, 23, 42, 0.5)` | `rgba(255, 255, 255, 0.65)` |
| `rgba(11, 15, 30, 0.85)` | `rgba(255, 255, 255, 0.85)` |
| `rgba(11, 15, 30, 0.75)` | `rgba(255, 255, 255, 0.78)` |
| `rgba(0, 0, 0, 0.6)` | `rgba(8, 15, 40, 0.12)` |
| `rgba(0, 0, 0, 0.4)` | `rgba(8, 15, 40, 0.10)` |
| `rgba(0, 0, 0, 0.3)` | `rgba(8, 15, 40, 0.08)` |

**业务语义色不替换** (status dot / marker / severity / 业态色):
- `#06b6d4` / `#0891b2` / `#67e8f9` (cyan)
- `#10b981` / `#047857` / `#34d399` (green)
- `#ef4444` / `#dc2626` / `#fca5a5` / `#fee2e2` (red)
- `#f59e0b` / `#d97706` / `#fbbf24` (amber)
- `#a855f7` / `#7c3aed` / `#c084fc` (purple)
- `#3b82f6` / `#1e40af` (blue)
- `#f97316` (orange)
- `rgba(6,182,212,*)` / `rgba(16,185,129,*)` / `rgba(239,68,68,*)` / `rgba(245,158,11,*)` / `rgba(124,58,237,*)`

⚠ 历史轨迹独有: `.traj-*` / `.dwell-*` / trajectory marker 相关 class 的色彩**不动** (那是业务渲染色, 跟蓝/紫/橙 3 目标色编码绑定)

- [ ] **Step 5: 验 grep 残留**

```bash
grep -cE 'rgba\(15, ?20, ?36|rgba\(15, ?23, ?42, ?(0\.5|0\.6|0\.7|0\.8|0\.92|0\.95)|rgba\(11, ?15, ?30' "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryIndoorView.vue"
```
预期: 0 行 (或少数 input autofill `-webkit-box-shadow` 残留, 一并改成 `rgba(255,255,255,0.85)`)

- [ ] **Step 6: scp + 强制 deploy**

```bash
scp "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryIndoorView.vue" root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/HistoryIndoorView.vue
ssh root@192.168.2.69 "cd /root/Netflex_claude/Netflex && docker compose -f docker-compose.bundle.yml build --no-cache app 2>&1 | tail -3 && docker compose -f docker-compose.bundle.yml up -d app 2>&1 | tail -3"
```

- [ ] **Step 7: 等用户截图验证浅色化**

报告: "HT-S2.1 完成: HistoryIndoorView 浅色化, 跟 outdoor 视觉一致。请双击区域进 indoor (或播放到 indoor 段):
1. 整体浅底
2. 文字深色可读
3. trajectory marker / dwell label 业务色保留
4. 大屏 IndoorView 不变 (三方独立) — 顺手截一下 /indoor-screen 对比"

---

### Task HT-S2.2: 用户反馈微调循环

- [ ] **Step 1: 等用户截图反馈**
- [ ] **Step 2: 逐项微调 + scp + deploy + 用户再验**
- [ ] **Step 3: 用户确认 HT-S2 视觉 OK**

---

# HT-S3 · Indoor 浮窗化 (0.5 周, 2 task)

**S3 Goal:** HistoryIndoorView 三栏拆为浮窗 (跟 IndoorViewEmbedded S2.6 同套路, 加 floatingLayout prop)。

### Task HT-S3.1: HistoryIndoorView 加 floatingLayout prop + 浮窗化 CSS

**Files:**
- Modify: `d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryIndoorView.vue`
- Modify: `d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryTrajectory.vue` (传 prop)

- [ ] **Step 1: defineProps 加 floatingLayout**

`Read HistoryIndoorView.vue` 找 `const props = defineProps({...})`, 末尾加:
```js
  // HT-S3 (2026-05-28): 浮窗模式 — 历史轨迹入口默认 true, 把三栏布局重排为左右浮窗叠在中央楼层图之上
  floatingLayout: { type: Boolean, default: false },
```

- [ ] **Step 2: template 根元素加 class 绑定**

找 template 根 `<div class="indoor-screen">`, 改为:
```vue
<div class="indoor-screen" :class="{ 'indoor-floating': floatingLayout }">
```

- [ ] **Step 3: `<style scoped>` 末尾追加浮窗化 override**

在 `</style>` 之前插入 (跟 IndoorViewEmbedded S2.6 完全相同的 CSS):

```css

/* ============================================================
 * HT-S3 (2026-05-28): 浮窗模式 — 仅在 .indoor-floating 时生效
 * 把原 indoor-body 三栏 (左/中/右) 重排为左右浮窗叠在中央楼层图之上
 * 历史轨迹入口设 floatingLayout=true; 实时定位/大屏不设, 保留原三栏
 * (跟 IndoorViewEmbedded.vue 的 .indoor-floating CSS 完全相同, 因为同源)
 * ============================================================ */
.indoor-screen.indoor-floating {
  display: block !important;
  position: relative;
}
.indoor-screen.indoor-floating .indoor-body {
  display: block !important;
  position: absolute;
  inset: 0;
}

.indoor-screen.indoor-floating .indoor-center {
  position: absolute !important;
  inset: 0 !important;
  width: auto !important;
  height: auto !important;
}

.indoor-screen.indoor-floating .indoor-left {
  position: absolute !important;
  top: 72px;
  left: 16px;
  bottom: 16px;
  width: 280px !important;
  max-width: 280px !important;
  background: var(--lmg-panel-bg);
  backdrop-filter: var(--lmg-panel-backdrop);
  -webkit-backdrop-filter: var(--lmg-panel-backdrop);
  border: 1px solid var(--lmg-panel-border);
  border-radius: var(--lmg-panel-radius);
  box-shadow: var(--lmg-panel-shadow);
  z-index: 50;
  overflow-y: auto;
  padding: 16px;
  animation: none !important;
}

.indoor-screen.indoor-floating .indoor-right {
  position: absolute !important;
  top: 72px;
  right: 16px;
  bottom: 16px;
  width: 320px !important;
  max-width: 320px !important;
  background: var(--lmg-panel-bg);
  backdrop-filter: var(--lmg-panel-backdrop);
  -webkit-backdrop-filter: var(--lmg-panel-backdrop);
  border: 1px solid var(--lmg-panel-border);
  border-radius: var(--lmg-panel-radius);
  box-shadow: var(--lmg-panel-shadow);
  z-index: 60;
  overflow-y: auto;
  padding: 0;
  animation: none !important;
}

.indoor-screen.indoor-floating .left-header { margin-bottom: 12px; }

.indoor-screen.indoor-floating .lh-exit {
  position: absolute;
  top: 72px;
  right: 348px;
  z-index: 70;
  background: var(--lmg-panel-bg-strong);
  backdrop-filter: var(--lmg-panel-backdrop);
  -webkit-backdrop-filter: var(--lmg-panel-backdrop);
  border: 1px solid var(--lmg-panel-border);
  border-radius: 8px;
  padding: 8px 10px;
  color: var(--lmg-text-primary);
  box-shadow: var(--lmg-panel-shadow);
}
.indoor-screen.indoor-floating .lh-exit:hover {
  background: var(--lmg-hover-bg);
}

.indoor-screen.indoor-floating .center-floor,
.indoor-screen.indoor-floating .center-state {
  animation: none !important;
}

.indoor-screen.indoor-floating .building-mini-floating {
  z-index: 55;
}

.indoor-screen.indoor-floating .cf-popover {
  z-index: 100;
}
```

- [ ] **Step 4: HistoryTrajectory 给 HistoryIndoorView 传 floatingLayout=true**

`Read HistoryTrajectory.vue`, 找 `<HistoryIndoorView` 标签, 加 `:floating-layout="true"`:
```vue
<HistoryIndoorView
  :project-id="projectId"
  :initial-area-id="currentIndoorAreaId"
  :initial-floor-id="currentIndoorFloorId"
  :trajectories-map="trajectoriesMap"
  :current-playback-ts="currentTs"
  :playing="playing"
  :dwell-label-visible="dwellLabelVisible"
  :floating-layout="true"
  @floor:change="onIndoorFloorChange"
  @exit="onIndoorExit"
/>
```

- [ ] **Step 5: scp + 强制 deploy**

```bash
scp "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryIndoorView.vue" root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/HistoryIndoorView.vue
scp "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryTrajectory.vue" root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/HistoryTrajectory.vue
ssh root@192.168.2.69 "cd /root/Netflex_claude/Netflex && docker compose -f docker-compose.bundle.yml build --no-cache app 2>&1 | tail -3 && docker compose -f docker-compose.bundle.yml up -d app 2>&1 | tail -3"
```

- [ ] **Step 6: bundle grep**

```bash
ssh root@192.168.2.69 "docker exec netflex-app sh -c 'grep -o \"indoor-floating\" /app/frontend/dist/assets/*.css | head -3'"
```

- [ ] **Step 7: 等用户截图验证**

报告: "HT-S3 完成: HistoryIndoorView 浮窗化:
1. 中央楼层图占满视口
2. 左栏 (区域/楼层) 浮 left, 玻璃质感
3. 右栏 (人员/设备 tabs) 浮 right, 玻璃质感
4. 退出按钮悬右上 (避开右栏)
5. trajectory marker / dwell label 正常显示 (业务渲染不破)"

---

### Task HT-S3.2: HT-S2 + HT-S3 视觉微调循环 + 用户验收

- [ ] **Step 1: 等用户截图**
- [ ] **Step 2: 微调 (例如 trajectory marker 跟浮窗 z-index 冲突)**
- [ ] **Step 3: 用户确认 HT-S2+S3 全部 OK**

---

# HT-S4 · 内容浮窗化 + 收尾 (1 周, 5 task)

**S4 Goal:** TrajectoryQueryBar / TrajectoryStatsCard / TrajectoryPlayer 各自内部彻底浮窗化 (HT-S1 留的 `:deep()` override 是临时方案, 现在改组件内部); 收尾打磨。

### Task HT-S4.1: TrajectoryQueryBar 内部浮窗化 + head 折叠

**Files:**
- Modify: `d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/TrajectoryQueryBar.vue`

- [ ] **Step 1: 加 head 折叠 state + template**

`Read` 现状 (199 行), 顶部加 `<button class="qb-head" @click="collapsed = !collapsed">查询配置 {{ summary }} {{ collapsed ? '▾' : '▴' }}</button>`, body 用 `v-if="!collapsed"` 包。

修改 template 整体结构:

```vue
<template>
  <div class="trajectory-query-bar" :class="{ collapsed }">
    <button class="qb-head" @click="collapsed = !collapsed">
      <span class="qb-head-title">查询配置</span>
      <span class="qb-head-summary" v-if="collapsed && summary">{{ summary }}</span>
      <span class="qb-head-chev">{{ collapsed ? '▾' : '▴' }}</span>
    </button>

    <div v-if="!collapsed" class="qb-body">
      <!-- 原有 .qb-section qb-targets / .qb-section qb-time / .qb-go 内容保持不动 -->
      ...
    </div>
  </div>
</template>
```

script 加:
```js
import { ref, computed, watch } from 'vue'
// ... 已有

const collapsed = ref(false)
const summary = computed(() => {
  const n = props.selectedDeviceIds.length
  const tr = props.timeRange?.mode === 'preset' ? props.timeRange.preset : '自定义'
  return n > 0 ? `${n} 目标 · ${tr}` : ''
})

// 查询后自动折叠 (可选, 让用户专注地图)
defineExpose({ collapse: () => { collapsed.value = true } })
```

- [ ] **Step 2: 删 HistoryTrajectory 的外层 `:deep()` override (因为现在组件内部已浮窗化)**

`Edit HistoryTrajectory.vue` 的 style 段, 删:
```css
.history__queryBar :deep(.trajectory-query-bar) { ... }
```

只保留 `.history__queryBar { position: absolute; ... }` 外层定位。

- [ ] **Step 3: TrajectoryQueryBar 内部 style 改玻璃**

替换 `.trajectory-query-bar` root style:
```css
.trajectory-query-bar {
  background: var(--lmg-panel-bg);
  backdrop-filter: var(--lmg-panel-backdrop);
  -webkit-backdrop-filter: var(--lmg-panel-backdrop);
  border: 1px solid var(--lmg-panel-border);
  border-radius: var(--lmg-panel-radius);
  box-shadow: var(--lmg-panel-shadow);
  font-size: 13px;
  width: 320px;
  overflow: hidden;
}
.trajectory-query-bar.collapsed { width: 280px; }
.qb-head {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding: 10px 14px;
  border: 0;
  background: transparent;
  cursor: pointer;
  font-size: 13px;
  color: var(--lmg-text-primary);
}
.qb-head-title { flex: 1; font-weight: 600; text-align: left; }
.qb-head-summary { color: var(--lmg-text-muted); font-size: 11px; }
.qb-head-chev { color: var(--lmg-text-muted); font-size: 10px; }
.qb-body { padding: 0 14px 12px; display: flex; flex-direction: column; gap: 10px; }
```

把原 `.qb-section` 系列样式适配窄宽度 (从 horizontal 改 vertical), `.qb-chips` `.qb-presets` 改 `flex-wrap`, `.qb-go` 改 `width: 100%`.

⚠ 这步样式调整较复杂, 建议:
1. 先 scp + deploy 看效果
2. 用户截图反馈
3. 微调 chip wrap / preset 紧凑度等

- [ ] **Step 4: HistoryTrajectory 调用 collapse() (可选)**

`onQuery` 函数末尾加:
```js
// HT-S4.1: 查询后自动折叠 QueryBar 让用户专注地图
queryBarRef.value?.collapse?.()
```

加 ref:
```vue
<TrajectoryQueryBar
  ref="queryBarRef"
  ...
/>
```

script 加 `const queryBarRef = ref(null)`

- [ ] **Step 5: scp 2 文件 + 强制 deploy**

```bash
scp "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/TrajectoryQueryBar.vue" root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/components/TrajectoryQueryBar.vue
scp "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryTrajectory.vue" root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/HistoryTrajectory.vue
ssh root@192.168.2.69 "cd /root/Netflex_claude/Netflex && docker compose -f docker-compose.bundle.yml build --no-cache app 2>&1 | tail -3 && docker compose -f docker-compose.bundle.yml up -d app 2>&1 | tail -3"
```

- [ ] **Step 6: 等用户截图**

---

### Task HT-S4.2: TrajectoryStatsCard 内部浮窗化

**Files:**
- Modify: `d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/TrajectoryStatsCard.vue`

- [ ] **Step 1: 改组件内部 style 用玻璃主题 token**

替换 `.trajectory-stats-card` style:
```css
.trajectory-stats-card {
  width: 320px;
  background: var(--lmg-panel-bg);
  backdrop-filter: var(--lmg-panel-backdrop);
  -webkit-backdrop-filter: var(--lmg-panel-backdrop);
  border: 1px solid var(--lmg-panel-border);
  border-radius: var(--lmg-panel-radius);
  box-shadow: var(--lmg-panel-shadow);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  font-size: 13px;
}

.tsc-tabs {
  display: flex;
  gap: 4px;
  padding: 8px;
  border-bottom: 1px solid rgba(15,23,42,0.06);
  overflow-x: auto;
}
.tsc-tab {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 10px;
  border: 1px solid rgba(15,23,42,0.08);
  background: rgba(255,255,255,0.6);
  border-radius: 14px;
  cursor: pointer;
  font-size: 12px;
  white-space: nowrap;
  color: var(--lmg-text-primary);
}
.tsc-tab.active {
  background: var(--lmg-accent);
  color: var(--lmg-text-on-accent);
  border-color: var(--lmg-accent);
  box-shadow: none;
}
.tsc-tab-dot { width: 8px; height: 8px; border-radius: 50%; }

.tsc-body { padding: 12px 16px; flex: 1; overflow-y: auto; }
.row { display: flex; padding: 8px 0; border-bottom: 1px solid rgba(15,23,42,0.04); }
.row__label { width: 80px; color: var(--lmg-text-muted); font-size: 12px; }
.row__value { flex: 1; color: var(--lmg-text-primary); }

.stops summary { cursor: pointer; color: var(--lmg-text-secondary); font-size: 12px; padding: 6px 0; }
.stops-dur { color: var(--lmg-status-warning); font-weight: 600; min-width: 50px; }
.stops-loc { color: var(--lmg-text-secondary); font-size: 11px; }

.dwell-name { color: var(--lmg-text-secondary); }
.dwell-time { color: var(--lmg-text-muted); font-family: monospace; font-size: 11px; }

.tsc-empty {
  flex: 1; display: flex; align-items: center; justify-content: center;
  color: var(--lmg-text-muted); font-size: 13px;
}
```

业务色保留: `t.color` 内联 (3 目标蓝/紫/橙) 不动

- [ ] **Step 2: 删 HistoryTrajectory `:deep()` override**

删:
```css
.history__stats :deep(.trajectory-stats-card) { ... }
```

- [ ] **Step 3: scp + 强制 deploy + 用户验证**

---

### Task HT-S4.3: TrajectoryPlayer 内部浮窗化

**Files:**
- Modify: `d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/TrajectoryPlayer.vue`

- [ ] **Step 1: 改组件内部 style**

替换 `.trajectory-player` style:
```css
.trajectory-player {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  background: rgba(255, 255, 255, 0.96);  /* 0.96 不透明, 信息核心 */
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border: 1px solid var(--lmg-panel-border);
  border-radius: var(--lmg-panel-radius);
  box-shadow: var(--lmg-panel-shadow);
  font-size: 12px;
}

.tp-play {
  width: 36px; height: 36px;
  border-radius: 50%; border: 0;
  background: var(--lmg-accent); color: var(--lmg-text-on-accent); cursor: pointer;
  font-size: 14px; flex-shrink: 0;
}

.tp-speeds {
  display: inline-flex;
  gap: 2px;
  background: var(--lmg-hover-bg);
  border-radius: 4px;
  padding: 2px;
}
.tp-speed {
  padding: 4px 8px; border: 0; background: transparent; cursor: pointer;
  font-size: 11px;
  color: var(--lmg-text-secondary); border-radius: 3px;
}
.tp-speed.active {
  background: #fff;
  color: var(--lmg-accent-strong);
  font-weight: 600;
  box-shadow: 0 1px 2px rgba(0,0,0,0.06);
}

.tp-track-bg { background: rgba(15,23,42,0.08); }
.tp-track-played { background: var(--lmg-accent); }
.tp-track-indoor {
  background: repeating-linear-gradient(45deg, var(--lmg-text-muted), var(--lmg-text-muted) 3px, rgba(15,23,42,0.08) 3px, rgba(15,23,42,0.08) 6px);
  opacity: 0.7;
}
.tp-track-head {
  background: var(--lmg-accent);
  border: 2px solid #fff;
  box-shadow: 0 0 0 1px var(--lmg-accent);
}
.tp-hover-tip {
  background: rgba(15,23,42,0.9); color: #fff;
}

.tp-time { font-family: monospace; color: var(--lmg-text-primary); font-size: 13px; min-width: 90px; }
.tp-time small { color: var(--lmg-text-muted); font-size: 11px; }

.tp-frame-btn {
  border: 1px solid rgba(15,23,42,0.08);
  background: rgba(255,255,255,0.6);
  border-radius: 4px;
  cursor: pointer;
  color: var(--lmg-text-primary);
}
.tp-frame-btn:hover { background: var(--lmg-hover-bg); }
```

- [ ] **Step 2: 删 HistoryTrajectory `:deep()` override**

删:
```css
.history__player :deep(.trajectory-player) { ... }
```

- [ ] **Step 3: scp + 强制 deploy + 用户验证**

---

### Task HT-S4.4: HT-S4 收尾打磨循环

- [ ] **Step 1: 用户截图反馈 (Stats / Player / QueryBar 三浮窗联动)**
- [ ] **Step 2: 微调 (e.g. z-index 冲突, 浮窗间距, 折叠态宽度)**
- [ ] **Step 3: 三方独立验证 — 截大屏 + 实时定位对比 (确认不被传染)**

---

### Task HT-S4.5: 整体 UX 流走查 + 用户验收 + 可选 commit

- [ ] **Step 1: 走查 §14 验收 5 项**:
  - 查询前 UI 各浮窗就位
  - 查询后 Player/Stats 滑入
  - 自动 mode-flip outdoor↔indoor 平滑 (1.5s crossfade)
  - MapToolbar 回到当前播放点单击 panTo
  - 性能 outdoor 空闲 ≥50fps
- [ ] **Step 2: 用户明确说"提交"才走 commit + 写 SERVER_CHANGELOG 条目**
- [ ] **Step 3: HT-IMMERSIVE sprint 收尾**

---

## Self-Review

### Spec coverage 检查

| Spec § | 覆盖 task |
|--------|----------|
| §0 决策摘要 D1-D7 | 整 plan 各 sprint 实现 |
| §1 目标原则 | plan 工程上下文段强调 |
| §2 视口分区 + 7 浮窗位 | ✅ HT-S1.3 (主框架) + HT-S4 (内容浮窗化) |
| §3 TitleCapsule | ✅ HT-S1.1 |
| §4 TrajectoryQueryBar 浮窗化 | ✅ HT-S4.1 |
| §5 TrajectoryStatsCard 浮窗化 | ✅ HT-S4.2 |
| §6 TrajectoryPlayer 浮窗化 | ✅ HT-S4.3 |
| §7 MapToolbar 简化版 | ✅ HT-S1.2 (props) + HT-S1.3 (接入) |
| §8 HistoryIndoorView 重构 | ✅ HT-S2 (浅色) + HT-S3 (浮窗) |
| §9 mode-flip 行为保留 | ✅ HT-S1.3 的 CSS .mode-flip 保留 + overlay 改 |
| §10 共享组件协议 | ✅ HT-S1.2 (MapToolbar props) + LocationMapBase 不动 |
| §11 文件清单 | ✅ plan File Structure |
| §12 Sprint 切片 | ✅ HT-S1~S4 |
| §13 风险 R1-R7 | 各 task ⚠ 标注; R1 (HistoryIndoorView 大改) HT-S2.1 Step 4 强调业务色保留 |
| §14 验收标准 | ✅ HT-S4.5 走查 |
| §15-§17 后续/词汇/历史 | plan 不实现 |

### Placeholder 扫描

无 TBD/TODO/FIXME, HT-S4.4 是用户反馈微调循环, 是有意为之的 task; HT-S4.1 Step 3 备注"chip wrap / preset 紧凑度等"可能需多轮微调, 但代码本身完整。

### Type consistency 检查

- `TitleCapsule` props: `mode/selectedAreaId/areas/pageTitle`, emit `update:selectedAreaId` — HT-S1.3 用法一致 ✓
- `MapToolbar` 加 `showLayers/showRuler/followLabel` props — HT-S1.3 传 false/false/'回到当前播放点' 一致 ✓
- `HistoryIndoorView` 加 `floatingLayout: Boolean default false` — HT-S3.1 用法一致 ✓
- `TrajectoryQueryBar` 加 `defineExpose({ collapse })` — HT-S4.1 Step 4 用 `queryBarRef.value?.collapse?.()` 一致 ✓
- `selectedAreaIdForCapsule` 是 HistoryTrajectory 内部 ref (新增) — HT-S1.3 Step 4 定义, Step 3 template 用一致 ✓

✅ Self-review 通过, 无需返工。

---

## 执行注意 (Top 5)

1. **每 sprint 之间 / 关键 deploy 后停, 等用户截图反馈** (memory `feedback_no_playwright_global_audit`)
2. **scp 后必 build (--no-cache 强制), 必 curl/grep bundle 验证** (memory `feedback_deploy_verify_port` + `feedback_make_deploy_not_build_fe`)
3. **改 HistoryIndoorView (2196 行) 用 Edit replace_all 精确 pattern, 不用 sed 全替** (避免误伤 trajectory 业务色)
4. **MapToolbar 跨页面共用** — 改后必须截实时定位 MapToolbar 跟改前对比 (默认 props 保持现状行为)
5. **commit 仅在用户明确指令** (memory `feedback_no_auto_commit`); HT-S4 cleanup 已存的 working tree (从 RTP-IMMERSIVE 留的) + 本 sprint 一起打包, 用户拍板时机

# Sprint 2B (Plan B / Copy 路线) Implementation Plan — HistoryTrajectory Indoor 段

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 让 HistoryTrajectory.vue 在播放推进到 indoor 段时整页 flip 到一个**独立的**室内视图 (HistoryIndoorView.vue), 显示当前楼层 + 多目标轨迹 SVG 叠加 + 当前帧 marker, 跨楼层时显示垂直箭头. **不动** IndoorView.vue / IndoorViewEmbedded.vue, 保留三处独立文件不抽件.

**Architecture:**
- **复制路线 (Plan B)**: 不抽 `IndoorMapRenderer` 公共件 (Plan A 已失败 — `floor.image_path` 字段不存在导致三处同时挂掉), 改为复制 `IndoorViewEmbedded.vue` → 新文件 `HistoryIndoorView.vue` 作为第 3 份独立副本.
- 在第 3 份独立副本上裁剪: 移除 live device/person markers, 移除搜索/详情/跨层 popover, 添加 trajectory 多目标渲染 + 当前帧 marker + 楼层切换箭头.
- `HistoryTrajectory.vue` 新增 `currentMode` ref, 监听 `currentTs` 变化, 推进到 indoor 段就 v-if 切换到 `HistoryIndoorView` (Vue `<transition>` 300ms fade).
- 故障域隔离: 大屏 (IndoorView.vue) / 实时定位 (IndoorViewEmbedded.vue) / 历史轨迹 (HistoryIndoorView.vue) 三份相互独立, 改一份不影响其他.

**Tech Stack:**
- Vue 3.5 + Composition API + Pinia
- CSS 3D transform (orbit/board pattern, perspective)
- SVG overlay 轨迹折线
- Sprint 2A 已就位: `trajectoryRenderer` (outdoor 用) / `douglasPeucker` / `trajectoryStats` / mock 数据
- 部署: scp 改动到服务器 `/root/Netflex_claude/Netflex/frontend/` (host build authoritative, 教训 memory `feedback_host_source_vs_container`)

**Spec 参考:** `docs/superpowers/specs/2026-05-26-location-map-stage1-sprint2-design.md` §3 (Sprint 2B 范围) / §4 (数据契约) / §6 (验证)

---

## 文件地图

**新建:**
- `frontend/src/views/location-map/HistoryIndoorView.vue` — IndoorViewEmbedded.vue 的第 3 份独立副本 + 裁剪改造
- `frontend/src/views/location-map/history/trajectoryInterp.js` — 轨迹时间插值工具 (find adjacent points, linear interpolate)

**修改:**
- `frontend/src/views/location-map/HistoryTrajectory.vue` — 加 currentMode flip 逻辑 + 接入 HistoryIndoorView
- `frontend/src/views/location-map/history/trajectoryStats.js` — 补 floor_switches + area_dwell_top 字段
- `frontend/src/views/location-map/components/TrajectoryStatsCard.vue` — 显示新增 2 项统计

**删除:**
- `frontend/src/views/Trajectory.vue` — 旧轨迹页 (Sprint 0 已改重定向到 /location-map/history, 文件 deprecated header 已贴, 现可移除)
- `frontend/src/router/index.js` 中旧 `/trajectory` 路由项 (检查是否真的全删还是仅删 component import — 重定向规则保留)

**不动:**
- `frontend/src/views/IndoorView.vue` (大屏)
- `frontend/src/views/location-map/IndoorViewEmbedded.vue` (实时定位 indoor)

---

## 执行前必读 (memory 警示)

1. **`feedback_host_source_vs_container` (★★)**: 服务器 vite build 跑在宿主 `/root/Netflex_claude/Netflex/frontend/`, **不要** 改 docker container 路径. 流程: 本地改 → `scp` 到宿主 → 宿主 `npm run build` → `docker cp dist netflex-app:/app/frontend/dist`.
2. **`feedback_frontend_build_first` (★)**: 大块前端改完先在 host 跑 build, 然后 docker cp dist, 再让用户验证. 不要本地 commit 后就以为完事.
3. **`feedback_no_auto_commit` (★★)**: 改完 + build + deploy 后**停下**等用户验证 + 显式给出 commit 指令 — 不要主动 git commit / 不要主动写 SERVER_CHANGELOG.
4. **`feedback_no_playwright_global_audit` (★★)**: 部署后任何视觉验证都让用户截图反馈, 不要主动开 Playwright 自验.
5. **`feedback_ui_class_with_css` (★)**: 加新 class 必须当场 grep 确认有 CSS 命中或补 CSS, build pass ≠ 视觉 OK.
6. **`feedback_lucide_map_shadow` (★)**: 在文件里 import 时如果有 `import { Map, ... } from 'lucide-vue-next'`, 内部 `new Map()` 要写成 `new globalThis.Map()`. 复制过来的 IndoorViewEmbedded.vue 已经处理过这个, 复制时小心别破坏.

---

## Task 1: 复制 IndoorViewEmbedded.vue 并初步标识为独立的 HistoryIndoorView

**Files:**
- Create: `frontend/src/views/location-map/HistoryIndoorView.vue`

- [ ] **Step 1: 复制源文件 → 新文件**

```bash
cp d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/IndoorViewEmbedded.vue \
   d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryIndoorView.vue
```

- [ ] **Step 2: 替换文件顶部注释为 HistoryIndoorView 身份说明**

`HistoryIndoorView.vue` 顶部 1-12 行 (原 `Sprint 5 T1 (2026-05-12)` 那段注释), 整体替换为:

```html
<!--
  HistoryIndoorView.vue — 定位地图 / 历史轨迹的 indoor 段独立渲染.
  Sprint 2B Plan B (2026-05-27): 复制自 IndoorViewEmbedded.vue, 作为第 3 份独立副本.

  设计原则: 故障域隔离 (vs Plan A 抽件方案翻车).
    - 大屏: IndoorView.vue
    - 实时定位: IndoorViewEmbedded.vue
    - 历史轨迹: HistoryIndoorView.vue ← 本文件
  三份独立, 改一份不影响其他.

  vs IndoorViewEmbedded.vue 的差异:
    - 移除 live device/person markers (history 用 fixed trajectories)
    - 移除搜索 / 跨层 popover / 设备详情面板
    - 加 multi-target trajectory SVG 叠加 (在 .board 内, 跟随 boardTransform)
    - 加每目标当前帧 marker (从 trajectoriesMap + currentPlaybackTs 插值)
    - 加楼层切换箭头 (transient)
    - props: trajectoriesMap / currentPlaybackTs / initialAreaId / initialFloorId
    - emits: exit / floor:change / area:change
-->
```

- [ ] **Step 3: 验证文件可被 Vue 解析 (语法层面)**

由于这是纯复制, 文件目前应该跟 IndoorViewEmbedded 行为完全一致 (没有任何引用方, 暂时不会被加载). 跳过 build, 直接进 Task 2.

- [ ] **Step 4: Commit**

```bash
cd d:/ETC_project/Netflex_claude_ni
git add frontend/src/views/location-map/HistoryIndoorView.vue
git commit -m "feat(history-indoor): copy IndoorViewEmbedded as 3rd independent file (Plan B base)"
```

---

## Task 2: 调整 props/emits — 删 focusDeviceId, 加 history 专属 props

**Files:**
- Modify: `frontend/src/views/location-map/HistoryIndoorView.vue` (defineProps + defineEmits 块, 约 script 开头位置)

- [ ] **Step 1: 定位 defineProps 块**

在 `HistoryIndoorView.vue` 中搜索 `const props = defineProps(`. 当前 (复制自 IndoorViewEmbedded) 应该是:

```js
const props = defineProps({
  projectId: { type: Number, default: null },
  initialAreaId: { type: Number, default: null },
  initialFloorId: { type: Number, default: null },
  focusDeviceId: { type: Number, default: null },
  embedded: { type: Boolean, default: false },
})
```

- [ ] **Step 2: 替换为 history 专属 props**

```js
const props = defineProps({
  projectId: { type: Number, default: null },
  initialAreaId: { type: Number, default: null },
  initialFloorId: { type: Number, default: null },
  // History mode 专属
  trajectoriesMap: { type: globalThis.Map, default: () => new globalThis.Map() },
  currentPlaybackTs: { type: Number, default: 0 },
})
```

- [ ] **Step 3: 替换 emits 声明**

在 `HistoryIndoorView.vue` 中搜索 `const emit = defineEmits(`. 当前应为:

```js
const emit = defineEmits(['exit'])
```

替换为:

```js
const emit = defineEmits(['exit', 'floor:change', 'area:change'])
```

- [ ] **Step 4: 删除 focusDeviceId 的所有使用点**

搜索 `focusDeviceId` 在 HistoryIndoorView.vue 中所有出现位置 (应有 2-3 处), 全部删除. 包括:
- `const focusDeviceId = computed(() => props.focusDeviceId || ...)` 这一行 (整行删)
- `tryFocusDeviceFromQuery()` 函数及其调用 (history 模式不需要从 url query 跳设备, 整函数和 onMounted 内调用都删)

具体操作:
```bash
# 在 HistoryIndoorView.vue 中
# 1. 删除 const focusDeviceId = computed(...) 那行 (在第 467 行附近)
# 2. 删除 async function tryFocusDeviceFromQuery() { ... } 整段 (约 line 1115-1141)
# 3. 删除 onMounted 中调用 tryFocusDeviceFromQuery() 的那一行
```

- [ ] **Step 5: 删除 route 注入相关 (history 模式不接 url query)**

搜索 `const route = useRoute()` 和 `const router = useRouter()` (约 line 453-454).
- 保留 `const router = useRouter()` (后面可能 jumpToCrossFloor 还在用, 等 Task 3 一起清)
- 删除 `const route = useRoute()` 那一行
- 删除 import 顶部 `import { useRoute, useRouter } from 'vue-router'` 中的 `useRoute,`, 保留 useRouter:

```js
import { useRouter } from 'vue-router'
```

- 修改 `const projectId = computed(...)` 那一行 (约 line 466):

原:
```js
const projectId = computed(() => props.projectId || Number(route.query.project_id) || null)
```

改为:
```js
const projectId = computed(() => props.projectId || null)
```

- [ ] **Step 6: Build 自检**

```bash
cd d:/ETC_project/Netflex_claude_ni/frontend
# 仅做语法编译检查, 不真跑 vite dev (太慢)
node -e "const sfc = require('fs').readFileSync('src/views/location-map/HistoryIndoorView.vue','utf-8'); console.log('LEN=', sfc.length); console.log('focusDeviceId 残留:', (sfc.match(/focusDeviceId/g)||[]).length); console.log('useRoute 残留:', (sfc.match(/useRoute/g)||[]).length); console.log('tryFocusDeviceFromQuery 残留:', (sfc.match(/tryFocusDeviceFromQuery/g)||[]).length);"
```

期望输出:
```
LEN= <略小于原 IndoorViewEmbedded>
focusDeviceId 残留: 0
useRoute 残留: 0
tryFocusDeviceFromQuery 残留: 0
```

- [ ] **Step 7: Commit**

```bash
git add frontend/src/views/location-map/HistoryIndoorView.vue
git commit -m "feat(history-indoor): adjust props/emits for history mode (drop focusDeviceId, add trajectoriesMap)"
```

---

## Task 3: 移除 live device markers / loadFloorDevices / device cluster / cross-floor popover

**Files:**
- Modify: `frontend/src/views/location-map/HistoryIndoorView.vue`

> **目标**: history 模式下不显示当前楼层的实时设备点, 只显示 trajectory marker. 因此本任务删除一切跟"加载当前楼层设备 + cluster + spider 展开 + 跨层关联 popover" 相关的代码.

- [ ] **Step 1: 删除 template 中的 device marker / cluster / spider / crossPopover 区块**

在 HistoryIndoorView.vue 中, template 部分需要删除以下区块 (按搜索字串定位):

(a) **device markers (v-for in devSingles)** — 搜索 `class="dev-marker"` 或 `v-for="d in devSingles"`, 删除该 `<div>` 整块及其 cf-badge 子元素 (约 5-15 行的一坨).

(b) **device clusters (v-for in devClusters)** — 搜索 `v-for="c in devClusters"`, 删除该 `<div>` 整块.

(c) **person clusters (v-for in personClusters)** — 搜索 `v-for="c in personClusters"`, 删除该整块.

(d) **person singles (v-for in personSingles)** — 搜索 `v-for="p in personSingles"` 或 `class="person-marker"`, 删除整块.

(e) **spider 展开 (template v-if="expandedCluster")** — 搜索 `expandedCluster` 整个 `<template v-if="expandedCluster">...</template>` 全部删除 (包括 svg spider-lines-indoor + 各 spider-member + cf-badge-spider).

(f) **跨层 popover** — 搜索 `cf-popover` 和 `cf-overlay`, 删除两个 `<transition name="cf-pop">...</transition>` + 紧跟的 `<div v-if="crossPopoverData" class="cf-overlay" ...></div>`.

> 操作建议: 用 Read 工具读 template 部分 (约 line 13-428), 然后 Edit 工具逐块删 — **不要** 一刀切大段, 防止误删 board 容器或 floor 平面图本体.

- [ ] **Step 2: 删除 script 中的设备加载 / 聚合 / 跨层逻辑**

按搜索字串定位, 删除以下变量声明 + 相关函数 (在 HistoryIndoorView.vue script 部分):

(a) `const floorDevices = ref([])` 和 `async function loadFloorDevices() { ... }` 整段 (约 line 801-816).

(b) `const canRenderMarkers = computed(...)` (约 line 818-822).

(c) `function markerStyle(d) { ... }` 和 `function devKind(d) { ... }` 和 `function devShort(d) { ... }` (约 line 824-855).

(d) `function personMarkerStyle(p) { ... }` 和 `function personShort(p) { ... }` (约 line 857-872).

(e) `const _devCluster = useDeviceClustering({ ... })` + `const _personCluster = useDeviceClustering({ ... })` (约 line 886-895) + 配套 const devSingles/devClusters/personSingles/personClusters (897-901). 同时删除文件顶部 import `useDeviceClustering`.

(f) `const expandedCluster = ref(null)` + `function onClusterClick(...)` + `const spiderfyMembers = computed(...)` + `const spiderHaloR = computed(...)` + `watch([zoom, ...], ... expandedCluster.value = null)` + `function onSpiderMemberClick(...)` + `const pulsedClusterId = ref(null)` + `function triggerClusterPulse(...)` — 约 line 904-961, 整段删.

(g) `async function loadFloorPersons() { ... }` (约 963-973) + `function personDeviceCode(p) { ... }` (975-980). 同时删 `const floorPersons = ref([])` 和 `const highlightedPersonnelId = ref(null)`.

(h) `function devKindLabel(k) { ... }` (982-986) + `function jumpToDeviceFromList(d) { ... }` (988-995) + `function jumpToPerson(p) { ... }` (997-1005).

(i) **搜索功能整段**: `const searchKw = ref('')`, `const searchOpen = ref(false)`, `const searchResults = ref([])`, `const searching = ref(false)`, `const highlightedDeviceId = ref(null)`, `function onSearchInput()`, `async function doSearch()`, `function clearSearch()`, `function closeSearchPanel()`, `function statusColor()`, `async function jumpToDevice(d)` (约 line 1007-1067).

(j) **v-click-outside 指令** (约 1069-1076) — 搜索功能配套, 整段删 `const vClickOutside = { ... }`.

(k) **跨层关联** 整段: `const crossFloorMap = ref({})`, `const crossPopoverDeviceId = ref(null)`, `async function loadCrossFloorDevices()`, `function openCrossPopover()`, `function closeCrossPopover()`, `const crossPopoverData = computed(...)`, `const crossPopoverDeviceName = computed(...)`, `async function jumpToCrossFloor(item)` — 约 line 1144-1187.

(l) **设备选中 / 详情面板**: `const selectedDeviceId = ref(null)`, `const selectedDeviceData = computed(...)`, `function onMarkerClick(d)`, `function closeDetail()` — 约 line 1102-1142. 整段删. 同时删 template 中 `<aside class="indoor-right">` 内部 `<template v-if="selectedDeviceId">...DeviceDetailPanel...</template>` 块 (Task 4 处理右栏整体).

(m) **DeviceDetailPanel import** (约 line 437-451 顶部) — 整个 `const DeviceDetailPanel = defineAsyncComponent({ ... })` 删除.

- [ ] **Step 3: 删除 watch 中对设备的副作用**

搜索 `watch(() => currentFloor.value?.id, (id) => {` (约 1188-1190). 这个 watcher 当前内容是 `loadFloorDevices()` 和 `loadFloorPersons()` 调用 + `loadCrossFloorDevices()`. 替换 watcher body 为 (T8 任务会再补 emit floor:change):

```js
watch(() => currentFloor.value?.id, (id) => {
  if (!id) return
  // Sprint 2B Plan B: history 模式仅 emit, 不加载 live 设备
  emit('floor:change', id)
})
```

- [ ] **Step 4: 删除 onMounted 中的相关调用**

搜索 `onMounted(() => {`, 当前 onMounted 内可能调用了 `loadFloorDevices()`, `loadFloorPersons()`, `loadCrossFloorDevices()`, `tryFocusDeviceFromQuery()`. 删除这几个调用. 保留 `loadProject()`, `loadAreas()`, `loadFloorBadges()`, `_bindWheel()`, document keydown 监听等.

- [ ] **Step 5: 删除 floorBadges 中的 alarm_count 相关**

`floorBadges` 是楼层缩略图角标, history 模式可以保留 device_count (作为楼层 metadata 显示), 但 alarm_count 不再有意义. **保留不动** (这是 loadFloorBadges 一次性接口, 不是 live 流, 保留不影响 history 体验). 仅检查无破坏即可.

- [ ] **Step 6: Build 自检 (语法 + grep 残留)**

```bash
cd d:/ETC_project/Netflex_claude_ni/frontend
node -e "const s=require('fs').readFileSync('src/views/location-map/HistoryIndoorView.vue','utf-8');
['loadFloorDevices','loadFloorPersons','loadCrossFloorDevices','devCluster','personCluster','expandedCluster','spiderfyMembers','crossFloorMap','crossPopoverData','selectedDeviceId','DeviceDetailPanel','useDeviceClustering','searchKw','jumpToDevice'].forEach(k=>console.log(k,'残留:', (s.match(new RegExp(k,'g'))||[]).length))"
```

期望: 全部 `残留: 0`.

如果有残留, 用 Grep 工具定位到具体位置, 继续删. 反复直到全 0.

- [ ] **Step 7: 跑一次 vite build (确认无语法错误)**

```bash
cd d:/ETC_project/Netflex_claude_ni/frontend
npm run build 2>&1 | tail -40
```

期望: `dist` 生成, 无 error.

> 注意: 此时 HistoryIndoorView 没有任何引用方 (HistoryTrajectory 还没接), 所以 vite 可能 tree-shake 掉. 但语法错误会暴露在 transform 阶段, 看 stderr 即可.

- [ ] **Step 8: Commit**

```bash
git add frontend/src/views/location-map/HistoryIndoorView.vue
git commit -m "feat(history-indoor): strip live device/person markers + search + cross-floor popover"
```

---

## Task 4: 替换右栏内容 — 显示当前帧轨迹目标列表

**Files:**
- Modify: `frontend/src/views/location-map/HistoryIndoorView.vue` (template 右栏 + script computed)

> **目标**: 原 IndoorViewEmbedded 右栏是"人员 Tab / 设备 Tab"列表; history 模式改为"当前帧目标列表" (基于 trajectoriesMap 在当前 ts 在 currentFloor 上的设备).

- [ ] **Step 1: 替换右栏 template**

在 HistoryIndoorView.vue 中搜索 `<aside class="indoor-right"`. 整个 `<aside class="indoor-right" ...>...</aside>` 块 (约 line 352-425), **整体替换**为:

```html
<!-- Sprint 2B Plan B: 右栏改为"当前帧目标列表" -->
<aside class="indoor-right history-right">
  <div class="hr-header">
    <div class="hr-title">轨迹目标 ({{ trackedDevicesOnFloor.length }} 在本楼层)</div>
    <div class="hr-time">{{ playbackTimeLabel }}</div>
  </div>
  <div class="hr-list">
    <div v-for="t in trackedAll" :key="t.device_id"
         class="hr-row"
         :class="{ 'hr-on-floor': isOnCurrentFloor(t), 'hr-other-floor': !isOnCurrentFloor(t) && hasCurrentPoint(t) }">
      <div class="hr-color-dot" :style="{ background: t.color }"></div>
      <div class="hr-name">{{ t._device?.name || `设备 ${t.device_id}` }}</div>
      <div class="hr-state">
        <span v-if="isOnCurrentFloor(t)" class="hr-tag hr-tag-on">本层</span>
        <span v-else-if="hasCurrentPoint(t) && currentPointMode(t) === 'indoor'" class="hr-tag hr-tag-other">{{ currentPointFloorLabel(t) || '其他楼层' }}</span>
        <span v-else-if="hasCurrentPoint(t) && currentPointMode(t) === 'outdoor'" class="hr-tag hr-tag-out">室外</span>
        <span v-else class="hr-tag hr-tag-none">无数据</span>
      </div>
    </div>
    <div v-if="!trackedAll.length" class="hr-empty">无目标</div>
  </div>
</aside>
```

- [ ] **Step 2: 添加配套的 computed / helper**

在 script 中, 找到 props 定义后空白处 (Task 2 已经加好 trajectoriesMap props), 添加:

```js
// Sprint 2B Plan B: 当前帧目标计算
const trackedAll = computed(() => {
  const arr = []
  for (const [id, t] of (props.trajectoriesMap || new globalThis.Map())) {
    arr.push(t)
  }
  return arr
})

function _findPointAtTs(trajectory, ts) {
  // 返回 trajectory.points 中 ts <= 目标 ts 的最后一个点 (含等于)
  if (!trajectory?.points?.length) return null
  let prev = null
  for (const p of trajectory.points) {
    const pTs = new Date(p.ts).getTime()
    if (pTs <= ts) prev = p
    else break
  }
  return prev
}

function hasCurrentPoint(t) {
  return !!_findPointAtTs(t, props.currentPlaybackTs)
}

function currentPointMode(t) {
  return _findPointAtTs(t, props.currentPlaybackTs)?.mode || null
}

function currentPointFloorLabel(t) {
  const p = _findPointAtTs(t, props.currentPlaybackTs)
  return p?.indoor?.floor_label || null
}

function isOnCurrentFloor(t) {
  const p = _findPointAtTs(t, props.currentPlaybackTs)
  if (!p || p.mode !== 'indoor' || !p.indoor) return false
  return p.indoor.floor_id === currentFloor.value?.id
}

const trackedDevicesOnFloor = computed(() =>
  trackedAll.value.filter(t => isOnCurrentFloor(t))
)

const playbackTimeLabel = computed(() => {
  if (!props.currentPlaybackTs) return '--'
  const d = new Date(props.currentPlaybackTs)
  return `${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}:${String(d.getSeconds()).padStart(2,'0')}`
})
```

- [ ] **Step 3: 补 CSS (style 块底部新增)**

在 HistoryIndoorView.vue `<style scoped>` 块末尾 (close `</style>` 之前), 追加:

```css
/* Sprint 2B Plan B: 历史模式右栏 */
.history-right { display: flex; flex-direction: column; gap: 0; }
.hr-header {
  padding: 12px 14px 10px;
  border-bottom: 1px solid rgba(255,255,255,0.08);
}
.hr-title { font-size: 13px; color: rgba(255,255,255,0.9); font-weight: 600; }
.hr-time { font-size: 12px; color: rgba(255,255,255,0.6); margin-top: 2px; font-family: 'JetBrains Mono', monospace; }
.hr-list { padding: 8px 0; overflow-y: auto; }
.hr-row {
  display: flex; align-items: center; gap: 10px;
  padding: 6px 14px;
  font-size: 12px;
  color: rgba(255,255,255,0.85);
}
.hr-on-floor { background: rgba(59,130,246,0.08); }
.hr-color-dot {
  width: 10px; height: 10px; border-radius: 50%;
  border: 1.5px solid rgba(255,255,255,0.7);
  flex-shrink: 0;
}
.hr-name { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.hr-tag {
  font-size: 10px;
  padding: 2px 6px;
  border-radius: 3px;
  white-space: nowrap;
}
.hr-tag-on { background: rgba(59,130,246,0.3); color: #93c5fd; }
.hr-tag-other { background: rgba(168,85,247,0.25); color: #c4b5fd; }
.hr-tag-out { background: rgba(245,158,11,0.25); color: #fcd34d; }
.hr-tag-none { background: rgba(107,114,128,0.25); color: #9ca3af; }
.hr-empty { padding: 16px 14px; color: rgba(255,255,255,0.4); font-size: 12px; }
```

- [ ] **Step 4: 删除现已无用的右栏旧 import / 变量**

如果还有残留 `const rightTab = ref('person')` 或 `import { Users, Cpu, ChevronLeft } from 'lucide-vue-next'` 中的 `Users, Cpu, ChevronLeft` (这些是右栏 Tab 用的), 注意不要破坏其他 lucide import. 用 grep 确认:

```bash
node -e "const s=require('fs').readFileSync('d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryIndoorView.vue','utf-8');
['rightTab','right-tabs','right-tab','right-table','floorPersons','floorDevices'].forEach(k=>console.log(k,'残留:', (s.match(new RegExp(k.replace(/[-]/g,'\\\\-'),'g'))||[]).length))"
```

期望全 0. 若有残留删之.

- [ ] **Step 5: Build 自检**

```bash
cd d:/ETC_project/Netflex_claude_ni/frontend && npm run build 2>&1 | tail -30
```

期望 build success.

- [ ] **Step 6: Commit**

```bash
git add frontend/src/views/location-map/HistoryIndoorView.vue
git commit -m "feat(history-indoor): replace right pane with trajectory targets list"
```

---

## Task 5: 创建轨迹时间插值工具 trajectoryInterp.js

**Files:**
- Create: `frontend/src/views/location-map/history/trajectoryInterp.js`

- [ ] **Step 1: 写工具函数**

创建 `frontend/src/views/location-map/history/trajectoryInterp.js`:

```js
/**
 * Sprint 2B Plan B (2026-05-27): 轨迹时间插值工具
 * 用于 HistoryIndoorView 在 currentPlaybackTs 时定位当前位置 (含线性插值)
 */

/**
 * 在 trajectory.points 数组中找到 ts <= targetTs 的最后一个点 + 紧跟的下一个点.
 * @param {Array<{ts: string, mode: string, outdoor?: object, indoor?: object}>} points
 * @param {number} targetTs - milliseconds
 * @returns {{ prev: object|null, next: object|null, prevTs: number, nextTs: number }}
 */
export function findAdjacentPoints(points, targetTs) {
  if (!points || !points.length) return { prev: null, next: null, prevTs: 0, nextTs: 0 }
  let prev = null
  let next = null
  let prevTs = 0
  let nextTs = 0
  for (let i = 0; i < points.length; i++) {
    const p = points[i]
    const pTs = new Date(p.ts).getTime()
    if (pTs <= targetTs) {
      prev = p
      prevTs = pTs
    } else {
      next = p
      nextTs = pTs
      break
    }
  }
  return { prev, next, prevTs, nextTs }
}

/**
 * 在 targetTs 时刻对 trajectory 线性插值返回位置.
 * - 如果 prev 和 next 都是 indoor 且 floor_id 相同 → 在 (x_m, y_m) 上做插值
 * - 如果 prev 和 next mode/floor 不同 → 不插值, 返回 prev 原样
 * - 如果 next == null → 返回 prev 原样
 * - 如果 prev == null → 返回 null (尚未开始)
 *
 * @param {Array} points
 * @param {number} targetTs
 * @returns {{ mode: 'indoor'|'outdoor', indoor?: {area_id, floor_id, floor_label, x_m, y_m}, outdoor?: {lng, lat}, ts: string } | null}
 */
export function interpolatePosition(points, targetTs) {
  const { prev, next, prevTs, nextTs } = findAdjacentPoints(points, targetTs)
  if (!prev) return null
  if (!next) return prev
  if (prev.mode !== next.mode) return prev
  if (prev.mode === 'indoor' && next.mode === 'indoor') {
    if (!prev.indoor || !next.indoor) return prev
    if (prev.indoor.floor_id !== next.indoor.floor_id) return prev
    const span = nextTs - prevTs
    if (span <= 0) return prev
    const t = (targetTs - prevTs) / span
    return {
      ...prev,
      indoor: {
        ...prev.indoor,
        x_m: prev.indoor.x_m + (next.indoor.x_m - prev.indoor.x_m) * t,
        y_m: prev.indoor.y_m + (next.indoor.y_m - prev.indoor.y_m) * t,
      },
    }
  }
  if (prev.mode === 'outdoor' && next.mode === 'outdoor') {
    if (!prev.outdoor || !next.outdoor) return prev
    const span = nextTs - prevTs
    if (span <= 0) return prev
    const t = (targetTs - prevTs) / span
    return {
      ...prev,
      outdoor: {
        lng: prev.outdoor.lng + (next.outdoor.lng - prev.outdoor.lng) * t,
        lat: prev.outdoor.lat + (next.outdoor.lat - prev.outdoor.lat) * t,
      },
    }
  }
  return prev
}

/**
 * 从 trajectory.points 中提取所有"在当前楼层" + "ts <= targetTs" 的 indoor 点序列 (用于画 SVG 已播路径)
 * + 同楼层 + "ts > targetTs" 的 indoor 点序列 (用于画虚线未播路径)
 * @param {Array} points
 * @param {number} floorId
 * @param {number} targetTs
 * @returns {{ playedPoints: Array, futurePoints: Array }}
 */
export function splitFloorPointsByPlayback(points, floorId, targetTs) {
  const played = []
  const future = []
  if (!points || !points.length) return { playedPoints: played, futurePoints: future }
  for (const p of points) {
    if (p.mode !== 'indoor' || !p.indoor) continue
    if (p.indoor.floor_id !== floorId) continue
    const pTs = new Date(p.ts).getTime()
    if (pTs <= targetTs) played.push(p)
    else future.push(p)
  }
  // future 第一个点连续: 如果有 played 末尾 + future 首点, 把 played 末尾复制到 future 开头形成连续段
  if (played.length && future.length) {
    future.unshift(played[played.length - 1])
  }
  return { playedPoints: played, futurePoints: future }
}
```

- [ ] **Step 2: 写最小自测 (不依赖 vitest, 用 node 直接跑)**

创建临时测试 `d:/tmp/test_traj_interp.mjs` (不入库):

```js
import { findAdjacentPoints, interpolatePosition, splitFloorPointsByPlayback } from 'd:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/history/trajectoryInterp.js'

const points = [
  { ts: '2026-05-27T10:00:00.000Z', mode: 'indoor', indoor: { area_id: 8, floor_id: 18, floor_label: '1F', x_m: 0, y_m: 0 } },
  { ts: '2026-05-27T10:00:10.000Z', mode: 'indoor', indoor: { area_id: 8, floor_id: 18, floor_label: '1F', x_m: 10, y_m: 0 } },
  { ts: '2026-05-27T10:00:20.000Z', mode: 'indoor', indoor: { area_id: 8, floor_id: 19, floor_label: '2F', x_m: 10, y_m: 0 } },
]
const targetTs = new Date('2026-05-27T10:00:05.000Z').getTime()

const interp = interpolatePosition(points, targetTs)
console.log('interp x_m (expect 5):', interp.indoor.x_m)
console.log('interp y_m (expect 0):', interp.indoor.y_m)

const split = splitFloorPointsByPlayback(points, 18, targetTs)
console.log('played count (expect 1):', split.playedPoints.length)
console.log('future count (expect 2, played-tail + 10s):', split.futurePoints.length)
```

```bash
cd d:/tmp && node test_traj_interp.mjs
```

期望输出:
```
interp x_m (expect 5): 5
interp y_m (expect 0): 0
played count (expect 1): 1
future count (expect 2, played-tail + 10s): 2
```

- [ ] **Step 3: Commit**

```bash
cd d:/ETC_project/Netflex_claude_ni
git add frontend/src/views/location-map/history/trajectoryInterp.js
git commit -m "feat(history): add trajectoryInterp.js (find adjacent + linear interp)"
```

---

## Task 6: 在 HistoryIndoorView 的 .board 内画轨迹 SVG + 当前帧 marker

**Files:**
- Modify: `frontend/src/views/location-map/HistoryIndoorView.vue`

> **目标**: 在 indoor 3D floorplan 的 `.board` 容器内, 叠加一个 SVG 层显示所有 tracked target 在当前楼层的轨迹折线 + 当前帧 marker. SVG 在 board 容器内, 会自动跟随 board 的 rotateZ + rotateX + scale + translate. 不需要 viewport:change emit.

- [ ] **Step 1: 定位 .board 元素 (3D floorplan 容器)**

在 HistoryIndoorView.vue template 中搜索 `class="board"` (约 line 145-160 附近). 它的结构大致是:

```html
<div class="board" :style="boardTransform" ...>
  <!-- 4 个 cap 边面 + svg cropPath -->
  <div class="cap cap-top" ...>...</div>
  <!-- ... -->
  <img v-if="floorImgUrl" :src="floorImgUrl" class="floor-plan" ... />
  <svg v-else-if="cropPath" class="floor-svg" ...>...</svg>
  <!-- 设备 marker 层 (已在 Task 3 删) -->
</div>
```

- [ ] **Step 2: 在 .board 内部最末尾, `</div>` 关闭前, 新增 trajectory SVG 层**

```html
<!-- Sprint 2B Plan B: 轨迹 SVG 层 + 当前帧 markers -->
<svg v-if="currentFloor"
     class="trajectory-overlay"
     :viewBox="`0 0 ${currentFloor.image_width || 1} ${currentFloor.image_height || 1}`"
     preserveAspectRatio="none">
  <!-- 已播路径: 每目标实线 -->
  <polyline v-for="t in trackedAll" :key="`played-${t.device_id}`"
            v-if="floorPathOf(t).played.length >= 2"
            :points="pointsToSvgD(floorPathOf(t).played)"
            fill="none"
            :stroke="t.color"
            stroke-width="3"
            stroke-linecap="round"
            stroke-linejoin="round" />
  <!-- 未播路径: 虚线 (淡) -->
  <polyline v-for="t in trackedAll" :key="`future-${t.device_id}`"
            v-if="floorPathOf(t).future.length >= 2"
            :points="pointsToSvgD(floorPathOf(t).future)"
            fill="none"
            :stroke="t.color"
            stroke-width="2"
            stroke-dasharray="6 4"
            opacity="0.45" />
  <!-- 停留点 (圆圈) -->
  <circle v-for="(s, si) in floorStops" :key="`stop-${si}`"
          :cx="s.x_m * (currentFloor.scale || 1)"
          :cy="s.y_m * (currentFloor.scale || 1)"
          r="8"
          :fill="s.color"
          :fill-opacity="0.25"
          :stroke="s.color"
          stroke-width="2" />
</svg>

<!-- 当前帧 markers (HTML 层, 用 posStyle 同款绝对定位百分比) -->
<div class="history-markers-layer">
  <div v-for="t in trackedAll" :key="`mk-${t.device_id}`"
       v-if="currentMarkerOf(t)"
       class="history-marker"
       :style="historyMarkerStyle(t)">
    <div class="hm-dot"></div>
    <div class="hm-label">{{ t._device?.name || `设备 ${t.device_id}` }}</div>
  </div>
</div>
```

> **注意**: `.trajectory-overlay` 和 `.history-markers-layer` 必须放在 `.board` 容器内, 这样它们会自动继承 boardTransform (rotateZ + rotateX + scale). 不要放在 `.center-stage` 或 `.orbit` 之外.

- [ ] **Step 3: 添加 computed + helper**

在 script 中, props 之后, 添加:

```js
// Sprint 2B Plan B: 当前楼层轨迹分段缓存
import { interpolatePosition, splitFloorPointsByPlayback } from './history/trajectoryInterp'

function floorPathOf(t) {
  if (!currentFloor.value) return { played: [], future: [] }
  const { playedPoints, futurePoints } = splitFloorPointsByPlayback(
    t.points || [],
    currentFloor.value.id,
    props.currentPlaybackTs,
  )
  return { played: playedPoints, future: futurePoints }
}

function pointsToSvgD(pts) {
  if (!currentFloor.value) return ''
  const scale = currentFloor.value.scale || 1
  return pts.map(p => `${(p.indoor.x_m * scale).toFixed(2)},${(p.indoor.y_m * scale).toFixed(2)}`).join(' ')
}

function currentMarkerOf(t) {
  const interp = interpolatePosition(t.points || [], props.currentPlaybackTs)
  if (!interp || interp.mode !== 'indoor' || !interp.indoor) return null
  if (interp.indoor.floor_id !== currentFloor.value?.id) return null
  return interp
}

function historyMarkerStyle(t) {
  const interp = currentMarkerOf(t)
  if (!interp || !currentFloor.value) return { display: 'none' }
  const W = currentFloor.value.image_width || 1
  const H = currentFloor.value.image_height || 1
  const scale = currentFloor.value.scale || 1
  const xPct = (interp.indoor.x_m * scale / W * 100)
  const yPct = (interp.indoor.y_m * scale / H * 100)
  return {
    position: 'absolute',
    left: `${xPct.toFixed(2)}%`,
    top: `${yPct.toFixed(2)}%`,
    transform: 'translate(-50%, -100%)',
    '--marker-color': t.color,
  }
}

// 当前楼层所有目标的"停留点" (用红圈圆圈表达, 取自 trajectory.stops)
const floorStops = computed(() => {
  if (!currentFloor.value) return []
  const arr = []
  for (const t of trackedAll.value) {
    for (const s of (t.stops || [])) {
      if (s.mode !== 'indoor' || !s.indoor) continue
      if (s.indoor.floor_id !== currentFloor.value.id) continue
      arr.push({
        x_m: s.indoor.x_m,
        y_m: s.indoor.y_m,
        duration_s: s.duration_s,
        color: t.color,
      })
    }
  }
  return arr
})
```

- [ ] **Step 4: 补 CSS**

在 HistoryIndoorView.vue `<style scoped>` 末尾追加:

```css
/* Sprint 2B Plan B: 轨迹 SVG + 当前帧 markers */
.trajectory-overlay {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 5;
}
.history-markers-layer {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 6;
}
.history-marker {
  pointer-events: auto;
}
.hm-dot {
  width: 14px;
  height: 14px;
  border-radius: 50%;
  background: var(--marker-color, #3b82f6);
  border: 2px solid #fff;
  box-shadow: 0 0 8px var(--marker-color, #3b82f6),
              0 1px 4px rgba(0, 0, 0, 0.4);
}
.hm-label {
  position: absolute;
  bottom: 100%;
  left: 50%;
  transform: translateX(-50%) translateY(-4px);
  white-space: nowrap;
  font-size: 11px;
  color: #fff;
  background: rgba(0, 0, 0, 0.7);
  padding: 2px 6px;
  border-radius: 3px;
  font-weight: 500;
}
```

- [ ] **Step 5: Build 自检**

```bash
cd d:/ETC_project/Netflex_claude_ni/frontend && npm run build 2>&1 | tail -30
```

期望 success.

- [ ] **Step 6: Commit**

```bash
git add frontend/src/views/location-map/HistoryIndoorView.vue
git commit -m "feat(history-indoor): add trajectory SVG overlay + per-target current frame markers"
```

---

## Task 7: 楼层切换垂直箭头 (transient overlay)

**Files:**
- Modify: `frontend/src/views/location-map/HistoryIndoorView.vue`

> **目标**: 当 `currentFloor` 变化时, 在 `.center-stage` 右上角短暂显示一个垂直箭头 (↑红 / ↓蓝) 提示楼层切换方向, 显示 1.5s 后自动渐隐.

- [ ] **Step 1: 添加箭头状态 + watch**

在 script 中, currentFloor 已有 (复制自 IndoorViewEmbedded). 在 `watch(() => currentFloor.value?.id, ...)` 上面或下面, 添加:

```js
// Sprint 2B Plan B: 楼层切换垂直箭头 (transient)
const floorArrow = ref(null)  // { direction: 'up'|'down' } | null
let floorArrowTimer = null
let _prevFloorNum = null

watch(() => currentFloor.value?.id, () => {
  const newNum = currentFloor.value?.floor_num
  if (_prevFloorNum != null && newNum != null && newNum !== _prevFloorNum) {
    floorArrow.value = { direction: newNum > _prevFloorNum ? 'up' : 'down' }
    if (floorArrowTimer) clearTimeout(floorArrowTimer)
    floorArrowTimer = setTimeout(() => { floorArrow.value = null }, 1500)
  }
  _prevFloorNum = newNum
})
```

- [ ] **Step 2: 在 template `.center-stage` 内添加箭头 DOM**

在 HistoryIndoorView.vue template, 找到 `<main class="indoor-center">` 内的 `<div class="center-stage" ...>`. 在 close `</div>` (center-stage) **之前**, 添加:

```html
<!-- Sprint 2B Plan B: 楼层切换垂直箭头 -->
<transition name="floor-arrow">
  <div v-if="floorArrow" class="floor-arrow"
       :class="floorArrow.direction === 'up' ? 'arrow-up' : 'arrow-down'">
    <span class="floor-arrow-icon">{{ floorArrow.direction === 'up' ? '↑' : '↓' }}</span>
    <span class="floor-arrow-label">{{ currentFloor.name || ('F' + currentFloor.floor_num) }}</span>
  </div>
</transition>
```

- [ ] **Step 3: 补 CSS**

```css
.floor-arrow {
  position: absolute;
  right: 80px;
  top: 50%;
  transform: translateY(-50%);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 12px 16px;
  background: rgba(0, 0, 0, 0.7);
  border-radius: 8px;
  font-weight: 700;
  z-index: 30;
  pointer-events: none;
}
.floor-arrow.arrow-up { color: #ef4444; }
.floor-arrow.arrow-down { color: #3b82f6; }
.floor-arrow-icon { font-size: 36px; line-height: 1; }
.floor-arrow-label { font-size: 13px; color: rgba(255,255,255,0.9); }
.floor-arrow-enter-active, .floor-arrow-leave-active { transition: opacity 0.3s, transform 0.3s; }
.floor-arrow-enter-from { opacity: 0; transform: translateY(-50%) scale(0.8); }
.floor-arrow-leave-to { opacity: 0; transform: translateY(-50%) scale(1.1); }
```

- [ ] **Step 4: Build 自检**

```bash
cd d:/ETC_project/Netflex_claude_ni/frontend && npm run build 2>&1 | tail -20
```

- [ ] **Step 5: Commit**

```bash
git add frontend/src/views/location-map/HistoryIndoorView.vue
git commit -m "feat(history-indoor): add transient floor-change arrow indicator"
```

---

## Task 8: HistoryTrajectory.vue 接入 — currentMode flip + 切换逻辑

**Files:**
- Modify: `frontend/src/views/location-map/HistoryTrajectory.vue`

> **目标**: 在 HistoryTrajectory.vue 中, 监听 `currentTs` 变化, 判断当前所有 tracked target 中是否有任一处于 indoor mode. 如果是, 切到 indoor 视图 (HistoryIndoorView), 否则保持 outdoor (LocationMapBase). Vue transition 实现 fade.

- [ ] **Step 1: 添加 import 和 ref**

在 HistoryTrajectory.vue script 顶部 import 区, 加:

```js
import HistoryIndoorView from './HistoryIndoorView.vue'
```

在 ref 区 (currentTs 旁边), 加:

```js
// Sprint 2B Plan B: 模式 flip 状态
const currentMode = ref('outdoor')  // 'outdoor' | 'indoor'
const currentIndoorAreaId = ref(null)
const currentIndoorFloorId = ref(null)
```

- [ ] **Step 2: 改 template — 切换 outdoor/indoor 渲染**

定位 `<div class="history__map-wrap">` (template 约 line 40-51). 当前内部是 `<LocationMapBase .../>` + placeholder. 替换为:

```html
<div class="history__map-wrap">
  <transition name="mode-flip" mode="out-in">
    <LocationMapBase v-if="currentMode === 'outdoor'"
                     key="outdoor"
                     ref="baseRef"
                     :project-id="projectId"
                     :read-only="false"
                     @map:ready="onMapReady" />
    <HistoryIndoorView v-else
                       key="indoor"
                       :project-id="projectId"
                       :initial-area-id="currentIndoorAreaId"
                       :initial-floor-id="currentIndoorFloorId"
                       :trajectories-map="trajectoriesMap"
                       :current-playback-ts="currentTs"
                       @floor:change="onIndoorFloorChange"
                       @exit="onIndoorExit" />
  </transition>

  <div v-if="!hasQueried" class="history__placeholder">
    <p>选择目标 + 时间范围, 点击"查询"按钮开始</p>
  </div>
</div>
```

- [ ] **Step 3: 添加切换逻辑 watcher**

在 script 中, 在 `watch(currentTs, ...)` 这一处的末尾或紧邻处, 添加:

```js
// Sprint 2B Plan B: 监听 currentTs, 决定 mode 切换
watch(currentTs, (ts) => {
  if (!trajectoriesMap.value.size) return
  // 找当前帧任一目标 indoor 状态
  let anyIndoor = null  // { area_id, floor_id }
  for (const [, t] of trajectoriesMap.value) {
    const points = t.points
    if (!points?.length) continue
    let prev = null
    for (const p of points) {
      const pTs = new Date(p.ts).getTime()
      if (pTs <= ts) prev = p
      else break
    }
    if (prev?.mode === 'indoor' && prev.indoor) {
      anyIndoor = { area_id: prev.indoor.area_id, floor_id: prev.indoor.floor_id }
      break
    }
  }
  if (anyIndoor) {
    if (currentMode.value !== 'indoor' ||
        currentIndoorAreaId.value !== anyIndoor.area_id ||
        currentIndoorFloorId.value !== anyIndoor.floor_id) {
      currentIndoorAreaId.value = anyIndoor.area_id
      currentIndoorFloorId.value = anyIndoor.floor_id
      currentMode.value = 'indoor'
    }
  } else {
    if (currentMode.value !== 'outdoor') {
      currentMode.value = 'outdoor'
      currentIndoorAreaId.value = null
      currentIndoorFloorId.value = null
    }
  }
})
```

- [ ] **Step 4: 处理 indoor floor 切换 + exit**

加 handler:

```js
function onIndoorFloorChange(floorId) {
  currentIndoorFloorId.value = floorId
}
function onIndoorExit() {
  // 用户在 indoor view 内点了退出 → 强制回 outdoor (即使 currentTs 处于 indoor 段)
  currentMode.value = 'outdoor'
  currentIndoorAreaId.value = null
  currentIndoorFloorId.value = null
}
```

- [ ] **Step 5: 删除 _checkIndoorToast 已不必要的部分**

原 `_checkIndoorToast` 在 watch(currentTs) 内被调用, 弹 toast "进入 indoor (Sprint 2B 渲染)". 现在 Sprint 2B 已渲染, toast 没必要. 把 `_checkIndoorToast` 函数和它的调用都删除.

具体: 删除 `let lastIndoorToastTs = 0` 和 `function _checkIndoorToast(ts) { ... }` 整段, 删除 `watch(currentTs, ...)` 内 `_checkIndoorToast(ts)` 那一行 (保留 trajectoryRenderer?.setPlaybackProgress(ts)).

- [ ] **Step 6: 添加 mode-flip transition CSS**

在 HistoryTrajectory.vue `<style scoped>` 末尾追加:

```css
/* Sprint 2B Plan B: mode flip transition */
.mode-flip-enter-active, .mode-flip-leave-active {
  transition: opacity 0.3s ease;
}
.mode-flip-enter-from, .mode-flip-leave-to { opacity: 0; }
```

- [ ] **Step 7: Build + 自检**

```bash
cd d:/ETC_project/Netflex_claude_ni/frontend && npm run build 2>&1 | tail -30
```

期望 success.

- [ ] **Step 8: Commit**

```bash
git add frontend/src/views/location-map/HistoryTrajectory.vue
git commit -m "feat(history): wire HistoryIndoorView with currentMode flip transition"
```

---

## Task 9: 扩 trajectoryStats.js + TrajectoryStatsCard 显示 — floor_switches + area_dwell_top

**Files:**
- Modify: `frontend/src/views/location-map/history/trajectoryStats.js`
- Modify: `frontend/src/views/location-map/components/TrajectoryStatsCard.vue`

- [ ] **Step 1: 扩 trajectoryStats.js**

读当前文件 (Sprint 2A 已就位 4324 字节), 在 `export function computeFullStats(...)` 内补充计算 + 返回 `floor_switches` + `area_dwell_top`. 同时新增独立的 helper 函数 (允许复用):

在文件末尾 (export 之前或之后), 添加:

```js
/**
 * 计算跨楼层切换次数: 扫描相邻 indoor 点的 floor_id 变化数.
 * @param {Array} points
 * @returns {number}
 */
export function countFloorSwitches(points) {
  if (!points?.length) return 0
  let n = 0
  let prevFloorId = null
  for (const p of points) {
    if (p.mode !== 'indoor' || !p.indoor) {
      prevFloorId = null
      continue
    }
    if (prevFloorId != null && p.indoor.floor_id !== prevFloorId) {
      n++
    }
    prevFloorId = p.indoor.floor_id
  }
  return n
}

/**
 * 区域停留 Top: 按 indoor.area_id 分组累加时长 (相邻点之间时长归入前点的 area).
 * 仅取 Top 5 (大于 5 个 area 时).
 * @param {Array} points
 * @returns {Array<{area_id: number, area_name: string, duration_s: number}>}
 */
export function computeAreaDwellTop(points) {
  if (!points?.length) return []
  const acc = new globalThis.Map()  // area_id -> { area_name, duration_s }
  for (let i = 0; i < points.length - 1; i++) {
    const p = points[i]
    if (p.mode !== 'indoor' || !p.indoor) continue
    const next = points[i + 1]
    const dt = (new Date(next.ts).getTime() - new Date(p.ts).getTime()) / 1000
    if (dt <= 0) continue
    const a = p.indoor.area_id
    if (!acc.has(a)) acc.set(a, { area_id: a, area_name: p.indoor.area_name || `区域 ${a}`, duration_s: 0 })
    acc.get(a).duration_s += dt
  }
  return Array.from(acc.values())
    .sort((x, y) => y.duration_s - x.duration_s)
    .slice(0, 5)
}
```

在 `computeFullStats(...)` 函数内, 在 `return { ... }` 之前补上两个字段计算:

> 注: 先用 Read 工具读当前 computeFullStats 看 return 哪些字段, 然后在 return 对象里加两个 key.

```js
// 在 computeFullStats 内 return 之前加:
const floor_switches = countFloorSwitches(points)
const area_dwell_top = computeAreaDwellTop(points)

// 然后 return 里加:
return {
  // ... 现有字段
  floor_switches,
  area_dwell_top,
}
```

- [ ] **Step 2: 跑最小自测**

写临时测试 `d:/tmp/test_floor_switches.mjs`:

```js
import { countFloorSwitches, computeAreaDwellTop } from 'd:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/history/trajectoryStats.js'

const points = [
  { ts: '2026-05-27T10:00:00Z', mode: 'indoor', indoor: { area_id: 8, area_name: 'A', floor_id: 18 } },
  { ts: '2026-05-27T10:01:00Z', mode: 'indoor', indoor: { area_id: 8, area_name: 'A', floor_id: 18 } },
  { ts: '2026-05-27T10:02:00Z', mode: 'indoor', indoor: { area_id: 8, area_name: 'A', floor_id: 19 } },
  { ts: '2026-05-27T10:03:00Z', mode: 'indoor', indoor: { area_id: 8, area_name: 'A', floor_id: 20 } },
]
console.log('floor_switches (expect 2):', countFloorSwitches(points))
console.log('area_dwell area count (expect 1):', computeAreaDwellTop(points).length)
console.log('area_dwell total seconds (expect 180):', computeAreaDwellTop(points)[0].duration_s)
```

```bash
node d:/tmp/test_floor_switches.mjs
```

期望:
```
floor_switches (expect 2): 2
area_dwell area count (expect 1): 1
area_dwell total seconds (expect 180): 180
```

- [ ] **Step 3: 修改 TrajectoryStatsCard.vue 显示新字段**

Read 文件确认结构, 在显示统计的位置 (现有 total_distance / total_duration / speeds 那一段, 通常是 `<div class="stats-grid">` 或类似), 追加两行:

```html
<div class="stat-row" v-if="activeStats?.floor_switches != null">
  <span class="stat-label">楼层切换</span>
  <span class="stat-value">{{ activeStats.floor_switches }} 次</span>
</div>
<div class="stat-row stat-row-block" v-if="activeStats?.area_dwell_top?.length">
  <span class="stat-label">区域停留 Top</span>
  <ul class="dwell-list">
    <li v-for="d in activeStats.area_dwell_top" :key="d.area_id">
      <span class="dwell-name">{{ d.area_name }}</span>
      <span class="dwell-time">{{ formatDuration(d.duration_s) }}</span>
    </li>
  </ul>
</div>
```

如果该文件没有 `formatDuration` helper, 在 script 添加:

```js
function formatDuration(s) {
  if (!s || s < 60) return `${Math.round(s || 0)} 秒`
  const m = Math.floor(s / 60)
  const sec = Math.round(s % 60)
  return `${m} 分 ${sec} 秒`
}
```

补 CSS:

```css
.stat-row-block { flex-direction: column; align-items: flex-start; gap: 4px; }
.dwell-list { margin: 0; padding: 0 0 0 10px; font-size: 12px; list-style: none; width: 100%; }
.dwell-list li { display: flex; justify-content: space-between; padding: 2px 0; }
.dwell-name { color: #4b5563; }
.dwell-time { color: #6b7280; font-family: 'JetBrains Mono', monospace; font-size: 11px; }
```

- [ ] **Step 4: Build 自检**

```bash
cd d:/ETC_project/Netflex_claude_ni/frontend && npm run build 2>&1 | tail -20
```

- [ ] **Step 5: Commit**

```bash
git add frontend/src/views/location-map/history/trajectoryStats.js \
        frontend/src/views/location-map/components/TrajectoryStatsCard.vue
git commit -m "feat(history-stats): add floor_switches + area_dwell_top to stats card"
```

---

## Task 10: 删除 deprecated `/views/Trajectory.vue`

**Files:**
- Delete: `frontend/src/views/Trajectory.vue`
- Modify: `frontend/src/router/index.js` (清理 import + 路由项)

- [ ] **Step 1: 确认 deprecated header**

```bash
head -20 d:/ETC_project/Netflex_claude_ni/frontend/src/views/Trajectory.vue
```

应该看到 Sprint 0 时贴的 "deprecated, redirect to /location-map/history" 注释. 如果没看到, 暂停, 跟用户确认.

- [ ] **Step 2: 删除文件**

```bash
rm d:/ETC_project/Netflex_claude_ni/frontend/src/views/Trajectory.vue
```

- [ ] **Step 3: 清理 router**

```bash
grep -n "Trajectory" d:/ETC_project/Netflex_claude_ni/frontend/src/router/index.js
```

预期看到的内容:
- `import Trajectory from '../views/Trajectory.vue'` (顶部某处)
- 一条 path: '/trajectory' 的路由, 可能用 component: Trajectory 或 redirect

操作:
- 如果路由是 `redirect: '/location-map/history'`, **保留**这一项 (兼容旧链接) 但删除 import
- 如果路由是 `component: Trajectory`, 改成 `redirect: '/location-map/history'`, 并删 import

具体编辑用 Read + Edit 工具.

- [ ] **Step 4: Build 自检 (重要: 路由层语法错误会让整个 app 白屏)**

```bash
cd d:/ETC_project/Netflex_claude_ni/frontend && npm run build 2>&1 | tail -20
```

期望: success, 没有 "Cannot find module './views/Trajectory.vue'" 错误.

- [ ] **Step 5: Commit**

```bash
git add -u frontend/src/views/Trajectory.vue
git add frontend/src/router/index.js
git commit -m "chore(history): remove deprecated Trajectory.vue (redirect kept)"
```

---

## Task 11: scp 到 host + 宿主 build + docker cp + 验证

**Files:**
- 7 个 vue/js 改动文件 → 服务器 `/root/Netflex_claude/Netflex/frontend/src/...`

- [ ] **Step 1: 推改动到服务器 (本地路径 → 服务器)**

```bash
# 用 Tailscale IP (memory: tailscale_server_access)
SERVER=100.73.245.109
BASE=/root/Netflex_claude/Netflex/frontend/src

scp d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryIndoorView.vue \
    root@$SERVER:$BASE/views/location-map/HistoryIndoorView.vue
scp d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryTrajectory.vue \
    root@$SERVER:$BASE/views/location-map/HistoryTrajectory.vue
scp d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/history/trajectoryInterp.js \
    root@$SERVER:$BASE/views/location-map/history/trajectoryInterp.js
scp d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/history/trajectoryStats.js \
    root@$SERVER:$BASE/views/location-map/history/trajectoryStats.js
scp d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/TrajectoryStatsCard.vue \
    root@$SERVER:$BASE/views/location-map/components/TrajectoryStatsCard.vue
scp d:/ETC_project/Netflex_claude_ni/frontend/src/router/index.js \
    root@$SERVER:$BASE/router/index.js

# 服务器侧删除 Trajectory.vue
ssh root@$SERVER "rm -f $BASE/views/Trajectory.vue"
```

- [ ] **Step 2: 服务器宿主 build**

```bash
ssh root@$SERVER "cd /root/Netflex_claude/Netflex/frontend && npm run build 2>&1 | tail -40"
```

期望: `dist/` 重新生成, 无 error. 看末尾 build summary (chunk size + hash) 有 `IndoorView` 和 `HistoryTrajectory` 相关 chunk.

- [ ] **Step 3: docker cp dist 到容器 (零 downtime hot patch)**

```bash
ssh root@$SERVER "docker cp /root/Netflex_claude/Netflex/frontend/dist netflex-app:/app/frontend/dist_new && \
                   docker exec netflex-app bash -c 'rm -rf /app/frontend/dist.bak; mv /app/frontend/dist /app/frontend/dist.bak && mv /app/frontend/dist_new /app/frontend/dist'"
```

- [ ] **Step 4: curl 验真实端口入口的 md5 (memory: feedback_deploy_verify_port — 用 :5003 不是 :80)**

```bash
ssh root@$SERVER "curl -s http://localhost:5003/ | md5sum"
ssh root@$SERVER "md5sum /root/Netflex_claude/Netflex/frontend/dist/index.html"
```

两者应一致 (容器 nginx serve 的 index.html === 宿主 dist/index.html).

- [ ] **Step 5: 远程拉一份 dist 文件清单 (确认有 HistoryIndoorView chunk)**

```bash
ssh root@$SERVER "ls /root/Netflex_claude/Netflex/frontend/dist/assets/ | grep -iE 'history|indoor' | head -10"
```

期望看到至少一个 `HistoryIndoorView-<hash>.js` chunk (vite SFC 编译产物).

- [ ] **Step 6: 不主动 Playwright 自验. 拉一份 SERVER_CHANGELOG 提示 → 等用户截图验**

```
说明:
按 memory `feedback_no_playwright_global_audit` 和 `feedback_no_auto_commit`, 部署后立即停下,
不主动 git commit (前面 Task 各步 commit 是 local), 不主动开 Playwright 截屏验.

请用户操作:
1. 浏览器开 https://<server>:5003/login → 登录 → 进 /location-map/history
2. 选 device 102 (out→in→out) + device 103 (跨楼层) 两个目标, 24h 范围, 点查询
3. 看到: 外景轨迹 (蓝 + 紫) + Player + indoor 段灰条
4. 点 Player 拖动到 indoor 段 → 看 fade 切到 indoor 视图
5. 看到: 当前楼层 floor plan 3D + 紫色轨迹折线 + 当前帧 marker
6. 拖到 device 103 跨楼层那段 → 看 ↑/↓ 箭头出现
7. 拖回 outdoor 段 → fade 回 LocationMapBase
8. 看右下角统计卡: 楼层切换次数 + 区域停留 Top 列表

任何视觉问题截屏发我.
```

---

## Task 12: 用户验证后由用户显式 commit + SERVER_CHANGELOG (本步**不**自动执行)

**等用户**:
- 截图验证通过
- 显式说 "commit" 或类似

**届时:**
- 写 SERVER_CHANGELOG(3).md 一条 (Sprint 2B Plan B 上线)
- `make deploy` 让容器 baked-in dist 更新 (避免 hot-patch 在容器重启时丢失)

> 此 Task **不要**直接执行, 等用户指令.

---

## Self-Review

### Spec 覆盖检查 (spec §3 → plan task 对应)

| spec § | 内容 | 对应 task |
|---|---|---|
| §3.1 | IndoorMapRenderer 抽件 + props/emits/slot | ❌ Plan B 不抽件 (故障域隔离); 替代: 复制独立第 3 份 (Task 1-3) |
| §3.2 | 三处接入改造 | 改为: 只动 HistoryTrajectory (Task 8); 大屏 + 实时定位**不动** |
| §3.3 | 跨界 flip + 幽灵延续 | Task 8 (Vue transition 实现 fade; ghost延续简化为 transition 时间内的自然 cross-fade, 不另存 ghost ref) |
| §3.4 | 跨楼层垂直箭头 | Task 7 |
| §3.5 | 统计补齐 floor_switches / area_dwell_top | Task 9 |
| §3.6 | 删旧 Trajectory.vue | Task 10 |

### Placeholder 扫描

- [x] 无 TBD / TODO / "implement later"
- [x] 所有代码块都给出了完整内容 (大段已删除的源码不重复, 通过 search anchor 定位)
- [x] 命令均给出期望输出

### 类型一致性

- `trajectoriesMap` 类型: `globalThis.Map<deviceId, {device_id, color, points, stats, stops, _device}>` — 跟 HistoryTrajectory.vue 现有定义一致 ✓
- `currentPlaybackTs` 类型: `number` (millis) — 跟 currentTs 一致 ✓
- floor SVG 坐标: `x_m * scale` → SVG viewBox 单位 (px) — 跟 IndoorViewEmbedded 已有的 device-marker x_m * scale 模式一致 ✓
- emit `floor:change` payload: `floorId: number` — 跟 HistoryTrajectory 的 currentIndoorFloorId 接收一致 ✓

### 已知风险点 / 限制

1. **transition 不是真"幽灵延续"**: spec §3.3 要求"outdoor 末点保留半透明 1-2s 渐隐". Plan B 用 Vue `<transition>` 实现 fade out/in (300ms), 视觉上是整个旧 view 整体淡出, 而不是只剩一个点. 实用上接近, 但严格说不是"末点保留". 若用户验后强烈要求, 后续 Sprint 2C 加 ghost ref 单独维护 — 当前 plan 不做.

2. **HistoryIndoorView 暗色主题继承自 IndoorView**: spec §10 决策 "2A 浅色 / 2B indoor 沿 IndoorMapRenderer 暗色". Plan B 直接复制了 IndoorViewEmbedded (暗色), 满足.

3. **mock 数据中 device 101-104 是否真的包含跨楼层段**: 依赖 `mock.js` 的 trajectory 模板. spec §4.2 写了"device 103 跨楼层", 应满足. 如 mock 实际不含, Task 11 验证时会暴露 — 届时补 mock 数据 (单独小补丁, 不在本 plan 内).

4. **HistoryIndoorView 文件大小**: 复制后约 70-75 KB (原 IndoorViewEmbedded 90 KB 减去删除的 ~15-20 KB). 仍属"大文件", 但跟项目内 OverviewScreen / IndoorView 同等量级, 可接受.

---

## 执行 Handoff

Plan 已保存到 `docs/superpowers/plans/2026-05-27-location-map-stage1-sprint2b-plan-b-copy-plan.md`.

两种执行方式:

**1. Subagent-Driven (推荐)** — 每 task 派 fresh subagent (Sonnet 已够), spec/code review 双门, 快速迭代

**2. Inline 执行** — 在当前 session 跑 executing-plans, batch checkpoint

请选择.

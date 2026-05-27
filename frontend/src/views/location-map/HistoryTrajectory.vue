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

    <!-- Sprint 2C: 历史轨迹工具栏 - 当前仅停留时长 toggle -->
    <div class="history-toolbar">
      <label class="toolbar-toggle">
        <input type="checkbox" v-model="dwellLabelVisible" />
        <span>显示停留时长</span>
      </label>
    </div>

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
        <transition name="mode-flip" mode="out-in">
          <LocationMapBase v-if="currentMode === 'outdoor'"
                           key="outdoor"
                           ref="baseRef"
                           :project-id="projectId"
                           :read-only="false"
                           @map:ready="onMapReady"
                           @area:dblclick="onAreaDblclick" />
          <HistoryIndoorView v-else
                             key="indoor"
                             :project-id="projectId"
                             :initial-area-id="currentIndoorAreaId"
                             :initial-floor-id="currentIndoorFloorId"
                             :trajectories-map="trajectoriesMap"
                             :current-playback-ts="currentTs"
                             :playing="playing"
                             :dwell-label-visible="dwellLabelVisible"
                             @floor:change="onIndoorFloorChange"
                             @exit="onIndoorExit" />
        </transition>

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
import HistoryIndoorView from './HistoryIndoorView.vue'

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

// Sprint 2C: A4 停留时长 label 显示开关 (state lift 自子组件, prop 传给 HistoryIndoorView)
const dwellLabelVisible = ref(true)

// Sprint 2B Plan B: 模式 flip 状态
const currentMode = ref('outdoor')  // 'outdoor' | 'indoor'
const currentIndoorAreaId = ref(null)
const currentIndoorFloorId = ref(null)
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
    _evaluateModeFlip(next)  // Sprint 2B Plan B: 同步触发, 不靠 watch 调度
    playLoopRaf = requestAnimationFrame(tick)
  }
  playLoopRaf = requestAnimationFrame(tick)
}

watch(playing, (v) => {
  if (v) startPlayLoop()
})
watch(currentTs, (ts) => {
  trajectoryRenderer?.setPlaybackProgress(ts)
})

// Sprint 2B Plan B: mode flip 提取成 helper, watch + play-loop 都调用 (避免 RAF 内 watch 调度时机问题)
function _evaluateModeFlip(ts) {
  if (!trajectoriesMap.value.size) return
  let anyIndoor = null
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
}
watch(currentTs, (ts) => { _evaluateModeFlip(ts) })

function onIndoorFloorChange(floorId) {
  currentIndoorFloorId.value = floorId
}
function onIndoorExit() {
  currentMode.value = 'outdoor'
  currentIndoorAreaId.value = null
  currentIndoorFloorId.value = null
}

// Sprint 2B Plan B: 拦截 LocationMapBase 的双击 area, 改走 HistoryIndoorView (跟实时定位/大屏一致)
function onAreaDblclick(area) {
  if (!area?.id) return
  currentIndoorAreaId.value = area.id
  currentIndoorFloorId.value = null  // 让 HistoryIndoorView 自动挑 is_basis 楼层
  currentMode.value = 'indoor'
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

/* Sprint 2C: 工具栏 */
.history-toolbar {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  padding: 4px 16px;
  background: #fafbfc;
  border-bottom: 1px solid #e5e7eb;
  font-size: 12px;
}
.toolbar-toggle {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  color: #4b5563;
  user-select: none;
}
.toolbar-toggle input { cursor: pointer; }
.toolbar-toggle:hover { color: #1f2937; }

/* Sprint 2C: A5 mode flip transition — leave-active 拉到 1.5s 实现幽灵渐隐感, enter-active 保持 0.3s 快速进入 */
.mode-flip-enter-active {
  transition: opacity 0.3s ease;
}
.mode-flip-leave-active {
  transition: opacity 1.5s ease;
}
.mode-flip-enter-from, .mode-flip-leave-to { opacity: 0; }
</style>

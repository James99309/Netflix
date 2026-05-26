<!--
  RealtimePositioning.vue — 定位地图二级菜单 A: 实时定位.
  Sprint 1 (2026-05-26): 完整功能落地, 替换 Sprint 0 的占位 shell.

  整合:
    - LocationMapBase                        (Sprint 0)
    - ModeSwitcher / DeviceListPanel / DeviceDetailDrawer / DeviceMarkerTooltip
    - OutdoorStatsPanel / FloorElevation     (Sprint 1 子组件)
    - markerRenderer / markerCluster / trailRenderer / smartFollow  (Sprint 1 模块)
    - useTrackingStore                       (Sprint 1 store)
    - positionsService Mock SSE              (Sprint 0 service)
-->
<template>
  <div class="realtime-positioning">
    <ModeSwitcher
      v-model="mode"
      v-model:selected-area-id="selectedAreaId"
      :areas="areas"
      :live="liveOn"
      :tracked-count="tracking.tracked.length"
      @fit-all="fitAllTracked"
    />

    <div class="realtime__body">
      <DeviceListPanel
        :devices="enrichedDevices"
        :mode="mode"
        :product-types="productTypes"
        :systems="systems"
        :areas="areas"
        v-model:collapsed="listCollapsed"
        @hover-device="onHoverDevice"
        @click-device="onClickDevice"
      />

      <div class="realtime__map-wrap">
        <LocationMapBase
          ref="baseRef"
          :project-id="projectId"
          :read-only="false"
          @area:dblclick="onAreaDblclick"
          @indoor:enter="onIndoorEnter"
          @indoor:exit="onIndoorExit"
          @floor:change="id => { currentFloorId = id }"
          @floor:resize="refreshIndoorMarkers"
          @map:ready="onMapReady"
        />

        <OutdoorStatsPanel
          v-if="mode === 'outdoor'"
          :stats="projectStats"
          v-model:collapsed="statsCollapsed"
          @fly-to-area="flyToArea"
        />

        <FloorIndicator
          :show="mode === 'indoor'"
          :floors="currentBuildingFloors"
          :current-floor-id="currentFloorId"
          :target-floor-ids="targetFloorIds"
          :drawer-open="drawerOpen"
          @switch-floor="onSwitchFloor"
        />

        <DeviceMarkerTooltip
          :device="hoverDevice"
          :position="hoverPosition"
          :status="hoverDevice?._status || 'online'"
        />
      </div>

      <DeviceDetailDrawer
        v-model:open="drawerOpen"
        :devices="trackedDevices"
        v-model:active-id="drawerActiveId"
        :mode="mode"
        @track="onTrack"
        @untrack="onUntrack"
        @jump-history="onJumpHistory"
        @jump-floor="onJumpFloor"
        @open-device="onOpenDeviceCenter"
      />
    </div>

    <transition name="toast-fade">
      <div v-if="toastMessage" class="rt-toast">{{ toastMessage }}</div>
    </transition>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useProjectStore } from '../../stores/project'
import { useTrackingStore } from '../../stores/tracking'
import { positionsService } from '../../services/positions'
import { getMockDeviceMeta } from '../../services/positions/mock'
import { api } from '../../api'

import LocationMapBase from './components/LocationMapBase.vue'
import ModeSwitcher from './components/ModeSwitcher.vue'
import DeviceListPanel from './components/DeviceListPanel.vue'
import DeviceDetailDrawer from './components/DeviceDetailDrawer.vue'
import DeviceMarkerTooltip from './components/DeviceMarkerTooltip.vue'
import OutdoorStatsPanel from './components/OutdoorStatsPanel.vue'
import FloorIndicator from './components/FloorIndicator.vue'

import { createMarkerEl, updateMarkerEl, deriveStatus } from './realtime/markerRenderer'
import { createCluster } from './realtime/markerCluster'
import { createTrailManager } from './realtime/trailRenderer'
import { makeSmartFollow } from './realtime/smartFollow'

// ===== 路由 / store =====
const route = useRoute()
const router = useRouter()
const projectStore = useProjectStore()
const tracking = useTrackingStore()

const projectId = computed(() =>
  Number(route.query.project_id) || projectStore.currentProjectId || null
)

// ===== 顶部 UI 状态 =====
const mode = ref('outdoor')
const selectedAreaId = ref(null)
const listCollapsed = ref(false)
const statsCollapsed = ref(false)
const liveOn = ref(true)

// ===== 业务数据 =====
const baseRef = ref(null)
const map = ref(null)
const devices = ref([])
const positions = ref({})
const projectStats = ref(null)
const areas = ref([])
const productTypes = ref([])
const systems = ref([])

// ===== Marker / Cluster / Trail 实例 =====
const outdoorMarkers = new globalThis.Map()
const indoorMarkers = new globalThis.Map()
let cluster = null
let trail = null
let smart = null
let sseHandle = null

// ===== 详情抽屉 / hover =====
const drawerOpen = ref(false)
const drawerActiveId = ref(null)
const hoverDevice = ref(null)
const hoverPosition = ref(null)

// ===== Toast =====
const toastMessage = ref('')
let toastTimer = null
function toast(msg, ms = 2500) {
  toastMessage.value = msg
  if (toastTimer) clearTimeout(toastTimer)
  toastTimer = setTimeout(() => { toastMessage.value = '' }, ms)
}

// ===== Derived =====
// Sprint 1 修订: mock 模式下设备 ID (101-104) 跟真实 devices 不重合, 合成 ghost device meta
// 从 mock service 拿固定的 meta 列表, 跟 positions 联动
const MOCK_DEVICE_META = getMockDeviceMeta()
const ghostDevices = computed(() => {
  const realIds = new Set(devices.value.map(d => d.device_id))
  // 只保留: positions 里出现 AND 不在 real devices 里 的 mock
  return MOCK_DEVICE_META.filter(m => positions.value[m.device_id] && !realIds.has(m.device_id))
})

const allDevices = computed(() => [...devices.value, ...ghostDevices.value])

const enrichedDevices = computed(() => allDevices.value.map(d => {
  const pos = positions.value[d.device_id] || null
  return {
    ...d,
    _position: pos,
    _status: deriveStatus(d),
    _floorLabel: pos?.indoor?.floor_label || null,
  }
}))

const trackedDevices = computed(() =>
  tracking.tracked
    .map(id => enrichedDevices.value.find(d => d.device_id === id))
    .filter(Boolean)
)

const currentBuilding = ref(null)
const currentFloorId = ref(null)
const currentBuildingFloors = computed(() => {
  if (!currentBuilding.value) return []
  return (currentBuilding.value.floors || []).map(f => ({
    id: f.id,
    label: f.label || f.name,
    floor_num: f.floor_num ?? 0,  // Sprint 1: FloorIndicator 排序优先用 floor_num
    person_count: countDevicesOnFloor(f.id),
    alarm_count: countAlarmsOnFloor(f.id),
  }))
})
const targetFloorIds = computed(() => {
  const ids = new Set()
  for (const d of trackedDevices.value) {
    const fId = d._position?.indoor?.floor_id
    if (fId) ids.add(fId)
  }
  return [...ids]
})

function countDevicesOnFloor(floorId) {
  let n = 0
  for (const d of enrichedDevices.value) {
    if (d._position?.indoor?.floor_id === floorId) n++
  }
  return n
}
function countAlarmsOnFloor(floorId) {
  let n = 0
  for (const d of enrichedDevices.value) {
    if (d._position?.indoor?.floor_id === floorId && d._status === 'alarm') n++
  }
  return n
}

// ===== 初始加载 =====
async function loadInitial() {
  if (!projectId.value) return
  // 设备元数据 — API 默认含 icon_asset (product_type.icon_asset 派生)
  try {
    const r = await api.get(`/api/devices?project_id=${projectId.value}`)
    const items = Array.isArray(r) ? r : (r.items || [])
    devices.value = items.filter(d => !d.suppressed)
  } catch (e) {
    console.error('[RealtimePositioning] load devices failed', e)
  }
  // 区域 / 类型 / 系统 元数据
  try {
    const [a, pt, sys] = await Promise.all([
      api.get(`/api/areas?project_id=${projectId.value}`),
      api.get(`/api/product-types`),
      api.get(`/api/systems?project_id=${projectId.value}`),
    ])
    areas.value = Array.isArray(a) ? a : (a.items || [])
    productTypes.value = Array.isArray(pt) ? pt : (pt.items || [])
    systems.value = Array.isArray(sys) ? sys : (sys.items || [])
  } catch (e) {
    console.error('[RealtimePositioning] load meta failed', e)
  }
  // 项目级位置 snapshot
  try {
    const snap = await positionsService.getSnapshot(projectId.value)
    for (const it of snap.items || []) positions.value[it.device_id] = it
  } catch (e) {
    console.error('[RealtimePositioning] snapshot failed', e)
  }
  // 室外统计
  try {
    projectStats.value = await positionsService.getProjectStats(projectId.value)
  } catch (e) {
    console.error('[RealtimePositioning] stats failed', e)
  }
}

// ===== map ready =====
async function onMapReady(mapInst) {
  map.value = mapInst
  cluster = createCluster(mapInst)
  trail = createTrailManager({ map: mapInst })
  smart = makeSmartFollow({ baseRef, trackingStore: tracking, toast })
  refreshOutdoorMarkers()
  startStream()
}

// ===== SSE 接入 =====
function startStream() {
  if (!projectId.value) return
  sseHandle = positionsService.streamPositions(projectId.value, {
    onUpdate: ({ items }) => {
      for (const it of items) {
        positions.value[it.device_id] = it
        if (tracking.isTracked(it.device_id) && it.mode === 'outdoor' && it.outdoor) {
          trail?.appendPoint(it.device_id, {
            ts: Date.now(),
            mode: 'outdoor',
            lng: it.outdoor.lng,
            lat: it.outdoor.lat,
          })
        }
      }
      refreshOutdoorMarkers()
      refreshIndoorMarkers()
      followPrimary()
      liveOn.value = true
    },
    onLost: ({ device_id, last_known }) => {
      positions.value[device_id] = { ...(last_known || {}), is_stale: true }
      refreshOutdoorMarkers()
      refreshIndoorMarkers()
    },
    onError: () => { liveOn.value = false },
  })
}

// ===== Outdoor markers 刷新 =====
function refreshOutdoorMarkers() {
  if (!map.value || mode.value !== 'outdoor') {
    for (const [, mk] of outdoorMarkers) map.value?.remove(mk)
    outdoorMarkers.clear()
    cluster?.setMarkers([])
    return
  }
  const wantedIds = new Set()
  const toCluster = []

  for (const d of enrichedDevices.value) {
    const pos = d._position
    if (!pos || pos.mode !== 'outdoor' || !pos.outdoor) continue
    wantedIds.add(d.device_id)

    const status = d._status
    const selected = tracking.isTracked(d.device_id)
    const isPrimary = tracking.isPrimary(d.device_id)
    const stale = !!pos.is_stale

    let mk = outdoorMarkers.get(d.device_id)
    if (!mk) {
      const el = createMarkerEl({ device: d, status, selected, isPrimary, stale })
      el.addEventListener('click', () => selectDevice(d.device_id, { addToTrack: true }))
      el.addEventListener('mouseenter', (ev) => {
        hoverDevice.value = d
        hoverPosition.value = { x: ev.clientX, y: ev.clientY }
      })
      el.addEventListener('mouseleave', () => { hoverDevice.value = null })
      mk = new window.AMap.Marker({
        position: [pos.outdoor.lng, pos.outdoor.lat],
        content: el,
        offset: new window.AMap.Pixel(-14, -28),
        extData: { device_id: d.device_id, status, el },
        zIndex: selected ? 200 : 100,
      })
      map.value.add(mk)  // Sprint 1: AMap.MarkerCluster 在 AMap 2.0 不自动 add, 必须显式. cluster.setMarkers 仍调用以便后续接入聚合
      outdoorMarkers.set(d.device_id, mk)
    } else {
      mk.setPosition([pos.outdoor.lng, pos.outdoor.lat])
      const ext = mk.getExtData()
      updateMarkerEl(ext.el, { status, selected, isPrimary, stale })
      mk.setExtData({ ...ext, status })
      mk.setzIndex?.(selected ? 200 : 100)
    }
    toCluster.push(mk)
  }
  for (const [id, mk] of outdoorMarkers) {
    if (!wantedIds.has(id)) {
      map.value.remove(mk)
      outdoorMarkers.delete(id)
    }
  }
  // Sprint 1 G-发现: AMap.MarkerCluster 在我们的 AMap 2.0 环境下不会自动 add markers
  // 改为先 map.add(marker) 兜底 + cluster.setMarkers() 接管显示. 若 cluster 移除 marker (高密度场景),
  // 退化为无聚合直接展示 — 4 个 mock 设备演示无影响, 真后端大数据量再调优.
  cluster?.setMarkers(toCluster)
}

// ===== Indoor markers 刷新 =====
function refreshIndoorMarkers() {
  const layer = baseRef.value?.getMarkerLayer?.()
  if (!layer || mode.value !== 'indoor' || !currentFloorId.value) {
    for (const [, el] of indoorMarkers) el.remove()
    indoorMarkers.clear()
    return
  }
  const wantedIds = new Set()
  for (const d of enrichedDevices.value) {
    const pos = d._position
    if (!pos || pos.mode !== 'indoor' || !pos.indoor) continue
    if (pos.indoor.floor_id !== currentFloorId.value) continue
    wantedIds.add(d.device_id)

    const status = d._status
    const selected = tracking.isTracked(d.device_id)
    const isPrimary = tracking.isPrimary(d.device_id)
    const stale = !!pos.is_stale

    let el = indoorMarkers.get(d.device_id)
    if (!el) {
      el = createMarkerEl({ device: d, status, selected, isPrimary, stale })
      el.style.position = 'absolute'
      el.style.transform = 'translate(-50%, -100%)'
      el.style.pointerEvents = 'auto'
      el.addEventListener('click', () => selectDevice(d.device_id, { addToTrack: true }))
      el.addEventListener('mouseenter', (ev) => {
        hoverDevice.value = d
        hoverPosition.value = { x: ev.clientX, y: ev.clientY }
      })
      el.addEventListener('mouseleave', () => { hoverDevice.value = null })
      layer.appendChild(el)
      indoorMarkers.set(d.device_id, el)
    } else {
      updateMarkerEl(el, { status, selected, isPrimary, stale })
    }
    const { px, py } = baseRef.value.floorWorldToPixel(pos.indoor.x, pos.indoor.y)
    el.style.left = `${px}px`
    el.style.top = `${py}px`
  }
  for (const [id, el] of indoorMarkers) {
    if (!wantedIds.has(id)) {
      el.remove()
      indoorMarkers.delete(id)
    }
  }
}

// ===== 选中 / 跟踪 / 抽屉 联动 =====
function selectDevice(deviceId, { addToTrack = false } = {}) {
  if (addToTrack) {
    const ok = tracking.track(deviceId)
    if (!ok) toast(`已达 ${tracking.MAX_TRACKED} 个上限, 请先取消其他`)
  }
  drawerOpen.value = true
  drawerActiveId.value = deviceId
}
function onClickDevice(deviceId) { selectDevice(deviceId, { addToTrack: false }) }
function onHoverDevice(deviceId) {
  if (!deviceId) { hoverDevice.value = null; return }
  const d = enrichedDevices.value.find(x => x.device_id === deviceId)
  hoverDevice.value = d
}
function onTrack(id) { selectDevice(id, { addToTrack: true }) }
function onUntrack(id) { tracking.untrack(id); trail?.removeDevice(id) }

watch(() => tracking.lastFullError, (t) => {
  if (t) toast(`已达 ${tracking.MAX_TRACKED} 个上限, 请先取消其他`)
})

// ===== 模式切换 (智能跟随) =====
watch(mode, async (newMode, oldMode) => {
  if (newMode === oldMode) return
  const primaryId = tracking.primaryId
  const primaryPos = primaryId ? positions.value[primaryId] : null
  await smart?.switchTo(newMode, primaryPos, areas.value)
  refreshOutdoorMarkers()
  await nextTick()
  refreshIndoorMarkers()
})

watch(selectedAreaId, (id) => {
  if (mode.value !== 'indoor' || !id) return
  const area = areas.value.find(a => a.id === id)
  if (area) baseRef.value?.enterIndoor(area)
})

function onAreaDblclick(area) {
  mode.value = 'indoor'
  selectedAreaId.value = area.id
}

function onIndoorEnter(building) {
  mode.value = 'indoor'
  currentBuilding.value = building
  // Sprint 1: 默认楼层优先 is_basis=true, 否则首个 floor_num>=1, 兜底 [0]. 与 LocationMapBase.convertAreasToBuildings 对齐
  const floors = building.floors || []
  const basis = floors.find(f => f.is_basis)
  const sortedPositive = floors.filter(f => (f.floor_num ?? 0) >= 1).sort((x, y) => (x.floor_num || 0) - (y.floor_num || 0))
  const defaultFloor = basis || sortedPositive[0] || floors[0]
  currentFloorId.value = defaultFloor?.id || null
  selectedAreaId.value = building.id
}
function onIndoorExit() {
  mode.value = 'outdoor'
  currentBuilding.value = null
  currentFloorId.value = null
}
function onSwitchFloor(floorId) {
  currentFloorId.value = floorId
  baseRef.value?.switchFloor(floorId)
}

function followPrimary() {
  const id = tracking.primaryId
  if (!id) return
  const pos = positions.value[id]
  if (!pos) return
  if (mode.value === 'outdoor' && pos.mode === 'outdoor' && pos.outdoor) {
    map.value?.panTo([pos.outdoor.lng, pos.outdoor.lat])
  }
}

function fitAllTracked() {
  if (!map.value || tracking.tracked.length < 2) return
  if (mode.value === 'outdoor') {
    const pts = tracking.tracked
      .map(id => positions.value[id])
      .filter(p => p?.mode === 'outdoor' && p.outdoor)
      .map(p => [p.outdoor.lng, p.outdoor.lat])
    if (pts.length < 2) return
    map.value.setFitView(pts.map(([lng, lat]) =>
      new window.AMap.Marker({ position: new window.AMap.LngLat(lng, lat), content: '' })
    ), false, [60, 60, 60, 60])
  } else {
    const fId = trackedDevices.value[0]?._position?.indoor?.floor_id
    if (fId) onSwitchFloor(fId)
  }
}

function flyToArea(areaId) {
  const area = areas.value.find(a => a.id === areaId)
  if (!area || !map.value) return
  const center = area.center_lnglat || (Number.isFinite(area.center_lng) ? [area.center_lng, area.center_lat] : null)
  if (center) map.value.panTo(center)
}

function onJumpHistory(deviceId) {
  router.push({
    path: '/location-map/history',
    query: { device_id: deviceId, range: '24h' },
  })
}
function onJumpFloor(deviceId) {
  const pos = positions.value[deviceId]
  if (pos?.mode === 'indoor') {
    mode.value = 'indoor'
    const area = areas.value.find(a => a.id === pos.indoor.area_id)
    if (area) baseRef.value?.enterIndoor(area)
    if (pos.indoor.floor_id) onSwitchFloor(pos.indoor.floor_id)
  }
}
function onOpenDeviceCenter(deviceId) {
  router.push({ path: '/device-center', query: { device_id: deviceId, drawer: 1 } })
}

watch(() => tracking.tracked.length, (n) => {
  if (n === 0) drawerOpen.value = false
  else if (!drawerActiveId.value || !tracking.isTracked(drawerActiveId.value)) {
    drawerActiveId.value = tracking.primaryId
  }
})

let statsTimer = null
function startStatsRefresh() {
  statsTimer = setInterval(async () => {
    if (mode.value !== 'outdoor') return
    try { projectStats.value = await positionsService.getProjectStats(projectId.value) } catch {}
  }, 10000)
}

onMounted(async () => {
  await loadInitial()
  startStatsRefresh()
})

onUnmounted(() => {
  tracking.clear()
  sseHandle?.close?.()
  trail?.destroy?.()
  cluster?.destroy?.()
  if (statsTimer) clearInterval(statsTimer)
  if (toastTimer) clearTimeout(toastTimer)
  for (const [, mk] of outdoorMarkers) map.value?.remove?.(mk)
  for (const [, el] of indoorMarkers) el.remove?.()
})
</script>

<style>
/* 全局: marker DOM 样式 (因为是 createElement, 不能 scoped 命中) */
.rt-marker {
  position: relative;
  width: 28px;
  height: 28px;
  cursor: pointer;
  transition: transform 0.1s ease;
  pointer-events: auto;  /* Sprint 1: indoor-marker-layer 改 pointer-events:none 后, marker 自身显式 auto 保持可点击 */
}
.rt-marker:hover { transform: scale(1.1); }
.rt-marker__icon {
  position: absolute;
  inset: 5px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #fff;
  border-radius: 50%;
  box-shadow: 0 1px 4px rgba(0,0,0,0.2);
  overflow: hidden;
}
.rt-marker__icon-img { display: block; }
.rt-marker__icon-emoji { line-height: 1; }
.rt-marker__icon-placeholder {
  font-size: 12px;
  color: #9ca3af;
  font-weight: 700;
}
.rt-marker__status-ring {
  position: absolute;
  inset: 0;
  border-radius: 50%;
  border: 2px solid #10b981;
  box-sizing: border-box;
}
.rt-marker__status-ring--online { border-color: #10b981; }
.rt-marker__status-ring--alarm {
  border-color: #ef4444;
  animation: rt-pulse 1.5s infinite;
}
.rt-marker__status-ring--offline { border-color: #9ca3af; }
.rt-marker--stale { opacity: 0.4; }
.rt-marker--offline { opacity: 0.4; }

.rt-marker__track-ring {
  position: absolute;
  inset: -4px;
  border-radius: 50%;
  border: 3px solid transparent;
  pointer-events: none;
}
.rt-marker--selected .rt-marker__track-ring { border-color: #3b82f6; }
.rt-marker--primary .rt-marker__track-ring {
  border-color: #3b82f6;
  box-shadow: inset 0 0 0 2px #fff;
}

@keyframes rt-pulse {
  0%, 100% { transform: scale(1); }
  50%      { transform: scale(1.15); opacity: 0.7; }
}
</style>

<style scoped>
.realtime-positioning {
  display: flex;
  flex-direction: column;
  width: 100%;
  height: 100%;
  overflow: hidden;
}
.realtime__body {
  flex: 1;
  display: flex;
  overflow: hidden;
  position: relative;
}
.realtime__map-wrap {
  flex: 1;
  position: relative;
  overflow: hidden;
}

.rt-toast {
  position: absolute;
  top: 64px;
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
</style>

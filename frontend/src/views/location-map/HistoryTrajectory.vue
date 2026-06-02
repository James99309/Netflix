<!--
  HistoryTrajectory.vue — 定位地图二级菜单 B: 历史轨迹.
  Sprint 2A 重写 (替换 Sprint 0 占位 shell).

  整合:
    - LocationMapBase (outdoor 模式)
    - HistoryQueryPanel (2026-06-01 重设计: 人员+未绑定对讲机 列表 + 已选目标 + 时间范围 + 查询)
    - PersonnelDetailDrawer (复用, 信息展示)
    - TrajectoryStatsCard (回放态右侧)
    - TrajectoryPlayer (多轨 + 顶部对象 chips + 退出 + 滑入滑出)
    - trajectoryRenderer / trajectoryEvents
    - mock positionsService.getTrajectoriesBatch

  2026-06-01 重设计: 查询态 ↔ 回放态状态机 (playbackActive);
    查询目标 = person/device 混合 (selectedTargets ≤3, 人员→primary_device_id).
-->
<template>
  <div class="history-trajectory">
    <!-- HT-S1 (2026-05-28): 沉浸式重构 — LocationMapBase 始终 mount, HistoryIndoorView 仅作 overlay
         切 indoor/outdoor 时 AMap 实例/zoom/center/pitch 都不动 → 无加载提示无飞入 -->
    <div class="history__map-wrap history__map-wrap--immersive"
         :style="{ '--ht-player-h': playerHeight + 'px' }">
      <LocationMapBase
        ref="baseRef"
        :project-id="projectId"
        :read-only="false"
        :external-indoor-mount="true"
        :suppress-alarm="true"
        :area-fill-scale="0.45"
        :area-stroke="false"
        :area-label-min-zoom="16"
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
            :layers="layerVisibility"
            :active-id="statsActiveId"
            :floating-layout="true"
            @floor:change="onIndoorFloorChange"
            @exit="onIndoorExit"
          />
        </div>
      </transition>

      <!-- 浮窗 1: 左上标题胶囊 (无手动切 mode, indoor 时含 "强制室外" 应急按钮) -->
      <TitleCapsule
        :mode="currentMode"
        page-title="历史轨迹"
      />

      <!-- 右上角图标栈: 图层 + 对象数据卡 (各自展开时对应图标消失, 收起时图标垂直排列) -->
      <div class="history__toprt">
        <button v-show="!layerPopoverOpen" class="history__icon-btn lmg-panel" type="button"
                @click="onOpenLayers($event.currentTarget.getBoundingClientRect())" title="图层">
          <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <polygon points="12 2 2 7 12 12 22 7 12 2"/>
            <polyline points="2 17 12 22 22 17"/>
            <polyline points="2 12 12 17 22 12"/>
          </svg>
        </button>
        <button v-if="playbackActive && statsCollapsed && trajectoriesMap.size"
                class="history__icon-btn history__stats-icon lmg-panel" type="button"
                @click="statsCollapsed = false" :title="`展开 ${activeName} 数据卡`">
          <span class="hsi-dot" :style="{ background: activeColor }"></span>
          <span class="hsi-text">
            <span class="hsi-name">{{ activeName }}</span>
            <span class="hsi-brief" v-if="activeBrief">{{ activeBrief }}</span>
          </span>
        </button>
      </div>
      <LayerPopover
        v-if="layerPopoverOpen"
        v-model="layerVisibility"
        :layers="HISTORY_LAYERS"
        :anchor-rect="layerAnchorRect"
        @close="layerPopoverOpen = false"
      />

      <!-- 左侧统一查询面板 (查询态显示; 回放态 is-hidden 滑出) -->
      <HistoryQueryPanel
        :class="['history__query', 'lmg-z-list', { 'is-hidden': playbackActive }]"
        :personnel="personnel"
        :devices="enrichedDevices"
        :departments="departments"
        :selected-targets="selectedTargets"
        :favorite-keys="favorites.keys"
        v-model:time-range="timeRange"
        @toggle-select="onToggleSelect"
        @remove-target="onRemoveTarget"
        @query="onQuery"
        @open-detail="onOpenDetail"
      />

      <!-- 右侧统计 (回放态显示) -->
      <TrajectoryStatsCard
        v-if="trajectoriesMap.size > 0"
        v-show="playbackActive && !statsCollapsed"
        :trajectories="trajectoriesMap"
        v-model:active-id="statsActiveId"
        :mode="'outdoor'"
        class="history__stats lmg-z-drawer"
        @collapse="statsCollapsed = true"
      />

      <!-- 浮窗 7: 右下 MapToolbar (简化版, 历史轨迹专用 props) -->
      <MapToolbar
        :mode="'outdoor'"
        :zoom-level="currentZoom"
        :can-follow="canFollowPlayback"
        :show-layers="false"
        :follow-label="'回到当前播放点'"
        @reset-view="onResetView"
        @follow-primary="onFollowPlayback"
        @toggle-fullscreen="onToggleFullscreen"
        @open-layers="() => {}"
      />

      <!-- 浮窗 8: 底部全宽 TrajectoryPlayer (回放态从底部滑入) -->
      <transition name="player-slide">
        <TrajectoryPlayer
          v-if="playbackActive"
          :start-ts="windowStartTs"
          :end-ts="windowEndTs"
          v-model:current-ts="currentTs"
          v-model:playing="playing"
          v-model:speed="speed"
          :tracks="playerTracks"
          v-model:active-id="statsActiveId"
          v-model:dwell-label-visible="dwellLabelVisible"
          @frame:prev="onFramePrev"
          @frame:next="onFrameNext"
          @exit="onExitPlayback"
          class="history__player lmg-z-tracking"
        />
      </transition>

      <!-- 详情抽屉 (复用 PersonnelDetailDrawer, 纯信息展示; 隐藏 定位/跟踪/历史/收藏; 弹出位置同实时定位) -->
      <PersonnelDetailDrawer
        v-model:open="drawerOpen"
        :active-key="drawerActiveKey"
        :personnel="personnel"
        :devices="enrichedDevices"
        :positions="{}"
        :tracking="detailTrackingStub"
        :favorites="favorites"
        :hide-actions="true"
        class="history__drawer lmg-z-drawer"
        :style="{ top: drawerTop + 'px' }"
      />
    </div>

    <transition name="toast-fade">
      <div v-if="toastMessage" class="ht-toast">{{ toastMessage }}</div>
    </transition>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import { useProjectStore } from '../../stores/project'
import { useFavoritesStore } from '../../stores/favorites'
import { positionsService } from '../../services/positions'
import { getMockDeviceMeta } from '../../services/positions/mock'
import { api } from '../../api'

import LocationMapBase from './components/LocationMapBase.vue'
import HistoryQueryPanel from './components/HistoryQueryPanel.vue'
import PersonnelDetailDrawer from './components/PersonnelDetailDrawer.vue'
import TrajectoryStatsCard from './components/TrajectoryStatsCard.vue'
import TrajectoryPlayer from './components/TrajectoryPlayer.vue'
import HistoryIndoorView from './HistoryIndoorView.vue'
import TitleCapsule from './components/TitleCapsule.vue'
import MapToolbar from './components/MapToolbar.vue'
import LayerPopover from './components/LayerPopover.vue'

import { createTrajectoryRenderer } from './history/trajectoryRenderer'
import { simplifyTrajectory } from './history/douglasPeucker'
import { detectStops, computeFullStats } from './history/trajectoryStats'
import { deriveTrajectoryEvents } from './history/trajectoryEvents'

// ===== 路由 / project =====
const route = useRoute()
const projectStore = useProjectStore()
const projectId = computed(() =>
  Number(route.query.project_id) || projectStore.currentProjectId || null
)

// ===== UI 状态 =====
// 2026-06-01 重设计: 查询目标改为 person/device 混合 (selectedTargets), 状态机 playbackActive 驱动查询态↔回放态
const selectedTargets = ref([])   // [{ key, kind, device_id, name }] ≤3
const playbackActive = ref(false)
const timeRange = ref({ mode: 'preset', preset: '24h' })
const statsActiveId = ref(null)
const hasQueried = ref(false)
const playing = ref(false)
const speed = ref(1)
const currentTs = ref(0)
const windowStartTs = ref(0)
const windowEndTs = ref(0)
const toastMessage = ref('')

// 人员 / 部门 (查询目标列表用)
const personnel = ref([])
const departments = ref([])

// 详情抽屉 (复用 PersonnelDetailDrawer, 信息展示; 历史无跟踪概念 → tracking 用桩)
const favorites = useFavoritesStore()
const drawerOpen = ref(false)
const drawerActiveKey = ref(null)
const drawerTop = ref(72)   // 详情卡顶部跟随点击按钮 (同实时定位)
const detailTrackingStub = { isTracked: () => false, focusKey: null, focusDeviceIds: [] }

// Sprint 2C: A4 停留时长 label 显示开关 (state lift 自子组件, prop 传给 HistoryIndoorView)
const dwellLabelVisible = ref(true)

const currentZoom = ref(null)

// 2026-06-02: 测播放器实际高度 → CSS 变量 --ht-player-h, 供室内浮窗(楼层spine/模式切换条)避让
const playerHeight = ref(0)
let _playerRO = null
function _observePlayer() {
  _playerRO?.disconnect?.()
  const el = document.querySelector('.history__player')
  if (!el) { playerHeight.value = 0; return }
  _playerRO = new globalThis.ResizeObserver(() => { playerHeight.value = el.offsetHeight })
  _playerRO.observe(el)
  playerHeight.value = el.offsetHeight
}
watch(playbackActive, async (v) => {
  await nextTick()
  if (v) _observePlayer()
  else { _playerRO?.disconnect?.(); _playerRO = null; playerHeight.value = 0 }
})

// 2026-06-02: 图层显隐 (室内外通用; 室外应用 trajectory/stops, 室内 4 项全用)
// 室内沿用 device/landmark(默认开, 传 HistoryIndoorView); 室外用 outDevice/outLandmark(默认关 + zoom>16, 同实时)
const layerVisibility = ref({
  device: true, landmark: true,        // 室内
  outDevice: false, outLandmark: false, // 室外
  stops: true, trajectory: true,
})
const layerPopoverOpen = ref(false)
const layerAnchorRect = ref(null)
function onOpenLayers(rect) {
  if (layerPopoverOpen.value) { layerPopoverOpen.value = false; return }
  layerAnchorRect.value = rect || null
  layerPopoverOpen.value = true
}
watch(layerVisibility, (v) => {
  trajectoryRenderer?.setVisibility?.({ trajectory: v.trajectory, stops: v.stops })
  _applyZoomGatedLayers()
}, { deep: true })

// Sprint 2B Plan B: 模式 flip 状态
const currentMode = ref('outdoor')  // 'outdoor' | 'indoor'
const HISTORY_LAYERS = computed(() => currentMode.value === 'indoor'
  ? [
      { key: 'device',     label: '设备标识',   hint: '室内设备位置' },
      { key: 'landmark',   label: '标识物 POI', hint: '建筑标识' },
      { key: 'stops',      label: '停留点/时长', hint: '停留圈 + 时长' },
      { key: 'trajectory', label: '轨迹线/位置', hint: '路径线 + 当前位置点' },
    ]
  : [
      { key: 'outLandmark', label: '标识物 POI', hint: '室外建筑标识 (zoom>16)' },
      { key: 'outDevice',   label: '设备标识',   hint: '室外设备位置 (zoom>16)' },
      { key: 'stops',       label: '停留点/时长', hint: '停留圈 + 时长' },
      { key: 'trajectory',  label: '轨迹线/位置', hint: '路径线 + 当前位置点' },
    ]
)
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
// 2026-06-02: 室外静态层 — 标识物(building markers) + 系统设备(positionable outdoor)
const landmarkData = ref([])     // [{ id, name, outdoor_pos:[lng,lat], icon_asset }]
const sysDeviceData = ref([])    // [{ ...device, pos:[lng,lat], icon_asset, name }]
const landmarkMarkers = []       // AMap.Marker[]
const sysDeviceMarkers = []      // AMap.Marker[]
const STATIC_LAYER_MIN_ZOOM = 16

// HT-S1.3: MapToolbar "回到当前播放点" 按钮 enable 条件
const canFollowPlayback = computed(() => trajectoriesMap.value.size > 0 && hasQueried.value)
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

// 单条轨迹 → indoor 段 [{start_ts,end_ts}] (player 灰条用)
function _extractIndoorSegments(points) {
  const segs = []
  if (!Array.isArray(points)) return segs
  let segStart = null
  for (let i = 0; i < points.length; i++) {
    const p = points[i]
    const isIndoor = p.mode === 'indoor'
    if (isIndoor && segStart == null) segStart = new Date(p.ts).getTime()
    if ((!isIndoor || i === points.length - 1) && segStart != null) {
      const segEnd = new Date(points[isIndoor ? i : i - 1].ts).getTime()
      segs.push({ start_ts: segStart, end_ts: segEnd })
      segStart = null
    }
  }
  return segs
}

// 2026-06-02: 轨迹起/止点的区域标签 (室内→区域+楼层, 室外→"室外"); 供播放条收尾 tip
function _endpointArea(points, which) {
  if (!Array.isArray(points) || !points.length) return null
  const p = which === 'start' ? points[0] : points[points.length - 1]
  if (p.mode === 'indoor' && p.indoor) {
    return `${p.indoor.area_name || '区域'} ${p.indoor.floor_label || ''}`.trim()
  }
  return '室外'
}

// 多轨播放器数据: 每个查询设备一条 track
const playerTracks = computed(() => {
  const out = []
  for (const [id, t] of trajectoriesMap.value) {
    out.push({
      device_id: id,
      name: t._device?.name || `设备 ${id}`,
      color: t.color,
      indoorSegments: _extractIndoorSegments(t.points),
      events: deriveTrajectoryEvents(t),
      startArea: _endpointArea(t.points, 'start'),
      endArea: _endpointArea(t.points, 'end'),
      isActive: id === statsActiveId.value,
    })
  }
  return out
})

// 2026-06-02: 对象数据卡 收起/展开 + 收起态图标展示的主对象摘要
const statsCollapsed = ref(false)
const _activeTraj = computed(() => trajectoriesMap.value.get(statsActiveId.value))
const activeName = computed(() => _activeTraj.value?._device?.name || (statsActiveId.value ? `设备 ${statsActiveId.value}` : '对象数据'))
const activeColor = computed(() => _activeTraj.value?.color || '#3b82f6')
const activeBrief = computed(() => {
  const t = _activeTraj.value
  if (!t?.stats) return ''
  const dist = t.stats.total_distance_m
  const distStr = dist == null ? '' : dist >= 1000 ? `${(dist / 1000).toFixed(1)}km` : `${Math.round(dist)}m`
  const stops = t.stops?.length || 0
  return [distStr, stops ? `${stops}处停留` : ''].filter(Boolean).join(' · ')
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
  // 人员 + 部门 (查询目标列表分组用; 失败不阻塞)
  try {
    const [pp, dp] = await Promise.all([
      api.get(`/api/personnel?project_id=${projectId.value}`),
      api.get(`/api/departments?project_id=${projectId.value}`),
    ])
    personnel.value = Array.isArray(pp) ? pp : (pp.items || [])
    departments.value = Array.isArray(dp) ? dp : (dp.items || [])
  } catch (e) { console.error('[HistoryTrajectory] personnel/departments', e) }
}

// 2026-06-02: 加载室外静态层数据
async function loadStaticLayers() {
  if (!projectId.value) return
  try {
    const r = await api.get(`/api/projects/${projectId.value}/outdoor-building-markers`)
    landmarkData.value = Array.isArray(r) ? r : (r.items || [])
  } catch (e) { console.error('[HT] load landmarks failed', e) }
  try {
    const r = await api.get(`/api/devices/positionable?mode=outdoor&project_id=${projectId.value}`)
    sysDeviceData.value = Array.isArray(r) ? r : (r.items || [])
  } catch (e) { console.error('[HT] load positionable devices failed', e) }
}

function _staticIconHtml(iconAsset, size, fallback) {
  const px = Math.round(size * 0.72)
  if (iconAsset) {
    const url = iconAsset.file_url || ''
    if (iconAsset.file_format === 'emoji' || url.startsWith('emoji:')) {
      const ch = url.startsWith('emoji:') ? url.slice(6) : url
      return `<span style="font-size:${px}px;line-height:1">${ch}</span>`
    }
    if (url) return `<img src="${url}" width="${px}" height="${px}" style="display:block" alt="" />`
  }
  return `<span style="font-size:${px}px;line-height:1">${fallback}</span>`
}
function _createStaticEl(iconAsset, name, kind) {
  const el = document.createElement('div')
  el.className = `ht-static ht-static--${kind}`
  el.title = name || (kind === 'landmark' ? '标识物' : '系统设备')
  // 2026-06-02: 外层圆圈凸显 (跟实时色系: 标识物绿 / 设备青), 白底 + 彩色环 + 外发光
  const ring = kind === 'landmark' ? '#10b981' : '#06b6d4'
  el.style.cssText = 'width:34px;height:34px;border-radius:50%;display:flex;align-items:center;'
    + 'justify-content:center;background:rgba(255,255,255,0.95);border:2px solid ' + ring + ';'
    + 'box-shadow:0 2px 8px rgba(8,15,40,0.28), 0 0 0 4px ' + ring + '22;'
  el.innerHTML = _staticIconHtml(iconAsset, 20, kind === 'landmark' ? '🏷️' : '📡')
  return el
}

// 渲染静态层 (先清旧, 再建 marker, 默认 hide, 由 _applyZoomGatedLayers show/hide)
function renderStaticLayers() {
  const m = map.value
  if (!m) return
  for (const mk of landmarkMarkers) m.remove(mk)
  landmarkMarkers.length = 0
  for (const mk of sysDeviceMarkers) m.remove(mk)
  sysDeviceMarkers.length = 0
  for (const bm of landmarkData.value) {
    const pos = bm.outdoor_pos
    if (!Array.isArray(pos) || pos[0] == null || pos[1] == null) continue
    const el = _createStaticEl(bm.icon_asset, bm.name, 'landmark')
    const mk = new window.AMap.Marker({ position: [pos[0], pos[1]], content: el, offset: new window.AMap.Pixel(-17, -17), zIndex: 60 })
    mk.hide(); m.add(mk); landmarkMarkers.push(mk)
  }
  for (const d of sysDeviceData.value) {
    const pos = d.pos  // Device.to_dict() 暴露 pos:[lng,lat]
    if (!Array.isArray(pos) || pos[0] == null || pos[1] == null) continue
    const el = _createStaticEl(d.icon_asset, d.name, 'sysdev')
    const mk = new window.AMap.Marker({ position: [pos[0], pos[1]], content: el, offset: new window.AMap.Pixel(-17, -17), zIndex: 60 })
    mk.hide(); m.add(mk); sysDeviceMarkers.push(mk)
  }
  _applyZoomGatedLayers()
}

// 室外标识物/设备 = 图层开关 AND zoom>16 才显
function _applyZoomGatedLayers() {
  const v = layerVisibility.value
  const zoomOk = Math.round(currentZoom.value ?? 99) > STATIC_LAYER_MIN_ZOOM
  for (const mk of landmarkMarkers) { (v.outLandmark && zoomOk) ? mk.show?.() : mk.hide?.() }
  for (const mk of sysDeviceMarkers) { (v.outDevice && zoomOk) ? mk.show?.() : mk.hide?.() }
}

// ===== 查询目标 加入/移除 =====
function onToggleSelect(target) {
  if (!target) return
  const exists = selectedTargets.value.find(t => t.key === target.key)
  if (exists) {
    selectedTargets.value = selectedTargets.value.filter(t => t.key !== target.key)
    return
  }
  if (selectedTargets.value.length >= 3) { toast('最多选择 3 个目标'); return }
  if (target.device_id == null) { toast('该目标无可用对讲机'); return }
  selectedTargets.value = [...selectedTargets.value, target]
}
function onRemoveTarget(key) {
  selectedTargets.value = selectedTargets.value.filter(t => t.key !== key)
}
function onOpenDetail(key, btnEl) {
  if (!key) return
  drawerActiveKey.value = key
  drawerOpen.value = true
  // 详情卡 top 跟随点击按钮 (同实时定位 onOpenDetail)
  if (btnEl && typeof btnEl.getBoundingClientRect === 'function') {
    const wrap = btnEl.closest('.history__map-wrap--immersive')
      || document.querySelector('.history__map-wrap--immersive')
    if (wrap) {
      const wrapTop = wrap.getBoundingClientRect().top
      const btnTop = btnEl.getBoundingClientRect().top
      drawerTop.value = Math.max(8, btnTop - wrapTop)
    }
  }
}

// ===== map ready =====
function onMapReady(mapInst) {
  map.value = mapInst
  trajectoryRenderer = createTrajectoryRenderer(mapInst)
  // HT-S1.3: MapToolbar zoom 数值显示
  currentZoom.value = mapInst.getZoom()
  mapInst.on('zoomend', () => { currentZoom.value = mapInst.getZoom(); _applyZoomGatedLayers() })
  mapInst.on('zoomchange', () => { currentZoom.value = mapInst.getZoom(); _applyZoomGatedLayers() })
  renderStaticLayers()
}

// ===== 查询 =====
async function onQuery() {
  if (!projectId.value || !selectedTargets.value.length) return
  const targets = selectedTargets.value
  const deviceIds = targets.map(t => t.device_id)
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
      deviceIds,
      { start, end, simplify: true, epsilon_m: 1.0 }
    )
    const newMap = new globalThis.Map()
    targets.forEach((tgt, idx) => {
      const r = batch.results.find(x => x.device_id === tgt.device_id)
      if (!r) return
      // 客户端再过一遍抽稀 (mock 已生成 80 点, 一般不触发, > 1000 才有意义)
      const points = r.points.length > 1000 ? simplifyTrajectory(r.points, 1.0) : r.points
      newMap.set(tgt.device_id, {
        device_id: tgt.device_id,
        color: COLOR_POOL[idx % COLOR_POOL.length],
        points,
        stats: r.stats,
        stops: r.stops || detectStops(points),
        _device: { device_id: tgt.device_id, name: tgt.name },   // 显示用人员/对讲机名
      })
    })
    trajectoriesMap.value = newMap
    statsActiveId.value = targets[0]?.device_id || null
    hasQueried.value = true
    playbackActive.value = true     // 进入回放态: 查询面板收起, 播放器滑入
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

// ===== 退出回放 → 回查询态 (停播 + 清轨迹渲染, 保留 selectedTargets 便于微调) =====
function onExitPlayback() {
  playing.value = false
  playbackActive.value = false
  trajectoriesMap.value = new globalThis.Map()
  trajectoryRenderer?.setTrajectories(new globalThis.Map())
  currentMode.value = 'outdoor'
  currentIndoorAreaId.value = null
  currentIndoorFloorId.value = null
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
// 2026-06-02: 室内外切换完全由播放进度驱动; 模式/楼层只跟随【主对象 statsActiveId】(不再取"任一 indoor")
//   → 主对象 outdoor 则 outdoor, 主对象 indoor 则进其区域/楼层. 切主对象 / 拖时间都 re-evaluate.
function _evaluateModeFlip(ts) {
  const active = trajectoriesMap.value.get(statsActiveId.value)
  let target = null
  if (active?.points?.length) {
    let prev = null
    for (const p of active.points) {
      const pTs = new Date(p.ts).getTime()
      if (pTs <= ts) prev = p
      else break
    }
    if (prev?.mode === 'indoor' && prev.indoor) {
      target = { area_id: prev.indoor.area_id, floor_id: prev.indoor.floor_id }
    }
  }
  if (target) {
    if (currentMode.value !== 'indoor' ||
        currentIndoorAreaId.value !== target.area_id ||
        currentIndoorFloorId.value !== target.floor_id) {
      currentIndoorAreaId.value = target.area_id
      currentIndoorFloorId.value = target.floor_id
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
// 切换主对象 → 立即按主对象在当前时刻重算 模式/楼层
watch(statsActiveId, () => { _evaluateModeFlip(currentTs.value) })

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

// HT-S1.3: MapToolbar handlers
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

// ===== 生命周期 =====
onMounted(async () => {
  favorites.load?.()   // 收藏 tab / ★ / 详情卡收藏态
  await loadInitial()
  await loadStaticLayers()
  if (map.value) renderStaticLayers()
})
onUnmounted(() => {
  if (playLoopRaf) cancelAnimationFrame(playLoopRaf)
  if (toastTimer) clearTimeout(toastTimer)
  trajectoryRenderer?.destroy?.()
  for (const mk of landmarkMarkers) map.value?.remove?.(mk)
  for (const mk of sysDeviceMarkers) map.value?.remove?.(mk)
  _playerRO?.disconnect?.()
})
</script>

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

/* 2026-06-01: 左侧统一查询面板 (查询态显示, 回放态 is-hidden 滑出左侧) */
.history__query {
  position: absolute;
  top: 72px;
  left: 16px;
  bottom: 16px;
  width: 360px;
  z-index: 30;
  transition: transform 0.35s cubic-bezier(0.22,0.61,0.36,1), opacity 0.35s ease;
}
.history__query.is-hidden {
  transform: translateX(-110%);
  opacity: 0;
  pointer-events: none;
}

/* 图层按钮 (室内外通用, 高于 indoor overlay) */
/* 2026-06-02: 右上角图标栈 (图层 + 对象数据卡收起态), 垂直排列 */
.history__toprt {
  position: absolute;
  top: 16px;
  right: 16px;
  z-index: 60;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 8px;
}
.history__icon-btn {
  height: 40px;
  border-radius: 10px;
  border: 0;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: var(--lmg-text-secondary);
  background: rgba(255, 255, 255, 0.96);
  transition: color 0.15s, box-shadow 0.15s;
}
.history__icon-btn:hover { color: var(--lmg-accent-strong, #0891b2); box-shadow: 0 4px 14px rgba(8,15,40,0.14); }
.history__icon-btn > svg { width: 20px; height: 20px; display: block; }
/* 图层图标固定方形 */
.history__toprt > .history__icon-btn:first-child { width: 40px; }
/* 对象数据卡收起态图标: 主对象色点 + 名称 + 摘要 */
.history__stats-icon {
  padding: 0 12px 0 10px;
  gap: 8px;
  max-width: 240px;
}
.hsi-dot { width: 10px; height: 10px; border-radius: 50%; flex-shrink: 0; }
.hsi-text { display: flex; flex-direction: column; align-items: flex-start; line-height: 1.2; min-width: 0; }
.hsi-name { font-size: 12px; font-weight: 600; color: var(--lmg-text-primary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 180px; }
.hsi-brief { font-size: 10px; color: var(--lmg-text-muted); white-space: nowrap; }
.history__stats {
  position: absolute;
  top: 72px;
  right: 16px;
  height: auto;
  /* 2026-06-02: 降高度 + 与底部播放器(最高 3 对象 ~248px)留 264px 清空, 避免干涉 */
  max-height: calc(100% - 72px - 264px);
  width: 320px;
}
.history__player {
  position: absolute;
  left: 16px;
  right: 16px;
  bottom: 16px;
  z-index: 45;
}

/* 详情抽屉 (复用 PersonnelDetailDrawer, 弹出位置同实时定位: 左侧面板右缘, top 跟随按钮) */
.history__drawer {
  position: absolute;
  /* top 由 :style="{ top: drawerTop + 'px' }" 动态设, 默认 72 */
  left: 388px;          /* 查询面板 left:16 + width:360 + 12 gap */
  width: 360px;
  height: auto;
  max-height: calc(100vh - 100px);
  z-index: 55;
}
.history__drawer > * { pointer-events: auto; }
.history__drawer :deep(.personnel-detail-drawer) {
  position: relative !important;
  top: auto; right: auto; bottom: auto;
  width: 100%;
}

/* 播放器滑入/滑出 (回放态进出) */
.player-slide-enter-active, .player-slide-leave-active {
  transition: transform 0.4s cubic-bezier(0.22,0.61,0.36,1), opacity 0.4s ease;
}
.player-slide-enter-from, .player-slide-leave-to {
  transform: translateY(120%);
  opacity: 0;
}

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

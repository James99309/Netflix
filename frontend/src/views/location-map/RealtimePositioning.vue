<!--
  RealtimePositioning.vue — 定位地图二级菜单 A: 实时定位.
  Sprint 1 (2026-05-26): 完整功能落地, 替换 Sprint 0 的占位 shell.
  RTP-IMMERSIVE (2026-05-28): 沉浸式重构 S1-S4.1 — 玻璃浮窗 + 影院过渡 + 取消 auto-pan + ghost trail + Marker L1-L5.

  整合:
    - LocationMapBase                          (Sprint 0, 始终 mount, AMap 状态保留)
    - ModeCapsule (左上) / OverviewPanel (右上, mode-aware)
    - DeviceListPanel (左, 分组+视图+filter popover+收起 36px) / DeviceDetailDrawer (右, 重排+主操作+折叠+tabs)
    - TrackingChipBar (左下, 永久) / MapToolbar (右下, 复位/跟随/全屏+zoom)
    - DeviceMarkerTooltip (钉 marker 上方, 富信息)
    - markerRenderer / markerCluster / trailRenderer (cyan 幽灵)
    - cinematicTransition (outdoor↔indoor 过渡, 不动 AMap 视野)
    - IndoorViewEmbedded (overlay, floatingLayout=true)
    - useTrackingStore (Pinia)
    - positionsService Mock SSE
-->
<template>
  <div class="realtime-positioning">
    <!-- Sprint 2 (2026-05-28 v3): LocationMapBase 始终 mount, IndoorViewEmbedded 仅作 overlay
         切 indoor/outdoor 时 AMap 实例 / zoom / center / pitch 都不动 → 无加载提示无飞入 -->
    <div class="realtime__map-wrap realtime__map-wrap--immersive">
      <LocationMapBase
        ref="baseRef"
        :project-id="projectId"
        :read-only="false"
        :external-indoor-mount="true"
        :suppress-alarm="true"
        :area-fill-scale="0.45"
        :area-stroke="false"
        :area-label-min-zoom="16"
        @area:dblclick="onAreaDblclick"
        @indoor:enter="onIndoorEnter"
        @indoor:exit="onIndoorExit"
        @map:ready="onMapReady"
      />

      <!-- Indoor overlay: 仅 indoor 模式挂载, 覆盖 LocationMapBase (LocationMapBase 不被销毁, AMap 状态保留) -->
      <div v-if="mode === 'indoor'" class="realtime__indoor-overlay">
        <IndoorViewEmbedded
          :project-id="projectId"
          :initial-area-id="selectedAreaId"
          :initial-floor-id="currentFloorId"
          :focus-device-ids="tracking.focusDeviceIds"
          :embedded="true"
          :floating-layout="true"
          :personnel-list-collapsed="plpCollapsed"
          @exit="onIndoorViewExit"
        />
      </div>

      <!-- 2026-05-29 顶部 4 浮窗水平均匀带 (用户反馈): ModeCapsule / TrackingChipBar / MapToolbar / OverviewPanel
           原 TrackingChipBar (左下) + MapToolbar (右下) 移到顶部, 跟 ModeCapsule/OverviewPanel 同高度水平排.
           容器 pointer-events:none, 子元素 pointer-events:auto, 不挡地图拖拽. -->
      <div class="realtime__top-bar">
        <!-- 浮窗 1: 模式胶囊 — 始终可见 (含 indoor, 让用户切回 outdoor) -->
        <ModeCapsule
          v-model:mode="mode"
          v-model:selected-area-id="selectedAreaId"
          :areas="areas"
          page-title="实时定位"
          @request-enter-indoor="onRequestEnterIndoor"
          @request-exit-indoor="onRequestExitIndoor"
        />

        <!-- 浮窗 6: 跟踪芯片条 — outdoor / indoor 都显示 (2026-06-02: 室内补齐, 方便室内操作跟踪).
             chips=卡片显示成员(可被隐藏的子集), allChips=跟踪集合全量(下拉用) -->
        <TrackingChipBar
          :chips="visibleChips"
          :all-chips="trackedChips"
          :hidden-keys="cardHiddenKeys"
          :max-tracked="tracking.MAX_TRACKED"
          :suppress-alarm-style="true"
          @chip-focus="onChipFocus"
          @card-remove="onCardRemove"
          @card-toggle="onCardToggle"
        />

        <!-- 浮窗 2: 概览 — 始终可见 (T10: presence-driven) -->
        <OverviewPanel
          :presence="presence"
          :live="liveOn"
          @fly-to-area="flyToArea"
        />
      </div>

      <!-- 2026-06-01: 人员列表 + 详情卡 — outdoor / indoor 都显示 (室内移除自带左栏后由它接管).
           z=50/60 高于 indoor overlay (z=20), 浮在左侧. -->
      <PersonnelListPanel
        :personnel="personnel"
        :devices="allDevices"
        :departments="departments"
        :positions="positions"
        :tracked-keys="tracking.trackedKeysSet"
        :favorite-keys="favorites.keys"
        @locate="locateEntity"
        @track-toggle="onTrackToggle"
        @open-detail="onOpenDetail"
        @hover-row="onHoverRow"
        @collapse-change="plpCollapsed = $event"
        class="realtime__list lmg-z-list"
      />
      <PersonnelDetailDrawer
        v-model:open="drawerOpen"
        :active-key="drawerActiveKey"
        :personnel="personnel"
        :devices="allDevices"
        :positions="positions"
        :tracking="tracking"
        :favorites="favorites"
        @track-toggle="onTrackToggle"
        @favorite-toggle="onFavoriteToggle"
        @locate="locateEntity"
        @jump-history="onJumpHistoryFromKey"
        @open-device="onOpenDeviceCenter"
        class="realtime__drawer lmg-z-drawer"
        :style="{ top: drawerTop + 'px' }"
      />

      <!-- 以下浮窗 outdoor 模式才显示 -->
      <template v-if="mode === 'outdoor'">
        <!-- 浮窗 7: 地图工具栏 — 2026-06-01 移到右下角竖排 (让出顶部给跟踪卡片). 取消"跟随"按钮. -->
        <MapToolbar
          :mode="mode"
          :zoom-level="currentZoom"
          :show-follow="false"
          :vertical="true"
          @reset-view="onResetView"
          @toggle-fullscreen="onToggleFullscreen"
          @open-layers="onOpenLayers"
        />

        <DeviceMarkerTooltip
          :device="hoverDevice"
          :pin-position="hoverPosition"
          :status="hoverDevice?._status || 'online'"
          :is-primary="hoverDevice && tracking.focusDeviceIds.includes(hoverDevice.device_id)"
          :bound-personnel="hoverDevice ? personnelByDeviceId[hoverDevice.device_id] : null"
          :hide-alarm="true"
        />

        <!-- S4.3: 图层 popover — 2026-06-01 锚定到"图层"按钮正下方 (layerAnchorRect) -->
        <!-- 2026-06-05: device 层在实时定位室外地图控制的是"人员位置点"(每个 marker 显示绑定人姓名/头像),
             故 RTP 传自定义 layers 把标签改为"人员 marker"; key 不变, 不影响开关逻辑. -->
        <LayerPopover
          v-if="layerPopoverOpen"
          v-model="layerVisibility"
          :layers="layerItems"
          :anchor-rect="layerAnchorRect"
          @close="layerPopoverOpen = false"
        />
      </template>
    </div>

    <!-- 进入室内过渡提示: "正在进入 XX 区域室内模式" -->
    <transition name="enter-tip-fade">
      <div v-if="enteringText" class="entering-tip">
        <div class="entering-tip-spinner"></div>
        <span class="entering-tip-text">{{ enteringText }}</span>
      </div>
    </transition>

    <!-- #2: 视口内多区域时选择进入哪个 -->
    <div v-if="areaPickOpen" class="area-pick-mask" @click="closeAreaPick">
      <div class="area-pick lmg-panel" @click.stop>
        <div class="area-pick-head">
          <span class="area-pick-title">选择进入的区域</span>
          <button class="area-pick-close" @click="closeAreaPick" title="关闭" type="button">×</button>
        </div>
        <div class="area-pick-list">
          <button v-for="a in areaPickList" :key="a.id" class="area-pick-item"
                  type="button" @click="onAreaPickChoose(a.id)">
            <span class="area-pick-name">{{ a.name }}</span>
            <span class="area-pick-meta">{{ a.floorCount }} 层</span>
          </button>
        </div>
      </div>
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
import { useFavoritesStore } from '../../stores/favorites'
import { positionsService } from '../../services/positions'
import { getMockDeviceMeta } from '../../services/positions/mock'
import { api } from '../../api'

import LocationMapBase from './components/LocationMapBase.vue'
import ModeCapsule from './components/ModeCapsule.vue'
import PersonnelListPanel from './components/PersonnelListPanel.vue'
import PersonnelDetailDrawer from './components/PersonnelDetailDrawer.vue'
import DeviceMarkerTooltip from './components/DeviceMarkerTooltip.vue'
import OverviewPanel from './components/OverviewPanel.vue'
import TrackingChipBar from './components/TrackingChipBar.vue'
import MapToolbar from './components/MapToolbar.vue'
import LayerPopover from './components/LayerPopover.vue'
import IndoorViewEmbedded from './IndoorViewEmbedded.vue'

import { createMarkerEl, updateMarkerEl, deriveStatus } from './realtime/markerRenderer'
import { createCluster } from './realtime/markerCluster'
import { enterIndoorWithTransition, enterIndoorWithZoomDive, exitIndoorWithTransition } from './realtime/cinematicTransition'
import { locateEntity as _locateEntityHelper } from './realtime/locateEntity'

// ===== 路由 / store =====
const route = useRoute()
const router = useRouter()
const projectStore = useProjectStore()
const tracking = useTrackingStore()
const favorites = useFavoritesStore()

const projectId = computed(() =>
  Number(route.query.project_id) || projectStore.currentProjectId || null
)

// ===== 顶部 UI 状态 =====
const mode = ref('outdoor')
const selectedAreaId = ref(null)
const listCollapsed = ref(false)
// 2026-06-01: 人员列表折叠态 (供室内楼栋缩略条定位); 初值跟 PersonnelListPanel 的 localStorage 一致
const plpCollapsed = ref((() => { try { return localStorage.getItem('lmg.plp.collapsed') === '1' } catch (_) { return false } })())
const liveOn = ref(true)
const currentZoom = ref(null)

// S4.3: 图层 visibility (localStorage 持久化)
const STORAGE_LAYERS = 'lmg.layers'
// 2026-06-01: 新增 landmark(标识物) / sysDevice(系统设备) 两层, 默认关 (opt-in, 不增重渲染负担)
const layerVisibility = ref({ device: true, cluster: true, alarmPulse: true, landmark: false, sysDevice: false })
try {
  const _v = localStorage.getItem(STORAGE_LAYERS)
  if (_v) Object.assign(layerVisibility.value, JSON.parse(_v))
} catch (_) {}
const layerPopoverOpen = ref(false)
// 2026-06-05: 图层项 — device 在 RTP 室外控制的是人员位置 marker, 标签改"人员 marker"
const layerItems = [
  { key: 'device', label: '人员 marker', hint: '关闭后地图不显示人员位置点' },
  { key: 'cluster', label: '聚合 cluster', hint: '低 zoom 自动聚合' },
  { key: 'landmark', label: '标识物', hint: '设备地图定义的建筑标识' },
  { key: 'sysDevice', label: '系统设备', hint: '固定落图设备位置' },
]
// 2026-06-01: 图层 popover 锚定到"图层"按钮的视口矩形 (open 时由 MapToolbar 传)
const layerAnchorRect = ref(null)
// 2026-06-01: 卡片显示成员 — 被"取消"/下拉取消勾选而从卡片隐藏的 key (仍在跟踪集合, 不影响跟踪 tab)
const cardHiddenKeys = ref(new Set())

// Sprint 2: 影院过渡进行中标志, 防止用户连点
const transitionInFlight = ref(false)
// 2026-06-01: 进入室内过渡提示文案 ("正在进入 XX 区域室内模式")
const enteringText = ref('')

// ===== 业务数据 =====
const baseRef = ref(null)
const map = ref(null)
const devices = ref([])
const positions = ref({})
const presence = ref(null)
const areas = ref([])
const productTypes = ref([])
const systems = ref([])

// RTP-PL S1: 人员 + 部门 (PersonnelListPanel 用)
const personnel = ref([])
const departments = ref([])

// ===== Marker / Cluster 实例 (拖尾已移除) =====
const outdoorMarkers = new globalThis.Map()
const outdoorAccCircles = new globalThis.Map()  // device_id -> AMap.Marker (定位误差圈 DOM 渐变, 半径=accuracy_m)
let cluster = null
let sseHandle = null
let _wheelEl = null   // #1: 监听了 wheel 的地图容器, onUnmounted 解绑

// 2026-06-01: 静态图层 — 标识物 (building markers) + 系统设备 (positionable outdoor devices)
// 数据来自"系统构建 → 设备地图"定义; 静态不随 SSE 更新, 默认隐藏, 由图层开关 show/hide.
const landmarkData = ref([])       // [{ id, name, outdoor_pos:[lng,lat], icon_asset }]
const sysDeviceData = ref([])      // [{ ...device, position_lng, position_lat, icon_asset, name }]
const landmarkMarkers = []         // AMap.Marker[]
const sysDeviceMarkers = []        // AMap.Marker[]

// ===== 详情抽屉 / hover =====
const drawerOpen = ref(false)
const drawerActiveId = ref(null)
// RTP-PL S2 T8: 复合 key (person:N / device:N) 给 PersonnelDetailDrawer
const drawerActiveKey = ref(null)
// T8.1: 详情卡 top 跟随点击 button (默认 72 = 顶栏避让), onOpenDetail 时动态算
const drawerTop = ref(72)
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

// S4.3: 持久化 + 应用 layer visibility (单 watch, deep)
function applyLayerVisibility() {
  const v = layerVisibility.value
  // alarmPulse: toggle class on the map-wrap container
  const wrap = document.querySelector('.realtime__map-wrap--immersive')
  if (wrap) wrap.classList.toggle('alarm-pulse-off', !v.alarmPulse)
  // device marker: toggle each marker el display
  for (const [, mk] of outdoorMarkers) {
    const el = mk.getExtData?.()?.el
    if (el) el.style.display = v.device ? '' : 'none'
  }
  // cluster: setMarkers([]) to hide / refreshOutdoorMarkers to rebuild
  if (!v.cluster) {
    cluster?.setMarkers([])
  } else {
    refreshOutdoorMarkers()
  }
  // 2026-06-01: 标识物 / 系统设备 静态层 show/hide (受图层开关 + zoom 双重控制)
  _applyZoomGatedLayers()
}

// 2026-06-01: 标识物 / 系统设备 = 图层开关 AND 显示 zoom > 16 (≤16x 聚合时连同区域大头针一起隐藏)
const STATIC_LAYER_MIN_ZOOM = 16
function _applyZoomGatedLayers() {
  const v = layerVisibility.value
  const zoomOk = Math.round(currentZoom.value ?? 99) > STATIC_LAYER_MIN_ZOOM
  for (const m of landmarkMarkers) { (v.landmark && zoomOk) ? m.show?.() : m.hide?.() }
  for (const m of sysDeviceMarkers) { (v.sysDevice && zoomOk) ? m.show?.() : m.hide?.() }
}

// 2026-06-01: 加载静态图层数据 (标识物 + 系统设备 outdoor 位置)
async function loadStaticLayers() {
  if (!projectId.value) return
  try {
    const r = await api.get(`/api/projects/${projectId.value}/outdoor-building-markers`)
    landmarkData.value = Array.isArray(r) ? r : (r.items || [])
  } catch (e) { console.error('[RTP] load landmarks failed', e) }
  try {
    const r = await api.get(`/api/devices/positionable?mode=outdoor&project_id=${projectId.value}`)
    sysDeviceData.value = Array.isArray(r) ? r : (r.items || [])
  } catch (e) { console.error('[RTP] load positionable devices failed', e) }
}

// 静态 marker 图标 HTML (icon_asset: image / 'emoji:X' / 无 → fallback)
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
  el.className = `rt-static rt-static--${kind}`
  el.title = name || (kind === 'landmark' ? '标识物' : '系统设备')
  el.innerHTML = _staticIconHtml(iconAsset, 26, kind === 'landmark' ? '🏷️' : '📡')
  return el
}

// 渲染静态层 (outdoor 才渲染; 先清旧, 再按数据建 marker, 默认隐藏由 applyLayerVisibility 控制 show/hide)
function renderStaticLayers() {
  const m = map.value
  if (!m) return
  for (const mk of landmarkMarkers) m.remove(mk)
  landmarkMarkers.length = 0
  for (const mk of sysDeviceMarkers) m.remove(mk)
  sysDeviceMarkers.length = 0
  if (mode.value !== 'outdoor') return

  for (const bm of landmarkData.value) {
    const pos = bm.outdoor_pos
    if (!Array.isArray(pos) || pos[0] == null || pos[1] == null) continue
    const el = _createStaticEl(bm.icon_asset, bm.name, 'landmark')
    const mk = new window.AMap.Marker({
      position: [pos[0], pos[1]], content: el,
      offset: new window.AMap.Pixel(-13, -13), zIndex: 60,
    })
    mk.hide()
    m.add(mk)
    landmarkMarkers.push(mk)
  }
  for (const d of sysDeviceData.value) {
    // Device.to_dict() 暴露的是 pos:[lng,lat] (不是 position_lng/lat)
    const pos = d.pos
    if (!Array.isArray(pos) || pos[0] == null || pos[1] == null) continue
    const el = _createStaticEl(d.icon_asset, d.name, 'sysdev')
    const mk = new window.AMap.Marker({
      position: [pos[0], pos[1]], content: el,
      offset: new window.AMap.Pixel(-13, -13), zIndex: 60,
    })
    mk.hide()
    m.add(mk)
    sysDeviceMarkers.push(mk)
  }
  applyLayerVisibility()
}

watch(layerVisibility, (v) => {
  try { localStorage.setItem(STORAGE_LAYERS, JSON.stringify(v)) } catch (_) {}
  applyLayerVisibility()
}, { deep: true })

// 2026-06-01: zoom 跨 16 边界 → 更新 标识物/系统设备 静态层显隐 (区域大头针由 LocationMapBase 自管)
watch(currentZoom, _applyZoomGatedLayers)

// ===== Derived =====
// Sprint 1 修订: mock 模式下设备 ID (101-104) 跟真实 devices 不重合, 合成 ghost device meta
// 从 mock service 拿固定的 meta 列表, 跟 positions 联动
const MOCK_DEVICE_META = getMockDeviceMeta()
const ghostDevices = computed(() => {
  const realIds = new Set(devices.value.map(d => d.device_id))
  // 2026-06-05 修 #2: 与 HistoryTrajectory 一致 — 含全部不在真实库的 mock 对讲机, 不再按"当前有位置"过滤.
  // 这样未绑定 mock 机 (101-104) 在"未绑定" tab 正确显示 = 4 (此前 RTP 位置门控导致显 0, 与历史轨迹页不一致).
  // 地图 marker 仍按位置过滤 (refreshOutdoorMarkers 内 guard: 无 outdoor pos 跳过), 不会渲染空位 marker.
  return MOCK_DEVICE_META.filter(m => !realIds.has(m.device_id))
})

const allDevices = computed(() => [...devices.value, ...ghostDevices.value])

// S2 T10: device_id → personnel 反查 map (用于 DeviceMarkerTooltip hover 时显示关联人员)
const personnelByDeviceId = computed(() => {
  const m = {}
  for (const p of personnel.value) {
    for (const b of (p.active_bindings || [])) {
      if (b.device_id != null && !m[b.device_id]) m[b.device_id] = p
    }
  }
  return m
})

const enrichedDevices = computed(() => allDevices.value.map(d => {
  // S2 fix: 真实 Device.to_dict 用 id 字段, mock 用 device_id, 统一为 device_id 给下游 (trackedDevices/markerRenderer 都按 d.device_id find)
  const did = d.device_id ?? d.id
  const pos = positions.value[did] || null
  return {
    ...d,
    device_id: did,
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

// RTP-PL S2 T9: trackedChips — 派生 TrackingChipBar 用的 chip 数据 (按用户跟踪的实体: person/device).
// 2026-06-01: isPrimary → isFocus (激活聚焦). 这是"跟踪集合"全量, 下拉用; 卡片显示用 visibleChips.
// 形态: [{ key, kind, name, badge, isFocus, status }]
const trackedChips = computed(() => {
  const out = []
  const keys = Array.from(tracking.trackedKeysSet)   // Set<string>
  for (const key of keys) {
    const [kind, idStr] = key.split(':')
    const id = Number(idStr)
    if (kind === 'person') {
      const p = personnel.value.find(x => x.id === id)
      if (!p) continue
      const talkieBindings = (p.active_bindings || []).filter(b =>
        allDevices.value.find(d => (d.id ?? d.device_id) === b.device_id && d.product_type === '对讲机'),
      )
      // status: 任一对讲机在线 → online; 任一 alarm → alarm; 全离线 → offline
      let status = 'offline'
      for (const b of talkieBindings) {
        const ed = enrichedDevices.value.find(d => d.device_id === b.device_id)
        if (!ed) continue
        if (ed._status === 'alarm') { status = 'alarm'; break }
        if (ed._status === 'online') status = 'online'
      }
      out.push({
        key,
        kind: 'person',
        name: p.name || `人员 ${id}`,
        badge: talkieBindings.length > 1
          ? `${talkieBindings.length} 台`
          : (talkieBindings[0]?.talkie_id ? `#${talkieBindings[0].talkie_id}` : ''),
        isFocus: tracking.focusKey === key,
        status,
      })
    } else if (kind === 'device') {
      const ed = enrichedDevices.value.find(d => d.device_id === id)
      if (!ed) continue
      out.push({
        key,
        kind: 'device',
        name: ed.name || `对讲机 ${id}`,
        badge: ed.talkie_id ? `#${ed.talkie_id}` : '',
        isFocus: tracking.focusKey === key,
        status: ed._status || 'online',
      })
    }
  }
  return out
})

// 2026-06-01: 卡片实际显示的 chip = 跟踪集合中未被隐藏的子集
const visibleChips = computed(() =>
  trackedChips.value.filter(c => !cardHiddenKeys.value.has(c.key))
)

// Sprint 1.5: indoor 模式由 IndoorViewEmbedded 接管. currentFloorId 仅留作"outdoor 选了 indoor 设备时的 initialFloorId 暗示"
const currentFloorId = ref(null)

// Sprint 2.6: indoor 模式给 OverviewPanel 显示 "区域名 · 楼层名"
// areaName 来自 areas.value (已加载), floorLabel 来自 LocationMapBase._cachedAreas (含 floors 字段)
const indoorContext = computed(() => {
  if (mode.value !== 'indoor') return null
  const area = areas.value.find(a => a.id === selectedAreaId.value)
  let floorLabel = ''
  if (currentFloorId.value && baseRef.value?.getCachedAreas) {
    const cachedAreas = baseRef.value.getCachedAreas()
    const cachedArea = cachedAreas.find(a => a.id === selectedAreaId.value)
    const floor = cachedArea?.floors?.find(f => f.id === currentFloorId.value)
    floorLabel = floor?.name || `F${currentFloorId.value}`
  }
  return {
    areaName: area?.name || '',
    floorLabel,
    areaStats: null,  // 后续 sprint 接 areaStats API
  }
})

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
  // 定位分布 presence
  try {
    presence.value = await positionsService.getProjectPresence(projectId.value)
  } catch (e) {
    console.error('[RealtimePositioning] presence failed', e)
  }
  // RTP-PL S1: 加载人员 + 部门 (失败不阻塞主流程)
  try {
    const [pp, dp] = await Promise.all([
      api.get(`/api/personnel?project_id=${projectId.value}`),
      api.get(`/api/departments?project_id=${projectId.value}`),
    ])
    personnel.value = Array.isArray(pp) ? pp : (pp.items || [])
    departments.value = Array.isArray(dp) ? dp : (dp.items || [])
  } catch (e) {
    console.error('[RealtimePositioning] load personnel/departments failed', e)
  }
  // 2026-06-01: 静态图层 (标识物 + 系统设备); 加载完若地图已就绪则渲染
  await loadStaticLayers()
  if (map.value) renderStaticLayers()
}

// ===== map ready =====
async function onMapReady(mapInst) {
  map.value = mapInst
  cluster = createCluster(mapInst)
  // 2026-06-01: 幽灵拖尾已彻底移除 (3D 矢量逐帧重投影卡顿). 跟踪状态改用 marker 醒目环 + "跟踪中"标签.
  refreshOutdoorMarkers()
  // Sprint 3.2: MapToolbar zoom 数值显示
  currentZoom.value = mapInst.getZoom()
  const _onZoomUpdate = () => { currentZoom.value = mapInst.getZoom() }
  mapInst.on('zoomend', _onZoomUpdate)
  mapInst.on('zoomchange', _onZoomUpdate)
  // #1: 在地图容器上监听滚轮 — 到 20x 顶格后继续上推则进入区域 (passive 只观测, 不拦高德缩放)
  const wheelEl = baseRef.value?.getMapContainer?.()
  if (wheelEl) {
    wheelEl.addEventListener('wheel', onMapWheel, { passive: true, capture: true })
    _wheelEl = wheelEl
  }
  startStream()
  // 2026-06-01: 静态图层 (标识物 + 系统设备) — 数据若已加载则渲染
  renderStaticLayers()
  // S4.3: 应用初始 layer visibility
  applyLayerVisibility()
}

// ===== SSE 接入 =====
function startStream() {
  if (!projectId.value) return
  sseHandle = positionsService.streamPositions(projectId.value, {
    onUpdate: ({ items }) => {
      for (const it of items) {
        positions.value[it.device_id] = it
      }
      refreshOutdoorMarkers()
      refreshIndoorMarkers()
      // 2026-05-28 用户规则: 跟踪时地图不动 (除用户手动拖动/缩放/旋转), 不再 followPrimary auto-pan.
      // 聚焦对象移动效果由 marker 自更新 (醒目环 + 标签) 呈现, 拖尾已移除.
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

// Sprint 1.6 修 pre-existing bug: refreshIndoorMarkers 被 SSE handler 调用但从未定义,
// 每次 SSE tick 都抛 ReferenceError 打断 followPrimary/liveOn 更新.
// indoor markers 由 IndoorViewEmbedded 自管, 这里留 no-op 兜底即可.
function refreshIndoorMarkers() { /* no-op: indoor markers managed by IndoorViewEmbedded */ }

// ===== Outdoor markers 刷新 =====
// 定位误差圈 helper (米→px, 与室内 SVG 渐变同观感; 只在 zoom 结束重算尺寸, 平移不重算)
function _accRadiusPx(meters) {
  try { const mpp = map.value.getResolution(); if (mpp > 0) return Math.max(4, meters / mpp) } catch (_) {}
  return 20
}
function _sizeAccEl(el, rpx) {
  if (!el) return
  el.style.width = (rpx * 2) + 'px'
  el.style.height = (rpx * 2) + 'px'
}
let _accZoomBound = false
function _bindAccZoom() {
  if (_accZoomBound || !map.value) return
  _accZoomBound = true
  map.value.on('zoomend', () => {
    for (const [, cc] of outdoorAccCircles) {
      const rpx = _accRadiusPx(cc._accMeters || 0)
      cc.setOffset(new window.AMap.Pixel(-rpx, -rpx))
      _sizeAccEl(cc.getContent(), rpx)
    }
  })
}

// 2026-06-05 #3: 按 device 当前实时位置把 hover tooltip 钉到 marker 上方 (viewport 像素).
// 关键: 读 positions.value[did] (实时), 不用 marker 创建时闭包捕获的旧 d._position.
function _pinHoverPosition(did) {
  const lp = positions.value[did]
  if (!map.value || !lp?.outdoor) { hoverPosition.value = null; return }
  try {
    const pixel = map.value.lngLatToContainer(new window.AMap.LngLat(lp.outdoor.lng, lp.outdoor.lat))
    const mapElNode = baseRef.value?.getMapContainer?.()
    if (mapElNode && pixel) {
      const rect = mapElNode.getBoundingClientRect()
      hoverPosition.value = { x: rect.left + pixel.x, y: rect.top + pixel.y }
    }
  } catch (_) { hoverPosition.value = null }
}

function refreshOutdoorMarkers() {
  if (!map.value || mode.value !== 'outdoor') {
    for (const [, mk] of outdoorMarkers) map.value?.remove(mk)
    outdoorMarkers.clear()
    for (const [, cc] of outdoorAccCircles) map.value?.remove(cc)
    outdoorAccCircles.clear()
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
    // 2026-06-01: marker 聚焦环 (方案 A) — 复用 rt-marker--primary CSS, 触发源改为"激活聚焦对象的 device"
    const isPrimary = tracking.focusDeviceIds.includes(d.device_id)
    const stale = !!pos.is_stale

    const _person = personnelByDeviceId.value[d.device_id] || null
    const _dispName = (_person && _person.name) || d.name || ''
    const _initial = (_dispName || '?').trim().charAt(0).toUpperCase()
    const did = d.device_id
    let mk = outdoorMarkers.get(did)
    if (!mk) {
      const el = createMarkerEl({ device: d, status, selected, isPrimary, stale, suppressAlarm: true, pin: true, name: _dispName, initial: _initial, isPerson: !!_person })
      el.addEventListener('click', () => selectDevice(did, { addToTrack: true }))
      el.addEventListener('mouseenter', () => {
        // 2026-06-05 修 #3: hover 用实时数据/位置, 不用闭包旧 d (SSE 移动后 marker 已不在原处)
        hoverDevice.value = enrichedDevices.value.find(x => x.device_id === did) || d
        _pinHoverPosition(did)
      })
      el.addEventListener('mouseleave', () => { hoverDevice.value = null })
      mk = new window.AMap.Marker({
        position: [pos.outdoor.lng, pos.outdoor.lat],
        content: el,
        offset: new window.AMap.Pixel(0, 0),
        extData: { device_id: d.device_id, status, el },
        zIndex: selected ? 200 : 100,
      })
      map.value.add(mk)  // Sprint 1: AMap.MarkerCluster 在 AMap 2.0 不自动 add, 必须显式. cluster.setMarkers 仍调用以便后续接入聚合
      outdoorMarkers.set(d.device_id, mk)
    } else {
      mk.setPosition([pos.outdoor.lng, pos.outdoor.lat])
      const ext = mk.getExtData()
      updateMarkerEl(ext.el, { status, selected, isPrimary, stale, suppressAlarm: true, name: _dispName, initial: _initial, isPerson: !!_person })
      mk.setExtData({ ...ext, status })
      mk.setzIndex?.(selected ? 200 : 100)
      // 2026-06-05 #3: 该 marker 正被 hover 且位置变了 → 同步钉位, 让 tooltip 跟随移动的 marker
      if (hoverDevice.value && hoverDevice.value.device_id === did) _pinHoverPosition(did)
    }
    // 定位误差圈 (accuracy_m 米半径 → px, DOM radial-gradient, 与室内同款; 平移走 GPU, 仅 zoom 结束 resize)
    const acc = Number(pos.accuracy_m) > 0 ? Number(pos.accuracy_m) : null
    let cc = outdoorAccCircles.get(d.device_id)
    if (acc) {
      const rpx = _accRadiusPx(acc)
      if (!cc) {
        const cel = document.createElement('div')
        cel.className = 'rt-acc-circle'
        cc = new window.AMap.Marker({
          position: [pos.outdoor.lng, pos.outdoor.lat], content: cel,
          offset: new window.AMap.Pixel(-rpx, -rpx), zIndex: 50, bubble: true,
        })
        cc._accMeters = acc
        map.value.add(cc)
        outdoorAccCircles.set(d.device_id, cc)
        _sizeAccEl(cel, rpx)
      } else {
        cc._accMeters = acc
        cc.setPosition([pos.outdoor.lng, pos.outdoor.lat])
        cc.setOffset(new window.AMap.Pixel(-rpx, -rpx))
        _sizeAccEl(cc.getContent(), rpx)
      }
      _bindAccZoom()
    } else if (cc) {
      map.value.remove(cc); outdoorAccCircles.delete(d.device_id)
    }
    toCluster.push(mk)
  }
  for (const [id, mk] of outdoorMarkers) {
    if (!wantedIds.has(id)) {
      map.value.remove(mk)
      outdoorMarkers.delete(id)
      const cc = outdoorAccCircles.get(id)
      if (cc) { map.value.remove(cc); outdoorAccCircles.delete(id) }
    }
  }
  // Sprint 1 G-发现: AMap.MarkerCluster 在我们的 AMap 2.0 环境下不会自动 add markers
  // 改为先 map.add(marker) 兜底 + cluster.setMarkers() 接管显示. 若 cluster 移除 marker (高密度场景),
  // 退化为无聚合直接展示 — 4 个 mock 设备演示无影响, 真后端大数据量再调优.
  cluster?.setMarkers(toCluster)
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

// RTP-PL S1: PersonnelListPanel 的 click-row/hover-row → 复用现有 device 流程
// key 形如 'person:123' / 'device:456', 解析后转 device_id
function _parseRowKey(key) {
  if (!key) return null
  const [kind, id] = String(key).split(':')
  return { kind, id: Number(id) }
}
function onClickRow(key) {
  const parsed = _parseRowKey(key)
  if (!parsed) return
  if (parsed.kind === 'device') {
    selectDevice(parsed.id, { addToTrack: false })
    return
  }
  // person:X → 取该人 active_bindings 第一个对讲机
  const p = personnel.value.find(x => x.id === parsed.id)
  if (!p) return
  const firstBinding = (p.active_bindings || []).find(
    b => devices.value.find(d => d.id === b.device_id && d.product_type === '对讲机')
  )
  if (firstBinding) selectDevice(firstBinding.device_id, { addToTrack: false })
}

// RTP-PL S2 T6/T8: open-detail → 打开 PersonnelDetailDrawer.
// T8.1 (2026-05-29): 卡片垂直位置跟随点击的 button (列表行内 → 按钮), 高度自适应内容.
function onOpenDetail(key, btnEl) {
  if (!key) return
  drawerActiveKey.value = key
  drawerOpen.value = true
  if (btnEl && typeof btnEl.getBoundingClientRect === 'function') {
    const wrap = btnEl.closest('.realtime__map-wrap--immersive')
      || document.querySelector('.realtime__map-wrap--immersive')
    if (wrap) {
      const wrapTop = wrap.getBoundingClientRect().top
      const btnTop = btnEl.getBoundingClientRect().top
      // 至少留 8px, 不超过 wrap 顶部
      drawerTop.value = Math.max(8, btnTop - wrapTop)
    }
  }
}

// RTP-PL S2 T6: 跟踪 toggle — person 时先 register expanded device_ids, 让 markerRenderer/trail 兼容 getter 派生
function onTrackToggle(key) {
  if (tracking.isTracked(key)) {
    tracking.untrack(key)
    return
  }
  const parsed = _parseRowKey(key)
  if (!parsed) return
  let deviceIds = []
  if (parsed.kind === 'person') {
    const p = personnel.value.find(x => x.id === parsed.id)
    if (p) {
      deviceIds = (p.active_bindings || [])
        .filter(b => allDevices.value.find(d => d.id === b.device_id && d.product_type === '对讲机'))
        .map(b => b.device_id)
    }
  } else if (parsed.kind === 'device') {
    deviceIds = [parsed.id]
  }
  tracking.registerExpandedDeviceIds(key, deviceIds)
  const ok = tracking.track(key)
  if (!ok) toast(`已达 ${tracking.MAX_TRACKED} 个上限, 请先取消其他`)
}

// RTP-PL S2 T8: 收藏 toggle (走 favoritesStore)
function onFavoriteToggle(key) {
  favorites.toggle(key)
}

// RTP-PL S2 T8: 详情卡 历史 按钮跳 /location-map/history — 从复合 key 解析出 device_id
function onJumpHistoryFromKey(key) {
  const parsed = _parseRowKey(key)
  if (!parsed) return
  if (parsed.kind === 'device') {
    onJumpHistory(parsed.id)
    return
  }
  const p = personnel.value.find(x => x.id === parsed.id)
  if (!p) return
  const firstBind = (p.active_bindings || []).find(
    b => allDevices.value.find(d => (d.id ?? d.device_id) === b.device_id && d.product_type === '对讲机')
  )
  if (firstBind) onJumpHistory(firstBind.device_id)
}

// RTP-PL S2 T7: 一键定位 — outdoor panTo+halo / indoor enterIndoor+floor+halo
async function locateEntity(key) {
  await _locateEntityHelper(key, {
    personnel: personnel.value,
    devices: allDevices.value,
    positions: positions.value,
    mode,
    selectedAreaId,
    currentFloorId,
    map: () => map.value,
    onRequestEnterIndoor,
    onRequestExitIndoor,
    toast,
  })
}

function onHoverRow(key) {
  // 2026-06-05 用户要求: 列表悬浮不再弹地图信息框, tooltip 仅在地图对象 hover 时出现.
  // 保留空实现以兼容 PersonnelListPanel 的 @hover-row emit (地图 marker hover 仍走 mouseenter→hoverDevice).
  void key
}

function onHoverDevice(deviceId) {
  if (!deviceId) { hoverDevice.value = null; return }
  const d = enrichedDevices.value.find(x => x.device_id === deviceId)
  hoverDevice.value = d
}
function onTrack(id) { selectDevice(id, { addToTrack: true }) }
function onUntrack(id) { tracking.untrack(id) }

// ===== 2026-06-01: 激活聚焦交互 (取代"主目标") =====
// 点 chip 主体 → toggle 聚焦.
//   新聚焦/切换: 关旧拖尾 + 居中一次 + 种下该对象拖尾 + 波形环一次 (marker 聚焦环由 focusKey watch 刷).
//   再点同一个: 取消聚焦 (拖尾由 focusKey watch 清).
async function onChipFocus(key) {
  const nowFocus = tracking.toggleFocus(key)   // true=已聚焦, false=已取消
  if (!nowFocus) return
  // 2026-06-02: 聚焦 = 把页面切到对象所在位置.
  //   复用 locateEntity: 室内对象 → 进区域+楼层 (cinematic) + halo; 室外对象 → halo (不强制 pan).
  //   室内的持久波纹 + 跨楼层跟随由 IndoorViewEmbedded 读 :focus-device-ids 接管.
  await locateEntity(key)
  if (mode.value === 'outdoor') {
    _centerOnFocus()                            // 室外额外居中一次
    _pulseHalo(tracking.focusDeviceIds)         // 室外波形环一次 (室内 marker 由 indoor 持久波纹处理)
  }
}

// 卡片"取消"按钮: 从卡片隐藏 + 若正被聚焦则关闭地图跟踪 (清聚焦 → 拖尾/光环由 focusKey watch 清).
// 不取消跟踪集合 (人员列表跟踪 tab 不动), 之后可在 ▾ 下拉重新勾回卡片再点 chip 聚焦.
function onCardRemove(key) {
  const next = new Set(cardHiddenKeys.value)
  next.add(key)
  cardHiddenKeys.value = next
  if (tracking.focusKey === key) tracking.clearFocus()
}
// 下拉勾选: 切换卡片显示/隐藏
function onCardToggle(key) {
  const next = new Set(cardHiddenKeys.value)
  if (next.has(key)) next.delete(key)
  else next.add(key)
  cardHiddenKeys.value = next
}
// 图层按钮: 记录"图层"按钮矩形作锚点 + toggle popover
function onOpenLayers(rect) {
  if (layerPopoverOpen.value) { layerPopoverOpen.value = false; return }
  layerAnchorRect.value = rect || null
  layerPopoverOpen.value = true
}

// 居中一次到聚焦对象 (仅此用户主动动作改地图视野; 后续 SSE 位置更新仍"地图不动").
// 2026-06-01: 用 setCenter 即时居中 (取代 panTo 动画 — 动画期间逐帧重投影 marker 卡顿).
function _centerOnFocus() {
  if (!map.value || mode.value !== 'outdoor') return
  for (const id of tracking.focusDeviceIds) {
    const pos = positions.value[id]
    if (pos?.mode === 'outdoor' && pos.outdoor) {
      map.value.setCenter([pos.outdoor.lng, pos.outdoor.lat])
      return
    }
  }
}
// 波形环一次 (复用 markerRenderer.css 的 is-locate-halo 水波纹, 3s 后撤)
function _pulseHalo(deviceIds) {
  if (!deviceIds || deviceIds.length === 0) return
  const sel = deviceIds.map(id => `[data-device-id="${id}"]`).join(', ')
  const els = document.querySelectorAll(sel)
  els.forEach(el => el.classList.add('is-locate-halo'))
  setTimeout(() => els.forEach(el => el.classList.remove('is-locate-halo')), 3000)
}

// 聚焦变化 → 同步 marker 聚焦环 / "跟踪中"标签 + 聚合 blob 的"跟踪中"标记
watch(() => tracking.focusKey, () => {
  cluster?.setFocusIds?.(tracking.focusDeviceIds)
  refreshOutdoorMarkers()
})

// 跟踪集合变化 → 清理已不在集合的 cardHiddenKeys (避免幽灵隐藏项)
watch(() => tracking.trackedKeysSet, (set) => {
  if (cardHiddenKeys.value.size === 0) return
  const next = new Set()
  for (const k of cardHiddenKeys.value) if (set.has(k)) next.add(k)
  if (next.size !== cardHiddenKeys.value.size) cardHiddenKeys.value = next
}, { deep: true })

watch(() => tracking.lastFullError, (t) => {
  if (t) toast(`已达 ${tracking.MAX_TRACKED} 个上限, 请先取消其他`)
})

// ===== 模式切换 (智能跟随) =====
// Sprint 1.5: indoor 由 IndoorViewEmbedded 接管, smart follow 只处理 outdoor 方向回退 (清地图状态)
watch(mode, async (newMode, oldMode) => {
  if (newMode === oldMode) return
  if (newMode === 'outdoor') {
    // 回 outdoor: 等下一帧 LocationMapBase 重挂后刷 markers
    await nextTick()
    refreshOutdoorMarkers()
    renderStaticLayers()   // 2026-06-01: 重建静态层 (indoor 时被清)
  }
})

watch(selectedAreaId, (id) => {
  if (mode.value !== 'indoor' || !id) return
  const area = areas.value.find(a => a.id === id)
  if (area) baseRef.value?.enterIndoor(area)
})

// 2026-06-01 #1: 双击区域进入 → 镜头拉近俯冲 (origin = 该区域中心)
function onAreaDblclick(area) {
  _doEnterIndoor(area.id, { dive: true })
}

// Sprint 2: indoor 进入由 onRequestEnterIndoor 走 cinematic transition 处理.
// 这个 LocationMapBase 的 indoor:enter emit 现在只做 building → defaultFloor 同步
// (S1 LocationMapBase 内部 enterIndoor 仍 emit 此事件)
function onIndoorEnter(building) {
  const floors = building.floors || []
  const basis = floors.find(f => f.is_basis)
  const sortedPositive = floors.filter(f => (f.floor_num ?? 0) >= 1).sort((x, y) => (x.floor_num || 0) - (y.floor_num || 0))
  const defaultFloor = basis || sortedPositive[0] || floors[0]
  currentFloorId.value = defaultFloor?.id || null
  selectedAreaId.value = building.id
}
function onIndoorExit() {
  mode.value = 'outdoor'
  currentFloorId.value = null
}

// 工具: 预加载图片 (Promise, 失败/超时不阻塞继续)
function _preloadImage(url, timeoutMs = 2000) {
  return new Promise((resolve) => {
    const img = new Image()
    let done = false
    const finish = () => { if (!done) { done = true; resolve() } }
    img.onload = finish
    img.onerror = finish
    setTimeout(finish, timeoutMs)
    img.src = url
  })
}

// Sprint 2 (v3): cinematic transition enter
// 设计原则: outdoor 地图视野从头到尾**不动** (不调 setZoomAndCenter/setPitch).
// 进入前先 preload 默认楼层图片, 避免 IndoorView mount 后 <img> progressive 半图.
// 2026-06-01: 公共进入体. dive=true → 镜头拉近俯冲 (#1 双击 / #2 缩放); dive=false → 雾化淡入 (#3 卡片选 / 室内按钮)
async function _doEnterIndoor(areaId, { dive = false, targetFloorId = null } = {}) {
  if (transitionInFlight.value) return
  if (!areaId) return
  const area = areas.value.find(a => a.id === areaId)
  if (!area) return

  transitionInFlight.value = true
  selectedAreaId.value = areaId
  // 进入提示 (覆盖在拉近/雾化动画之上)
  enteringText.value = `正在进入 ${area.name || '该'} 区域室内模式`

  // outdoor markers 集体淡出 (走 CSS class)
  const fadeOutdoor = (v) => {
    for (const [, mk] of outdoorMarkers) {
      const el = mk.getExtData?.()?.el
      if (el) el.classList.toggle('rt-marker--faded', v < 1)
    }
  }

  // 预加载默认楼层图 — 并行启动 (不阻塞动画开始), midpoint 前再 await, 确保挂载时图已 cache (避免半图)
  // 2026-06-01: 之前在动画前 await 导致双击后先卡顿再突现, 看不到进入动画 → 改并行
  const cachedAreas = baseRef.value?.getCachedAreas?.() || []
  const fullArea = cachedAreas.find(a => a.id === areaId)
  let preloadPromise = Promise.resolve()
  if (fullArea) {
    const floors = fullArea.floors || []
    const basis = floors.find(f => f.is_basis)
    const sortedPositive = floors.filter(f => (f.floor_num ?? 0) >= 1).sort((x, y) => (x.floor_num || 0) - (y.floor_num || 0))
    // 定位带目标楼层时预加载该层图 (而非基准层), 避免进入后再换层闪图
    const targetFloor = targetFloorId != null ? floors.find(f => f.id === targetFloorId) : null
    const defaultFloor = targetFloor || basis || sortedPositive[0] || floors[0]
    if (defaultFloor?.id) {
      preloadPromise = _preloadImage(`/api/floors/${defaultFloor.id}/image`, 3000)
    }
  }

  const enterMidpoint = async () => {
    // mount IndoorViewEmbedded (mode='indoor' 触发 v-if).
    // targetFloorId 有值(定位进入) → 落该层; 无值(双击/滚轮/室内按钮) → null 让 IndoorView 自选基准层.
    await preloadPromise            // 动画跑完后确保室内图已加载再挂载
    currentFloorId.value = targetFloorId ?? null
    mode.value = 'indoor'
    await nextTick()
  }
  const enterComplete = async () => { transitionInFlight.value = false; enteringText.value = '' }

  if (dive) {
    const originPx = baseRef.value?.getAreaScreenPoint?.(fullArea || area) || null
    await enterIndoorWithZoomDive({
      setFogOpacity: (v) => baseRef.value?.setFogOpacity?.(v),
      setOutdoorMarkerOpacity: fadeOutdoor,
      setMapScale: (o, s) => baseRef.value?.setMapScale?.(o, s),
      originPx,
      onMidpoint: enterMidpoint,
      onComplete: enterComplete,
    })
  } else {
    await enterIndoorWithTransition({
      setFogOpacity: (v) => baseRef.value?.setFogOpacity?.(v),
      setOutdoorMarkerOpacity: fadeOutdoor,
      onMidpoint: enterMidpoint,
      onComplete: enterComplete,
    })
  }
}

// ModeCapsule 的 [室内] 按钮 / #3 区域下拉 → 雾化淡入 (无目标楼层 → 基准层);
// locate 调用时带 targetFloorId → 进目标对象所在楼层
function onRequestEnterIndoor(areaId, targetFloorId = null) {
  _doEnterIndoor(areaId, { dive: false, targetFloorId })
}

// ===== #1: 放大到 20x 顶格后"继续放大"(滚轮再上推) → 进入区域 (单区域直接进, 多区域弹窗) =====
const ZOOM_ENTER_AT = 19.99   // 地图 zooms 上限 20; ≥此值即视为"已放大到 20x"
const areaPickOpen = ref(false)
const areaPickList = ref([])
let _zoomEnterCooldown = false   // 防一次滚轮手势多次触发 / 退出后惯性立刻复触发

function _triggerZoomEntry() {
  if (mode.value !== 'outdoor' || transitionInFlight.value || areaPickOpen.value) return
  const inView = _areasInViewport()
  if (inView.length === 1) {
    _doEnterIndoor(inView[0].id, { dive: true })
  } else if (inView.length > 1) {
    areaPickList.value = inView.map(a => ({
      id: a.id, name: a.name, floorCount: Array.isArray(a.floors) ? a.floors.length : 0,
    }))
    areaPickOpen.value = true
  }
  // 0 个: 不进入
}
// 滚轮上推(放大意图)且已在 20x 顶格 → 触发进入流程; 未到 20x 时不拦, 正常放大
function onMapWheel(e) {
  if (!e || e.deltaY >= 0) return                          // 只关心放大 (deltaY<0)
  if (_zoomEnterCooldown) return
  if (mode.value !== 'outdoor' || transitionInFlight.value || areaPickOpen.value) return
  if ((currentZoom.value ?? 0) < ZOOM_ENTER_AT) return     // 未到 20x: 让高德正常放大
  _zoomEnterCooldown = true
  setTimeout(() => { _zoomEnterCooldown = false }, 1200)
  _triggerZoomEntry()
}
function _armZoomEnterCooldown(ms = 1000) {
  _zoomEnterCooldown = true
  setTimeout(() => { _zoomEnterCooldown = false }, ms)
}
function _areasInViewport() {
  const mapInst = map.value
  if (!mapInst) return []
  let bounds
  try { bounds = mapInst.getBounds() } catch (_) { return [] }
  if (!bounds) return []
  const cached = baseRef.value?.getCachedAreas?.() || []
  const out = []
  for (const a of cached) {
    if (!(Array.isArray(a.floors) && a.floors.length > 0)) continue   // 仅可进 (有楼层) 的区域
    const lng = a.center?.[0] ?? a.center_lng ?? a.bounds?.center?.[0]
    const lat = a.center?.[1] ?? a.center_lat ?? a.bounds?.center?.[1]
    if (lng == null || lat == null) continue
    try {
      if (bounds.contains(new window.AMap.LngLat(lng, lat))) out.push(a)
    } catch (_) { /* skip */ }
  }
  return out
}
function closeAreaPick() { areaPickOpen.value = false; areaPickList.value = [] }
function onAreaPickChoose(id) {
  closeAreaPick()
  _doEnterIndoor(id, { dive: true })
}

// Sprint 2 (v3): cinematic transition exit
// outdoor 视野从未被修改, 无需复位; 仅 fog/markers 复现 + IndoorView unmount.
async function onRequestExitIndoor() {
  if (transitionInFlight.value) return
  if (mode.value !== 'indoor') return
  transitionInFlight.value = true

  const fadeOutdoor = (v) => {
    for (const [, mk] of outdoorMarkers) {
      const el = mk.getExtData?.()?.el
      if (el) el.classList.toggle('rt-marker--faded', v < 1)
    }
  }

  await exitIndoorWithTransition({
    setFogOpacity: (v) => baseRef.value?.setFogOpacity?.(v),
    setOutdoorMarkerOpacity: fadeOutdoor,
    onMidpoint: async () => {
      mode.value = 'outdoor'
      currentFloorId.value = null
      await nextTick()
    },
    onComplete: async () => {
      transitionInFlight.value = false
      // #4: 退出后区域下拉恢复"未选择"
      selectedAreaId.value = null
      // 保险: 复位 map 拉近 transform (正常进入已复位, 防异常残留把 outdoor 卡在放大态)
      baseRef.value?.setMapScale?.(null, 1)
      // 退出后仍在 20x → 短暂冷却, 防惯性滚轮立刻又被吸进去
      _armZoomEnterCooldown(1000)
    },
  })
}

// IndoorViewEmbedded 退出 → 走 cinematic exit
function onIndoorViewExit() {
  onRequestExitIndoor()
}

// 2026-05-28 用户规则: 取消 followPrimary auto-pan, 跟踪不主动改地图视野.
// fitAllTracked (用户主动点 "全部框选") 仍保留, flyToArea (用户主动点区域) 也保留.

// Sprint 1.5: fitAllTracked 仅 outdoor 有效 (indoor 由 IndoorViewEmbedded 自管视图)
function fitAllTracked() {
  if (!map.value || tracking.tracked.length < 2 || mode.value !== 'outdoor') return
  const pts = tracking.tracked
    .map(id => positions.value[id])
    .filter(p => p?.mode === 'outdoor' && p.outdoor)
    .map(p => [p.outdoor.lng, p.outdoor.lat])
  if (pts.length < 2) return
  map.value.setFitView(pts.map(([lng, lat]) =>
    new window.AMap.Marker({ position: new window.AMap.LngLat(lng, lat), content: '' })
  ), false, [60, 60, 60, 60])
}

// Sprint 3.2: MapToolbar handlers (用户主动触发的视野改动, 跟"跟踪不动" 不矛盾)
function onResetView() {
  baseRef.value?.fitMapToAreas?.()
}
// 2026-06-01: "跟随"按钮已从实时定位工具栏移除 (show-follow=false), onFollowPrimary 删除.
function onToggleFullscreen() {
  if (document.fullscreenElement) {
    document.exitFullscreen?.()
  } else {
    document.documentElement.requestFullscreen?.()
  }
}

// S4.3 v5 (2026-05-28): 彻底删除测距功能 (AMap MouseTool/RangingTool 在浅色 3D 底图严重卡顿,
// 用户决策放弃). MapToolbar 同步删 showRuler/open-ruler/测距 button.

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
// Sprint 1.5: 跳楼层只设置 mode + selectedAreaId + currentFloorId, IndoorViewEmbedded 接管渲染
function onJumpFloor(deviceId) {
  const pos = positions.value[deviceId]
  if (pos?.mode === 'indoor' && pos.indoor) {
    selectedAreaId.value = pos.indoor.area_id || null
    currentFloorId.value = pos.indoor.floor_id || null
    mode.value = 'indoor'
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
    try { presence.value = await positionsService.getProjectPresence(projectId.value) } catch {}
  }, 10000)
}

onMounted(async () => {
  await loadInitial()
  startStatsRefresh()
  favorites.load()
})

onUnmounted(() => {
  tracking.clear()
  sseHandle?.close?.()
  cluster?.destroy?.()
  if (_wheelEl) { _wheelEl.removeEventListener('wheel', onMapWheel, { capture: true }); _wheelEl = null }
  if (statsTimer) clearInterval(statsTimer)
  if (toastTimer) clearTimeout(toastTimer)
  for (const [, mk] of outdoorMarkers) map.value?.remove?.(mk)
  for (const mk of landmarkMarkers) map.value?.remove?.(mk)
  for (const mk of sysDeviceMarkers) map.value?.remove?.(mk)
})
</script>

<!-- Sprint 2C (2026-05-27): rt-marker CSS 抽到 markerRenderer.css 由 markerRenderer.js 顶部 import,
     这样实时定位 / 历史轨迹 任一入口先 mount 都正确显示 marker. 本组件不再重复定义. -->

<style scoped>
.realtime-positioning {
  width: 100%;
  height: 100%;
  overflow: hidden;
  position: relative;
}

.realtime__map-wrap--immersive {
  position: absolute;
  inset: 0;
  overflow: hidden;
}

/* 2026-05-29: 顶部浮窗水平带 (ModeCapsule / TrackingChipBar / OverviewPanel).
   2026-06-01: MapToolbar 移出顶栏到右下角竖排, 顶栏空间让给 TrackingChipBar.
   :deep() 覆盖各子组件原 position:absolute, 让父 flex 容器接管位置. 子组件本身不动 (避免影响 HistoryTrajectory 复用). */
.realtime__top-bar {
  position: absolute;
  top: 16px;
  left: 16px;
  right: 16px;
  z-index: 45;
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  pointer-events: none;       /* 容器不挡地图 */
}
.realtime__top-bar > * {
  pointer-events: auto;        /* 子浮窗恢复点击 */
}
.realtime__top-bar :deep(.mode-capsule),
.realtime__top-bar :deep(.overview-panel),
.realtime__top-bar :deep(.tracking-bar) {
  position: static !important;
  top: auto !important;
  right: auto !important;
  bottom: auto !important;
  left: auto !important;
  max-width: none !important;  /* 解锁 TrackingChipBar 原本避让右下工具栏的 max-width 限制 */
}
/* 2026-06-01: 跟踪卡片占据顶栏中部空闲宽度 (MapToolbar 已让位), chip 可换行 */
.realtime__top-bar :deep(.tracking-bar) {
  flex: 1 1 auto;
  min-width: 0;
}
/* 2026-05-29: 顶部 4 浮窗透明度调到跟 DeviceMarkerTooltip 一致 (0.96), 避免地图信息透出干扰 */
.realtime__top-bar :deep(.lmg-panel) {
  background: rgba(255, 255, 255, 0.96);
}

/* Sprint 2 v3: Indoor overlay 覆盖 LocationMapBase, LocationMapBase 始终 mount 不销毁 */
.realtime__indoor-overlay {
  position: absolute;
  inset: 0;
  z-index: 20;        /* > LocationMapBase 内 fog (z=5), < ModeCapsule (z=40) */
  overflow: hidden;
}
/* 让 IndoorViewEmbedded 根撑满 overlay 容器 (它内部 .indoor-screen 默认 100vh, 这里用 100% 让位 overlay 容器) */
.realtime__indoor-overlay :deep(.indoor-screen) {
  width: 100%;
  height: 100%;
}

/* 左侧设备列表浮窗: S1 暂用旧 DeviceListPanel, 但浮起来 */
.realtime__list {
  position: absolute;
  top: 72px;     /* 避开顶部胶囊 (16+40+16) */
  left: 16px;
  bottom: 16px;
  height: auto;  /* 覆盖旧 panel 的固定 100% */
  pointer-events: none;             /* T11.6: 让 wrapper 中空区不挡地图 (collapsed fab 周围) */
}
.realtime__list > * {
  pointer-events: auto;             /* 子元素 (list 或 fab) 恢复点击 */
}

/* T8.1 2026-05-29: 详情卡贴 PersonnelListPanel 右边, top 由 inline style 跟随点击 button 高度自适应内容.
   list left:16 width:360 + 12 gap = 388 */
.realtime__drawer {
  position: absolute;
  /* top 由 :style="{ top: drawerTop + 'px' }" 动态设, 默认 72 */
  left: 388px;
  width: 360px;
  height: auto;
  max-height: calc(100vh - 100px);   /* 防超屏: 顶部 drawerTop + 底部至少 16, 总和约 100 */
  pointer-events: none;
}
.realtime__drawer > * { pointer-events: auto; }

/* 旧 DeviceListPanel 内部 absolute 定位需让位浮窗外层 */
.realtime__list :deep(.device-list-panel) {
  position: relative !important;
  height: 100%;
}
/* 旧 DeviceDetailDrawer 内部 absolute 定位需让位浮窗外层, 同时玻璃化 */
.realtime__drawer :deep(.device-detail-drawer) {
  position: relative !important;
  top: auto; right: auto; bottom: auto;
  width: 100%;
  height: 100%;
  border-left: 0;
  border-radius: var(--lmg-panel-radius);
  box-shadow: none;
  background: var(--lmg-panel-bg);
  backdrop-filter: var(--lmg-panel-backdrop);
  -webkit-backdrop-filter: var(--lmg-panel-backdrop);
}

.rt-toast {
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

/* 进入室内过渡提示 */
.entering-tip {
  position: absolute;
  top: 50%; left: 50%;
  transform: translate(-50%, -50%);
  z-index: 1280;
  display: flex; flex-direction: column; align-items: center; gap: 12px;
  padding: 22px 30px;
  background: rgba(17, 24, 39, 0.82);
  backdrop-filter: blur(8px);
  border-radius: 14px;
  box-shadow: 0 12px 40px rgba(8, 15, 40, 0.28);
  color: #fff; font-size: 15px; font-weight: 600;
  pointer-events: none;
  white-space: nowrap;
}
.entering-tip-spinner {
  width: 30px; height: 30px;
  border: 3px solid rgba(255, 255, 255, 0.22);
  border-top-color: #22d3ee;
  border-radius: 50%;
  animation: entering-spin 0.8s linear infinite;
}
@keyframes entering-spin { to { transform: rotate(360deg); } }
.enter-tip-fade-enter-active, .enter-tip-fade-leave-active { transition: opacity 0.25s; }
.enter-tip-fade-enter-from, .enter-tip-fade-leave-to { opacity: 0; }

/* #2: 多区域选择弹窗 */
.area-pick-mask {
  position: absolute; inset: 0;
  background: rgba(8, 15, 40, 0.28);
  backdrop-filter: blur(2px);
  display: flex; align-items: center; justify-content: center;
  z-index: 1300;
  animation: area-pick-fade 0.18s ease-out;
}
@keyframes area-pick-fade { from { opacity: 0; } to { opacity: 1; } }
.area-pick {
  width: 300px; max-height: 60vh;
  display: flex; flex-direction: column;
  overflow: hidden;
  background: rgba(255, 255, 255, 0.97);
}
.area-pick-head {
  display: flex; align-items: center;
  padding: 12px 14px;
  border-bottom: 1px solid rgba(15, 23, 42, 0.06);
}
.area-pick-title { flex: 1; font-weight: 600; font-size: 13px; color: var(--lmg-text-primary); }
.area-pick-close {
  width: 24px; height: 24px; border: 0; background: transparent;
  font-size: 18px; line-height: 1; cursor: pointer; border-radius: 4px;
  color: var(--lmg-text-muted);
}
.area-pick-close:hover { background: var(--lmg-hover-bg); color: var(--lmg-text-primary); }
.area-pick-list { padding: 8px; overflow-y: auto; display: flex; flex-direction: column; gap: 4px; }
.area-pick-item {
  display: flex; align-items: center; justify-content: space-between;
  padding: 10px 12px; border: 1px solid rgba(15, 23, 42, 0.06);
  background: rgba(255, 255, 255, 0.6); border-radius: 8px;
  cursor: pointer; font-size: 13px; color: var(--lmg-text-primary);
  transition: background 0.15s, border-color 0.15s, transform 0.15s;
  text-align: left; font-family: inherit;
}
.area-pick-item:hover {
  background: rgba(6, 182, 212, 0.1);
  border-color: rgba(6, 182, 212, 0.4);
  transform: translateX(3px);
}
.area-pick-name { font-weight: 500; }
.area-pick-meta { font-size: 11px; color: var(--lmg-text-muted); }
</style>

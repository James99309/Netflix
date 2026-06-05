<!--
  OrderDetail.vue — 服务工单 / 工单详情 (沉浸地图重构 2026-06-05).
  顶部信息卡(补全) + 参与人横条(可点击一键定位) + 主体两栏(左执行时间轴 / 右执行定位地图) + 管理员取消.
  右栏「执行定位」: 克隆 DispatchWorkbench 的可操作沉浸地图 (容器化, 非全屏):
    LocationMapBase(可操作) + mode 状态机 + ModeCapsule + IndoorViewEmbedded overlay
    + positionsService 流 + 标识物层 + 滚轮进区域 + 波浪环 + 室内外 cinematic.
  与派单的差异: 地图只渲染本工单参与人(recipients) 的人员 marker; 不做选人/任务表单/选中高亮.
  已删除: SimulateDevicePanel(模拟员工端) + 旧 geoEvents/buildMarkers/polyline(基于 event 经纬度的打点轨迹).
-->
<template>
  <div class="od wo-page">
    <div class="wo-head">
      <h2 class="wo-page-title">工单详情</h2>
      <p class="wo-page-sub">快递式跟踪：时间轴 + 执行定位 + 设备回执。</p>
      <span class="wo-spacer"></span>
      <button class="ctrl" @click="goBack">返回列表</button>
    </div>

    <div v-if="notFound" class="od__missing wo-card">工单不存在或已被删除。</div>

    <template v-else-if="order">
      <!-- 信息卡 -->
      <section class="od__info wo-card">
        <div class="wo-card-b od__info-b">
          <div class="od__info-main">
            <div class="od__info-row">
              <span class="od__cat">{{ catName(order.category_id) }}</span>
              <span class="od__no wo-num">{{ order.order_no }}</span>
              <span :class="['wo-badge', 'st-' + order.status]">{{ STATUS_LABEL[order.status] }}</span>
              <span v-if="overdue" class="wo-overdue-tag">逾期</span>
            </div>
            <h3 class="od__title">{{ order.title }}</h3>
            <p v-if="order.content" class="od__content">{{ order.content }}</p>
          </div>
          <div class="od__info-side">
            <button
              class="ctrl ctrl-danger od__cancel"
              :disabled="!canCancel"
              @click="cancelOrder"
            >取消工单</button>
          </div>
        </div>
        <!-- 时效 / 创建时间 / 创建人 — 横向一行置于卡片底部 -->
        <div class="od__meta-row wo-card-b">
          <div class="od__meta-item">
            <span class="od__meta-label">时效</span>
            <span :class="{ 'wo-overdue': overdue }">{{ fmtTime(order.deadline_at) || '无' }}</span>
          </div>
          <div class="od__meta-item">
            <span class="od__meta-label">创建时间</span>
            <span>{{ fmtTime(order.dispatched_at) || '—' }}</span>
          </div>
          <div v-if="order.created_by != null" class="od__meta-item">
            <span class="od__meta-label">创建人</span>
            <span>{{ creatorName }}</span>
          </div>
        </div>
        <div v-if="opErr" class="od__op-err wo-card-b">{{ opErr }}</div>
      </section>

      <!-- 参与人横条 — 整行/头像可点击一键定位 -->
      <section class="od__recips wo-card">
        <div class="wo-card-b od__recips-b">
          <span class="od__recips-label">参与人 ({{ recipients.length }})</span>
          <div class="od__recips-list">
            <div
              v-for="r in recipients"
              :key="r.personnel_id"
              class="od__recip"
              :title="'点击在地图上定位 ' + nameOf(r.personnel_id)"
              @click="locatePerson(r.personnel_id)"
            >
              <span class="od__recip-avatar">{{ initialOf(r.personnel_id) }}</span>
              <span class="od__recip-name">{{ nameOf(r.personnel_id) }}</span>
              <span :class="['od__recip-ack', { on: !!r.delivered_at }]" title="送达">送达{{ r.delivered_at ? '✓' : '' }}</span>
              <span :class="['od__recip-ack', { on: !!r.read_at }]" title="已阅">已阅{{ r.read_at ? '✓' : '' }}</span>
            </div>
            <span v-if="!recipients.length" class="od__recips-empty">无参与人</span>
          </div>
        </div>
      </section>

      <!-- 主体两栏 (等高) -->
      <section class="od__body">
        <div class="od__pane od__pane--timeline wo-card">
          <div class="wo-card-h">执行时间轴</div>
          <div class="od__pane-b">
            <OrderTimeline
              :events="events"
              :personnelMap="personnelMap"
              :activeEventId="activeEventId"
              @hover-event="activeEventId = $event"
            />
          </div>
        </div>

        <div class="od__pane od__pane--map wo-card">
          <div class="wo-card-h">执行定位</div>
          <div class="od__map-wrap">
            <LocationMapBase
              v-if="projectId"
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
            <div v-else class="od__map-empty">未选择项目</div>

            <!-- Indoor overlay: 仅 indoor 模式挂载, 覆盖 LocationMapBase -->
            <div v-if="mode === 'indoor'" class="od__indoor-overlay">
              <IndoorViewEmbedded
                :project-id="projectId"
                :initial-area-id="selectedAreaId"
                :initial-floor-id="currentFloorId"
                :embedded="true"
                :floating-layout="true"
                :layer-overrides="INDOOR_LAYER_OVERRIDES"
                @exit="onIndoorViewExit"
              />
            </div>

            <!-- 模式胶囊 -->
            <div class="od__top-bar">
              <ModeCapsule
                v-model:mode="mode"
                v-model:selected-area-id="selectedAreaId"
                :areas="areas"
                page-title="执行定位"
                @request-enter-indoor="onRequestEnterIndoor"
                @request-exit-indoor="onRequestExitIndoor"
              />
            </div>
          </div>
        </div>
      </section>

      <!-- 进入室内过渡提示 -->
      <transition name="enter-tip-fade">
        <div v-if="enteringText" class="entering-tip">
          <div class="entering-tip-spinner"></div>
          <span class="entering-tip-text">{{ enteringText }}</span>
        </div>
      </transition>

      <!-- 视口内多区域时选择进入哪个 -->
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
        <div v-if="toastMessage" class="dw-toast">{{ toastMessage }}</div>
      </transition>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../../api'
import { useProjectStore } from '../../stores/project'
import { positionsService } from '../../services/positions'

import LocationMapBase from '../location-map/components/LocationMapBase.vue'
import ModeCapsule from '../location-map/components/ModeCapsule.vue'
import IndoorViewEmbedded from '../location-map/IndoorViewEmbedded.vue'
import OrderTimeline from './components/OrderTimeline.vue'

import {
  enterIndoorWithTransition,
  enterIndoorWithZoomDive,
  exitIndoorWithTransition,
} from '../location-map/realtime/cinematicTransition'
import { locateEntity as _locateEntityHelper } from '../location-map/realtime/locateEntity'
import { createMarkerEl, updateMarkerEl, deriveStatus } from '../location-map/realtime/markerRenderer'

import { STATUS_LABEL, isOverdue } from './constants'
import { getOrder, applyAction, listCategories } from './mock/workOrdersMock'
import './wo-skin.css'
import '../../styles/location-map-glass.css'   // 玻璃主题 token (.lmg-panel / --lmg-*)
import '../location-map/realtime/markerRenderer.css'   // is-locate-halo 水波纹 + .rt-static 标识物样式

const route = useRoute()
const router = useRouter()
const projectStore = useProjectStore()
const projectId = computed(() => projectStore.currentProjectId || null)

const orderId = Number(route.params.id)

// 详情页室内同样屏蔽设备/天线图层, 保留人员/标识物
const INDOOR_LAYER_OVERRIDES = Object.freeze({ device: false })

// ===== 工单业务数据 =====
const order = ref(null)
const recipients = ref([])
const events = ref([])
const categories = ref([])
const personnelMap = ref({})
const notFound = ref(false)
const activeEventId = ref(null)
const opErr = ref('')

// 本工单参与人 personnel_id 集合 (限定地图只渲染这些人)
const recipientIds = computed(() => new Set(recipients.value.map(r => r.personnel_id)))

const overdue = computed(() => isOverdue(order.value))
const canCancel = computed(() =>
  !!order.value && order.value.status !== 'completed' && order.value.status !== 'cancelled'
)
const creatorName = computed(() => {
  const id = order.value?.created_by
  if (id == null) return '—'
  if (id === 0) return '管理员'
  return personnelMap.value[id]?.name || ('#' + id)
})

function catName(id) { const c = categories.value.find(x => x.id === id); return c ? c.name : '—' }
function nameOf(id) { return personnelMap.value[id]?.name || ('#' + id) }
function initialOf(id) { return (nameOf(id) || '?').trim().charAt(0).toUpperCase() }
function fmtTime(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  const p = n => String(n).padStart(2, '0')
  return `${p(d.getMonth() + 1)}/${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`
}

// ====================================================================
// 沉浸地图外壳状态 (克隆 DispatchWorkbench)
// ====================================================================
const baseRef = ref(null)
const map = ref(null)
const mode = ref('outdoor')
const selectedAreaId = ref(null)
const currentFloorId = ref(null)
const transitionInFlight = ref(false)
const enteringText = ref('')
const currentZoom = ref(null)

// 地图所需的项目数据
const personnel = ref([])
const devices = ref([])
const areas = ref([])
const positions = ref({})

let sseHandle = null
let _wheelEl = null

// 标识物静态层
const landmarkData = ref([])
const landmarkMarkers = []
// 室外人员 marker (device_id -> { mk, el, personId})
const personMarkers = new globalThis.Map()

// ===== Toast =====
const toastMessage = ref('')
let toastTimer = null
function toast(msg, ms = 2500) {
  toastMessage.value = msg
  if (toastTimer) clearTimeout(toastTimer)
  toastTimer = setTimeout(() => { toastMessage.value = '' }, ms)
}

// ===== Derived 反查 =====
const personById = computed(() => {
  const m = {}
  for (const p of personnel.value) m[p.id] = p
  return m
})
// device_id → 人员 (只对讲机绑定); 仅限本工单参与人
const personByDeviceId = computed(() => {
  const m = {}
  for (const p of personnel.value) {
    if (!recipientIds.value.has(p.id)) continue
    for (const b of (p.active_bindings || [])) {
      if (b.device_id != null) m[b.device_id] = p
    }
    if (p.bound_device_id != null && !(p.bound_device_id in m)) m[p.bound_device_id] = p
  }
  return m
})
const deviceById = computed(() => {
  const m = {}
  for (const d of devices.value) {
    const id = d.device_id ?? d.id
    if (id != null) m[id] = d
  }
  return m
})

// ===== 一键定位 (复用 RTP helper, 同派单) =====
function locatePerson(personId) {
  if (personId == null) return
  onLocate('person:' + personId)
}
async function onLocate(key) {
  await _locateEntityHelper(key, {
    personnel: personnel.value,
    devices: devices.value,
    positions: positions.value,
    mode,
    selectedAreaId,
    currentFloorId,
    map: () => map.value,
    onRequestEnterIndoor,
    onRequestExitIndoor,
    toast,
  })
  _showLocateRippleFor(key)
}
function _personPrimaryPos(key) {
  const id = Number(String(key).split(':')[1])
  const p = personById.value[id]
  if (!p) return null
  for (const b of (p.active_bindings || [])) {
    const pos = positions.value[b.device_id]
    if (pos) return pos
  }
  const bd = p.bound_device_id
  return bd != null ? (positions.value[bd] || null) : null
}
let _rippleMk = null
let _rippleTimer = null
function _showLocateRipple(lngLat) {
  const m = map.value
  if (!m || !window.AMap) return
  if (_rippleMk) { try { m.remove(_rippleMk) } catch (_) {} _rippleMk = null }
  if (_rippleTimer) clearTimeout(_rippleTimer)
  const el = document.createElement('div')
  el.className = 'dw-locate-ripple'
  _rippleMk = new window.AMap.Marker({
    position: lngLat, content: el,
    offset: new window.AMap.Pixel(0, 0), zIndex: 250, clickable: false, bubble: true,
  })
  m.add(_rippleMk)
  _rippleTimer = setTimeout(() => { try { m.remove(_rippleMk) } catch (_) {} _rippleMk = null }, 2600)
}
function _showLocateRippleFor(key) {
  if (mode.value !== 'outdoor') return
  const pos = _personPrimaryPos(key)
  if (!pos || pos.mode !== 'outdoor' || !pos.outdoor) return
  const ll = [pos.outdoor.lng, pos.outdoor.lat]
  try { map.value?.panTo?.(ll) } catch (_) {}
  _showLocateRipple(ll)
}

// ===== map ready =====
async function onMapReady(mapInst) {
  map.value = mapInst
  currentZoom.value = mapInst.getZoom?.() ?? null
  const _onZoomUpdate = () => { currentZoom.value = mapInst.getZoom?.() ?? null }
  mapInst.on?.('zoomend', _onZoomUpdate)
  mapInst.on?.('zoomchange', _onZoomUpdate)
  const wheelEl = baseRef.value?.getMapContainer?.()
  if (wheelEl) {
    wheelEl.addEventListener('wheel', onMapWheel, { passive: true, capture: true })
    _wheelEl = wheelEl
  }
  startStream()
  renderLandmarkLayer()
  renderPersonMarkers()
}

// ===== SSE 接入 =====
function startStream() {
  if (!projectId.value) return
  sseHandle = positionsService.streamPositions(projectId.value, {
    onUpdate: ({ items }) => {
      for (const it of items) positions.value[it.device_id] = it
      renderPersonMarkers()
    },
    onLost: ({ device_id, last_known }) => {
      positions.value[device_id] = { ...(last_known || {}), is_stale: true }
      renderPersonMarkers()
    },
    onError: () => {},
  })
}

// ===== 标识物静态层 =====
const STATIC_LAYER_MIN_ZOOM = 16
async function loadStaticLayers() {
  if (!projectId.value) return
  try {
    const r = await api.get(`/api/projects/${projectId.value}/outdoor-building-markers`)
    landmarkData.value = Array.isArray(r) ? r : (r.items || [])
  } catch (e) { console.error('[OD] load landmarks failed', e) }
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
function _createLandmarkEl(iconAsset, name) {
  const el = document.createElement('div')
  el.className = 'rt-static rt-static--landmark'
  el.title = name || '标识物'
  el.innerHTML = _staticIconHtml(iconAsset, 26, '🏷️')
  return el
}
function renderLandmarkLayer() {
  const m = map.value
  if (!m) return
  for (const mk of landmarkMarkers) m.remove(mk)
  landmarkMarkers.length = 0
  if (mode.value !== 'outdoor') return
  for (const bm of landmarkData.value) {
    const pos = bm.outdoor_pos
    if (!Array.isArray(pos) || pos[0] == null || pos[1] == null) continue
    const el = _createLandmarkEl(bm.icon_asset, bm.name)
    const mk = new window.AMap.Marker({
      position: [pos[0], pos[1]], content: el,
      offset: new window.AMap.Pixel(-13, -13), zIndex: 60,
    })
    mk.hide()
    m.add(mk)
    landmarkMarkers.push(mk)
  }
  _applyZoomGatedLandmarks()
}
function _applyZoomGatedLandmarks() {
  const zoomOk = Math.round(currentZoom.value ?? 99) > STATIC_LAYER_MIN_ZOOM
  for (const m of landmarkMarkers) { zoomOk ? m.show?.() : m.hide?.() }
}

// ===== 室外人员 marker — 仅本工单参与人 =====
function _personDispName(person, device) {
  return (person && person.name) || device?.name || ''
}
function _personInitial(dispName) {
  return (dispName || '?').trim().charAt(0).toUpperCase()
}
function renderPersonMarkers() {
  const m = map.value
  if (!m || mode.value !== 'outdoor') {
    for (const [, rec] of personMarkers) m?.remove?.(rec.mk)
    personMarkers.clear()
    return
  }
  const seen = new Set()
  for (const did in positions.value) {
    const pos = positions.value[did]
    if (!pos || pos.mode !== 'outdoor' || !pos.outdoor) continue
    const person = personByDeviceId.value[Number(did)] || personByDeviceId.value[did]
    if (!person) continue   // 只渲染本工单参与人 (personByDeviceId 已限定 recipientIds)
    const deviceId = Number(did)
    seen.add(deviceId)
    const lngLat = [pos.outdoor.lng, pos.outdoor.lat]
    const device = deviceById.value[deviceId] || { device_id: deviceId }
    const dispName = _personDispName(person, device)
    const initial = _personInitial(dispName)
    const status = deriveStatus(device)
    let rec = personMarkers.get(deviceId)
    if (!rec) {
      const el = createMarkerEl({
        device,
        status,
        selected: false,
        isPrimary: false,
        stale: !!pos.is_stale,
        suppressAlarm: true,
        pin: true,
        isPerson: true,
        name: dispName,
        initial,
      })
      el.addEventListener('click', () => { onLocate('person:' + person.id) })
      const mk = new window.AMap.Marker({
        position: lngLat, content: el,
        offset: new window.AMap.Pixel(0, 0), zIndex: 70,
      })
      m.add(mk)
      rec = { mk, el, personId: person.id }
      personMarkers.set(deviceId, rec)
    } else {
      rec.mk.setPosition(lngLat)
      rec.personId = person.id
      updateMarkerEl(rec.el, {
        status, selected: false, isPrimary: false, stale: !!pos.is_stale,
        suppressAlarm: true, name: dispName, initial, isPerson: true,
      })
    }
  }
  for (const [deviceId, rec] of personMarkers) {
    if (!seen.has(deviceId)) { m.remove(rec.mk); personMarkers.delete(deviceId) }
  }
}

// ===== 初始加载 (地图项目数据) =====
async function loadMapInitial() {
  const pid = projectId.value
  if (!pid) return
  const q = '?project_id=' + pid
  try {
    const r = await api.get('/api/devices' + q)
    const items = Array.isArray(r) ? r : (r.items || [])
    devices.value = items.filter(d => !d.suppressed)
  } catch (e) { console.error('[OD] load devices failed', e) }
  try {
    const a = await api.get('/api/areas' + q)
    areas.value = Array.isArray(a) ? a : (a.items || [])
  } catch (e) { console.error('[OD] load areas failed', e) }
  try {
    const pp = await api.get('/api/personnel' + q).catch(() => [])
    personnel.value = Array.isArray(pp) ? pp : (pp.items || [])
  } catch (e) { console.error('[OD] load personnel failed', e) }
  try {
    const snap = await positionsService.getSnapshot(pid)
    for (const it of snap.items || []) positions.value[it.device_id] = it
  } catch (e) { console.error('[OD] snapshot failed', e) }
  await loadStaticLayers()
  if (map.value) renderLandmarkLayer()
  if (map.value) renderPersonMarkers()
}

// ===== 模式切换 / zoom =====
watch(mode, async (newMode, oldMode) => {
  if (newMode === oldMode) return
  await nextTick()
  renderLandmarkLayer()
  renderPersonMarkers()
})
watch(currentZoom, _applyZoomGatedLandmarks)
// recipients 变化(reload) → 重渲染人员 marker (限定集合变了)
watch(recipientIds, () => { renderPersonMarkers() })

watch(selectedAreaId, (id) => {
  if (mode.value !== 'indoor' || !id) return
  const area = areas.value.find(a => a.id === id)
  if (area) baseRef.value?.enterIndoor?.(area)
})

// ===== 进出室内 cinematic (克隆 DW) =====
function onAreaDblclick(area) {
  _doEnterIndoor(area.id, { dive: true })
}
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
async function _doEnterIndoor(areaId, { dive = false, targetFloorId = null } = {}) {
  if (transitionInFlight.value) return
  if (!areaId) return
  const area = areas.value.find(a => a.id === areaId)
  if (!area) return

  transitionInFlight.value = true
  selectedAreaId.value = areaId
  enteringText.value = `正在进入 ${area.name || '该'} 区域室内模式`

  const cachedAreas = baseRef.value?.getCachedAreas?.() || []
  const fullArea = cachedAreas.find(a => a.id === areaId)
  let preloadPromise = Promise.resolve()
  if (fullArea) {
    const floors = fullArea.floors || []
    const basis = floors.find(f => f.is_basis)
    const sortedPositive = floors.filter(f => (f.floor_num ?? 0) >= 1).sort((x, y) => (x.floor_num || 0) - (y.floor_num || 0))
    const targetFloor = targetFloorId != null ? floors.find(f => f.id === targetFloorId) : null
    const defaultFloor = targetFloor || basis || sortedPositive[0] || floors[0]
    if (defaultFloor?.id) {
      preloadPromise = _preloadImage(`/api/floors/${defaultFloor.id}/image`, 3000)
    }
  }

  const enterMidpoint = async () => {
    await preloadPromise
    currentFloorId.value = targetFloorId ?? null
    mode.value = 'indoor'
    await nextTick()
  }
  const enterComplete = async () => { transitionInFlight.value = false; enteringText.value = '' }

  if (dive) {
    const originPx = baseRef.value?.getAreaScreenPoint?.(fullArea || area) || null
    await enterIndoorWithZoomDive({
      setFogOpacity: (v) => baseRef.value?.setFogOpacity?.(v),
      setOutdoorMarkerOpacity: () => {},
      setMapScale: (o, s) => baseRef.value?.setMapScale?.(o, s),
      originPx,
      onMidpoint: enterMidpoint,
      onComplete: enterComplete,
    })
  } else {
    await enterIndoorWithTransition({
      setFogOpacity: (v) => baseRef.value?.setFogOpacity?.(v),
      setOutdoorMarkerOpacity: () => {},
      onMidpoint: enterMidpoint,
      onComplete: enterComplete,
    })
  }
}
function onRequestEnterIndoor(areaId, targetFloorId = null) {
  _doEnterIndoor(areaId, { dive: false, targetFloorId })
}

// ===== 多区域选择 / 滚轮顶格进入 =====
const areaPickOpen = ref(false)
const areaPickList = ref([])
function closeAreaPick() { areaPickOpen.value = false; areaPickList.value = [] }
function onAreaPickChoose(id) {
  closeAreaPick()
  _doEnterIndoor(id, { dive: true })
}
const ZOOM_ENTER_AT = 19.99
let _zoomEnterCooldown = false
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
    if (!(Array.isArray(a.floors) && a.floors.length > 0)) continue
    const lng = a.center?.[0] ?? a.center_lng ?? a.bounds?.center?.[0]
    const lat = a.center?.[1] ?? a.center_lat ?? a.bounds?.center?.[1]
    if (lng == null || lat == null) continue
    try {
      if (bounds.contains(new window.AMap.LngLat(lng, lat))) out.push(a)
    } catch (_) { /* skip */ }
  }
  return out
}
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
}
function onMapWheel(e) {
  if (!e || e.deltaY >= 0) return
  if (_zoomEnterCooldown) return
  if (mode.value !== 'outdoor' || transitionInFlight.value || areaPickOpen.value) return
  if ((currentZoom.value ?? 0) < ZOOM_ENTER_AT) return
  _zoomEnterCooldown = true
  setTimeout(() => { _zoomEnterCooldown = false }, 1200)
  _triggerZoomEntry()
}

// ===== cinematic exit =====
async function onRequestExitIndoor() {
  if (transitionInFlight.value) return
  if (mode.value !== 'indoor') return
  transitionInFlight.value = true

  await exitIndoorWithTransition({
    setFogOpacity: (v) => baseRef.value?.setFogOpacity?.(v),
    setOutdoorMarkerOpacity: () => {},
    onMidpoint: async () => {
      mode.value = 'outdoor'
      currentFloorId.value = null
      await nextTick()
    },
    onComplete: async () => {
      transitionInFlight.value = false
      selectedAreaId.value = null
      baseRef.value?.setMapScale?.(null, 1)
      _armZoomEnterCooldown(1000)
      renderLandmarkLayer()
      renderPersonMarkers()
    },
  })
}
function onIndoorViewExit() {
  onRequestExitIndoor()
}

// ====================================================================
// 工单加载 / 操作
// ====================================================================
function reload() {
  const data = getOrder(orderId)
  if (!data) { notFound.value = true; order.value = null; return }
  notFound.value = false
  order.value = data.order
  recipients.value = data.recipients
  events.value = data.events
}

function cancelOrder() {
  opErr.value = ''
  if (!canCancel.value) return
  try {
    applyAction(orderId, 'cancel', { actorType: 'admin', actorId: 0 })
    reload()
  } catch (e) {
    opErr.value = (e && e.message) || '取消失败'
  }
}

function goBack() { router.push('/work-orders') }

async function loadPersonnelMap() {
  try {
    const pid = projectId.value
    const res = await api.get('/api/personnel' + (pid ? ('?project_id=' + pid) : ''))
    const list = Array.isArray(res) ? res : (res.items || [])
    const map = {}
    list.forEach(p => { map[p.id] = p })
    personnelMap.value = map
  } catch (_) { personnelMap.value = {} }
}

// ===== 生命周期 =====
onMounted(async () => {
  await loadPersonnelMap()
  categories.value = listCategories()
  reload()
  await loadMapInitial()
})

onUnmounted(() => {
  sseHandle?.close?.()
  if (toastTimer) clearTimeout(toastTimer)
  if (_rippleTimer) clearTimeout(_rippleTimer)
  if (_wheelEl) { _wheelEl.removeEventListener('wheel', onMapWheel, { capture: true }); _wheelEl = null }
})
</script>

<style scoped>
.od { display: flex; flex-direction: column; gap: 16px; }

.od__missing { padding: 40px; text-align: center; color: var(--text-3); }

/* 信息卡 */
.od__info-b { display: flex; gap: 24px; justify-content: space-between; align-items: flex-start; }
.od__info-main { min-width: 0; flex: 1; }
.od__info-row { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.od__cat { font-size: 12px; background: var(--accent-bg); color: var(--accent); border-radius: var(--ctrl-radius, 6px); padding: 2px 8px; }
.od__no { font-size: 12px; color: var(--text-3); }
.od__title { margin: 10px 0 6px; font-size: 17px; color: var(--text); }
.od__content { margin: 0; font-size: 13px; color: var(--text-2); line-height: 1.6; white-space: pre-wrap; word-break: break-word; }
.od__info-side { display: flex; flex-direction: column; align-items: flex-end; gap: 14px; flex: 0 0 auto; }
.od__cancel { flex: 0 0 auto; }
/* 时效/创建时间/创建人 — 横向一行, 卡片底部, 顶部细分隔线 */
.od__meta-row { display: flex; flex-wrap: wrap; gap: 28px; padding-top: 12px; margin-top: 4px; border-top: 1px solid var(--border-light); }
.od__meta-item { display: flex; flex-direction: row; align-items: baseline; gap: 6px; }
.od__meta-label { font-size: 12px; color: var(--text-3); }
.od__meta-item > span:last-child { font-size: 13px; color: var(--text); }
.od__op-err { color: var(--danger); font-size: 12px; padding-top: 0; }

/* 参与人横条 */
.od__recips-b { display: flex; align-items: center; gap: 16px; flex-wrap: wrap; }
.od__recips-label { font-size: 12px; color: var(--text-3); flex: 0 0 auto; }
.od__recips-list { display: flex; gap: 10px; flex-wrap: wrap; }
.od__recips-empty { font-size: 13px; color: var(--text-3); }
.od__recip {
  display: flex; align-items: center; gap: 8px;
  background: var(--surface); border: 1px solid var(--border-light);
  border-radius: 20px; padding: 4px 12px 4px 4px;
  cursor: pointer; transition: background .12s, border-color .12s, transform .12s;
}
.od__recip:hover { background: var(--accent-bg); border-color: var(--accent); transform: translateY(-1px); }
.od__recip-avatar {
  width: 24px; height: 24px; border-radius: 50%;
  background: var(--accent); color: var(--white);
  display: flex; align-items: center; justify-content: center;
  font-size: 12px; font-weight: 600; flex: 0 0 auto;
}
.od__recip-name { font-size: 13px; color: var(--text); }
.od__recip-ack { font-size: 11px; color: var(--text-3); border: 1px solid var(--border-light); border-radius: 4px; padding: 0 5px; }
.od__recip-ack.on { color: var(--success); border-color: var(--success); }

/* 主体两栏 — 两栏显式定高且完全等高, 顶部/底部对齐 (左时间轴内部滚动, 右地图填满).
   显式 height + overflow:hidden 防止地图内容把右卡撑高于左卡. */
.od__body {
  display: grid;
  grid-template-columns: minmax(320px, 420px) 1fr;
  gap: 16px;
  align-items: start;
}
.od__pane {
  display: flex;
  flex-direction: column;
  height: 600px;
  min-height: 600px;
  max-height: 600px;
  overflow: hidden;
  align-self: start;
  /* 抵消 wo-skin 的 `.wo-card + .wo-card { margin-top:16px }`: 网格里第二个 pane(地图)会吃这个上边距导致两栏错位 16px */
  margin: 0 !important;
}
.od__pane-b { padding: 14px 16px; overflow-y: auto; flex: 1; min-height: 0; }

/* 地图容器: position:relative 让 ModeCapsule/indoor overlay 绝对定位其内; 确定高度保证 AMap 渲染 */
.od__pane--map .od__map-wrap {
  position: relative;
  flex: 1;
  min-height: 0;
  margin: 0;
  border-bottom-left-radius: var(--radius-sm, 10px);
  border-bottom-right-radius: var(--radius-sm, 10px);
  overflow: hidden;
}
.od__map-empty {
  position: absolute; inset: 0;
  display: flex; align-items: center; justify-content: center;
  color: var(--text-3); font-size: 14px;
}

/* Indoor overlay 覆盖 LocationMapBase */
.od__indoor-overlay { position: absolute; inset: 0; z-index: 20; overflow: hidden; }
.od__indoor-overlay :deep(.indoor-screen) { width: 100%; height: 100%; }

/* 模式胶囊浮窗 */
.od__top-bar {
  position: absolute; top: 14px; left: 14px; right: 14px;
  z-index: 45;
  display: flex; align-items: flex-start; gap: 12px;
  pointer-events: none;
}
.od__top-bar > * { pointer-events: auto; }
.od__top-bar :deep(.mode-capsule) {
  position: static !important;
  top: auto !important; left: auto !important; right: auto !important; bottom: auto !important;
}
.od__top-bar :deep(.lmg-panel) { background: rgba(255, 255, 255, 0.96); }
</style>

<!-- 玻璃浮窗 / 过渡 / 弹窗 — 与 DispatchWorkbench 同款 (容器化定位于 .od 内) -->
<style scoped>
/* Toast */
.dw-toast {
  position: fixed;
  top: 80px; left: 50%;
  transform: translateX(-50%);
  background: rgba(17,24,39,0.92);
  color: #fff; padding: 8px 16px; border-radius: 6px;
  font-size: 13px; z-index: 1200; box-shadow: 0 4px 12px rgba(0,0,0,0.2);
}
.toast-fade-enter-active, .toast-fade-leave-active { transition: opacity 0.2s; }
.toast-fade-enter-from, .toast-fade-leave-to { opacity: 0; }

/* 进入室内过渡提示 */
.entering-tip {
  position: fixed;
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
  pointer-events: none; white-space: nowrap;
}
.entering-tip-spinner {
  width: 30px; height: 30px;
  border: 3px solid rgba(255, 255, 255, 0.22);
  border-top-color: #22d3ee;
  border-radius: 50%;
  animation: od-entering-spin 0.8s linear infinite;
}
@keyframes od-entering-spin { to { transform: rotate(360deg); } }
.enter-tip-fade-enter-active, .enter-tip-fade-leave-active { transition: opacity 0.25s; }
.enter-tip-fade-enter-from, .enter-tip-fade-leave-to { opacity: 0; }

/* 多区域选择弹窗 */
.area-pick-mask {
  position: fixed; inset: 0;
  background: rgba(8, 15, 40, 0.28);
  backdrop-filter: blur(2px);
  display: flex; align-items: center; justify-content: center;
  z-index: 1300;
  animation: od-area-pick-fade 0.18s ease-out;
}
@keyframes od-area-pick-fade { from { opacity: 0; } to { opacity: 1; } }
.area-pick {
  width: 300px; max-height: 60vh;
  display: flex; flex-direction: column; overflow: hidden;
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

<!-- 非 scoped: 室外人员 marker 由 createMarkerEl 脱离 SFC 注入 (与 DW 同款) + 波浪环 -->
<style>
.od .dw-locate-ripple { position: absolute; width: 0; height: 0; pointer-events: none; }
.od .dw-locate-ripple::before,
.od .dw-locate-ripple::after {
  content: ''; position: absolute; top: 0; left: 0;
  width: 38px; height: 38px; margin: -19px 0 0 -19px;
  border-radius: 50%; border: 2px solid var(--lmg-accent, #0891b2);
  background: transparent; opacity: 0; pointer-events: none;
  animation: od-locate-ring 1.1s ease-out 3 forwards;
  will-change: transform, opacity;
}
.od .dw-locate-ripple::after { animation-delay: 0.4s; }
@keyframes od-locate-ring {
  0%   { transform: scale(0.3); opacity: 1; }
  60%  { opacity: 0.6; }
  100% { transform: scale(4); opacity: 0; }
}

/* 详情页用不到的室内浮窗控件 — 仅本页隐藏 (楼栋业态分段 / 右侧面板球 / 复位·图层工具栏).
   作用域限定 .od, 不影响实时定位/即时派单的室内地图. */
.od .bv2,
.od .bv-right-fab,
.od .bv-right-collapse,
.od .lmg-z-toolbar { display: none !important; }
</style>

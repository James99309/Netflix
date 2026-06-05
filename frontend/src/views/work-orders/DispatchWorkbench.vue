<!--
  DispatchWorkbench.vue — 即时派单 (沉浸式重构 2026-06-05).
  克隆 RealtimePositioning.vue 的沉浸式外壳: 全屏地图为底 + 左右玻璃浮窗 + 室内外切换 + 一键定位.
  裁剪掉 RTP 的跟踪/收藏/详情抽屉/设备 tooltip/工具栏/图层/概览, 保留:
    - 全屏 LocationMapBase (同 RTP props) + mode 状态机 + ModeCapsule + IndoorViewEmbedded overlay
    - positions 加载 (getSnapshot + streamPositions) — 地图上能看到在线人员
    - locate (locateEntity helper) + 进出室内 cinematic transition (克隆 RTP)
  新增:
    - 左栏 DispatchPersonnelPanel (全部 / 任务中, 行内「添加」)
    - 右上「即时任务」玻璃卡: 任务字段 + 已选参与人 + 派发 (createOrder + 模拟回执 → 跳详情)
-->
<template>
  <div class="dw-immersive">
    <div class="dw__map-wrap">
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
      <div v-else class="dw__map-empty">未选择项目</div>

      <!-- Indoor overlay: 仅 indoor 模式挂载, 覆盖 LocationMapBase (不销毁底图, AMap 状态保留) -->
      <div v-if="mode === 'indoor'" class="dw__indoor-overlay">
        <!-- focus-device-ids = 本次任务成员 (非跟踪); 室内高亮 + 角标由派单页 CSS 覆盖为「任务中」 -->
        <IndoorViewEmbedded
          :project-id="projectId"
          :initial-area-id="selectedAreaId"
          :initial-floor-id="currentFloorId"
          :focus-device-ids="focusDeviceIds"
          :embedded="true"
          :floating-layout="true"
          :personnel-list-collapsed="plpCollapsed"
          :layer-overrides="INDOOR_LAYER_OVERRIDES"
          @exit="onIndoorViewExit"
        />
      </div>

      <!-- #3: 室外人员 marker hover 富信息框 (position:fixed, 复用 RTP DeviceMarkerTooltip).
           列表 hover 不接此处 → 只有地图 marker hover 才弹. -->
      <DeviceMarkerTooltip
        :device="hoverDevice"
        :pin-position="hoverPosition"
        :status="hoverDevice?._status || 'online'"
        :is-primary="false"
        :bound-personnel="hoverDevice ? (hoverBoundPersonnel || null) : null"
        :hide-alarm="true"
      />

      <!-- 顶部浮窗带: 模式胶囊 (左) -->
      <div class="dw__top-bar">
        <ModeCapsule
          v-model:mode="mode"
          v-model:selected-area-id="selectedAreaId"
          :areas="areas"
          page-title="即时派单"
          @request-enter-indoor="onRequestEnterIndoor"
          @request-exit-indoor="onRequestExitIndoor"
        />
      </div>

      <!-- 左侧人员浮窗 — outdoor / indoor 都显示 -->
      <DispatchPersonnelPanel
        :personnel="personnel"
        :devices="devices"
        :departments="departments"
        :positions="positions"
        :in-task-ids="inTaskIds"
        :selected-ids="selectedIds"
        @locate="onLocate"
        @add="onAdd"
        @deselect="onDeselect"
        @cancel-request="onCancelRequest"
        @collapse-change="plpCollapsed = $event"
        class="dw__list lmg-z-list"
      />

      <!-- 右上「即时任务」玻璃卡 -->
      <div class="dw__task-card lmg-panel lmg-z-overview">
        <header class="dwt-head">
          <span class="dwt-title">即时任务</span>
          <span class="dwt-count">{{ selectedIds.size }} 人</span>
        </header>
        <div class="dwt-body">
          <label class="dwt-field">
            <span class="dwt-label">任务类别 *</span>
            <select class="dwt-ctrl" v-model="categoryId">
              <option :value="null">请选择类别</option>
              <option v-for="c in categories" :key="c.id" :value="c.id">{{ c.name }}</option>
            </select>
          </label>

          <label class="dwt-field">
            <span class="dwt-label">预设内容</span>
            <select class="dwt-ctrl" v-model="templateId" :disabled="!filteredTemplates.length">
              <option :value="null">{{ filteredTemplates.length ? '选择模板回填' : '该类别暂无模板' }}</option>
              <option v-for="t in filteredTemplates" :key="t.id" :value="t.id">{{ t.title }}</option>
            </select>
          </label>

          <label class="dwt-field">
            <span class="dwt-label">标题 *</span>
            <input class="dwt-ctrl" v-model="title" placeholder="如：一号楼大厅巡查" />
          </label>

          <label class="dwt-field">
            <span class="dwt-label">内容</span>
            <textarea class="dwt-ta" v-model="content" rows="3" placeholder="任务说明…"></textarea>
          </label>

          <label class="dwt-field">
            <span class="dwt-label">截止时间</span>
            <input class="dwt-ctrl" type="datetime-local" v-model="deadlineLocal" />
          </label>

          <div class="dwt-field">
            <span class="dwt-label">已选参与人 ({{ selectedIds.size }})</span>
            <div class="dwt-chips">
              <span v-if="!selectedChips.length" class="dwt-chips-empty">在左侧列表「添加」参与人</span>
              <span v-for="c in selectedChips" :key="c.id" class="dwt-chip">
                {{ c.name }}
                <button class="dwt-chip-x" @click="onRemove(c.id)" type="button">×</button>
              </span>
            </div>
          </div>
        </div>
        <footer class="dwt-foot">
          <button
            class="dwt-dispatch"
            :disabled="!canDispatch || dispatching"
            @click="dispatch"
            type="button"
          >
            {{ dispatching ? '派发中…' : `派发（${selectedIds.size} 人）` }}
          </button>
        </footer>
      </div>
    </div>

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

    <!-- #2 取消选择: 该人所属任务选项框 (compose + 进行中工单) -->
    <div v-if="cancelPickOpen" class="dw-modal-mask" @click="closeCancelPick">
      <div class="dw-modal lmg-panel" @click.stop>
        <div class="dw-modal-head">
          <span class="dw-modal-title">取消「{{ cancelPersonName }}」的任务</span>
          <button class="dw-modal-close" @click="closeCancelPick" title="关闭" type="button">×</button>
        </div>
        <div class="dw-modal-body">
          <p class="dw-modal-hint">该员当前涉及以下任务，点击选择要取消的项：</p>
          <button
            v-for="item in cancelItems"
            :key="item.kind === 'compose' ? 'compose' : ('order:' + item.orderId)"
            class="dw-modal-item"
            type="button"
            @click="onCancelItemChoose(item)"
          >
            <span class="dw-modal-item-tag" :class="item.kind === 'compose' ? 'tag-compose' : 'tag-order'">
              {{ item.kind === 'compose' ? '新任务' : '工单' }}
            </span>
            <span class="dw-modal-item-label">{{ item.label }}</span>
            <span v-if="item.kind === 'order'" class="dw-modal-item-meta">
              {{ item.single ? '仅该员' : '多人' }}
            </span>
          </button>
        </div>
      </div>
    </div>

    <!-- #2 二次确认 (取消进行中工单的参与) -->
    <div v-if="cancelConfirm" class="dw-modal-mask" @click="cancelConfirm = null">
      <div class="dw-modal dw-modal--confirm lmg-panel" @click.stop>
        <div class="dw-modal-head">
          <span class="dw-modal-title">确认操作</span>
          <button class="dw-modal-close" @click="cancelConfirm = null" title="关闭" type="button">×</button>
        </div>
        <div class="dw-modal-body">
          <p class="dw-modal-confirm-text">{{ cancelConfirm.text }}</p>
        </div>
        <div class="dw-modal-foot">
          <button class="dw-modal-btn dw-modal-btn--ghost" @click="cancelConfirm = null" type="button">取消</button>
          <button class="dw-modal-btn dw-modal-btn--danger" @click="confirmCancelOrder" type="button">确认</button>
        </div>
      </div>
    </div>

    <transition name="toast-fade">
      <div v-if="toastMessage" class="dw-toast">{{ toastMessage }}</div>
    </transition>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { useProjectStore } from '../../stores/project'
import { positionsService } from '../../services/positions'
import { api } from '../../api'

import LocationMapBase from '../location-map/components/LocationMapBase.vue'
import ModeCapsule from '../location-map/components/ModeCapsule.vue'
import IndoorViewEmbedded from '../location-map/IndoorViewEmbedded.vue'
import DispatchPersonnelPanel from './components/DispatchPersonnelPanel.vue'
import DeviceMarkerTooltip from '../location-map/components/DeviceMarkerTooltip.vue'   // #3: 室外 marker hover 富信息框 (复用 RTP 同款)

import {
  enterIndoorWithTransition,
  enterIndoorWithZoomDive,
  exitIndoorWithTransition,
} from '../location-map/realtime/cinematicTransition'
import { locateEntity as _locateEntityHelper } from '../location-map/realtime/locateEntity'
import { createMarkerEl, updateMarkerEl, deriveStatus } from '../location-map/realtime/markerRenderer'

import { listCategories, listTemplates, listOrders, listRecipients, createOrder, markDelivered, markRead, removeRecipientFromOrder } from './mock/workOrdersMock'
import { seedDictionaryOnce } from './mock/seed'
import '../../styles/location-map-glass.css'   // 玻璃主题 token (.lmg-panel / --lmg-*); work-orders 不走 LocationMapLayout, 需自行引入
import '../location-map/realtime/markerRenderer.css'   // #4: is-locate-halo 水波纹 + .rt-static 标识物样式 (派单页自渲染 outdoor marker 需此 css)

const router = useRouter()
const projectStore = useProjectStore()
const projectId = computed(() => projectStore.currentProjectId || null)

// #5: 派单页室内强制屏蔽设备/天线图层 (device 键涵盖 BLE 信标/天线), 保留人员/标识物.
//   传给 IndoorViewEmbedded :layer-overrides; RTP 不传 → 行为不变.
const INDOOR_LAYER_OVERRIDES = Object.freeze({ device: false })

// ===== 外壳状态 =====
const baseRef = ref(null)
const map = ref(null)
const mode = ref('outdoor')
const selectedAreaId = ref(null)
const currentFloorId = ref(null)
const plpCollapsed = ref((() => { try { return localStorage.getItem('wo.dpp.collapsed') === '1' } catch (_) { return false } })())
const transitionInFlight = ref(false)
const enteringText = ref('')
const currentZoom = ref(null)

// ===== 业务数据 =====
const personnel = ref([])
const devices = ref([])
const departments = ref([])
const areas = ref([])
const positions = ref({})

// ===== 任务表单 =====
const selectedIds = ref(new Set())     // personnel_id
const categories = ref([])
const templates = ref([])
const categoryId = ref(null)
const templateId = ref(null)
const title = ref('')
const content = ref('')
const deadlineLocal = ref('')
const dispatching = ref(false)

// 进行中工单参与人集合 ("任务中" tab 过滤源): status ∈ dispatched/in_progress/paused
const ACTIVE_STATUSES = new Set(['dispatched', 'in_progress', 'paused'])
const inTaskIds = ref(new Set())
function rebuildInTaskIds() {
  const set = new Set()
  try {
    for (const o of listOrders()) {
      if (!ACTIVE_STATUSES.has(o.status)) continue
      for (const r of listRecipients(o.id)) {
        if (r.personnel_id != null) set.add(r.personnel_id)
      }
    }
  } catch (_) {}
  inTaskIds.value = set
}

// SSE handle / toast
let sseHandle = null
let _wheelEl = null   // #6: 监听 wheel 的地图容器, onUnmounted 解绑

// #5: 标识物静态层 (只 landmark, 不渲染 sysDevice — 派单页屏蔽设备图标)
const landmarkData = ref([])       // [{ id, name, outdoor_pos:[lng,lat], icon_asset }]
const landmarkMarkers = []         // AMap.Marker[]
// #2: 室外人员 marker — 复用 RTP 同款 createMarkerEl (头像圆 + 名字 pin), content 带 data-device-id → halo 命中
const personMarkers = new globalThis.Map()   // device_id -> { mk, el, personId }

// #3: 室外 marker hover tooltip 状态 (仅地图 marker hover 触发; 列表 hover 不接).
const hoverDevice = ref(null)        // 该对讲机 device, 附 _status / _position
const hoverPosition = ref(null)      // { x, y } marker 屏幕坐标
const hoverBoundPersonnel = ref(null) // 该 device 绑定的人员 (tooltip 顶部显示)

// ===== Toast =====
const toastMessage = ref('')
let toastTimer = null
function toast(msg, ms = 2500) {
  toastMessage.value = msg
  if (toastTimer) clearTimeout(toastTimer)
  toastTimer = setTimeout(() => { toastMessage.value = '' }, ms)
}

// ===== Derived =====
const personById = computed(() => {
  const m = {}
  for (const p of personnel.value) m[p.id] = p
  return m
})
const filteredTemplates = computed(() =>
  templates.value.filter(t => !categoryId.value || t.category_id === categoryId.value)
)
const selectedChips = computed(() =>
  [...selectedIds.value].map(id => ({ id, name: personById.value[id]?.name || ('#' + id) }))
)
const canDispatch = computed(() => !!title.value.trim() && !!categoryId.value && selectedIds.value.size > 0)

// 任务成员高亮: 已选(本次任务)人员展开成 device_ids, 传给室内 :focus-device-ids → 室内被加入成员高亮「任务中」.
//   注: 此处并非「跟踪」, 派单页不做任何 follow/跟踪; 仅用于室内 marker 视觉高亮本次任务成员.
const focusDeviceIds = computed(() => {
  const ids = []
  for (const pid of selectedIds.value) {
    const p = personById.value[pid]
    const did = p?.active_bindings?.[0]?.device_id ?? p?.bound_device_id ?? null
    if (did != null) ids.push(did)
  }
  return ids
})

// 模板选中 → 回填标题/内容
watch(templateId, (id) => {
  if (id == null) return
  const t = templates.value.find(x => x.id === id)
  if (t) { title.value = t.title || ''; content.value = t.content || '' }
})
// 切类别 → 清模板选择
watch(categoryId, () => { templateId.value = null })

// ===== 选中态操作 (左栏 ↔ 右卡) =====
function onAdd(personId) {
  if (personId == null) return
  if (selectedIds.value.has(personId)) return
  const s = new Set(selectedIds.value)
  s.add(personId)
  selectedIds.value = s
}
function onRemove(personId) {
  const s = new Set(selectedIds.value)
  s.delete(personId)
  selectedIds.value = s
}
// #1 组头「全部取消」: 仅从当前派单选择移除, 不触发 cancel-request 跨任务弹框
function onDeselect(personId) {
  if (personId == null) return
  onRemove(personId)
}

// ===== #2 取消选择 / 跨任务取消 =====
const cancelPickOpen = ref(false)
const cancelItems = ref([])
const cancelPersonId = ref(null)
const cancelPersonName = computed(() => personById.value[cancelPersonId.value]?.name || ('#' + cancelPersonId.value))
const cancelConfirm = ref(null)   // { orderId, personId, single, text }

// 收集某人所属「任务」: compose (本次未派发) + 其作为 recipient 的所有进行中工单
function collectPersonTasks(personId) {
  const items = []
  if (selectedIds.value.has(personId)) {
    items.push({ kind: 'compose', label: '本次新任务(未派发)' })
  }
  try {
    for (const o of listOrders()) {
      if (!ACTIVE_STATUSES.has(o.status)) continue
      const recs = listRecipients(o.id)
      if (!recs.some(r => r.personnel_id === personId)) continue
      items.push({
        kind: 'order',
        orderId: o.id,
        label: o.title || ('工单 ' + (o.order_no || '#' + o.id)),
        single: recs.length === 1,
      })
    }
  } catch (_) {}
  return items
}

function onCancelRequest(personId) {
  if (personId == null) return
  const items = collectPersonTasks(personId)
  if (items.length === 0) {
    // 兜底: 既不在 compose 也不在任何进行中工单 → 直接从 selectedIds 移除 (理论上不会到这)
    onRemove(personId)
    return
  }
  if (items.length === 1 && items[0].kind === 'compose') {
    onRemove(personId)
    return
  }
  cancelPersonId.value = personId
  cancelItems.value = items
  cancelPickOpen.value = true
}

function closeCancelPick() {
  cancelPickOpen.value = false
  cancelItems.value = []
  cancelPersonId.value = null
}

function onCancelItemChoose(item) {
  if (item.kind === 'compose') {
    onRemove(cancelPersonId.value)
    // 移除后若再无其他任务项, 关闭选项框
    const remain = cancelItems.value.filter(i => i.kind !== 'compose')
    if (remain.length === 0) closeCancelPick()
    else cancelItems.value = remain
    return
  }
  // order → 二次确认
  cancelConfirm.value = {
    orderId: item.orderId,
    personId: cancelPersonId.value,
    single: item.single,
    text: item.single
      ? '取消该任务将撤销整张工单，确认？'
      : '将把该员从工单参与人中移除，确认？',
  }
}

function confirmCancelOrder() {
  const c = cancelConfirm.value
  if (!c) return
  cancelConfirm.value = null
  let res
  try {
    res = removeRecipientFromOrder(c.orderId, c.personId, { actorType: 'admin', actorId: 0 })
  } catch (e) {
    toast('操作失败', 2500)
    return
  }
  rebuildInTaskIds()
  if (res?.result === 'order_cancelled') toast('已撤销整张工单', 2500)
  else if (res?.result === 'recipient_removed') toast('已从工单移除该参与人', 2500)
  else toast('未找到对应工单', 2500)
  // 从选项框移除该 order 项; 若无剩余项则关闭
  const remain = cancelItems.value.filter(i => !(i.kind === 'order' && i.orderId === c.orderId))
  if (remain.length === 0) closeCancelPick()
  else cancelItems.value = remain
}

// ===== 一键定位 (复用 RTP helper) =====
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
  // 派单增强: 室外定位 → panTo 目标 + 自绘波浪环 (不依赖 marker DOM/device_id 匹配, 保证可见)
  _showLocateRippleFor(key)
}

// 取人员主对讲机的当前位置 (用于波浪环)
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
// 室外目标: 居中 + 波浪环; 室内目标由 locateEntity 负责切楼层 (本环仅室外)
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
  // #6: 在地图容器监听滚轮 — 到 20x 顶格后继续上推则进入区域 (passive 只观测, 不拦高德缩放)
  const wheelEl = baseRef.value?.getMapContainer?.()
  if (wheelEl) {
    wheelEl.addEventListener('wheel', onMapWheel, { passive: true, capture: true })
    _wheelEl = wheelEl
  }
  startStream()
  // #5 标识物 / #4 人员 marker — 数据若已加载则渲染
  renderLandmarkLayer()
  renderPersonMarkers()
}

// ===== SSE 接入 (地图上看到在线人员) =====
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

// ===== #5 标识物静态层 (只 landmark) =====
const STATIC_LAYER_MIN_ZOOM = 16
async function loadStaticLayers() {
  if (!projectId.value) return
  try {
    const r = await api.get(`/api/projects/${projectId.value}/outdoor-building-markers`)
    landmarkData.value = Array.isArray(r) ? r : (r.items || [])
  } catch (e) { console.error('[DW] load landmarks failed', e) }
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
// 标识物 zoom>16 才显示 (同 RTP)
function _applyZoomGatedLandmarks() {
  const zoomOk = Math.round(currentZoom.value ?? 99) > STATIC_LAYER_MIN_ZOOM
  for (const m of landmarkMarkers) { zoomOk ? m.show?.() : m.hide?.() }
}

// ===== #2 室外人员 marker (复用 RTP createMarkerEl pin, content 带 data-device-id → locateEntity halo 命中) =====
// device_id → 人员反查 (只取对讲机绑定)
const personByDeviceId = computed(() => {
  const m = {}
  for (const p of personnel.value) {
    for (const b of (p.active_bindings || [])) {
      if (b.device_id != null) m[b.device_id] = p
    }
  }
  return m
})
// device_id → device 对象反查 (createMarkerEl 需 device.device_id / icon_asset)
const deviceById = computed(() => {
  const m = {}
  for (const d of devices.value) {
    const id = d.device_id ?? d.id
    if (id != null) m[id] = d
  }
  return m
})
// 取人员显示名/首字 (与 RTP refreshOutdoorMarkers 一致)
function _personDispName(person, device) {
  return (person && person.name) || device?.name || ''
}
function _personInitial(dispName) {
  return (dispName || '?').trim().charAt(0).toUpperCase()
}
// 按 positions 里所有 outdoor 且归属某人员的对讲机, 建/更新人员 pin marker
function renderPersonMarkers() {
  const m = map.value
  if (!m || mode.value !== 'outdoor') {
    // indoor 模式: 清掉 outdoor 人员 marker (室内由 IndoorViewEmbedded 自渲染人员)
    for (const [, rec] of personMarkers) m?.remove?.(rec.mk)
    personMarkers.clear()
    return
  }
  const seen = new Set()
  for (const did in positions.value) {
    const pos = positions.value[did]
    if (!pos || pos.mode !== 'outdoor' || !pos.outdoor) continue
    const person = personByDeviceId.value[Number(did)] || personByDeviceId.value[did]
    if (!person) continue   // 只渲染人员 (不渲染无主设备)
    const deviceId = Number(did)
    seen.add(deviceId)
    const lngLat = [pos.outdoor.lng, pos.outdoor.lat]
    const device = deviceById.value[deviceId] || { device_id: deviceId }
    const dispName = _personDispName(person, device)
    const initial = _personInitial(dispName)
    const selected = selectedIds.value.has(person.id)
    const status = deriveStatus(device)
    let rec = personMarkers.get(deviceId)
    if (!rec) {
      const el = createMarkerEl({
        device,
        status,
        selected,
        isPrimary: false,        // 不传 primary, 避免 RTP「跟踪中」CSS 文案 (派单不做跟踪)
        stale: !!pos.is_stale,
        suppressAlarm: true,
        pin: true,               // pin 结构 = 头像圆 + 名字
        isPerson: true,
        name: dispName,
        initial,
      })
      _applyTaskBadge(el, selected)   // #1: 已加入任务 → 真实子元素「任务中」标签 (不挂 ::after, 避免被裁/不渲染)
      // 点击 marker = 定位该人员 (沿用列表「一键定位」, 触发 halo + 室内外切换)
      el.addEventListener('click', () => { onLocate('person:' + person.id) })
      // #3: hover marker → 弹 tooltip (列表 hover 不接). mouseenter 设 hoverDevice + 算屏幕坐标; mouseleave 清空.
      el.addEventListener('mouseenter', () => { _onMarkerHover(deviceId) })
      el.addEventListener('mouseleave', () => { hoverDevice.value = null; hoverBoundPersonnel.value = null })
      const mk = new window.AMap.Marker({
        position: lngLat, content: el,
        offset: new window.AMap.Pixel(0, 0), zIndex: selected ? 200 : 70,
      })
      m.add(mk)
      rec = { mk, el, personId: person.id }
      personMarkers.set(deviceId, rec)
    } else {
      rec.mk.setPosition(lngLat)
      rec.personId = person.id
      updateMarkerEl(rec.el, {
        status, selected, isPrimary: false, stale: !!pos.is_stale,
        suppressAlarm: true, name: dispName, initial, isPerson: true,
      })
      _applyTaskBadge(rec.el, selected)   // #1
      rec.mk.setzIndex?.(selected ? 200 : 70)
    }
  }
  // 移除已不在线/无位置的
  for (const [deviceId, rec] of personMarkers) {
    if (!seen.has(deviceId)) { m.remove(rec.mk); personMarkers.delete(deviceId) }
  }
}
// 选中态变化时刷新已建 marker 的 selected / 「任务中」标签 (不重建, 避免位置闪烁)
function _refreshPersonMarkerSelection() {
  for (const [, rec] of personMarkers) {
    const selected = selectedIds.value.has(rec.personId)
    rec.el.classList.toggle('rt-marker--selected', selected)
    _applyTaskBadge(rec.el, selected)   // #1
    rec.mk.setzIndex?.(selected ? 200 : 70)
  }
}

// #1: 「任务中」标签 — 用真实子元素挂在 marker root (.rt-marker--pin, width:0/overflow:visible 不裁剪),
//   绝对定位在头像帽上方. 不再用 .rt-pin-cap::after (旧法标签被裁/不渲染).
function _applyTaskBadge(el, selected) {
  if (!el) return
  let badge = el.querySelector(':scope > .dw-task-badge')
  if (selected) {
    if (!badge) {
      badge = document.createElement('div')
      badge.className = 'dw-task-badge'
      badge.textContent = '任务中'
      el.appendChild(badge)
    }
  } else if (badge) {
    badge.remove()
  }
}

// #3: hover 室外人员 marker → 组装 hoverDevice (附 _status/_position) + 算屏幕坐标 + 反查绑定人员
function _onMarkerHover(deviceId) {
  const pos = positions.value[deviceId]
  const device = deviceById.value[deviceId] || { device_id: deviceId }
  const person = personByDeviceId.value[deviceId] || null
  // 富 tooltip 需要的派生字段 (与 RTP enrichedDevices 同构: _status / _position)
  hoverDevice.value = { ...device, _status: deriveStatus(device), _position: pos || null }
  hoverBoundPersonnel.value = person
  // marker 屏幕坐标 (lngLatToContainer + 地图容器 rect, 同 RTP)
  hoverPosition.value = null
  const m = map.value
  if (m && pos?.outdoor) {
    try {
      const pixel = m.lngLatToContainer(new window.AMap.LngLat(pos.outdoor.lng, pos.outdoor.lat))
      const mapElNode = baseRef.value?.getMapContainer?.()
      if (mapElNode && pixel) {
        const rect = mapElNode.getBoundingClientRect()
        hoverPosition.value = { x: rect.left + pixel.x, y: rect.top + pixel.y }
      }
    } catch (_) { hoverPosition.value = null }
  }
}

// ===== 初始加载 =====
async function loadInitial() {
  const pid = projectId.value
  if (!pid) return
  const q = '?project_id=' + pid
  // 设备 / 区域
  try {
    const r = await api.get('/api/devices' + q)
    const items = Array.isArray(r) ? r : (r.items || [])
    devices.value = items.filter(d => !d.suppressed)
  } catch (e) { console.error('[DW] load devices failed', e) }
  try {
    const a = await api.get('/api/areas' + q)
    areas.value = Array.isArray(a) ? a : (a.items || [])
  } catch (e) { console.error('[DW] load areas failed', e) }
  // 人员 / 部门
  try {
    const [pp, dp] = await Promise.all([
      api.get('/api/personnel' + q).catch(() => []),
      api.get('/api/departments' + q).catch(() => []),
    ])
    personnel.value = Array.isArray(pp) ? pp : (pp.items || [])
    departments.value = Array.isArray(dp) ? dp : (dp.items || [])
  } catch (e) { console.error('[DW] load personnel/departments failed', e) }
  // 位置 snapshot
  try {
    const snap = await positionsService.getSnapshot(pid)
    for (const it of snap.items || []) positions.value[it.device_id] = it
  } catch (e) { console.error('[DW] snapshot failed', e) }
  // #5 标识物静态层 — 加载完若地图就绪则渲染
  await loadStaticLayers()
  if (map.value) renderLandmarkLayer()
  // #4 人员 marker — snapshot 落地后渲染一次
  if (map.value) renderPersonMarkers()
}

// ===== 模式切换 =====
watch(mode, async (newMode, oldMode) => {
  if (newMode === oldMode) return
  await nextTick()
  // #4/#5: outdoor 才渲染标识物 + 人员 marker; indoor 时清掉 (室内由 IndoorViewEmbedded 自渲染)
  renderLandmarkLayer()
  renderPersonMarkers()
})

// #5: zoom 跨 16 边界 → 标识物显隐
watch(currentZoom, _applyZoomGatedLandmarks)

// #3: 选中态变化 → 刷新室外人员 marker 的选中环 + 「任务中」标签
watch(selectedIds, () => { _refreshPersonMarkerSelection() })

watch(selectedAreaId, (id) => {
  if (mode.value !== 'indoor' || !id) return
  const area = areas.value.find(a => a.id === id)
  if (area) baseRef.value?.enterIndoor?.(area)
})

// 双击区域进入 → 镜头拉近俯冲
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

// 工具: 预加载图片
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

// cinematic enter (克隆 RTP _doEnterIndoor)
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
    // 定位带目标楼层时预加载该层图 (而非基准层), 避免进入后再换层闪图
    const targetFloor = targetFloorId != null ? floors.find(f => f.id === targetFloorId) : null
    const defaultFloor = targetFloor || basis || sortedPositive[0] || floors[0]
    if (defaultFloor?.id) {
      preloadPromise = _preloadImage(`/api/floors/${defaultFloor.id}/image`, 3000)
    }
  }

  const enterMidpoint = async () => {
    await preloadPromise
    // targetFloorId 有值(定位进入) → 落该层; 无值(双击/滚轮/室内按钮) → null 让 IndoorView 自选基准层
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

// ===== 多区域选择弹窗 (区域下拉 / 双击触发的兜底 / #6 滚轮顶格进入) =====
const areaPickOpen = ref(false)
const areaPickList = ref([])
function closeAreaPick() { areaPickOpen.value = false; areaPickList.value = [] }
function onAreaPickChoose(id) {
  closeAreaPick()
  _doEnterIndoor(id, { dive: true })
}

// #6: 放大到 20x 顶格后"继续放大"(滚轮再上推) → 进入区域 (单区域直接进, 多区域弹窗)
const ZOOM_ENTER_AT = 19.99   // 地图 zoom 上限 20; ≥此值即视为"已放大到 20x"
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
function onMapWheel(e) {
  if (!e || e.deltaY >= 0) return                          // 只关心放大 (deltaY<0)
  if (_zoomEnterCooldown) return
  if (mode.value !== 'outdoor' || transitionInFlight.value || areaPickOpen.value) return
  if ((currentZoom.value ?? 0) < ZOOM_ENTER_AT) return     // 未到 20x: 让高德正常放大
  _zoomEnterCooldown = true
  setTimeout(() => { _zoomEnterCooldown = false }, 1200)
  _triggerZoomEntry()
}

// cinematic exit (克隆 RTP)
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
      // #6: 退出后仍在 20x → 短暂冷却, 防惯性滚轮立刻又被吸进去
      _armZoomEnterCooldown(1000)
      // #4/#5: 回到 outdoor, 重建标识物 + 人员 marker (indoor 期间已清)
      renderLandmarkLayer()
      renderPersonMarkers()
    },
  })
}

function onIndoorViewExit() {
  onRequestExitIndoor()
}

// ===== 派发 =====
function localToISO(v) {
  if (!v) return null
  const d = new Date(v)
  return isNaN(d.getTime()) ? null : d.toISOString()
}

async function dispatch() {
  if (!canDispatch.value || dispatching.value) return
  dispatching.value = true
  try {
    const recipients = [...selectedIds.value].map(pid => {
      const p = personById.value[pid]
      return {
        personnel_id: pid,
        delivered_device_id: (p?.active_bindings?.[0]?.device_id) ?? p?.bound_device_id ?? null,
      }
    })
    const order = createOrder({
      projectId: projectId.value,
      categoryId: categoryId.value,
      title: title.value.trim(),
      content: content.value,
      deadlineAt: localToISO(deadlineLocal.value),
      createdBy: 0,
      recipients,
    })
    // 模拟设备链路回执: 800ms 全部已送达, 1600ms 首位已阅读
    setTimeout(() => { recipients.forEach(r => markDelivered(order.id, r.personnel_id)) }, 800)
    setTimeout(() => { if (recipients[0]) markRead(order.id, recipients[0].personnel_id) }, 1600)
    router.push('/work-orders/' + order.id)
  } finally {
    dispatching.value = false
  }
}

// ===== 生命周期 =====
onMounted(async () => {
  seedDictionaryOnce()
  categories.value = listCategories()
  templates.value = listTemplates()
  rebuildInTaskIds()
  await loadInitial()
})

onUnmounted(() => {
  sseHandle?.close?.()
  if (toastTimer) clearTimeout(toastTimer)
  // #6: 解绑滚轮监听
  if (_wheelEl) { _wheelEl.removeEventListener('wheel', onMapWheel, { capture: true }); _wheelEl = null }
})
</script>

<style scoped>
.dw-immersive {
  width: 100%;
  height: 100%;
  overflow: hidden;
  position: relative;
}

.dw__map-wrap {
  position: absolute;
  inset: 0;
  overflow: hidden;
}
.dw__map-empty {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--lmg-text-muted, #94a3b8);
  font-size: 14px;
}

/* Indoor overlay 覆盖 LocationMapBase (LocationMapBase 始终 mount 不销毁) */
.dw__indoor-overlay {
  position: absolute;
  inset: 0;
  z-index: 20;
  overflow: hidden;
}
.dw__indoor-overlay :deep(.indoor-screen) {
  width: 100%;
  height: 100%;
}

/* 顶部浮窗带: 仅放 ModeCapsule (左) */
.dw__top-bar {
  position: absolute;
  top: 16px;
  left: 16px;
  right: 16px;
  z-index: 45;
  display: flex;
  align-items: flex-start;
  gap: 12px;
  pointer-events: none;
}
.dw__top-bar > * { pointer-events: auto; }
.dw__top-bar :deep(.mode-capsule) {
  position: static !important;
  top: auto !important;
  left: auto !important;
  right: auto !important;
  bottom: auto !important;
}
.dw__top-bar :deep(.lmg-panel) {
  background: rgba(255, 255, 255, 0.96);
}

/* 左侧人员浮窗 — 同 RTP 列表浮窗定位 */
.dw__list {
  position: absolute;
  top: 72px;
  left: 16px;
  bottom: 16px;
  height: auto;
  pointer-events: none;
}
.dw__list > * { pointer-events: auto; }

/* 右上「即时任务」玻璃卡 */
.dw__task-card {
  position: absolute;
  top: 16px;
  right: 16px;
  bottom: 16px;
  width: 340px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: rgba(255, 255, 255, 0.96);
  font-size: 12px;
  color: var(--lmg-text-primary);
}
.dwt-head {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 14px;
  border-bottom: 1px solid rgba(0,0,0,0.06);
  flex-shrink: 0;
}
.dwt-title { flex: 1; font-weight: 600; font-size: 13px; color: var(--lmg-text-primary); }
.dwt-count {
  font-size: 11px;
  font-weight: 600;
  color: var(--lmg-accent-strong, #0891b2);
  background: var(--lmg-accent-soft, rgba(6,182,212,0.15));
  padding: 2px 8px;
  border-radius: 10px;
}

.dwt-body {
  flex: 1;
  overflow-y: auto;
  padding: 14px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-height: 0;
}

.dwt-field { display: flex; flex-direction: column; gap: 5px; }
.dwt-label { font-size: 12px; color: var(--lmg-text-secondary); }
.dwt-ctrl {
  width: 100%;
  box-sizing: border-box;
  height: 32px;
  padding: 0 10px;
  border: 1px solid rgba(15,23,42,0.10);
  border-radius: 6px;
  background: rgba(255,255,255,0.7);
  color: var(--lmg-text-primary);
  font-size: 13px;
}
.dwt-ctrl:focus { outline: none; border-color: var(--lmg-accent, #06b6d4); }
.dwt-ctrl:disabled { opacity: 0.6; cursor: not-allowed; }
.dwt-ta {
  width: 100%;
  box-sizing: border-box;
  min-height: 64px;
  padding: 8px 10px;
  border: 1px solid rgba(15,23,42,0.10);
  border-radius: 6px;
  background: rgba(255,255,255,0.7);
  color: var(--lmg-text-primary);
  font-size: 13px;
  font-family: inherit;
  resize: vertical;
}
.dwt-ta:focus { outline: none; border-color: var(--lmg-accent, #06b6d4); }

.dwt-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  min-height: 28px;
  align-content: flex-start;
}
.dwt-chips-empty { font-size: 12px; color: var(--lmg-text-muted); }
.dwt-chip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 8px;
  border-radius: 12px;
  background: var(--lmg-hover-bg, rgba(15,23,42,0.04));
  color: var(--lmg-text-primary);
  font-size: 12px;
  border: 1px solid rgba(15,23,42,0.08);
}
.dwt-chip-x {
  cursor: pointer;
  color: var(--lmg-text-muted);
  border: none;
  background: none;
  font-size: 14px;
  padding: 0;
  line-height: 1;
}
.dwt-chip-x:hover { color: var(--lmg-status-alarm, #ef4444); }

.dwt-foot {
  flex-shrink: 0;
  padding: 12px 14px;
  border-top: 1px solid rgba(0,0,0,0.06);
}
.dwt-dispatch {
  width: 100%;
  height: 38px;
  border: 0;
  border-radius: 8px;
  background: var(--lmg-accent, #06b6d4);
  color: #fff;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.15s, opacity 0.15s;
}
.dwt-dispatch:hover:not(:disabled) { background: var(--lmg-accent-strong, #0891b2); }
.dwt-dispatch:disabled { opacity: 0.45; cursor: not-allowed; }

/* Toast */
.dw-toast {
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

/* 进入室内过渡提示 (克隆 RTP) */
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
  animation: dw-entering-spin 0.8s linear infinite;
}
@keyframes dw-entering-spin { to { transform: rotate(360deg); } }
.enter-tip-fade-enter-active, .enter-tip-fade-leave-active { transition: opacity 0.25s; }
.enter-tip-fade-enter-from, .enter-tip-fade-leave-to { opacity: 0; }

/* 多区域选择弹窗 (克隆 RTP) */
.area-pick-mask {
  position: absolute; inset: 0;
  background: rgba(8, 15, 40, 0.28);
  backdrop-filter: blur(2px);
  display: flex; align-items: center; justify-content: center;
  z-index: 1300;
  animation: dw-area-pick-fade 0.18s ease-out;
}
@keyframes dw-area-pick-fade { from { opacity: 0; } to { opacity: 1; } }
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

/* ===== #2 取消选择 模态 (选项框 + 二次确认) ===== */
.dw-modal-mask {
  position: absolute; inset: 0;
  background: rgba(8, 15, 40, 0.30);
  backdrop-filter: blur(2px);
  display: flex; align-items: center; justify-content: center;
  z-index: 1320;
  animation: dw-area-pick-fade 0.18s ease-out;
}
.dw-modal {
  width: 360px; max-height: 70vh;
  display: flex; flex-direction: column;
  overflow: hidden;
  background: rgba(255, 255, 255, 0.97);
}
.dw-modal--confirm { width: 320px; }
.dw-modal-head {
  display: flex; align-items: center;
  padding: 12px 14px;
  border-bottom: 1px solid rgba(15, 23, 42, 0.06);
  flex-shrink: 0;
}
.dw-modal-title { flex: 1; font-weight: 600; font-size: 13px; color: var(--lmg-text-primary); }
.dw-modal-close {
  width: 24px; height: 24px; border: 0; background: transparent;
  font-size: 18px; line-height: 1; cursor: pointer; border-radius: 4px;
  color: var(--lmg-text-muted);
}
.dw-modal-close:hover { background: var(--lmg-hover-bg); color: var(--lmg-text-primary); }
.dw-modal-body {
  padding: 12px 14px; overflow-y: auto;
  display: flex; flex-direction: column; gap: 8px;
}
.dw-modal-hint { margin: 0 0 2px; font-size: 12px; color: var(--lmg-text-secondary); }
.dw-modal-item {
  display: flex; align-items: center; gap: 8px;
  padding: 10px 12px; border: 1px solid rgba(15, 23, 42, 0.08);
  background: rgba(255, 255, 255, 0.6); border-radius: 8px;
  cursor: pointer; font-size: 13px; color: var(--lmg-text-primary);
  transition: background 0.15s, border-color 0.15s, transform 0.15s;
  text-align: left; font-family: inherit; width: 100%;
}
.dw-modal-item:hover {
  background: rgba(239, 68, 68, 0.08);
  border-color: rgba(239, 68, 68, 0.35);
  transform: translateX(2px);
}
.dw-modal-item-tag {
  flex-shrink: 0;
  padding: 1px 7px; border-radius: 9px;
  font-size: 10px; font-weight: 600; line-height: 1.5;
}
.dw-modal-item-tag.tag-compose { background: rgba(6, 182, 212, 0.14); color: var(--lmg-accent-strong, #0891b2); }
.dw-modal-item-tag.tag-order { background: rgba(245, 158, 11, 0.16); color: #b45309; }
.dw-modal-item-label {
  flex: 1; min-width: 0;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.dw-modal-item-meta { flex-shrink: 0; font-size: 11px; color: var(--lmg-text-muted); }
.dw-modal-confirm-text { margin: 0; font-size: 13px; line-height: 1.6; color: var(--lmg-text-primary); }
.dw-modal-foot {
  display: flex; justify-content: flex-end; gap: 8px;
  padding: 12px 14px;
  border-top: 1px solid rgba(15, 23, 42, 0.06);
  flex-shrink: 0;
}
.dw-modal-btn {
  height: 32px; padding: 0 16px; border-radius: 6px;
  font-size: 13px; font-weight: 600; cursor: pointer;
  border: 1px solid transparent; transition: background 0.15s, border-color 0.15s;
}
.dw-modal-btn--ghost {
  background: transparent; border-color: rgba(15, 23, 42, 0.14);
  color: var(--lmg-text-secondary);
}
.dw-modal-btn--ghost:hover { background: var(--lmg-hover-bg); color: var(--lmg-text-primary); }
.dw-modal-btn--danger {
  background: var(--lmg-status-alarm, #ef4444); color: #fff;
}
.dw-modal-btn--danger:hover { background: #dc2626; }
</style>

<!-- 非 scoped: 室外人员 marker 由 createMarkerEl 脱离 SFC 注入, scoped 打不到.
     选择器全部带派单根前缀或 createMarkerEl/IndoorViewEmbedded 私有类, 不会漏到全局或 RTP. -->
<style>
/* #1「任务中」标签 — 真实子元素 .dw-task-badge (JS append/remove), 挂在 marker root .rt-marker--pin.
     root 是 width:0/height:0/overflow:visible 容器, 不裁剪上方标签 (旧 .rt-pin-cap::after 会被裁/不渲染).
     绝对定位在头像帽 (.rt-pin-cap bottom:22px + 32px 高) 上方. */
.dw-immersive .rt-marker--pin > .dw-task-badge {
  position: absolute;
  left: 0;
  bottom: 58px;                 /* 头像帽顶 (22+32=54) 之上留 4px gap */
  transform: translateX(-50%);
  background: var(--lmg-accent, #0891b2);
  color: #fff;
  font-size: 10px;
  font-weight: 600;
  line-height: 1.4;
  padding: 1px 7px;
  border-radius: 7px;
  white-space: nowrap;
  pointer-events: none;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.25);
  z-index: 6;                   /* 高于 cap(z3)/name(z4), 不被任何父级裁剪 */
}

/* #2 室内: 派单页把室内被「加入任务」(focusDeviceIds 高亮) 的人员角标文案
     由「跟踪中」改成「任务中」, 保留 cyan 高亮观感, 但去掉「跟踪」语义.
     来源: IndoorViewEmbedded scoped CSS `.mk-person.is-tracking-focus .dev-pin-stem::after{content:'跟踪中'}`.
     用派单根 .dw-immersive 前缀 + !important 覆盖 content (specificity 持平, important 取胜); RTP 根非 .dw-immersive → 不受影响. */
.dw-immersive .mk-person.is-tracking-focus .dev-pin-stem::after {
  content: '任务中' !important;
}

/* 一键定位波浪环 — 自绘 (不依赖 marker DOM), 居中于目标 GPS 点, 扩散 3 次后消失. */
.dw-locate-ripple { position: absolute; width: 0; height: 0; pointer-events: none; }
.dw-locate-ripple::before,
.dw-locate-ripple::after {
  content: ''; position: absolute; top: 0; left: 0;
  width: 38px; height: 38px; margin: -19px 0 0 -19px;
  border-radius: 50%; border: 2px solid var(--lmg-accent, #0891b2);
  background: transparent; opacity: 0; pointer-events: none;
  animation: dw-locate-ring 1.1s ease-out 3 forwards;
  will-change: transform, opacity;
}
.dw-locate-ripple::after { animation-delay: 0.4s; }
@keyframes dw-locate-ring {
  0%   { transform: scale(0.3); opacity: 1; }
  60%  { opacity: 0.6; }
  100% { transform: scale(4); opacity: 0; }
}
</style>

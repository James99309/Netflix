<!--
  CheckpointMapManager.vue -- 巡更点管理地图页 (Task 2R.2 + H2 打磨).
  左侧列表仿 PersonnelListPanel 风格; 进室内默认基准层;
  列表点击 → 高亮地图点位(不弹卡); 地图点击 → 卡片跟随点位;
  确保未关联蓝牙设备显示.
-->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[
        { label: 'NetFlex', to: '/' },
        { label: '巡更管理' },
        { label: '巡更点管理' },
      ]" />

      <div class="cmm-topbar">
        <button class="cmm-btn cmm-btn-back" type="button" @click="router.push('/patrol/locations?tab=checkpoints')">
          ← 返回
        </button>
        <div class="cmm-topbar-right">
          <button class="cmm-btn" :class="pickMode ? 'cmm-btn-pick-active' : 'cmm-btn-primary'"
                  type="button" @click="togglePickMode">
            {{ pickMode ? '取消新增' : '+ 新增' }}
          </button>
        </div>
      </div>
    </template>

    <!-- main body: left list + right map -->
    <div class="cmm-body">

      <!-- ===== LEFT PANEL (PersonnelListPanel 风格) ===== -->
      <aside class="cmm-list-panel">
        <!-- header: 标题 + 计数 -->
        <header class="cmm-list-header">
          <span class="cmm-list-title">巡更点</span>
          <span class="cmm-list-counter">{{ listRows.length }} 项</span>
        </header>

        <!-- search bar -->
        <div class="cmm-search-bar">
          <div class="cmm-search-input-wrap">
            <svg class="cmm-search-icon" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
            <input
              v-model="searchKw"
              type="text"
              class="cmm-search-input"
              placeholder="搜索名称 / 编号"
            />
            <button v-if="searchKw" class="cmm-search-clear" type="button" @click="searchKw = ''">×</button>
          </div>
        </div>

        <!-- 区域/楼层选择器 -->
        <div class="cmm-selector-bar">
          <NfSelect class="cmm-area-select" v-model="selectedAreaId" :options="areaSelectOptions" placeholder="室外总览" compact />
          <NfSelect class="cmm-floor-select" v-if="selectedAreaId"
                    v-model="selectedFloorId" :options="floorSelectOptions" placeholder="选择楼层" compact />
        </div>

        <!-- list body -->
        <div class="cmm-list-body">
          <div v-if="listLoading" class="cmm-list-empty">加载中…</div>
          <div v-else-if="!listRows.length" class="cmm-list-empty">
            <template v-if="!selectedAreaId">该范围暂无点位，选择区域楼层查看室内点位</template>
            <template v-else>暂无巡更点</template>
          </div>
          <div
            v-for="row in listRows"
            :key="row._rowKind === 'checkpoint' ? row.id : ('dev_' + row._devObj.id)"
            class="cmm-row"
            :class="{
              'is-active': row._rowKind === 'checkpoint'
                ? highlightCpId === row.id
                : highlightDevId === row._devObj.id,
              'is-disabled': row._rowKind === 'checkpoint' && row.status === 'disabled'
            }"
            @click="row._rowKind === 'checkpoint' ? locateCheckpoint(row) : locateDevice(row._devObj)"
          >
            <!-- 左侧指示条 -->
            <div class="cmm-row-track-ind"></div>

            <!-- checkpoint 行: 青/紫色点头像 -->
            <div v-if="row._rowKind === 'checkpoint'"
                 class="cmm-row-avatar"
                 :class="row.source_type === 'device' ? 'avatar-device' : 'avatar-virtual'">
              <span>{{ row.source_type === 'device' ? 'B' : 'V' }}</span>
            </div>
            <!-- device 行: 琥珀色点头像 -->
            <div v-else class="cmm-row-avatar avatar-unassoc">
              <span>B</span>
            </div>

            <!-- 主体两行 -->
            <div class="cmm-row-main">
              <!-- checkpoint 行内容 -->
              <div v-if="row._rowKind === 'checkpoint'">
                <div class="cmm-row-line1">
                  <span class="cmm-row-name">{{ row.name }}</span>
                  <span class="cmm-row-status-chip" :class="row.status === 'enabled' ? 'chip-enabled' : 'chip-disabled'">
                    {{ row.status === 'enabled' ? '启用' : '停用' }}
                  </span>
                </div>
                <div class="cmm-row-line2">
                  <span v-if="row.code" class="cmm-row-code">#{{ row.code }}</span>
                  <span class="cmm-row-routes">已关联 {{ routeCountFor(row.id) }} 条路线</span>
                </div>
              </div>
              <!-- device 行内容 -->
              <div v-else>
                <div class="cmm-row-line1">
                  <span class="cmm-row-name">{{ row._devObj.name }}</span>
                  <span class="cmm-row-status-chip chip-unassoc">未关联</span>
                </div>
                <div class="cmm-row-line2">
                  <span class="cmm-row-routes" style="color:#94a3b8">蓝牙设备</span>
                </div>
              </div>
            </div>

            <!-- 右侧箭头 -->
            <div class="cmm-row-arrow">
              <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="9 18 15 12 9 6"/></svg>
            </div>
          </div>
        </div>
      </aside>

      <!-- ===== RIGHT MAP ===== -->
      <div class="cmm-map-wrap">
        <!-- Outdoor: AMap (only mounted when NOT in indoor mode) -->
        <LocationMapBase
          v-if="!indoorActive"
          ref="mapRef"
          :project-id="projectId"
          :read-only="false"
          :area-fill-scale="0.3"
          :suppress-alarm="true"
          :area-stroke="false"
          :area-label-min-zoom="15"
          :external-indoor-mount="true"
          @map:ready="onMapReady"
          @area:dblclick="onAreaDblclick"
          style="position:absolute;inset:0"
        />
        <div v-if="!indoorActive" class="cmm-map-tip">双击区域进入室内</div>

        <!-- Indoor: PatrolFloorPlan (only mounted when indoor floor is selected) -->
        <PatrolFloorPlan
          v-if="indoorActive"
          ref="pfpRef"
          :floor="selectedFloorObj"
          :markers="indoorPfpMarkers"
          :pick-mode="pickMode"
          :highlight-id="highlightCpId"
          style="position:absolute;inset:0;z-index:1"
          @floor-click="onPfpFloorClick"
          @marker-click="onPfpMarkerClick"
          @marker-pointerdown="onPfpMarkerPointerDown"
          @marker-drag="onPfpMarkerDrag"
          @marker-dragend="onPfpMarkerDragEnd"
        />

        <!-- 室内: 返回室外 -->
        <button v-if="indoorActive" class="cmm-back-outdoor" type="button" @click="exitToOutdoor">← 返回室外</button>

        <!-- pick mode hint banner (outdoor only) -->
        <Transition name="hint-fade">
          <div v-if="pickMode && !indoorActive" class="pcm-pick-hint">
            点击地图放置巡更点；点击蓝点关联已有设备
          </div>
        </Transition>
      </div>
    </div>

    <!-- ===== DETAIL CARD ===== -->
    <CheckpointDetailCard
      :visible="detailCardVisible"
      :checkpoint="detailCardCp"
      :anchor-style="detailCardStyle"
      :mode="detailCardMode"
      :device="detailCardDevice"
      @close="closeDetailCard"
      @edit="onEditFromCard"
      @delete="onDeleteFromCard"
      @disable="onDisableFromCard"
      @associate="onAssociateDevice"
    />

    <!-- ===== EDIT DRAWER ===== -->
    <CheckpointEditDrawer
      v-model:visible="drawerVisible"
      :checkpoint="drawerCp"
      :mode="drawerMode"
      :pending-pos="pendingPos"
      @save="onDrawerSave"
      @cancel="onDrawerCancel"
    />

    <!-- ===== CONFIRM DIALOG ===== -->
    <NfConfirm
      v-model:visible="confirmVisible"
      :title="confirmTitle"
      :message="confirmMessage"
      :confirm-text="confirmText"
      @confirm="confirmAction"
    />

    <!-- ===== TOAST ===== -->
    <NfToast
      v-model:visible="toast.visible"
      :message="toast.message"
      :type="toast.type"
    />
  </PageLayout>
</template>

<script setup>
import '../../styles/patrol-map.css'

import { ref, reactive, computed, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useProjectStore } from '../../stores/project'

import PageLayout from '../../components/PageLayout.vue'
import NfBreadcrumb from '../../components/NfBreadcrumb.vue'
import NfSelect from '../../components/NfSelect.vue'
import NfConfirm from '../../components/NfConfirm.vue'
import NfToast from '../../components/NfToast.vue'

import LocationMapBase from '../location-map/components/LocationMapBase.vue'
import CheckpointDetailCard from '../../components/patrol/CheckpointDetailCard.vue'
import CheckpointEditDrawer from '../../components/patrol/CheckpointEditDrawer.vue'
import PatrolFloorPlan from '../../components/patrol/PatrolFloorPlan.vue'

import { patrolApi } from '../../api/patrol'
import { refData } from '../../services/patrol/refData'
import { api } from '../../api'

// ===== Router / project =====
const route  = useRoute()
const router = useRouter()
const projectStore = useProjectStore()
const projectId = computed(() =>
  Number(route.query.project_id) || projectStore.currentProjectId || 1
)

// ===== Toast =====
const toast = reactive({ visible: false, message: '', type: 'success' })
function showToast(message, type = 'success') {
  toast.message = message; toast.type = type; toast.visible = true
}

// ===== Data =====
const allCheckpoints = ref([])
const allRoutes      = ref([])
const beaconDevices       = ref([])    // refData.beaconDevices() -- indoor
const outdoorBeaconDevices = ref([])    // refData.outdoorBeacons() -- outdoor
const landmarkData        = ref([])    // [{ id, name, outdoor_pos:[lng,lat], icon_asset }]
const listLoading    = ref(false)

async function loadCheckpoints() {
  listLoading.value = true
  try { allCheckpoints.value = await patrolApi.checkpoints.list() }
  catch (e) { console.error('[CMM] loadCheckpoints', e) }
  finally { listLoading.value = false }
}

async function loadRoutes() {
  try { allRoutes.value = await patrolApi.routes.list() }
  catch (e) { console.error('[CMM] loadRoutes', e) }
}

async function loadBeaconDevices() {
  try { beaconDevices.value = await refData.beaconDevices(projectId.value) }
  catch (e) { console.error('[CMM] loadBeaconDevices', e) }
}

async function loadOutdoorBeacons() {
  try { outdoorBeaconDevices.value = await refData.outdoorBeacons(projectId.value) }
  catch (e) { console.error('[CMM] loadOutdoorBeacons', e) }
}

async function loadLandmarks() {
  if (!projectId.value) return
  try {
    const r = await api.get(`/api/projects/${projectId.value}/outdoor-building-markers`)
    landmarkData.value = Array.isArray(r) ? r : (r.items || [])
  } catch (e) { console.error('[CMM] loadLandmarks failed', e) }
}

function routeCountFor(cpId) {
  return allRoutes.value.filter(r => (r.points || []).some(p => p.checkpoint_id === cpId)).length
}

// ===== Area/floor data (loaded directly, not from LocationMapBase) =====
const areasData = ref([])

async function loadAreasData() {
  try {
    const pid = projectId.value
    const data = await api.get('/api/areas?project_id=' + pid)
    areasData.value = Array.isArray(data) ? data : []
  } catch (e) {
    console.error('[CMM] loadAreasData', e)
    areasData.value = []
  }
}

// ===== Left-panel: area/floor selectors =====
const searchKw        = ref('')
// selectedAreaId: '' = 室外总览, else = indoor area.id (stringified)
const selectedAreaId  = ref('')
const selectedFloorId = ref('')

// Area selector options: 室外总览 first, then indoor areas (those with floors)
const areaSelectOptions = computed(() => [
  { value: '', label: '室外总览' },
  ...areasData.value
    .filter(a => a.floors && a.floors.length)
    .map(a => ({ value: String(a.id), label: a.name })),
])

// The area object matching selectedAreaId
const selectedAreaObj = computed(() =>
  areasData.value.find(a => String(a.id) === String(selectedAreaId.value)) || null
)

// Floor selector options: floors of the selected indoor area
const floorSelectOptions = computed(() => {
  if (!selectedAreaObj.value) return []
  const floors = [...(selectedAreaObj.value.floors || [])]
  floors.sort((a, b) => (a.floor_num ?? 0) - (b.floor_num ?? 0))   // 按楼层顺序
  return floors.map(f => ({ value: String(f.id), label: f.name }))
})

// Floor object (carries scale/image_width/image_height/crop_polygon for PatrolFloorPlan)
const selectedFloorObj = computed(() => {
  if (!selectedAreaObj.value || !selectedFloorId.value) return null
  const floors = selectedAreaObj.value.floors || []
  return floors.find(f => String(f.id) === String(selectedFloorId.value)) || null
})

// Key computed: indoor is active when a floor is fully selected with a valid floor object
const indoorActive = computed(() => !!selectedFloorId.value && !!selectedFloorObj.value)

// 双击室外区域 -> 进入该区域室内; 室内 -> 返回室外
function onAreaDblclick(area) { if (area && area.id != null) selectedAreaId.value = String(area.id) }
function exitToOutdoor() { selectedAreaId.value = '' }

// ===== Highlight state (#4a: list click → pulse marker, no card) =====
const highlightCpId  = ref(null)
const highlightDevId = ref(null)
let _highlightTimer = null

function setHighlight(id) {
  if (_highlightTimer) clearTimeout(_highlightTimer)
  highlightCpId.value = id
  // Auto-clear after 3 seconds
  _highlightTimer = setTimeout(() => { highlightCpId.value = null }, 3000)
}

// ===== PFP ref for worldToClient (#4b) =====
const pfpRef = ref(null)

// PFP markers: indoor checkpoints + associable beacons + temp pending
const indoorPfpMarkers = computed(() => {
  if (!selectedFloorId.value) return []
  const fStr = String(selectedFloorId.value)
  const result = []
  for (const cp of allCheckpoints.value) {
    if (cp.point_type !== 'indoor') continue
    if (String(cp.floor_id) !== fStr) continue
    if (cp.indoor_pos_x == null || cp.indoor_pos_y == null) continue
    result.push({ id: cp.id, x: cp.indoor_pos_x, y: cp.indoor_pos_y,
      kind: cp.source_type === 'virtual' ? 'virtual' : 'device', label: cp.name || '', order: null,
      selected: String(cp.id) === String(selectedCpId.value),
      disabled: cp.status === 'disabled' })
  }
  const usedDevIds = new globalThis.Set(
    allCheckpoints.value.filter(cx => cx.source_type === 'device').map(cx => String(cx.device_id))
  )
  for (const dev of beaconDevices.value) {
    if (usedDevIds.has(String(dev.id))) continue
    // #5: String-normalize floor_id comparison
    if (String(dev.floor_id) !== fStr) continue
    if (dev.indoor_pos_x == null || dev.indoor_pos_y == null) continue
    result.push({ id: 'assoc_' + dev.id, _devId: dev.id, _devObj: dev,
      x: dev.indoor_pos_x, y: dev.indoor_pos_y, kind: 'assoc',
      label: dev.name || '', order: null, selected: false, disabled: false })
  }
  if (pendingPos.value && pendingPos.value.floor_id != null &&
      String(pendingPos.value.floor_id) === fStr && pendingPos.value.indoor_pos_x != null) {
    result.push({ id: '__pending__', x: pendingPos.value.indoor_pos_x,
      y: pendingPos.value.indoor_pos_y, kind: 'temp',
      label: '新巡更点', order: null, selected: false, disabled: false,
      draggable: pendingPos.value.source_type !== 'device' })
  }
  return result
})

function onPfpFloorClick(payload) {
  if (payload && payload.inBounds === false) {
    showToast('只能在图纸范围内新增巡更点', 'error')
    return
  }
  const { x, y } = payload || {}
  if (!pickMode.value || drawerVisible.value) return
  const floorId = selectedFloorId.value
  const floorName = (selectedFloorObj.value && selectedFloorObj.value.name) || ''
  pendingPos.value = { indoor_pos_x: x, indoor_pos_y: y, floor_id: floorId, floor_name: floorName, point_type: 'indoor', source_type: 'virtual' }
  drawerCp.value = null; drawerMode.value = 'create'; drawerVisible.value = true
}

function onPfpMarkerClick(id) {
  // assoc_ prefix: show device info card at device position
  if (typeof id === 'string' && id.startsWith('assoc_')) {
    const marker = indoorPfpMarkers.value.find(m => m.id === id)
    if (!marker) return
    const dev = marker._devObj; if (!dev) return
    // Position card above device marker
    const pt = pfpRef.value?.worldToClient(dev.indoor_pos_x, dev.indoor_pos_y)
    detailCardStyle.value = pt
      ? { position: 'fixed', left: pt.clientX + 'px', top: (pt.clientY - 12) + 'px', transform: 'translate(-50%, -100%)' }
      : { position: 'fixed', left: '50%', top: '30%', transform: 'translate(-50%,-50%)' }
    detailCardMode.value = 'device'
    detailCardDevice.value = dev
    detailCardCp.value = null
    selectedCpId.value = null
    detailCardVisible.value = true
    return
  }

  // Known checkpoint marker: show detail card at marker position (#4b)
  const cp = allCheckpoints.value.find(cx => cx.id === id)
  if (!cp) return
  selectedCpId.value = cp.id
  _refreshMarkerSelected()

  // #4b: worldToClient — card appears above the clicked marker
  const pt = pfpRef.value?.worldToClient(cp.indoor_pos_x, cp.indoor_pos_y)
  detailCardStyle.value = pt
    ? { position: 'fixed', left: pt.clientX + 'px', top: (pt.clientY - 12) + 'px', transform: 'translate(-50%, -100%)' }
    : { position: 'fixed', left: '50%', top: '30%', transform: 'translate(-50%,-50%)' }

  openDetailCard(cp)
}

function onPfpMarkerPointerDown(_id) {}

// Called when user clicks 新增为巡更点 on the device info card
function onAssociateDevice() {
  const dev = detailCardDevice.value
  if (!dev) return
  closeDetailCard()
  if (!indoorActive.value) {
    // Outdoor: use GPS coords
    const lng = dev.longitude ?? dev.lng ?? null
    const lat = dev.latitude  ?? dev.lat ?? null
    pendingPos.value = { lat, lng, point_type: 'outdoor', source_type: 'device' }
    drawerCp.value = {
      source_type: 'device',
      device_id: dev.id,
      beacon_uuid: dev.beacon_uuid || '',
      name: dev.name || '',
      region: dev.region || '',
      point_type: 'outdoor',
      map_type: 'outdoor_gps',
      latitude: lat,
      longitude: lng,
    }
    drawerMode.value = 'create'
    drawerVisible.value = true
    return
  }
  const floorId = selectedFloorId.value
  const floorName = (selectedFloorObj.value && selectedFloorObj.value.name) || ''
  pendingPos.value = {
    indoor_pos_x: dev.indoor_pos_x,
    indoor_pos_y: dev.indoor_pos_y,
    floor_id: floorId,
    floor_name: floorName,
    point_type: 'indoor',
    source_type: 'device',
  }
  drawerCp.value = {
    source_type: 'device',
    device_id: dev.id,
    beacon_uuid: dev.beacon_uuid || '',
    name: dev.name || '',
    point_type: 'indoor',
    map_type: 'indoor',
    floor_id: floorId,
    floor_name: floorName,
    indoor_pos_x: dev.indoor_pos_x,
    indoor_pos_y: dev.indoor_pos_y,
  }
  drawerMode.value = 'create'
  drawerVisible.value = true
}
function onPfpMarkerDrag({ id, x, y }) {
  if (id === '__pending__' && pendingPos.value)
    pendingPos.value = Object.assign({}, pendingPos.value, { indoor_pos_x: x, indoor_pos_y: y })
}
function onPfpMarkerDragEnd({ id, x, y }) {
  if (id === '__pending__' && pendingPos.value)
    pendingPos.value = Object.assign({}, pendingPos.value, { indoor_pos_x: x, indoor_pos_y: y })
}

// ===== List filtering =====
const filteredCheckpoints = computed(() => {
  let list = allCheckpoints.value
  const kw = searchKw.value.trim().toLowerCase()
  if (kw) list = list.filter(cp =>
    (cp.name || '').toLowerCase().includes(kw) ||
    (cp.code || '').toLowerCase().includes(kw)
  )
  if (!selectedAreaId.value) {
    // Outdoor mode: show non-indoor checkpoints only
    list = list.filter(cp => cp.point_type !== 'indoor')
  } else if (selectedFloorId.value) {
    // Indoor floor selected: show checkpoints on this floor
    list = list.filter(cp => String(cp.floor_id) === String(selectedFloorId.value))
  } else {
    // Indoor area selected but no floor yet: show all indoor checkpoints in this area
    const areaObj = selectedAreaObj.value
    if (areaObj) list = list.filter(cp => cp.point_type === 'indoor' && cp.region === areaObj.name)
    else list = []
  }
  return list
})

// listRows: checkpoint rows + unassigned device rows for current view
const listRows = computed(() => {
  const kw = searchKw.value.trim().toLowerCase()
  const cpRows = filteredCheckpoints.value.map(cp => ({ ...cp, _rowKind: 'checkpoint' }))

  const usedDevIds = new globalThis.Set(
    allCheckpoints.value.filter(cx => cx.source_type === 'device').map(cx => String(cx.device_id))
  )
  let devSource = []
  if (!selectedAreaId.value) {
    devSource = outdoorBeaconDevices.value.filter(d => !usedDevIds.has(String(d.id)))
  } else if (selectedFloorId.value) {
    const fStr = String(selectedFloorId.value)
    devSource = beaconDevices.value.filter(d =>
      !usedDevIds.has(String(d.id)) && String(d.floor_id) === fStr
    )
  }
  const devRows = (kw
    ? devSource.filter(d => (d.name || '').toLowerCase().includes(kw))
    : devSource
  ).map(d => ({ _rowKind: 'device', _devObj: d }))

  return [...cpRows, ...devRows]
})

// ===== Map =====
const mapRef = ref(null)
let mapInst  = null
let mapReady = false

// Deep-link target pending open
let _deepLinkCp = null

// Outdoor AMap.Marker map: cp.id -> marker
const outdoorCpMarkers = new globalThis.Map()
// assoc-device markers: device.id -> AMap.Marker
const assocDevMarkers  = new globalThis.Map()

let mapClickHandler  = null

// Outdoor landmark markers array
const landmarkMarkers = []

// Static icon HTML helper (mirrors RealtimePositioning._staticIconHtml)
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

function renderLandmarkMarkers() {
  if (!mapInst) return
  for (const mk of landmarkMarkers) { try { mapInst.remove(mk) } catch (_) {} }
  landmarkMarkers.length = 0

  for (const bm of landmarkData.value) {
    const pos = bm.outdoor_pos
    if (!Array.isArray(pos) || pos[0] == null || pos[1] == null) continue
    const el = document.createElement('div')
    el.className = 'rt-static rt-static--landmark'
    el.title = bm.name || '标识物'
    el.innerHTML = _staticIconHtml(bm.icon_asset, 26, '🏷️')
    const mk = new window.AMap.Marker({
      position: [pos[0], pos[1]],
      content: el,
      offset: new window.AMap.Pixel(-13, -13),
      zIndex: 60,
    })
    mapInst.add(mk)
    landmarkMarkers.push(mk)
  }
}

// ===== Selected / detail card =====
const selectedCpId     = ref(null)
const detailCardVisible = ref(false)
const detailCardCp      = ref(null)
const detailCardStyle   = ref({})
const detailCardMode    = ref('checkpoint')  // 'checkpoint' | 'device'
const detailCardDevice  = ref(null)

function openDetailCard(cp) {
  detailCardCp.value = cp
  selectedCpId.value = cp.id
  detailCardMode.value = 'checkpoint'
  detailCardDevice.value = null
  detailCardVisible.value = true
}

function closeDetailCard() {
  detailCardVisible.value = false
  detailCardCp.value = null
  detailCardMode.value = 'checkpoint'
  detailCardDevice.value = null
  selectedCpId.value = null
  _refreshMarkerSelected()
}

function positionDetailCardOutdoor(cp) {
  if (!mapInst) return
  if (cp.longitude != null && cp.latitude != null) {
    try {
      const pixel = mapInst.lngLatToContainer(new window.AMap.LngLat(cp.longitude, cp.latitude))
      const mapEl = mapRef.value?.getMapContainer?.()
      if (mapEl && pixel) {
        const rect = mapEl.getBoundingClientRect()
        const x = rect.left + pixel.x + 20
        const y = rect.top + pixel.y - 60
        detailCardStyle.value = {
          position: 'fixed',
          left: Math.min(x, window.innerWidth - 280) + 'px',
          top:  Math.max(8, y) + 'px',
        }
        return
      }
    } catch (_) {}
  }
  // Fallback
  detailCardStyle.value = { position: 'fixed', left: '50%', top: '30%', transform: 'translate(-50%,-50%)' }
}

// ===== Marker rendering =====
function _cpColorClass(cp) {
  return cp.source_type === 'device' ? 'device' : 'virtual'
}

function _createOutdoorMarkerEl(cp) {
  const root = document.createElement('div')
  const cls2 = cp.source_type === 'virtual' ? 'pmk--virtual' : 'pmk--device'
  root.className = `pmk ${cls2}`
  if (cp.status === 'disabled') root.style.opacity = '0.55'
  root.innerHTML = `
    <div class="pmk-glow"></div>
    <div class="pmk-line"></div>
    <div class="pmk-cap">${cp.source_type === 'virtual' ? 'V' : 'B'}</div>
    <div class="pmk-name">${_esc(cp.name)}</div>
  `
  root.addEventListener('click', (e) => {
    e.stopPropagation()
    positionDetailCardOutdoor(cp)
    openDetailCard(cp)
    _refreshMarkerSelected()
  })
  return root
}

function _createAssocDevEl(dev) {
  const root = document.createElement('div')
  root.className = 'pmk pmk--assoc'
  root.innerHTML = `
    <div class="pmk-dot">B</div>
    <div class="pmk-name">${_esc(dev.name || String(dev.id))}</div>
  `
  root.addEventListener('click', (e) => {
    e.stopPropagation()
    if (pickMode.value) {
      _startCreateFromDevice(dev)
    } else {
      _openOutdoorDeviceCard(dev)
    }
  })
  return root
}

function _openOutdoorDeviceCard(dev) {
  const lng = dev.longitude ?? dev.lng ?? null
  const lat = dev.latitude  ?? dev.lat ?? null
  if (mapInst && lng != null && lat != null) {
    try {
      const pixel = mapInst.lngLatToContainer(new window.AMap.LngLat(lng, lat))
      const mapEl = mapRef.value?.getMapContainer?.()
      if (mapEl && pixel) {
        const rect = mapEl.getBoundingClientRect()
        detailCardStyle.value = {
          position: 'fixed',
          left: Math.min(rect.left + pixel.x, window.innerWidth - 280) + 'px',
          top:  Math.max(8, rect.top + pixel.y - 60) + 'px',
          transform: 'translate(-50%, -100%)',
        }
      } else throw new Error('no el')
    } catch (_) {
      detailCardStyle.value = { position: 'fixed', left: '50%', top: '30%', transform: 'translate(-50%,-50%)' }
    }
  } else {
    detailCardStyle.value = { position: 'fixed', left: '50%', top: '30%', transform: 'translate(-50%,-50%)' }
  }
  detailCardMode.value = 'device'
  detailCardDevice.value = dev
  detailCardCp.value = null
  selectedCpId.value = null
  detailCardVisible.value = true
}

function _esc(s) {
  return String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]))
}

function _refreshMarkerSelected() {
  for (const [id, mk] of outdoorCpMarkers) {
    const el = mk.getContent?.()
    if (el && el.classList) {
      el.classList.toggle('selected', id === selectedCpId.value)
    }
  }
}

// list-click pulse on an outdoor AMap marker (mirrors indoor PFP .highlighted ring)
let _pulseTimer = null
function _pulseOutdoorMarker(markerMap, id) {
  if (_pulseTimer) clearTimeout(_pulseTimer)
  for (const m of [outdoorCpMarkers, assocDevMarkers]) {
    for (const [, mk] of m) {
      const e = mk.getContent?.()
      if (e && e.classList) e.classList.remove('pmk-pulse')
    }
  }
  const mk = markerMap.get(id)
  if (!mk) return
  const el = mk.getContent?.()
  if (el && el.classList) {
    el.classList.add('pmk-pulse')
    _pulseTimer = setTimeout(() => { try { el.classList.remove('pmk-pulse') } catch (_) {} }, 3000)
  }
}

// Render outdoor checkpoint markers
function renderOutdoorMarkers() {
  if (!mapInst) return
  for (const [, mk] of outdoorCpMarkers) { try { mapInst.remove(mk) } catch (_) {} }
  outdoorCpMarkers.clear()

  for (const cp of allCheckpoints.value) {
    if (cp.point_type === 'indoor') continue
    if (cp.longitude == null || cp.latitude == null) continue
    const el = _createOutdoorMarkerEl(cp)
    const mk = new window.AMap.Marker({
      position: [cp.longitude, cp.latitude],
      content: el,
      offset: new window.AMap.Pixel(0, 0),
      zIndex: 100,
    })
    mapInst.add(mk)
    outdoorCpMarkers.set(cp.id, mk)
  }
}

// Render associable beacon-device markers (outdoor, not yet in checkpoints)
function renderAssocDeviceMarkers() {
  if (!mapInst) return
  for (const [, mk] of assocDevMarkers) { try { mapInst.remove(mk) } catch (_) {} }
  assocDevMarkers.clear()

  const usedDevIds = new globalThis.Set(
    allCheckpoints.value.filter(cp => cp.source_type === 'device').map(cp => String(cp.device_id))
  )

  for (const dev of outdoorBeaconDevices.value) {
    if (usedDevIds.has(String(dev.id))) continue
    const lng = dev.longitude ?? dev.lng ?? (dev.pos ? dev.pos[0] : null)
    const lat = dev.latitude  ?? dev.lat ?? (dev.pos ? dev.pos[1] : null)
    if (lng == null || lat == null) continue

    const el = _createAssocDevEl(dev)
    const mk = new window.AMap.Marker({
      position: [lng, lat],
      content: el,
      offset: new window.AMap.Pixel(0, 0),
      zIndex: 80,
    })
    mapInst.add(mk)
    assocDevMarkers.set(dev.id, mk)
  }
}

// ===== Map events =====
async function onMapReady(inst) {
  mapInst = inst
  mapReady = true
  renderOutdoorMarkers()
  // outdoorBeaconDevices may still be loading; re-render happens in onMounted after all loads
  if (outdoorBeaconDevices.value.length) renderAssocDeviceMarkers()
  _installMapClickHandler()

  // Load and render outdoor landmarks
  await loadLandmarks()
  renderLandmarkMarkers()

  // Handle ?edit=<id> deep-link after areasData is available
  const editId = route.query.edit
  if (editId) {
    const cp = allCheckpoints.value.find(c => String(c.id) === String(editId))
    if (cp) {
      if (cp.point_type === 'indoor' && cp.floor_id != null) {
        const area = areasData.value.find(a => a.name === cp.region)
        if (area) {
          _deepLinkCp = cp
          selectedAreaId.value = String(area.id)
        }
      } else {
        drawerCp.value = cp
        drawerMode.value = 'edit'
        drawerVisible.value = true
      }
    }
  }
}

// ===== Area selector watcher: drives indoor/outdoor switch =====
watch(selectedAreaId, async (newAreaId) => {
  if (!newAreaId) {
    selectedFloorId.value = ''
    return
  }

  // Switching to an indoor area: auto-select basis floor (#3)
  const area = areasData.value.find(a => String(a.id) === String(newAreaId))
  if (!area) return
  const floors = area.floors || []
  if (floors.length) {
    // #3: prefer is_basis floor, fallback to first
    const basisFloor = floors.find(f => f.is_basis === true) || floors[0]
    selectedFloorId.value = String(basisFloor.id)
  }
})

// ===== Floor selector watcher: handle floor switch (deep-link support) =====
watch(selectedFloorId, (newFloorId) => {
  if (!newFloorId) return
  if (_deepLinkCp) {
    const cp = _deepLinkCp
    if (String(cp.floor_id) !== String(newFloorId)) {
      selectedFloorId.value = String(cp.floor_id)
      return
    }
    _deepLinkCp = null
    nextTick(() => {
      drawerCp.value = cp
      drawerMode.value = 'edit'
      drawerVisible.value = true
    })
  }
})

// ===== Pick mode =====
const pickMode = ref(false)

function togglePickMode() {
  if (pickMode.value) {
    exitPickMode()
  } else {
    enterPickMode()
  }
}

function enterPickMode() {
  pickMode.value = true
  if (mapInst) mapInst.getContainer && (mapInst.getContainer().style.cursor = 'crosshair')
}

function exitPickMode() {
  pickMode.value = false
  if (mapInst) mapInst.getContainer && (mapInst.getContainer().style.cursor = '')
  _removeTempMarker()
}

function _installMapClickHandler() {
  if (!mapInst) return
  mapClickHandler = (e) => {
    if (!pickMode.value) return
    if (drawerVisible.value) return
    _handleOutdoorPick(e)
  }
  mapInst.on('click', mapClickHandler)
}

function _handleOutdoorPick(e) {
  const lng = e.lnglat?.getLng?.() ?? e.lnglat?.[0]
  const lat = e.lnglat?.getLat?.() ?? e.lnglat?.[1]
  if (lng == null || lat == null) return

  _removeTempMarker()

  const el = document.createElement('div')
  el.className = 'pcm-marker virtual temp'
  el.innerHTML = `
    <div class="pcm-pin-glow"></div>
    <div class="pcm-pin-line"></div>
    <div class="pcm-pin-cap">+</div>
    <div class="pcm-pin-name">新巡更点</div>
  `
  const tempMk = new window.AMap.Marker({
    position: [lng, lat],
    content: el,
    offset: new window.AMap.Pixel(0, 0),
    draggable: true,
    zIndex: 200,
  })
  mapInst.add(tempMk)
  _tempMarker = tempMk
  _tempMarkerIsMap = true

  tempMk.on('dragend', () => {
    const pos = tempMk.getPosition()
    pendingPos.value = { lat: pos.getLat(), lng: pos.getLng() }
  })

  pendingPos.value = { lat, lng }
  drawerCp.value = null
  drawerMode.value = 'create'
  drawerVisible.value = true
}

function _startCreateFromDevice(dev) {
  _removeTempMarker()

  const lng = dev.longitude ?? dev.lng ?? (dev.pos ? dev.pos[0] : null)
  const lat = dev.latitude  ?? dev.lat ?? (dev.pos ? dev.pos[1] : null)

  if (lng != null && lat != null) {
    const el = document.createElement('div')
    el.className = 'pcm-marker device temp'
    el.innerHTML = `
      <div class="pcm-pin-glow"></div>
      <div class="pcm-pin-line"></div>
      <div class="pcm-pin-cap">B</div>
      <div class="pcm-pin-name">${_esc(dev.name || '')}</div>
    `
    const tempMk = new window.AMap.Marker({
      position: [lng, lat],
      content: el,
      offset: new window.AMap.Pixel(0, 0),
      draggable: true,
      zIndex: 200,
    })
    mapInst.add(tempMk)
    _tempMarker = tempMk
    _tempMarkerIsMap = true
    tempMk.on('dragend', () => {
      const pos = tempMk.getPosition()
      pendingPos.value = { lat: pos.getLat(), lng: pos.getLng() }
    })
    pendingPos.value = { lat, lng }
  }

  drawerCp.value = {
    source_type: 'device',
    device_id: dev.id,
    beacon_uuid: dev.beacon_uuid || '',
    name: dev.name || '',
    region: dev.region || '',
    point_type: 'outdoor',
    map_type: 'outdoor_gps',
    latitude: lat, longitude: lng,
  }
  drawerMode.value = 'create'
  drawerVisible.value = true
}

let _tempMarker      = null
let _tempMarkerIsMap = false

function _removeTempMarker() {
  if (!_tempMarker) return
  if (_tempMarkerIsMap) {
    try { mapInst?.remove(_tempMarker) } catch (_) {}
  } else {
    if (_tempMarker.parentNode) _tempMarker.parentNode.removeChild(_tempMarker)
  }
  _tempMarker = null
  _tempMarkerIsMap = false
}

// ===== pendingPos (live coord update from drag) =====
const pendingPos = ref(null)

// ===== Drawer =====
const drawerVisible = ref(false)
const drawerCp      = ref(null)
const drawerMode    = ref('create')

async function onDrawerSave(payload) {
  try {
    if (drawerMode.value === 'create') {
      await patrolApi.checkpoints.create(payload)
      showToast('巡更点已创建')
    } else {
      await patrolApi.checkpoints.update(payload.id, payload)
      showToast('巡更点已更新')
    }
    drawerVisible.value = false
    pendingPos.value = null
    _removeTempMarker()
    exitPickMode()
    await loadCheckpoints()
    if (!indoorActive.value) {
      renderOutdoorMarkers()
      renderAssocDeviceMarkers()
    }
  } catch (e) {
    console.error('[CMM] save checkpoint', e)
    showToast('保存失败', 'error')
  }
}

function onDrawerCancel() {
  drawerVisible.value = false
  pendingPos.value = null
  _removeTempMarker()
  if (drawerMode.value === 'create') exitPickMode()
}

// ===== Detail card actions =====
function onEditFromCard(cp) {
  closeDetailCard()
  drawerCp.value = cp
  drawerMode.value = 'edit'
  drawerVisible.value = true
}

function onDeleteFromCard(cp) {
  closeDetailCard()
  openConfirm(
    `删除巡更点 "${cp.name}"?`,
    '该操作不可恢复。若点位已关联路线，请先移除关联。',
    '删除',
    async () => {
      try {
        await patrolApi.checkpoints.remove(cp.id)
        showToast('巡更点已删除')
        await loadCheckpoints()
        if (!indoorActive.value) {
          renderOutdoorMarkers()
          renderAssocDeviceMarkers()
          if (cp.source_type === 'device') {
            await loadBeaconDevices()
            renderAssocDeviceMarkers()
          }
        }
      } catch (e) {
        showToast('删除失败', 'error')
      }
    }
  )
}

function onDisableFromCard(cp) {
  const nextStatus = cp.status === 'enabled' ? 'disabled' : 'enabled'
  const verb = nextStatus === 'disabled' ? '停用' : '启用'
  closeDetailCard()
  openConfirm(
    `${verb}巡更点 "${cp.name}"?`,
    `确认要${verb}该巡更点吗？`,
    verb,
    async () => {
      try {
        await patrolApi.checkpoints.update(cp.id, { status: nextStatus })
        showToast(`已${verb}`)
        await loadCheckpoints()
        if (!indoorActive.value) {
          renderOutdoorMarkers()
        }
      } catch (e) {
        showToast(`操作失败`, 'error')
      }
    }
  )
}

// ===== Confirm dialog =====
const confirmVisible = ref(false)
const confirmTitle   = ref('')
const confirmMessage = ref('')
const confirmText    = ref('确认')
let   confirmAction  = () => {}

function openConfirm(title, message, text, action) {
  confirmTitle.value   = title
  confirmMessage.value = message
  confirmText.value    = text
  confirmAction        = action
  confirmVisible.value = true
}

// ===== Locate checkpoint from list (#4a: highlight only, no card) =====
function locateCheckpoint(cp) {
  // #4a: set highlight on map marker; do NOT open detail card
  setHighlight(cp.id)

  if (cp.point_type !== 'indoor') {
    if (cp.longitude != null && cp.latitude != null && mapInst) {
      mapInst.setCenter([cp.longitude, cp.latitude])
    }
    _pulseOutdoorMarker(outdoorCpMarkers, cp.id)
    return
  }

  // Indoor cp: drill into the correct area/floor
  const area = areasData.value.find(a => a.name === cp.region)
  if (!area) return

  const areaIdStr = String(area.id)
  if (selectedAreaId.value !== areaIdStr) {
    _deepLinkCp = null  // do not open drawer on this navigate
    selectedAreaId.value = areaIdStr
    // watcher selects basis floor; override to cp's floor if different
    nextTick(() => {
      if (cp.floor_id && String(selectedFloorId.value) !== String(cp.floor_id)) {
        selectedFloorId.value = String(cp.floor_id)
      }
    })
    return
  }
  // Same area, switch floor if needed
  if (cp.floor_id && String(selectedFloorId.value) !== String(cp.floor_id)) {
    selectedFloorId.value = String(cp.floor_id)
  }
}

// ===== Locate unassigned device from list =====
function locateDevice(dev) {
  // list click = locate + highlight pulse only (NO card); map marker click opens the card
  if (!indoorActive.value) {
    const lng = dev.longitude ?? dev.lng ?? (dev.pos ? dev.pos[0] : null)
    const lat = dev.latitude  ?? dev.lat ?? (dev.pos ? dev.pos[1] : null)
    if (lng != null && lat != null && mapInst) mapInst.setCenter([lng, lat])
    _pulseOutdoorMarker(assocDevMarkers, dev.id)
  } else {
    // indoor: PFP pulses the marker whose id matches highlightCpId
    setHighlight('assoc_' + dev.id)
  }
}

// ===== Lifecycle =====
onMounted(async () => {
  await Promise.all([loadCheckpoints(), loadRoutes(), loadBeaconDevices(), loadAreasData(), loadOutdoorBeacons(), loadLandmarks()])
  // After all data loaded, re-render outdoor markers if map is ready
  // (onMapReady may have run with empty data due to parallel load race)
  if (mapReady && !indoorActive.value) {
    renderOutdoorMarkers()
    renderAssocDeviceMarkers()
  }
})

onUnmounted(() => {
  if (mapInst && mapClickHandler) {
    try { mapInst.off('click', mapClickHandler) } catch (_) {}
  }
  _removeTempMarker()
  if (_highlightTimer) clearTimeout(_highlightTimer)
  for (const mk of landmarkMarkers) { try { mapInst?.remove(mk) } catch (_) {} }
  landmarkMarkers.length = 0
})
</script>

<style scoped>
/* ===== Layout ===== */
.cmm-topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 0 0;
}
.cmm-topbar-right { display: flex; gap: 8px; }

.cmm-btn {
  padding: 6px 14px;
  border-radius: 6px;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  border: 1px solid var(--border-light, rgba(255,255,255,0.1));
  background: var(--input-bg, rgba(255,255,255,0.07));
  color: var(--text-secondary, #94a3b8);
  transition: all 0.15s;
}
.cmm-btn:hover { color: var(--text-primary, #e5e7eb); }
.cmm-btn-back { color: var(--text-secondary, #94a3b8); }
.cmm-btn-primary {
  background: #06b6d4;
  color: #0f172a;
  border-color: transparent;
}
.cmm-btn-primary:hover { background: #0891b2; color: #0f172a; }
.cmm-btn-pick-active {
  background: rgba(6,182,212,0.15);
  color: #67e8f9;
  border-color: rgba(6,182,212,0.4);
  animation: pick-pulse 1.5s ease-in-out infinite;
}
@keyframes pick-pulse { 50% { box-shadow: 0 0 12px rgba(6,182,212,0.5); } }

/* ===== Main body ===== */
.cmm-body {
  display: flex;
  height: 100%;
  overflow: hidden;
}

/* ===== Left panel (仿 PersonnelListPanel) ===== */
.cmm-list-panel {
  width: 300px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  border-right: 1px solid rgba(15,23,42,0.08);
  background: rgba(255,255,255,0.96);
  overflow: hidden;
  font-size: 12px;
  color: #0f172a;
}

/* header (仿 .plp-header) */
.cmm-list-header {
  display: flex;
  align-items: baseline;
  padding: 12px 14px 8px 14px;
  flex-shrink: 0;
  border-bottom: 1px solid rgba(15,23,42,0.06);
}
.cmm-list-title {
  flex: 1;
  font-size: 13px;
  font-weight: 600;
  color: #0f172a;
}
.cmm-list-counter {
  color: #94a3b8;
  font-size: 11px;
}

/* search bar (仿 .plp-search-bar) */
.cmm-search-bar {
  display: flex;
  align-items: center;
  padding: 8px 14px 6px;
  flex-shrink: 0;
}
.cmm-search-input-wrap {
  position: relative;
  flex: 1;
}
.cmm-search-icon {
  position: absolute;
  left: 8px;
  top: 50%;
  transform: translateY(-50%);
  width: 13px;
  height: 13px;
  color: #94a3b8;
  pointer-events: none;
  display: block;
}
.cmm-search-input {
  width: 100%;
  height: 28px;
  padding: 0 28px 0 28px;
  border: 1px solid rgba(15,23,42,0.10);
  border-radius: 4px;
  font-size: 13px;
  color: #0f172a;
  background: rgba(255,255,255,0.6);
  box-sizing: border-box;
  outline: none;
}
.cmm-search-input:focus { border-color: #06b6d4; }
.cmm-search-clear {
  position: absolute;
  right: 4px;
  top: 50%;
  transform: translateY(-50%);
  width: 20px; height: 20px;
  border: 0; background: transparent;
  cursor: pointer;
  font-size: 16px;
  color: #94a3b8;
  border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  line-height: 1;
}
.cmm-search-clear:hover { background: rgba(15,23,42,0.04); }

/* selector bar */
.cmm-selector-bar {
  display: flex;
  flex-direction: row;
  gap: 8px;
  align-items: center;
  padding: 4px 14px 8px;
  border-bottom: 1px solid rgba(15,23,42,0.06);
  flex-shrink: 0;
}
.cmm-selector-bar > * {
  flex: 1;
  min-width: 0;
}
/* Area selector gets more width so long names fit */
.cmm-selector-bar .cmm-area-select {
  flex: 1.4;
}
.cmm-selector-bar .cmm-floor-select {
  flex: 1;
}
/* ===== NfSelect overrides (scoped :deep, limited to left panel) ===== */
:deep(.cmm-selector-bar .nf-select-trigger) {
  font-size: 13px;
  white-space: nowrap;
  overflow: hidden;
}
:deep(.cmm-selector-bar .nf-select-trigger .nf-select-value) {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
:deep(.cmm-selector-bar .nf-select-option) {
  font-size: 13px;
}
:deep(.cmm-selector-bar .nf-select-dropdown) {
  min-width: 0 !important;
  width: 100% !important;
  box-sizing: border-box;
}

/* list body */
.cmm-list-body {
  flex: 1;
  overflow-y: auto;
  padding: 4px 0;
}
.cmm-list-body::-webkit-scrollbar { width: 8px; }
.cmm-list-body::-webkit-scrollbar-track { background: transparent; }
.cmm-list-body::-webkit-scrollbar-thumb { background: rgba(15,23,42,0.18); border-radius: 4px; border: 2px solid transparent; background-clip: padding-box; }
.cmm-list-body::-webkit-scrollbar-thumb:hover { background: rgba(15,23,42,0.32); background-clip: padding-box; }
:deep(.cmm-selector-bar .nf-select-dropdown::-webkit-scrollbar) { width: 8px; }
:deep(.cmm-selector-bar .nf-select-dropdown::-webkit-scrollbar-track) { background: transparent; }
:deep(.cmm-selector-bar .nf-select-dropdown::-webkit-scrollbar-thumb) { background: rgba(15,23,42,0.18); border-radius: 4px; border: 2px solid transparent; background-clip: padding-box; }
:deep(.cmm-selector-bar .nf-select-dropdown::-webkit-scrollbar-thumb:hover) { background: rgba(15,23,42,0.32); background-clip: padding-box; }
.cmm-back-outdoor {
  position: absolute; top: 12px; left: 12px; z-index: 6;
  display: flex; align-items: center; gap: 4px; height: 32px; padding: 0 14px;
  border: 1px solid rgba(15,23,42,0.12); border-radius: 8px; cursor: pointer;
  background: rgba(255,255,255,0.95); color: #0f172a; font-size: 13px; font-weight: 600;
  box-shadow: 0 2px 8px rgba(8,15,40,0.12);
}
.cmm-back-outdoor:hover { background: #fff; border-color: #06b6d4; color: #0e7490; }
.cmm-map-tip {
  position: absolute; top: 12px; left: 12px; z-index: 6;
  padding: 5px 12px; border-radius: 8px; background: rgba(15,23,42,0.62); color: #e2e8f0;
  font-size: 12px; pointer-events: none;
}
.cmm-list-empty {
  text-align: center;
  color: #94a3b8;
  font-size: 12px;
  padding: 24px 16px;
  line-height: 1.6;
}

/* ===== Row (仿 .plp-row: 60px 双行布局) ===== */
.cmm-row {
  position: relative;
  display: flex;
  align-items: center;
  height: 60px;
  padding: 0 6px 0 0;
  cursor: pointer;
  transition: background 0.1s;
  border-bottom: 1px solid rgba(15,23,42,0.04);
}
.cmm-row:hover { background: rgba(6,182,212,0.07); }
.cmm-row.is-active { background: rgba(6,182,212,0.12); }
.cmm-row.is-disabled { opacity: 0.6; }

/* 左侧活跃指示条 (仿 .plp-row-track-ind) */
.cmm-row-track-ind {
  width: 3px;
  align-self: stretch;
  background: transparent;
  flex-shrink: 0;
}
.cmm-row.is-active .cmm-row-track-ind { background: #06b6d4; }

/* 圆形色点头像 (仿 .plp-row-avatar) */
.cmm-row-avatar {
  width: 28px;
  height: 28px;
  margin: 0 8px 0 9px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  font-size: 11px;
  font-weight: 700;
  color: #fff;
  box-sizing: border-box;
}
.cmm-row-avatar.avatar-device {
  background: #06b6d4;
  border: 2px solid rgba(6,182,212,0.4);
}
.cmm-row-avatar.avatar-virtual {
  background: #8b5cf6;
  border: 2px solid rgba(139,92,246,0.4);
}
.cmm-row-avatar.avatar-unassoc {
  background: #d97706;
  border: 2px solid rgba(217,119,6,0.4);
}
.chip-unassoc {
  background: rgba(148,163,184,0.10);
  color: #64748b;
}

/* 主体两行 (仿 .plp-row-main) */
.cmm-row-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding-right: 4px;
  overflow: hidden;
}
.cmm-row-line1 {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
}
.cmm-row-line2 {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  height: 18px;
}
.cmm-row-name {
  font-size: 13px;
  font-weight: 600;
  color: #0f172a;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  flex: 1;
  min-width: 0;
}

/* 状态胶囊 (仿 .plp-row-loc) */
.cmm-row-status-chip {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 10px;
  font-size: 10px;
  line-height: 1.4;
  white-space: nowrap;
  flex-shrink: 0;
}
.chip-enabled {
  background: rgba(16,185,129,0.10);
  color: #047857;
}
.chip-disabled {
  background: rgba(148,163,184,0.10);
  color: #64748b;
}
.cmm-row-code {
  font-size: 11px;
  color: #64748b;
  font-family: monospace;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 80px;
}
.cmm-row-routes {
  font-size: 11px;
  color: #94a3b8;
  white-space: nowrap;
}

/* 右侧箭头 (仿 .plp-row-detail) */
.cmm-row-arrow {
  width: 28px;
  height: 28px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  color: #cbd5e1;
}
.cmm-row-arrow svg { width: 16px; height: 16px; display: block; }
.cmm-row:hover .cmm-row-arrow { color: #64748b; }
.cmm-row.is-active .cmm-row-arrow { color: #06b6d4; }

/* ===== Right map ===== */
.cmm-map-wrap {
  flex: 1;
  position: relative;
  overflow: hidden;
}

/* ===== Hint banner transition ===== */
.hint-fade-enter-active { transition: opacity 0.2s, transform 0.2s; }
.hint-fade-leave-active { transition: opacity 0.15s, transform 0.15s; }
.hint-fade-enter-from, .hint-fade-leave-to { opacity: 0; transform: translateX(-50%) translateY(-8px); }
</style>

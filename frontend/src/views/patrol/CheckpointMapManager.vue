<!--
  CheckpointMapManager.vue -- 巡更点管理地图页 (Task 2R.2).
  左侧列表 + 右侧 LocationMapBase; 新增 pick-mode; 编辑/停用/删除 detail card.
  deep-link: ?edit=<id> 自动打开编辑抽屉.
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
        <button class="cmm-btn cmm-btn-back" type="button" @click="router.push('/patrol/locations')">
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

      <!-- ===== LEFT PANEL ===== -->
      <aside class="cmm-list-panel">
        <!-- filters -->
        <div class="cmm-list-filters">
          <input v-model="searchKw" class="cmm-search" placeholder="搜索名称 / 编号" />
          <NfSelect v-model="filterRegion" :options="regionOptions" placeholder="全部区域" compact />
          <NfSelect v-if="filterRegion && areaFloors.length"
                    v-model="filterFloorId" :options="floorOptions" placeholder="全部楼层" compact />
        </div>

        <!-- list -->
        <div class="cmm-list-body">
          <div v-if="listLoading" class="cmm-list-empty">加载中…</div>
          <div v-else-if="!filteredCheckpoints.length" class="cmm-list-empty">暂无巡更点</div>
          <div v-else>
            <div
              v-for="cp in filteredCheckpoints"
              :key="cp.id"
              class="cmm-list-item"
              :class="{ active: selectedCpId === cp.id, disabled: cp.status === 'disabled' }"
              @click="locateCheckpoint(cp)"
            >
              <div class="cmm-item-head">
                <span class="cmm-item-badge" :class="cp.source_type === 'device' ? 'badge-device' : 'badge-virtual'">
                  {{ cp.source_type === 'device' ? '设备' : '虚拟' }}
                </span>
                <span class="cmm-item-name">{{ cp.name }}</span>
                <span v-if="cp.status === 'disabled'" class="cmm-item-disabled-tag">停用</span>
              </div>
              <div class="cmm-item-meta">
                <span v-if="cp.code" class="cmm-item-code">{{ cp.code }}</span>
                <span v-if="cp.region" class="cmm-item-region">{{ cp.region }}</span>
                <span v-if="cp.point_type === 'indoor' && cp.floor_name" class="cmm-item-floor">{{ cp.floor_name }}</span>
                <span class="cmm-item-routes">关联路线 {{ routeCountFor(cp.id) }}</span>
              </div>
            </div>
          </div>
        </div>
      </aside>

      <!-- ===== RIGHT MAP ===== -->
      <div class="cmm-map-wrap">
        <LocationMapBase
          ref="mapRef"
          :project-id="projectId"
          :read-only="false"
          :area-fill-scale="0.3"
          :area-stroke="true"
          :area-label-min-zoom="15"
          @map:ready="onMapReady"
          @indoor:enter="onIndoorEnter"
          @indoor:exit="onIndoorExit"
          @floor:change="onFloorChange"
          style="position:absolute;inset:0"
        />

        <!-- pick mode hint banner -->
        <Transition name="hint-fade">
          <div v-if="pickMode" class="pcm-pick-hint">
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
      @close="closeDetailCard"
      @edit="onEditFromCard"
      @delete="onDeleteFromCard"
      @disable="onDisableFromCard"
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

import { patrolApi } from '../../api/patrol'
import { refData } from '../../services/patrol/refData'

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
const beaconDevices  = ref([])    // refData.beaconDevices()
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

function routeCountFor(cpId) {
  return allRoutes.value.filter(r => (r.points || []).some(p => p.checkpoint_id === cpId)).length
}

// ===== Left-panel filters =====
const searchKw     = ref('')
const filterRegion = ref('')
const filterFloorId = ref('')

const regionOptions = computed(() => {
  const set = new globalThis.Set()
  for (const cp of allCheckpoints.value) if (cp.region) set.add(cp.region)
  return [{ value: '', label: '全部区域' }, ...[...set].sort().map(r => ({ value: r, label: r }))]
})

// Floors of the selected region (from LocationMapBase cached areas)
const areaFloors = computed(() => {
  if (!filterRegion.value || !mapRef.value) return []
  const areas = mapRef.value.getCachedAreas?.() || []
  const area = areas.find(a => a.name === filterRegion.value)
  return area?.floors || []
})

const floorOptions = computed(() => [
  { value: '', label: '全部楼层' },
  ...areaFloors.value.map(f => ({ value: f.id, label: f.name })),
])

const filteredCheckpoints = computed(() => {
  let list = allCheckpoints.value
  const kw = searchKw.value.trim().toLowerCase()
  if (kw) list = list.filter(cp =>
    (cp.name || '').toLowerCase().includes(kw) ||
    (cp.code || '').toLowerCase().includes(kw)
  )
  if (filterRegion.value) list = list.filter(cp => cp.region === filterRegion.value)
  if (filterFloorId.value) list = list.filter(cp => cp.floor_id === filterFloorId.value)
  return list
})

// Reset floor filter when region changes
watch(filterRegion, () => { filterFloorId.value = '' })

// ===== Map =====
const mapRef = ref(null)
let mapInst  = null

// Outdoor AMap.Marker map: cp.id -> marker
const outdoorCpMarkers = new globalThis.Map()
// assoc-device markers: device.id -> AMap.Marker
const assocDevMarkers  = new globalThis.Map()
// Indoor DOM elements: cp.id -> element (placed in indoorMarkerLayer)
const indoorCpEls      = new globalThis.Map()
// Indoor assoc-device DOM elements: device.id -> DOM el
const indoorAssocEls   = new globalThis.Map()
// temp marker for new pick
let tempMarker       = null   // AMap.Marker (outdoor) or DOM el (indoor)
let tempMarkerIsMap  = false  // true = AMap.Marker, false = DOM in indoorLayer
let mapClickHandler  = null

// Current indoor state
const indoorAreaRef  = ref(null)  // area object from indoor:enter
const indoorFloorId  = ref(null)

// ===== Selected / detail card =====
const selectedCpId     = ref(null)
const detailCardVisible = ref(false)
const detailCardCp      = ref(null)
const detailCardStyle   = ref({})

function openDetailCard(cp) {
  detailCardCp.value = cp
  selectedCpId.value = cp.id
  detailCardVisible.value = true
  positionDetailCard(cp)
}

function closeDetailCard() {
  detailCardVisible.value = false
  detailCardCp.value = null
  selectedCpId.value = null
  _refreshMarkerSelected()
}

function positionDetailCard(cp) {
  if (!mapInst) return
  // Outdoor: use lngLatToContainer
  if (cp.point_type !== 'indoor' && cp.longitude != null && cp.latitude != null) {
    try {
      const pixel = mapInst.lngLatToContainer(new window.AMap.LngLat(cp.longitude, cp.latitude))
      const mapEl = mapRef.value?.getMapContainer?.()
      if (mapEl && pixel) {
        const rect = mapEl.getBoundingClientRect()
        const x = rect.left + pixel.x + 20
        const y = rect.top + pixel.y - 60
        detailCardStyle.value = {
          left: Math.min(x, window.innerWidth - 280) + 'px',
          top:  Math.max(8, y) + 'px',
        }
        return
      }
    } catch (_) {}
  }
  // Indoor or fallback: center card on screen
  detailCardStyle.value = { left: '50%', top: '30%', transform: 'translateX(-50%)' }
}

// ===== Marker rendering =====
function _cpColorClass(cp) {
  return cp.source_type === 'device' ? 'device' : 'virtual'
}

function _createOutdoorMarkerEl(cp) {
  const root = document.createElement('div')
  root.className = `pcm-marker ${_cpColorClass(cp)}`
  if (cp.status === 'disabled') root.classList.add('disabled')
  if (selectedCpId.value === cp.id) root.classList.add('selected')
  root.innerHTML = `
    <div class="pcm-pin-glow"></div>
    <div class="pcm-pin-line"></div>
    <div class="pcm-pin-cap">${cp.source_type === 'device' ? 'B' : 'P'}</div>
    <div class="pcm-pin-name">${_esc(cp.name)}</div>
  `
  root.addEventListener('click', (e) => {
    e.stopPropagation()
    openDetailCard(cp)
    _refreshMarkerSelected()
  })
  return root
}

function _createAssocDevEl(dev) {
  const root = document.createElement('div')
  root.className = 'pcm-marker assoc-device'
  root.innerHTML = `
    <div class="pcm-dev-dot">B</div>
    <div class="pcm-dev-name">${_esc(dev.name || dev.id)}</div>
  `
  root.addEventListener('click', (e) => {
    e.stopPropagation()
    if (pickMode.value) {
      // Associate this device as a new checkpoint
      _startCreateFromDevice(dev)
    }
  })
  return root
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

// Render outdoor checkpoint markers
function renderOutdoorMarkers() {
  if (!mapInst) return
  // Remove all old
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
    allCheckpoints.value.filter(cp => cp.source_type === 'device').map(cp => cp.device_id)
  )

  for (const dev of beaconDevices.value) {
    if (usedDevIds.has(dev.id)) continue
    // Only render if the device has outdoor coords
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

// ===== Indoor marker rendering =====
function _createIndoorEl(cp) {
  const el = document.createElement('div')
  el.className = `pcm-indoor-marker ${_cpColorClass(cp)}`
  if (cp.status === 'disabled') el.classList.add('disabled')
  if (selectedCpId.value === cp.id) el.classList.add('selected')
  el.innerHTML = `
    <div class="pcm-pin-glow"></div>
    <div class="pcm-pin-line"></div>
    <div class="pcm-pin-cap">${cp.source_type === 'device' ? 'B' : 'P'}</div>
    <div class="pcm-pin-name">${_esc(cp.name)}</div>
  `
  el.style.pointerEvents = 'auto'
  el.addEventListener('click', (e) => {
    e.stopPropagation()
    openDetailCard(cp)
  })
  return el
}

function renderIndoorMarkers(floorId) {
  if (!mapRef.value) return
  const layer = mapRef.value.getMarkerLayer()
  if (!layer) return

  // Clear old indoor cp elements
  for (const [, el] of indoorCpEls) {
    if (el.parentNode) el.parentNode.removeChild(el)
  }
  indoorCpEls.clear()
  // Clear old indoor assoc device elements
  for (const [, el] of indoorAssocEls) {
    if (el.parentNode) el.parentNode.removeChild(el)
  }
  indoorAssocEls.clear()

  if (!floorId) return

  // Normalize floorId to string for reliable comparison (seed uses numbers, API may use strings)
  const fStr = String(floorId)

  // Render checkpoints on this floor
  for (const cp of allCheckpoints.value) {
    if (cp.point_type !== 'indoor') continue
    if (String(cp.floor_id) !== fStr) continue
    if (cp.indoor_pos_x == null || cp.indoor_pos_y == null) continue

    const { px, py } = mapRef.value.floorWorldToPixel(cp.indoor_pos_x, cp.indoor_pos_y)
    const el = _createIndoorEl(cp)
    el.style.left = px + 'px'
    el.style.top  = py + 'px'
    layer.appendChild(el)
    indoorCpEls.set(cp.id, el)
  }

  // Render beacon devices on this floor that are NOT yet associated to a checkpoint
  const usedDevIds = new globalThis.Set(
    allCheckpoints.value.filter(cp => cp.source_type === 'device').map(cp => String(cp.device_id))
  )
  for (const dev of beaconDevices.value) {
    if (usedDevIds.has(String(dev.id))) continue
    if (String(dev.floor_id) !== fStr) continue
    if (dev.indoor_pos_x == null || dev.indoor_pos_y == null) continue
    const { px, py } = mapRef.value.floorWorldToPixel(dev.indoor_pos_x, dev.indoor_pos_y)
    const el = _createAssocDevEl(dev)
    el.style.position = 'absolute'
    el.style.left = px + 'px'
    el.style.top  = py + 'px'
    layer.appendChild(el)
    indoorAssocEls.set(String(dev.id), el)
  }
}

function clearIndoorMarkers() {
  for (const [, el] of indoorCpEls) {
    if (el.parentNode) el.parentNode.removeChild(el)
  }
  indoorCpEls.clear()
  for (const [, el] of indoorAssocEls) {
    if (el.parentNode) el.parentNode.removeChild(el)
  }
  indoorAssocEls.clear()
}

// ===== Map events =====
// Flag: set true when auto-enter is triggered; cleared in onIndoorEnter to signal deep-link handling
let _autoEnterPending = false

async function onMapReady(inst) {
  mapInst = inst
  renderOutdoorMarkers()
  renderAssocDeviceMarkers()
  _installMapClickHandler()

  // Auto-enter the indoor area so the page opens on the floor plan (not a blank outdoor map).
  // getCachedAreas() fills after loadAreas() which runs concurrently; poll up to ~3s.
  _autoEnterPending = true
  let _retries = 0
  const tryAutoEnter = () => {
    if (!mapRef.value) { _autoEnterPending = false; return }
    const areas = mapRef.value.getCachedAreas?.() || []
    if (!areas.length && _retries < 30) {
      _retries++
      setTimeout(tryAutoEnter, 100)
      return
    }
    if (!areas.length) {
      console.warn('[CMM] no areas after retries; skipping auto-enter')
      _autoEnterPending = false
      return
    }
    // Pick target area: first indoor checkpoint's region, or fallback to named real area
    const firstIndoor = allCheckpoints.value.find(cp => cp.point_type === 'indoor' && cp.region)
    const targetName  = firstIndoor?.region || '真实图纸区域'
    const targetArea  = areas.find(a => a.name === targetName)
                     || areas.find(a => a.name === '真实图纸区域')
                     || areas[0]
    if (!targetArea) { _autoEnterPending = false; return }
    filterRegion.value = targetArea.name
    mapRef.value.enterIndoor(targetArea)  // fires onIndoorEnter after ~500ms
  }
  setTimeout(tryAutoEnter, 100)
}

function onIndoorEnter(area) {
  indoorAreaRef.value = area
  const floors = area.floors || []

  // Prefer the floor_id of the first checkpoint in this area for the default landing floor
  let targetFloorId = null
  const areaCps = allCheckpoints.value.filter(
    cp => cp.point_type === 'indoor' && cp.region === area.name && cp.floor_id != null
  )
  if (areaCps.length) {
    const fid   = String(areaCps[0].floor_id)
    const match = floors.find(f => String(f.id) === fid)
    if (match) targetFloorId = match.id
  }
  // Fallback: basis or lowest numbered floor
  if (!targetFloorId) {
    const basis  = floors.find(f => f.is_basis)
    const sorted = floors.filter(f => (f.floor_num ?? 0) >= 1).sort((a, b) => (a.floor_num||0) - (b.floor_num||0))
    const def    = basis || sorted[0] || floors[0]
    targetFloorId = def?.id || null
  }

  indoorFloorId.value = targetFloorId
  filterRegion.value  = area.name
  if (targetFloorId != null) filterFloorId.value = targetFloorId

  nextTick(() => {
    // switchFloor is valid now that indoorMode is active
    if (targetFloorId && mapRef.value) mapRef.value.switchFloor?.(targetFloorId)
    nextTick(() => {
      renderIndoorMarkers(targetFloorId)

      // Deep-link: ?edit=<id> — handled here so the floor plan + markers are rendered first
      if (_autoEnterPending) {
        _autoEnterPending = false
        const editId = route.query.edit
        if (editId) {
          const cp = allCheckpoints.value.find(c => c.id === editId)
          if (cp) {
            if (cp.floor_id && String(cp.floor_id) !== String(targetFloorId)) {
              // Checkpoint lives on a different floor — switch to it
              const cpFid = cp.floor_id
              filterFloorId.value = cpFid
              mapRef.value?.switchFloor?.(cpFid)
              nextTick(() => {
                renderIndoorMarkers(cpFid)
                drawerCp.value = cp
                drawerMode.value = 'edit'
                drawerVisible.value = true
              })
            } else {
              drawerCp.value = cp
              drawerMode.value = 'edit'
              drawerVisible.value = true
            }
          }
        }
      }
    })
  })
}

function onIndoorExit() {
  indoorAreaRef.value = null
  indoorFloorId.value = null
  clearIndoorMarkers()
}

function onFloorChange(floorId) {
  indoorFloorId.value = floorId
  nextTick(() => renderIndoorMarkers(floorId))
}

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
    // If drawer is already open (user picked a spot), don't re-open
    if (drawerVisible.value) return

    const isIndoor = !!indoorAreaRef.value
    if (isIndoor) {
      _handleIndoorPick(e)
    } else {
      _handleOutdoorPick(e)
    }
  }
  mapInst.on('click', mapClickHandler)
}

function _handleOutdoorPick(e) {
  const lng = e.lnglat?.getLng?.() ?? e.lnglat?.[0]
  const lat = e.lnglat?.getLat?.() ?? e.lnglat?.[1]
  if (lng == null || lat == null) return

  _removeTempMarker()

  // Drop temp marker
  const el = document.createElement('div')
  el.className = 'pcm-marker virtual temp'
  el.innerHTML = `
    <div class="pcm-pin-glow"></div>
    <div class="pcm-pin-line"></div>
    <div class="pcm-pin-cap">+</div>
    <div class="pcm-pin-name">新巡更点</div>
  `
  tempMarker = new window.AMap.Marker({
    position: [lng, lat],
    content: el,
    offset: new window.AMap.Pixel(0, 0),
    draggable: true,
    zIndex: 200,
  })
  mapInst.add(tempMarker)
  tempMarkerIsMap = true

  // Track drag
  tempMarker.on('dragend', () => {
    const pos = tempMarker.getPosition()
    pendingPos.value = { lat: pos.getLat(), lng: pos.getLng() }
  })

  pendingPos.value = { lat, lng }

  // Pre-fill and open drawer
  drawerCp.value = null
  drawerMode.value = 'create'
  drawerVisible.value = true
}

function _handleIndoorPick(e) {
  // Indoor: e.pixel gives the click position in the map container.
  // We use floorWorldToPixel for forward transform; for inverse we approximate:
  // pixel (container) -> indoorMarkerLayer -> compute world coords via inverse ratio.
  // NOTE: LocationMapBase only exposes the forward transform (floorWorldToPixel).
  // We compute the inverse manually using the same formulas.
  if (!mapRef.value) return

  const overlay = mapRef.value.getCachedAreas?.()
    .find(a => a.name === (indoorAreaRef.value?.name || ''))

  const currentFloor = mapRef.value.getCurrentFloor?.()
  if (!currentFloor) return

  // Use pixel from click event (relative to map container)
  const mapEl = mapRef.value.getMapContainer?.()
  if (!mapEl || !e.pixel) return

  const scale = Number(currentFloor.scale) || 0
  const imgW  = Number(currentFloor.image_width) || 0
  const imgH  = Number(currentFloor.image_height) || 0

  // We need floorPlanOverlayEl rect. We don't have direct access, but
  // we can reverse-engineer via floorWorldToPixel(0,0) => gives offsetX/Y in layer coords.
  const layer = mapRef.value.getMarkerLayer()
  if (!layer) return

  // Compute origin pixel of overlay in layer coords:
  // floorWorldToPixel(0,0) = { px: offsetX, py: offsetY }
  const origin = mapRef.value.floorWorldToPixel(0, 0)
  // floorWorldToPixel(1,0) = { px: offsetX + rect.width/widthM }
  const ptX = mapRef.value.floorWorldToPixel(1, 0)

  const overlayWidthPx = (ptX.px - origin.px) * (scale > 0 && imgW > 0 ? imgW / scale : 1)
  const overlayHeightPxFromX = overlayWidthPx // square approximation if no y known
  const ptY = mapRef.value.floorWorldToPixel(0, 1)
  const overlayHeightPx = (ptY.py - origin.py) * (scale > 0 && imgH > 0 ? imgH / scale : 1)

  const widthM  = (scale > 0 && imgW > 0) ? imgW / scale : 100
  const heightM = (scale > 0 && imgH > 0) ? imgH / scale : 100

  // Click pixel in layer (layer has same top/left as map container, 0-based)
  const layerRect  = layer.getBoundingClientRect()
  const clickPixel = e.pixel  // { x, y } relative to map container pixel origin

  // Approximate: layerRect top-left is 0,0 in the layer; overlayRect offset = origin
  const relX = clickPixel.x - origin.px
  const relY = clickPixel.y - origin.py

  // Inverse ratio
  const overlayRect_w = ptX.px !== origin.px
    ? Math.abs(ptX.px - origin.px) * widthM   // actually = rect.width
    : 100
  const overlayRect_h = ptY.py !== origin.py
    ? Math.abs(ptY.py - origin.py) * heightM
    : 100

  // world coords
  const worldX = relX * (widthM / (overlayRect_w || 1))
  const worldY = relY * (heightM / (overlayRect_h || 1))

  // Place indoor temp marker
  _removeTempMarker()
  const layer2 = mapRef.value.getMarkerLayer()
  if (layer2) {
    const el = document.createElement('div')
    el.className = 'pcm-indoor-marker virtual temp'
    el.innerHTML = `
      <div class="pcm-pin-glow"></div>
      <div class="pcm-pin-line"></div>
      <div class="pcm-pin-cap">+</div>
      <div class="pcm-pin-name">新巡更点</div>
    `
    el.style.left = clickPixel.x + 'px'
    el.style.top  = clickPixel.y + 'px'
    el.style.pointerEvents = 'none'
    layer2.appendChild(el)
    tempMarker = el
    tempMarkerIsMap = false
  }

  const floorName = mapRef.value.getCurrentFloor?.()?.name || ''
  const floorId   = indoorFloorId.value

  pendingPos.value = {
    indoor_pos_x: worldX,
    indoor_pos_y: worldY,
    floor_id:   floorId,
    floor_name: floorName,
  }

  drawerCp.value = null
  drawerMode.value = 'create'
  drawerVisible.value = true
}

function _startCreateFromDevice(dev) {
  // Pick mode + device click: pre-fill with device info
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
    tempMarker = new window.AMap.Marker({
      position: [lng, lat],
      content: el,
      offset: new window.AMap.Pixel(0, 0),
      draggable: true,
      zIndex: 200,
    })
    mapInst.add(tempMarker)
    tempMarkerIsMap = true
    tempMarker.on('dragend', () => {
      const pos = tempMarker.getPosition()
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

function _removeTempMarker() {
  if (!tempMarker) return
  if (tempMarkerIsMap) {
    try { mapInst?.remove(tempMarker) } catch (_) {}
  } else {
    if (tempMarker.parentNode) tempMarker.parentNode.removeChild(tempMarker)
  }
  tempMarker = null
  tempMarkerIsMap = false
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
    renderOutdoorMarkers()
    renderAssocDeviceMarkers()
    if (indoorAreaRef.value) renderIndoorMarkers(indoorFloorId.value)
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
        renderOutdoorMarkers()
        renderAssocDeviceMarkers()
        if (indoorAreaRef.value) renderIndoorMarkers(indoorFloorId.value)
        // If it was a device checkpoint, reload assoc markers to make device re-associable
        if (cp.source_type === 'device') {
          await loadBeaconDevices()
          renderAssocDeviceMarkers()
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
        renderOutdoorMarkers()
        if (indoorAreaRef.value) renderIndoorMarkers(indoorFloorId.value)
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

// ===== Locate checkpoint from list =====
function locateCheckpoint(cp) {
  selectedCpId.value = cp.id
  _refreshMarkerSelected()

  if (cp.point_type !== 'indoor') {
    if (cp.longitude != null && cp.latitude != null && mapInst) {
      mapInst.setCenter([cp.longitude, cp.latitude])
    }
    openDetailCard(cp)
    return
  }

  // Indoor: enter the area then switch floor
  if (!mapRef.value) return
  const areas = mapRef.value.getCachedAreas?.() || []
  const area  = areas.find(a => a.name === cp.region)
  if (area) {
    mapRef.value.enterIndoor(area)
    if (cp.floor_id) {
      nextTick(() => {
        mapRef.value?.switchFloor?.(cp.floor_id)
        nextTick(() => {
          // Position the detail card
          openDetailCard(cp)
        })
      })
    } else {
      nextTick(() => openDetailCard(cp))
    }
  }
}

// ===== Lifecycle =====
// Note: ?edit=<id> deep-link is handled in onIndoorEnter after auto-enter.
onMounted(async () => {
  await Promise.all([loadCheckpoints(), loadRoutes(), loadBeaconDevices()])
})

onUnmounted(() => {
  if (mapInst && mapClickHandler) {
    try { mapInst.off('click', mapClickHandler) } catch (_) {}
  }
  _removeTempMarker()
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

/* ===== Left panel ===== */
.cmm-list-panel {
  width: 300px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  border-right: 1px solid var(--border-light, rgba(255,255,255,0.08));
  background: var(--bg, #0f172a);
  overflow: hidden;
}
.cmm-list-filters {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 12px;
  border-bottom: 1px solid var(--border-light, rgba(255,255,255,0.06));
  flex-shrink: 0;
}
.cmm-search {
  background: var(--input-bg, rgba(255,255,255,0.06));
  border: 1px solid var(--border-light, rgba(255,255,255,0.1));
  border-radius: 6px;
  color: var(--text-primary, #e5e7eb);
  font-size: 13px;
  padding: 6px 10px;
  outline: none;
  width: 100%;
  box-sizing: border-box;
}
.cmm-search:focus { border-color: #06b6d4; }

.cmm-list-body { flex: 1; overflow-y: auto; }

.cmm-list-empty {
  text-align: center;
  color: var(--text-secondary, #64748b);
  font-size: 13px;
  padding: 32px 16px;
}

.cmm-list-item {
  padding: 10px 14px;
  cursor: pointer;
  border-bottom: 1px solid var(--border-light, rgba(255,255,255,0.04));
  transition: background 0.12s;
}
.cmm-list-item:hover { background: rgba(255,255,255,0.04); }
.cmm-list-item.active { background: rgba(6,182,212,0.1); border-left: 2px solid #06b6d4; }
.cmm-list-item.disabled { opacity: 0.55; }

.cmm-item-head {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 3px;
}
.cmm-item-badge {
  font-size: 10px;
  font-weight: 600;
  padding: 1px 6px;
  border-radius: 8px;
  flex-shrink: 0;
}
.badge-device {
  background: rgba(6,182,212,0.15);
  color: #67e8f9;
  border: 1px solid rgba(6,182,212,0.3);
}
.badge-virtual {
  background: rgba(139,92,246,0.15);
  color: #c4b5fd;
  border: 1px solid rgba(139,92,246,0.3);
}
.cmm-item-name {
  font-size: 13px;
  font-weight: 500;
  color: var(--text-primary, #e5e7eb);
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.cmm-item-disabled-tag {
  font-size: 10px;
  color: #f87171;
  background: rgba(239,68,68,0.1);
  border: 1px solid rgba(239,68,68,0.2);
  border-radius: 4px;
  padding: 0 5px;
  flex-shrink: 0;
}
.cmm-item-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  font-size: 11px;
  color: var(--text-secondary, #64748b);
}
.cmm-item-code { font-family: monospace; }
.cmm-item-routes { color: #475569; }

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

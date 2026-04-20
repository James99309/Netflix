<template>
  <div class="patrol-routes-page">
    <!-- ========== LIST VIEW ========== -->
    <div v-show="!editorVisible">
      <div class="page-header">
        <h1 class="page-title">路线列表</h1>
        <button class="btn-primary" @click="openEditor(null)">
          <Plus :size="16" />
          新建
        </button>
      </div>

      <!-- Filter Bar -->
      <div class="filter-bar">
        <span class="filter-label">路线名称</span>
        <input class="filter-input" v-model="searchKeyword" placeholder="输入路线名称搜索" @keydown.enter="queryRoutes" />
        <button class="btn-filter" @click="queryRoutes">
          <Search :size="14" />
          查询
        </button>
        <button class="btn-reset" @click="resetFilter">重置</button>
      </div>

      <!-- Data Table -->
      <div>
        <div class="table-header">
          <span>编号</span>
          <span>名称</span>
          <span>巡更模式</span>
          <span>点位数</span>
          <span>创建时间</span>
          <span style="text-align:right">操作</span>
        </div>
        <div v-if="filteredRoutes.length === 0" class="empty-state">
          <RouteIcon :size="48" style="opacity:0.4;margin-bottom:16px" />
          <p>暂无巡更路线数据</p>
        </div>
        <template v-else>
          <div class="table-row" v-for="(r, i) in filteredRoutes" :key="r.id">
            <div class="table-cell num-col">{{ i + 1 }}</div>
            <div class="table-cell name-col">{{ r.name }}</div>
            <div class="table-cell">
              <span class="mode-badge" :class="r.mode === 'random' ? 'random' : 'seq'">
                {{ r.mode === 'random' ? '无固定顺序巡更' : '顺序巡更' }}
              </span>
            </div>
            <div class="table-cell num" style="color:var(--text-2)">{{ r.checkpoint_count ?? 0 }}</div>
            <div class="table-cell num" style="color:var(--text-2)">{{ fmtDate(r.created_at) }}</div>
            <div class="table-cell table-actions">
              <button class="action-link" @click="openEditor(r.id)">编辑</button>
              <button class="action-link danger" @click="confirmDeleteRoute(r)">删除</button>
            </div>
          </div>
        </template>
      </div>

      <div class="pagination" v-if="filteredRoutes.length > 0">
        <span class="pagination-info">共计 <span class="num">{{ filteredRoutes.length }}</span> 条</span>
      </div>
    </div>

    <!-- ========== ROUTE EDITOR ========== -->
    <div class="route-editor" :class="{ active: editorVisible }">
      <!-- Editor top bar -->
      <div class="editor-topbar">
        <div class="editor-breadcrumb">
          <span class="bc-link" @click="closeEditor()">路线规划</span>
          <span class="bc-sep">/</span>
          <span class="bc-current">{{ editRouteId ? '编辑巡更路线' : '创建巡更路线' }}</span>
        </div>
        <div class="editor-topbar-actions">
          <button class="btn-secondary" @click="closeEditor()">取消</button>
          <button class="btn-primary" @click="saveRoute()">
            <Check :size="16" />
            保存
          </button>
        </div>
      </div>

      <!-- Editor body -->
      <div class="editor-body">
        <!-- Left panel -->
        <div class="editor-left">
          <div class="editor-left-inner">
            <div class="editor-section">
              <div class="editor-form-group">
                <label class="editor-label">路线名称</label>
                <input class="editor-input" v-model="routeName" placeholder="输入路线名称" />
              </div>
            </div>

            <div class="editor-section">
              <div class="editor-label" style="margin-bottom:10px">巡更模式</div>
              <div class="radio-group">
                <div class="radio-item" :class="{ checked: editorMode === 'seq' }" @click="selectMode('seq')">
                  <div class="radio-dot"></div>
                  <span class="radio-text">顺序巡更</span>
                </div>
                <div class="radio-item" :class="{ checked: editorMode === 'random' }" @click="selectMode('random')">
                  <div class="radio-dot"></div>
                  <span class="radio-text">无固定顺序巡更</span>
                </div>
              </div>
            </div>

            <div class="editor-section">
              <div class="cp-create-tabs">
                <button class="cp-create-tab" :class="{ active: cpCreateMode === 'outdoor' }" @click="setCpCreateMode('outdoor')">室外(高德)</button>
                <button class="cp-create-tab" :class="{ active: cpCreateMode === 'indoor' }" @click="setCpCreateMode('indoor')">室内(蓝牙信标)</button>
              </div>
              <div class="cp-create-hint">{{ cpCreateHintText }}</div>
            </div>

            <div class="editor-section">
              <div class="editor-section-title">
                <span>点位列表</span>
                <span class="editor-section-count num">{{ editorCheckpoints.length }} 个点位</span>
              </div>
              <div class="cp-list">
                <div v-if="editorCheckpoints.length === 0" class="cp-empty">
                  <MapPinOff :size="28" style="margin-bottom:8px;display:block;margin-left:auto;margin-right:auto;opacity:0.4" />
                  暂无点位，在地图上点击创建
                </div>
                <template v-else>
                  <div class="cp-item" v-for="(cp, idx) in editorCheckpoints" :key="cp.id || idx"
                       draggable="true" @dragstart="onDragStart($event, idx)" @dragover.prevent
                       @drop="onDrop($event, idx)" @dragend="onDragEnd">
                    <div class="cp-drag-handle"><GripVertical :size="14" /></div>
                    <div class="cp-index">{{ idx + 1 }}</div>
                    <div class="cp-info"><div class="cp-name">{{ cp.name }}</div></div>
                    <span class="cp-type-badge" :class="cp.type === 'indoor' ? 'indoor' : 'outdoor'">
                      {{ cp.type === 'indoor' ? '室内' : '室外' }}
                    </span>
                    <button class="cp-remove" @click="removeCheckpoint(idx)" title="移除"><X :size="14" /></button>
                  </div>
                </template>
              </div>
            </div>
          </div>
        </div>

        <!-- Right map area -->
        <div class="editor-right" ref="editorRightRef" @mousemove="peHandleFloorPlanHover" @mouseleave="peHandleMouseLeave">
          <div ref="patrolMapRef" style="width:100%;height:100%"></div>

          <!-- Indoor overlays -->
          <div ref="peFogDiv" class="patrol-map-fog"></div>
          <div ref="peBdDiv" class="patrol-floor-boundary"></div>
          <div ref="peFpDiv" class="patrol-floor-plan"></div>
          <div ref="peMkDiv" class="patrol-indoor-markers"></div>

          <!-- Checkpoint overlay -->
          <div ref="cpOverlayRef" class="cp-overlay"></div>

          <!-- Indoor indicator -->
          <div class="patrol-indoor-indicator" :class="{ visible: indoorIndicatorVisible }">
            <Building2 :size="14" />
            <span class="building-name">{{ indoorBuildingName }}</span>
            <span>·</span>
            <span class="floor-label">{{ indoorFloorLabel }}</span>
          </div>

          <!-- Floor selector -->
          <div class="patrol-floor-selector" :class="{ visible: floorSelectorVisible }">
            <div class="patrol-floor-list" :class="{ open: floorListOpen }">
              <button v-for="f in floorEntries" :key="f.key" class="patrol-floor-list-btn"
                      :class="{ active: f.key === activeFloorKey }"
                      @click="switchFloor(f.key, f.label)">{{ f.label }}</button>
            </div>
            <button class="patrol-floor-btn active" @click="floorListOpen = !floorListOpen">
              <span class="num">{{ activeFloorLabel || '-' }}</span>
            </button>
          </div>

          <div class="map-hint" v-show="!peIndoorMode">
            <div class="hint-dot"></div>
            地图展示巡更路线，点位连线为顺序路线
          </div>

          <!-- Naming bubble -->
          <div class="cp-name-bubble" :class="{ active: nameBubbleVisible }" :style="nameBubbleStyle">
            <div class="cp-name-bubble-title">新建巡更点位</div>
            <input class="cp-name-bubble-input" v-model="nameBubbleValue" placeholder="输入点位名称"
                   ref="nameBubbleInput" @keydown.enter.prevent="confirmCpCreate" @keydown.escape.prevent="cancelCpCreate" />
            <div class="cp-name-bubble-actions">
              <button class="cp-name-bubble-cancel" @click="cancelCpCreate">取消</button>
              <button class="cp-name-bubble-confirm" @click="confirmCpCreate">确认</button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Delete Confirm -->
    <NfConfirm
      v-model:visible="deleteConfirmVisible"
      title="确认删除"
      :message="`确定要删除路线「${deletingRoute?.name}」吗？删除后不可恢复。`"
      confirm-text="确定删除"
      @confirm="doDeleteRoute"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, nextTick, watch } from 'vue'
import { api } from '../api'
import { Plus, Search, Check, X, GripVertical, MapPinOff, Building2, Route as RouteIcon } from 'lucide-vue-next'
import NfConfirm from '../components/NfConfirm.vue'
import { useProjectStore } from '../stores/project'

const projectStore = useProjectStore()

// ===================================================
// DATA STATE
// ===================================================
const allRoutes = ref([])
const filteredRoutes = ref([])
const allCheckpoints = ref([])
const searchKeyword = ref('')

// Editor state
const editorVisible = ref(false)
const editRouteId = ref(null)
const routeName = ref('')
const editorMode = ref('seq')
const editorCheckpoints = ref([])

// Delete confirm
const deleteConfirmVisible = ref(false)
const deletingRoute = ref(null)

// ===================================================
// UTILITIES
// ===================================================
function fmtDate(s) {
  if (!s) return '—'
  const d = new Date(s)
  if (isNaN(d)) return s
  return d.getFullYear() + '-' +
    String(d.getMonth() + 1).padStart(2, '0') + '-' +
    String(d.getDate()).padStart(2, '0') + ' ' +
    String(d.getHours()).padStart(2, '0') + ':' +
    String(d.getMinutes()).padStart(2, '0')
}

// ===================================================
// LOAD DATA
// ===================================================
async function loadRoutes() {
  try {
    allRoutes.value = await api.get('/api/patrol/routes' + (projectStore.currentProjectId ? '?project_id=' + projectStore.currentProjectId : ''))
  } catch {
    allRoutes.value = []
  }
  filteredRoutes.value = [...allRoutes.value]
}

watch(() => projectStore.currentProjectId, () => { loadRoutes() })

async function loadCheckpoints() {
  try {
    const qs = projectStore.currentProjectId ? '?project_id=' + projectStore.currentProjectId : ''
    allCheckpoints.value = await api.get('/api/patrol/checkpoints' + qs)
  } catch {
    allCheckpoints.value = []
  }
}

function queryRoutes() {
  const kw = searchKeyword.value.trim().toLowerCase()
  filteredRoutes.value = kw
    ? allRoutes.value.filter(r => r.name.toLowerCase().includes(kw))
    : [...allRoutes.value]
}

function resetFilter() {
  searchKeyword.value = ''
  filteredRoutes.value = [...allRoutes.value]
}

// ===================================================
// DELETE
// ===================================================
function confirmDeleteRoute(route) {
  deletingRoute.value = route
  deleteConfirmVisible.value = true
}

async function doDeleteRoute() {
  if (!deletingRoute.value) return
  const id = deletingRoute.value.id
  try {
    await api.delete(`/api/patrol/routes/${id}`)
  } catch { /* continue with local update */ }
  allRoutes.value = allRoutes.value.filter(r => r.id !== id)
  filteredRoutes.value = filteredRoutes.value.filter(r => r.id !== id)
  deletingRoute.value = null
}

// ===================================================
// MODE SELECTION
// ===================================================
function selectMode(mode) {
  editorMode.value = mode
  updateMap()
}

// ===================================================
// CHECKPOINT ADD / REMOVE / REORDER
// ===================================================
function removeCheckpoint(index) {
  editorCheckpoints.value.splice(index, 1)
  updateMap()
}

let _dragSrcIdx = null
function onDragStart(e, idx) {
  _dragSrcIdx = idx
  e.dataTransfer.effectAllowed = 'move'
  e.currentTarget.style.opacity = '0.5'
}
function onDrop(e, idx) {
  e.preventDefault()
  if (_dragSrcIdx === null || _dragSrcIdx === idx) return
  const moved = editorCheckpoints.value.splice(_dragSrcIdx, 1)[0]
  editorCheckpoints.value.splice(idx, 0, moved)
  _dragSrcIdx = null
  updateMap()
}
function onDragEnd() {
  _dragSrcIdx = null
}

// ===================================================
// MAP STATE
// ===================================================
const patrolMapRef = ref(null)
const editorRightRef = ref(null)
const cpOverlayRef = ref(null)
const peFogDiv = ref(null)
const peBdDiv = ref(null)
const peFpDiv = ref(null)
const peMkDiv = ref(null)
const nameBubbleInput = ref(null)

let patrolMap = null
let mapMarkers = []
let mapPolyline = null

// Building/device/indoor state
let pe_cachedAreas = []
let pe_buildings = []
let pe_devices = {}
let pe_boundaryPolygons = []
let pe_deviceMarkers = []
let pe_devicesVisible = false
let pe_outdoorBldg = null
const peIndoorMode = ref(false)
let pe_activeBuilding = null
const PE_DEVICE_MIN_ZOOM = 15
const PE_INDOOR_DEVICE_MIN_ZOOM = 19
const PE_INDOOR_ZOOM = 19
const PE_HOVER_MIN_ZOOM = 20

let _hoveringFloorPlan = false
let _hoverBuilding = null
let _hoverHideTimer = null
let pe_mapDataLoaded = false
let pe_mapDataPromise = null

// Indoor UI state
const indoorIndicatorVisible = ref(false)
const floorSelectorVisible = ref(false)
const indoorBuildingName = ref('')
const indoorFloorLabel = ref('')
const floorListOpen = ref(false)
const floorEntries = ref([])
const activeFloorKey = ref('')
const activeFloorLabel = ref('-')

// Checkpoint create state
const cpCreateMode = ref('outdoor')
let cpOutdoorCounter = 0
let cpIndoorCounter = 0
let _pendingCpCreate = null
const nameBubbleVisible = ref(false)
const nameBubbleValue = ref('')
const nameBubbleStyle = ref({})

const cpCreateHintText = computed(() =>
  _hoveringFloorPlan ? '点击平面图创建室内点位，移出创建室外点位' : '在右侧地图上点击创建巡更点位'
)

// SVG icon paths for devices
const pe_deviceSvgPaths = {
  'radio': '<path d="M4.9 19.1C1 15.2 1 8.8 4.9 4.9"/><path d="M7.8 16.2c-2.3-2.3-2.3-6.1 0-8.5"/><circle cx="12" cy="12" r="2"/><path d="M16.2 7.8c2.3 2.3 2.3 6.1 0 8.5"/><path d="M19.1 4.9C23 8.8 23 15.1 19.1 19"/>',
  'router': '<rect width="20" height="8" x="2" y="14" rx="2"/><path d="M6.01 18H6"/><path d="M10.01 18H10"/><path d="M15 10v4"/><path d="M17.84 7.17a4 4 0 0 0-5.66 0"/><path d="M20.66 4.34a8 8 0 0 0-11.31 0"/>',
}

// ===================================================
// EDITOR OPEN / CLOSE
// ===================================================
async function openEditor(routeId) {
  editRouteId.value = routeId
  editorCheckpoints.value = []
  editorMode.value = 'seq'
  routeName.value = ''
  cpCreateMode.value = 'outdoor'
  cpOutdoorCounter = 0
  cpIndoorCounter = 0
  _pendingCpCreate = null
  nameBubbleVisible.value = false

  if (routeId) {
    try {
      const route = await api.get(`/api/patrol/routes/${routeId}`)
      routeName.value = route.name || ''
      editorMode.value = route.mode || 'seq'
      editorCheckpoints.value = (route.checkpoints || []).map(cp => {
        const full = allCheckpoints.value.find(c => c.id === cp.id) || cp
        const entry = { id: full.id, name: full.name || cp.name, type: full.type || cp.type, pos: full.pos || cp.pos, floor_id: full.floor_id || cp.floor_id || null }
        if (cp.waypoints && cp.waypoints.length) entry.waypoints = cp.waypoints
        return entry
      })
    } catch {
      const found = allRoutes.value.find(r => r.id === routeId)
      if (found) {
        routeName.value = found.name
        editorMode.value = found.mode
        const n = found.checkpoint_count || 3
        editorCheckpoints.value = allCheckpoints.value.slice(0, n).map(c => ({ ...c, floor_id: c.floor_id || null }))
      }
    }
  }

  editorVisible.value = true
  await nextTick()
  setTimeout(() => initMap(), 80)
}

function closeEditor() {
  editorVisible.value = false
  if (_hoverHideTimer) { clearTimeout(_hoverHideTimer); _hoverHideTimer = null }
  _hoveringFloorPlan = false
  _hoverBuilding = null
  peIndoorMode.value = false
  pe_activeBuilding = null
  pe_boundaryPolygons.forEach(p => { try { p.setMap(null) } catch {} })
  pe_boundaryPolygons = []
  pe_deviceMarkers.forEach(m => { try { m.setMap(null) } catch {} })
  pe_deviceMarkers = []
  pe_devicesVisible = false
  pe_outdoorBldg = null
  indoorIndicatorVisible.value = false
  floorSelectorVisible.value = false

  if (peFpDiv.value) { peFpDiv.value.classList.remove('visible', 'has-polygon'); peFpDiv.value.style.clipPath = ''; peFpDiv.value.style.backgroundImage = '' }
  if (peFogDiv.value) peFogDiv.value.classList.remove('visible')
  if (peBdDiv.value) { peBdDiv.value.classList.remove('visible', 'has-polygon'); peBdDiv.value.innerHTML = '' }
  if (peMkDiv.value) { peMkDiv.value.classList.remove('visible', 'show-indoor-devices'); peMkDiv.value.querySelectorAll('.patrol-indoor-marker').forEach(el => el.remove()) }
  if (cpOverlayRef.value) cpOverlayRef.value.innerHTML = ''

  if (patrolMap) {
    try { patrolMap.destroy() } catch {}
    patrolMap = null
    mapMarkers = []
    mapPolyline = null
  }
}

// ===================================================
// BUILDING HELPERS
// ===================================================
function pe_convertAreasToBuildings(areas) {
  return areas.filter(a => (a.floors && a.floors.length > 0) || a.boundaryPolygon).map(a => {
    const floorsObj = {}
    ;(a.floors || []).forEach(f => { floorsObj[f.name] = { label: f.name, id: f.id } })
    return {
      id: 'cfg_' + a.id, name: a.name, center: a.center,
      sw: a.bounds.sw, ne: a.bounds.ne,
      currentFloor: a.floors?.length > 0 ? a.floors[0].name : null,
      floors: floorsObj, rotate: a.layerTransform?.rotate || 0,
      fromConfig: true, boundaryPolygon: a.boundaryPolygon || null,
      hasFloorPlans: (a.floors || []).some(f => f.hasFloorPlan),
    }
  })
}

function pe_convertDevices(apiDevices, areasData) {
  const result = {}
  const floorLookup = {}
  areasData.forEach(a => a.floors.forEach(f => { floorLookup[f.id] = { areaId: a.id, floorName: f.name } }))
  apiDevices.forEach(d => {
    const key = 'd' + d.id
    const entry = { name: d.name, type: d.type, loc: d.location_desc || '', pos: d.pos || [121.3775, 31.2785], status: d.status || 'offline', icon: d.icon || 'radio' }
    if (d.floor_id && floorLookup[d.floor_id]) {
      const fl = floorLookup[d.floor_id]; entry.building = 'cfg_' + fl.areaId; entry.floor = fl.floorName
    }
    if (d.indoorPos) entry.indoorPos = d.indoorPos
    result[key] = entry
  })
  return result
}

function pe_pointInBuilding(lngLat, building) {
  return lngLat[0] >= building.sw[0] && lngLat[0] <= building.ne[0] && lngLat[1] >= building.sw[1] && lngLat[1] <= building.ne[1]
}

function pe_getBuildingAtCenter() {
  if (!patrolMap) return null
  const c = patrolMap.getCenter()
  const lngLat = [c.getLng(), c.getLat()]
  for (const b of pe_buildings) { if (pe_pointInBuilding(lngLat, b)) return b }
  return null
}

function pe_getPolyBBox(buildingId, floorName) {
  try {
    const areaId = buildingId.replace('cfg_', '')
    const area = pe_cachedAreas.find(a => String(a.id) === areaId)
    const floor = area?.floors?.find(f => f.name === floorName)
    const poly = floor?.rulerData?.cropPolygon
    const iw = floor?.rulerData?._imgW; const ih = floor?.rulerData?._imgH
    if (!poly || poly.length < 3 || !iw || !ih) return null
    return { minX: Math.min(...poly.map(p => p.x)), maxX: Math.max(...poly.map(p => p.x)), minY: Math.min(...poly.map(p => p.y)), maxY: Math.max(...poly.map(p => p.y)), imgW: iw, imgH: ih }
  } catch { return null }
}

function pe_indoorPosToImgPct(indoorPos, bbox) {
  if (!bbox) return { left: indoorPos[0], top: indoorPos[1] }
  const left = (bbox.minX + (bbox.maxX - bbox.minX) * (indoorPos[0] / 100)) / bbox.imgW * 100
  const top = (bbox.minY + (bbox.maxY - bbox.minY) * (indoorPos[1] / 100)) / bbox.imgH * 100
  return { left, top }
}

// ===================================================
// BOUNDARY POLYGONS
// ===================================================
function pe_createBoundaryPolygons() {
  pe_boundaryPolygons.forEach(p => { try { p.setMap(null) } catch {} })
  pe_boundaryPolygons = []

  pe_buildings.forEach(b => {
    if (b.hasFloorPlans) return
    let path
    if (b.boundaryPolygon && b.boundaryPolygon.length >= 3) {
      path = b.boundaryPolygon.map(p => new AMap.LngLat(p[0], p[1]))
    } else if (b.sw && b.ne) {
      const corners = [[b.sw[0], b.sw[1]], [b.ne[0], b.sw[1]], [b.ne[0], b.ne[1]], [b.sw[0], b.ne[1]]]
      const rotDeg = b.rotate || 0
      if (rotDeg) {
        const rotRad = rotDeg * Math.PI / 180; const cosR = Math.cos(rotRad); const sinR = Math.sin(rotRad)
        const cLng = (b.sw[0] + b.ne[0]) / 2; const cLat = (b.sw[1] + b.ne[1]) / 2
        const cosLat = Math.cos(cLat * Math.PI / 180)
        path = corners.map(([lng, lat]) => { const dx = (lng - cLng) * cosLat; const dy = lat - cLat; return new AMap.LngLat(cLng + (dx * cosR - dy * sinR) / cosLat, cLat + dx * sinR + dy * cosR) })
      } else {
        path = corners.map(([lng, lat]) => new AMap.LngLat(lng, lat))
      }
    }
    if (!path) return
    const poly = new AMap.Polygon({ path, fillColor: '#508CFF', fillOpacity: 0.08, strokeColor: '#508CFF', strokeWeight: 2, strokeOpacity: 0.5, strokeStyle: 'solid', map: patrolMap, zIndex: 30 })
    new AMap.Text({ text: b.name, position: new AMap.LngLat(b.center[0], b.center[1]), style: { 'font-size': '12px', 'font-weight': '500', color: '#508CFF', background: 'rgba(255,255,255,0.85)', padding: '2px 8px', 'border-radius': '4px', border: 'none' }, map: patrolMap, zIndex: 31 })
    poly.on('click', (e) => { onMapClickCreate(e) })
    pe_boundaryPolygons.push(poly)
  })

  pe_buildings.forEach(b => {
    if (!b.hasFloorPlans || !b.sw || !b.ne) return
    const path = [new AMap.LngLat(b.sw[0], b.sw[1]), new AMap.LngLat(b.ne[0], b.sw[1]), new AMap.LngLat(b.ne[0], b.ne[1]), new AMap.LngLat(b.sw[0], b.ne[1])]
    const poly = new AMap.Polygon({ path, fillColor: 'transparent', fillOpacity: 0, strokeColor: 'transparent', strokeWeight: 0, map: patrolMap, zIndex: 30, cursor: 'pointer' })
    new AMap.Text({ text: b.name, position: new AMap.LngLat(b.center[0], b.center[1]), style: { 'font-size': '12px', 'font-weight': '500', color: '#508CFF', background: 'rgba(255,255,255,0.85)', padding: '2px 8px', 'border-radius': '4px', border: 'none' }, map: patrolMap, zIndex: 31 })
    poly.on('click', (e) => {
      if (peIndoorMode.value || patrolMap.getZoom() >= PE_HOVER_MIN_ZOOM) { onMapClickCreate(e); return }
      const mid = [(b.sw[0] + b.ne[0]) / 2, (b.sw[1] + b.ne[1]) / 2]
      patrolMap.setZoomAndCenter(20, mid, true, 600)
    })
    pe_boundaryPolygons.push(poly)
  })
}

function pe_createDeviceMarkers() {
  pe_deviceMarkers.forEach(m => { try { m.setMap(null) } catch {} })
  pe_deviceMarkers = []
  Object.entries(pe_devices).forEach(([, d]) => {
    if (d.building) return
    const cls = d.status === 'alert' ? 'alert' : d.status === 'online' ? 'online' : ''
    const svgPath = pe_deviceSvgPaths[d.icon] || pe_deviceSvgPaths['radio']
    const marker = new AMap.Marker({ position: new AMap.LngLat(d.pos[0], d.pos[1]), content: `<div class="patrol-device-marker ${cls}"><div class="dm-icon"><svg viewBox="0 0 24 24">${svgPath}</svg></div><span class="dm-label">${d.name}</span></div>`, offset: new AMap.Pixel(-12, -12), zIndex: 80 })
    pe_deviceMarkers.push(marker)
  })
}

// ===================================================
// FLOOR PLAN POSITIONING & INDOOR
// ===================================================
function pe_positionFloorPlan(building) {
  if (!building || !patrolMap) return
  const pad = 0
  const swPx = patrolMap.lngLatToContainer(new AMap.LngLat(building.sw[0] - pad, building.sw[1] - pad * 0.7))
  const nePx = patrolMap.lngLatToContainer(new AMap.LngLat(building.ne[0] + pad, building.ne[1] + pad * 0.7))
  const left = Math.min(swPx.x, nePx.x) + 'px'; const top = Math.min(swPx.y, nePx.y) + 'px'
  const w = Math.abs(nePx.x - swPx.x) + 'px'; const h = Math.abs(nePx.y - swPx.y) + 'px'
  const tf = building.rotate ? `rotate(${building.rotate}deg)` : ''
  const els = [peFpDiv.value, peBdDiv.value, peMkDiv.value]
  els.forEach(el => { if (!el) return; el.style.left = left; el.style.top = top; el.style.width = w; el.style.height = h; el.style.transform = tf; el.style.transformOrigin = 'center center' })
}

function pe_renderIndoorMarkers(building, floorFilter) {
  if (!peMkDiv.value) return
  peMkDiv.value.querySelectorAll('.patrol-indoor-marker').forEach(el => el.remove())
  const bboxCache = {}
  function getBBox(fn) { if (!(fn in bboxCache)) bboxCache[fn] = building.fromConfig ? pe_getPolyBBox(building.id, fn) : null; return bboxCache[fn] }
  Object.entries(pe_devices).filter(([, item]) => item.building === building.id && (!floorFilter || item.floor === floorFilter)).forEach(([, d]) => {
    if (!d.indoorPos) return
    const pos = pe_indoorPosToImgPct(d.indoorPos, getBBox(d.floor))
    const statusCls = d.status === 'alert' ? ' alert' : d.status === 'online' ? ' online' : ''
    const svgIcon = pe_deviceSvgPaths[d.icon] || ''
    const el = document.createElement('div'); el.className = 'patrol-indoor-marker'
    el.style.left = pos.left + '%'; el.style.top = pos.top + '%'
    el.innerHTML = `<div class="device-poi${statusCls}"><div class="dp-icon"><svg viewBox="0 0 24 24">${svgIcon}</svg></div><span class="dp-name">${d.name}</span></div>`
    peMkDiv.value.appendChild(el)
  })
}

async function pe_enterIndoor(building) {
  if (peIndoorMode.value && pe_activeBuilding === building) return
  if (!building.hasFloorPlans) return
  peIndoorMode.value = true; pe_activeBuilding = building
  pe_deviceMarkers.forEach(m => m.setMap(null))
  if (peMkDiv.value) peMkDiv.value.classList.toggle('show-indoor-devices', patrolMap.getZoom() >= PE_INDOOR_DEVICE_MIN_ZOOM)
  if (peFogDiv.value) peFogDiv.value.classList.add('visible')
  const floor = building.floors[building.currentFloor]

  if (building.fromConfig) {
    const cfgArea = pe_cachedAreas.find(a => 'cfg_' + a.id === building.id)
    const cfgFloor = cfgArea?.floors?.find(f => f.name === building.currentFloor)
    if (cfgFloor?.hasFloorPlan && peFpDiv.value) {
      peFpDiv.value.style.backgroundImage = `url("/api/floors/${cfgFloor.id}/image")`
      const poly = cfgFloor.rulerData?.cropPolygon; const iw = cfgFloor.rulerData?._imgW; const ih = cfgFloor.rulerData?._imgH
      if (poly && poly.length >= 3 && iw && ih) {
        const clipPts = poly.map(p => `${(p.x / iw * 100).toFixed(2)}% ${(p.y / ih * 100).toFixed(2)}%`).join(', ')
        peFpDiv.value.style.clipPath = `polygon(${clipPts})`; peFpDiv.value.classList.add('has-polygon'); peBdDiv.value?.classList.add('has-polygon')
        const pts = poly.map(p => `${p.x},${p.y}`).join(' ')
        if (peBdDiv.value) peBdDiv.value.innerHTML = `<svg viewBox="0 0 ${iw} ${ih}" preserveAspectRatio="none"><polygon points="${pts}" fill="none" stroke="rgba(80,140,255,0.6)" stroke-width="${Math.max(iw, ih) * 0.006}" stroke-linejoin="round"/></svg>`
      }
    }
  }

  pe_positionFloorPlan(building)
  peFpDiv.value?.classList.add('visible'); peBdDiv.value?.classList.add('visible'); peMkDiv.value?.classList.add('visible')
  pe_renderIndoorMarkers(building, building.currentFloor)
  indoorBuildingName.value = building.name; indoorFloorLabel.value = floor ? floor.label : ''
  pe_updateFloorSelector(building)
  renderCpOverlayMarkers()
}

function pe_exitIndoor() {
  if (!peIndoorMode.value) return
  peIndoorMode.value = false; pe_activeBuilding = null
  pe_devicesVisible = patrolMap.getZoom() >= PE_DEVICE_MIN_ZOOM
  if (pe_devicesVisible) pe_deviceMarkers.forEach(m => m.setMap(patrolMap))
  peMkDiv.value?.classList.remove('show-indoor-devices')
  peFogDiv.value?.classList.remove('visible'); peFpDiv.value?.classList.remove('visible', 'has-polygon')
  if (peFpDiv.value) peFpDiv.value.style.clipPath = ''
  indoorIndicatorVisible.value = false; floorSelectorVisible.value = false
  if (_hoverHideTimer) { clearTimeout(_hoverHideTimer); _hoverHideTimer = null }
  _hoveringFloorPlan = false; _hoverBuilding = null
  if (pe_outdoorBldg?.hasFloorPlans) pe_setupOutdoorBoundary(pe_outdoorBldg)
  else { peBdDiv.value?.classList.remove('visible', 'has-polygon'); if (peBdDiv.value) peBdDiv.value.innerHTML = '' }
  renderCpOverlayMarkers()
}

function pe_setupOutdoorBoundary(building) {
  if (!building?.hasFloorPlans || !peBdDiv.value) return
  const areaId = building.id.replace('cfg_', '')
  const area = pe_cachedAreas.find(a => String(a.id) === areaId)
  const cfgFloor = area?.floors?.find(f => f.hasFloorPlan)
  if (!cfgFloor) return
  const poly = cfgFloor.rulerData?.cropPolygon; const iw = cfgFloor.rulerData?._imgW; const ih = cfgFloor.rulerData?._imgH
  if (poly && poly.length >= 3 && iw && ih) {
    const pts = poly.map(p => `${p.x},${p.y}`).join(' ')
    peBdDiv.value.innerHTML = `<svg viewBox="0 0 ${iw} ${ih}" preserveAspectRatio="none"><polygon points="${pts}" fill="rgba(80,140,255,0.06)" stroke="rgba(80,140,255,0.55)" stroke-width="${Math.max(iw, ih) * 0.008}" stroke-linejoin="round"/></svg>`
    peBdDiv.value.classList.add('has-polygon')
  }
  peBdDiv.value.classList.add('visible')
}

function pe_syncOverlays() {
  if (!patrolMap) return
  if (peIndoorMode.value) pe_positionFloorPlan(pe_activeBuilding)
  else if (pe_outdoorBldg && peBdDiv.value) {
    const swPx = patrolMap.lngLatToContainer(new AMap.LngLat(pe_outdoorBldg.sw[0], pe_outdoorBldg.sw[1]))
    const nePx = patrolMap.lngLatToContainer(new AMap.LngLat(pe_outdoorBldg.ne[0], pe_outdoorBldg.ne[1]))
    const left = Math.min(swPx.x, nePx.x) + 'px'; const top = Math.min(swPx.y, nePx.y) + 'px'
    const w = Math.abs(nePx.x - swPx.x) + 'px'; const h = Math.abs(nePx.y - swPx.y) + 'px'
    const tf = pe_outdoorBldg.rotate ? `rotate(${pe_outdoorBldg.rotate}deg)` : ''
    ;[peMkDiv.value, peBdDiv.value].forEach(el => { if (!el) return; el.style.left = left; el.style.top = top; el.style.width = w; el.style.height = h; el.style.transform = tf; el.style.transformOrigin = 'center center' })
  }
  syncCpOverlay()
}

function pe_checkIndoorState() {
  if (!patrolMap) return
  const zoom = patrolMap.getZoom()
  const building = pe_getBuildingAtCenter()
  const threshold = building?.fromConfig ? 20 : PE_INDOOR_ZOOM
  if (building && zoom >= threshold && building.hasFloorPlans) pe_enterIndoor(building)
  else if (peIndoorMode.value) {
    const exitThreshold = (pe_activeBuilding?.fromConfig ? 20 : PE_INDOOR_ZOOM) - 0.5
    if (!building || zoom < exitThreshold) pe_exitIndoor()
  }
}

function pe_updateFloorSelector(building) {
  let entries
  if (building.fromConfig) {
    const areaId = building.id.replace('cfg_', '')
    const cfgArea = pe_cachedAreas.find(a => String(a.id) === areaId)
    entries = cfgArea?.floors ? [...cfgArea.floors].reverse().map(f => ({ key: f.name, label: f.name })) : Object.entries(building.floors).map(([k, v]) => ({ key: k, label: v.label }))
  } else {
    entries = Object.entries(building.floors).sort((a, b) => (parseFloat(b[0]) || 0) - (parseFloat(a[0]) || 0)).map(([k, v]) => ({ key: k, label: v.label }))
  }
  floorEntries.value = entries
  activeFloorKey.value = building.currentFloor
  activeFloorLabel.value = building.floors[building.currentFloor]?.label || '-'
}

function switchFloor(key, label) {
  if (!pe_activeBuilding && !_hoverBuilding) return
  const bldg = pe_activeBuilding || _hoverBuilding
  bldg.currentFloor = key
  activeFloorKey.value = key; activeFloorLabel.value = label; floorListOpen.value = false
  if (peIndoorMode.value && pe_activeBuilding === bldg) { peIndoorMode.value = false; pe_enterIndoor(bldg) }
  renderCpOverlayMarkers()
}

// ===================================================
// FLOOR PLAN HOVER
// ===================================================
function pe_getFloorPolygonScreen(building) {
  if (!building || !patrolMap) return null
  const areaId = building.id.replace('cfg_', '')
  const area = pe_cachedAreas.find(a => String(a.id) === areaId)
  const cfgFloor = area?.floors?.find(f => f.name === building.currentFloor && f.hasFloorPlan) || area?.floors?.find(f => f.hasFloorPlan)
  const poly = cfgFloor?.rulerData?.cropPolygon; const iw = cfgFloor?.rulerData?._imgW; const ih = cfgFloor?.rulerData?._imgH
  if (!poly || poly.length < 3 || !iw || !ih) return null
  const swPx = patrolMap.lngLatToContainer(new AMap.LngLat(building.sw[0], building.sw[1]))
  const nePx = patrolMap.lngLatToContainer(new AMap.LngLat(building.ne[0], building.ne[1]))
  const fpLeft = Math.min(swPx.x, nePx.x); const fpTop = Math.min(swPx.y, nePx.y)
  const fpW = Math.abs(nePx.x - swPx.x); const fpH = Math.abs(nePx.y - swPx.y)
  return poly.map(p => ({ x: fpLeft + (p.x / iw) * fpW, y: fpTop + (p.y / ih) * fpH }))
}

function pe_pointInScreenPolygon(x, y, polygon) {
  let inside = false
  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
    const xi = polygon[i].x, yi = polygon[i].y, xj = polygon[j].x, yj = polygon[j].y
    if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) inside = !inside
  }
  return inside
}

function peHandleFloorPlanHover(e) {
  if (!patrolMap || pe_buildings.length === 0) return
  const zoom = patrolMap.getZoom()
  const mapEl = patrolMapRef.value; if (!mapEl) return
  const rect = mapEl.getBoundingClientRect()
  const px = e.clientX - rect.left; const py = e.clientY - rect.top

  let hoverBldg = null
  if (zoom >= PE_HOVER_MIN_ZOOM) {
    for (const b of pe_buildings) {
      if (!b.hasFloorPlans || !b.sw || !b.ne) continue
      const swPx = patrolMap.lngLatToContainer(new AMap.LngLat(b.sw[0], b.sw[1]))
      const nePx = patrolMap.lngLatToContainer(new AMap.LngLat(b.ne[0], b.ne[1]))
      if (px < Math.min(swPx.x, nePx.x) || px > Math.max(swPx.x, nePx.x) || py < Math.min(swPx.y, nePx.y) || py > Math.max(swPx.y, nePx.y)) continue
      const screenPoly = pe_getFloorPolygonScreen(b)
      if (screenPoly) { if (pe_pointInScreenPolygon(px, py, screenPoly)) { hoverBldg = b; break } }
      else { hoverBldg = b; break }
    }
  }

  if (hoverBldg && !_hoveringFloorPlan) {
    if (_hoverHideTimer) { clearTimeout(_hoverHideTimer); _hoverHideTimer = null }
    _hoveringFloorPlan = true; _hoverBuilding = hoverBldg
    indoorBuildingName.value = hoverBldg.name
    indoorFloorLabel.value = hoverBldg.floors[hoverBldg.currentFloor]?.label || ''
    pe_updateFloorSelector(hoverBldg)
    indoorIndicatorVisible.value = true; floorSelectorVisible.value = true
  } else if (!hoverBldg && _hoveringFloorPlan) {
    const overUI = e.target.closest('.patrol-floor-selector') || e.target.closest('.patrol-indoor-indicator')
    if (overUI) { if (_hoverHideTimer) { clearTimeout(_hoverHideTimer); _hoverHideTimer = null }; return }
    if (!_hoverHideTimer) {
      _hoverHideTimer = setTimeout(() => {
        _hoverHideTimer = null; _hoveringFloorPlan = false; _hoverBuilding = null
        indoorIndicatorVisible.value = false; floorSelectorVisible.value = false
      }, 600)
    }
    return
  }
  if (hoverBldg && _hoverHideTimer) { clearTimeout(_hoverHideTimer); _hoverHideTimer = null }
}

function peHandleMouseLeave() {
  if (_hoverHideTimer) { clearTimeout(_hoverHideTimer); _hoverHideTimer = null }
  if (_hoveringFloorPlan) {
    _hoveringFloorPlan = false; _hoverBuilding = null
    indoorIndicatorVisible.value = false; floorSelectorVisible.value = false
  }
}

// ===================================================
// MAP CLICK CREATE CHECKPOINT
// ===================================================
function setCpCreateMode(mode) { cpCreateMode.value = mode }

function onMapClickCreate(e) {
  if (!editorVisible.value || _pendingCpCreate) return

  if (!_hoveringFloorPlan) {
    cpOutdoorCounter++
    _pendingCpCreate = { type: 'outdoor', pos: [e.lnglat.getLng(), e.lnglat.getLat()] }
    showCpNameBubble(e.pixel.x, e.pixel.y, '室外点位' + cpOutdoorCounter)
  } else if (_hoverBuilding) {
    const bldg = _hoverBuilding
    const swPx = patrolMap.lngLatToContainer(new AMap.LngLat(bldg.sw[0], bldg.sw[1]))
    const nePx = patrolMap.lngLatToContainer(new AMap.LngLat(bldg.ne[0], bldg.ne[1]))
    const fpLeft = Math.min(swPx.x, nePx.x); const fpTop = Math.min(swPx.y, nePx.y)
    const fpW = Math.abs(nePx.x - swPx.x); const fpH = Math.abs(nePx.y - swPx.y)
    const pctX = ((e.pixel.x - fpLeft) / fpW) * 100; const pctY = ((e.pixel.y - fpTop) / fpH) * 100
    const bbox = pe_getPolyBBox(bldg.id, bldg.currentFloor)
    let indoorX, indoorY
    if (bbox) { indoorX = ((pctX / 100 * bbox.imgW) - bbox.minX) / (bbox.maxX - bbox.minX) * 100; indoorY = ((pctY / 100 * bbox.imgH) - bbox.minY) / (bbox.maxY - bbox.minY) * 100 }
    else { indoorX = pctX; indoorY = pctY }
    const geoLng = bldg.sw[0] + (bldg.ne[0] - bldg.sw[0]) * (pctX / 100)
    const geoLat = bldg.ne[1] - (bldg.ne[1] - bldg.sw[1]) * (pctY / 100)
    const areaId = bldg.id.replace('cfg_', '')
    const cfgArea = pe_cachedAreas.find(a => String(a.id) === areaId)
    const cfgFloor = cfgArea?.floors?.find(f => f.name === bldg.currentFloor)
    cpIndoorCounter++
    _pendingCpCreate = { type: 'indoor', pos: [geoLng, geoLat], area_id: cfgArea?.id, floor_id: cfgFloor?.id, indoorPos: [indoorX, indoorY] }
    showCpNameBubble(e.pixel.x, e.pixel.y, '室内点位' + cpIndoorCounter)
  }
}

function showCpNameBubble(x, y, defaultName) {
  const erEl = editorRightRef.value; if (!erEl) return
  let left = x + 16; let top = y - 20
  if (left + 230 > erEl.clientWidth) left = x - 236
  if (top + 110 > erEl.clientHeight) top = erEl.clientHeight - 120
  if (top < 10) top = 10
  nameBubbleStyle.value = { left: left + 'px', top: top + 'px' }
  nameBubbleValue.value = defaultName
  nameBubbleVisible.value = true
  nextTick(() => { nameBubbleInput.value?.focus(); nameBubbleInput.value?.select() })
}

function cancelCpCreate() { _pendingCpCreate = null; nameBubbleVisible.value = false }

async function confirmCpCreate() {
  if (!_pendingCpCreate) return
  const name = nameBubbleValue.value.trim()
  if (!name) return
  const data = _pendingCpCreate
  nameBubbleVisible.value = false; _pendingCpCreate = null

  const payload = { name, type: data.type, pos: data.pos }
  if (data.area_id) payload.area_id = data.area_id
  if (data.floor_id) payload.floor_id = data.floor_id
  if (data.indoorPos) payload.indoorPos = data.indoorPos
  if (projectStore.currentProjectId) payload.project_id = projectStore.currentProjectId

  let newCp = null
  try {
    newCp = await api.post('/api/patrol/checkpoints', payload)
  } catch {
    const newId = Math.max(0, ...allCheckpoints.value.map(c => c.id)) + 1
    newCp = { id: newId, name, type: data.type, pos: data.pos }
    if (data.floor_id) newCp.floor_id = data.floor_id
    if (data.indoorPos) newCp.indoorPos = data.indoorPos
    allCheckpoints.value.push(newCp)
  }
  if (newCp) {
    editorCheckpoints.value.push({ id: newCp.id, name: newCp.name, type: newCp.type, pos: newCp.pos, floor_id: newCp.floor_id || null })
    updateMap(true)
  }
}

// ===================================================
// MAP INIT & UPDATE
// ===================================================
async function pe_loadMapData() {
  if (pe_mapDataLoaded) return
  if (pe_mapDataPromise) return pe_mapDataPromise
  pe_mapDataPromise = (async () => {
    try {
      const qs = projectStore.currentProjectId ? '?project_id=' + projectStore.currentProjectId : ''
      const data = await api.get('/api/map-data' + qs)
      pe_cachedAreas = data.areas || []; pe_buildings = pe_convertAreasToBuildings(pe_cachedAreas)
      pe_devices = pe_convertDevices(data.devices || [], pe_cachedAreas); pe_mapDataLoaded = true
    } catch { /* silently fail */ }
  })()
  return pe_mapDataPromise
}

function pe_setupMapLayers() {
  if (!patrolMap || !pe_mapDataLoaded) return
  pe_createBoundaryPolygons(); pe_createDeviceMarkers()
  pe_devicesVisible = patrolMap.getZoom() >= PE_DEVICE_MIN_ZOOM
  if (pe_devicesVisible) pe_deviceMarkers.forEach(m => m.setMap(patrolMap))
  pe_outdoorBldg = pe_buildings.find(b => b.fromConfig)
  if (pe_outdoorBldg) {
    setTimeout(() => {
      if (pe_outdoorBldg?.hasFloorPlans) pe_setupOutdoorBoundary(pe_outdoorBldg)
      pe_syncOverlays()
      pe_renderIndoorMarkers(pe_outdoorBldg, null)
    }, 500)
  }
}

function initMap() {
  if (patrolMap) { try { patrolMap.destroy() } catch {} }
  mapMarkers = []; mapPolyline = null
  peIndoorMode.value = false; pe_activeBuilding = null; pe_boundaryPolygons = []; pe_deviceMarkers = []; pe_devicesVisible = false; pe_outdoorBldg = null

  patrolMap = new AMap.Map(patrolMapRef.value, { center: [121.3775, 31.2785], zoom: 16, viewMode: '2D', resizeEnable: true, zooms: [3, 26] })
  patrolMap.on('click', onMapClickCreate)
  patrolMap.on('complete', async () => {
    await pe_loadMapData(); updateMap(); pe_setupMapLayers()
    patrolMap.on('mapmove', pe_syncOverlays); patrolMap.on('zoomchange', pe_syncOverlays); patrolMap.on('rotatechange', pe_syncOverlays)
    patrolMap.on('zoomchange', () => {
      if (!patrolMap) return; const zoom = patrolMap.getZoom()
      if (!peIndoorMode.value) {
        if (zoom >= PE_DEVICE_MIN_ZOOM && !pe_devicesVisible) { pe_devicesVisible = true; pe_deviceMarkers.forEach(m => m.setMap(patrolMap)) }
        else if (zoom < PE_DEVICE_MIN_ZOOM && pe_devicesVisible) { pe_devicesVisible = false; pe_deviceMarkers.forEach(m => m.setMap(null)) }
      }
      if (peIndoorMode.value && peMkDiv.value) peMkDiv.value.classList.toggle('show-indoor-devices', zoom >= PE_INDOOR_DEVICE_MIN_ZOOM)
      if (_hoveringFloorPlan && zoom < PE_HOVER_MIN_ZOOM) { _hoveringFloorPlan = false; _hoverBuilding = null; indoorIndicatorVisible.value = false; floorSelectorVisible.value = false }
    })
    patrolMap.on('zoomend', pe_checkIndoorState); patrolMap.on('moveend', pe_checkIndoorState)
    patrolMap.setDefaultCursor('crosshair')
  })
}

function updateMap(skipFit) {
  if (!patrolMap) return
  mapMarkers.forEach(m => m.setMap(null)); mapMarkers = []
  if (mapPolyline) { mapPolyline.setMap(null); mapPolyline = null }
  renderCpOverlayMarkers()
  const cps = editorCheckpoints.value.filter(c => c.pos && c.pos.length === 2)
  if (cps.length === 0) return
  const positions = cps.map(cp => {
    const lnglat = new AMap.LngLat(cp.pos[0], cp.pos[1])
    const marker = new AMap.Marker({ position: lnglat, map: patrolMap, content: '<div style="width:1px;height:1px;"></div>', zIndex: 1 })
    mapMarkers.push(marker); return lnglat
  })
  if (!skipFit) {
    if (positions.length === 1) { patrolMap.setCenter(positions[0]); patrolMap.setZoom(17) }
    else patrolMap.setFitView(mapMarkers, false, [40, 40, 60, 40])
  }
}

// ===================================================
// CHECKPOINT OVERLAY (SVG LINES + MARKERS)
// ===================================================
function renderCpOverlayMarkers() {
  const container = cpOverlayRef.value; if (!container) return
  container.innerHTML = ''
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
  svg.id = 'cpOverlaySvg'; svg.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;overflow:visible;'
  svg.addEventListener('click', (e) => { const hit = e.target.closest('.cp-line-hit'); if (hit) { e.stopPropagation(); onLineSegmentClick(e, parseInt(hit.dataset.seg)) } })
  svg.addEventListener('mousedown', (e) => { const wp = e.target.closest('.cp-wp-handle'); if (wp) { e.preventDefault(); e.stopPropagation(); onWpDragStart(e, parseInt(wp.dataset.cp), parseInt(wp.dataset.wp)) } })
  svg.addEventListener('dblclick', (e) => { const wp = e.target.closest('.cp-wp-handle'); if (wp) { e.stopPropagation(); onWpRemove(parseInt(wp.dataset.cp), parseInt(wp.dataset.wp)) } })
  container.appendChild(svg)

  const visibleFloorIds = new Set()
  pe_buildings.forEach(b => {
    if (!b.currentFloor || !b.fromConfig) return
    const areaId = b.id.replace('cfg_', ''); const cfgArea = pe_cachedAreas.find(a => String(a.id) === areaId)
    const cfgFloor = cfgArea?.floors?.find(f => f.name === b.currentFloor); if (cfgFloor) visibleFloorIds.add(cfgFloor.id)
  })

  const cps = editorCheckpoints.value.filter(c => c.pos && c.pos.length === 2)
  if (!patrolMap || cps.length === 0) return

  cps.forEach((cp, idx) => {
    if (cp.type === 'indoor' && cp.floor_id && visibleFloorIds.size > 0 && !visibleFloorIds.has(cp.floor_id)) return
    const isIndoor = cp.type === 'indoor'; const bgColor = isIndoor ? '#b88630' : '#3d8c5c'
    const el = document.createElement('div')
    el.className = 'cp-overlay-marker'; el.style.cssText = 'position:absolute;transform:translate(-50%,-16px);display:flex;flex-direction:column;align-items:center;cursor:grab;'
    el.setAttribute('data-lng', cp.pos[0]); el.setAttribute('data-lat', cp.pos[1]); el.setAttribute('data-idx', idx)
    el.innerHTML = `<div style="width:32px;height:32px;border-radius:50%;background:${bgColor};color:#fff;display:flex;align-items:center;justify-content:center;font-size:13px;font-weight:700;box-shadow:0 2px 8px rgba(0,0,0,0.25);border:2px solid #fff;">${idx + 1}</div><div style="margin-top:4px;background:rgba(255,255,255,0.95);padding:2px 8px;border-radius:6px;font-size:11px;font-weight:600;white-space:nowrap;color:#191919;box-shadow:0 1px 3px rgba(0,0,0,0.12);max-width:100px;overflow:hidden;text-overflow:ellipsis;">${cp.name}</div>`
    el.addEventListener('mousedown', (me) => { me.preventDefault(); me.stopPropagation(); onCpDragStart(me, idx) })
    container.appendChild(el)
  })
  syncCpOverlay()
}

function syncCpOverlay() {
  if (!patrolMap) return
  const markers = cpOverlayRef.value?.querySelectorAll('.cp-overlay-marker') || []
  markers.forEach(el => {
    const lng = parseFloat(el.getAttribute('data-lng')); const lat = parseFloat(el.getAttribute('data-lat'))
    const px = patrolMap.lngLatToContainer(new AMap.LngLat(lng, lat))
    el.style.left = px.x + 'px'; el.style.top = px.y + 'px'
  })

  const svg = cpOverlayRef.value?.querySelector('#cpOverlaySvg'); if (!svg) return
  while (svg.firstChild) svg.removeChild(svg.firstChild)

  const visibleFloorIds = new Set()
  pe_buildings.forEach(b => {
    if (!b.currentFloor || !b.fromConfig) return
    const areaId = b.id.replace('cfg_', ''); const cfgArea = pe_cachedAreas.find(a => String(a.id) === areaId)
    const cfgFloor = cfgArea?.floors?.find(f => f.name === b.currentFloor); if (cfgFloor) visibleFloorIds.add(cfgFloor.id)
  })
  const cpVisible = (c) => !(c.type === 'indoor' && c.floor_id && visibleFloorIds.size > 0 && !visibleFloorIds.has(c.floor_id))
  const cps = editorCheckpoints.value.filter(c => c.pos && c.pos.length === 2)
  if (cps.length < 2) return
  const geoToPx = (pos) => { const p = patrolMap.lngLatToContainer(new AMap.LngLat(pos[0], pos[1])); return { x: p.x, y: p.y } }
  const isDashed = editorMode.value === 'random'

  for (let i = 0; i < cps.length - 1; i++) {
    if (!cpVisible(cps[i]) || !cpVisible(cps[i + 1])) continue
    const pts = [geoToPx(cps[i].pos)]; const wps = cps[i + 1].waypoints || []
    wps.forEach(wp => pts.push(geoToPx(wp))); pts.push(geoToPx(cps[i + 1].pos))
    const d = pts.map((p, j) => `${j ? 'L' : 'M'}${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' ')
    const line = document.createElementNS('http://www.w3.org/2000/svg', 'path')
    line.setAttribute('d', d); line.setAttribute('stroke', '#3b82f6'); line.setAttribute('stroke-width', '3')
    line.setAttribute('stroke-opacity', '0.85'); line.setAttribute('fill', 'none')
    line.setAttribute('stroke-linecap', 'round'); line.setAttribute('stroke-linejoin', 'round')
    if (isDashed) line.setAttribute('stroke-dasharray', '8,6')
    svg.appendChild(line)
    const hit = document.createElementNS('http://www.w3.org/2000/svg', 'path')
    hit.setAttribute('d', d); hit.setAttribute('stroke', 'transparent'); hit.setAttribute('stroke-width', '16')
    hit.setAttribute('fill', 'none'); hit.setAttribute('class', 'cp-line-hit'); hit.dataset.seg = i
    hit.style.pointerEvents = 'stroke'; hit.style.cursor = 'copy'
    svg.appendChild(hit)
    wps.forEach((wp, wi) => {
      const p = geoToPx(wp); const g = document.createElementNS('http://www.w3.org/2000/svg', 'g')
      g.setAttribute('class', 'cp-wp-handle'); g.dataset.cp = i + 1; g.dataset.wp = wi; g.style.cursor = 'grab'
      const hitC = document.createElementNS('http://www.w3.org/2000/svg', 'circle')
      hitC.setAttribute('cx', p.x.toFixed(1)); hitC.setAttribute('cy', p.y.toFixed(1)); hitC.setAttribute('r', '14'); hitC.setAttribute('fill', 'transparent')
      g.appendChild(hitC)
      const visC = document.createElementNS('http://www.w3.org/2000/svg', 'circle')
      visC.setAttribute('cx', p.x.toFixed(1)); visC.setAttribute('cy', p.y.toFixed(1)); visC.setAttribute('r', '6')
      visC.setAttribute('fill', '#fff'); visC.setAttribute('stroke', '#3b82f6'); visC.setAttribute('stroke-width', '2')
      g.appendChild(visC); svg.appendChild(g)
    })
  }
}

// ===================================================
// WAYPOINT ADD / DRAG / REMOVE
// ===================================================
function _distToSeg(p, a, b) {
  const dx = b[0] - a[0]; const dy = b[1] - a[1]; const lenSq = dx * dx + dy * dy
  if (!lenSq) return Math.hypot(p[0] - a[0], p[1] - a[1])
  const t = Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / lenSq))
  return Math.hypot(p[0] - (a[0] + t * dx), p[1] - (a[1] + t * dy))
}

function onLineSegmentClick(e, segIdx) {
  const mapEl = patrolMapRef.value; if (!mapEl || !patrolMap) return
  const rect = mapEl.getBoundingClientRect()
  const ll = patrolMap.containerToLngLat(new AMap.Pixel(e.clientX - rect.left, e.clientY - rect.top))
  const newWp = [ll.getLng(), ll.getLat()]
  const cps = editorCheckpoints.value.filter(c => c.pos && c.pos.length === 2)
  if (segIdx + 1 >= cps.length) return
  const target = cps[segIdx + 1]; if (!target.waypoints) target.waypoints = []
  const allPts = [cps[segIdx].pos, ...target.waypoints, target.pos]
  let bestIdx = 0; let bestDist = Infinity
  for (let i = 0; i < allPts.length - 1; i++) { const d = _distToSeg(newWp, allPts[i], allPts[i + 1]); if (d < bestDist) { bestDist = d; bestIdx = i } }
  target.waypoints.splice(bestIdx, 0, newWp); syncCpOverlay()
}

function onCpDragStart(e, cpIdx) {
  const mapEl = patrolMapRef.value; if (!mapEl) return
  const el = e.currentTarget; el.classList.add('dragging')
  let moved = false
  const onMove = (me) => {
    moved = true; const rect = mapEl.getBoundingClientRect()
    const ll = patrolMap.containerToLngLat(new AMap.Pixel(me.clientX - rect.left, me.clientY - rect.top))
    const cp = editorCheckpoints.value[cpIdx]
    if (cp) { cp.pos = [ll.getLng(), ll.getLat()]; el.setAttribute('data-lng', cp.pos[0]); el.setAttribute('data-lat', cp.pos[1]); el.style.left = (me.clientX - rect.left) + 'px'; el.style.top = (me.clientY - rect.top) + 'px'; syncCpOverlay() }
  }
  const onUp = () => { document.removeEventListener('mousemove', onMove); document.removeEventListener('mouseup', onUp); el.classList.remove('dragging'); if (moved) renderCpOverlayMarkers() }
  document.addEventListener('mousemove', onMove); document.addEventListener('mouseup', onUp)
}

function onWpDragStart(e, cpIdx, wpIdx) {
  const mapEl = patrolMapRef.value; if (!mapEl) return
  const onMove = (me) => {
    const rect = mapEl.getBoundingClientRect()
    const ll = patrolMap.containerToLngLat(new AMap.Pixel(me.clientX - rect.left, me.clientY - rect.top))
    const cps = editorCheckpoints.value.filter(c => c.pos && c.pos.length === 2)
    const cp = cps[cpIdx]; if (cp?.waypoints?.[wpIdx]) { cp.waypoints[wpIdx] = [ll.getLng(), ll.getLat()]; syncCpOverlay() }
  }
  const onUp = () => { document.removeEventListener('mousemove', onMove); document.removeEventListener('mouseup', onUp) }
  document.addEventListener('mousemove', onMove); document.addEventListener('mouseup', onUp)
}

function onWpRemove(cpIdx, wpIdx) {
  const cps = editorCheckpoints.value.filter(c => c.pos && c.pos.length === 2)
  const cp = cps[cpIdx]; if (cp?.waypoints) { cp.waypoints.splice(wpIdx, 1); syncCpOverlay() }
}

// ===================================================
// SAVE
// ===================================================
async function saveRoute() {
  const name = routeName.value.trim()
  if (!name) return
  if (editorCheckpoints.value.length === 0) return

  const payload = { name, mode: editorMode.value, checkpoints: editorCheckpoints.value.map(c => { const cp = { id: c.id }; if (c.waypoints?.length) cp.waypoints = c.waypoints; return cp }) }
  if (!editRouteId.value && projectStore.currentProjectId) payload.project_id = projectStore.currentProjectId

  try {
    if (editRouteId.value) await api.put(`/api/patrol/routes/${editRouteId.value}`, payload)
    else await api.post('/api/patrol/routes', payload)
  } catch {
    if (editRouteId.value) {
      const route = allRoutes.value.find(r => r.id === editRouteId.value)
      if (route) { route.name = name; route.mode = editorMode.value; route.checkpoint_count = editorCheckpoints.value.length }
    } else {
      const newId = Math.max(0, ...allRoutes.value.map(r => r.id)) + 1
      allRoutes.value.push({ id: newId, name, mode: editorMode.value, checkpoint_count: editorCheckpoints.value.length, created_at: new Date().toISOString() })
    }
  }
  closeEditor()
  await loadRoutes()
}

// ===================================================
// INIT
// ===================================================
onMounted(async () => {
  await Promise.all([loadRoutes(), loadCheckpoints()])
})

onBeforeUnmount(() => {
  if (patrolMap) { try { patrolMap.destroy() } catch {}; patrolMap = null }
  if (_hoverHideTimer) clearTimeout(_hoverHideTimer)
})
</script>

<style scoped>
.page-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 24px; }
.page-title { font-size: 28px; font-weight: 700; }
.btn-primary { height: 40px; padding: 0 24px; background: var(--black); color: var(--bg); border: none; border-radius: var(--radius-btn); font-size: 14px; font-weight: 550; font-family: var(--font-cn); cursor: pointer; transition: all var(--duration) var(--ease); display: inline-flex; align-items: center; gap: 8px; }
.btn-primary:hover { opacity: 0.85; }
.btn-secondary { height: 40px; padding: 0 24px; background: var(--white); color: var(--text-2); border: 1px solid var(--border); border-radius: var(--radius-btn); font-size: 14px; font-weight: 450; font-family: var(--font-cn); cursor: pointer; display: inline-flex; align-items: center; gap: 8px; }
.btn-secondary:hover { background: var(--surface-hover); color: var(--text); }

/* Filter */
.filter-bar { display: flex; align-items: center; gap: 12px; margin-bottom: 20px; padding: 16px 20px; background: var(--surface); border-radius: var(--radius-md); border: 1px solid var(--border-light); }
.filter-label { font-size: 13px; font-weight: 550; color: var(--text-2); white-space: nowrap; }
.filter-input { height: 36px; padding: 0 12px; border: 1px solid var(--border); border-radius: var(--radius-sm); font-size: 14px; font-family: var(--font-cn); color: var(--text); background: var(--bg); outline: none; min-width: 200px; }
.filter-input:focus { border-color: var(--text-3); }
.btn-filter { height: 36px; padding: 0 18px; background: var(--black); color: var(--bg); border: none; border-radius: var(--radius-sm); font-size: 13px; font-weight: 550; cursor: pointer; display: inline-flex; align-items: center; gap: 6px; font-family: var(--font-cn); }
.btn-filter:hover { opacity: 0.85; }
.btn-reset { height: 36px; padding: 0 18px; background: var(--white); color: var(--text-2); border: 1px solid var(--border); border-radius: var(--radius-sm); font-size: 13px; cursor: pointer; font-family: var(--font-cn); }
.btn-reset:hover { background: var(--surface-hover); }

/* Table */
.table-header { display: grid; grid-template-columns: 60px 1fr 160px 80px 160px 140px; padding: 12px 16px; font-size: 12px; font-weight: 600; color: var(--text-3); border-bottom: 1px solid var(--border); }
.table-row { display: grid; grid-template-columns: 60px 1fr 160px 80px 160px 140px; align-items: center; padding: 14px 16px; border-bottom: 1px solid var(--border-light); transition: background var(--duration) var(--ease); }
.table-row:hover { background: var(--surface-hover); }
.table-cell { font-size: 14px; color: var(--text); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.table-cell.num-col { font-family: var(--font-num); color: var(--text-3); }
.table-cell.name-col { font-weight: 500; }
.num { font-family: var(--font-num); }
.mode-badge { display: inline-flex; align-items: center; gap: 5px; padding: 3px 10px; border-radius: 12px; font-size: 12px; font-weight: 550; }
.mode-badge.seq { background: var(--accent-bg); color: var(--accent); }
.mode-badge.random { background: var(--success-bg); color: var(--success); }
.table-actions { display: flex; align-items: center; gap: 4px; justify-content: flex-end; }
.action-link { font-size: 13px; font-weight: 500; color: var(--accent); cursor: pointer; padding: 4px 10px; border-radius: 6px; background: none; border: none; font-family: var(--font-cn); }
.action-link:hover { background: var(--accent-bg); }
.action-link.danger { color: var(--danger); }
.action-link.danger:hover { background: var(--danger-bg); }
.empty-state { padding: 80px 20px; text-align: center; color: var(--text-3); }
.pagination { display: flex; align-items: center; justify-content: space-between; padding: 20px 16px 0; }
.pagination-info { font-size: 13px; color: var(--text-3); }

/* Route Editor */
.route-editor { position: fixed; inset: 0; top: var(--topnav-h, 60px); left: var(--sidebar-w, 232px); display: none; flex-direction: column; background: var(--bg); z-index: 200; }
.route-editor.active { display: flex; }
.editor-topbar { height: 56px; flex-shrink: 0; background: var(--nav-bg); backdrop-filter: blur(20px); display: flex; align-items: center; padding: 0 24px; border-bottom: 1px solid var(--border-light); gap: 16px; }
.editor-breadcrumb { display: flex; align-items: center; gap: 8px; font-size: 15px; color: var(--text-2); }
.bc-link { cursor: pointer; font-weight: 420; }
.bc-link:hover { color: var(--text); }
.bc-sep { color: var(--text-3); }
.bc-current { color: var(--text); font-weight: 600; }
.editor-topbar-actions { display: flex; gap: 10px; margin-left: auto; }
.editor-body { flex: 1; display: flex; overflow: hidden; }
.editor-left { width: 320px; flex-shrink: 0; background: var(--bg); border-right: 1px solid var(--border-light); display: flex; flex-direction: column; overflow: hidden; }
.editor-left-inner { flex: 1; overflow-y: auto; padding: 20px; }
.editor-section { margin-bottom: 20px; }
.editor-section-title { font-size: 13px; font-weight: 600; color: var(--text-2); margin-bottom: 10px; display: flex; align-items: center; justify-content: space-between; }
.editor-section-count { font-size: 12px; font-family: var(--font-num); color: var(--text-3); }
.editor-form-group { margin-bottom: 16px; }
.editor-label { display: block; font-size: 13px; font-weight: 550; color: var(--text-2); margin-bottom: 6px; }
.editor-input { width: 100%; height: 42px; padding: 0 14px; border: 1px solid var(--border); border-radius: var(--radius-sm); font-size: 14px; font-family: var(--font-cn); color: var(--text); background: var(--bg); outline: none; }
.editor-input:focus { border-color: var(--text-3); }

/* Radio */
.radio-group { display: flex; flex-direction: column; gap: 8px; }
.radio-item { display: flex; align-items: center; gap: 10px; padding: 10px 12px; border-radius: var(--radius-sm); border: 1.5px solid var(--border); cursor: pointer; background: var(--bg); transition: all var(--duration) var(--ease); }
.radio-item:hover { border-color: var(--text-3); }
.radio-item.checked { border-color: var(--accent); background: var(--accent-bg); }
.radio-dot { width: 16px; height: 16px; border-radius: 50%; border: 1.5px solid var(--border); flex-shrink: 0; display: flex; align-items: center; justify-content: center; }
.radio-item.checked .radio-dot { border-color: var(--accent); background: var(--accent); }
.radio-item.checked .radio-dot::after { content: ''; width: 6px; height: 6px; border-radius: 50%; background: white; }
.radio-text { font-size: 14px; color: var(--text); }
.radio-item.checked .radio-text { color: var(--accent); font-weight: 550; }

/* Checkpoint create tabs */
.cp-create-tabs { display: flex; gap: 0; margin-bottom: 8px; border: 1px solid var(--border); border-radius: var(--radius-sm); overflow: hidden; }
.cp-create-tab { flex: 1; padding: 7px 0; text-align: center; font-size: 12px; font-weight: 550; cursor: pointer; background: var(--bg); color: var(--text-3); border: none; font-family: var(--font-cn); }
.cp-create-tab + .cp-create-tab { border-left: 1px solid var(--border); }
.cp-create-tab.active { background: var(--accent); color: #fff; }
.cp-create-hint { font-size: 12px; color: var(--danger); font-weight: 500; padding: 6px 0 4px; }

/* Checkpoint list */
.cp-list { display: flex; flex-direction: column; gap: 6px; }
.cp-item { display: flex; align-items: center; gap: 8px; padding: 9px 10px; border-radius: var(--radius-sm); background: var(--surface); border: 1px solid var(--border-light); }
.cp-item:hover { background: var(--surface-hover); }
.cp-drag-handle { color: var(--text-3); cursor: grab; flex-shrink: 0; }
.cp-index { font-size: 12px; font-family: var(--font-num); font-weight: 600; color: var(--accent); background: var(--accent-bg); width: 22px; height: 22px; border-radius: 50%; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.cp-info { flex: 1; min-width: 0; }
.cp-name { font-size: 13px; font-weight: 550; color: var(--text); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.cp-type-badge { font-size: 11px; padding: 1px 7px; border-radius: 8px; font-weight: 550; flex-shrink: 0; }
.cp-type-badge.indoor { background: var(--warning-bg); color: var(--warning); }
.cp-type-badge.outdoor { background: var(--success-bg); color: var(--success); }
.cp-remove { width: 24px; height: 24px; border-radius: 6px; border: none; background: none; cursor: pointer; color: var(--text-3); display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.cp-remove:hover { background: var(--danger-bg); color: var(--danger); }
.cp-empty { text-align: center; padding: 24px 16px; color: var(--text-3); font-size: 13px; border: 1.5px dashed var(--border); border-radius: var(--radius-sm); }

/* Editor right / map */
.editor-right { flex: 1; position: relative; overflow: hidden; }
.patrol-map-fog { position: absolute; inset: 0; background: rgba(250,249,240,0.3); z-index: 200; opacity: 0; pointer-events: none; transition: opacity 0.5s ease; }
.patrol-map-fog.visible { opacity: 1; }
.patrol-floor-boundary { position: absolute; z-index: 215; pointer-events: none; overflow: visible; opacity: 0; transition: opacity 0.4s ease; }
.patrol-floor-boundary.visible { opacity: 1; }
.patrol-floor-boundary:not(.has-polygon) { border: 2.5px solid rgba(80,140,255,0.55); border-radius: 4px; }
.patrol-floor-plan { position: absolute; z-index: 210; pointer-events: none; background-size: contain; background-repeat: no-repeat; background-position: center; border-radius: 6px; opacity: 0; transition: opacity 0.4s ease; }
.patrol-floor-plan.visible { opacity: 1; }
.patrol-indoor-markers { position: absolute; z-index: 220; pointer-events: none; }
.cp-overlay { position: absolute; inset: 0; z-index: 230; pointer-events: none; overflow: hidden; }

/* Indoor indicator */
.patrol-indoor-indicator { position: absolute; top: 16px; left: 50%; transform: translateX(-50%); background: var(--white); border-radius: 20px; padding: 6px 18px; box-shadow: var(--shadow-panel); font-size: 13px; font-weight: 550; color: var(--accent); display: flex; align-items: center; gap: 8px; z-index: 500; opacity: 0; pointer-events: none; transition: opacity 0.4s ease, transform 0.4s ease; transform: translateX(-50%) translateY(-8px); }
.patrol-indoor-indicator.visible { opacity: 1; pointer-events: auto; transform: translateX(-50%) translateY(0); }
.building-name { color: var(--text); }
.floor-label { color: var(--accent); font-family: var(--font-num); }

/* Floor selector */
.patrol-floor-selector { position: absolute; bottom: 24px; right: 24px; z-index: 500; display: flex; flex-direction: column; align-items: center; gap: 8px; opacity: 0; pointer-events: none; transition: opacity 0.3s ease; }
.patrol-floor-selector.visible { opacity: 1; pointer-events: auto; }
.patrol-floor-btn { width: 44px; height: 44px; border-radius: 50%; background: var(--white); border: none; box-shadow: var(--shadow-panel); display: flex; align-items: center; justify-content: center; cursor: pointer; font-size: 13px; font-weight: 600; color: var(--text-2); }
.patrol-floor-btn.active { background: var(--black); color: var(--bg); }
.patrol-floor-list { display: flex; flex-direction: column; gap: 4px; background: var(--white); border-radius: var(--radius-md); padding: 6px; box-shadow: var(--shadow-panel); opacity: 0; transform: translateY(8px); pointer-events: none; transition: all 0.25s var(--ease); }
.patrol-floor-list.open { opacity: 1; transform: translateY(0); pointer-events: auto; }
.patrol-floor-list-btn { width: 38px; height: 34px; border: none; background: none; border-radius: var(--radius-sm); font-size: 13px; font-family: var(--font-num); font-weight: 500; color: var(--text-2); cursor: pointer; }
.patrol-floor-list-btn:hover { background: var(--surface-hover); color: var(--text); }
.patrol-floor-list-btn.active { background: var(--accent-bg); color: var(--accent); font-weight: 600; }

/* Map hint */
.map-hint { position: absolute; top: 16px; left: 50%; transform: translateX(-50%); background: var(--white); border-radius: 20px; box-shadow: var(--shadow-panel); padding: 6px 18px; font-size: 13px; font-weight: 550; display: flex; align-items: center; gap: 8px; color: var(--text-2); z-index: 300; pointer-events: none; white-space: nowrap; }
.hint-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--accent); animation: pulse-dot 2s ease-in-out infinite; }
@keyframes pulse-dot { 0%, 100% { opacity: 1; transform: scale(1); } 50% { opacity: 0.5; transform: scale(0.8); } }

/* Naming bubble */
.cp-name-bubble { position: absolute; z-index: 2500; background: var(--white); border-radius: var(--radius-md); box-shadow: var(--shadow-dropdown); padding: 12px 14px; width: 220px; display: none; }
.cp-name-bubble.active { display: block; }
.cp-name-bubble-title { font-size: 12px; font-weight: 600; color: var(--text-2); margin-bottom: 8px; }
.cp-name-bubble-input { width: 100%; height: 34px; padding: 0 10px; border: 1px solid var(--border); border-radius: var(--radius-sm); font-size: 13px; font-family: var(--font-cn); color: var(--text); background: var(--bg); outline: none; margin-bottom: 8px; }
.cp-name-bubble-actions { display: flex; gap: 6px; justify-content: flex-end; }
.cp-name-bubble-actions button { padding: 4px 14px; border-radius: var(--radius-sm); font-size: 12px; font-weight: 550; font-family: var(--font-cn); cursor: pointer; }
.cp-name-bubble-cancel { background: var(--surface); color: var(--text-2); border: 1px solid var(--border); }
.cp-name-bubble-cancel:hover { background: var(--surface-hover); }
.cp-name-bubble-confirm { background: var(--accent); color: #fff; border: none; }
.cp-name-bubble-confirm:hover { opacity: 0.85; }

/* Indoor device markers (deep for dynamically created elements) */
:deep(.patrol-indoor-marker) { position: absolute; transform: translate(-11px, -11px); z-index: 5; pointer-events: auto; cursor: pointer; display: none; }
:deep(.show-indoor-devices .patrol-indoor-marker) { display: block; }
:deep(.patrol-indoor-marker .device-poi) { display: flex; align-items: center; gap: 4px; white-space: nowrap; }
:deep(.patrol-indoor-marker .device-poi .dp-icon) { width: 22px; height: 22px; border-radius: 50%; background: #b0aaa0; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
:deep(.patrol-indoor-marker .device-poi .dp-icon svg) { width: 12px; height: 12px; stroke: #fff; fill: none; stroke-width: 2; }
:deep(.patrol-indoor-marker .device-poi .dp-name) { font-size: 11px; font-weight: 500; color: #7a7570; }
:deep(.patrol-indoor-marker .device-poi.online .dp-icon) { background: #3d8c5c; }
:deep(.patrol-indoor-marker .device-poi.online .dp-name) { color: #3d8c5c; }
:deep(.patrol-device-marker) { display: flex; align-items: center; gap: 4px; cursor: pointer; white-space: nowrap; }
:deep(.patrol-device-marker .dm-icon) { width: 24px; height: 24px; border-radius: 50%; background: #b0aaa0; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
:deep(.patrol-device-marker .dm-icon svg) { width: 13px; height: 13px; stroke: #fff; fill: none; stroke-width: 2; }
:deep(.patrol-device-marker .dm-label) { font-size: 12px; font-weight: 500; color: #7a7570; }
:deep(.patrol-device-marker.online .dm-icon) { background: #3d8c5c; }
:deep(.patrol-device-marker.online .dm-label) { color: #3d8c5c; }
</style>

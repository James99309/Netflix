<template>
  <div class="map-page">
    <div class="map-layout">

      <!-- AMap Container -->
      <div ref="mapContainer" class="map-container"></div>

      <!-- Location Search -->
      <div class="map-search">
        <div class="map-search-input-wrap">
          <input
            ref="mapSearchInputEl"
            v-model="mapSearchQuery"
            class="map-search-input"
            type="text"
            placeholder="搜索地点..."
            @input="onMapSearch"
            @focus="$event.target.select()"
            @keydown.enter.prevent="onSearchEnter"
          />
          <Search :size="16" class="map-search-icon" />
        </div>
        <div class="map-search-results" :class="{ open: searchResultsOpen }">
          <div v-if="searchResults.length === 0 && searchNoResult" style="padding:16px;text-align:center;color:var(--text-3);font-size:13px;">
            未找到结果
          </div>
          <div
            v-for="poi in searchResults"
            :key="poi.id"
            class="map-search-item"
            @click="goToSearchResult(poi)"
          >
            <div class="search-poi-icon">
              <MapPin :size="14" />
            </div>
            <div>
              <div class="search-poi-name">{{ poi.name }}</div>
              <div class="search-poi-addr">{{ poi.addr }}</div>
            </div>
          </div>
        </div>
      </div>

      <!-- Fog overlay (covers map when indoor) -->
      <div ref="mapFogEl" class="map-fog" :class="{ visible: indoorMode }"></div>

      <!-- Indoor boundary + Floor plan + markers (above fog, outside mapContainer) -->
      <div ref="floorBoundaryEl" class="floor-boundary" :class="{ visible: boundaryVisible, 'has-polygon': boundaryHasPolygon }"></div>
      <div ref="floorPlanOverlayEl" class="floor-plan-overlay" :class="{ visible: floorPlanVisible, 'has-polygon': floorPlanHasPolygon }"></div>
      <div ref="indoorMarkerLayerEl" class="indoor-marker-layer" :class="{ 'show-indoor-devices': showIndoorDevices }"></div>

      <!-- Left Panel -->
      <div class="map-panel" :class="{ collapsed: panelCollapsed }">
        <div class="panel-tabs">
          <button
            class="panel-tab"
            :class="{ active: currentTab === 'device' }"
            @click="switchTab('device')"
          >信息地图</button>
          <button
            class="panel-tab"
            :class="{ active: currentTab === 'person' }"
            @click="switchTab('person')"
          >人员地图</button>
        </div>

        <div class="panel-filter">
          <button class="filter-toggle-btn" :class="{ open: filterOpen }" @click="filterOpen = !filterOpen">
            <Filter :size="14" class="icon" />筛选
            <ChevronUp :size="14" class="chevron" />
          </button>
          <div class="filter-fields" :class="{ open: filterOpen }">
            <div class="filter-input-wrap">
              <input v-model="filterKeyword" class="filter-input" type="text" placeholder="搜索关键词" />
              <Search :size="16" class="search-icon" />
            </div>
            <div class="filter-row">
              <NfSelect
                v-model="filterSelect1"
                :options="filterSelect1Options"
                :placeholder="currentTab === 'person' ? '人员分组' : '设备类型'"
                compact
              />
              <NfSelect
                v-model="filterSelect2"
                :options="filterSelect2Options"
                :placeholder="currentTab === 'person' ? '人员' : '区域'"
                compact
              />
            </div>
            <NfSelect
              v-model="filterSelect3"
              :options="filterSelect3Options"
              :placeholder="currentTab === 'person' ? '人员状态' : '设备状态'"
              compact
            />
            <div class="filter-actions">
              <button class="filter-btn filter-btn-primary" @click="applyFilter">筛选</button>
              <button class="filter-btn filter-btn-secondary" @click="resetFilter">重置</button>
            </div>
          </div>
        </div>

        <!-- Person list -->
        <div v-show="currentTab === 'person'" class="panel-list" ref="personListEl">
          <div class="list-header">
            <div class="list-title">人员列表 <span class="list-count">{{ filteredPersonCount }}</span></div>
          </div>
          <div v-for="(items, dept) in personGroups" :key="dept" class="dept-group" v-show="isDeptVisible(dept, 'person')">
            <div class="dept-header" :class="{ collapsed: collapsedDepts.has(dept) }" @click="toggleDept(dept)">
              <ChevronDown :size="12" class="chevron" />{{ dept }}
            </div>
            <div class="dept-items" v-show="!collapsedDepts.has(dept)">
              <div
                v-for="p in items"
                :key="p.id"
                class="person-item"
                :class="{ active: activePerson === p.id }"
                v-show="isPersonVisible(p.id)"
                @click="focusPerson(p.id)"
              >
                <div class="person-avatar">
                  {{ p.name[0] }}
                  <span :class="p.online ? 'online-dot' : 'offline-dot'"></span>
                </div>
                <div class="person-info">
                  <div class="person-name" :style="p.online ? '' : 'color:var(--text-3)'">{{ p.name }}</div>
                  <div class="person-location" :style="p.online ? '' : 'color:var(--text-3)'">{{ p.loc }}</div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Device list -->
        <div v-show="currentTab === 'device'" class="panel-list" ref="deviceListEl">
          <div class="list-header">
            <div class="list-title">设备列表 <span class="list-count">{{ filteredDeviceCount }}</span></div>
          </div>
          <div v-for="(items, type) in deviceGroups" :key="type" class="dept-group" v-show="isDeptVisible(type, 'device')">
            <div class="dept-header" :class="{ collapsed: collapsedDepts.has(type) }" @click="toggleDept(type)">
              <ChevronDown :size="12" class="chevron" />{{ type }}
            </div>
            <div class="dept-items" v-show="!collapsedDepts.has(type)">
              <div
                v-for="d in items"
                :key="d.id"
                class="device-item"
                v-show="isDeviceVisible(d.id)"
                @click="focusDevice(d.id)"
              >
                <div class="device-icon-wrap" :class="d.status === 'alert' ? 'alert' : d.status === 'online' ? 'online' : 'offline'">
                  <component :is="getDeviceIcon(d.icon)" :size="18" class="icon" />
                </div>
                <div class="device-info">
                  <div class="device-name" :style="d.status === 'alert' ? 'color:var(--danger)' : ''">{{ d.name }}</div>
                  <div class="device-id">{{ d.loc }}</div>
                </div>
                <span class="device-status" :class="d.status === 'alert' ? 'alert' : d.status === 'online' ? 'online' : 'offline'">
                  {{ d.status === 'online' ? '在线' : d.status === 'alert' ? '告警' : '离线' }}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <button class="panel-toggle" :style="panelCollapsed ? 'left:16px' : ''" @click="panelCollapsed = !panelCollapsed">
        <PanelLeftClose :size="18" class="icon" :style="panelCollapsed ? 'transform:rotate(180deg)' : ''" />
      </button>

      <!-- Indoor mode indicator -->
      <div class="indoor-indicator" :class="{ visible: indoorMode }">
        <Building2 :size="14" class="icon" />
        <span class="building-name">{{ indoorBuildingName }}</span>
        <span>&middot;</span>
        <span class="floor-label">{{ indoorFloorLabel }}</span>
      </div>

      <!-- Zoom controls -->
      <div class="map-controls">
        <button class="map-ctrl-btn" title="放大" @click="zoomIn"><Plus :size="18" class="icon" /></button>
        <div class="map-ctrl-divider"></div>
        <button class="map-ctrl-btn" title="缩小" @click="zoomOut"><Minus :size="18" class="icon" /></button>
      </div>
      <button class="map-locate-btn" title="回到总览" @click="resetView"><Locate :size="18" class="icon" /></button>

      <!-- Floor selector -->
      <div class="floor-selector" :class="{ visible: floorSelectorVisible }">
        <div class="floor-list" :class="{ open: floorListOpen }">
          <button
            v-for="f in floorEntries"
            :key="f.key"
            class="floor-list-btn"
            :class="{ active: f.key === currentFloorKey }"
            @click="selectFloor(f.key, f.label)"
          >{{ f.label }}</button>
        </div>
        <button class="floor-btn active" @click="floorListOpen = !floorListOpen">
          <span class="num">{{ currentFloorLabel }}</span>
        </button>
      </div>

    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onBeforeUnmount, watch, nextTick, markRaw } from 'vue'
import { api } from '../api'
import {
  Search, MapPin, Filter, ChevronUp, ChevronDown, PanelLeftClose,
  Building2, Plus, Minus, Locate, Radio, Router as RouterIcon, WifiOff, BatteryCharging
} from 'lucide-vue-next'
import NfSelect from '../components/NfSelect.vue'
import { useProjectStore } from '../stores/project'

const projectStore = useProjectStore()

// ===== Template refs =====
const mapContainer = ref(null)
const mapFogEl = ref(null)
const floorBoundaryEl = ref(null)
const floorPlanOverlayEl = ref(null)
const indoorMarkerLayerEl = ref(null)
const mapSearchInputEl = ref(null)
const personListEl = ref(null)
const deviceListEl = ref(null)

// ===== Constants =====
const INDOOR_ZOOM = 19
const DEVICE_MIN_ZOOM = 15
const INDOOR_DEVICE_MIN_ZOOM = 19

// ===== Reactive state =====
let CENTER = [121.3775, 31.2785]
let map = null
let placeSearch = null

// Panel state
const panelCollapsed = ref(false)
const currentTab = ref('person')
const filterOpen = ref(true)
const collapsedDepts = reactive(new Set())
const activePerson = ref(null)

// Filter state
const filterKeyword = ref('')
const filterSelect1 = ref('')
const filterSelect2 = ref('')
const filterSelect3 = ref('')
const activeFilter = ref(null) // { keyword, select1, select2, select3 } or null
const filteredPersonIds = ref(null) // Set or null (null = all visible)
const filteredDeviceIds = ref(null) // Set or null

// Indoor state
const indoorMode = ref(false)
const floorPlanVisible = ref(false)
const floorPlanHasPolygon = ref(false)
const boundaryVisible = ref(false)
const boundaryHasPolygon = ref(false)
const showIndoorDevices = ref(false)
const indoorBuildingName = ref('')
const indoorFloorLabel = ref('')
const floorSelectorVisible = ref(false)
const floorListOpen = ref(false)
const floorEntries = ref([])
const currentFloorKey = ref('')
const currentFloorLabel = ref('-')

// Search state
const mapSearchQuery = ref('')
const searchResults = ref([])
const searchResultsOpen = ref(false)
const searchNoResult = ref(false)

// Data
const _cachedAreas = ref([])
const buildings = ref([])
const persons = ref({})
const devices = ref({})

// Map object references (non-reactive)
let activeBuilding = null
let _outdoorBldg = null
let _savedPitch = null
let _devicesVisible = false
let mapSearchTimer = null
let mapSearchMarker = null
let lastSearchResults = []

// Marker references
const markerRefs = {}
const personMarkers = []
const personCircles = []
const deviceMarkers = []
const boundaryPolygons = []

// ===== SVG PATHS FOR DEVICE ICONS =====
const deviceSvgPaths = {
  'radio': '<path d="M4.9 19.1C1 15.2 1 8.8 4.9 4.9"/><path d="M7.8 16.2c-2.3-2.3-2.3-6.1 0-8.5"/><circle cx="12" cy="12" r="2"/><path d="M16.2 7.8c2.3 2.3 2.3 6.1 0 8.5"/><path d="M19.1 4.9C23 8.8 23 15.1 19.1 19"/>',
  'router': '<rect width="20" height="8" x="2" y="14" rx="2"/><path d="M6.01 18H6"/><path d="M10.01 18H10"/><path d="M15 10v4"/><path d="M17.84 7.17a4 4 0 0 0-5.66 0"/><path d="M20.66 4.34a8 8 0 0 0-11.31 0"/>',
  'wifi-off': '<path d="M12 20h.01"/><path d="M8.5 16.429a5 5 0 0 1 7 0"/><path d="M5 12.859a10 10 0 0 1 5.17-2.69"/><path d="M13.83 10.17A10 10 0 0 1 19 12.86"/><path d="M2 8.82a15 15 0 0 1 4.17-2.65"/><path d="M10.66 5c4.01-.36 8.14.9 11.34 3.76"/><line x1="2" x2="22" y1="2" y2="22"/>',
  'battery-charging': '<path d="M15 7h1a2 2 0 0 1 2 2v6a2 2 0 0 1-2 2h-1"/><path d="M6 7H4a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2h2"/><path d="M22 11v2"/><path d="m7 17 3-7H8l3-7"/>'
}

// ===== Icon mapping =====
function getDeviceIcon(iconName) {
  const iconMap = {
    'radio': Radio,
    'router': RouterIcon,
    'wifi-off': WifiOff,
    'battery-charging': BatteryCharging,
  }
  return iconMap[iconName] || Radio
}

// ===== Computed: person groups by dept =====
const personGroups = computed(() => {
  const groups = {}
  Object.entries(persons.value).forEach(([id, p]) => {
    if (!groups[p.dept]) groups[p.dept] = []
    groups[p.dept].push({ id, ...p })
  })
  return groups
})

// ===== Computed: device groups by type =====
const deviceGroups = computed(() => {
  const groups = {}
  Object.entries(devices.value).forEach(([id, d]) => {
    if (!groups[d.type]) groups[d.type] = []
    groups[d.type].push({ id, ...d })
  })
  return groups
})

// ===== Filter options =====
const filterSelect1Options = computed(() => {
  if (currentTab.value === 'person') {
    const depts = [...new Set(Object.values(persons.value).map(p => p.dept).filter(Boolean))]
    return [{ value: '', label: '人员分组' }, ...depts.map(d => ({ value: d, label: d }))]
  } else {
    const types = [...new Set(Object.values(devices.value).map(d => d.type))]
    return [{ value: '', label: '设备类型' }, ...types.map(t => ({ value: t, label: t }))]
  }
})

const filterSelect2Options = computed(() => {
  if (currentTab.value === 'person') {
    const names = [...new Set(Object.values(persons.value).map(p => p.name))]
    return [{ value: '', label: '人员' }, ...names.map(n => ({ value: n, label: n }))]
  } else {
    const locs = [...new Set(Object.values(devices.value).map(d => (d.loc || '').split(' ')[0].trim()).filter(Boolean))]
    return [{ value: '', label: '区域' }, ...locs.map(l => ({ value: l, label: l }))]
  }
})

const filterSelect3Options = computed(() => {
  if (currentTab.value === 'person') {
    return [
      { value: '', label: '人员状态' },
      { value: '在线', label: '在线' },
      { value: '离线', label: '离线' },
    ]
  } else {
    return [
      { value: '', label: '设备状态' },
      { value: '在线', label: '在线' },
      { value: '离线', label: '离线' },
      { value: '告警', label: '告警' },
    ]
  }
})

// ===== Filtered counts =====
const filteredPersonCount = computed(() => {
  if (!filteredPersonIds.value) return Object.keys(persons.value).length
  return filteredPersonIds.value.size
})

const filteredDeviceCount = computed(() => {
  if (!filteredDeviceIds.value) return Object.keys(devices.value).length
  return filteredDeviceIds.value.size
})

// ===== Visibility checks =====
function isPersonVisible(id) {
  if (!filteredPersonIds.value) return true
  return filteredPersonIds.value.has(id)
}

function isDeviceVisible(id) {
  if (!filteredDeviceIds.value) return true
  return filteredDeviceIds.value.has(id)
}

function isDeptVisible(dept, type) {
  if (type === 'person') {
    const items = personGroups.value[dept]
    if (!items) return false
    if (!filteredPersonIds.value) return true
    return items.some(p => filteredPersonIds.value.has(p.id))
  } else {
    const items = deviceGroups.value[dept]
    if (!items) return false
    if (!filteredDeviceIds.value) return true
    return items.some(d => filteredDeviceIds.value.has(d.id))
  }
}

// ===== Data conversion functions =====
function convertAreasToBuildings(areas) {
  return areas
    .filter(a => ((a.floors && a.floors.length > 0) || a.boundaryPolygon) && a.bounds)
    .map(a => {
      const floorsObj = {}
      ;(a.floors || []).forEach(f => { floorsObj[f.name] = { label: f.name, id: f.id } })
      return {
        id: 'cfg_' + a.id,
        name: a.name,
        center: a.center,
        sw: a.bounds.sw,
        ne: a.bounds.ne,
        currentFloor: a.floors?.length > 0 ? a.floors[0].name : null,
        floors: floorsObj,
        rotate: a.layerTransform?.rotate || 0,
        fromConfig: true,
        boundaryPolygon: a.boundaryPolygon || null,
        hasFloorPlans: (a.floors || []).some(f => f.hasFloorPlan),
      }
    })
}

function convertPersonnel(apiPersonnel, areasData) {
  const result = {}
  const floorLookup = {}
  areasData.forEach(a => a.floors.forEach(f => { floorLookup[f.id] = { areaId: a.id, floorName: f.name } }))

  apiPersonnel.forEach(p => {
    const key = 'p' + p.id
    const entry = {
      name: p.name,
      dept: p.department || '',
      loc: p.location_desc || '',
      pos: (Array.isArray(p.pos) && p.pos.length === 2) ? p.pos : null,
      online: p.online
    }
    if (p.floor_id && floorLookup[p.floor_id]) {
      const fl = floorLookup[p.floor_id]
      entry.building = 'cfg_' + fl.areaId
      entry.floor = fl.floorName
    }
    if (p.indoorPos) entry.indoorPos = p.indoorPos
    result[key] = entry
  })
  return result
}

function convertDevices(apiDevices, areasData) {
  const result = {}
  const floorLookup = {}
  areasData.forEach(a => a.floors.forEach(f => { floorLookup[f.id] = { areaId: a.id, floorName: f.name } }))

  apiDevices.forEach(d => {
    const key = 'd' + d.id
    const entry = {
      name: d.name,
      type: d.type,
      loc: d.location_desc || '',
      pos: (Array.isArray(d.pos) && d.pos.length === 2) ? d.pos : null,
      status: d.status || 'offline',
      icon: d.icon || 'radio'
    }
    if (d.floor_id && floorLookup[d.floor_id]) {
      const fl = floorLookup[d.floor_id]
      entry.building = 'cfg_' + fl.areaId
      entry.floor = fl.floorName
    }
    if (d.indoorPos) entry.indoorPos = d.indoorPos
    result[key] = entry
  })
  return result
}

// ===== Map helper functions =====
function pointInBuilding(lngLat, building) {
  const lng = lngLat[0], lat = lngLat[1]
  return lng >= building.sw[0] && lng <= building.ne[0] &&
         lat >= building.sw[1] && lat <= building.ne[1]
}

function getBuildingAtCenter() {
  if (!map) return null
  const c = map.getCenter()
  const lngLat = [c.getLng(), c.getLat()]
  for (const b of buildings.value) {
    if (pointInBuilding(lngLat, b)) return b
  }
  return null
}

// ===== Floor plan positioning =====
function positionFloorPlan(building) {
  if (!building || !map || !building.sw || !building.ne) return
  const fpDiv = floorPlanOverlayEl.value
  const bdDiv = floorBoundaryEl.value
  const mkDiv = indoorMarkerLayerEl.value
  if (!fpDiv || !bdDiv || !mkDiv) return

  const pad = building.fromConfig ? 0 : 0.00015
  const swPx = map.lngLatToContainer(new AMap.LngLat(building.sw[0] - pad, building.sw[1] - pad * 0.7))
  const nePx = map.lngLatToContainer(new AMap.LngLat(building.ne[0] + pad, building.ne[1] + pad * 0.7))
  const left = Math.min(swPx.x, nePx.x) + 'px'
  const top  = Math.min(swPx.y, nePx.y) + 'px'
  const w    = Math.abs(nePx.x - swPx.x) + 'px'
  const h    = Math.abs(nePx.y - swPx.y) + 'px'
  const rotate = building.rotate || 0
  const tf = rotate ? `rotate(${rotate}deg)` : ''

  fpDiv.style.left = left; fpDiv.style.top = top
  fpDiv.style.width = w; fpDiv.style.height = h
  fpDiv.style.transform = tf; fpDiv.style.transformOrigin = 'center center'

  bdDiv.style.left = left; bdDiv.style.top = top
  bdDiv.style.width = w; bdDiv.style.height = h
  bdDiv.style.transform = tf; bdDiv.style.transformOrigin = 'center center'

  mkDiv.style.left = left; mkDiv.style.top = top
  mkDiv.style.width = w; mkDiv.style.height = h
  mkDiv.style.transform = tf; mkDiv.style.transformOrigin = 'center center'
}

function getItemsInBuilding(items, building, floorFilter) {
  return Object.entries(items)
    .filter(([, item]) => item.building === building.id && (!floorFilter || item.floor === floorFilter))
    .map(([id, item]) => ({ id, ...item }))
}

function getPolyBBox(buildingId, floorName) {
  try {
    const areaId = buildingId.replace('cfg_', '')
    const area = _cachedAreas.value.find(a => String(a.id) === areaId)
    const floor = area?.floors?.find(f => f.name === floorName)
    const poly = floor?.rulerData?.cropPolygon
    const iw = floor?.rulerData?._imgW
    const ih = floor?.rulerData?._imgH
    if (!poly || poly.length < 3 || !iw || !ih) return null
    return {
      minX: Math.min(...poly.map(p => p.x)),
      maxX: Math.max(...poly.map(p => p.x)),
      minY: Math.min(...poly.map(p => p.y)),
      maxY: Math.max(...poly.map(p => p.y)),
      imgW: iw, imgH: ih
    }
  } catch(e) { return null }
}

function indoorPosToImgPct(indoorPos, bbox) {
  if (!bbox) return { left: indoorPos[0], top: indoorPos[1] }
  const left = (bbox.minX + (bbox.maxX - bbox.minX) * (indoorPos[0] / 100)) / bbox.imgW * 100
  const top  = (bbox.minY + (bbox.maxY - bbox.minY) * (indoorPos[1] / 100)) / bbox.imgH * 100
  return { left, top }
}

// ===== Filter matching functions =====
function matchPersonFilter(id, p) {
  if (!activeFilter.value) return true
  const { keyword, select1, select2, select3 } = activeFilter.value
  if (keyword && !p.name.toLowerCase().includes(keyword) && !p.dept.toLowerCase().includes(keyword) && !(p.loc||'').toLowerCase().includes(keyword)) return false
  if (select1 && p.dept !== select1) return false
  if (select2 && p.name !== select2) return false
  if (select3) {
    const isOnline = p.online
    if (select3 === '在线' && !isOnline) return false
    if (select3 === '离线' && isOnline) return false
  }
  return true
}

function matchDeviceFilter(id, d) {
  if (!activeFilter.value) return true
  const { keyword, select1, select2, select3 } = activeFilter.value
  if (keyword && !d.name.toLowerCase().includes(keyword) && !d.type.toLowerCase().includes(keyword) && !(d.loc||'').toLowerCase().includes(keyword)) return false
  if (select1 && d.type !== select1) return false
  if (select2 && !(d.loc||'').includes(select2)) return false
  if (select3) {
    const statusMap = { '在线': 'online', '离线': 'offline', '告警': 'alert' }
    if (d.status !== statusMap[select3]) return false
  }
  return true
}

// ===== Render indoor markers =====
function renderIndoorMarkers(building, floorFilter) {
  const mkDiv = indoorMarkerLayerEl.value
  if (!mkDiv) return
  mkDiv.querySelectorAll('.indoor-marker').forEach(el => el.remove())

  const bboxCache = {}
  function getBBox(floorName) {
    if (!(floorName in bboxCache)) {
      bboxCache[floorName] = building.fromConfig ? getPolyBBox(building.id, floorName) : null
    }
    return bboxCache[floorName]
  }

  // Persons
  getItemsInBuilding(persons.value, building, floorFilter).forEach(p => {
    if (!p.indoorPos) return
    if (activeFilter.value && !matchPersonFilter(p.id, p)) return
    const pos = indoorPosToImgPct(p.indoorPos, getBBox(p.floor))
    const cls = p.online ? '' : ' offline'
    const dot = p.online ? '<span class="marker-online"></span>' : '<span class="marker-offline"></span>'
    const radius = p.online ? '<div class="indoor-radius"></div>' : ''
    const el = document.createElement('div')
    el.className = 'indoor-marker'
    el.style.left = pos.left + '%'
    el.style.top = pos.top + '%'
    el.innerHTML = `${radius}<div class="avatar-marker${cls}">${p.name[0]}${dot}</div><div class="indoor-label">${p.name}</div>`
    mkDiv.appendChild(el)
  })

  // Devices
  getItemsInBuilding(devices.value, building, floorFilter).forEach(d => {
    if (!d.indoorPos) return
    if (activeFilter.value && !matchDeviceFilter(d.id, d)) return
    const pos = indoorPosToImgPct(d.indoorPos, getBBox(d.floor))
    const statusCls = d.status === 'alert' ? ' alert' : d.status === 'online' ? ' online' : ''
    const svgIcon = deviceSvgPaths[d.icon] || ''
    const el = document.createElement('div')
    el.className = 'indoor-marker device-type'
    el.style.left = pos.left + '%'
    el.style.top = pos.top + '%'
    el.innerHTML = `<div class="device-poi${statusCls}"><div class="dp-icon"><svg viewBox="0 0 24 24">${svgIcon}</svg></div><span class="dp-name">${d.name}</span></div>`
    mkDiv.appendChild(el)
  })
}

// ===== Enter/Exit Indoor =====
async function enterIndoor(building) {
  if (indoorMode.value && activeBuilding === building) return
  if (!building.hasFloorPlans) return

  const fpDiv = floorPlanOverlayEl.value
  const bdDiv = floorBoundaryEl.value
  const mkDiv = indoorMarkerLayerEl.value
  if (!fpDiv || !bdDiv || !mkDiv) return

  indoorMode.value = true
  activeBuilding = building

  _savedPitch = map.getPitch()
  map.setPitch(0)

  showIndoorDevices.value = map.getZoom() >= INDOOR_DEVICE_MIN_ZOOM

  const floor = building.floors[building.currentFloor]

  if (building.fromConfig) {
    const cfgArea = _cachedAreas.value.find(a => 'cfg_' + a.id === building.id)
    const cfgFloor = cfgArea?.floors?.find(f => f.name === building.currentFloor)
    const hasImage = cfgFloor?.hasFloorPlan

    if (hasImage) {
      fpDiv.style.backgroundImage = `url("/api/floors/${cfgFloor.id}/image")`
      const poly = cfgFloor.rulerData?.cropPolygon
      const iw = cfgFloor.rulerData?._imgW
      const ih = cfgFloor.rulerData?._imgH
      if (poly && poly.length >= 3 && iw && ih) {
        const clipPts = poly.map(p => `${(p.x/iw*100).toFixed(2)}% ${(p.y/ih*100).toFixed(2)}%`).join(', ')
        fpDiv.style.clipPath = `polygon(${clipPts})`
        floorPlanHasPolygon.value = true
        boundaryHasPolygon.value = true
        const pts = poly.map(p => `${p.x},${p.y}`).join(' ')
        bdDiv.innerHTML = `<svg viewBox="0 0 ${iw} ${ih}" preserveAspectRatio="none"><polygon points="${pts}" fill="none" stroke="rgba(80,140,255,0.6)" stroke-width="${Math.max(iw, ih) * 0.006}" stroke-linejoin="round"/></svg>`
      } else {
        fpDiv.style.clipPath = ''
        floorPlanHasPolygon.value = false
        boundaryHasPolygon.value = false
        bdDiv.innerHTML = ''
      }
    }
  }

  positionFloorPlan(building)
  floorPlanVisible.value = true
  boundaryVisible.value = true

  renderIndoorMarkers(building, building.currentFloor)

  indoorBuildingName.value = building.name
  indoorFloorLabel.value = floor.label
  updateFloorSelector(building)
  floorSelectorVisible.value = true
}

function exitIndoor() {
  if (!indoorMode.value) return
  const fpDiv = floorPlanOverlayEl.value
  const bdDiv = floorBoundaryEl.value
  const mkDiv = indoorMarkerLayerEl.value

  indoorMode.value = false
  activeBuilding = null

  map.setPitch(_savedPitch ?? 0)

  showIndoorDevices.value = false
  floorPlanVisible.value = false
  floorPlanHasPolygon.value = false
  if (fpDiv) fpDiv.style.clipPath = ''
  floorSelectorVisible.value = false

  if (_outdoorBldg && _outdoorBldg.hasFloorPlans) {
    setupOutdoorBoundary(_outdoorBldg)
  } else {
    boundaryVisible.value = false
    boundaryHasPolygon.value = false
    if (bdDiv) bdDiv.innerHTML = ''
  }

  const bldg = buildings.value.find(b => b.fromConfig)
  if (bldg) renderIndoorMarkers(bldg, null)
}

function setupOutdoorBoundary(building) {
  if (!building || !building.hasFloorPlans) return
  const bdDiv = floorBoundaryEl.value
  if (!bdDiv) return

  const areaId = building.id.replace('cfg_', '')
  const area = _cachedAreas.value.find(a => String(a.id) === areaId)
  const cfgFloor = area?.floors?.find(f => f.hasFloorPlan)
  if (!cfgFloor) return

  const poly = cfgFloor.rulerData?.cropPolygon
  const iw = cfgFloor.rulerData?._imgW
  const ih = cfgFloor.rulerData?._imgH
  if (poly && poly.length >= 3 && iw && ih) {
    const pts = poly.map(p => `${p.x},${p.y}`).join(' ')
    bdDiv.innerHTML = `<svg viewBox="0 0 ${iw} ${ih}" preserveAspectRatio="none"><polygon points="${pts}" fill="none" stroke="rgba(80,140,255,0.55)" stroke-width="${Math.max(iw, ih) * 0.008}" stroke-linejoin="round"/></svg>`
    boundaryHasPolygon.value = true
  } else {
    bdDiv.innerHTML = ''
    boundaryHasPolygon.value = false
  }
  boundaryVisible.value = true
}

// ===== Sync overlays with map =====
function syncOverlays() {
  const mkDiv = indoorMarkerLayerEl.value
  const bdDiv = floorBoundaryEl.value
  if (!mkDiv || !bdDiv) return

  if (indoorMode.value) {
    positionFloorPlan(activeBuilding)
  } else if (_outdoorBldg && _outdoorBldg.sw && _outdoorBldg.ne) {
    const swPx = map.lngLatToContainer(new AMap.LngLat(_outdoorBldg.sw[0], _outdoorBldg.sw[1]))
    const nePx = map.lngLatToContainer(new AMap.LngLat(_outdoorBldg.ne[0], _outdoorBldg.ne[1]))
    const left = Math.min(swPx.x, nePx.x) + 'px', top = Math.min(swPx.y, nePx.y) + 'px'
    const w = Math.abs(nePx.x - swPx.x) + 'px', h = Math.abs(nePx.y - swPx.y) + 'px'
    const tf = _outdoorBldg.rotate ? `rotate(${_outdoorBldg.rotate}deg)` : ''
    mkDiv.style.left = left; mkDiv.style.top = top
    mkDiv.style.width = w; mkDiv.style.height = h
    mkDiv.style.transform = tf; mkDiv.style.transformOrigin = 'center center'
    bdDiv.style.left = left; bdDiv.style.top = top
    bdDiv.style.width = w; bdDiv.style.height = h
    bdDiv.style.transform = tf; bdDiv.style.transformOrigin = 'center center'
  }
}

// ===== Check indoor/outdoor state =====
function checkIndoorState() {
  if (!map) return
  const zoom = map.getZoom()
  const building = getBuildingAtCenter()

  const threshold = building?.fromConfig ? 17 : INDOOR_ZOOM
  if (building && zoom >= threshold && building.hasFloorPlans) {
    enterIndoor(building)
  } else if (indoorMode.value) {
    const activeThreshold = activeBuilding?.fromConfig ? 17 : INDOOR_ZOOM
    if (!building || zoom < activeThreshold) {
      exitIndoor()
    }
  }
}

// ===== Floor switching =====
function switchIndoorFloor(building, floorKey) {
  building.currentFloor = floorKey
  if (indoorMode.value && activeBuilding === building) {
    indoorMode.value = false
    enterIndoor(building)
  }
}

function updateFloorSelector(building) {
  let entries
  if (building.fromConfig) {
    const areaId = building.id.replace('cfg_', '')
    const cfgArea = _cachedAreas.value.find(a => String(a.id) === areaId)
    if (cfgArea?.floors) {
      entries = [...cfgArea.floors].reverse().map(f => ({ key: f.name, label: f.name }))
    } else {
      entries = Object.entries(building.floors).map(([key, f]) => ({ key, label: f.label }))
    }
  } else {
    entries = Object.entries(building.floors)
      .sort((a, b) => {
        const numA = parseFloat(a[0]) || 0, numB = parseFloat(b[0]) || 0
        return numB - numA
      })
      .map(([key, f]) => ({ key, label: f.label }))
  }
  floorEntries.value = entries
  currentFloorKey.value = building.currentFloor
  currentFloorLabel.value = building.floors[building.currentFloor]?.label || '-'
}

function selectFloor(key, label) {
  currentFloorKey.value = key
  currentFloorLabel.value = label
  floorListOpen.value = false
  if (indoorMode.value && activeBuilding) {
    switchIndoorFloor(activeBuilding, key)
  }
}

// ===== Create AMap markers =====
function createPersonMarkers() {
  Object.entries(persons.value).forEach(([id, p]) => {
    if (p.building) return
    if (!p.pos || !Array.isArray(p.pos) || isNaN(p.pos[0]) || isNaN(p.pos[1])) return
    const offlineCls = p.online ? '' : ' offline'
    const dotHtml = p.online ? '<span class="marker-online"></span>' : '<span class="marker-offline"></span>'
    const marker = new AMap.Marker({
      position: new AMap.LngLat(p.pos[0], p.pos[1]),
      content: `<div class="avatar-marker${offlineCls}">${p.name[0]}${dotHtml}</div>`,
      offset: new AMap.Pixel(-21, -21), zIndex: 100
    })
    const infoWin = new AMap.InfoWindow({
      content: `<div class="popup-name">${p.name}</div><div class="popup-sub">${p.dept} · ${p.loc}</div>`,
      offset: new AMap.Pixel(0, -30)
    })
    marker.on('click', () => infoWin.open(map, marker.getPosition()))
    marker.setMap(map)
    markerRefs[id] = { marker, infoWin, pos: p.pos }
    personMarkers.push(marker)
    if (p.online) {
      const circle = new AMap.Circle({
        center: new AMap.LngLat(p.pos[0], p.pos[1]), radius: 20,
        fillColor: '#d97757', fillOpacity: 0.06,
        strokeColor: 'rgba(217,119,87,0.25)', strokeWeight: 1.5, zIndex: 50
      })
      circle.setMap(map)
      personCircles.push(circle)
    }
  })
}

function createDeviceMarkers() {
  Object.entries(devices.value).forEach(([id, d]) => {
    if (d.building) return
    if (!d.pos || !Array.isArray(d.pos) || isNaN(d.pos[0]) || isNaN(d.pos[1])) return
    const cls = d.status === 'alert' ? 'alert' : d.status === 'online' ? 'online' : ''
    const svgPath = deviceSvgPaths[d.icon] || deviceSvgPaths['radio']
    const marker = new AMap.Marker({
      position: new AMap.LngLat(d.pos[0], d.pos[1]),
      content: `<div class="device-marker ${cls}"><div class="dm-icon"><svg viewBox="0 0 24 24">${svgPath}</svg></div><span class="dm-label">${d.name}</span></div>`,
      offset: new AMap.Pixel(-12, -12), zIndex: 90
    })
    const statusColor = d.status === 'online' ? '#3d8c5c' : d.status === 'alert' ? '#b84a4a' : '#9c9a93'
    const statusText = d.status === 'online' ? '在线' : d.status === 'alert' ? '告警' : '离线'
    const statusBg = d.status === 'online' ? 'rgba(61,140,92,0.07)' : d.status === 'alert' ? 'rgba(184,74,74,0.07)' : '#f5f3ea'
    const infoWin = new AMap.InfoWindow({
      content: `<div class="popup-name">${d.name}</div><div class="popup-sub">${d.type} · ${d.loc}</div><div class="popup-status" style="color:${statusColor};background:${statusBg}">${statusText}</div>`,
      offset: new AMap.Pixel(0, -18)
    })
    marker.on('click', () => infoWin.open(map, marker.getPosition()))
    markerRefs[id] = { marker, infoWin, pos: d.pos }
    deviceMarkers.push(marker)
  })
}

function createBoundaryPolygons() {
  buildings.value.forEach(b => {
    if (b.hasFloorPlans) return

    let path

    if (b.boundaryPolygon && b.boundaryPolygon.length >= 3) {
      path = b.boundaryPolygon.map(p => new AMap.LngLat(p[0], p[1]))
    } else if (b.sw && b.ne) {
      const corners = [
        [b.sw[0], b.sw[1]], [b.ne[0], b.sw[1]],
        [b.ne[0], b.ne[1]], [b.sw[0], b.ne[1]],
      ]
      const rotDeg = b.rotate || 0
      if (rotDeg) {
        const rotRad = rotDeg * Math.PI / 180
        const cosR = Math.cos(rotRad), sinR = Math.sin(rotRad)
        const cLng = (b.sw[0] + b.ne[0]) / 2
        const cLat = (b.sw[1] + b.ne[1]) / 2
        const cosLat = Math.cos(cLat * Math.PI / 180)
        path = corners.map(([lng, lat]) => {
          const dx = (lng - cLng) * cosLat
          const dy = lat - cLat
          return new AMap.LngLat(cLng + (dx*cosR - dy*sinR) / cosLat, cLat + dx*sinR + dy*cosR)
        })
      } else {
        path = corners.map(([lng, lat]) => new AMap.LngLat(lng, lat))
      }
    }

    if (!path && b.sw && b.ne) {
      path = [
        new AMap.LngLat(b.sw[0], b.sw[1]), new AMap.LngLat(b.ne[0], b.sw[1]),
        new AMap.LngLat(b.ne[0], b.ne[1]), new AMap.LngLat(b.sw[0], b.ne[1]),
      ]
    }
    if (!path) return

    const poly = new AMap.Polygon({
      path,
      fillColor: '#508CFF', fillOpacity: 0.08,
      strokeColor: '#508CFF', strokeWeight: 2, strokeOpacity: 0.5,
      strokeStyle: 'solid', map: map, zIndex: 30,
    })
    if (!b.center || !Array.isArray(b.center)) return
    const label = new AMap.Text({
      text: b.name, position: new AMap.LngLat(b.center[0], b.center[1]),
      style: { 'font-size': '12px', 'font-weight': '500', color: '#508CFF',
               background: 'rgba(255,255,255,0.85)', padding: '2px 8px',
               'border-radius': '4px', border: 'none',
               'box-shadow': '0 1px 3px rgba(0,0,0,0.1)' },
      map: map, zIndex: 31,
    })
    boundaryPolygons.push(poly, label)
  })
}

function showMarkers(list) { list.forEach(m => m.setMap(map)) }
function hideMarkers(list) { list.forEach(m => m.setMap(null)) }

// ===== Tab switching =====
function switchTab(tab) {
  currentTab.value = tab
  filterKeyword.value = ''
  filterSelect1.value = ''
  filterSelect2.value = ''
  filterSelect3.value = ''
  activeFilter.value = null
  filteredPersonIds.value = null
  filteredDeviceIds.value = null
}

// ===== Focus functions =====
function focusIndoorBuilding(building, floorName) {
  if (!building || !building.sw || !building.ne) return
  building.currentFloor = floorName
  const sw = new AMap.LngLat(building.sw[0], building.sw[1])
  const ne = new AMap.LngLat(building.ne[0], building.ne[1])
  const bounds = new AMap.Bounds(sw, ne)
  map.setBounds(bounds, false, [80, 80, 80, 80])
  setTimeout(() => { indoorMode.value = false; enterIndoor(building) }, 600)
}

function focusPerson(id) {
  activePerson.value = id
  const p = persons.value[id]
  if (!p) return
  if (p.building) {
    const building = buildings.value.find(b => b.id === p.building)
    if (building) focusIndoorBuilding(building, p.floor)
  } else {
    map.setZoomAndCenter(17, p.pos, false, 800)
    const ref = markerRefs[id]
    if (ref) setTimeout(() => ref.infoWin.open(map, ref.marker.getPosition()), 850)
  }
}

function focusDevice(id) {
  const d = devices.value[id]
  if (!d) return
  if (d.building) {
    const building = buildings.value.find(b => b.id === d.building)
    if (building) focusIndoorBuilding(building, d.floor)
  } else {
    map.setZoomAndCenter(17, d.pos, false, 800)
    const ref = markerRefs[id]
    if (ref) setTimeout(() => ref.infoWin.open(map, ref.marker.getPosition()), 850)
  }
}

// ===== Filter logic =====
function applyFilter() {
  const keyword = filterKeyword.value.trim().toLowerCase()
  const s1 = filterSelect1.value
  const s2 = filterSelect2.value
  const s3 = filterSelect3.value

  if (!keyword && !s1 && !s2 && !s3) { resetFilter(); return }
  activeFilter.value = { keyword, select1: s1, select2: s2, select3: s3 }

  if (currentTab.value === 'person') {
    applyPersonFilter()
  } else {
    applyDeviceFilter()
  }
  if (!indoorMode.value && _outdoorBldg) renderIndoorMarkers(_outdoorBldg, null)
  if (indoorMode.value && activeBuilding) renderIndoorMarkers(activeBuilding, activeBuilding.currentFloor)
}

function resetFilter() {
  filterKeyword.value = ''
  filterSelect1.value = ''
  filterSelect2.value = ''
  filterSelect3.value = ''
  activeFilter.value = null
  filteredPersonIds.value = null
  filteredDeviceIds.value = null

  // Restore all markers
  showMarkers(personMarkers)
  showMarkers(personCircles)
  _devicesVisible = map.getZoom() >= DEVICE_MIN_ZOOM
  if (_devicesVisible) showMarkers(deviceMarkers)
  if (!indoorMode.value && _outdoorBldg) renderIndoorMarkers(_outdoorBldg, null)
}

function applyPersonFilter() {
  const visibleIds = new Set()
  Object.entries(persons.value).forEach(([id, p]) => {
    if (matchPersonFilter(id, p)) visibleIds.add(id)
  })
  filteredPersonIds.value = visibleIds

  // Filter outdoor AMap markers
  let markerIdx = 0, circleIdx = 0
  Object.entries(persons.value).forEach(([id, p]) => {
    if (p.building) return
    const visible = visibleIds.has(id)
    personMarkers[markerIdx]?.setMap(visible ? map : null)
    markerIdx++
    if (p.online) {
      personCircles[circleIdx]?.setMap(visible ? map : null)
      circleIdx++
    }
  })

  if (!indoorMode.value && _outdoorBldg) renderIndoorMarkers(_outdoorBldg, null)
  if (indoorMode.value && activeBuilding) renderIndoorMarkers(activeBuilding, activeBuilding.currentFloor)
}

function applyDeviceFilter() {
  const visibleIds = new Set()
  Object.entries(devices.value).forEach(([id, d]) => {
    if (matchDeviceFilter(id, d)) visibleIds.add(id)
  })
  filteredDeviceIds.value = visibleIds

  // Filter outdoor AMap markers
  let markerIdx = 0
  Object.entries(devices.value).forEach(([id, d]) => {
    if (d.building) return
    const visible = visibleIds.has(id)
    deviceMarkers[markerIdx]?.setMap(visible ? map : null)
    markerIdx++
  })

  if (!indoorMode.value && _outdoorBldg) renderIndoorMarkers(_outdoorBldg, null)
  if (indoorMode.value && activeBuilding) renderIndoorMarkers(activeBuilding, activeBuilding.currentFloor)
}

// ===== Dept toggle =====
function toggleDept(dept) {
  if (collapsedDepts.has(dept)) {
    collapsedDepts.delete(dept)
  } else {
    collapsedDepts.add(dept)
  }
}

// ===== Zoom controls =====
function zoomIn() { if (map) map.setZoom(map.getZoom() + 1) }
function zoomOut() { if (map) map.setZoom(map.getZoom() - 1) }
function resetView() { if (map) map.setZoomAndCenter(17, CENTER, true, 600) }

// ===== Map search =====
function onMapSearch() {
  clearTimeout(mapSearchTimer)
  const query = mapSearchQuery.value
  if (!query.trim()) {
    searchResultsOpen.value = false
    searchResults.value = []
    searchNoResult.value = false
    lastSearchResults = []
    return
  }

  mapSearchTimer = setTimeout(() => {
    if (!placeSearch) return
    placeSearch.search(query, (status, result) => {
      if (status !== 'complete' || !result.poiList || result.poiList.pois.length === 0) {
        searchResults.value = []
        searchNoResult.value = true
        searchResultsOpen.value = true
        lastSearchResults = []
        return
      }

      lastSearchResults = result.poiList.pois
      searchResults.value = result.poiList.pois.map(poi => ({
        id: poi.id,
        name: poi.name,
        addr: poi.address || poi.cityname + poi.adname,
        lng: poi.location.getLng(),
        lat: poi.location.getLat(),
      }))
      searchNoResult.value = false
      searchResultsOpen.value = true
    })
  }, 300)
}

function onSearchEnter() {
  if (lastSearchResults.length > 0) {
    const poi = lastSearchResults[0]
    const loc = poi.location
    goToSearchResult({ lng: loc.getLng(), lat: loc.getLat(), name: poi.name })
  } else {
    onMapSearch()
  }
}

function goToSearchResult(poi) {
  mapSearchQuery.value = poi.name
  searchResultsOpen.value = false

  if (mapSearchMarker) mapSearchMarker.setMap(null)

  map.setZoomAndCenter(17, [poi.lng, poi.lat], true, 600)

  mapSearchMarker = new AMap.Marker({
    position: new AMap.LngLat(poi.lng, poi.lat),
    map: map,
    anchor: 'bottom-center',
    content: `<div style="display:flex;flex-direction:column;align-items:center;">
      <div style="width:36px;height:36px;border-radius:50%;background:#d97757;display:flex;align-items:center;justify-content:center;box-shadow:0 2px 12px rgba(217,119,87,0.5);">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>
      </div>
      <div style="width:2px;height:10px;background:#d97757;border-radius:1px;"></div>
    </div>`,
    zIndex: 200
  })

  const infoWin = new AMap.InfoWindow({
    content: `<div class="popup-name">${poi.name}</div>`,
    offset: new AMap.Pixel(0, -48)
  })
  setTimeout(() => infoWin.open(map, mapSearchMarker.getPosition()), 700)

  setTimeout(() => {
    if (mapSearchMarker) { mapSearchMarker.setMap(null); mapSearchMarker = null }
    infoWin.close()
  }, 8000)
}

// ===== Close popups on outside click =====
function handleDocumentClick(e) {
  // Close floor list when clicking outside
  const floorSelector = document.querySelector('.floor-selector')
  if (floorSelector && !floorSelector.contains(e.target)) {
    floorListOpen.value = false
  }
  // Close search results when clicking outside
  const mapSearch = document.querySelector('.map-search')
  if (mapSearch && !mapSearch.contains(e.target)) {
    searchResultsOpen.value = false
  }
}

// ===== Pitch control with Ctrl+wheel =====
function handleWheel(e) {
  if (!e.ctrlKey || !map) return
  e.preventDefault()
  const pitch = map.getPitch()
  const next = Math.max(0, Math.min(83, pitch - e.deltaY * 0.5))
  map.setPitch(next)
}

// ===== Map zoom handler for device visibility =====
function handleZoomChange() {
  if (!map) return
  const zoom = map.getZoom()
  if (!indoorMode.value) {
    if (zoom >= DEVICE_MIN_ZOOM && !_devicesVisible) {
      _devicesVisible = true
      showMarkers(deviceMarkers)
    } else if (zoom < DEVICE_MIN_ZOOM && _devicesVisible) {
      _devicesVisible = false
      hideMarkers(deviceMarkers)
    }
  }
  if (indoorMode.value) {
    showIndoorDevices.value = zoom >= INDOOR_DEVICE_MIN_ZOOM
  }
}

// ===== Lifecycle =====
onMounted(async () => {
  // Set AMap security config
  window._AMapSecurityConfig = { securityJsCode: '49010883035150e8fe4fa45ca87fc8f0' }

  // Initialize AMap
  map = new AMap.Map(mapContainer.value, {
    center: CENTER,
    zoom: 17,
    zooms: [3, 26],
    viewMode: '3D',
    pitch: 0,
    rotation: 0,
    resizeEnable: true,
    dragRotate: false
  })

  // Ctrl + wheel pitch control
  mapContainer.value.addEventListener('wheel', handleWheel, { passive: false })

  // Init AMap PlaceSearch plugin
  AMap.plugin('AMap.PlaceSearch', () => {
    placeSearch = new AMap.PlaceSearch({ pageSize: 8, city: '上海' })
  })

  // Document click handler
  document.addEventListener('click', handleDocumentClick)

  // Wait for map to be fully ready before bindng events and loading data
  map.on('complete', async () => {
    // Map event listeners
    map.on('mapmove', syncOverlays)
    map.on('zoomchange', syncOverlays)
    map.on('pitchchange', syncOverlays)
    map.on('zoomchange', handleZoomChange)
    map.on('zoomend', checkIndoorState)
    map.on('moveend', checkIndoorState)

    // Load data from API
    try {
      const data = await api.get('/api/map-data' + (projectStore.currentProjectId ? '?project_id=' + projectStore.currentProjectId : ''))
      _cachedAreas.value = data.areas || []
      buildings.value = convertAreasToBuildings(_cachedAreas.value)

      persons.value = convertPersonnel(data.personnel || [], _cachedAreas.value)
      devices.value = convertDevices(data.devices || [], _cachedAreas.value)

      if (_cachedAreas.value.length > 0 && Array.isArray(_cachedAreas.value[0].center)) {
        CENTER = _cachedAreas.value[0].center
        map.setCenter(CENTER)
      }

      // Create AMap markers
      createPersonMarkers()
      createDeviceMarkers()
      _devicesVisible = map.getZoom() >= DEVICE_MIN_ZOOM
      if (_devicesVisible) showMarkers(deviceMarkers)

      // Render boundary polygons
      createBoundaryPolygons()

      // Setup outdoor building reference + boundary outline
      _outdoorBldg = buildings.value.find(b => b.fromConfig)
      if (_outdoorBldg) {
        setTimeout(() => {
          if (_outdoorBldg.hasFloorPlans) setupOutdoorBoundary(_outdoorBldg)
          syncOverlays()
          renderIndoorMarkers(_outdoorBldg, null)
        }, 500)
      }
    } catch(e) {
      console.error('Failed to load map data from API', e)
    }
  })
})

// Reload entire map view when project changes (map init is tightly coupled with data)
watch(() => projectStore.currentProjectId, () => { window.location.reload() })

onBeforeUnmount(() => {
  // Clean up event listeners
  document.removeEventListener('click', handleDocumentClick)
  if (mapContainer.value) {
    mapContainer.value.removeEventListener('wheel', handleWheel)
  }

  // Clean up map markers
  personMarkers.forEach(m => m.setMap(null))
  personCircles.forEach(c => c.setMap(null))
  deviceMarkers.forEach(m => m.setMap(null))
  boundaryPolygons.forEach(p => p.setMap(null))
  if (mapSearchMarker) mapSearchMarker.setMap(null)

  // Destroy map
  if (map) {
    map.off('mapmove', syncOverlays)
    map.off('zoomchange', syncOverlays)
    map.off('pitchchange', syncOverlays)
    map.off('zoomchange', handleZoomChange)
    map.off('zoomend', checkIndoorState)
    map.off('moveend', checkIndoorState)
    map.destroy()
    map = null
  }
})
</script>

<style scoped>
/* ============================================
   MAP LAYOUT
   ============================================ */
.map-page {
  margin: -24px;
  width: calc(100% + 48px);
  height: calc(100vh - var(--topnav-h));
  overflow: hidden;
}

.map-layout {
  position: relative;
  width: 100%;
  height: 100%;
  overflow: hidden;
}

.map-container {
  position: absolute;
  inset: 0;
  z-index: 1;
}

/* AMap overrides */
:deep(.amap-logo), :deep(.amap-copyright) { opacity: 0.6; }

/* Indoor mode: light overlay */
.map-fog {
  position: absolute; inset: 0;
  background: rgba(250,249,240,0.3);
  z-index: 200;
  opacity: 0; pointer-events: none;
  transition: opacity 0.5s ease;
}
.map-fog.visible { opacity: 1; }

/* Indoor boundary outline */
.floor-boundary {
  position: absolute;
  z-index: 215;
  pointer-events: none;
  overflow: visible;
  opacity: 0;
  transition: opacity 0.4s ease;
}
.floor-boundary.visible { opacity: 1; }
.floor-boundary:not(.has-polygon) {
  border: 2.5px solid rgba(80, 140, 255, 0.55);
  border-radius: 4px;
}
.floor-boundary :deep(svg) {
  position: absolute;
  top: 0; left: 0;
  width: 100%; height: 100%;
  overflow: visible;
}

/* Indoor marker layer */
.indoor-marker-layer {
  position: absolute;
  z-index: 220;
  pointer-events: none;
}

/* Floor plan overlay */
.floor-plan-overlay {
  position: absolute;
  z-index: 210;
  pointer-events: none;
  background-size: contain;
  background-repeat: no-repeat;
  background-position: center;
  border: none;
  image-rendering: auto;
  border-radius: 6px;
  opacity: 0;
  transition: opacity 0.4s ease;
}
.floor-plan-overlay.visible { opacity: 1; }

/* Indoor person markers */
:deep(.indoor-marker) {
  position: absolute;
  transform: translate(-50%, -50%);
  z-index: 5;
  pointer-events: auto;
  cursor: pointer;
}
:deep(.indoor-marker .avatar-marker) {
  width: 42px; height: 42px;
}
:deep(.indoor-marker .indoor-label) {
  position: absolute; top: calc(100% + 4px); left: 50%;
  transform: translateX(-50%);
  font-size: 12px; font-weight: 550; color: var(--text);
  background: var(--white); padding: 2px 8px; border-radius: 6px;
  box-shadow: 0 1px 4px rgba(0,0,0,0.1);
  white-space: nowrap;
  font-family: var(--font-cn);
}
:deep(.indoor-marker .indoor-radius) {
  position: absolute; top: 50%; left: 50%;
  width: 90px; height: 90px;
  transform: translate(-50%, -50%);
  border-radius: 50%;
  background: rgba(217,119,87,0.08);
  border: 1.5px solid rgba(217,119,87,0.25);
  z-index: -1;
}
:deep(.indoor-marker.device-type) {
  transform: translate(-11px, -11px);
  display: none;
}
:deep(.show-indoor-devices .indoor-marker.device-type) {
  display: block;
}
:deep(.indoor-marker .device-poi) {
  display: flex; align-items: center; gap: 4px; white-space: nowrap;
}
:deep(.indoor-marker .device-poi .dp-icon) {
  width: 22px; height: 22px; border-radius: 50%;
  background: #b0aaa0;
  display: flex; align-items: center; justify-content: center; flex-shrink: 0;
  box-shadow: 0 1px 3px rgba(0,0,0,0.15);
}
:deep(.indoor-marker .device-poi .dp-icon svg) { width: 12px; height: 12px; stroke: #fff; fill: none; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
:deep(.indoor-marker .device-poi .dp-name) { font-size: 11px; font-weight: 500; color: #7a7570; font-family: var(--font-cn), system-ui, sans-serif; }
:deep(.indoor-marker .device-poi.online .dp-icon) { background: #3d8c5c; }
:deep(.indoor-marker .device-poi.online .dp-name) { color: #3d8c5c; }
:deep(.indoor-marker .device-poi.alert .dp-icon) { background: #b84a4a; animation: pulse-alert 1.5s ease-in-out infinite; }
:deep(.indoor-marker .device-poi.alert .dp-name) { color: #b84a4a; }

@keyframes pulse-alert {
  0%, 100% { box-shadow: 0 0 0 0 rgba(220,60,60,0.4); }
  50% { box-shadow: 0 0 0 8px rgba(220,60,60,0); }
}

/* Indoor mode indicator pill */
.indoor-indicator {
  position: absolute; top: 16px; left: 50%; transform: translateX(-50%);
  background: var(--white); border-radius: 20px;
  padding: 6px 18px; box-shadow: var(--shadow-panel);
  font-size: 13px; font-weight: 550; color: var(--accent);
  display: flex; align-items: center; gap: 8px;
  z-index: 500;
  opacity: 0; pointer-events: none;
  transition: opacity 0.4s ease, transform 0.4s ease;
  transform: translateX(-50%) translateY(-8px);
}
.indoor-indicator.visible {
  opacity: 1; pointer-events: auto;
  transform: translateX(-50%) translateY(0);
}
.indoor-indicator .building-name { color: var(--text); }
.indoor-indicator .floor-label { color: var(--accent); font-family: var(--font-num); }

/* ============================================
   LEFT PANEL
   ============================================ */
.map-panel {
  position: absolute;
  top: 16px; left: 16px; bottom: 16px;
  width: var(--panel-w, 300px);
  background: var(--white);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-panel);
  display: flex; flex-direction: column;
  overflow: hidden;
  z-index: 500;
  transition: transform 0.3s var(--ease);
  animation: fadeIn 0.4s var(--ease) both;
}
.map-panel.collapsed { transform: translateX(calc(-1 * var(--panel-w, 300px) - 24px)); }

@keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }

.panel-toggle {
  position: absolute;
  top: 20px; left: calc(var(--panel-w, 300px) + 24px);
  width: 36px; height: 36px;
  background: var(--white); border: none;
  border-radius: var(--radius-sm);
  box-shadow: var(--shadow-panel);
  display: flex; align-items: center; justify-content: center;
  cursor: pointer; color: var(--text-2); z-index: 500;
  transition: all 0.3s var(--ease);
}
.panel-toggle:hover { color: var(--text); background: var(--surface); }
.panel-toggle .icon { width: 18px; height: 18px; transition: transform 0.3s var(--ease); }

/* Tabs */
.panel-tabs { display: flex; flex-shrink: 0; }
.panel-tab {
  flex: 1; padding: 14px 0; font-size: 14px; font-weight: 450;
  color: var(--text-3); text-align: center; cursor: pointer;
  border: none; background: none; position: relative;
  transition: color var(--duration) var(--ease); font-family: var(--font-cn);
}
.panel-tab:hover { color: var(--text-2); }
.panel-tab.active { color: var(--text); font-weight: 600; }
.panel-tab.active::after {
  content: ''; position: absolute; bottom: -1px; left: 24px; right: 24px;
  height: 2px; background: var(--text); border-radius: 1px;
}

/* Filter */
.panel-filter {
  padding: 16px; border-bottom: 1px solid var(--border-light); flex-shrink: 0;
}
.filter-toggle-btn {
  display: flex; align-items: center; gap: 6px;
  font-size: 13px; font-weight: 550; color: var(--text);
  cursor: pointer; background: none; border: none; font-family: var(--font-cn); padding: 0; width: 100%;
}
.filter-toggle-btn .icon { color: var(--accent); }
.filter-toggle-btn .chevron {
  color: var(--text-3);
  transition: transform var(--duration) var(--ease); margin-left: auto;
}
.filter-toggle-btn.open .chevron { transform: rotate(180deg); }
.filter-fields {
  margin-top: 12px; display: flex; flex-direction: column; gap: 10px;
  overflow: hidden; max-height: 0; transition: max-height 0.3s var(--ease);
}
.filter-fields.open { max-height: 300px; }

.filter-input {
  width: 100%; height: 36px; padding: 0 12px;
  border: 1px solid var(--border); border-radius: var(--radius-sm);
  font-size: 14px; font-family: var(--font-cn);
  color: var(--text); background: var(--bg); outline: none;
  transition: border-color var(--duration) var(--ease);
}
.filter-input:focus { border-color: var(--text-3); }
.filter-input::placeholder { color: var(--text-3); }
.filter-input-wrap { position: relative; }
.filter-input-wrap .search-icon {
  position: absolute; right: 10px; top: 50%; transform: translateY(-50%);
  color: var(--text-3); pointer-events: none;
}
.filter-row { display: flex; gap: 8px; }
.filter-row :deep(.nf-select) { flex: 1; }
.filter-actions { display: flex; gap: 8px; margin-top: 2px; }
.filter-btn {
  flex: 1; height: 34px; border: none; border-radius: var(--radius-sm);
  font-size: 13px; font-family: var(--font-cn); font-weight: 500; cursor: pointer;
  transition: all var(--duration) var(--ease);
}
.filter-btn-primary { background: var(--black); color: var(--bg); }
.filter-btn-primary:hover { opacity: 0.85; }
.filter-btn-secondary { background: var(--surface); color: var(--text-2); border: 1px solid var(--border); }
.filter-btn-secondary:hover { background: var(--surface-hover); }

/* List */
.panel-list { flex: 1; overflow-y: auto; }
.list-header {
  display: flex; align-items: center; justify-content: space-between;
  padding: 14px 16px 8px; position: sticky; top: 0; background: var(--white); z-index: 5;
}
.list-title { font-size: 13px; font-weight: 600; color: var(--text); display: flex; align-items: center; gap: 6px; }
.list-count {
  font-size: 12px; color: var(--text-3); font-family: var(--font-num);
  background: var(--surface); padding: 2px 8px; border-radius: 10px;
}
.dept-group { margin-bottom: 4px; }
.dept-header {
  display: flex; align-items: center; gap: 8px;
  padding: 10px 16px 6px; font-size: 12px; font-weight: 600;
  color: var(--text-3); letter-spacing: 0.3px; cursor: pointer;
}
.dept-header .chevron { transition: transform var(--duration) var(--ease); }
.dept-header.collapsed .chevron { transform: rotate(-90deg); }

.person-item {
  display: flex; align-items: center; gap: 12px;
  padding: 10px 16px; cursor: pointer;
  transition: background var(--duration) var(--ease);
}
.person-item:hover { background: var(--surface-hover); }
.person-item.active { background: var(--accent-bg); }
.person-avatar {
  width: 40px; height: 40px; border-radius: 50%;
  background: var(--card-bg); display: flex; align-items: center; justify-content: center;
  font-size: 15px; font-weight: 600; color: var(--text-2); flex-shrink: 0; position: relative;
}
.person-avatar .online-dot {
  position: absolute; bottom: 1px; right: 1px; width: 10px; height: 10px;
  border-radius: 50%; background: var(--success); border: 2px solid var(--white);
}
.person-avatar .offline-dot {
  position: absolute; bottom: 1px; right: 1px; width: 10px; height: 10px;
  border-radius: 50%; background: var(--text-3); border: 2px solid var(--white);
}
.person-info { flex: 1; min-width: 0; }
.person-name { font-size: 14px; font-weight: 500; color: var(--text); }
.person-location { font-size: 12px; color: var(--text-3); margin-top: 1px; }

.device-item {
  display: flex; align-items: center; gap: 12px;
  padding: 10px 16px; cursor: pointer; transition: background var(--duration) var(--ease);
}
.device-item:hover { background: var(--surface-hover); }
.device-icon-wrap {
  width: 36px; height: 36px; border-radius: var(--radius-sm);
  background: var(--surface); display: flex; align-items: center; justify-content: center; flex-shrink: 0;
}
.device-icon-wrap .icon { color: var(--text-2); }
.device-icon-wrap.online .icon { color: var(--success); }
.device-icon-wrap.offline .icon { color: var(--text-3); }
.device-icon-wrap.alert .icon { color: var(--danger); }
.device-info { flex: 1; min-width: 0; }
.device-name { font-size: 14px; font-weight: 500; color: var(--text); }
.device-id { font-size: 12px; color: var(--text-3); font-family: var(--font-num); }
.device-status { font-size: 11px; font-weight: 500; padding: 2px 8px; border-radius: 8px; }
.device-status.online { color: var(--success); background: var(--success-bg); }
.device-status.offline { color: var(--text-3); background: var(--surface); }
.device-status.alert { color: var(--danger); background: var(--danger-bg); }

/* ============================================
   MAP OVERLAY CONTROLS
   ============================================ */
.map-controls {
  position: absolute; bottom: 24px; right: 84px;
  display: flex; flex-direction: column; gap: 2px; z-index: 500;
}
.map-ctrl-btn {
  width: 38px; height: 38px; background: var(--white); border: none;
  display: flex; align-items: center; justify-content: center;
  cursor: pointer; color: var(--text-2); transition: all var(--duration) var(--ease);
}
.map-ctrl-btn:first-child { border-radius: var(--radius-sm) var(--radius-sm) 0 0; }
.map-ctrl-btn:last-child { border-radius: 0 0 var(--radius-sm) var(--radius-sm); }
.map-ctrl-btn:hover { color: var(--text); background: var(--surface); }
.map-ctrl-divider { height: 1px; background: var(--border); margin: 0 6px; }

.map-locate-btn {
  position: absolute; bottom: 70px; right: 84px;
  width: 38px; height: 38px; background: var(--white); border: none;
  border-radius: var(--radius-sm); box-shadow: var(--shadow-sm);
  display: flex; align-items: center; justify-content: center;
  cursor: pointer; color: var(--text-2); z-index: 500;
  transition: all var(--duration) var(--ease);
}
.map-locate-btn:hover { color: var(--accent); background: var(--surface); }

/* Floor selector */
.floor-selector {
  position: absolute; bottom: 24px; right: 24px;
  z-index: 500; display: flex; flex-direction: column; align-items: center; gap: 8px;
  opacity: 0; pointer-events: none; transition: opacity 0.3s ease;
}
.floor-selector.visible { opacity: 1; pointer-events: auto; }
.floor-btn {
  width: 44px; height: 44px; border-radius: 50%;
  background: var(--white); border: none; box-shadow: var(--shadow-panel);
  display: flex; align-items: center; justify-content: center;
  cursor: pointer; font-size: 13px; font-family: var(--font-num); font-weight: 600;
  color: var(--text-2); transition: all var(--duration) var(--ease);
}
.floor-btn:hover { background: var(--surface); color: var(--text); }
.floor-btn.active { background: var(--black); color: var(--bg); }
.floor-list {
  display: flex; flex-direction: column; gap: 4px;
  background: var(--white); border-radius: var(--radius-md);
  padding: 6px; box-shadow: var(--shadow-panel);
  opacity: 0; transform: translateY(8px); pointer-events: none;
  transition: all 0.25s var(--ease);
}
.floor-list.open { opacity: 1; transform: translateY(0); pointer-events: auto; }
.floor-list-btn {
  width: 38px; height: 34px; border: none; background: none;
  border-radius: var(--radius-sm); font-size: 13px; font-family: var(--font-num);
  font-weight: 500; color: var(--text-2); cursor: pointer;
  transition: all var(--duration) var(--ease);
}
.floor-list-btn:hover { background: var(--surface-hover); color: var(--text); }
.floor-list-btn.active { background: var(--accent-bg); color: var(--accent); font-weight: 600; }

/* ============================================
   CUSTOM AMAP MARKERS (need :deep for AMap-injected DOM)
   ============================================ */
:deep(.avatar-marker) {
  width: 42px; height: 42px; border-radius: 50%;
  border: 2.5px solid #fff; background: #eae7de;
  display: flex; align-items: center; justify-content: center;
  font-size: 15px; font-weight: 600; color: #5f5e5a;
  font-family: "Heiti SC", "PingFang SC", sans-serif;
  box-shadow: 0 2px 8px rgba(0,0,0,0.18);
  position: relative; cursor: pointer;
}
:deep(.avatar-marker.offline) { opacity: 0.5; }
:deep(.avatar-marker .marker-online) {
  position: absolute; bottom: 0; right: 0;
  width: 10px; height: 10px; border-radius: 50%;
  background: #3d8c5c; border: 2px solid #fff;
}
:deep(.avatar-marker .marker-offline) {
  position: absolute; bottom: 0; right: 0;
  width: 10px; height: 10px; border-radius: 50%;
  background: #9c9a93; border: 2px solid #fff;
}

/* POI-style outdoor device marker */
:deep(.device-marker) {
  display: flex; align-items: center; gap: 4px;
  cursor: pointer; white-space: nowrap;
}
:deep(.device-marker .dm-icon) {
  width: 24px; height: 24px; border-radius: 50%;
  background: #b0aaa0;
  display: flex; align-items: center; justify-content: center;
  flex-shrink: 0; box-shadow: 0 1px 3px rgba(0,0,0,0.15);
}
:deep(.device-marker .dm-icon svg) { width: 13px; height: 13px; stroke: #fff; fill: none; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
:deep(.device-marker .dm-label) {
  font-size: 12px; font-weight: 500; color: #7a7570;
  font-family: var(--font-cn), system-ui, sans-serif;
}
:deep(.device-marker.online .dm-icon) { background: #3d8c5c; }
:deep(.device-marker.online .dm-label) { color: #3d8c5c; }
:deep(.device-marker.alert .dm-icon) { background: #b84a4a; animation: pulse-border 2s ease-out infinite; }
:deep(.device-marker.alert .dm-label) { color: #b84a4a; }

@keyframes pulse-border {
  0% { box-shadow: 0 0 0 0 rgba(184,74,74,0.4); }
  100% { box-shadow: 0 0 0 8px rgba(184,74,74,0); }
}

/* AMap InfoWindow override */
:deep(.amap-info-content) {
  border-radius: 10px !important;
  padding: 12px 16px !important;
  font-family: "Heiti SC", "PingFang SC", sans-serif !important;
}
:deep(.popup-name) { font-size: 14px; font-weight: 600; color: #191919; }
:deep(.popup-sub) { font-size: 12px; color: #9c9a93; margin-top: 2px; }
:deep(.popup-status) { font-size: 11px; margin-top: 4px; padding: 2px 8px; border-radius: 8px; display: inline-block; }

/* ============================================
   MAP SEARCH BOX
   ============================================ */
.map-search {
  position: absolute; top: 16px; left: 50%; transform: translateX(-50%);
  z-index: 600; width: 360px;
}
.map-search-input-wrap {
  position: relative;
}
.map-search-input {
  width: 100%; height: 42px; padding: 0 42px 0 16px;
  border: none; border-radius: var(--radius-md);
  font-size: 14px; font-family: var(--font-cn);
  color: var(--text); background: var(--white);
  box-shadow: var(--shadow-panel);
  outline: none;
}
.map-search-input::placeholder { color: var(--text-3); }
.map-search-input:focus { box-shadow: var(--shadow-panel), 0 0 0 2px rgba(217,119,87,0.2); }
.map-search-icon {
  position: absolute; right: 14px; top: 50%; transform: translateY(-50%);
  color: var(--text-3); pointer-events: none;
}
.map-search-results {
  margin-top: 4px; background: var(--white);
  border-radius: var(--radius-md); box-shadow: var(--shadow-panel);
  max-height: 0; overflow: hidden;
  transition: max-height 0.25s cubic-bezier(0.25,0.1,0.25,1);
}
.map-search-results.open { max-height: 280px; overflow-y: auto; }
.map-search-item {
  display: flex; align-items: center; gap: 10px;
  padding: 10px 16px; cursor: pointer;
  border-bottom: 1px solid var(--border-light);
  transition: background 200ms cubic-bezier(0.25,0.1,0.25,1);
}
.map-search-item:last-child { border-bottom: none; }
.map-search-item:hover { background: var(--surface-hover); }
.map-search-item .search-poi-icon {
  width: 30px; height: 30px; border-radius: 8px;
  background: rgba(217,119,87,0.07); color: var(--accent);
  display: flex; align-items: center; justify-content: center; flex-shrink: 0;
}
.map-search-item .search-poi-name { font-size: 14px; font-weight: 500; color: var(--text); }
.map-search-item .search-poi-addr { font-size: 12px; color: var(--text-3); margin-top: 1px; }

/* ============================================
   SCROLLBAR
   ============================================ */
::-webkit-scrollbar { width: 5px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: var(--border); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: var(--text-3); }

/* Num font */
.num { font-family: var(--font-num); }
</style>

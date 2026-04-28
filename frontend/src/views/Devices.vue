<template>
  <div class="devices-page">
    <div class="page-header">
      <h1 class="page-title">设备列表</h1>
      <button class="btn-primary" @click="openDialog()">
        <Plus :size="16" />
        新增设备
      </button>
    </div>

    <!-- Type Tabs -->
    <div class="type-tabs">
      <button
        v-for="type in DEVICE_TYPES"
        :key="type"
        class="type-tab"
        :class="{ active: activeTypeFilter === type }"
        @click="filterByType(type)"
      >
        {{ type }}<span class="tab-count num">{{ getTypeCount(type) }}</span>
      </button>
    </div>

    <!-- System Filter + Source Filter -->
    <div class="filter-bar">
      <NfSelect
        v-if="systemOptions.length > 1"
        v-model="filterSystem"
        :options="systemOptions"
        placeholder="全部系统"
        compact
      />
      <NfSelect
        v-model="filterSource"
        :options="SOURCE_OPTIONS"
        placeholder="全部来源"
        compact
      />
    </div>

    <!-- Data Table -->
    <div>
      <div class="table-header">
        <span>序号</span>
        <span>设备名称</span>
        <span>设备类型</span>
        <span>产品型号</span>
        <span>品牌</span>
        <span>来源</span>
        <span>能力</span>
        <span>状态</span>
        <span>位置描述</span>
        <span style="text-align:right">操作</span>
      </div>
      <div v-if="filteredDevices.length === 0" class="empty-state">
        <HardDrive :size="48" style="opacity:0.4;margin-bottom:16px" />
        <p>暂无设备数据</p>
      </div>
      <div v-else>
        <div
          v-for="(d, i) in filteredDevices"
          :key="d.id"
          class="table-row"
        >
          <div class="table-cell num-col">{{ i + 1 }}</div>
          <div class="table-cell name-col">{{ d.name }}</div>
          <div class="table-cell type-col">{{ d.type }}</div>
          <div class="table-cell" style="color:var(--text-2)">{{ d.product_model || '\u2014' }}</div>
          <div class="table-cell" style="color:var(--text-2)">{{ d.product_brand || '\u2014' }}</div>
          <div class="table-cell src-col">
            <span v-if="d.source === 'driver_managed'" class="src-badge src-driver" title="网关驱动管理">
              <Cpu :size="12" /> 网关
            </span>
            <span v-else class="src-badge src-manual" title="手动添加">
              <Pencil :size="12" /> 手动
            </span>
          </div>
          <div class="table-cell cap-col">
            <template v-if="getDeviceCaps(d).length">
              <span
                v-for="code in getDeviceCaps(d)"
                :key="code"
                class="cap-chip"
                :class="'cap-grp-' + getCapGroup(code)"
              >{{ getCapName(code) }}</span>
            </template>
            <span v-else class="muted">—</span>
          </div>
          <div class="table-cell">
            <span class="status-badge" :class="d.status">{{ STATUS_LABELS[d.status] || d.status }}</span>
          </div>
          <div class="table-cell" style="color:var(--text-2)">{{ d.location_desc || '\u2014' }}</div>
          <div class="table-cell table-actions">
            <button class="action-link" @click="openDetail(d)">查看详情</button>
            <button class="action-link" @click="openDialog(d)">编辑信息</button>
            <button class="action-link" @click="openLocationModal(d.id)">设备定位</button>
            <button class="action-link danger" @click="confirmDelete(d)">删除</button>
          </div>
        </div>
      </div>
    </div>

    <!-- Pagination -->
    <div class="pagination" v-if="filteredDevices.length > 0">
      <span class="pagination-info">共计 <span class="num">{{ filteredDevices.length }}</span> 条</span>
    </div>

    <!-- Dialog: Create/Edit Device -->
    <div class="dialog-mask" v-if="dialogVisible" @click.self="dialogVisible = false">
      <div class="dialog">
        <div class="dialog-header">
          <h3>{{ editingDevice ? '编辑信息' : '新增设备' }}</h3>
          <button class="btn-icon" @click="dialogVisible = false"><X :size="18" /></button>
        </div>
        <form @submit.prevent="handleSave" class="dialog-body">
          <div class="form-row">
            <label>设备名称</label>
            <input v-model="form.name" class="form-input" placeholder="输入设备名称" />
          </div>
          <div class="form-row">
            <label>设备类型</label>
            <NfSelect v-model="form.type" :options="deviceTypeOptions" @update:modelValue="onDeviceTypeChange" />
          </div>
          <div class="form-row">
            <label>产品型号 <span style="font-weight:400;color:var(--text-3)">（来自产品类型库）</span></label>
            <NfSelect v-model="form.product_type_id" :options="filteredProductModelOptions" placeholder="— 请选择 —" />
          </div>
          <div class="form-row">
            <label>状态</label>
            <NfSelect v-model="form.status" :options="statusOptions" />
          </div>
          <div class="form-row">
            <label>位置描述 <span style="font-weight:400;color:var(--text-3)">（可通过设备定位自动填充）</span></label>
            <input v-model="form.location_desc" class="form-input" placeholder="如：公司大楼 · 1层" />
          </div>
          <div class="dialog-footer">
            <button type="button" class="btn-secondary" @click="dialogVisible = false">取消</button>
            <button type="submit" class="btn-primary" :disabled="saving">{{ saving ? '提交中...' : '提交' }}</button>
          </div>
          <div class="form-error" v-if="formError">{{ formError }}</div>
        </form>
      </div>
    </div>

    <!-- Delete Confirm -->
    <NfConfirm
      v-model:visible="deleteConfirmVisible"
      title="确认删除"
      :message="`确定要删除设备「${deletingDevice?.name}」吗？`"
      confirm-text="确定删除"
      @confirm="doDelete"
    />

    <!-- Device Detail Drawer -->
    <DeviceDetailDrawer
      v-model:visible="detailDrawerVisible"
      :device="detailDevice"
      :areas="cachedAreas"
      :systems="projectStore.systems"
      @edit="openDialog"
    />

    <!-- Fullscreen Location Modal -->
    <Teleport to="body">
      <div class="location-modal" v-if="locationModalVisible">
        <div class="location-header">
          <button class="location-close" @click="closeLocationModal"><X :size="20" /></button>
          <span class="location-title">设备定位 — {{ locDevice?.name }}</span>
          <div class="location-hint">
            <Crosshair :size="14" />
            <span>点击地图或图纸放置设备位置</span>
          </div>
          <div style="width:32px"></div>
        </div>
        <div class="location-map-wrap">
          <div ref="locationMapEl" class="location-map-container"></div>
          <div ref="locFogEl" class="loc-fog"></div>
          <div ref="locFloorPlanEl" class="loc-floor-plan"></div>
          <div ref="locBoundaryEl" class="loc-boundary"></div>
          <div ref="locMarkerLayerEl" class="loc-marker-layer"></div>

          <!-- Floor selector -->
          <div class="loc-floor-selector" v-show="locIndoorMode">
            <span class="building-name">{{ locActiveArea?.name }}</span>
            <span class="floor-sep">&middot;</span>
            <select class="loc-floor-select" :value="locActiveFloor?.id" @change="onLocFloorChange(Number($event.target.value))">
              <option v-for="f in locActiveArea?.floors || []" :key="f.id" :value="f.id">{{ f.name }}</option>
            </select>
          </div>

          <!-- Confirm bar -->
          <div class="loc-confirm-bar" v-show="placementPos || placementIndoor">
            <div class="loc-coords">{{ locCoordsText }}</div>
            <button class="btn-secondary" @click="clearPlacement">清除</button>
            <button class="btn-primary" @click="confirmLocationSave">
              <Check :size="16" />
              定位位置
            </button>
          </div>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick, watch } from 'vue'
import { api } from '../api'
import { Plus, X, HardDrive, Crosshair, Check, Cpu, Pencil } from 'lucide-vue-next'
import NfSelect from '../components/NfSelect.vue'
import NfConfirm from '../components/NfConfirm.vue'
import DeviceDetailDrawer from '../components/DeviceDetailDrawer.vue'
import { useProjectStore } from '../stores/project'
import { metersPointToImgPct } from '../utils/coords'

const projectStore = useProjectStore()

const DEVICE_TYPES = ['全部', '信道机', '近端机', '远端机', '对讲机', '智能座充']
const STATUS_LABELS = { online: '在线', offline: '离线', alert: '告警' }

const deviceTypeOptions = [
  { value: '信道机', label: '信道机' },
  { value: '近端机', label: '近端机' },
  { value: '远端机', label: '远端机' },
  { value: '对讲机', label: '对讲机' },
  { value: '智能座充', label: '智能座充' },
]

const statusOptions = [
  { value: 'online', label: '在线' },
  { value: 'offline', label: '离线' },
  { value: 'alert', label: '告警' },
]

// Data state
const allDevices = ref([])
const activeTypeFilter = ref('全部')
const filterSystem = ref('')
const filterSource = ref('')
const capDict = ref([])

const SOURCE_OPTIONS = [
  { value: '', label: '全部来源' },
  { value: 'driver_managed', label: '网关驱动管理' },
  { value: 'manual_managed', label: '手动添加' },
]

function getCapName(code) {
  const cap = capDict.value.find(c => c.code === code)
  return cap ? cap.name : code
}
function getCapGroup(code) {
  const cap = capDict.value.find(c => c.code === code)
  return cap ? cap.group : 'source'
}
function getDeviceCaps(d) {
  if (!d.product_type_id) return []
  const pt = (cachedProductTypes.value || []).find(p => p.id === d.product_type_id)
  return (pt && Array.isArray(pt.capabilities)) ? pt.capabilities : []
}

const systemOptions = computed(() => [
  { value: '', label: '全部系统' },
  ...projectStore.systems.map(s => ({ value: s.id, label: s.name }))
])

const cachedAreas = ref([])
const cachedProductTypes = ref([])

const filteredDevices = computed(() => {
  let list = allDevices.value
  if (activeTypeFilter.value !== '全部') {
    list = list.filter(d => d.type === activeTypeFilter.value)
  }
  if (filterSource.value) {
    list = list.filter(d => d.source === filterSource.value)
  }
  return list
})

function getTypeCount(type) {
  if (type === '全部') return allDevices.value.length
  return allDevices.value.filter(d => d.type === type).length
}

function filterByType(type) {
  activeTypeFilter.value = type
}

// Dialog state
const dialogVisible = ref(false)
const editingDevice = ref(null)
const saving = ref(false)
const formError = ref('')
const form = ref({
  name: '',
  type: '信道机',
  product_type_id: '',
  status: 'offline',
  location_desc: '',
})

const filteredProductModelOptions = computed(() => {
  const filtered = cachedProductTypes.value.filter(p => p.product_type === form.value.type)
  return [
    { value: '', label: '— 请选择 —' },
    ...filtered.map(p => ({ value: p.id, label: p.model || p.name })),
  ]
})

function onDeviceTypeChange() {
  const filtered = cachedProductTypes.value.filter(p => p.product_type === form.value.type)
  if (filtered.length === 1) {
    form.value.product_type_id = filtered[0].id
  } else {
    form.value.product_type_id = ''
  }
}

// Load data
async function loadDevices() {
  const params = new URLSearchParams()
  if (projectStore.currentProjectId) params.append('project_id', projectStore.currentProjectId)
  if (filterSystem.value) params.append('system_id', filterSystem.value)
  const qs = params.toString()
  allDevices.value = await api.get('/api/devices' + (qs ? '?' + qs : ''))
}

watch(filterSystem, () => { loadDevices() })
watch(() => projectStore.currentProjectId, () => { filterSystem.value = ''; loadDevices() })

async function loadAreas() {
  const qs = projectStore.currentProjectId ? '?project_id=' + projectStore.currentProjectId : ''
  cachedAreas.value = await api.get('/api/areas' + qs)
}

async function loadProductTypes() {
  cachedProductTypes.value = await api.get('/api/product-types')
}

function openDialog(device = null) {
  editingDevice.value = device
  formError.value = ''
  if (device) {
    form.value = {
      name: device.name,
      type: device.type,
      product_type_id: device.product_type_id || '',
      status: device.status,
      location_desc: device.location_desc || '',
    }
  } else {
    form.value = {
      name: '',
      type: '信道机',
      product_type_id: '',
      status: 'offline',
      location_desc: '',
    }
    // Auto-select product model if only one matches
    nextTick(() => onDeviceTypeChange())
  }
  dialogVisible.value = true
}

async function handleSave() {
  formError.value = ''
  const name = form.value.name.trim()
  if (!name) {
    formError.value = '请输入设备名称'
    return
  }

  saving.value = true
  try {
    const payload = {
      name,
      type: form.value.type,
      status: form.value.status,
      location_desc: form.value.location_desc.trim() || null,
      product_type_id: form.value.product_type_id ? parseInt(form.value.product_type_id) : null,
    }

    if (editingDevice.value) {
      await api.put(`/api/devices/${editingDevice.value.id}`, payload)
    } else {
      if (projectStore.currentProjectId) payload.project_id = projectStore.currentProjectId
      await api.post('/api/devices', payload)
    }
    dialogVisible.value = false
    loadDevices()
  } catch (e) {
    formError.value = e.message || '操作失败'
  } finally {
    saving.value = false
  }
}

// Detail drawer
const detailDrawerVisible = ref(false)
const detailDevice = ref(null)

function openDetail(device) {
  detailDevice.value = device
  detailDrawerVisible.value = true
}

// Delete
const deleteConfirmVisible = ref(false)
const deletingDevice = ref(null)

function confirmDelete(device) {
  deletingDevice.value = device
  deleteConfirmVisible.value = true
}

async function doDelete() {
  if (!deletingDevice.value) return
  try {
    await api.delete(`/api/devices/${deletingDevice.value.id}`)
    loadDevices()
  } catch (e) {
    formError.value = e.message || '删除失败'
  }
  deletingDevice.value = null
}

// ===================================================================
// DEVICE LOCATION MODAL — AMap + Indoor Floor Plan Positioning
// ===================================================================

const locationModalVisible = ref(false)
const locationMapEl = ref(null)
const locFogEl = ref(null)
const locFloorPlanEl = ref(null)
const locBoundaryEl = ref(null)
const locMarkerLayerEl = ref(null)

const locDevice = ref(null)
const locIndoorMode = ref(false)
const locActiveArea = ref(null)
const locActiveFloor = ref(null)
let locIndoorClickExit = false

// Placement state
const placementPos = ref(null)      // { lng, lat } for outdoor
const placementIndoor = ref(null)   // { areaId, floorId, x, y } for indoor
let placementMarker = null           // AMap.Marker for outdoor
let indoorPlacementEl = null         // DOM element for indoor marker
let locMap = null

const locCoordsText = computed(() => {
  if (placementIndoor.value) {
    const area = cachedAreas.value.find(a => a.id === placementIndoor.value.areaId)
    const floor = area?.floors?.find(f => f.id === placementIndoor.value.floorId)
    return `${area?.name || ''} \u00b7 ${floor?.name || ''} (${placementIndoor.value.x.toFixed(1)}%, ${placementIndoor.value.y.toFixed(1)}%)`
  } else if (placementPos.value) {
    return `${placementPos.value.lng.toFixed(6)}, ${placementPos.value.lat.toFixed(6)}`
  }
  return ''
})

function escHtml(s) {
  if (!s) return ''
  return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')
}

function openLocationModal(deviceId) {
  const device = allDevices.value.find(d => d.id === deviceId)
  if (!device) return
  locDevice.value = device

  // Reset state
  locIndoorMode.value = false
  locActiveArea.value = null
  locActiveFloor.value = null
  placementPos.value = null
  placementIndoor.value = null

  locationModalVisible.value = true

  // Init map after DOM is visible
  nextTick(() => {
    setTimeout(() => initLocationMap(), 50)
  })
}

function closeLocationModal() {
  locationModalVisible.value = false
  // Cleanup
  if (placementMarker) { placementMarker.setMap(null); placementMarker = null }
  if (indoorPlacementEl) { indoorPlacementEl.remove(); indoorPlacementEl = null }
  if (locFloorPlanEl.value) {
    locFloorPlanEl.value.classList.remove('visible')
    locFloorPlanEl.value.style.clipPath = ''
  }
  if (locBoundaryEl.value) {
    locBoundaryEl.value.classList.remove('visible', 'has-polygon')
    locBoundaryEl.value.innerHTML = ''
  }
  if (locFogEl.value) locFogEl.value.classList.remove('visible')
  if (locMarkerLayerEl.value) locMarkerLayerEl.value.innerHTML = ''
  if (locMap) { locMap.destroy(); locMap = null }
}

function initLocationMap() {
  const device = locDevice.value
  let center = [121.3775, 31.2785]
  let zoom = 15

  if (device.pos) {
    center = device.pos
    zoom = device.area_id ? 18 : 16
  } else if (cachedAreas.value.length > 0 && cachedAreas.value[0].center) {
    center = cachedAreas.value[0].center
  }

  locMap = new AMap.Map(locationMapEl.value, {
    center, zoom,
    viewMode: '2D',
    resizeEnable: true,
    zooms: [3, 26],
  })

  // Show boundary polygons for all areas
  cachedAreas.value.forEach(area => {
    if (area.boundaryPolygon && area.boundaryPolygon.length >= 3) {
      new AMap.Polygon({
        path: area.boundaryPolygon.map(p => new AMap.LngLat(p[0], p[1])),
        fillColor: '#508CFF', fillOpacity: 0.08,
        strokeColor: '#508CFF', strokeWeight: 2, strokeOpacity: 0.5,
        map: locMap, zIndex: 30, bubble: true,
      })
      new AMap.Text({
        text: area.name,
        position: new AMap.LngLat(area.center[0], area.center[1]),
        style: {
          'font-size': '12px', 'font-weight': '500', color: '#508CFF',
          background: 'rgba(255,255,255,0.85)', padding: '2px 8px',
          'border-radius': '4px', border: 'none',
          'box-shadow': '0 1px 3px rgba(0,0,0,0.1)',
        },
        map: locMap, zIndex: 31,
      })
    }
  })

  // If device has existing outdoor position (but no indoor), show outdoor marker
  if (device.pos && !device.area_id) {
    placementPos.value = { lng: device.pos[0], lat: device.pos[1] }
    addOutdoorMarker(device.pos[0], device.pos[1])
  }

  // Map click -> placement (outdoor or indoor)
  locMap.on('click', (e) => {
    if (locIndoorMode.value) {
      if (handleIndoorMapClick(e)) return
      // Click was outside indoor area -> exit indoor, place outdoor marker
      locIndoorClickExit = true
      exitLocIndoor()
      setTimeout(() => { locIndoorClickExit = false }, 500)
    }
    clearPlacement()
    placementPos.value = { lng: e.lnglat.getLng(), lat: e.lnglat.getLat() }
    placementIndoor.value = null
    addOutdoorMarker(placementPos.value.lng, placementPos.value.lat)
  })

  // Auto indoor detection on zoom
  locMap.on('zoomchange', checkLocIndoor)
  locMap.on('mapmove', () => {
    syncLocOverlays()
    checkLocIndoor()
  })
  locMap.on('zoomchange', syncLocOverlays)

  // If device already has indoor position, enter indoor
  if (device.area_id && device.indoorPos) {
    const area = cachedAreas.value.find(a => a.id === device.area_id)
    if (area) {
      setTimeout(() => {
        enterLocIndoor(area, device.floor_id)
        placementIndoor.value = {
          areaId: device.area_id,
          floorId: device.floor_id,
          x: device.indoorPos[0],
          y: device.indoorPos[1],
        }
        showIndoorPlacementMarker()
      }, 300)
    }
  }
}

// Outdoor marker
function addOutdoorMarker(lng, lat) {
  if (placementMarker) placementMarker.setMap(null)
  placementMarker = new AMap.Marker({
    position: new AMap.LngLat(lng, lat),
    map: locMap,
    anchor: 'bottom-center',
    content: `<div style="filter:drop-shadow(0 2px 4px rgba(0,0,0,0.25))">
      <svg width="36" height="48" viewBox="0 0 36 48">
        <path d="M18 0C8.06 0 0 8.06 0 18c0 13.5 18 30 18 30s18-16.5 18-30C36 8.06 27.94 0 18 0z" fill="#3b82f6"/>
        <circle cx="18" cy="18" r="8" fill="#fff"/>
      </svg>
    </div>`,
  })
}

// Indoor logic
function checkLocIndoor() {
  if (!locMap || locIndoorClickExit) return
  const zoom = locMap.getZoom()
  const center = locMap.getCenter()

  if (zoom >= 17) {
    const area = cachedAreas.value.find(a => {
      if (!a.bounds) return false
      const { sw, ne } = a.bounds
      return center.getLng() >= sw[0] && center.getLng() <= ne[0] &&
             center.getLat() >= sw[1] && center.getLat() <= ne[1]
    })
    if (area && (!locIndoorMode.value || locActiveArea.value?.id !== area.id)) {
      enterLocIndoor(area)
    }
  } else if (locIndoorMode.value) {
    exitLocIndoor()
  }
}

function enterLocIndoor(area, targetFloorId) {
  locIndoorMode.value = true
  locActiveArea.value = area

  const floors = area.floors || []
  if (floors.length === 0) return

  let floor
  if (targetFloorId) {
    floor = floors.find(f => f.id === targetFloorId) || floors[0]
  } else {
    floor = floors[0]
  }
  locActiveFloor.value = floor

  // Show fog
  locFogEl.value.classList.add('visible')

  // Load floor plan image
  if (floor.hasFloorPlan) {
    locFloorPlanEl.value.style.backgroundImage = `url("/api/floors/${floor.id}/image")`

    const poly = floor.rulerData?.cropPolygon
    const iw = floor.rulerData?._imgW
    const ih = floor.rulerData?._imgH
    if (poly && poly.length >= 3 && iw && ih) {
      const clipPts = poly.map(p => `${(p.x / iw * 100).toFixed(2)}% ${(p.y / ih * 100).toFixed(2)}%`).join(', ')
      locFloorPlanEl.value.style.clipPath = `polygon(${clipPts})`
      locFloorPlanEl.value.classList.add('has-polygon')
      locBoundaryEl.value.classList.add('has-polygon')
      const pts = poly.map(p => `${p.x},${p.y}`).join(' ')
      locBoundaryEl.value.innerHTML = `<svg viewBox="0 0 ${iw} ${ih}" preserveAspectRatio="none"><polygon points="${pts}" fill="none" stroke="rgba(80,140,255,0.6)" stroke-width="${Math.max(iw, ih) * 0.006}" stroke-linejoin="round"/></svg>`
    } else {
      locFloorPlanEl.value.style.clipPath = ''
      locFloorPlanEl.value.classList.remove('has-polygon')
      locBoundaryEl.value.classList.remove('has-polygon')
      locBoundaryEl.value.innerHTML = ''
    }
  } else {
    locFloorPlanEl.value.style.backgroundImage = ''
    locFloorPlanEl.value.style.clipPath = ''
    locBoundaryEl.value.classList.remove('has-polygon')
    locBoundaryEl.value.innerHTML = ''
  }

  positionLocFloorPlan()
  locFloorPlanEl.value.classList.add('visible')
  locBoundaryEl.value.classList.add('visible')

  // Crosshair cursor on map when in indoor mode
  locationMapEl.value.style.cursor = 'crosshair'

  // Show existing indoor marker if matches this area
  if (placementIndoor.value && placementIndoor.value.areaId === area.id && placementIndoor.value.floorId === floor.id) {
    showIndoorPlacementMarker()
  }
}

function exitLocIndoor() {
  locIndoorMode.value = false
  locActiveArea.value = null
  locActiveFloor.value = null

  locFogEl.value.classList.remove('visible')
  locFloorPlanEl.value.classList.remove('visible')
  locFloorPlanEl.value.style.clipPath = ''
  locBoundaryEl.value.classList.remove('visible', 'has-polygon')
  locationMapEl.value.style.cursor = ''
  locBoundaryEl.value.innerHTML = ''
  locMarkerLayerEl.value.innerHTML = ''

  if (indoorPlacementEl) { indoorPlacementEl.remove(); indoorPlacementEl = null }
}

function onLocFloorChange(floorId) {
  if (!locActiveArea.value) return
  if (indoorPlacementEl) { indoorPlacementEl.remove(); indoorPlacementEl = null }

  const floor = locActiveArea.value.floors.find(f => f.id === floorId)
  if (!floor) return
  locActiveFloor.value = floor

  // Update floor plan
  if (floor.hasFloorPlan) {
    locFloorPlanEl.value.style.backgroundImage = `url("/api/floors/${floor.id}/image")`
    const poly = floor.rulerData?.cropPolygon
    const iw = floor.rulerData?._imgW
    const ih = floor.rulerData?._imgH
    if (poly && poly.length >= 3 && iw && ih) {
      const clipPts = poly.map(p => `${(p.x / iw * 100).toFixed(2)}% ${(p.y / ih * 100).toFixed(2)}%`).join(', ')
      locFloorPlanEl.value.style.clipPath = `polygon(${clipPts})`
      locFloorPlanEl.value.classList.add('has-polygon')
      locBoundaryEl.value.classList.add('has-polygon')
      const pts = poly.map(p => `${p.x},${p.y}`).join(' ')
      locBoundaryEl.value.innerHTML = `<svg viewBox="0 0 ${iw} ${ih}" preserveAspectRatio="none"><polygon points="${pts}" fill="none" stroke="rgba(80,140,255,0.6)" stroke-width="${Math.max(iw, ih) * 0.006}" stroke-linejoin="round"/></svg>`
    } else {
      locFloorPlanEl.value.style.clipPath = ''
      locFloorPlanEl.value.classList.remove('has-polygon')
      locBoundaryEl.value.classList.remove('has-polygon')
      locBoundaryEl.value.innerHTML = ''
    }
  } else {
    locFloorPlanEl.value.style.backgroundImage = ''
    locFloorPlanEl.value.style.clipPath = ''
    locBoundaryEl.value.classList.remove('has-polygon')
    locBoundaryEl.value.innerHTML = ''
  }

  positionLocFloorPlan()

  // Show existing placement if on this floor
  if (placementIndoor.value && placementIndoor.value.areaId === locActiveArea.value.id && placementIndoor.value.floorId === floorId) {
    showIndoorPlacementMarker()
  }
}

// Floor plan positioning
function positionLocFloorPlan() {
  if (!locActiveArea.value || !locMap) return
  const { sw, ne } = locActiveArea.value.bounds
  const swPx = locMap.lngLatToContainer(new AMap.LngLat(sw[0], sw[1]))
  const nePx = locMap.lngLatToContainer(new AMap.LngLat(ne[0], ne[1]))
  const left = Math.min(swPx.x, nePx.x) + 'px'
  const top = Math.min(swPx.y, nePx.y) + 'px'
  const w = Math.abs(nePx.x - swPx.x) + 'px'
  const h = Math.abs(nePx.y - swPx.y) + 'px'
  const rotate = locActiveArea.value.layerTransform?.rotate || 0
  const tf = rotate ? `rotate(${rotate}deg)` : ''

  ;[locFloorPlanEl.value, locBoundaryEl.value, locMarkerLayerEl.value].forEach(el => {
    if (!el) return
    el.style.left = left; el.style.top = top
    el.style.width = w; el.style.height = h
    el.style.transform = tf; el.style.transformOrigin = 'center center'
  })
}

function syncLocOverlays() {
  if (locIndoorMode.value) positionLocFloorPlan()
}

// Map click -> indoor placement
function handleIndoorMapClick(e) {
  if (!locActiveArea.value || !locActiveFloor.value) return false

  const { sw, ne } = locActiveArea.value.bounds

  const clickPx = locMap.lngLatToContainer(e.lnglat)
  const swPx = locMap.lngLatToContainer(new AMap.LngLat(sw[0], sw[1]))
  const nePx = locMap.lngLatToContainer(new AMap.LngLat(ne[0], ne[1]))

  const divLeft = Math.min(swPx.x, nePx.x)
  const divTop = Math.min(swPx.y, nePx.y)
  const divW = Math.abs(nePx.x - swPx.x)
  const divH = Math.abs(nePx.y - swPx.y)

  const rotate = locActiveArea.value.layerTransform?.rotate || 0
  const divCenterX = divLeft + divW / 2
  const divCenterY = divTop + divH / 2
  let clickX, clickY

  if (rotate) {
    const rotRad = -rotate * Math.PI / 180
    const dx = clickPx.x - divCenterX
    const dy = clickPx.y - divCenterY
    const localDx = dx * Math.cos(rotRad) - dy * Math.sin(rotRad)
    const localDy = dx * Math.sin(rotRad) + dy * Math.cos(rotRad)
    clickX = (localDx / divW + 0.5) * 100
    clickY = (localDy / divH + 0.5) * 100
  } else {
    clickX = (clickPx.x - divLeft) / divW * 100
    clickY = (clickPx.y - divTop) / divH * 100
  }

  if (clickX < 0 || clickX > 100 || clickY < 0 || clickY > 100) return false

  // Clear outdoor placement
  if (placementMarker) { placementMarker.setMap(null); placementMarker = null }
  placementPos.value = null

  // 契约 v1: 存米点 (米 = floor div % × image_dim / scale)
  const fl = locActiveFloor.value
  if (!fl?.scale || !fl.image_width || !fl.image_height) {
    alert('该楼层未标定比例尺 (scale), 无法定位设备. 请先在地图区域→楼层向导中标定.')
    return false
  }
  const storeX = (clickX / 100) * fl.image_width / fl.scale
  const storeY = (clickY / 100) * fl.image_height / fl.scale

  placementIndoor.value = {
    areaId: locActiveArea.value.id,
    floorId: locActiveFloor.value.id,
    x: Math.round(storeX * 1000) / 1000,  // 米, 毫米精度
    y: Math.round(storeY * 1000) / 1000,
    _divX: clickX,
    _divY: clickY,
  }

  showIndoorPlacementMarker()
  placementPos.value = { lng: e.lnglat.getLng(), lat: e.lnglat.getLat() }
  return true
}

function showIndoorPlacementMarker() {
  if (!placementIndoor.value || !locActiveFloor.value) return

  if (indoorPlacementEl) { indoorPlacementEl.remove(); indoorPlacementEl = null }

  let leftPct, topPct
  if (placementIndoor.value._divX != null) {
    leftPct = placementIndoor.value._divX
    topPct = placementIndoor.value._divY
  } else {
    // 米点 → floor div % (= 图纸 %, 因为 div=floor 投影范围)
    const pct = metersPointToImgPct(
      [placementIndoor.value.x, placementIndoor.value.y],
      locActiveFloor.value
    )
    if (pct) { leftPct = pct.left; topPct = pct.top }
    else { leftPct = 0; topPct = 0 }
  }

  const el = document.createElement('div')
  el.className = 'indoor-placement-marker'
  el.style.left = leftPct + '%'
  el.style.top = topPct + '%'
  el.innerHTML = `<div class="pin-circle"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg></div><div class="pin-label">${escHtml(locDevice.value?.name)}</div>`
  locMarkerLayerEl.value.appendChild(el)
  indoorPlacementEl = el
}

function clearPlacement() {
  if (placementMarker) { placementMarker.setMap(null); placementMarker = null }
  if (indoorPlacementEl) { indoorPlacementEl.remove(); indoorPlacementEl = null }
  placementPos.value = null
  placementIndoor.value = null
}

// Point in polygon (ray casting)
function pointInPolygon(lng, lat, polygon) {
  let inside = false
  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
    const xi = polygon[i][0], yi = polygon[i][1]
    const xj = polygon[j][0], yj = polygon[j][1]
    if ((yi > lat) !== (yj > lat) && lng < (xj - xi) * (lat - yi) / (yj - yi) + xi) {
      inside = !inside
    }
  }
  return inside
}

// Reverse geocode
function reverseGeocode(lng, lat) {
  return new Promise(resolve => {
    const geocoder = new AMap.Geocoder()
    geocoder.getAddress(new AMap.LngLat(lng, lat), (status, result) => {
      if (status === 'complete' && result.regeocode) {
        const addr = result.regeocode.formattedAddress || ''
        const poi = result.regeocode.pois?.[0]?.name
        const road = result.regeocode.addressComponent?.street
        const streetNum = result.regeocode.addressComponent?.streetNumber
        resolve(poi || (road ? road + (streetNum || '') : '') || addr || `${lng.toFixed(4)}, ${lat.toFixed(4)}`)
      } else {
        resolve(`${lng.toFixed(4)}, ${lat.toFixed(4)}`)
      }
    })
  })
}

async function confirmLocationSave() {
  if (!locDevice.value) return

  const payload = {}

  if (placementIndoor.value) {
    const area = cachedAreas.value.find(a => a.id === placementIndoor.value.areaId)
    const floor = area?.floors?.find(f => f.id === placementIndoor.value.floorId)
    payload.area_id = placementIndoor.value.areaId
    payload.floor_id = placementIndoor.value.floorId
    payload.indoorPos = [placementIndoor.value.x, placementIndoor.value.y]
    payload.location_desc = `${area?.name || ''} \u00b7 ${floor?.name || ''}`
    if (placementPos.value) {
      payload.pos = [placementPos.value.lng, placementPos.value.lat]
    }
  } else if (placementPos.value) {
    payload.pos = [placementPos.value.lng, placementPos.value.lat]
    payload.area_id = null
    payload.floor_id = null
    payload.indoorPos = null

    // Check if position falls within a boundary polygon area
    const boundaryArea = cachedAreas.value.find(a => {
      if (!a.boundaryPolygon || a.boundaryPolygon.length < 3) return false
      return pointInPolygon(placementPos.value.lng, placementPos.value.lat, a.boundaryPolygon)
    })
    if (boundaryArea) {
      payload.location_desc = boundaryArea.name
    } else {
      payload.location_desc = await reverseGeocode(placementPos.value.lng, placementPos.value.lat)
    }
  }

  try {
    await api.put(`/api/devices/${locDevice.value.id}`, payload)
    closeLocationModal()
    loadDevices()
  } catch (e) {
    // Error handling — could show toast or formError
    console.error('保存位置失败', e)
  }
}

onMounted(async () => {
  try { capDict.value = await api.get('/api/capabilities') } catch { capDict.value = [] }
  Promise.all([loadDevices(), loadAreas(), loadProductTypes()])
})
</script>

<style scoped>
.filter-bar {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
}

.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; }
.page-title { font-size: 28px; font-weight: 700; }

.btn-primary {
  display: flex; align-items: center; gap: 8px;
  padding: 10px 20px; border: none;
  border-radius: var(--radius-btn);
  background: var(--black); color: var(--bg);
  font-size: 14px; font-weight: 600; cursor: pointer;
  font-family: var(--font-cn);
  transition: all var(--duration) var(--ease);
}
.btn-primary:hover { opacity: 0.85; }
.btn-primary:disabled { opacity: 0.5; cursor: not-allowed; }

.btn-secondary {
  padding: 10px 20px; border: 1px solid var(--border);
  border-radius: var(--radius-btn);
  background: var(--white); color: var(--text);
  font-size: 14px; cursor: pointer;
  font-family: var(--font-cn);
  transition: all var(--duration) var(--ease);
}
.btn-secondary:hover { background: var(--surface); }

.btn-icon {
  width: 32px; height: 32px; border: none;
  border-radius: var(--radius-sm); background: transparent;
  color: var(--text-3); cursor: pointer;
  display: flex; align-items: center; justify-content: center;
  transition: all var(--duration) var(--ease);
}
.btn-icon:hover { background: var(--surface); color: var(--text); }

/* Tabs */
.type-tabs {
  display: flex; gap: 4px; margin-bottom: 20px;
  border-bottom: 1px solid var(--border-light);
  padding-bottom: 0;
}
.type-tab {
  padding: 8px 18px; font-size: 14px; font-weight: 450;
  color: var(--text-3); background: none; border: none;
  cursor: pointer; position: relative; font-family: var(--font-cn);
  transition: color var(--duration) var(--ease);
  border-bottom: 2px solid transparent;
  margin-bottom: -1px;
}
.type-tab:hover { color: var(--text-2); }
.type-tab.active {
  color: var(--text); font-weight: 600;
  border-bottom-color: var(--accent);
}
.tab-count {
  font-size: 12px; font-family: var(--font-num);
  color: var(--text-3); margin-left: 4px;
}
.type-tab.active .tab-count { color: var(--accent); }
.num { font-family: var(--font-num); }

/* Table */
.table-header {
  display: grid;
  grid-template-columns: 50px 1fr 80px 120px 80px 80px 220px 70px 1fr 260px;
  padding: 12px 16px;
  font-size: 12px; font-weight: 600;
  color: var(--text-3);
  letter-spacing: 0.3px;
  border-bottom: 1px solid var(--border);
}
.table-row {
  display: grid;
  grid-template-columns: 50px 1fr 80px 120px 80px 80px 220px 70px 1fr 260px;
  align-items: center;
  padding: 14px 16px;
  border-bottom: 1px solid var(--border-light);
  transition: background var(--duration) var(--ease);
}
.table-row:hover { background: var(--surface-hover); }

/* Sprint B.1: 来源 + 能力列样式 */
.src-col { display: flex; align-items: center; }
.src-badge {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 2px 8px; border-radius: 12px;
  font-size: 12px; font-weight: 500;
}
.src-driver { background: #e0f2fe; color: #0369a1; }
.src-manual { background: #f3f4f6; color: #6b7280; }

.cap-col {
  display: flex; flex-wrap: wrap; gap: 3px;
  align-items: center;
  align-content: flex-start;
  padding: 4px 0;
}
.cap-chip {
  display: inline-block; padding: 1px 6px; border-radius: 8px;
  font-size: 11px; font-weight: 500; line-height: 1.5;
}
.cap-grp-source   { background: #fef3c7; color: #92400e; }
.cap-grp-position { background: #dcfce7; color: #15803d; }
.cap-grp-ble      { background: #dbeafe; color: #1d4ed8; }
.cap-grp-comm     { background: #fce7f3; color: #be185d; }
.cap-grp-binding  { background: #e0e7ff; color: #4338ca; }
.cap-col .muted { color: var(--text-3); font-size: 12px; }
.table-cell {
  font-size: 14px; color: var(--text);
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.table-cell.num-col { font-family: var(--font-num); color: var(--text-3); }
.table-cell.name-col { font-weight: 500; }
.table-cell.type-col { color: var(--text-2); }

/* Status badge */
.status-badge {
  display: inline-flex; align-items: center; gap: 5px;
  padding: 3px 10px; border-radius: 12px;
  font-size: 12px; font-weight: 550;
}
.status-badge::before {
  content: ''; width: 6px; height: 6px; border-radius: 50%;
}
.status-badge.online { background: var(--success-bg); color: var(--success); }
.status-badge.online::before { background: var(--success); }
.status-badge.offline { background: var(--surface); color: var(--text-3); }
.status-badge.offline::before { background: var(--text-3); }
.status-badge.alert { background: var(--danger-bg); color: var(--danger); }
.status-badge.alert::before { background: var(--danger); }

/* Table actions */
.table-actions {
  display: flex; align-items: center; gap: 4px;
  justify-content: flex-end;
  white-space: nowrap;
}
.action-link {
  font-size: 13px; font-weight: 500; color: var(--accent);
  cursor: pointer; padding: 4px 10px; border-radius: 6px;
  transition: all var(--duration) var(--ease);
  background: none; border: none; font-family: var(--font-cn);
}
.action-link:hover { background: var(--accent-bg); }
.action-link.danger { color: var(--danger); }
.action-link.danger:hover { background: var(--danger-bg); }

/* Empty state */
.empty-state {
  padding: 80px 20px; text-align: center;
  color: var(--text-3);
}
.empty-state p { font-size: 14px; }

/* Pagination */
.pagination {
  display: flex; align-items: center; justify-content: space-between;
  padding: 20px 16px 0;
}
.pagination-info { font-size: 13px; color: var(--text-3); }

/* Dialog */
.dialog-mask {
  position: fixed; inset: 0;
  background: rgba(0,0,0,0.3); backdrop-filter: blur(4px);
  display: flex; align-items: center; justify-content: center;
  z-index: 500;
}
.dialog {
  background: var(--white); border-radius: var(--radius-lg);
  box-shadow: var(--shadow-dropdown);
  width: 520px; max-height: 90vh; overflow-y: auto;
}
.dialog-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 20px 24px; border-bottom: 1px solid var(--border-light);
}
.dialog-header h3 { font-size: 18px; font-weight: 600; }
.dialog-body { padding: 24px; }
.dialog-footer { display: flex; justify-content: flex-end; gap: 12px; margin-top: 24px; }
.form-row { margin-bottom: 20px; }
.form-row label { display: block; font-size: 14px; font-weight: 500; color: var(--text-2); margin-bottom: 8px; }
.form-row .form-input {
  width: 100%; height: 42px; padding: 0 14px;
  border: 1px solid var(--border); border-radius: var(--radius-md);
  background: var(--white); color: var(--text);
  font-size: 14px; font-family: var(--font-cn); outline: none;
  transition: border-color var(--duration) var(--ease);
}
.form-row .form-input:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-bg); }
.form-error { margin-top: 12px; padding: 10px 14px; background: var(--danger-bg); color: var(--danger); font-size: 14px; border-radius: var(--radius-sm); }

/* ============================================
   FULLSCREEN LOCATION MODAL
   ============================================ */
.location-modal {
  position: fixed; inset: 0;
  z-index: 3000;
  display: flex; flex-direction: column;
  background: var(--bg);
}

.location-header {
  height: 56px; flex-shrink: 0;
  background: var(--nav-bg); backdrop-filter: blur(20px);
  display: flex; align-items: center;
  padding: 0 24px; border-bottom: 1px solid var(--border-light);
  gap: 16px;
}
.location-title { font-size: 18px; font-weight: 600; }
.location-hint {
  font-size: 13px; color: var(--accent); font-weight: 500;
  display: flex; align-items: center; gap: 6px;
  background: var(--accent-bg); padding: 6px 14px; border-radius: 20px;
  margin-left: auto; margin-right: auto;
}
.location-close {
  width: 32px; height: 32px; border-radius: 50%;
  border: none; background: none;
  display: flex; align-items: center; justify-content: center;
  cursor: pointer; color: var(--text-3);
  transition: all var(--duration) var(--ease);
}
.location-close:hover { background: var(--surface); color: var(--text); }

.location-map-wrap {
  flex: 1; position: relative; overflow: hidden;
}
.location-map-container { width: 100%; height: 100%; }

/* Floor plan overlay */
.loc-floor-plan {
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
.loc-floor-plan.visible { opacity: 1; }

.loc-boundary {
  position: absolute;
  z-index: 215;
  pointer-events: none;
  overflow: visible;
  opacity: 0;
  transition: opacity 0.4s ease;
}
.loc-boundary.visible { opacity: 1; }
.loc-boundary:not(.has-polygon) {
  border: 2.5px solid rgba(80, 140, 255, 0.55);
  border-radius: 4px;
}
.loc-boundary :deep(svg) {
  position: absolute;
  top: 0; left: 0;
  width: 100%; height: 100%;
  overflow: visible;
}

.loc-marker-layer {
  position: absolute;
  z-index: 220;
  pointer-events: none;
}

.loc-fog {
  position: absolute; inset: 0;
  background: rgba(250,249,240,0.3);
  z-index: 200;
  opacity: 0; pointer-events: none;
  transition: opacity 0.5s ease;
}
.loc-fog.visible { opacity: 1; }

/* Indoor placement marker */
.loc-marker-layer :deep(.indoor-placement-marker) {
  position: absolute;
  transform: translate(-50%, -50%);
  z-index: 10;
  pointer-events: none;
}
.loc-marker-layer :deep(.indoor-placement-marker .pin-circle) {
  width: 36px; height: 36px;
  border-radius: 50%;
  background: #3b82f6;
  color: #fff;
  display: flex; align-items: center; justify-content: center;
  box-shadow: 0 2px 8px rgba(59,130,246,0.4);
  animation: pin-pulse 2s ease-in-out infinite;
}
@keyframes pin-pulse {
  0%, 100% { box-shadow: 0 0 0 0 rgba(59,130,246,0.3); }
  50% { box-shadow: 0 0 0 10px rgba(59,130,246,0); }
}
.loc-marker-layer :deep(.indoor-placement-marker .pin-label) {
  position: absolute; top: calc(100% + 4px); left: 50%;
  transform: translateX(-50%);
  font-size: 12px; font-weight: 550; color: #3b82f6;
  background: var(--white); padding: 2px 8px; border-radius: 6px;
  box-shadow: 0 1px 4px rgba(0,0,0,0.1);
  white-space: nowrap;
}

/* Floor selector in location modal */
.loc-floor-selector {
  position: absolute; top: 16px; left: 50%; transform: translateX(-50%);
  background: var(--white); border-radius: 20px;
  padding: 6px 18px; box-shadow: var(--shadow-panel);
  font-size: 13px; font-weight: 550;
  display: flex; align-items: center; gap: 12px;
  z-index: 500;
}
.building-name { color: var(--text); }
.floor-sep { color: var(--text-3); }

.loc-floor-select {
  height: 30px; padding: 0 28px 0 10px;
  border: 1px solid var(--border); border-radius: 8px;
  font-size: 13px; font-family: var(--font-cn); font-weight: 550;
  color: var(--accent); background: var(--bg);
  cursor: pointer; -webkit-appearance: none; appearance: none;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 24 24' fill='none' stroke='%23d97757' stroke-width='2.5'%3E%3Cpolyline points='6 9 12 15 18 9'/%3E%3C/svg%3E");
  background-repeat: no-repeat; background-position: right 8px center;
  outline: none;
}

/* Confirm bar in location modal */
.loc-confirm-bar {
  position: absolute; bottom: 24px; left: 50%; transform: translateX(-50%);
  z-index: 500;
  display: flex; align-items: center; gap: 12px;
}
.loc-confirm-bar .btn-primary {
  height: 44px; padding: 0 32px;
  box-shadow: var(--shadow-panel);
  font-size: 15px;
}
.loc-confirm-bar .btn-secondary {
  height: 44px; padding: 0 24px;
  box-shadow: var(--shadow-panel);
}
.loc-coords {
  background: var(--white); border-radius: var(--radius-md);
  padding: 8px 16px; box-shadow: var(--shadow-panel);
  font-size: 12px; font-family: var(--font-num); color: var(--text-2);
}
</style>

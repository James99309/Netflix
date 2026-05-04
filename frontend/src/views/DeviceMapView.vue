<template>
  <div class="device-map-view">
    <div class="header">
      <h2>设备地图</h2>
      <button class="icon-mgr-btn" @click="iconDrawerOpen = true">
        <span>🎨</span> 图标资源管理
      </button>
    </div>

    <!-- 顶部统计卡 (T15) -->
    <div class="stats-row">
      <div
        class="stat-card clickable"
        :class="{ active: mode === 'device' && deviceStatusFilter === 'all' }"
        @click="goDeviceMode('all')"
      >
        <div class="label">应标定</div>
        <div class="value">{{ stats.total }}</div>
      </div>
      <div
        class="stat-card clickable"
        :class="{ active: mode === 'device' && deviceStatusFilter === 'tagged' }"
        @click="goDeviceMode('tagged')"
      >
        <div class="label">已标定</div>
        <div class="value">{{ stats.tagged }}</div>
      </div>
      <div
        class="stat-card clickable"
        :class="{ active: mode === 'device' && deviceStatusFilter === 'untagged' }"
        @click="goDeviceMode('untagged')"
      >
        <div class="label">未标定</div>
        <div class="value">{{ stats.untagged }}</div>
      </div>
      <div
        class="stat-card clickable"
        :class="{ active: mode === 'device' && deviceStatusFilter === 'rate' }"
        @click="goDeviceMode('rate')"
      >
        <div class="label">标定率</div>
        <div class="value">{{ ratePct }}%</div>
      </div>
    </div>

    <!-- Tab 切换 -->
    <div class="mode-tabs">
      <button :class="{active: mode === 'floor'}" @click="mode = 'floor'">楼层标定</button>
      <button :class="{active: mode === 'device'}" @click="mode = 'device'">设备视角</button>
      <button :class="{active: mode === 'outdoor'}" @click="mode = 'outdoor'">室外 GPS</button>
      <button :class="{active: mode === 'beacon'}" @click="mode = 'beacon'">蓝牙节点</button>
      <button :class="{active: mode === 'overview'}" @click="mode = 'overview'">已标定全览</button>
    </div>

    <!-- 模式 B: 设备视角 (T14) -->
    <div v-if="mode === 'device'" class="device-mode">
      <!-- 筛选工具栏 -->
      <div class="filter-bar">
        <select v-model="filterCalibration" class="filter-select">
          <option value="">全部状态</option>
              <option value="__tagged__">已标定 (任意)</option>
          <option value="untagged">未标定</option>
          <option value="indoor">室内已定</option>
          <option value="outdoor">室外已定</option>
          <option value="both">双标定</option>
        </select>
        <select v-model="filterOnline" class="filter-select">
          <option value="">全部在线</option>
          <option value="online">在线</option>
          <option value="offline">离线</option>
        </select>
        <select v-model="filterType" class="filter-select">
          <option value="">全部类型</option>
          <option v-for="t in deviceTypeOptions" :key="t" :value="t">{{ t }}</option>
        </select>
        <input
          v-model="filterKeyword"
          class="filter-input"
          placeholder="搜索设备名..."
          type="text"
        />
        <button class="refresh-btn" @click="loadDevices" :disabled="devicesLoading">
          {{ devicesLoading ? '加载中...' : '刷新' }}
        </button>
      </div>

      <!-- 表格 -->
      <div class="table-wrap">
        <table v-if="filteredDevices.length > 0" class="device-table">
          <thead>
            <tr>
              <th><input type="checkbox" v-model="selectAll" @change="toggleSelectAll" /></th>
              <th>图标</th>
              <th>设备名</th>
              <th>类型</th>
              <th>项目</th>
              <th>区域 · 楼层</th>
              <th>标定状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="d in pagedDevices" :key="d.id">
              <td><input type="checkbox" v-model="selectedIds" :value="d.id" /></td>
              <td>
                <IconAssetThumb
                  v-if="d.icon_asset"
                  :asset="d.icon_asset"
                  :size="28"
                  :color="d.display_color"
                />
                <span v-else class="no-icon">—</span>
              </td>
              <td class="td-name">{{ d.name }}</td>
              <td>{{ d.type || d.device_type || '—' }}</td>
              <td class="td-muted">{{ d.project_name || (d.project_id ? '#' + d.project_id : '—') }}</td>
              <td class="td-muted">
                <template v-if="d.floor_name">
                  <span v-if="d.area_name">{{ d.area_name }} · </span>{{ d.floor_name }}
                </template>
                <template v-else-if="d.position_lng !== null && d.position_lng !== undefined">
                  室外 GPS
                </template>
                <template v-else>—</template>
              </td>
              <td>
                <span class="badge" :class="'badge-' + (d.calibration_status || 'untagged')">
                  {{ calibrationLabel(d.calibration_status) }}
                </span>
              </td>
              <td>
                <button class="action-btn" @click="doCalibrate(d)">标定</button>
              </td>
            </tr>
          </tbody>
        </table>

        <!-- 空状态 -->
        <div v-else-if="!devicesLoading" class="empty-state">
          <p>暂无应落图设备</p>
          <p class="empty-hint">(产品类型库中能力含"固定位置(落地图)"的产品才会显示)</p>
        </div>
        <div v-else class="empty-state">加载中...</div>
      </div>

      <!-- 分页 -->
      <div v-if="filteredDevices.length > pageSize" class="pagination">
        <button :disabled="page <= 1" @click="page--">上一页</button>
        <span>{{ page }} / {{ totalPages }}</span>
        <button :disabled="page >= totalPages" @click="page++">下一页</button>
        <span class="page-total">共 {{ filteredDevices.length }} 条</span>
      </div>
    </div>

    <!-- 模式 A 楼层标定 (T11) -->
    <FloorCalibrationView v-else-if="mode === 'floor'" :target-floor-id="targetFloorId" :highlight-device-id="highlightDeviceId" @calibrated="onCalibrated" />

    <!-- 模式 C: 室外 GPS (Phase B) -->
    <div v-else-if="mode === 'outdoor'" class="outdoor-mode">
      <aside class="outdoor-list">
        <h4>
          室外 GPS 设备
          <span class="outdoor-count">{{ outdoorDevices.length }}</span>
        </h4>
        <div v-if="outdoorLoading" class="outdoor-empty">加载中...</div>
        <div v-else-if="outdoorDevices.length === 0" class="outdoor-empty">
          暂无设备已设置 GPS 坐标
          <p class="outdoor-hint">在地图区域 / 设备地图标定页设置位置</p>
        </div>
        <ul v-else class="outdoor-list-items">
          <li v-for="d in outdoorDevices" :key="d.id" @click="focusOutdoorDevice(d)" class="outdoor-list-item">
            <IconAssetThumb v-if="d.icon_asset" :asset="d.icon_asset" :size="28" :color="d.display_color" />
            <span v-else class="outdoor-fallback-icon">📍</span>
            <div class="outdoor-item-meta">
              <div class="outdoor-item-name">{{ d.name }}</div>
              <div class="outdoor-item-coords">
                {{ d.pos ? `${d.pos[0].toFixed(5)}, ${d.pos[1].toFixed(5)}` : '—' }}
              </div>
            </div>
            <span class="outdoor-item-status badge" :class="'badge-' + (d.calibration_status || 'untagged')">
              {{ calibrationLabel(d.calibration_status) }}
            </span>
          </li>
        </ul>
      </aside>
      <div class="outdoor-map-wrap">
        <div ref="outdoorMapEl" class="outdoor-map-container"></div>
        <div class="outdoor-tip" v-if="outdoorDevices.length > 0">
          点击 marker 修改设备位置
        </div>
      </div>
    </div>

    <!-- 模式 D: 蓝牙节点 (Phase C) -->
    <div v-else-if="mode === 'beacon'" class="beacon-mode">
      <div class="beacon-stats">
        <div class="bs-card">
          <span class="bs-label">全部锚点</span>
          <span class="bs-value">{{ beaconStats.total }}</span>
        </div>
        <div class="bs-card">
          <span class="bs-label">已标定</span>
          <span class="bs-value bs-ok">{{ beaconStats.calibrated }}</span>
        </div>
        <div class="bs-card">
          <span class="bs-label">未标定</span>
          <span class="bs-value bs-warn">{{ beaconStats.uncalibrated }}</span>
        </div>
        <div class="bs-card">
          <span class="bs-label">类别</span>
          <span class="bs-value bs-mini">天线 / 信标</span>
        </div>
      </div>
      <div class="beacon-tip">
        <strong>说明:</strong> BLE 锚点是已知位置的信号源, 用于辅助室内定位算法.
        点击锚点行可调整位置 (复用统一定位 dialog).
      </div>
      <div class="table-wrap">
        <table v-if="beaconDevices.length > 0" class="device-table">
          <thead>
            <tr>
              <th>图标</th>
              <th>锚点名</th>
              <th>类型</th>
              <th>项目</th>
              <th>区域 · 楼层</th>
              <th>室内 (X, Y) 米</th>
              <th>GPS</th>
              <th>状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="d in beaconDevices" :key="d.id">
              <td>
                <IconAssetThumb v-if="d.icon_asset" :asset="d.icon_asset" :size="28" :color="d.display_color" />
                <span v-else class="no-icon">📡</span>
              </td>
              <td class="td-name">{{ d.name }}</td>
              <td>
                <span class="beacon-type-badge" :class="d.product_type_id === 113 ? 'bt-antenna' : 'bt-beacon'">
                  {{ beaconTypeLabel(d) }}
                </span>
              </td>
              <td class="td-muted">{{ d.project_name || '—' }}</td>
              <td class="td-muted">
                <template v-if="d.floor_name">
                  <span v-if="d.area_name">{{ d.area_name }} · </span>{{ d.floor_name }}
                </template>
                <template v-else>—</template>
              </td>
              <td class="td-muted td-num">
                <template v-if="d.indoorPos">
                  ({{ d.indoorPos[0].toFixed(2) }}, {{ d.indoorPos[1].toFixed(2) }})
                </template>
                <template v-else>—</template>
              </td>
              <td class="td-muted td-num">
                <template v-if="d.pos">
                  {{ d.pos[0].toFixed(5) }}, {{ d.pos[1].toFixed(5) }}
                </template>
                <template v-else>—</template>
              </td>
              <td>
                <span class="badge" :class="'badge-' + (d.calibration_status || 'untagged')">
                  {{ calibrationLabel(d.calibration_status) }}
                </span>
              </td>
              <td>
                <button class="action-btn" @click="locateDlg && locateDlg.open(d)">编辑位置</button>
              </td>
            </tr>
          </tbody>
        </table>
        <div v-else-if="!beaconLoading" class="empty-state">
          <p>暂无蓝牙锚点设备</p>
          <p class="empty-hint">(在产品库添加 product_type_id IN (113, 121) 的设备)</p>
        </div>
        <div v-else class="empty-state">加载中...</div>
      </div>
    </div>

    <!-- 模式 E: 已标定全览 (Phase D) -->
    <div v-else-if="mode === 'overview'" class="overview-mode">
      <div class="ov-stats">
        <div class="ov-stat-card">
          <span class="ov-label">已标定总数</span>
          <span class="ov-value">{{ ovTotalCalibrated }}</span>
        </div>
        <div class="ov-stat-card">
          <span class="ov-label">室内已定</span>
          <span class="ov-value ov-ok">{{ overviewIndoorDevices.length }}</span>
        </div>
        <div class="ov-stat-card">
          <span class="ov-label">室外已定</span>
          <span class="ov-value ov-warn">{{ overviewOutdoorDevices.length }}</span>
        </div>
        <div class="ov-stat-card">
          <span class="ov-label">楼层数</span>
          <span class="ov-value">{{ ovAllFloors.length }}</span>
        </div>
      </div>

      <div class="ov-floor-selector" v-if="ovAllFloors.length > 0">
        <span class="ov-floor-label">楼层:</span>
        <select v-model="ovFloorId" class="filter-select">
          <option v-for="f in ovAllFloors" :key="f.id" :value="f.id">
            {{ f.area_name }} · {{ f.name }} ({{ ovCountByFloor(f.id) }})
          </option>
        </select>
        <span class="ov-floor-info" v-if="ovCurrentFloor">
          {{ ovCurrentDevices.length }} 个室内已定设备
        </span>
      </div>

      <div class="ov-floor-canvas">
        <div v-if="overviewLoading" class="ov-canvas-empty">加载中...</div>
        <div v-else-if="!ovCurrentFloor" class="ov-canvas-empty">无楼层数据</div>
        <FloorOverviewPanel
          v-else
          :floor="ovCurrentFloor"
          :devices="ovCurrentDevices"
          @marker-click="onOvMarkerClick"
        />
      </div>

      <details class="ov-outdoor-section" :open="ovOutdoorOpen" @toggle="ovOutdoorOpen = $event.target.open">
        <summary class="ov-outdoor-summary">
          <span>📍 室外设备 ({{ overviewOutdoorDevices.length }})</span>
          <span class="ov-outdoor-hint">展开查看 GPS 地图</span>
        </summary>
        <div class="ov-outdoor-mapbox">
          <div ref="ovOutdoorMapEl" class="ov-outdoor-mapcanvas"></div>
        </div>
      </details>
    </div>

    <IconManagerDrawer v-model:visible="iconDrawerOpen" />
    <DeviceLocateDialog ref="locateDlg" :cached-areas="cachedAreas" @saved="onLocateSaved" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { api } from '../api'
import IconManagerDrawer from '../components/IconManagerDrawer.vue'
import IconAssetThumb from '../components/IconAssetThumb.vue'
import FloorCalibrationView from './FloorCalibrationView.vue'
import DeviceLocateDialog from '../components/DeviceLocateDialog.vue'
import FloorOverviewPanel from '../components/FloorOverviewPanel.vue'

// ── 全局状态 ─────────────────────────────────────────────
const mode = ref('floor')
// T13: doCalibrate 跳楼层标定页时携带的目标楼层 + 高亮设备
const targetFloorId = ref(null)
const highlightDeviceId = ref(null)
const iconDrawerOpen = ref(false)

// ── Phase B: 室外 GPS 模式状态 ──
const cachedAreas = ref([])
const outdoorDevices = ref([])
const outdoorLoading = ref(false)
const outdoorMapEl = ref(null)
let outdoorMap = null
let outdoorMarkerObjs = []
const locateDlg = ref(null)

// ── Phase C: 蓝牙节点 (BLE 锚点) ──
const BLE_PRODUCT_IDS = [113, 121]   // 113=天线, 121=信标 (capability ble_locator)
const beaconDevices = ref([])
const beaconLoading = ref(false)

// ── Phase D: 已标定全览模式 ──
const overviewIndoorDevices = ref([])
const overviewOutdoorDevices = ref([])
const overviewLoading = ref(false)
const ovFloorId = ref(null)
const ovOutdoorMapEl = ref(null)
let ovOutdoorMap = null
let ovOutdoorMarkers = []
const ovOutdoorOpen = ref(false)

// ── T15: 统计卡 ──────────────────────────────────────────
const stats = ref({ total: 0, tagged: 0, untagged: 0, rate: 0 })
const deviceStatusFilter = ref('all')

const ratePct = computed(() => Math.round((stats.value.rate || 0) * 100))

async function loadStats() {
  try {
    const r = await api.get('/api/devices/positionable/stats')
    stats.value = {
      total: r.total ?? 0,
      tagged: r.tagged ?? 0,
      untagged: r.untagged ?? 0,
      rate: r.rate ?? 0,
    }
  } catch (e) {
    console.error('stats load error', e)
  }
}

// 点击统计卡 → 切到设备视角并设置过滤
function goDeviceMode(filterKey) {
  mode.value = 'device'
  deviceStatusFilter.value = filterKey
  if (filterKey === 'untagged') {
    filterCalibration.value = 'untagged'
  } else if (filterKey === 'tagged') {
    filterCalibration.value = '__tagged__'
  } else {
    filterCalibration.value = ''
  }
  if (devices.value.length === 0) loadDevices()
}

// ── T14: 设备视角 ─────────────────────────────────────────
const devices = ref([])
const devicesLoading = ref(false)
const filterCalibration = ref('')
const filterOnline = ref('')
const filterType = ref('')
const filterKeyword = ref('')
const page = ref(1)
const pageSize = 20
const selectedIds = ref([])
const selectAll = ref(false)

const deviceTypeOptions = computed(() => {
  const types = new Set(devices.value.map(d => d.type || d.device_type).filter(Boolean))
  return [...types].sort()
})

// 防抖 keyword
let kwTimer = null
watch(filterKeyword, () => {
  clearTimeout(kwTimer)
  kwTimer = setTimeout(() => { page.value = 1 }, 300)
})

// 任何筛选变化重置 page
watch([filterCalibration, filterOnline, filterType], () => { page.value = 1 })

const filteredDevices = computed(() => {
  return devices.value.filter(d => {
    // 标定状态筛选
    if (filterCalibration.value === '__tagged__') {
      if (!['indoor', 'outdoor', 'both'].includes(d.calibration_status)) return false
    } else if (filterCalibration.value) {
      if (d.calibration_status !== filterCalibration.value) return false
    }
    // 在线状态
    if (filterOnline.value === 'online' && d.status !== 'online') return false
    if (filterOnline.value === 'offline' && d.status === 'online') return false
    // 类型
    if (filterType.value && (d.type || d.device_type) !== filterType.value) return false
    // 关键字
    if (filterKeyword.value) {
      const kw = filterKeyword.value.toLowerCase()
      if (!(d.name || '').toLowerCase().includes(kw)) return false
    }
    return true
  })
})

const totalPages = computed(() => Math.max(1, Math.ceil(filteredDevices.value.length / pageSize)))

const pagedDevices = computed(() => {
  const start = (page.value - 1) * pageSize
  return filteredDevices.value.slice(start, start + pageSize)
})

function toggleSelectAll() {
  if (selectAll.value) {
    selectedIds.value = pagedDevices.value.map(d => d.id)
  } else {
    selectedIds.value = []
  }
}

async function loadDevices() {
  devicesLoading.value = true
  try {
    const r = await api.get('/api/devices/positionable')
    devices.value = r.items ?? []
  } catch (e) {
    console.error('devices load error', e)
    devices.value = []
  } finally {
    devicesLoading.value = false
  }
}

function calibrationLabel(status) {
  return { untagged: '未标定', indoor: '室内已定', outdoor: '室外已定', both: '双标定' }[status] || '未标定'
}

// ── Phase B: 室外 GPS 模式 handlers ──
async function loadCachedAreas() {
  try {
    cachedAreas.value = await api.get('/api/areas')
  } catch (e) {
    console.error('areas load error', e)
    cachedAreas.value = []
  }
}

async function loadOutdoorDevices() {
  outdoorLoading.value = true
  try {
    const r = await api.get('/api/devices/positionable?status=outdoor')
    outdoorDevices.value = r.items ?? []
    // outdoor 含 lng/lat 必非空
    const r2 = await api.get('/api/devices/positionable?status=both')
    const both = r2.items ?? []
    // 合并 outdoor + both, both 也参与户外渲染
    const seen = new Set(outdoorDevices.value.map(d => d.id))
    for (const d of both) {
      if (!seen.has(d.id)) outdoorDevices.value.push(d)
    }
  } catch (e) {
    console.error('outdoor devices load error', e)
    outdoorDevices.value = []
  } finally {
    outdoorLoading.value = false
  }
}

function getOutdoorCenter() {
  // 默认从已知设备 GPS 平均算 center, 否则上海中心
  const pts = outdoorDevices.value.filter(d => d.pos).map(d => d.pos)
  if (pts.length === 0) return [121.3775, 31.2785]
  const lng = pts.reduce((s, p) => s + p[0], 0) / pts.length
  const lat = pts.reduce((s, p) => s + p[1], 0) / pts.length
  return [lng, lat]
}

function destroyOutdoorMap() {
  if (outdoorMarkerObjs.length) {
    outdoorMarkerObjs.forEach(m => m.setMap && m.setMap(null))
    outdoorMarkerObjs = []
  }
  if (outdoorMap) { outdoorMap.destroy(); outdoorMap = null }
}

async function initOutdoorMap() {
  if (!outdoorMapEl.value || !window.AMap) return
  destroyOutdoorMap()
  await loadOutdoorDevices()
  if (cachedAreas.value.length === 0) await loadCachedAreas()

  const center = getOutdoorCenter()
  outdoorMap = new window.AMap.Map(outdoorMapEl.value, {
    center, zoom: 15, viewMode: '2D', resizeEnable: true, zooms: [3, 22],
  })

  // 区域边界 (轻量, 仅 fill 不打字)
  cachedAreas.value.forEach(area => {
    if (area.boundaryPolygon && area.boundaryPolygon.length >= 3) {
      const poly = new window.AMap.Polygon({
        path: area.boundaryPolygon.map(p => new window.AMap.LngLat(p[0], p[1])),
        fillColor: '#508CFF', fillOpacity: 0.05,
        strokeColor: '#508CFF', strokeWeight: 1.5, strokeOpacity: 0.4,
        map: outdoorMap, zIndex: 30,
      })
      outdoorMarkerObjs.push(poly)
    }
  })

  // 设备 markers
  outdoorDevices.value.forEach(d => {
    if (!d.pos) return
    const iconUrl = d.icon_asset?.url || d.icon_asset?.thumbnail_url
    let content
    if (iconUrl) {
      content = `<div class="omap-marker"><img src="${iconUrl}" alt="${d.name}" /></div>`
    } else {
      content = `<div class="omap-marker omap-marker-fallback"><span>📍</span></div>`
    }
    const marker = new window.AMap.Marker({
      position: new window.AMap.LngLat(d.pos[0], d.pos[1]),
      map: outdoorMap, anchor: 'bottom-center',
      content, title: d.name,
      extData: { device: d },
    })
    marker.on('click', () => {
      const dev = marker.getExtData()?.device
      if (dev && locateDlg.value) locateDlg.value.open(dev)
    })
    outdoorMarkerObjs.push(marker)
  })

  // Auto-fit if multiple devices
  if (outdoorDevices.value.filter(d => d.pos).length >= 2) {
    outdoorMap.setFitView(outdoorMarkerObjs.filter(m => m.getPosition))
  }
}

function focusOutdoorDevice(d) {
  if (!outdoorMap || !d.pos) return
  outdoorMap.setCenter(new window.AMap.LngLat(d.pos[0], d.pos[1]))
  outdoorMap.setZoom(18)
}

async function onLocateSaved(deviceId) {
  // Refresh outdoor list + stats
  await Promise.all([loadOutdoorDevices(), loadStats()])
  // re-init markers
  await initOutdoorMap()
}

// ── Phase C: BLE 锚点 handlers ──
async function loadBeaconDevices() {
  beaconLoading.value = true
  try {
    const r = await api.get('/api/devices/positionable')
    const all = r.items ?? []
    beaconDevices.value = all.filter(d => BLE_PRODUCT_IDS.includes(d.product_type_id))
  } catch (e) {
    console.error('beacon devices load error', e)
    beaconDevices.value = []
  } finally {
    beaconLoading.value = false
  }
}

function beaconTypeLabel(d) {
  return d.product_type_id === 113 ? '天线' : (d.product_type_id === 121 ? '信标' : '未知')
}

const beaconStats = computed(() => {
  const total = beaconDevices.value.length
  const calibrated = beaconDevices.value.filter(d =>
    ['indoor', 'outdoor', 'both'].includes(d.calibration_status)
  ).length
  return { total, calibrated, uncalibrated: total - calibrated }
})

// ── Phase D: 已标定全览 handlers ──
async function loadOverviewData() {
  overviewLoading.value = true
  try {
    const [r1, r2, r3] = await Promise.all([
      api.get('/api/devices/positionable?status=indoor'),
      api.get('/api/devices/positionable?status=outdoor'),
      api.get('/api/devices/positionable?status=both'),
    ])
    const indoor = r1.items ?? []
    const outdoor = r2.items ?? []
    const both = r3.items ?? []
    // both 同时进室内 + 室外
    overviewIndoorDevices.value = [...indoor, ...both]
    overviewOutdoorDevices.value = [...outdoor, ...both]
    if (cachedAreas.value.length === 0) await loadCachedAreas()
    // 默认选第一个有设备的楼层
    if (!ovFloorId.value) {
      const usedIds = new Set(overviewIndoorDevices.value.map(d => d.floor_id).filter(Boolean))
      const allF = cachedAreas.value.flatMap(a => (a.floors || []).map(f => ({ ...f, area_name: a.name, area_id: a.id })))
      const pick = allF.find(f => usedIds.has(f.id)) || allF[0]
      if (pick) ovFloorId.value = pick.id
    }
  } catch (e) {
    console.error('overview load error', e)
  } finally {
    overviewLoading.value = false
  }
}

const ovAllFloors = computed(() => {
  return cachedAreas.value.flatMap(a => (a.floors || []).map(f => ({
    ...f, area_name: a.name, area_id: a.id,
  })))
})

function ovDevicesForFloor(fid) {
  return overviewIndoorDevices.value.filter(d => d.floor_id === fid)
}

function ovCountByFloor(fid) {
  return ovDevicesForFloor(fid).length
}

const ovCurrentFloor = computed(() => {
  return ovAllFloors.value.find(f => f.id === ovFloorId.value) || null
})

const ovCurrentDevices = computed(() => {
  if (!ovFloorId.value) return []
  return ovDevicesForFloor(ovFloorId.value)
})

const ovTotalCalibrated = computed(() => {
  // 室内 + 室外 (both 算 1)
  const seen = new Set()
  overviewIndoorDevices.value.forEach(d => seen.add(d.id))
  overviewOutdoorDevices.value.forEach(d => seen.add(d.id))
  return seen.size
})

function destroyOvOutdoorMap() {
  if (ovOutdoorMarkers.length) {
    ovOutdoorMarkers.forEach(m => m.setMap && m.setMap(null))
    ovOutdoorMarkers = []
  }
  if (ovOutdoorMap) { ovOutdoorMap.destroy(); ovOutdoorMap = null }
}

async function initOvOutdoorMap() {
  if (!ovOutdoorMapEl.value || !window.AMap) return
  destroyOvOutdoorMap()
  const pts = overviewOutdoorDevices.value.filter(d => d.pos).map(d => d.pos)
  let center = [121.3775, 31.2785]
  if (pts.length > 0) {
    center = [
      pts.reduce((s, p) => s + p[0], 0) / pts.length,
      pts.reduce((s, p) => s + p[1], 0) / pts.length,
    ]
  }
  ovOutdoorMap = new window.AMap.Map(ovOutdoorMapEl.value, {
    center, zoom: 15, viewMode: '2D', resizeEnable: true,
  })
  overviewOutdoorDevices.value.forEach(d => {
    if (!d.pos) return
    const iconUrl = d.icon_asset?.url || d.icon_asset?.thumbnail_url
    const content = iconUrl
      ? `<div class="omap-marker"><img src="${iconUrl}" alt="${d.name}" /></div>`
      : `<div class="omap-marker omap-marker-fallback"><span>📍</span></div>`
    const marker = new window.AMap.Marker({
      position: new window.AMap.LngLat(d.pos[0], d.pos[1]),
      map: ovOutdoorMap, anchor: 'bottom-center',
      content, title: d.name, extData: { device: d },
    })
    marker.on('click', () => {
      const dev = marker.getExtData()?.device
      if (dev && locateDlg.value) locateDlg.value.open(dev)
    })
    ovOutdoorMarkers.push(marker)
  })
  if (ovOutdoorMarkers.length >= 2) {
    ovOutdoorMap.setFitView(ovOutdoorMarkers)
  }
}

watch(ovOutdoorOpen, async (v) => {
  if (v) {
    await new Promise(r => setTimeout(r, 100))
    initOvOutdoorMap()
  } else {
    destroyOvOutdoorMap()
  }
})

function onOvMarkerClick(d) {
  if (locateDlg.value) locateDlg.value.open(d)
}

// T11 子组件保存标定后, 顶部 stats 同步刷新
async function onCalibrated() {
  await loadStats()
  if (devices.value.length > 0) await loadDevices()
}

function doCalibrate(device) {
  // T13: 跳 T11 楼层标定页, 自动定位楼层 + 高亮该设备
  // 设备无 floor_id 时仍切 mode (用户可手选楼层后拖)
  targetFloorId.value = device.floor_id || null
  highlightDeviceId.value = device.id || null
  mode.value = 'floor'
}

// ── modeLabel (非设备模式用) ─────────────────────────────
const modeLabel = computed(() => ({
  floor: '楼层标定 (拖拽)',
  device: '设备视角 (兜底)',
  outdoor: '室外 GPS',
  beacon: '蓝牙节点',
  overview: '已标定全览',
}[mode.value]))

// ── 初始化 ────────────────────────────────────────────────
onMounted(async () => {
  await loadStats()
  // Phase B: pre-load areas (复用至 DeviceLocateDialog cachedAreas prop)
  loadCachedAreas()
  watch(mode, async (v, oldV) => {
    if (v === 'device' && devices.value.length === 0) loadDevices()
    if (v === 'outdoor') {
      // 切到 outdoor — wait DOM, init Amap
      await new Promise(r => setTimeout(r, 100))
      initOutdoorMap()
    } else if (oldV === 'outdoor') {
      destroyOutdoorMap()
    }
    if (v === 'beacon' && beaconDevices.value.length === 0) {
      loadBeaconDevices()
    }
    if (v === 'overview') {
      loadOverviewData()
    } else if (oldV === 'overview') {
      destroyOvOutdoorMap()
      ovOutdoorOpen.value = false
    }
  }, { immediate: true })
})
</script>

<style scoped>
/* ── 布局 ─────────────────────────────────────── */
.device-map-view { padding: 20px; }
.header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
.icon-mgr-btn {
  display: flex; align-items: center; gap: 6px;
  padding: 8px 16px; background: var(--primary, #1976D2); color: var(--white, #fff);
  border: none; border-radius: var(--radius-sm, 4px); cursor: pointer;
}
.icon-mgr-btn:hover { background: #1565C0; }

/* ── 统计卡 (T15) ──────────────────────────────── */
.stats-row { display: flex; gap: 12px; margin-bottom: 20px; }
.stat-card {
  flex: 1; background: var(--white, #fff);
  border: 1px solid var(--border-light, #e0e0e0);
  border-radius: var(--radius-md, 6px); padding: 14px;
  transition: box-shadow .15s, border-color .15s;
}
.stat-card.clickable { cursor: pointer; }
.stat-card.clickable:hover {
  box-shadow: 0 2px 8px rgba(25,118,210,.15);
  border-color: var(--primary, #1976D2);
}
.stat-card.active {
  border-color: var(--primary, #1976D2);
  background: rgba(25,118,210,.05);
}
.stat-card .label { color: var(--text-3, #999); font-size: 12px; }
.stat-card .value { font-size: 24px; font-weight: 600; margin-top: 4px; color: var(--text, #333); }

/* ── Tabs ─────────────────────────────────────── */
.mode-tabs { display: flex; gap: 4px; border-bottom: 1px solid var(--border-light, #e0e0e0); margin-bottom: 20px; }
.mode-tabs button {
  padding: 8px 16px; background: transparent; border: none; cursor: pointer;
  border-bottom: 2px solid transparent; color: var(--text-3, #666);
}
.mode-tabs button.active {
  color: var(--primary, #1976D2); border-bottom-color: var(--primary, #1976D2); font-weight: 500;
}

/* ── 设备视角 (T14) ───────────────────────────── */
.device-mode {}

.filter-bar {
  display: flex; gap: 8px; align-items: center; margin-bottom: 12px; flex-wrap: wrap;
}
.filter-select, .filter-input {
  padding: 6px 10px; border: 1px solid var(--border-light, #e0e0e0);
  border-radius: var(--radius-sm, 4px); font-size: 13px; color: var(--text, #333);
  background: var(--white, #fff);
}
.filter-select { min-width: 120px; }
.filter-input { min-width: 180px; }
.filter-select:focus, .filter-input:focus { outline: none; border-color: var(--primary, #1976D2); }

.refresh-btn {
  padding: 6px 16px; background: var(--primary, #1976D2); color: var(--white, #fff);
  border: none; border-radius: var(--radius-sm, 4px); cursor: pointer; font-size: 13px;
}
.refresh-btn:hover { background: #1565C0; }
.refresh-btn:disabled { background: #90CAF9; cursor: not-allowed; }

/* ── 表格 ─────────────────────────────────────── */
.table-wrap { overflow-x: auto; border: 1px solid var(--border-light, #e0e0e0); border-radius: var(--radius-md, 6px); }
.device-table { width: 100%; border-collapse: collapse; font-size: 13px; }
.device-table th, .device-table td {
  padding: 10px 12px; border-bottom: 1px solid var(--border-light, #e0e0e0); text-align: left;
}
.device-table th { background: var(--surface, #f5f5f5); font-weight: 500; color: var(--text, #333); }
.device-table tbody tr:hover { background: rgba(25,118,210,.03); }
.device-table tbody tr:last-child td { border-bottom: none; }
.td-name { font-weight: 500; }
.td-muted { color: var(--text-3, #999); }
.no-icon { color: var(--text-3, #999); }

/* ── 标定状态徽章 ──────────────────────────────── */
.badge {
  display: inline-block; padding: 2px 8px; border-radius: 10px; font-size: 11px; font-weight: 500;
}
.badge-untagged { background: #eee; color: #666; }
.badge-indoor { background: #E3F2FD; color: #1565C0; }
.badge-outdoor { background: #E8F5E9; color: #2E7D32; }
.badge-both { background: #F3E5F5; color: #6A1B9A; }

/* ── 操作按钮 ─────────────────────────────────── */
.action-btn {
  padding: 3px 10px; font-size: 12px;
  border: 1px solid var(--primary, #1976D2); color: var(--primary, #1976D2);
  background: transparent; border-radius: var(--radius-sm, 4px); cursor: pointer;
}
.action-btn:hover { background: var(--primary, #1976D2); color: var(--white, #fff); }

/* ── 分页 ─────────────────────────────────────── */
.pagination {
  display: flex; align-items: center; gap: 8px; justify-content: flex-end;
  margin-top: 12px; font-size: 13px;
}
.pagination button {
  padding: 4px 12px; border: 1px solid var(--border-light, #e0e0e0);
  border-radius: var(--radius-sm, 4px); cursor: pointer; background: var(--white, #fff);
}
.pagination button:disabled { color: var(--text-3, #999); cursor: not-allowed; }
.pagination button:not(:disabled):hover { border-color: var(--primary, #1976D2); color: var(--primary, #1976D2); }
.page-total { color: var(--text-3, #999); }

/* ── 空状态 ───────────────────────────────────── */
.empty-state {
  padding: 60px 20px; text-align: center; color: var(--text-3, #999);
}
.empty-hint { font-size: 12px; margin-top: 4px; }

/* ── Phase B: 室外 GPS 模式 ───────────────────── */
.outdoor-mode {
  display: flex; gap: 12px;
  height: calc(100vh - 280px); min-height: 400px;
}
.outdoor-list {
  flex: 0 0 320px;
  background: var(--white, #fff);
  border: 1px solid var(--border-light, #e0e0e0);
  border-radius: var(--radius-md, 6px);
  padding: 12px; display: flex; flex-direction: column;
  overflow: hidden;
}
.outdoor-list h4 {
  margin: 0 0 12px; font-size: 14px; font-weight: 600;
  display: flex; align-items: center; gap: 8px;
}
.outdoor-count {
  background: var(--primary, #1976D2); color: #fff;
  padding: 1px 8px; border-radius: 10px; font-size: 11px;
}
.outdoor-empty {
  padding: 30px 12px; text-align: center; color: var(--text-3, #999);
  font-size: 13px;
}
.outdoor-hint { font-size: 12px; margin-top: 6px; }
.outdoor-list-items {
  flex: 1; overflow-y: auto; list-style: none; padding: 0; margin: 0;
}
.outdoor-list-item {
  display: flex; align-items: center; gap: 10px;
  padding: 10px 8px; border-bottom: 1px solid var(--border-light, #f0f0f0);
  cursor: pointer; transition: background .15s;
}
.outdoor-list-item:hover { background: rgba(25,118,210,.05); }
.outdoor-list-item:last-child { border-bottom: none; }
.outdoor-fallback-icon { font-size: 22px; width: 28px; text-align: center; }
.outdoor-item-meta { flex: 1; min-width: 0; }
.outdoor-item-name {
  font-size: 13px; font-weight: 500; color: var(--text, #333);
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.outdoor-item-coords {
  font-size: 11px; color: var(--text-3, #999);
  font-family: var(--font-num, monospace);
}
.outdoor-item-status { flex-shrink: 0; }

.outdoor-map-wrap {
  flex: 1; position: relative;
  border: 1px solid var(--border-light, #e0e0e0);
  border-radius: var(--radius-md, 6px); overflow: hidden;
}
.outdoor-map-container { width: 100%; height: 100%; }
.outdoor-tip {
  position: absolute; top: 12px; right: 12px;
  background: rgba(255,255,255,.95);
  padding: 6px 14px; border-radius: 16px;
  font-size: 12px; color: var(--text-2, #666);
  box-shadow: 0 1px 3px rgba(0,0,0,.1);
  z-index: 100; pointer-events: none;
}

/* AMap marker 自定义内容 */
:global(.omap-marker) {
  width: 36px; height: 36px;
  display: flex; align-items: center; justify-content: center;
  background: #fff; border: 2px solid var(--primary, #1976D2);
  border-radius: 50%;
  box-shadow: 0 2px 8px rgba(0,0,0,.2);
  cursor: pointer;
  transition: transform .15s;
}
:global(.omap-marker:hover) { transform: scale(1.15); }
:global(.omap-marker img) {
  width: 26px; height: 26px; object-fit: contain;
}
:global(.omap-marker-fallback) {
  background: var(--primary, #1976D2); color: #fff;
  font-size: 18px;
}

/* ── Phase C: 蓝牙节点模式 ───────────────────── */
.beacon-mode {}
.beacon-stats {
  display: flex; gap: 12px; margin-bottom: 16px;
}
.bs-card {
  flex: 1; background: var(--white, #fff);
  border: 1px solid var(--border-light, #e0e0e0);
  border-radius: var(--radius-md, 6px); padding: 12px 16px;
  display: flex; flex-direction: column; gap: 4px;
}
.bs-label { font-size: 12px; color: var(--text-3, #999); }
.bs-value { font-size: 22px; font-weight: 600; color: var(--text, #333); }
.bs-value.bs-ok { color: #2E7D32; }
.bs-value.bs-warn { color: #E68A00; }
.bs-value.bs-mini { font-size: 14px; font-weight: 500; }

.beacon-tip {
  background: #E8F4FD; color: #1565C0;
  border-left: 3px solid #1976D2;
  padding: 10px 14px; border-radius: 4px;
  font-size: 13px; line-height: 1.6;
  margin-bottom: 16px;
}
.beacon-tip strong { font-weight: 600; }

.beacon-type-badge {
  display: inline-block; padding: 2px 10px; border-radius: 10px;
  font-size: 11px; font-weight: 500;
}
.beacon-type-badge.bt-antenna { background: #FFF3E0; color: #E65100; }
.beacon-type-badge.bt-beacon { background: #E1F5FE; color: #0277BD; }

.td-num { font-family: var(--font-num, monospace); }

/* ── Phase D: 已标定全览模式 ───────────────── */
.overview-mode {
  display: flex; flex-direction: column; gap: 14px;
}
.ov-stats { display: flex; gap: 12px; }
.ov-stat-card {
  flex: 1; background: var(--white, #fff);
  border: 1px solid var(--border-light, #e0e0e0);
  border-radius: var(--radius-md, 6px); padding: 12px 16px;
  display: flex; flex-direction: column; gap: 4px;
}
.ov-label { font-size: 12px; color: var(--text-3, #999); }
.ov-value { font-size: 22px; font-weight: 600; color: var(--text, #333); }
.ov-value.ov-ok { color: #2E7D32; }
.ov-value.ov-warn { color: #2E86AB; }

.ov-floor-selector {
  display: flex; align-items: center; gap: 12px;
  padding: 8px 12px; background: var(--surface, #f5f5f5);
  border-radius: var(--radius-md, 6px);
}
.ov-floor-label { font-weight: 500; font-size: 13px; }
.ov-floor-info { color: var(--text-3, #999); font-size: 13px; }

.ov-floor-canvas {
  position: relative;
  height: 480px;
  background: var(--white, #fff);
  border: 1px solid var(--border-light, #e0e0e0);
  border-radius: var(--radius-md, 6px);
  overflow: hidden;
}
.ov-canvas-empty {
  position: absolute; inset: 0;
  display: flex; align-items: center; justify-content: center;
  color: var(--text-3, #999); font-size: 13px;
}

.ov-outdoor-section {
  background: var(--white, #fff);
  border: 1px solid var(--border-light, #e0e0e0);
  border-radius: var(--radius-md, 6px);
}
.ov-outdoor-summary {
  cursor: pointer; padding: 12px 16px;
  display: flex; justify-content: space-between; align-items: center;
  font-weight: 500;
  list-style: none;
}
.ov-outdoor-summary::-webkit-details-marker { display: none; }
.ov-outdoor-hint { font-size: 12px; color: var(--text-3, #999); font-weight: normal; }
.ov-outdoor-mapbox {
  padding: 0 16px 16px;
}
.ov-outdoor-mapcanvas {
  width: 100%; height: 360px;
  border-radius: var(--radius-sm, 4px);
}

/* ── 其他模式占位 ─────────────────────────────── */
.placeholder-content {
  background: var(--surface, #fafafa); border: 1px dashed #ccc;
  border-radius: var(--radius-md, 6px); padding: 40px; text-align: center; color: #555;
}
</style>

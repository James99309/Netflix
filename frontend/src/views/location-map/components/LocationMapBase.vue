<!--
  LocationMapBase.vue — 可复用地图基础组件 (Sprint 0 2026-05-26 从 LocationMap.vue 拆出).
  浅色 3D AMap + 区域 Polygon + 区域 marker 立体光晕 + 中键旋转 + 屏幕空间命中
  双击 polygon 入室内楼层模式 (inline, 不跳转)
  数据源: /api/areas?project_id=X (含 floors/bounds) + /api/overview/areas/X (含 alarm_severity)

  Props:
    projectId (Number, required) — 当前项目 ID
    readOnly  (Boolean, default false) — 只读模式: 禁用拖拽/缩放/双击进入室内

  Emits:
    area:dblclick  (area)     — 双击了某个区域 polygon
    indoor:enter   (area)     — 进入室内模式 (含只读时的双击通知)
    indoor:exit    ()         — 退出室内模式
    floor:change   (floorId)  — 楼层切换 (预留, 当前未实现楼层切换 UI)
    map:ready      (mapInst)  — AMap 实例就绪

  Expose:
    enterIndoor(area)         — 命令式进入室内
    exitIndoor()              — 命令式退出室内
    switchFloor(floorId)      — 命令式切换楼层 (预留)
    getMarkerLayer()          — 获取 indoorMarkerLayerEl DOM 节点
-->
<template>
  <div class="map-wrap">
    <div ref="mapEl" class="map-container"></div>

    <!-- 室内态雾覆盖 (盖住外部地图) -->
    <div ref="mapFogEl" class="map-fog"
         :class="{ visible: indoorMode || fogOpacity > 0 }"
         :style="{ opacity: fogOpacity > 0 ? fogOpacity : null }"></div>

    <!-- 室内楼层边界 / 平面图 / 室内标记层 -->
    <div ref="floorBoundaryEl" class="floor-boundary"
         :class="{ visible: boundaryVisible, 'has-polygon': boundaryHasPolygon }"></div>
    <div ref="floorPlanOverlayEl" class="floor-plan-overlay"
         :class="{ visible: floorPlanVisible, 'has-polygon': floorPlanHasPolygon }"></div>
    <div ref="indoorMarkerLayerEl" class="indoor-marker-layer"></div>

    <!-- 室内指示器 + 退出按钮 -->
    <div v-if="indoorMode" class="indoor-indicator">
      <span class="indoor-name">{{ indoorBuildingName }}</span>
      <span class="indoor-floor">{{ indoorFloorLabel }}</span>
      <button v-if="!props.readOnly" class="exit-indoor-btn" @click="exitIndoorManual">退出室内</button>
    </div>

    <div v-if="mapLoading" class="map-state">加载中…</div>
    <div v-else-if="!mapLoading && !areas.length" class="map-state">该项目暂无区域</div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, nextTick } from 'vue'
import { api } from '../../../api'

const props = defineProps({
  projectId: { type: Number, required: true },
  readOnly: { type: Boolean, default: false },
  // Sprint 2 (2026-05-28): 业务层 (RealtimePositioning) 自己用 cinematicTransition + IndoorViewEmbedded 接管 indoor 模式时设 true.
  // 设 true 时 dblclick polygon 只 emit area:dblclick, 不做内部 setZoomAndCenter + enterIndoor (避免飞入动画 + AMap 加载提示).
  externalIndoorMount: { type: Boolean, default: false },
  // RTP 定位分布 (2026-05-29): true 时区域 polygon + 标签不显示 alarm_severity 视觉, 统一按 normal 渲染
  suppressAlarm: { type: Boolean, default: false },
  // 2026-06-01: 区域填充透明度缩放 (RTP 传低值让蓝色底色更透, 突出地图上的人员/设备); 默认 1 不变, 不影响其他页面
  areaFillScale: { type: Number, default: 1 },
  // 2026-06-01: 区域色块描边开关 (RTP 传 false 取消描边, 更干净); 默认 true 不影响其他页面
  areaStroke: { type: Boolean, default: true },
  // 2026-06-01: 区域大头针标签只在 zoom > 此值时显示 (RTP 传 16 → ≤16x 聚合时隐藏); 默认 0 = 始终显示
  areaLabelMinZoom: { type: Number, default: 0 },
})

const emit = defineEmits(['area:dblclick', 'indoor:enter', 'indoor:exit', 'floor:change', 'floor:resize', 'map:ready'])

// ===== AMap state =====
const mapEl = ref(null)
const mapFogEl = ref(null)
const floorBoundaryEl = ref(null)
const floorPlanOverlayEl = ref(null)
const indoorMarkerLayerEl = ref(null)

// Sprint 2: 影院过渡 — 允许业务层 (RealtimePositioning + cinematicTransition.js) 编程式设 fog opacity
const fogOpacity = ref(0)  // 0..1, 默认 0 不显示
function setFogOpacity(v) {
  fogOpacity.value = Math.max(0, Math.min(1, v))
}

let map = null
const polygons = []
const markers = []
let hoveredPoly = null
let mapHandlersInstalled = false

// T4c v2: 区域基准层图纸叠加 (AMap.ImageLayer, 3D 透视自动)
//   存放: { areaId → { layer: AMap.ImageLayer, imgUrl: blob URL } } 用于清理
const groundImages = new globalThis.Map()

// ===== Area data =====
const areas = ref([])
const _cachedAreas = ref([])  // 含 floors / bounds / layerTransform, 室内模式用
const buildings = ref([])
const mapLoading = ref(false)
const selectedAreaId = ref(null)

// ===== Indoor state =====
const INDOOR_ZOOM = 19
const indoorMode = ref(false)
const floorPlanVisible = ref(false)
const floorPlanHasPolygon = ref(false)
const boundaryVisible = ref(false)
const boundaryHasPolygon = ref(false)
const indoorBuildingName = ref('')
const indoorFloorLabel = ref('')
let activeBuilding = null
let _outdoorBldg = null
let _savedPitch = null
// Sprint 1: 当前 indoor 楼层对象 (含 scale/image_width/image_height 供 floorWorldToPixel 使用)
const currentFloor = ref(null)

// ===== Severity color =====
const SEVERITY_STYLE = {
  critical: { fillColor: '#ef4444', strokeColor: '#dc2626', opacity: 0.45 },
  high:     { fillColor: '#f59e0b', strokeColor: '#d97706', opacity: 0.40 },
  medium:   { fillColor: '#eab308', strokeColor: '#ca8a04', opacity: 0.35 },
  low:      { fillColor: '#06b6d4', strokeColor: '#0891b2', opacity: 0.30 },
  normal:   { fillColor: '#06b6d4', strokeColor: '#0891b2', opacity: 0.25 },
}

// ===== Area select / highlight =====
function selectArea(a) {
  if (!a || !a.id) return
  if (selectedAreaId.value === a.id) {
    clearAreaSelection()
    return
  }
  selectedAreaId.value = a.id
  _refreshAreaHighlight()
}
function clearAreaSelection() {
  if (!selectedAreaId.value) return
  selectedAreaId.value = null
  _refreshAreaHighlight()
}
function _refreshAreaHighlight() {
  for (const p of polygons) {
    if (!p?._areaRef) continue
    if (p._areaRef.id === selectedAreaId.value) {
      try {
        p.setOptions({
          strokeColor: '#06b6d4',
          strokeWeight: 5,
          strokeOpacity: 1,
          fillOpacity: Math.min(0.75, (p._origStyle.fillOpacity || 0.3) + 0.35),
        })
      } catch (_) {}
    } else {
      try { p.setOptions(p._origStyle) } catch (_) {}
    }
  }
}

// ===== Screen-space hit test =====
function _projectPath(lnglatPath) {
  if (!map || !window.AMap || !Array.isArray(lnglatPath)) return null
  const out = []
  for (const pt of lnglatPath) {
    const lng = Array.isArray(pt) ? pt[0] : pt?.lng ?? pt?.[0]
    const lat = Array.isArray(pt) ? pt[1] : pt?.lat ?? pt?.[1]
    if (typeof lng !== 'number' || typeof lat !== 'number') return null
    let pix
    try { pix = map.lngLatToContainer(new window.AMap.LngLat(lng, lat)) } catch (_) { return null }
    if (!pix || typeof pix.x !== 'number' || typeof pix.y !== 'number') return null
    out.push({ x: pix.x, y: pix.y })
  }
  return out.length >= 3 ? out : null
}
function _pixInScreenPath(px, py, path) {
  if (!Array.isArray(path) || path.length < 3) return false
  let inside = false
  const n = path.length
  for (let i = 0, j = n - 1; i < n; j = i++) {
    const xi = path[i].x, yi = path[i].y, xj = path[j].x, yj = path[j].y
    const intersect = ((yi > py) !== (yj > py)) &&
                      (px < ((xj - xi) * (py - yi)) / (yj - yi) + xi)
    if (intersect) inside = !inside
  }
  return inside
}
function _findPolyAtPixel(px, py) {
  const cache = new globalThis.Map()
  for (const p of polygons) {
    const lnglatPath = p?._areaRef?.boundary_polygon
    if (!lnglatPath) continue
    let screenPath = cache.get(p)
    if (!screenPath) {
      screenPath = _projectPath(lnglatPath)
      if (screenPath) cache.set(p, screenPath)
    }
    if (screenPath && _pixInScreenPath(px, py, screenPath)) return p
  }
  return null
}
function _applyHoverStyle(poly) {
  if (!poly || !poly._origStyle) return
  if (selectedAreaId.value === poly._areaRef?.id) return
  try {
    poly.setOptions({
      strokeColor: '#67e8f9',
      strokeWeight: 4,
      strokeOpacity: 1,
      fillOpacity: Math.min(0.65, (poly._origStyle.fillOpacity || 0.3) + 0.2),
    })
  } catch (_) {}
}
function _restorePolyStyle(poly) {
  if (!poly || !poly._origStyle) return
  if (selectedAreaId.value === poly._areaRef?.id) return
  try { poly.setOptions(poly._origStyle) } catch (_) {}
}

// ===== Middle-mouse rotate =====
function _setupMiddleMouseRotate() {
  if (!mapEl.value || !map) return
  let dragging = false
  let sX = 0, sY = 0, sRot = 0, sPitch = 50

  mapEl.value.addEventListener('mousedown', (e) => {
    if (e.button !== 1) return
    e.preventDefault()
    dragging = true
    sX = e.clientX; sY = e.clientY
    try { sRot = map.getRotation ? map.getRotation() : 0 } catch (_) { sRot = 0 }
    try { sPitch = map.getPitch ? map.getPitch() : 50 } catch (_) { sPitch = 50 }
  })
  window.addEventListener('mousemove', (e) => {
    if (!dragging) return
    e.preventDefault()
    const dx = e.clientX - sX
    const dy = e.clientY - sY
    try { map.setRotation && map.setRotation(sRot - dx * 0.5) } catch (_) {}
    try { map.setPitch && map.setPitch(Math.max(0, Math.min(83, sPitch - dy * 0.3))) } catch (_) {}
  })
  window.addEventListener('mouseup', (e) => {
    if (e.button === 1) dragging = false
  })
  mapEl.value.addEventListener('contextmenu', (e) => e.preventDefault())
}

// ===== Map event handlers =====
function _installMapHandlers() {
  if (!map || mapHandlersInstalled) return
  mapHandlersInstalled = true

  map.on('mousemove', (e) => {
    if (!mapEl.value) return
    const px = e?.pixel?.x, py = e?.pixel?.y
    if (px == null) return
    const poly = _findPolyAtPixel(px, py)
    if (poly === hoveredPoly) return
    if (hoveredPoly) _restorePolyStyle(hoveredPoly)
    if (poly) _applyHoverStyle(poly)
    hoveredPoly = poly
    mapEl.value.style.cursor = poly ? 'pointer' : ''
  })

  map.on('click', (e) => {
    const px = e?.pixel?.x, py = e?.pixel?.y
    if (px == null) return
    const poly = _findPolyAtPixel(px, py)
    if (!poly) return
    const a = poly._areaRef
    if (poly._clickTimer) clearTimeout(poly._clickTimer)
    poly._clickTimer = setTimeout(() => {
      poly._clickTimer = null
      selectArea(a)
    }, 250)
  })

  map.on('dblclick', (e) => {
    const px = e?.pixel?.x, py = e?.pixel?.y
    if (px == null) return
    const poly = _findPolyAtPixel(px, py)
    if (!poly) return
    if (poly._clickTimer) { clearTimeout(poly._clickTimer); poly._clickTimer = null }
    enterIndoorViaPolygon(poly._areaRef)
  })

  _setupMiddleMouseRotate()
}

// ===== AMap init =====
function initMap() {
  // NOTE (memory feedback_lucide_map_shadow): 不能 import { Map } from 'lucide-vue-next', 用 globalThis.Map
  if (!mapEl.value || map) return
  map = new window.AMap.Map(mapEl.value, {
    viewMode: '3D',
    pitch: 30,           // 5/24 调: 50→30, 让地平线推远, 天空带变窄 (AMap 3D 模式天空无法关闭)
    pitchEnable: false,
    rotateEnable: false,
    dragEnable: true,
    zoomEnable: true,
    keyboardEnable: true,
    doubleClickZoom: false,
    zoom: 17,            // 5/24 调: 16→17, 拉近视角, 进一步压缩天空可见区
    zooms: [12, 20],     // Sprint 1 调: 15→12 为支持 §3.7 cluster (阈值 14), 接受低 zoom 时少量天空
    center: [121.473701, 31.230416],
    mapStyle: 'amap://styles/light',
    skyColor: '#f0f4f8',  // 跟 .map-wrap 浅灰背景同色, 残余天空视觉融合
  })

  // readOnly: 禁用所有交互
  if (props.readOnly) {
    map.setStatus({ dragEnable: false, zoomEnable: false, doubleClickZoom: false, keyboardEnable: false })
  }

  _installMapHandlers()

  map.on('complete', () => {
    map.on('mapmove', syncOverlays)
    map.on('zoomchange', syncOverlays)
    map.on('pitchchange', syncOverlays)
    map.on('zoomend', checkIndoorState)
    map.on('moveend', checkIndoorState)
    // 2026-06-01: 区域大头针标签按 zoom 显隐
    map.on('zoomchange', _applyAreaLabelVisibility)
    map.on('zoomend', _applyAreaLabelVisibility)
    // 2026-06-05 修 #4: 楼层底图层按 zoom 显隐 (低 zoom 隐藏, 缓解广域卡顿)
    map.on('zoomchange', _applyOverlayVisibility)
    map.on('zoomend', _applyOverlayVisibility)
    emit('map:ready', map)
  })
}

async function initMapWhenReady() {
  for (let i = 0; i < 50; i++) {
    if (window.AMap && window.AMap.Map) break
    await new Promise(r => setTimeout(r, 100))
  }
  if (!window.AMap || !window.AMap.Map) {
    console.error('[LocationMapBase] AMap SDK 加载失败')
    return
  }
  initMap()
  await loadAreas()
  drawAreas(true)
}

// ===== T4c v4: 区域基准层图纸 (Canvas 按 boundary_polygon 裁切 + 旋转 → AMap.ImageLayer) =====
async function clipImageByPolygon(srcUrl, imgW, imgH, polygonGeo, lt) {
  const rotate = Number(lt?.rotate) || 0
  const hasPoly = Array.isArray(polygonGeo) && polygonGeo.length >= 3
  if (!hasPoly && !rotate) return srcUrl
  const img = new Image()
  await new Promise((res) => { img.onload = res; img.onerror = res; img.src = srcUrl })
  const canvas = document.createElement('canvas')
  canvas.width = imgW; canvas.height = imgH
  const ctx = canvas.getContext('2d')
  if (!ctx) return srcUrl
  const swLng = lt.sw[0], swLat = lt.sw[1]
  const neLng = lt.ne[0], neLat = lt.ne[1]
  const dLng = (neLng - swLng) || 1
  const dLat = (neLat - swLat) || 1

  if (hasPoly) {
    ctx.beginPath()
    polygonGeo.forEach((pt, i) => {
      const lng = Array.isArray(pt) ? pt[0] : pt.lng
      const lat = Array.isArray(pt) ? pt[1] : pt.lat
      const px = (lng - swLng) / dLng * imgW
      const py = (neLat - lat) / dLat * imgH
      if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py)
    })
    ctx.closePath()
    ctx.clip()
  }

  ctx.save()
  ctx.translate(imgW / 2, imgH / 2)
  ctx.rotate(rotate * Math.PI / 180)
  ctx.translate(-imgW / 2, -imgH / 2)
  ctx.drawImage(img, 0, 0, imgW, imgH)
  ctx.restore()

  return await new Promise(resolve => {
    canvas.toBlob(blob => resolve(blob ? URL.createObjectURL(blob) : srcUrl), 'image/png')
  })
}

async function loadAreaOverlays() {
  if (!map || !window.AMap || !props.projectId) return
  const Ctor = window.AMap.ImageLayer
  if (!Ctor) {
    console.warn('[LocationMapBase] AMap.ImageLayer 不可用')
    return
  }
  const list = _cachedAreas.value
  if (!Array.isArray(list) || list.length === 0) return

  const token = localStorage.getItem('netflex_token')
  let added = 0
  for (const area of list) {
    if (groundImages.has(area.id)) continue
    const lt = area.layerTransform
    if (!Array.isArray(lt?.sw) || !Array.isArray(lt?.ne)) continue
    const floors = area.floors || []
    if (!floors.length) continue
    const sorted = [...floors].sort((a, b) => (a.floor_num ?? 999) - (b.floor_num ?? 999))
    const basis = sorted.find(f => f.is_basis) || sorted.find(f => f.floor_num === 1) || sorted[0]
    if (!basis) continue
    try {
      const resp = await fetch(`/api/floors/${basis.id}/image`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      })
      if (!resp.ok) { console.warn('[LocationMapBase] 拉图纸失败', basis.id, resp.status); continue }
      const blob = await resp.blob()
      const rawUrl = URL.createObjectURL(blob)
      const _img = new Image()
      await new Promise(res => { _img.onload = res; _img.onerror = res; _img.src = rawUrl })
      const imgW = _img.naturalWidth || basis.image_width || 1000
      const imgH = _img.naturalHeight || basis.image_height || 1000
      const polyGeo = area.boundary_polygon || area.boundaryPolygon || []
      const clippedUrl = await clipImageByPolygon(rawUrl, imgW, imgH, polyGeo, lt)
      if (clippedUrl !== rawUrl) {
        try { URL.revokeObjectURL(rawUrl) } catch (_) {}
      }
      const bounds = new window.AMap.Bounds(
        new window.AMap.LngLat(lt.sw[0], lt.sw[1]),
        new window.AMap.LngLat(lt.ne[0], lt.ne[1]),
      )
      const layer = new Ctor({
        url: clippedUrl,
        bounds,
        opacity: 1,
        zIndex: 130,
      })
      map.add(layer)
      groundImages.set(area.id, { layer, imgUrl: clippedUrl })
      added++
    } catch (err) { console.warn('[LocationMapBase] overlay 失败', area.id, err) }
  }
  if (added > 0) console.log('[LocationMapBase] 基准层图纸加载完成, 共', added, '个')
  // 2026-06-05 修 #4: 按当前 zoom 立即应用底图显隐 (低 zoom 进来直接隐藏, 不等首次 zoom 事件)
  _applyOverlayVisibility()
}

// ===== Area loading (双接口合并) =====
async function loadAreas() {
  if (!props.projectId) return
  mapLoading.value = true
  try {
    // 双接口: /api/areas (含 floors/bounds/boundaryPolygon/layerTransform) + /api/overview/areas (含 alarm_severity)
    const [fullAreas, overviewAreas] = await Promise.all([
      api.get(`/api/areas?project_id=${props.projectId}`),
      api.get(`/api/overview/areas/${props.projectId}`),
    ])
    const sevById = new globalThis.Map()
    for (const oa of overviewAreas || []) {
      sevById.set(oa.id, oa.alarm_severity || 'normal')
    }
    _cachedAreas.value = fullAreas || []
    // 给地图渲染用的 areas 数组: 含 boundary_polygon (geo) + center_lng/lat + alarm_severity
    areas.value = (fullAreas || []).map(a => ({
      id: a.id,
      name: a.name,
      boundary_polygon: a.boundaryPolygon || a.boundary_polygon || null,
      center_lng: a.center?.[0] ?? a.center_lng ?? null,
      center_lat: a.center?.[1] ?? a.center_lat ?? null,
      alarm_severity: sevById.get(a.id) || 'normal',
    }))
    buildings.value = convertAreasToBuildings(_cachedAreas.value)
    _outdoorBldg = buildings.value.find(b => b.fromConfig) || null
  } catch (e) {
    console.error('[LocationMapBase] loadAreas failed', e)
    areas.value = []
    _cachedAreas.value = []
    buildings.value = []
  } finally {
    mapLoading.value = false
  }
}

// ===== Area draw =====
function drawAreas(fit = false) {
  if (!map || !window.AMap) return
  for (const p of polygons) map.remove(p)
  for (const m of markers) map.remove(m)
  polygons.length = 0; markers.length = 0
  hoveredPoly = null

  for (const a of areas.value) {
    if (!Array.isArray(a.boundary_polygon) || a.boundary_polygon.length < 3) continue
    const effSeverity = props.suppressAlarm ? 'normal' : a.alarm_severity
    const style = SEVERITY_STYLE[effSeverity] || SEVERITY_STYLE.normal
    const fillOp = style.opacity * props.areaFillScale   // 2026-06-01: RTP 调透明度突出人员
    const strokeW = props.areaStroke ? 2 : 0             // 2026-06-01: RTP 取消区域描边
    const poly = new window.AMap.Polygon({
      path: a.boundary_polygon,
      strokeColor: style.strokeColor,
      strokeWeight: strokeW,
      strokeOpacity: 0.9,
      fillColor: style.fillColor,
      fillOpacity: fillOp,
      bubble: true,
    })
    poly._origStyle = {
      strokeColor: style.strokeColor,
      strokeWeight: strokeW,
      strokeOpacity: 0.9,
      fillColor: style.fillColor,
      fillOpacity: fillOp,
    }
    poly._areaRef = a
    map.add(poly)
    polygons.push(poly)

    if (a.center_lng != null && a.center_lat != null) {
      const sevLabel = (props.suppressAlarm || a.alarm_severity === 'normal')
        ? ''
        : `<span class="sev-dot ${a.alarm_severity}"></span>`
      const mk = new window.AMap.Marker({
        position: [a.center_lng, a.center_lat],
        offset: new window.AMap.Pixel(-60, -82),
        content: `
          <div class="area-pin-stack">
            <div class="area-label">${sevLabel}<span class="name">${a.name}</span></div>
            <div class="area-pin-stick"></div>
            <div class="area-pin-base"></div>
          </div>
        `,
      })
      map.add(mk)
      markers.push(mk)
    }
  }

  if (fit) fitMapToAreas()
  if (selectedAreaId.value) _refreshAreaHighlight()
  _applyAreaLabelVisibility()
}

// 2026-06-01: 区域大头针标签按 zoom 显隐 (RTP: >16x 显示, ≤16x 聚合时隐藏)
function _applyAreaLabelVisibility() {
  if (!map || !props.areaLabelMinZoom) return
  const z = map.getZoom?.() ?? 99
  const show = Math.round(z) > props.areaLabelMinZoom   // 跟工具栏显示的 "Nx" 一致
  for (const mk of markers) { show ? mk.show?.() : mk.hide?.() }
}

// 2026-06-05 修 #4 (卡顿): 楼层底图 AMap.ImageLayer 在 3D 俯视下逐帧重投影开销大,
// 低 zoom 广域时所有区域底图同时可见 → 平移缩放卡顿 (实时定位/历史轨迹共有).
// 底图只在放大进入单区域时才有意义, 故 ≤OVERLAY_MIN_ZOOM 时隐藏全部底图层, 放大后恢复.
const OVERLAY_MIN_ZOOM = 16
function _applyOverlayVisibility() {
  if (!map) return
  const z = Math.round(map.getZoom?.() ?? 99)
  const show = z > OVERLAY_MIN_ZOOM
  for (const { layer } of groundImages.values()) {
    try { show ? layer.show?.() : layer.hide?.() } catch (_) {}
  }
}

function fitMapToAreas() {
  if (!map || !areas.value?.length) return
  let minLng = Infinity, maxLng = -Infinity, minLat = Infinity, maxLat = -Infinity
  for (const a of areas.value) {
    if (!Array.isArray(a.boundary_polygon)) continue
    for (const p of a.boundary_polygon) {
      const lng = Array.isArray(p) ? p[0] : p?.lng
      const lat = Array.isArray(p) ? p[1] : p?.lat
      if (lng == null || lat == null) continue
      if (lng < minLng) minLng = lng
      if (lng > maxLng) maxLng = lng
      if (lat < minLat) minLat = lat
      if (lat > maxLat) maxLat = lat
    }
  }
  if (minLng === Infinity) return
  const padding = 0.001
  try {
    map.setBounds(new window.AMap.Bounds(
      [minLng - padding, minLat - padding],
      [maxLng + padding, maxLat + padding],
    ))
  } catch (_) {
    map.setCenter([(minLng + maxLng) / 2, (minLat + maxLat) / 2])
  }
}

// ===== Indoor mode =====
function convertAreasToBuildings(areasArr) {
  return (areasArr || [])
    .filter(a => ((a.floors && a.floors.length > 0) || a.boundaryPolygon) && a.bounds)
    .map(a => {
      const floorsObj = {}
      ;(a.floors || []).forEach(f => { floorsObj[f.name] = { label: f.name, id: f.id, floor_num: f.floor_num } })
      // Sprint 1 修订: 默认楼层优先 is_basis=true (1F 通常标基准), 否则按 floor_num 升序找首个非负, 兜底 [0]
      const basis = (a.floors || []).find(f => f.is_basis)
      const sortedPositive = (a.floors || []).filter(f => (f.floor_num ?? 0) >= 1).sort((x, y) => (x.floor_num || 0) - (y.floor_num || 0))
      const defaultFloor = basis || sortedPositive[0] || (a.floors || [])[0]
      return {
        id: 'cfg_' + a.id,
        name: a.name,
        center: a.center,
        sw: a.bounds.sw,
        ne: a.bounds.ne,
        currentFloor: defaultFloor?.name || null,
        floors: floorsObj,
        rotate: a.layerTransform?.rotate || 0,
        fromConfig: true,
        boundaryPolygon: a.boundaryPolygon || null,
        hasFloorPlans: (a.floors || []).some(f => f.hasFloorPlan),
      }
    })
}

function positionFloorPlan(building) {
  if (!building || !map || !building.sw || !building.ne) return
  const fpDiv = floorPlanOverlayEl.value
  const bdDiv = floorBoundaryEl.value
  const mkDiv = indoorMarkerLayerEl.value
  if (!fpDiv || !bdDiv || !mkDiv) return

  const swPx = map.lngLatToContainer(new window.AMap.LngLat(building.sw[0], building.sw[1]))
  const nePx = map.lngLatToContainer(new window.AMap.LngLat(building.ne[0], building.ne[1]))
  const left = Math.min(swPx.x, nePx.x) + 'px'
  const top  = Math.min(swPx.y, nePx.y) + 'px'
  const w    = Math.abs(nePx.x - swPx.x) + 'px'
  const h    = Math.abs(nePx.y - swPx.y) + 'px'
  const rotate = building.rotate || 0
  const tf = rotate ? `rotate(${rotate}deg)` : ''

  for (const div of [fpDiv, bdDiv, mkDiv]) {
    div.style.left = left; div.style.top = top
    div.style.width = w; div.style.height = h
    div.style.transform = tf; div.style.transformOrigin = 'center center'
  }
}

async function enterIndoor(building) {
  if (indoorMode.value && activeBuilding === building) return
  if (!building?.hasFloorPlans) return

  const fpDiv = floorPlanOverlayEl.value
  const bdDiv = floorBoundaryEl.value
  if (!fpDiv || !bdDiv) return

  indoorMode.value = true
  activeBuilding = building
  _savedPitch = map.getPitch()
  map.setPitch(0)

  const cfgArea = _cachedAreas.value.find(a => 'cfg_' + a.id === building.id)
  const cfgFloor = cfgArea?.floors?.find(f => f.name === building.currentFloor)
  if (cfgFloor?.hasFloorPlan) {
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

  positionFloorPlan(building)
  floorPlanVisible.value = true
  boundaryVisible.value = true

  indoorBuildingName.value = building.name
  const floor = building.floors[building.currentFloor]
  indoorFloorLabel.value = floor?.label || '-'

  // Sprint 1: 记录当前楼层对象 (供 floorWorldToPixel 使用)
  currentFloor.value = cfgFloor || null
  emit('indoor:enter', cfgArea || building)
  // Sprint 1: 通知 RealtimePositioning 重算 indoor marker 像素 (依赖 floorWorldToPixel)
  await nextTick()
  emit('floor:resize')
}

function exitIndoor() {
  if (!indoorMode.value) return
  const fpDiv = floorPlanOverlayEl.value
  const bdDiv = floorBoundaryEl.value

  indoorMode.value = false
  activeBuilding = null

  try { map.setPitch(_savedPitch ?? 50) } catch (_) {}

  floorPlanVisible.value = false
  floorPlanHasPolygon.value = false
  if (fpDiv) fpDiv.style.clipPath = ''
  boundaryVisible.value = false
  boundaryHasPolygon.value = false
  if (bdDiv) bdDiv.innerHTML = ''

  currentFloor.value = null  // Sprint 1: 清除楼层引用
  emit('indoor:exit')
  emit('floor:resize')  // Sprint 1: 通知业务层 indoor markers 已失效
}

function exitIndoorManual() {
  exitIndoor()
  try { map.setZoomAndCenter(16, [areas.value[0]?.center_lng ?? 121.47, areas.value[0]?.center_lat ?? 31.23]) } catch (_) {}
  fitMapToAreas()
}

function enterIndoorViaPolygon(area) {
  emit('area:dblclick', area)

  // readOnly: 通知父组件但不切入室内模式
  if (props.readOnly) return
  // Sprint 2: 业务层接管 indoor 模式 (cinematicTransition + IndoorViewEmbedded), 不走内部 setZoomAndCenter + enterIndoor
  if (props.externalIndoorMount) return

  const building = buildings.value.find(b => b.id === 'cfg_' + area.id)
  if (!building) {
    console.warn('[LocationMapBase] 区域无楼层数据, 无法进入室内', area)
    return
  }
  try {
    map.setPitch(0)
    map.setZoomAndCenter(INDOOR_ZOOM, [area.center_lng, area.center_lat])
  } catch (_) {}
  setTimeout(() => {
    enterIndoor(building).catch(e => console.error('[LocationMapBase] enterIndoor failed', e))
  }, 500)
}

// Sprint 1 实施: switchFloor — 切换当前 indoor 楼层 (重载图片 / clipPath / boundary / currentFloor ref)
async function switchFloor(floorId) {
  if (!indoorMode.value || !activeBuilding) {
    console.warn('[LocationMapBase] switchFloor ignored: not in indoor mode')
    return
  }
  const cfgArea = _cachedAreas.value.find(a => 'cfg_' + a.id === activeBuilding.id)
  const cfgFloor = cfgArea?.floors?.find(f => f.id === floorId)
  if (!cfgFloor) {
    console.warn('[LocationMapBase] switchFloor: floor not found', floorId, 'in area', cfgArea?.id)
    return
  }

  const fpDiv = floorPlanOverlayEl.value
  const bdDiv = floorBoundaryEl.value
  if (!fpDiv || !bdDiv) return

  // 切楼层时清旧 image + clipPath, 设新的
  if (cfgFloor.hasFloorPlan) {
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
  } else {
    fpDiv.style.backgroundImage = ''
    fpDiv.style.clipPath = ''
    floorPlanHasPolygon.value = false
    boundaryHasPolygon.value = false
    bdDiv.innerHTML = ''
  }

  // 同步 activeBuilding.currentFloor (用于下次 enterIndoor 比较) + indoorFloorLabel + currentFloor ref
  activeBuilding.currentFloor = cfgFloor.name
  indoorFloorLabel.value = cfgFloor.name
  currentFloor.value = cfgFloor

  emit('floor:change', floorId)
  await nextTick()
  emit('floor:resize')
}

function syncOverlays() {
  if (!indoorMode.value || !activeBuilding) return
  positionFloorPlan(activeBuilding)
}

function checkIndoorState() {
  if (!map || !indoorMode.value) return
  const zoom = map.getZoom()
  // Sprint 1 调: 17→14, 跟 cluster 阈值对齐. 室内模式下用户可缩放/拖动而不会被踢出, 只在真缩到城市级才退
  if (zoom < 14) exitIndoor()
}

// ===== Lifecycle =====
// Sprint 1: 合并 resize handler — 同时触发 fitMapToAreas 和 floor:resize
function _onWindowResize() {
  fitMapToAreas()
  emit('floor:resize')
}

onMounted(() => {
  // NOTE: document.title 由父级路由 view 设置, base 组件不动
  initMapWhenReady().then(() => loadAreaOverlays())
  window.addEventListener('resize', _onWindowResize)
})
onUnmounted(() => {
  window.removeEventListener('resize', _onWindowResize)
  // T4c v2: 移除 ImageLayer + 释放 blob URLs (memory: 避免内存泄漏)
  for (const { layer, imgUrl } of groundImages.values()) {
    if (map && layer) { try { map.remove(layer) } catch (_) {} }
    if (imgUrl) { try { URL.revokeObjectURL(imgUrl) } catch (_) {} }
  }
  groundImages.clear()
  if (map) {
    try { map.destroy() } catch (_) {}
    map = null
  }
})

// ===== Sprint 1: 业务层访问底层资源 =====
function getMapInstance() {
  return map
}

// 2026-06-01: 镜头拉近假动作 — 对 AMap 挂载层 (.map-container = mapEl) 做 CSS scale.
//   originPx={x,y} 屏幕像素: 设 transform-origin + transition + scale; originPx=null: 瞬时复位.
//   .map-wrap overflow:hidden 裁掉放大溢出; .map-fog 是兄弟层不被缩放, 正好盖白.
function setMapScale(originPx, scale, durationMs = 0) {
  const el = mapEl.value
  if (!el) return
  if (originPx) {
    el.style.transformOrigin = `${originPx.x}px ${originPx.y}px`
    el.style.transition = durationMs > 0 ? `transform ${durationMs}ms cubic-bezier(0.22, 0.61, 0.36, 1)` : 'none'
    el.style.transform = `scale(${scale})`
  } else {
    el.style.transition = 'none'
    el.style.transform = 'none'
    el.style.transformOrigin = ''
  }
}

// 2026-06-01: 区域中心 → 屏幕像素 (拉近 origin 用); 取不到退回容器中心.
function getAreaScreenPoint(area) {
  const el = mapEl.value
  const fallback = () => {
    const r = el?.getBoundingClientRect()
    return r ? { x: r.width / 2, y: r.height / 2 } : null
  }
  if (!map || !area) return fallback()
  const lng = area.center?.[0] ?? area.center_lng ?? area.bounds?.center?.[0]
  const lat = area.center?.[1] ?? area.center_lat ?? area.bounds?.center?.[1]
  if (lng == null || lat == null) return fallback()
  try {
    const px = map.lngLatToContainer(new window.AMap.LngLat(lng, lat))
    return { x: px.x, y: px.y }
  } catch (_) {
    return fallback()
  }
}

/**
 * 当前 indoor 楼层米坐标 → marker 容器内像素坐标.
 * 楼层米尺度推导: image_width / scale (= 楼层图纸的米宽度), image_height / scale.
 *   scale 单位 px/m, 由后端 Floor.to_dict() 返回.
 *   pixelX = x * (overlayWidthPx / floorWidthMeters)
 *   pixelY = y * (overlayHeightPx / floorHeightMeters)
 * 若 scale 或 image_width/height 缺失, 退化为 1px=1m (视觉会偏但不崩).
 */
function floorWorldToPixel(x, y) {
  const overlay = floorPlanOverlayEl.value
  if (!overlay || !currentFloor.value) return { px: 0, py: 0 }
  const rect = overlay.getBoundingClientRect()
  const layerRect = indoorMarkerLayerEl.value?.getBoundingClientRect()
  if (!layerRect) return { px: 0, py: 0 }
  // 楼层米尺度由 scale (px/m) + 图纸像素尺寸推导, 缺失则退化为 1px=1m
  const scale = Number(currentFloor.value.scale) || 0
  const imgW = Number(currentFloor.value.image_width) || 0
  const imgH = Number(currentFloor.value.image_height) || 0
  const widthM = (scale > 0 && imgW > 0) ? imgW / scale : rect.width
  const heightM = (scale > 0 && imgH > 0) ? imgH / scale : rect.height
  // 图纸在 marker layer 内的偏移
  const offsetX = rect.left - layerRect.left
  const offsetY = rect.top - layerRect.top
  return {
    px: offsetX + (x / widthM) * rect.width,
    py: offsetY + (y / heightM) * rect.height,
  }
}

function getCurrentFloor() {
  return currentFloor.value
}

defineExpose({
  enterIndoor: enterIndoorViaPolygon,
  exitIndoor: exitIndoorManual,
  switchFloor,
  getMarkerLayer() { return indoorMarkerLayerEl.value },
  getMapInstance,
  floorWorldToPixel,
  getCurrentFloor,
  setFogOpacity,                                  // Sprint 2: 影院过渡 fog 控制
  getMapContainer() { return mapEl.value },       // Sprint 2: marker 钉位 (Tooltip 用)
  getCachedAreas() { return _cachedAreas.value }, // Sprint 2 调优: 业务层 preload floor image 用 (含 floors/bounds)
  fitMapToAreas,                                  // Sprint 3.2: MapToolbar "复位" 按钮用
  setMapScale,                                    // 2026-06-01: 镜头拉近假动作
  getAreaScreenPoint,                             // 2026-06-01: 区域中心屏幕像素 (拉近 origin)
})
</script>

<style scoped>
.map-wrap {
  position: relative;
  height: 100%;
  width: 100%;
  overflow: hidden;
  background: #f0f4f8;
}
.map-container {
  position: absolute; inset: 0;
}

/* 室内态雾覆盖 */
.map-fog {
  position: absolute; inset: 0;
  background: rgba(245, 247, 250, 0.85);
  backdrop-filter: blur(2px);
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.4s ease;
  z-index: 5;
}
.map-fog.visible {
  opacity: 1;
  /* Sprint 1: 不再拦截鼠标事件, 允许 indoor 模式下拖拽 / 缩放 map (原 auto 会让雾吞掉所有 input) */
  pointer-events: none;
}

/* 楼层边界 / 平面图 / 标记层 */
.floor-boundary, .floor-plan-overlay, .indoor-marker-layer {
  position: absolute;
  pointer-events: none;
  opacity: 0;
  transition: opacity 0.4s ease;
  z-index: 6;
}
.floor-boundary.visible, .floor-plan-overlay.visible {
  opacity: 1;
}
.floor-plan-overlay {
  background-size: contain;
  background-repeat: no-repeat;
  background-position: center;
  z-index: 7;
}
.indoor-marker-layer {
  z-index: 8;
  /* Sprint 1: layer 本身不拦截鼠标事件 (原 auto 让整张 floor 区域吃 map drag/zoom), 单 .rt-marker 默认 auto 已可点击 */
  pointer-events: none;
  /* Sprint 1 critical fix: 跟 .floor-boundary/.floor-plan-overlay 共享 opacity:0 默认值, 但 layer 自身没 .visible class 触发器 → markers 永远不可见. 强制 opacity:1 让 markers 始终可见. */
  opacity: 1 !important;
}

/* 室内指示器 */
.indoor-indicator {
  position: absolute;
  top: 16px; left: 50%; transform: translateX(-50%);
  display: flex; align-items: center; gap: 10px;
  padding: 8px 14px;
  background: rgba(15, 20, 36, 0.92);
  color: #e5e7eb;
  border-radius: 18px;
  box-shadow: 0 4px 16px rgba(0,0,0,0.25);
  font-size: 13px;
  z-index: 10;
}
.indoor-indicator .indoor-name {
  font-weight: 500;
}
.indoor-indicator .indoor-floor {
  color: #06b6d4;
  font-size: 12px;
  padding-left: 8px;
  border-left: 1px solid rgba(255,255,255,0.2);
}
.exit-indoor-btn {
  margin-left: 4px;
  padding: 4px 12px;
  border: 1px solid rgba(255,255,255,0.2);
  background: transparent;
  color: #e5e7eb;
  font-size: 12px;
  border-radius: 12px;
  cursor: pointer;
}
.exit-indoor-btn:hover {
  background: rgba(255,255,255,0.1);
}

.map-state {
  position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%);
  color: #475569; font-size: 14px;
  padding: 12px 20px; background: rgba(255,255,255,0.9); border-radius: 8px;
  border: 1px solid rgba(0,0,0,0.06);
  z-index: 4;
}
</style>

<!-- 非 scoped style: AMap.Marker.content 里的 HTML 不受 scoped 影响, 必须放外层 -->
<style>
.area-pin-stack {
  display: flex; flex-direction: column; align-items: center;
  width: 120px;
  pointer-events: none;
}
.area-label {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 4px 10px; background: rgba(15, 20, 36, 0.92);
  border: 1px solid rgba(6, 182, 212, 0.5); border-radius: 16px;
  color: #e5e7eb; font-size: 12px; font-weight: 500;
  white-space: nowrap;
  box-shadow: 0 4px 12px rgba(0,0,0,0.4), 0 0 12px rgba(6,182,212,0.25);
}
.area-label .name { color: #e5e7eb; }
.area-label .sev-dot {
  width: 7px; height: 7px; border-radius: 50%;
  animation: sev-pulse 1.5s ease-in-out infinite;
}
.area-pin-stick {
  width: 1.5px; height: 56px;
  background: linear-gradient(to bottom,
    rgba(6,182,212,0.85) 0%,
    rgba(6,182,212,0.55) 60%,
    rgba(6,182,212,0) 100%);
}
.area-pin-base {
  width: 12px; height: 12px; border-radius: 50%;
  background: radial-gradient(circle, rgba(6,182,212,0.9) 0%, rgba(6,182,212,0.4) 50%, rgba(6,182,212,0) 100%);
  animation: pin-base-pulse 1.8s ease-in-out infinite;
}
.sev-dot.critical { background: #ef4444; box-shadow: 0 0 8px #ef4444; }
.sev-dot.high { background: #f59e0b; box-shadow: 0 0 8px #f59e0b; }
.sev-dot.medium { background: #eab308; box-shadow: 0 0 6px #eab308; }
.sev-dot.low { background: #06b6d4; }
@keyframes sev-pulse { 50% { opacity: 0.5; } }
@keyframes pin-base-pulse {
  0%, 100% { transform: scale(1); opacity: 1; }
  50%      { transform: scale(1.6); opacity: 0.5; }
}
</style>

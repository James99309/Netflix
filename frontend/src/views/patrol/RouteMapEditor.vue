<!--
  RouteMapEditor.vue -- 巡更路线地图编辑 (Task 2R.3).
  左侧: 路线名称 + 区域/楼层切换 + 已选点位有序列表 (拖排/删除).
  右侧: LocationMapBase; 点击现有巡更点 toggle 进/出路线.
  室外: AMap.Polyline + AMap.PolyEditor (可重复拖拽节点/中点).
  室内: SVG overlay polyline + 手动 draggable handles (节点+中点 — 可重复拖拽).
-->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[
        { label: 'NetFlex', to: '/' },
        { label: '巡更管理' },
        { label: '路线编辑' },
      ]" />
      <div class="rme-topbar">
        <button class="rme-btn rme-btn-back" type="button" @click="router.push('/patrol/locations')">
          &larr; 返回
        </button>
        <button class="rme-btn rme-btn-primary" type="button" @click="saveRoute">
          保存
        </button>
      </div>
    </template>

    <div class="rme-body">
      <!-- LEFT PANEL -->
      <aside class="rme-left-panel">
        <!-- 路线名称 -->
        <div class="rme-section">
          <label class="rme-label">路线名称</label>
          <input v-model="routeName" class="rme-input" placeholder="请输入路线名称" />
        </div>

        <!-- 区域 / 楼层切换 -->
        <div class="rme-section">
          <label class="rme-label">区域 / 楼层</label>
          <!-- 区域选择: 室外总览 + 室内区域 -->
          <NfSelect v-model="selectedAreaId" :options="areaSelectOptions" placeholder="室外总览" compact />
          <!-- 楼层选择: 仅室内区域选中时显示 -->
          <NfSelect
            v-if="selectedAreaId"
            v-model="selectedFloorId"
            :options="floorSelectOptions"
            placeholder="选择楼层"
            compact
            style="margin-top:6px"
          />
        </div>

        <!-- 已选点位列表 -->
        <div class="rme-section rme-section-grow">
          <label class="rme-label">已选点位 <span class="rme-count">({{ selectedPoints.length }})</span></label>
          <div class="rme-selected-list">
            <div v-if="!selectedPoints.length" class="rme-empty">
              点击地图上的巡更点加入路线
            </div>
            <div
              v-for="(item, idx) in selectedPoints"
              :key="item.checkpoint.id"
              class="rme-selected-item"
              draggable="true"
              @dragstart="onDragStart(idx)"
              @dragover.prevent="onDragOver(idx)"
              @drop="onDrop(idx)"
              @dragend="onDragEnd"
            >
              <span class="rme-order-badge">{{ idx + 1 }}</span>
              <div class="rme-selected-info">
                <span class="rme-selected-name">{{ item.checkpoint.name }}</span>
                <span class="rme-selected-type">{{ item.checkpoint.source_type === 'device' ? '设备' : '虚拟' }}</span>
              </div>
              <button class="rme-remove-btn" type="button" @click="removeFromRoute(idx)">&#215;</button>
            </div>
          </div>
        </div>

        <!-- 提示 -->
        <div class="rme-hint-box">
          <div>· 点击地图标记添加/移除点位</div>
          <div>· 拖动列表项可调整顺序</div>
          <div>· 室外连线可拖拽节点/中点</div>
          <div>· 室内连线可拖拽圆形手柄</div>
        </div>
      </aside>

      <!-- RIGHT MAP -->
      <div class="rme-map-wrap">
        <LocationMapBase
          ref="mapRef"
          :project-id="projectId"
          :read-only="false"
          :area-fill-scale="0.3"
          :suppress-alarm="true"
          :area-stroke="false"
          :area-label-min-zoom="15"
          @map:ready="onMapReady"
          @indoor:enter="onIndoorEnter"
          @indoor:exit="onIndoorExit"
          @floor:change="onFloorChange"
          style="position:absolute;inset:0"
        />
      </div>
    </div>

    <!-- TOAST -->
    <NfToast
      v-model:visible="toast.visible"
      :message="toast.message"
      :type="toast.type"
    />
  </PageLayout>
</template>

<script setup>
import "../../styles/patrol-map.css"

import { ref, reactive, computed, onUnmounted, watch, nextTick } from "vue"
import { useRoute, useRouter } from "vue-router"
import { useProjectStore } from "../../stores/project"

import PageLayout from "../../components/PageLayout.vue"
import NfBreadcrumb from "../../components/NfBreadcrumb.vue"
import NfSelect from "../../components/NfSelect.vue"
import NfToast from "../../components/NfToast.vue"

import LocationMapBase from "../location-map/components/LocationMapBase.vue"
import { patrolApi } from "../../api/patrol"

// ===== Router / project =====
const route  = useRoute()
const router = useRouter()
const projectStore = useProjectStore()
const projectId = computed(() =>
  Number(route.query.project_id) || projectStore.currentProjectId || 1
)

// ===== Toast =====
const toast = reactive({ visible: false, message: "", type: "success" })
function showToast(message, type = "success") {
  toast.message = message; toast.type = type; toast.visible = true
}

// ===== Data =====
const allCheckpoints = ref([])
const routeName      = ref("")
const editRouteId    = ref(null)

// Ordered list of selected checkpoints: [{ checkpoint }]
const selectedPoints = ref([])

// Polyline path for save payload
// outdoor: [[lng,lat],...] | indoor: [[wx,wy],...]
const polylinePath   = ref([])

// ===== Area/floor selectors =====
// selectedAreaId: "" = 室外总览, else = indoor area.id (stringified)
const selectedAreaId  = ref("")
const selectedFloorId = ref("")

// Cached indoor areas from map (populated after map:ready + area load)
const cachedIndoorAreas = ref([])

// Area selector options: 室外总览 first, then indoor areas
const areaSelectOptions = computed(() => [
  { value: "", label: "室外总览" },
  ...cachedIndoorAreas.value
    .filter(a => a.floors && a.floors.length)
    .map(a => ({ value: String(a.id), label: a.name })),
])

const selectedAreaObj = computed(() =>
  cachedIndoorAreas.value.find(a => String(a.id) === String(selectedAreaId.value)) || null
)

const floorSelectOptions = computed(() => {
  if (!selectedAreaObj.value) return []
  return selectedAreaObj.value.floors.map(f => ({ value: String(f.id), label: f.name }))
})

// ===== Map state =====
const mapRef        = ref(null)
let   mapInst       = null
let   mapReady      = false
const indoorAreaRef = ref(null)
const indoorFloorId = ref(null)

// Marker stores
const outdoorCpMarkers = new globalThis.Map()  // cpId -> AMap.Marker
const indoorCpEls      = new globalThis.Map()  // cpId -> DOM el

// Outdoor polyline + editor
let outdoorPolyline = null
let polyEditor      = null

// Indoor SVG handles
let svgOverlay         = null   // <svg> el in markerLayer
let polylinePathIndoor = []     // [{wx,wy},...] — editable indoor waypoints

// ===== Helpers =====
function _esc(s) {
  const m = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }
  return String(s == null ? "" : s).replace(/[&<>"]/g, c => m[c])
}

function _cpColorClass(cp) { return cp.source_type === "device" ? "device" : "virtual" }

function isSelected(cpId)    { return selectedPoints.value.some(p => p.checkpoint.id === cpId) }
function selectedIndex(cpId) { return selectedPoints.value.findIndex(p => p.checkpoint.id === cpId) }

// ===== Load checkpoints =====
async function loadCheckpoints() {
  try { allCheckpoints.value = await patrolApi.checkpoints.list() }
  catch (e) { console.error("[RME] loadCheckpoints", e) }
}

// ===== Outdoor markers =====
function renderOutdoorMarkers() {
  if (!mapInst) return
  for (const [, mk] of outdoorCpMarkers) { try { mapInst.remove(mk) } catch (_) {} }
  outdoorCpMarkers.clear()

  for (const cp of allCheckpoints.value) {
    if (cp.point_type === "indoor") continue
    if (cp.longitude == null || cp.latitude == null) continue
    const el = _makeOutdoorEl(cp)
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

function _makeOutdoorEl(cp) {
  const inRoute = isSelected(cp.id)
  const order   = inRoute ? selectedIndex(cp.id) + 1 : null
  const root    = document.createElement("div")
  root.className = `pcm-marker ${_cpColorClass(cp)}${inRoute ? " in-route" : ""}`
  if (cp.status === "disabled") root.classList.add("disabled")
  root.innerHTML = `
    <div class="pcm-pin-glow"></div>
    <div class="pcm-pin-line"></div>
    <div class="pcm-pin-cap">${inRoute ? order : (cp.source_type === "device" ? "B" : "P")}</div>
    <div class="pcm-pin-name">${_esc(cp.name)}</div>
  `
  root.addEventListener("click", (e) => { e.stopPropagation(); toggleCheckpoint(cp) })
  return root
}

function refreshOutdoorMarkerStyles() {
  for (const [cpId, mk] of outdoorCpMarkers) {
    const cp = allCheckpoints.value.find(c => c.id === cpId)
    if (cp) mk.setContent(_makeOutdoorEl(cp))
  }
}

// ===== Indoor markers =====
function renderIndoorMarkers(floorId) {
  if (!mapRef.value) return
  const layer = mapRef.value.getMarkerLayer()
  if (!layer) return

  for (const [, el] of indoorCpEls) { if (el.parentNode) el.parentNode.removeChild(el) }
  indoorCpEls.clear()

  if (!floorId) { _rebuildIndoorSvg(); return }

  // Normalize floorId for comparison (seed stores numbers, API may use strings)
  const fStr = String(floorId)

  for (const cp of allCheckpoints.value) {
    if (cp.point_type !== "indoor") continue
    if (String(cp.floor_id) !== fStr) continue
    if (cp.indoor_pos_x == null || cp.indoor_pos_y == null) continue

    const { px, py } = mapRef.value.floorWorldToPixel(cp.indoor_pos_x, cp.indoor_pos_y)
    const el = _makeIndoorEl(cp)
    el.style.left = px + "px"
    el.style.top  = py + "px"
    layer.appendChild(el)
    indoorCpEls.set(cp.id, el)
  }
  _rebuildIndoorSvg()
}

function _makeIndoorEl(cp) {
  const inRoute = isSelected(cp.id)
  const order   = inRoute ? selectedIndex(cp.id) + 1 : null
  const el      = document.createElement("div")
  el.className  = `pcm-indoor-marker ${_cpColorClass(cp)}${inRoute ? " in-route" : ""}`
  if (cp.status === "disabled") el.classList.add("disabled")
  el.innerHTML = `
    <div class="pcm-pin-glow"></div>
    <div class="pcm-pin-line"></div>
    <div class="pcm-pin-cap">${inRoute ? order : (cp.source_type === "device" ? "B" : "P")}</div>
    <div class="pcm-pin-name">${_esc(cp.name)}</div>
  `
  el.style.pointerEvents = "auto"
  el.addEventListener("click", (e) => { e.stopPropagation(); toggleCheckpoint(cp) })
  return el
}

function clearIndoorMarkers() {
  for (const [, el] of indoorCpEls) { if (el.parentNode) el.parentNode.removeChild(el) }
  indoorCpEls.clear()
  _removeIndoorSvg()
}

function refreshIndoorMarkerStyles() {
  const areaObj = indoorAreaRef.value
  if (!areaObj) return
  for (const [cpId, el] of indoorCpEls) {
    const cp = allCheckpoints.value.find(c => c.id === cpId)
    if (!cp) continue
    const inRoute = isSelected(cp.id)
    const order   = inRoute ? selectedIndex(cp.id) + 1 : null
    el.className  = `pcm-indoor-marker ${_cpColorClass(cp)}${inRoute ? " in-route" : ""}`
    if (cp.status === "disabled") el.classList.add("disabled")
    el.innerHTML = `
      <div class="pcm-pin-glow"></div>
      <div class="pcm-pin-line"></div>
      <div class="pcm-pin-cap">${inRoute ? order : (cp.source_type === "device" ? "B" : "P")}</div>
      <div class="pcm-pin-name">${_esc(cp.name)}</div>
    `
    el.style.pointerEvents = "auto"
    el.addEventListener("click", (e) => { e.stopPropagation(); toggleCheckpoint(cp) })
  }
}

// ===== Toggle checkpoint in/out of route =====
function toggleCheckpoint(cp) {
  const idx = selectedIndex(cp.id)
  if (idx >= 0) {
    selectedPoints.value.splice(idx, 1)
  } else {
    selectedPoints.value.push({ checkpoint: cp })
  }
  if (indoorAreaRef.value) {
    refreshIndoorMarkerStyles()
    polylinePathIndoor = []
    _rebuildIndoorSvg()
  } else {
    refreshOutdoorMarkerStyles()
    _rebuildOutdoorPolyline()
  }
}

// ===== Remove from ordered list =====
function removeFromRoute(idx) {
  selectedPoints.value.splice(idx, 1)
  if (indoorAreaRef.value) {
    refreshIndoorMarkerStyles()
    polylinePathIndoor = []
    _rebuildIndoorSvg()
  } else {
    refreshOutdoorMarkerStyles()
    _rebuildOutdoorPolyline()
  }
}

// ===== Drag-to-reorder =====
let dragFromIdx = -1

function onDragStart(idx) { dragFromIdx = idx }
function onDragOver(_idx) {}
function onDrop(idx) {
  if (dragFromIdx < 0 || dragFromIdx === idx) return
  const items = [...selectedPoints.value]
  const [moved] = items.splice(dragFromIdx, 1)
  items.splice(idx, 0, moved)
  selectedPoints.value = items
  if (indoorAreaRef.value) {
    refreshIndoorMarkerStyles()
    polylinePathIndoor = []
    _rebuildIndoorSvg()
  } else {
    refreshOutdoorMarkerStyles()
    _rebuildOutdoorPolyline()
  }
}
function onDragEnd() { dragFromIdx = -1 }

// ===== Outdoor Polyline + PolyEditor =====
function _getOutdoorPath() {
  return selectedPoints.value
    .filter(p => p.checkpoint.point_type !== "indoor"
             && p.checkpoint.longitude != null
             && p.checkpoint.latitude  != null)
    .map(p => [p.checkpoint.longitude, p.checkpoint.latitude])
}

function _rebuildOutdoorPolyline() {
  if (!mapInst) return
  // Close & destroy old editor
  if (polyEditor) {
    try { polyEditor.close(); polyEditor = null } catch (_) {}
  }
  if (outdoorPolyline) {
    try { mapInst.remove(outdoorPolyline); outdoorPolyline = null } catch (_) {}
  }

  const path = _getOutdoorPath()
  if (path.length < 2) { polylinePath.value = path; return }

  outdoorPolyline = new window.AMap.Polyline({
    path,
    strokeColor:   "#06b6d4",
    strokeWeight:  3,
    strokeOpacity: 0.85,
    strokeStyle:   "solid",
    lineJoin:      "round",
    lineCap:       "round",
    zIndex: 50,
  })
  mapInst.add(outdoorPolyline)
  polylinePath.value = path

  // AMap.PolyEditor: supports repeated drag of vertices AND midpoints natively
  window.AMap.plugin(["AMap.PolyEditor"], () => {
    if (!outdoorPolyline) return
    polyEditor = new window.AMap.PolyEditor(mapInst, outdoorPolyline)
    polyEditor.open()

    // Capture edits into polylinePath on every interaction
    const capturePath = () => {
      if (!outdoorPolyline) return
      try {
        const p = outdoorPolyline.getPath()
        if (p) polylinePath.value = p.map(pt => [pt.getLng(), pt.getLat()])
      } catch (_) {}
    }
    polyEditor.on("adjust",  capturePath)
    polyEditor.on("addnode", capturePath)
    polyEditor.on("end",     capturePath)
  })
}

// ===== Indoor SVG overlay =====
function _getIndoorCpWorldPts() {
  if (!mapRef.value || !indoorAreaRef.value) return []
  const areaName = indoorAreaRef.value.name || ""
  const pts = []
  for (const item of selectedPoints.value) {
    const cp = item.checkpoint
    if (cp.point_type !== "indoor") continue
    if (cp.region && areaName && cp.region !== areaName) continue
    if (cp.indoor_pos_x == null || cp.indoor_pos_y == null) continue
    pts.push({ wx: cp.indoor_pos_x, wy: cp.indoor_pos_y })
  }
  return pts
}

function _removeIndoorSvg() {
  if (svgOverlay && svgOverlay.parentNode) svgOverlay.parentNode.removeChild(svgOverlay)
  svgOverlay = null
}

function _rebuildIndoorSvg() {
  if (!mapRef.value) return
  const layer = mapRef.value.getMarkerLayer()
  if (!layer) return

  const cpPts = _getIndoorCpWorldPts()
  if (cpPts.length < 2) { _removeIndoorSvg(); polylinePath.value = []; return }

  // Only snap to checkpoints if no manual edits yet
  if (polylinePathIndoor.length === 0) {
    polylinePathIndoor = cpPts.map(p => ({ ...p }))
  }
  _renderIndoorSvg(layer)
}

function _renderIndoorSvg(layer) {
  // Remove previous SVG (re-render keeps handles live for repeat drag)
  if (svgOverlay && svgOverlay.parentNode) svgOverlay.parentNode.removeChild(svgOverlay)

  const layerW = layer.offsetWidth  || 800
  const layerH = layer.offsetHeight || 600
  const NS     = "http://www.w3.org/2000/svg"
  const svg    = document.createElementNS(NS, "svg")
  svg.setAttribute("class",  "rme-indoor-svg")
  svg.setAttribute("width",  String(layerW))
  svg.setAttribute("height", String(layerH))
  svg.style.cssText = "position:absolute;left:0;top:0;overflow:visible;pointer-events:none;z-index:10"

  function toPx(pt) {
    if (!mapRef.value) return { x: 0, y: 0 }
    const r = mapRef.value.floorWorldToPixel(pt.wx, pt.wy)
    return { x: r.px, y: r.py }
  }
  const pixPts = polylinePathIndoor.map(toPx)

  // Polyline segment
  if (pixPts.length >= 2) {
    const pl = document.createElementNS(NS, "polyline")
    pl.setAttribute("points",          pixPts.map(p => `${p.x},${p.y}`).join(" "))
    pl.setAttribute("fill",            "none")
    pl.setAttribute("stroke",          "#06b6d4")
    pl.setAttribute("stroke-width",    "2.5")
    pl.setAttribute("stroke-opacity",  "0.85")
    pl.setAttribute("stroke-linecap",  "round")
    pl.setAttribute("stroke-linejoin", "round")
    pl.setAttribute("stroke-dasharray","6,3")
    svg.appendChild(pl)
  }

  // Create a circle handle
  function mkHandle(x, y, isMid, i) {
    const c = document.createElementNS(NS, "circle")
    c.setAttribute("cx",           String(x))
    c.setAttribute("cy",           String(y))
    c.setAttribute("r",            isMid ? "5" : "7")
    c.setAttribute("fill",         isMid ? "#1e40af" : "#06b6d4")
    c.setAttribute("stroke",       "#fff")
    c.setAttribute("stroke-width", "1.5")
    c.setAttribute("class",        isMid ? "rme-svg-mid" : "rme-svg-vtx")
    c.setAttribute("data-i",       String(i))
    c.setAttribute("data-mid",     isMid ? "1" : "0")
    c.style.cssText = "cursor:grab;pointer-events:all"
    svg.appendChild(c)
  }

  // Vertex handles
  for (let i = 0; i < pixPts.length; i++) {
    mkHandle(pixPts[i].x, pixPts[i].y, false, i)
  }
  // Midpoint handles (inserting new vertex on drag)
  for (let i = 0; i < pixPts.length - 1; i++) {
    const mx = (pixPts[i].x + pixPts[i+1].x) / 2
    const my = (pixPts[i].y + pixPts[i+1].y) / 2
    mkHandle(mx, my, true, i)
  }

  svgOverlay = svg
  layer.appendChild(svg)

  // Attach drag — mousedown delegation on the SVG element itself
  _attachSvgDrag(svg, layer)

  polylinePath.value = polylinePathIndoor.map(p => [p.wx, p.wy])
}

function _attachSvgDrag(svg, layer) {
  svg.addEventListener("mousedown", (e) => {
    const t = e.target
    if (!t.hasAttribute("data-i")) return
    e.preventDefault()
    e.stopPropagation()

    const isMid = t.getAttribute("data-mid") === "1"
    const rawI  = parseInt(t.getAttribute("data-i"), 10)

    // Snapshot pixel-to-world calibration once per drag gesture
    const layerRect = layer.getBoundingClientRect()
    let   oPx, sx, sy
    if (mapRef.value) {
      oPx    = mapRef.value.floorWorldToPixel(0, 0)
      const x1 = mapRef.value.floorWorldToPixel(1, 0)
      const y1 = mapRef.value.floorWorldToPixel(0, 1)
      sx     = x1.px - oPx.px
      sy     = y1.py - oPx.py
    } else {
      oPx = { px: 0, py: 0 }; sx = 1; sy = 1
    }

    function pxToWorld(cx, cy) {
      return {
        wx: (cx - layerRect.left - oPx.px) / (sx || 1),
        wy: (cy - layerRect.top  - oPx.py) / (sy || 1),
      }
    }

    // Midpoint drag: insert new vertex first, then drag it
    let dragIdx = rawI
    if (isMid) {
      const mw = pxToWorld(e.clientX, e.clientY)
      polylinePathIndoor.splice(rawI + 1, 0, { wx: mw.wx, wy: mw.wy })
      dragIdx = rawI + 1
    }

    function onMove(mv) {
      mv.preventDefault()
      const nw = pxToWorld(mv.clientX, mv.clientY)
      polylinePathIndoor[dragIdx] = { wx: nw.wx, wy: nw.wy }
      // Full re-render: replaces SVG + re-attaches handlers → handles always draggable
      _renderIndoorSvg(layer)
    }
    function onUp() {
      document.removeEventListener("mousemove", onMove)
      document.removeEventListener("mouseup",   onUp)
      _renderIndoorSvg(layer)
    }
    document.addEventListener("mousemove", onMove)
    document.addEventListener("mouseup",   onUp)
  })
}

// ===== Map event handlers =====
// Captured loaded route (for auto-enter floor selection)
let _loadedRoute = null

async function onMapReady(inst) {
  mapInst = inst
  await loadCheckpoints()
  renderOutdoorMarkers()
  _rebuildOutdoorPolyline()

  // Edit mode: prefill from existing route
  const routeId = route.params.id || route.query.id
  if (routeId) {
    try {
      const rt = await patrolApi.routes.get(routeId)
      if (rt) {
        _loadedRoute = rt
        editRouteId.value = rt.id
        routeName.value   = rt.name || ""
        const sorted = [...(rt.points || [])].sort((a, b) => (a.order || 0) - (b.order || 0))
        const rebuilt = []
        for (const p of sorted) {
          const cp = allCheckpoints.value.find(c => c.id === p.checkpoint_id)
          if (cp) rebuilt.push({ checkpoint: cp })
        }
        selectedPoints.value = rebuilt
        if (rt.polyline_path && rt.polyline_path.length > 0) {
          polylinePath.value = rt.polyline_path
          if (rt.map_type === "indoor" || rt.map_type === "indoor_outdoor") {
            polylinePathIndoor = rt.polyline_path.map(pt =>
              Array.isArray(pt) ? { wx: pt[0], wy: pt[1] } : pt
            )
          }
        }
        refreshOutdoorMarkerStyles()
        _rebuildOutdoorPolyline()
      }
    } catch (e) {
      console.error("[RME] load route", e)
    }
  }

  mapReady = true

  // Poll getCachedAreas to populate the area selector options.
  // CREATE mode: stays outdoor. EDIT mode: sets selectedAreaId from loaded route.
  let _retries = 0
  const pollAreas = () => {
    if (!mapRef.value) return
    const areas = mapRef.value.getCachedAreas?.() || []
    if (!areas.length && _retries < 30) {
      _retries++
      setTimeout(pollAreas, 100)
      return
    }
    cachedIndoorAreas.value = areas.filter(a => a.floors && a.floors.length)

    // EDIT mode only: auto-enter the route's area via selectors
    if (_loadedRoute) {
      const firstPt = allCheckpoints.value.find(
        cp => (_loadedRoute.points || []).some(p => p.checkpoint_id === cp.id)
      )
      const targetName = firstPt?.region || null
      if (targetName) {
        const targetArea = areas.find(a => a.name === targetName)
        if (targetArea) {
          selectedAreaId.value = String(targetArea.id)
          // watch(selectedAreaId) fires → enterIndoor
          // onIndoorEnter picks floor from _loadedRoute.floor_id
        }
      }
    }
    // CREATE mode: selectedAreaId stays "" = outdoor
  }
  setTimeout(pollAreas, 100)
}

function onIndoorEnter(area) {
  indoorAreaRef.value = area
  const floors = area.floors || []

  // Choose target floor: prefer floor_id from loaded route, or first checkpoint in area
  let targetFloorId = null
  if (_loadedRoute?.floor_id) {
    const fid   = String(_loadedRoute.floor_id)
    const match = floors.find(f => String(f.id) === fid)
    if (match) targetFloorId = match.id
  }
  if (!targetFloorId) {
    const areaCps = allCheckpoints.value.filter(
      cp => cp.point_type === "indoor" && cp.region === area.name && cp.floor_id != null
    )
    if (areaCps.length) {
      const fid   = String(areaCps[0].floor_id)
      const match = floors.find(f => String(f.id) === fid)
      if (match) targetFloorId = match.id
    }
  }
  if (!targetFloorId) {
    const basis  = floors.find(f => f.is_basis)
    const asc    = floors.filter(f => (f.floor_num ?? 0) >= 1).sort((a, b) => (a.floor_num||0)-(b.floor_num||0))
    const def    = basis || asc[0] || floors[0]
    targetFloorId = def?.id || null
  }

  indoorFloorId.value = targetFloorId
  if (targetFloorId != null) selectedFloorId.value = String(targetFloorId)
  polylinePathIndoor  = []

  nextTick(() => {
    if (targetFloorId && mapRef.value) mapRef.value.switchFloor?.(targetFloorId)
    nextTick(() => renderIndoorMarkers(targetFloorId))
  })
}

function onIndoorExit() {
  indoorAreaRef.value = null
  indoorFloorId.value = null
  polylinePathIndoor  = []
  clearIndoorMarkers()
  nextTick(() => { renderOutdoorMarkers(); _rebuildOutdoorPolyline() })
}

function onFloorChange(floorId) {
  indoorFloorId.value = floorId
  polylinePathIndoor  = []
  nextTick(() => renderIndoorMarkers(floorId))
}

// ===== Area selector watcher: drives indoor enter/exit =====
watch(selectedAreaId, async (newAreaId) => {
  if (!mapReady) return

  if (!newAreaId) {
    // Switching to 室外总览
    selectedFloorId.value = ""
    if (indoorAreaRef.value && mapRef.value) {
      mapRef.value.exitIndoor?.()
    }
    nextTick(() => {
      renderOutdoorMarkers()
      _rebuildOutdoorPolyline()
    })
    return
  }

  // Switching to an indoor area
  const area = cachedIndoorAreas.value.find(a => String(a.id) === String(newAreaId))
  if (!area || !mapRef.value) return

  mapRef.value.enterIndoor(area)
  // onIndoorEnter will set selectedFloorId via floor selection logic
  // For create mode: first floor; for edit mode: _loadedRoute.floor_id
})

// ===== Floor selector watcher: handles manual floor switch from selector =====
watch(selectedFloorId, (newFloorId) => {
  if (!mapReady || !newFloorId) return
  if (!indoorAreaRef.value) return  // not yet in indoor mode

  // Only act if floor changed (onIndoorEnter already calls switchFloor in nextTick)
  const curFloor = indoorFloorId.value
  if (String(newFloorId) !== String(curFloor)) {
    nextTick(() => {
      mapRef.value?.switchFloor?.(newFloorId)
      nextTick(() => {
        indoorFloorId.value = newFloorId
        polylinePathIndoor  = []
        renderIndoorMarkers(newFloorId)
      })
    })
  }
})

// ===== Save =====
async function saveRoute() {
  if (!routeName.value.trim()) { showToast("请填写路线名称", "error"); return }
  if (!selectedPoints.value.length) { showToast("请至少选择一个巡更点", "error"); return }

  const points = selectedPoints.value.map((item, idx) => ({
    checkpoint_id:  item.checkpoint.id,
    order:          idx + 1,
    eta_offset_min: 0,
  }))

  const hasIndoor  = selectedPoints.value.some(p => p.checkpoint.point_type === "indoor")
  const hasOutdoor = selectedPoints.value.some(p => p.checkpoint.point_type !== "indoor")
  const mapType    = hasIndoor && hasOutdoor ? "indoor_outdoor" : hasIndoor ? "indoor" : "outdoor"

  const payload = {
    name:          routeName.value.trim(),
    description:   "",
    estimated_min: 30,
    map_type:      mapType,
    status:        "enabled",
    points,
    polyline_path: polylinePath.value,
  }

  try {
    if (editRouteId.value) {
      await patrolApi.routes.update(editRouteId.value, payload)
      showToast("路线已更新")
    } else {
      await patrolApi.routes.create(payload)
      showToast("路线已保存")
    }
    setTimeout(() => router.push("/patrol/locations"), 800)
  } catch (e) {
    console.error("[RME] save route", e)
    showToast("保存失败", "error")
  }
}

// ===== Cleanup =====
onUnmounted(() => {
  if (polyEditor)    { try { polyEditor.close() } catch (_) {} }
  if (outdoorPolyline && mapInst) { try { mapInst.remove(outdoorPolyline) } catch (_) {} }
  _removeIndoorSvg()
})
</script>

<style scoped>
.rme-topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 0 0;
  gap: 8px;
}
.rme-btn {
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
.rme-btn:hover { color: var(--text-primary, #e5e7eb); }
.rme-btn-back  { color: var(--text-secondary, #94a3b8); }
.rme-btn-primary {
  background: #06b6d4;
  color: #0f172a;
  border-color: transparent;
}
.rme-btn-primary:hover { background: #0891b2; }

.rme-body {
  display: flex;
  height: 100%;
  overflow: hidden;
}

.rme-left-panel {
  width: 280px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  border-right: 1px solid var(--border-light, rgba(255,255,255,0.08));
  background: var(--bg, #0f172a);
  overflow: hidden;
}

.rme-section {
  padding: 12px 12px 8px;
  border-bottom: 1px solid var(--border-light, rgba(255,255,255,0.05));
  flex-shrink: 0;
}
.rme-section-grow {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  border-bottom: none;
}

.rme-label {
  display: block;
  font-size: 11px;
  color: var(--text-secondary, #64748b);
  margin-bottom: 6px;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}
.rme-count { color: #06b6d4; font-weight: 700; }

.rme-input {
  width: 100%;
  box-sizing: border-box;
  background: var(--input-bg, rgba(255,255,255,0.06));
  border: 1px solid var(--border-light, rgba(255,255,255,0.1));
  border-radius: 6px;
  color: var(--text-primary, #e5e7eb);
  font-size: 13px;
  padding: 6px 10px;
  outline: none;
}
.rme-input:focus { border-color: #06b6d4; }

.rme-selected-list {
  flex: 1;
  overflow-y: auto;
  padding: 4px 0;
}
.rme-empty {
  text-align: center;
  color: var(--text-secondary, #64748b);
  font-size: 12px;
  padding: 24px 12px;
  line-height: 1.6;
}

.rme-selected-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 7px 12px;
  border-bottom: 1px solid rgba(255,255,255,0.04);
  cursor: grab;
  transition: background 0.1s;
}
.rme-selected-item:hover  { background: rgba(255,255,255,0.04); }
.rme-selected-item:active { cursor: grabbing; }

.rme-order-badge {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #06b6d4;
  color: #0f172a;
  font-size: 11px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.rme-selected-info { flex: 1; overflow: hidden; }
.rme-selected-name {
  display: block;
  font-size: 13px;
  color: var(--text-primary, #e5e7eb);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.rme-selected-type {
  display: block;
  font-size: 10px;
  color: var(--text-secondary, #64748b);
  margin-top: 1px;
}
.rme-remove-btn {
  background: none;
  border: none;
  color: #64748b;
  cursor: pointer;
  font-size: 16px;
  line-height: 1;
  padding: 2px 4px;
  border-radius: 4px;
  flex-shrink: 0;
  transition: color 0.12s, background 0.12s;
}
.rme-remove-btn:hover { color: #f87171; background: rgba(239,68,68,0.12); }

.rme-hint-box {
  padding: 10px 12px;
  background: rgba(255,255,255,0.03);
  border-top: 1px solid rgba(255,255,255,0.05);
  font-size: 11px;
  color: #475569;
  line-height: 1.9;
  flex-shrink: 0;
}

.rme-map-wrap {
  flex: 1;
  position: relative;
  overflow: hidden;
}
</style>

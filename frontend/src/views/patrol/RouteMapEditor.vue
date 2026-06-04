<!--
  RouteMapEditor.vue -- 巡更路线地图编辑 (Task 2R.3).
  左侧: 路线名称 + 区域/楼层切换 + 已选点位有序列表 (拖排/删除).
  右侧: LocationMapBase; 点击现有巡更点 toggle 进/出路线.
  室外: AMap.Polyline + AMap.PolyEditor (可重复拖拽节点/中点).
  室内: PatrolFloorPlan overlay + SVG polyline + draggable shaping handles (overlay slot).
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

        <!-- PatrolFloorPlan indoor overlay (replaces old LocationMapBase indoor marker/SVG layer) -->
        <PatrolFloorPlan
          v-if="selectedFloorId && selectedAreaObj"
          ref="pfpRef"
          :floor="selectedFloorObj"
          :markers="indoorRouteMarkers"
          :markers-draggable="false"
          style="z-index:10"
          @marker-click="onPfpMarkerClick"
        >
          <!-- overlay slot: SVG polyline + draggable shaping handles -->
          <template v-if="selectedFloorObj" #overlay="{ scale, zoom }">
            <svg
              v-if="indoorPolylinePoints.length >= 2"
              :width="selectedFloorObj.image_width"
              :height="selectedFloorObj.image_height"
              style="position:absolute;inset:0;overflow:visible;pointer-events:none"
            >
              <!-- polyline through all path points (checkpoint anchors + shaping waypoints) -->
              <polyline
                :points="indoorPolylinePoints.map(p => (p.wx * scale) + ',' + (p.wy * scale)).join(' ')"
                fill="none"
                stroke="#06b6d4"
                stroke-width="2.5"
                stroke-opacity="0.85"
                stroke-linecap="round"
                stroke-linejoin="round"
                stroke-dasharray="6,3"
              />
              <!-- vertex handles for shaping waypoints (draggable) -->
              <template v-for="(pt, i) in indoorPolylinePoints" :key="'v'+i">
                <circle
                  v-if="pt.isShaping"
                  :cx="pt.wx * scale"
                  :cy="pt.wy * scale"
                  :r="7 / zoom"
                  fill="#06b6d4"
                  stroke="#fff"
                  :stroke-width="1.5 / zoom"
                  style="cursor:grab;pointer-events:all"
                  @mousedown.prevent.stop="onHandleMouseDown($event, i, false, scale)"
                />
              </template>
              <!-- midpoint handles between consecutive points (insert shaping waypoint on drag) -->
              <template v-for="(pt, i) in indoorPolylinePoints" :key="'m'+i">
                <circle
                  v-if="i < indoorPolylinePoints.length - 1"
                  :cx="((indoorPolylinePoints[i].wx + indoorPolylinePoints[i+1].wx) / 2) * scale"
                  :cy="((indoorPolylinePoints[i].wy + indoorPolylinePoints[i+1].wy) / 2) * scale"
                  :r="5 / zoom"
                  fill="#1e40af"
                  stroke="#fff"
                  :stroke-width="1.5 / zoom"
                  style="cursor:crosshair;pointer-events:all"
                  @mousedown.prevent.stop="onHandleMouseDown($event, i, true, scale)"
                />
              </template>
            </svg>
          </template>
        </PatrolFloorPlan>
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
import PatrolFloorPlan from "../../components/patrol/PatrolFloorPlan.vue"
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
// selectedAreaId: "" = outdoor, else = indoor area.id (stringified)
const selectedAreaId  = ref("")
const selectedFloorId = ref("")

// Cached indoor areas from map (populated after map:ready + area load)
const cachedIndoorAreas = ref([])

// Area selector options: outdoor first, then indoor areas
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

// Floor object from areas cache (carries scale/image_width/image_height for PatrolFloorPlan)
const selectedFloorObj = computed(() => {
  if (!selectedAreaObj.value || !selectedFloorId.value) return null
  const floors = selectedAreaObj.value.floors || []
  return floors.find(f => String(f.id) === String(selectedFloorId.value)) || null
})

// ===== Indoor PFP markers =====
// ALL checkpoints on selectedFloorId; those in route -> kind 'in-route' with order
const indoorRouteMarkers = computed(() => {
  if (!selectedFloorId.value) return []
  const fStr = String(selectedFloorId.value)
  const result = []
  for (const cp of allCheckpoints.value) {
    if (cp.point_type !== "indoor") continue
    if (String(cp.floor_id) !== fStr) continue
    if (cp.indoor_pos_x == null || cp.indoor_pos_y == null) continue
    const idx = selectedIndex(cp.id)
    const inRoute = idx >= 0
    result.push({
      id:       cp.id,
      x:        cp.indoor_pos_x,
      y:        cp.indoor_pos_y,
      kind:     inRoute ? "in-route" : (cp.source_type === "device" ? "device" : "virtual"),
      label:    cp.name || "",
      order:    inRoute ? idx + 1 : null,
      selected: inRoute,
      disabled: cp.status === "disabled",
    })
  }
  return result
})

// ===== Indoor polyline shaping path =====
// Each entry: { wx, wy, isShaping: bool, cpId?: id }
// Checkpoint anchors have isShaping=false (fixed); inserted shaping waypoints have isShaping=true
const indoorPolylinePath = ref([])  // [{wx,wy,isShaping,cpId?}]

// Computed flattened point list for rendering (same ref, exposed for template)
const indoorPolylinePoints = computed(() => indoorPolylinePath.value)

// PFP ref for clientToWorld access
const pfpRef = ref(null)

// ===== Map state =====
const mapRef        = ref(null)
let   mapInst       = null
let   mapReady      = false
const indoorAreaRef = ref(null)
const indoorFloorId = ref(null)

// Marker stores (outdoor only)
const outdoorCpMarkers = new globalThis.Map()  // cpId -> AMap.Marker

// Outdoor polyline + editor
let outdoorPolyline = null
let polyEditor      = null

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

// ===== PFP marker click -> toggle checkpoint =====
function onPfpMarkerClick(id) {
  const cp = allCheckpoints.value.find(c => c.id === id)
  if (!cp) return
  toggleCheckpoint(cp)
}

// ===== Toggle checkpoint in/out of route =====
function toggleCheckpoint(cp) {
  const idx = selectedIndex(cp.id)
  if (idx >= 0) {
    selectedPoints.value.splice(idx, 1)
  } else {
    selectedPoints.value.push({ checkpoint: cp })
  }
  if (selectedAreaId.value) {
    // Indoor: rebuild polyline from updated selectedPoints
    _rebuildIndoorPolylinePath()
  } else {
    refreshOutdoorMarkerStyles()
    _rebuildOutdoorPolyline()
  }
}

// ===== Remove from ordered list =====
function removeFromRoute(idx) {
  selectedPoints.value.splice(idx, 1)
  if (selectedAreaId.value) {
    _rebuildIndoorPolylinePath()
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
  if (selectedAreaId.value) {
    _rebuildIndoorPolylinePath()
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

// ===== Indoor polyline path management =====
// Build a merged path: checkpoint anchors interleaved with any existing shaping waypoints
function _rebuildIndoorPolylinePath() {
  const fStr = selectedFloorId.value ? String(selectedFloorId.value) : null
  if (!fStr) { indoorPolylinePath.value = []; return }

  // Collect ordered checkpoint anchors on this floor
  const anchors = []
  for (const item of selectedPoints.value) {
    const cp = item.checkpoint
    if (cp.point_type !== "indoor") continue
    if (String(cp.floor_id) !== fStr) continue
    if (cp.indoor_pos_x == null || cp.indoor_pos_y == null) continue
    anchors.push({ wx: cp.indoor_pos_x, wy: cp.indoor_pos_y, isShaping: false, cpId: cp.id })
  }

  if (anchors.length < 2) {
    indoorPolylinePath.value = anchors
    polylinePath.value = anchors.map(p => [p.wx, p.wy])
    return
  }

  // Preserve shaping waypoints from previous path that fall between consecutive anchors
  const old = indoorPolylinePath.value
  const newPath = []

  for (let ai = 0; ai < anchors.length; ai++) {
    newPath.push(anchors[ai])
    if (ai < anchors.length - 1) {
      // Find shaping waypoints in old path between old anchor[ai] and anchor[ai+1]
      const curCpId  = anchors[ai].cpId
      const nextCpId = anchors[ai + 1].cpId
      const oldStartIdx = old.findIndex(p => !p.isShaping && p.cpId === curCpId)
      const oldEndIdx   = old.findIndex(p => !p.isShaping && p.cpId === nextCpId)
      if (oldStartIdx >= 0 && oldEndIdx > oldStartIdx + 1) {
        for (let oi = oldStartIdx + 1; oi < oldEndIdx; oi++) {
          if (old[oi].isShaping) newPath.push({ ...old[oi] })
        }
      }
    }
  }

  indoorPolylinePath.value = newPath
  polylinePath.value = newPath.map(p => [p.wx, p.wy])
}

// ===== SVG overlay handle drag =====
// Called from template @mousedown on SVG circle handles
// index = position in indoorPolylinePath, isMid = midpoint handle (insert new vertex)
function onHandleMouseDown(event, index, isMid, scale) {
  event.preventDefault()
  event.stopPropagation()

  let dragIdx = index

  if (isMid) {
    // Insert new shaping waypoint at cursor position
    const world = _clientToWorld(event.clientX, event.clientY)
    if (!world) return
    const path = [...indoorPolylinePath.value]
    path.splice(index + 1, 0, { wx: world.x, wy: world.y, isShaping: true })
    dragIdx = index + 1
    indoorPolylinePath.value = path
  }

  function onMove(mv) {
    mv.preventDefault()
    const world = _clientToWorld(mv.clientX, mv.clientY)
    if (!world) return
    const updated = [...indoorPolylinePath.value]
    if (updated[dragIdx]) {
      updated[dragIdx] = { ...updated[dragIdx], wx: world.x, wy: world.y }
      indoorPolylinePath.value = updated
    }
  }

  function onUp() {
    document.removeEventListener("mousemove", onMove)
    document.removeEventListener("mouseup",   onUp)
    polylinePath.value = indoorPolylinePath.value.map(p => [p.wx, p.wy])
  }

  document.addEventListener("mousemove", onMove)
  document.addEventListener("mouseup",   onUp)
}

// Convert client coords to floor world coords via PatrolFloorPlan exposed method
function _clientToWorld(clientX, clientY) {
  if (pfpRef.value && pfpRef.value.clientToWorld) {
    return pfpRef.value.clientToWorld(clientX, clientY)
  }
  return null
}

// ===== Map event handlers =====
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
            // Restore as all-shaping; _rebuildIndoorPolylinePath will snap anchors after floor enter
            indoorPolylinePath.value = rt.polyline_path.map(pt =>
              Array.isArray(pt) ? { wx: pt[0], wy: pt[1], isShaping: true } : { ...pt, isShaping: true }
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

  // Poll getCachedAreas to populate the area selector options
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
        }
      }
    }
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

  nextTick(() => {
    if (targetFloorId && mapRef.value) mapRef.value.switchFloor?.(targetFloorId)
    nextTick(() => _rebuildIndoorPolylinePath())
  })
}

function onIndoorExit() {
  indoorAreaRef.value = null
  indoorFloorId.value = null
  indoorPolylinePath.value = []
  nextTick(() => { renderOutdoorMarkers(); _rebuildOutdoorPolyline() })
}

function onFloorChange(floorId) {
  indoorFloorId.value = floorId
  indoorPolylinePath.value = []
  nextTick(() => _rebuildIndoorPolylinePath())
}

// ===== Area selector watcher: drives indoor enter/exit =====
watch(selectedAreaId, async (newAreaId) => {
  if (!mapReady) return

  if (!newAreaId) {
    // Switching to outdoor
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
  // onIndoorEnter will set selectedFloorId
})

// ===== Floor selector watcher: handles manual floor switch from selector =====
watch(selectedFloorId, (newFloorId) => {
  if (!mapReady || !newFloorId) return
  if (!indoorAreaRef.value) return  // not yet in indoor mode

  const curFloor = indoorFloorId.value
  if (String(newFloorId) !== String(curFloor)) {
    nextTick(() => {
      mapRef.value?.switchFloor?.(newFloorId)
      nextTick(() => {
        indoorFloorId.value = newFloorId
        indoorPolylinePath.value = []
        _rebuildIndoorPolylinePath()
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

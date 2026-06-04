<!--
  RouteMapEditor.vue -- 巡更路线地图编辑 (重做 v2: 地图选点 + 顺序/无序模式 + 层级列表 + 点位复用 + 跨面标注).
  左侧: 路线名称 + 模式(顺序/无序) + 区域/楼层导航 + 路线列表(顺序: 层级分隔标题序列 / 无序: 分组树).
  右侧: 室外 LocationMapBase / 室内 PatrolFloorPlan (互斥 v-if). 点击地图巡更点加入路线.
  顺序模式: 点击总追加(可复用, 禁连续重复); 同面相邻点画平滑曲线(控制点可拖可增); 跨面在切换点标注来自/前往.
  无序模式: 点击切换选中(集合, 无重复); 不编序号不连线.
  数据: polyline_path = { version:2, segments:[{from,to,surface,cross,waypoints}] }; route_mode = 'ordered'|'unordered'. 仅本组件读写.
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
        <button class="rme-btn rme-btn-back" type="button" @click="router.push('/patrol/locations?tab=routes')">
          &larr; 返回
        </button>
        <button class="rme-btn rme-btn-primary" type="button" @click="saveRoute">
          保存
        </button>
      </div>
    </template>

    <div class="rme-body">
      <!-- ===== LEFT PANEL ===== -->
      <aside class="rme-left-panel">
        <!-- 路线名称 -->
        <div class="rme-name-bar">
          <input v-model="routeName" class="rme-name-input" placeholder="请输入路线名称" />
        </div>

        <!-- 巡更模式 -->
        <div class="rme-mode-bar">
          <button type="button" class="rme-mode-btn" :class="{ active: routeMode === 'ordered' }" @click="onModeChange('ordered')">顺序巡更</button>
          <button type="button" class="rme-mode-btn" :class="{ active: routeMode === 'unordered' }" @click="onModeChange('unordered')">无序巡更</button>
        </div>

        <!-- 区域/楼层导航 -->
        <div class="cmm-selector-bar">
          <NfSelect class="cmm-area-select" v-model="selectedAreaId" :options="areaSelectOptions" placeholder="室外总览" compact />
          <NfSelect class="cmm-floor-select" v-if="selectedAreaId"
                    v-model="selectedFloorId" :options="floorSelectOptions" placeholder="选择楼层" compact />
        </div>

        <!-- 列表 header -->
        <header class="rme-order-header">
          <span>{{ routeMode === 'ordered' ? '路线顺序' : '已选点位' }}</span>
          <span class="cmm-list-counter">{{ selectedPoints.length }} 点</span>
        </header>

        <!-- ===== 顺序模式: 层级分隔标题 + 序列 ===== -->
        <div v-if="routeMode === 'ordered'" class="rme-order-list">
          <div v-if="!selectedPoints.length" class="cmm-list-empty">在右侧地图上点击巡更点加入路线</div>
          <template v-for="row in orderedListView" :key="row.key">
            <div v-if="row.type === 'header'" class="rme-grp-header">{{ row.label }}</div>
            <div
              v-else
              class="rme-ord-item"
              :class="{ 'is-dragging': dragFromIdx === row.idx, 'drag-over': dragOverIdx === row.idx }"
              draggable="true"
              @dragstart="onDragStart(row.idx)"
              @dragover.prevent="onDragOver(row.idx)"
              @drop="onDrop(row.idx)"
              @dragend="onDragEnd"
            >
              <span class="rme-drag-grip" aria-hidden="true">
                <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="9" cy="6" r="1"/><circle cx="9" cy="12" r="1"/><circle cx="9" cy="18" r="1"/><circle cx="15" cy="6" r="1"/><circle cx="15" cy="12" r="1"/><circle cx="15" cy="18" r="1"/></svg>
              </span>
              <span class="rme-order-badge">{{ row.idx + 1 }}</span>
              <div class="rme-ord-info">
                <span class="rme-ord-name">{{ row.cp.name }}</span>
                <span class="rme-ord-surface">{{ surfaceLabel(row.cp) }}</span>
              </div>
              <button class="rme-remove-btn" type="button" @click="removeAt(row.idx)">&#215;</button>
            </div>
          </template>
        </div>

        <!-- ===== 无序模式: 分组树 (点位行与顺序模式同款卡片) ===== -->
        <div v-else class="rme-order-list">
          <div v-if="!selectedPoints.length" class="cmm-list-empty">在右侧地图上点击巡更点加入路线</div>
          <!-- 室外组 -->
          <template v-if="groupedTree.outdoor.length">
            <div class="rme-grp-header">室外</div>
            <div v-for="p in groupedTree.outdoor" :key="p.uid" class="rme-ord-item is-static">
              <span class="rme-dot-badge"><i class="rme-tree-dot" :class="p.checkpoint.source_type === 'device' ? 'device' : 'virtual'"></i></span>
              <div class="rme-ord-info">
                <span class="rme-ord-name">{{ p.checkpoint.name }}</span>
                <span class="rme-ord-surface">{{ surfaceLabel(p.checkpoint) }}</span>
              </div>
              <button class="rme-remove-btn" type="button" @click="removeByUid(p.uid)">&#215;</button>
            </div>
          </template>
          <!-- 区域 > 楼层 > 点 -->
          <template v-for="area in groupedTree.areas" :key="area.region">
            <div class="rme-grp-header">{{ area.region }}</div>
            <template v-for="fl in area.floors" :key="area.region + fl.floor_name">
              <div class="rme-grp-subheader">{{ fl.floor_name }}</div>
              <div v-for="p in fl.items" :key="p.uid" class="rme-ord-item is-static">
                <span class="rme-dot-badge"><i class="rme-tree-dot" :class="p.checkpoint.source_type === 'device' ? 'device' : 'virtual'"></i></span>
                <div class="rme-ord-info">
                  <span class="rme-ord-name">{{ p.checkpoint.name }}</span>
                  <span class="rme-ord-surface">{{ surfaceLabel(p.checkpoint) }}</span>
                </div>
                <button class="rme-remove-btn" type="button" @click="removeByUid(p.uid)">&#215;</button>
              </div>
            </template>
          </template>
        </div>

        <!-- 提示 -->
        <div class="rme-hint-box">
          <div v-if="routeMode === 'ordered'">· 点击地图巡更点依次加入（可复用，不可连续重复）</div>
          <div v-else>· 点击地图巡更点加入/移除（不计顺序）</div>
          <div v-if="routeMode === 'ordered'">· 拖动列表项调整顺序，可跨层级</div>
          <div v-if="routeMode === 'ordered'">· 同层连线可拖控制点 / 中点新增控制点</div>
        </div>
      </aside>

      <!-- ===== RIGHT MAP ===== -->
      <div class="rme-map-wrap">
        <!-- Outdoor -->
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
        <!-- 室外双击区域进入 提示 -->
        <div v-if="!indoorActive" class="rme-map-tip">双击区域进入室内</div>

        <!-- Indoor -->
        <PatrolFloorPlan
          v-if="indoorActive"
          ref="pfpRef"
          :floor="selectedFloorObj"
          :markers="indoorRouteMarkers"
          :markers-draggable="false"
          style="position:absolute;inset:0;z-index:1"
          @marker-click="onPfpMarkerClick"
        >
          <template v-if="selectedFloorObj" #overlay="{ scale, zoom }">
            <!-- 曲线 + 控制点 -->
            <svg
              :width="selectedFloorObj.image_width"
              :height="selectedFloorObj.image_height"
              style="position:absolute;inset:0;overflow:visible;pointer-events:none"
            >
              <g v-for="seg in visibleSegments" :key="seg.key">
                <path :d="splinePathD(segControlPts(seg), scale)" fill="none" stroke="#06b6d4" stroke-width="3" stroke-opacity="0.55" stroke-linecap="round" stroke-linejoin="round" />
                <!-- 流水方向(按顺序递增) -->
                <path class="rme-flow" :d="splinePathD(segControlPts(seg), scale)" fill="none" stroke="#06b6d4" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round" />
                <circle
                  v-for="(w, wi) in (segWaypoints[seg.key] || [])" :key="'w'+wi"
                  :cx="w[0] * scale" :cy="w[1] * scale" :r="7 / zoom"
                  fill="#fff" stroke="#06b6d4" :stroke-width="2.5 / zoom"
                  style="cursor:grab;pointer-events:all"
                  @mousedown.prevent.stop="onSegHandle($event, seg, wi, false)"
                />
                <circle
                  v-for="(mp, mi) in segMidpoints(seg)" :key="'m'+mi"
                  :cx="mp[0] * scale" :cy="mp[1] * scale" :r="5 / zoom"
                  fill="#1e40af" stroke="#fff" :stroke-width="1.5 / zoom"
                  style="cursor:crosshair;pointer-events:all"
                  @mousedown.prevent.stop="onSegHandle($event, seg, mi, true)"
                />
              </g>
            </svg>
            <!-- 跨面切换标注 (req 4) -->
            <div style="position:absolute;inset:0;overflow:visible;pointer-events:none">
              <div
                v-for="(t, ti) in surfaceTransitions" :key="'t'+ti"
                class="rme-anno"
                :style="annoStyle(t, scale, zoom)"
              >
                <span v-if="t.enter" class="rme-anno-in">↰ 来自 {{ t.enter }}</span>
                <span v-if="t.exit" class="rme-anno-out">前往 {{ t.exit }} ↳</span>
              </div>
            </div>
          </template>
        </PatrolFloorPlan>

        <!-- 室内: 返回室外 -->
        <button v-if="indoorActive" class="rme-back-outdoor" type="button" @click="exitToOutdoor">← 返回室外</button>
      </div>
    </div>

    <NfToast v-model:visible="toast.visible" :message="toast.message" :type="toast.type" />
  </PageLayout>
</template>

<script setup>
import "../../styles/patrol-map.css"

import { ref, reactive, computed, onMounted, onUnmounted, watch, nextTick } from "vue"
import { useRoute, useRouter } from "vue-router"
import { useProjectStore } from "../../stores/project"

import PageLayout from "../../components/PageLayout.vue"
import NfBreadcrumb from "../../components/NfBreadcrumb.vue"
import NfSelect from "../../components/NfSelect.vue"
import NfToast from "../../components/NfToast.vue"

import LocationMapBase from "../location-map/components/LocationMapBase.vue"
import PatrolFloorPlan from "../../components/patrol/PatrolFloorPlan.vue"
import { patrolApi } from "../../api/patrol"
import { api } from "../../api"
import { sampleSpline, splinePathD } from "../../services/patrol/curve"

const route  = useRoute()
const router = useRouter()
const projectStore = useProjectStore()
const projectId = computed(() => Number(route.query.project_id) || projectStore.currentProjectId || 1)

const toast = reactive({ visible: false, message: "", type: "success" })
function showToast(message, type = "success") { toast.message = message; toast.type = type; toast.visible = true }

// ===== Data =====
const allCheckpoints = ref([])
const routeName      = ref("")
const editRouteId    = ref(null)
const routeMode      = ref("ordered")          // 'ordered' | 'unordered'

// selected occurrences: [{ uid, checkpoint }]  (uid stable per occurrence -> supports repeats + reorder)
const selectedPoints = ref([])
let _uidSeq = 1
function _newUid() { return "u" + (_uidSeq++) }

// segment waypoints keyed by uid-pair (same-surface segments only)
const segWaypoints = ref({})
const segKey = (aUid, bUid) => aUid + ">" + bUid
const surfaceOf = (cp) => cp.point_type === "indoor" ? ("floor:" + cp.floor_id) : "outdoor"

// ===== Area/floor data =====
const areasData = ref([])
async function loadAreasData() {
  try {
    const data = await api.get('/api/areas?project_id=' + projectId.value)
    areasData.value = Array.isArray(data) ? data : []
  } catch (e) { console.error('[RME] loadAreasData', e); areasData.value = [] }
}

const selectedAreaId  = ref("")
const selectedFloorId = ref("")
const areaSelectOptions = computed(() => [
  { value: "", label: "室外总览" },
  ...areasData.value.filter(a => a.floors && a.floors.length).map(a => ({ value: String(a.id), label: a.name })),
])
const selectedAreaObj = computed(() => areasData.value.find(a => String(a.id) === String(selectedAreaId.value)) || null)
const floorSelectOptions = computed(() => {
  if (!selectedAreaObj.value) return []
  const floors = [...(selectedAreaObj.value.floors || [])]
  floors.sort((a, b) => (a.floor_num ?? 0) - (b.floor_num ?? 0))   // 按楼层顺序
  return floors.map(f => ({ value: String(f.id), label: f.name }))
})
const selectedFloorObj = computed(() => {
  if (!selectedAreaObj.value || !selectedFloorId.value) return null
  return (selectedAreaObj.value.floors || []).find(f => String(f.id) === String(selectedFloorId.value)) || null
})
const indoorActive = computed(() => !!selectedFloorId.value && !!selectedFloorObj.value)
const currentSurface = computed(() => indoorActive.value ? ("floor:" + selectedFloorId.value) : "outdoor")

// ===== Helpers =====
function _esc(s) {
  const m = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }
  return String(s == null ? "" : s).replace(/[&<>"]/g, c => m[c])
}
function isSelected(cpId) { return selectedPoints.value.some(p => p.checkpoint.id === cpId) }
function orderNumbersFor(cpId) {
  const ns = []
  selectedPoints.value.forEach((p, i) => { if (p.checkpoint.id === cpId) ns.push(i + 1) })
  return ns
}
function surfaceLabel(cp) {
  if (cp.point_type !== "indoor") return "室外"
  const fn = cp.floor_name || ("楼层" + cp.floor_id)
  return cp.region ? (cp.region + " · " + fn) : fn
}
// outdoor center [lng,lat] of the indoor area a checkpoint belongs to (for cross connectors)
function areaCenterFor(cp) {
  if (cp.point_type !== "indoor") return null
  const a = areasData.value.find(x => x.name === cp.region)
  if (!a) return null
  const c = a.center || (a.center_lng != null ? [a.center_lng, a.center_lat] : null)
  return (Array.isArray(c) && c.length === 2 && c[0] != null && c[1] != null) ? c : null
}
// 双击室外区域 -> 进入该区域室内; 室内 -> 返回室外
function onAreaDblclick(area) { if (area && area.id != null) selectedAreaId.value = String(area.id) }
function exitToOutdoor() { selectedAreaId.value = "" }
// place the 来自/前往 label above the point's name tip (name top ~74px above anchor)
function annoStyle(t, scale, zoom) {
  return {
    left: (t.cp.indoor_pos_x * scale) + "px",
    top: (t.cp.indoor_pos_y * scale - 90 / zoom) + "px",
    transform: `translate(-50%,-100%) scale(${1 / zoom})`,
    transformOrigin: "center bottom",
  }
}

// ===== Ordered-list view: sequence with hierarchy section headers =====
const orderedListView = computed(() => {
  const rows = []
  let prevSurf = null
  selectedPoints.value.forEach((p, i) => {
    const surf = surfaceOf(p.checkpoint)
    if (surf !== prevSurf) {
      rows.push({ type: "header", label: surfaceLabel(p.checkpoint), key: "h" + i })
      prevSurf = surf
    }
    rows.push({ type: "item", idx: i, uid: p.uid, cp: p.checkpoint, key: p.uid })
  })
  return rows
})

// ===== Unordered grouped tree =====
const groupedTree = computed(() => {
  const outdoor = selectedPoints.value.filter(p => p.checkpoint.point_type !== "indoor")
  const areaMap = {}
  for (const p of selectedPoints.value) {
    const cp = p.checkpoint
    if (cp.point_type !== "indoor") continue
    const r = cp.region || "未命名区域"
    if (!areaMap[r]) areaMap[r] = { region: r, floors: {} }
    const fk = String(cp.floor_id)
    if (!areaMap[r].floors[fk]) areaMap[r].floors[fk] = { floor_name: cp.floor_name || ("楼层" + cp.floor_id), items: [] }
    areaMap[r].floors[fk].items.push(p)
  }
  return { outdoor, areas: Object.values(areaMap).map(a => ({ region: a.region, floors: Object.values(a.floors) })) }
})

// ===== Route segments (ordered only) =====
const routeSegments = computed(() => {
  if (routeMode.value !== "ordered") return []
  const segs = []
  const pts = selectedPoints.value
  for (let i = 0; i < pts.length - 1; i++) {
    const a = pts[i], b = pts[i + 1]
    const sa = surfaceOf(a.checkpoint), sb = surfaceOf(b.checkpoint)
    const cross = sa !== sb
    segs.push({ key: segKey(a.uid, b.uid), from: a.checkpoint, to: b.checkpoint, surface: cross ? null : sa, cross })
  }
  return segs
})
const visibleSegments = computed(() =>
  routeSegments.value.filter(s => !s.cross && s.surface === currentSurface.value)
)
function segControlPts(seg) {
  const out = currentSurface.value === "outdoor"
  const A = out ? [seg.from.longitude, seg.from.latitude] : [seg.from.indoor_pos_x, seg.from.indoor_pos_y]
  const B = out ? [seg.to.longitude, seg.to.latitude] : [seg.to.indoor_pos_x, seg.to.indoor_pos_y]
  const W = segWaypoints.value[seg.key] || []
  return [A, ...W.map(p => [p[0], p[1]]), B]
}
function segMidpoints(seg) {
  const P = segControlPts(seg)
  const mids = []
  for (let i = 0; i < P.length - 1; i++) mids.push([(P[i][0] + P[i + 1][0]) / 2, (P[i][1] + P[i + 1][1]) / 2])
  return mids
}
function _pruneSegWaypoints() {
  const live = new globalThis.Set(routeSegments.value.filter(s => !s.cross).map(s => s.key))
  const next = {}
  for (const k of Object.keys(segWaypoints.value)) if (live.has(k)) next[k] = segWaypoints.value[k]
  segWaypoints.value = next
}

// ===== Cross-surface transitions on the current surface (req 4) =====
const surfaceTransitions = computed(() => {
  if (routeMode.value !== "ordered") return []
  const cur = currentSurface.value
  const pts = selectedPoints.value
  const res = []
  for (let i = 0; i < pts.length; i++) {
    const cp = pts[i].checkpoint
    if (surfaceOf(cp) !== cur) continue
    let enter = null, exit = null
    if (i > 0 && surfaceOf(pts[i - 1].checkpoint) !== cur) enter = surfaceLabel(pts[i - 1].checkpoint)
    if (i < pts.length - 1 && surfaceOf(pts[i + 1].checkpoint) !== cur) exit = surfaceLabel(pts[i + 1].checkpoint)
    if (enter || exit) res.push({ cp, enter, exit })
  }
  return res
})

// ===== Load checkpoints =====
async function loadCheckpoints() {
  try { allCheckpoints.value = await patrolApi.checkpoints.list() }
  catch (e) { console.error("[RME] loadCheckpoints", e) }
}

// ===== Indoor PFP markers =====
const indoorRouteMarkers = computed(() => {
  if (!selectedFloorId.value) return []
  const fStr = String(selectedFloorId.value)
  const result = []
  for (const cp of allCheckpoints.value) {
    if (cp.point_type !== "indoor") continue
    if (String(cp.floor_id) !== fStr) continue
    if (cp.indoor_pos_x == null || cp.indoor_pos_y == null) continue
    const inRoute = isSelected(cp.id)
    const ns = orderNumbersFor(cp.id)
    result.push({
      id: cp.id, x: cp.indoor_pos_x, y: cp.indoor_pos_y,
      kind: inRoute ? "in-route" : (cp.source_type === "device" ? "device" : "virtual"),
      label: cp.name || "",
      order: (routeMode.value === "ordered" && ns.length) ? ns.join(",") : null,
      selected: inRoute, disabled: cp.status === "disabled",
    })
  }
  return result
})

// ===== Map state =====
const mapRef  = ref(null)
const pfpRef  = ref(null)
let   mapInst = null
let   mapReady = false

const outdoorCpMarkers = new globalThis.Map()
function _cpColorClass(cp) { return cp.source_type === "device" ? "device" : "virtual" }

function renderOutdoorMarkers() {
  if (!mapInst) return
  for (const [, mk] of outdoorCpMarkers) { try { mapInst.remove(mk) } catch (_) {} }
  outdoorCpMarkers.clear()
  for (const cp of allCheckpoints.value) {
    if (cp.point_type === "indoor") continue
    if (cp.longitude == null || cp.latitude == null) continue
    const mk = new window.AMap.Marker({
      position: [cp.longitude, cp.latitude], content: _makeOutdoorEl(cp),
      offset: new window.AMap.Pixel(0, 0), zIndex: 100,
    })
    mapInst.add(mk)
    outdoorCpMarkers.set(cp.id, mk)
  }
}
function _makeOutdoorEl(cp) {
  const inRoute = isSelected(cp.id)
  const ns = orderNumbersFor(cp.id)
  let cap
  if (inRoute) cap = (routeMode.value === "ordered" && ns.length) ? ns.join(",") : "✓"
  else cap = (cp.source_type === "device" ? "B" : "P")
  const root = document.createElement("div")
  root.className = `pcm-marker ${_cpColorClass(cp)}${inRoute ? " in-route" : ""}`
  if (cp.status === "disabled") root.classList.add("disabled")
  root.innerHTML = `
    <div class="pcm-pin-glow"></div>
    <div class="pcm-pin-line"></div>
    <div class="pcm-pin-cap">${cap}</div>
    <div class="pcm-pin-name">${_esc(cp.name)}</div>
  `
  root.addEventListener("click", (e) => { e.stopPropagation(); onMapPick(cp) })
  return root
}
function refreshOutdoorMarkerStyles() {
  for (const [cpId, mk] of outdoorCpMarkers) {
    const cp = allCheckpoints.value.find(c => c.id === cpId)
    if (cp) mk.setContent(_makeOutdoorEl(cp))
  }
}

// ===== Outdoor curves + handles + annotations =====
const segPolylines = new globalThis.Map()
const segHandles   = new globalThis.Map()
const annoMarkers  = []

// flow animation (traveling glow dot — AMap has no native dash-offset animation)
let _flowPaths = []          // [[ [lng,lat],... ], ...] in order direction
let _flowRAF = null
let _flowT = 0
const flowDots = []          // [{ mk, pts }]
function _stopFlow() {
  if (_flowRAF) { cancelAnimationFrame(_flowRAF); _flowRAF = null }
  for (const d of flowDots) { try { mapInst && mapInst.remove(d.mk) } catch (_) {} }
  flowDots.length = 0
}
function _along(pts, t) {
  if (!pts || pts.length < 2) return pts && pts[0]
  const seg = (pts.length - 1) * t
  const i = Math.min(pts.length - 2, Math.floor(seg))
  const f = seg - i, a = pts[i], b = pts[i + 1]
  return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f]
}
function _startFlow() {
  _stopFlow()
  if (!_flowPaths.length) return
  for (const pts of _flowPaths) {
    if (!pts || pts.length < 2) continue
    const el = document.createElement("div")
    el.style.cssText = "width:10px;height:10px;border-radius:50%;background:#06b6d4;box-shadow:0 0 9px 2px rgba(6,182,212,0.85);transform:translate(-50%,-50%)"
    const mk = new window.AMap.Marker({ position: pts[0], content: el, offset: new window.AMap.Pixel(0, 0), zIndex: 56, clickable: false })
    mapInst.add(mk)
    flowDots.push({ mk, pts })
  }
  if (!flowDots.length) return
  const step = () => {
    _flowT = (_flowT + 0.007) % 1
    for (const d of flowDots) { const p = _along(d.pts, _flowT); if (p) d.mk.setPosition(p) }
    _flowRAF = requestAnimationFrame(step)
  }
  _flowRAF = requestAnimationFrame(step)
}

function _clearOutdoorCurves() {
  if (!mapInst) return
  _stopFlow()
  for (const [, pl] of segPolylines) { try { mapInst.remove(pl) } catch (_) {} }
  segPolylines.clear()
  for (const [, arr] of segHandles) { for (const h of arr) { try { mapInst.remove(h) } catch (_) {} } }
  segHandles.clear()
  for (const m of annoMarkers) { try { mapInst.remove(m) } catch (_) {} }
  annoMarkers.length = 0
}
function renderOutdoorCurves() {
  if (!mapInst || indoorActive.value) return
  _clearOutdoorCurves()
  _flowPaths = []
  for (const seg of visibleSegments.value) {
    const P = segControlPts(seg)
    const sampled = sampleSpline(P, 16)
    _flowPaths.push(sampled)
    const pl = new window.AMap.Polyline({
      path: sampled, strokeColor: "#06b6d4", strokeWeight: 4,
      strokeOpacity: 0.9, lineJoin: "round", lineCap: "round", zIndex: 50,
      showDir: true,   // 静态方向箭头(流动由 _startFlow 的游走光点表现)
    })
    mapInst.add(pl); segPolylines.set(seg.key, pl)
    const handles = []
    ;(segWaypoints.value[seg.key] || []).forEach((w, wi) => handles.push(_mkOutHandle(seg.key, wi, false, w)))
    segMidpoints(seg).forEach((mp, mi) => handles.push(_mkOutHandle(seg.key, mi, true, mp)))
    handles.forEach(h => mapInst.add(h))
    segHandles.set(seg.key, handles)
  }
  _renderOutdoorAnnotations()
  _renderOutdoorCrossConnectors()
  _startFlow()
}

// 室外->室内(或反之)跨面段: 在室外地图上把室外点连到该室内区域中心 (req 2)
function _renderOutdoorCrossConnectors() {
  if (routeMode.value !== "ordered") return
  for (const seg of routeSegments.value) {
    if (!seg.cross) continue
    const aOut = seg.from.point_type !== "indoor"
    const bOut = seg.to.point_type !== "indoor"
    if (aOut === bOut) continue   // 需恰好一端室外一端室内
    const outCp = aOut ? seg.from : seg.to
    const inCp  = aOut ? seg.to : seg.from
    if (outCp.longitude == null || outCp.latitude == null) continue
    const center = areaCenterFor(inCp)
    if (!center) continue
    const path = aOut ? [[outCp.longitude, outCp.latitude], center] : [center, [outCp.longitude, outCp.latitude]]
    const pl = new window.AMap.Polyline({
      path, strokeColor: "#8b5cf6", strokeWeight: 3, strokeOpacity: 0.85,
      strokeStyle: "dashed", strokeDasharray: [8, 6], showDir: true, lineJoin: "round", zIndex: 48,
    })
    mapInst.add(pl); segPolylines.set("cross_" + seg.key, pl)
    _flowPaths.push(path)
    const el = document.createElement("div")
    el.style.cssText = "transform:translate(-50%,-50%);background:rgba(139,92,246,.92);color:#fff;font-size:10px;font-weight:600;padding:2px 8px;border-radius:8px;white-space:nowrap;box-shadow:0 1px 4px rgba(0,0,0,.3)"
    el.textContent = (aOut ? "进入 " : "来自 ") + (inCp.region || "室内")
    const mk = new window.AMap.Marker({ position: center, content: el, offset: new window.AMap.Pixel(0, 0), zIndex: 121 })
    mapInst.add(mk); annoMarkers.push(mk)
  }
}
function _renderOutdoorAnnotations() {
  if (routeMode.value !== "ordered") return
  for (const t of surfaceTransitions.value) {
    const cp = t.cp
    if (cp.longitude == null || cp.latitude == null) continue
    const el = document.createElement("div")
    el.style.cssText = "display:flex;flex-direction:column;gap:2px;transform:translate(-50%,-100%);white-space:nowrap;font-size:11px;font-weight:600"
    let html = ""
    if (t.enter) html += `<span style="background:rgba(6,182,212,.92);color:#fff;padding:1px 7px;border-radius:8px;box-shadow:0 1px 4px rgba(0,0,0,.3)">↰ 来自 ${_esc(t.enter)}</span>`
    if (t.exit)  html += `<span style="background:rgba(245,158,11,.95);color:#1f2937;padding:1px 7px;border-radius:8px;box-shadow:0 1px 4px rgba(0,0,0,.3)">前往 ${_esc(t.exit)} ↳</span>`
    el.innerHTML = html
    const mk = new window.AMap.Marker({ position: [cp.longitude, cp.latitude], content: el, offset: new window.AMap.Pixel(0, -82), zIndex: 130 })
    mapInst.add(mk); annoMarkers.push(mk)
  }
}
function _mkOutHandle(key, index, isMid, pos) {
  const el = document.createElement("div")
  el.style.cssText = isMid
    ? "width:11px;height:11px;border-radius:50%;background:#1e40af;border:2px solid #fff;box-shadow:0 1px 4px rgba(0,0,0,.35);cursor:crosshair;transform:translate(-50%,-50%)"
    : "width:14px;height:14px;border-radius:50%;background:#fff;border:2.5px solid #06b6d4;box-shadow:0 1px 5px rgba(0,0,0,.3);cursor:grab;transform:translate(-50%,-50%)"
  const mk = new window.AMap.Marker({ position: pos, content: el, draggable: true, offset: new window.AMap.Pixel(0, 0), zIndex: isMid ? 60 : 70, bubble: true })
  let dragIdx = index, inserted = !isMid
  mk.on("dragstart", () => {
    if (isMid && !inserted) {
      const p = mk.getPosition()
      const wps = [...(segWaypoints.value[key] || [])]
      wps.splice(index, 0, [p.getLng(), p.getLat()])
      dragIdx = index; inserted = true
      segWaypoints.value = { ...segWaypoints.value, [key]: wps }
    }
  })
  mk.on("dragging", () => {
    const p = mk.getPosition()
    const wps = [...(segWaypoints.value[key] || [])]
    if (wps[dragIdx]) { wps[dragIdx] = [p.getLng(), p.getLat()]; segWaypoints.value = { ...segWaypoints.value, [key]: wps }; _resampleSeg(key) }
  })
  mk.on("dragend", () => renderOutdoorCurves())
  return mk
}
function _resampleSeg(key) {
  const seg = visibleSegments.value.find(s => s.key === key); if (!seg) return
  const pl = segPolylines.get(key)
  if (pl) pl.setPath(sampleSpline(segControlPts(seg), 16))
}

// ===== Indoor SVG handle drag =====
function onSegHandle(ev, seg, index, isMid) {
  ev.preventDefault(); ev.stopPropagation()
  const key = seg.key
  let dragIdx = index
  if (isMid) {
    const w = pfpRef.value?.clientToWorld(ev.clientX, ev.clientY); if (!w) return
    const wps = [...(segWaypoints.value[key] || [])]
    wps.splice(index, 0, [w.x, w.y]); dragIdx = index
    segWaypoints.value = { ...segWaypoints.value, [key]: wps }
  }
  const onMove = (mv) => {
    mv.preventDefault()
    const w = pfpRef.value?.clientToWorld(mv.clientX, mv.clientY); if (!w) return
    const wps = [...(segWaypoints.value[key] || [])]
    if (wps[dragIdx]) { wps[dragIdx] = [w.x, w.y]; segWaypoints.value = { ...segWaypoints.value, [key]: wps } }
  }
  const onUp = () => { document.removeEventListener("mousemove", onMove); document.removeEventListener("mouseup", onUp) }
  document.addEventListener("mousemove", onMove)
  document.addEventListener("mouseup", onUp)
}

// ===== Map pick (click) =====
function onMapPick(cp) {
  if (cp.status === "disabled") { showToast("该点位已停用，不能加入路线", "error"); return }
  if (routeMode.value === "ordered") {
    const last = selectedPoints.value[selectedPoints.value.length - 1]
    if (last && last.checkpoint.id === cp.id) { showToast("不能连续重复同一巡更点", "error"); return }
    selectedPoints.value.push({ uid: _newUid(), checkpoint: cp })
  } else {
    const idx = selectedPoints.value.findIndex(p => p.checkpoint.id === cp.id)
    if (idx >= 0) selectedPoints.value.splice(idx, 1)
    else selectedPoints.value.push({ uid: _newUid(), checkpoint: cp })
  }
  _afterRouteChange()
}
function onPfpMarkerClick(id) {
  const cp = allCheckpoints.value.find(c => c.id === id)
  if (cp) onMapPick(cp)
}

// ===== Remove / reorder =====
function removeAt(idx) { selectedPoints.value.splice(idx, 1); _afterRouteChange() }
function removeByUid(uid) {
  const idx = selectedPoints.value.findIndex(p => p.uid === uid)
  if (idx >= 0) { selectedPoints.value.splice(idx, 1); _afterRouteChange() }
}
let dragFromIdx = -1
const dragOverIdx = ref(-1)
function onDragStart(idx) { dragFromIdx = idx }
function onDragOver(idx) { dragOverIdx.value = idx }
function onDrop(idx) {
  if (dragFromIdx < 0 || dragFromIdx === idx) { dragOverIdx.value = -1; return }
  const items = [...selectedPoints.value]
  const [moved] = items.splice(dragFromIdx, 1)
  items.splice(idx, 0, moved)
  selectedPoints.value = items
  dragOverIdx.value = -1
  _afterRouteChange()
}
function onDragEnd() { dragFromIdx = -1; dragOverIdx.value = -1 }

function _afterRouteChange() {
  _pruneSegWaypoints()
  if (!indoorActive.value) { refreshOutdoorMarkerStyles(); renderOutdoorCurves() }
}

// ===== Mode change =====
function onModeChange(m) {
  if (m === routeMode.value) return
  routeMode.value = m
  if (m === "unordered") {
    const seen = new globalThis.Set(); const uniq = []
    for (const p of selectedPoints.value) { if (!seen.has(p.checkpoint.id)) { seen.add(p.checkpoint.id); uniq.push(p) } }
    selectedPoints.value = uniq
    segWaypoints.value = {}
  }
  _afterRouteChange()
}

// ===== Map ready / load =====
let _didLoad = false
async function onMapReady(inst) {
  mapInst = inst
  if (!allCheckpoints.value.length) await loadCheckpoints()
  renderOutdoorMarkers()
  renderOutdoorCurves()
  if (!_didLoad) { _didLoad = true; await _loadExistingRoute() }
  mapReady = true
}
async function _loadExistingRoute() {
  const routeId = route.params.id || route.query.id
  if (!routeId) return
  try {
    const rt = await patrolApi.routes.get(routeId)
    if (!rt) return
    editRouteId.value = rt.id
    routeName.value = rt.name || ""
    routeMode.value = rt.route_mode === "unordered" ? "unordered" : "ordered"

    const sorted = [...(rt.points || [])].sort((a, b) => (a.order || 0) - (b.order || 0))
    const rebuilt = []
    for (const p of sorted) {
      const cp = allCheckpoints.value.find(c => c.id === p.checkpoint_id)
      if (cp) rebuilt.push({ uid: _newUid(), checkpoint: cp })
    }
    selectedPoints.value = rebuilt

    // restore segment waypoints by position (handles repeats)
    const pp = rt.polyline_path
    if (pp && !Array.isArray(pp) && pp.version === 2 && Array.isArray(pp.segments)) {
      const w = {}
      pp.segments.forEach((s, i) => {
        if (!s.cross && s.waypoints && s.waypoints.length) {
          const a = rebuilt[i], b = rebuilt[i + 1]
          if (a && b) w[segKey(a.uid, b.uid)] = s.waypoints
        }
      })
      segWaypoints.value = w
    }

    refreshOutdoorMarkerStyles()
    renderOutdoorCurves()

    const firstCp = rebuilt[0]?.checkpoint
    if (firstCp && firstCp.point_type === "indoor" && firstCp.region) {
      const targetArea = areasData.value.find(a => a.name === firstCp.region)
      if (targetArea) selectedAreaId.value = String(targetArea.id)
    }
  } catch (e) { console.error("[RME] load route", e) }
}

// ===== Watchers =====
watch(selectedAreaId, (newAreaId) => {
  if (!newAreaId) { selectedFloorId.value = ""; return }
  const area = areasData.value.find(a => String(a.id) === String(newAreaId))
  if (!area) return
  const floors = area.floors || []
  let targetFloorId = null
  const firstIndoorInArea = selectedPoints.value.map(p => p.checkpoint)
    .find(cp => cp.point_type === "indoor" && cp.region === area.name && cp.floor_id != null)
  if (firstIndoorInArea) {
    const m = floors.find(f => String(f.id) === String(firstIndoorInArea.floor_id))
    if (m) targetFloorId = String(m.id)
  }
  if (!targetFloorId) {
    const basis = floors.find(f => f.is_basis)
    const asc = floors.filter(f => (f.floor_num ?? 0) >= 1).sort((a, b) => (a.floor_num || 0) - (b.floor_num || 0))
    const def = basis || asc[0] || floors[0]
    targetFloorId = def ? String(def.id) : null
  }
  if (targetFloorId) selectedFloorId.value = targetFloorId
})
watch(currentSurface, (surf) => {
  if (surf === "outdoor") {
    if (mapInst && !indoorActive.value) nextTick(() => { renderOutdoorMarkers(); renderOutdoorCurves() })
  } else {
    _clearOutdoorCurves()
  }
})

// ===== Save =====
async function saveRoute() {
  if (!routeName.value.trim()) { showToast("请填写路线名称", "error"); return }
  if (!selectedPoints.value.length) { showToast("请至少选择一个巡更点", "error"); return }

  const points = selectedPoints.value.map((item, idx) => ({
    checkpoint_id: item.checkpoint.id, order: idx + 1, eta_offset_min: 0,
  }))
  const hasIndoor  = selectedPoints.value.some(p => p.checkpoint.point_type === "indoor")
  const hasOutdoor = selectedPoints.value.some(p => p.checkpoint.point_type !== "indoor")
  const mapType    = hasIndoor && hasOutdoor ? "indoor_outdoor" : hasIndoor ? "indoor" : "outdoor"
  const firstCp = selectedPoints.value[0]?.checkpoint
  const firstIndoor = selectedPoints.value.find(p => p.checkpoint.point_type === "indoor")?.checkpoint

  const payload = {
    name: routeName.value.trim(),
    description: "",
    estimated_min: 30,
    map_type: mapType,
    route_mode: routeMode.value,
    area_id: firstIndoor?.area_id ?? firstCp?.area_id ?? null,
    floor_id: firstIndoor?.floor_id ?? null,
    status: "enabled",
    points,
    polyline_path: {
      version: 2,
      segments: routeSegments.value.map(s => ({
        from: s.from.id, to: s.to.id, surface: s.surface, cross: s.cross,
        waypoints: s.cross ? [] : (segWaypoints.value[s.key] || []),
      })),
    },
  }
  try {
    if (editRouteId.value) { await patrolApi.routes.update(editRouteId.value, payload); showToast("路线已更新") }
    else { await patrolApi.routes.create(payload); showToast("路线已保存") }
    setTimeout(() => router.push("/patrol/locations"), 800)
  } catch (e) { console.error("[RME] save route", e); showToast("保存失败", "error") }
}

// ===== Lifecycle =====
onMounted(async () => { await Promise.all([loadAreasData(), loadCheckpoints()]) })
onUnmounted(() => { _clearOutdoorCurves() })
</script>

<style scoped>
.rme-topbar { display: flex; align-items: center; justify-content: space-between; padding: 8px 0 0; gap: 8px; }
.rme-btn {
  padding: 6px 14px; border-radius: 6px; font-size: 13px; font-weight: 500; cursor: pointer;
  border: 1px solid var(--border-light, rgba(255,255,255,0.1));
  background: var(--input-bg, rgba(255,255,255,0.07)); color: var(--text-secondary, #94a3b8); transition: all 0.15s;
}
.rme-btn:hover { color: var(--text-primary, #e5e7eb); }
.rme-btn-primary { background: #06b6d4; color: #0f172a; border-color: transparent; }
.rme-btn-primary:hover { background: #0891b2; }

.rme-body { display: flex; height: 100%; overflow: hidden; }

/* ===== LEFT PANEL (light) ===== */
.rme-left-panel {
  width: 300px; flex-shrink: 0; display: flex; flex-direction: column;
  border-right: 1px solid rgba(15,23,42,0.08); background: rgba(255,255,255,0.96);
  overflow: hidden; font-size: 12px; color: #0f172a;
}
.rme-name-bar { padding: 10px 14px 8px; border-bottom: 1px solid rgba(15,23,42,0.06); flex-shrink: 0; }
.rme-name-input {
  width: 100%; box-sizing: border-box; height: 30px; padding: 0 10px;
  border: 1px solid rgba(15,23,42,0.12); border-radius: 5px; font-size: 13px; color: #0f172a;
  background: rgba(255,255,255,0.7); outline: none;
}
.rme-name-input:focus { border-color: #06b6d4; }

/* mode toggle */
.rme-mode-bar {
  display: flex; gap: 6px; padding: 8px 14px; flex-shrink: 0;
  border-bottom: 1px solid rgba(15,23,42,0.06);
}
.rme-mode-btn {
  flex: 1; height: 30px; border: 1px solid rgba(15,23,42,0.12); border-radius: 6px;
  background: rgba(255,255,255,0.6); color: #475569; font-size: 12.5px; font-weight: 600;
  cursor: pointer; transition: all 0.12s;
}
.rme-mode-btn:hover { border-color: #06b6d4; }
.rme-mode-btn.active { background: #06b6d4; color: #fff; border-color: #06b6d4; }

/* selector bar (copied from CMM) */
.cmm-selector-bar {
  display: flex; flex-direction: row; gap: 8px; align-items: center; padding: 8px 14px;
  border-bottom: 1px solid rgba(15,23,42,0.06); flex-shrink: 0;
}
.cmm-selector-bar > * { flex: 1; min-width: 0; }
.cmm-selector-bar .cmm-area-select { flex: 1.4; }
.cmm-selector-bar .cmm-floor-select { flex: 1; }
:deep(.cmm-selector-bar .nf-select-trigger) { font-size: 13px; white-space: nowrap; overflow: hidden; }
:deep(.cmm-selector-bar .nf-select-trigger .nf-select-value) { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
:deep(.cmm-selector-bar .nf-select-option) { font-size: 13px; }
:deep(.cmm-selector-bar .nf-select-dropdown) { min-width: 0 !important; width: 100% !important; box-sizing: border-box; }

.cmm-list-counter { color: #94a3b8; font-size: 11px; }
.cmm-list-empty { text-align: center; color: #94a3b8; font-size: 12px; padding: 24px 16px; line-height: 1.6; }

.rme-order-header {
  display: flex; align-items: baseline; gap: 6px; padding: 9px 14px 7px; flex-shrink: 0;
  border-bottom: 1px solid rgba(15,23,42,0.06);
  font-size: 13px; font-weight: 600; color: #0f172a; background: rgba(6,182,212,0.04);
}
.rme-order-header .cmm-list-counter { flex: 1; text-align: right; }
.rme-order-list { flex: 1; min-height: 80px; overflow-y: auto; padding: 4px 0; }

/* custom scrollbar (list + dropdown 一致) */
.rme-order-list::-webkit-scrollbar { width: 8px; }
.rme-order-list::-webkit-scrollbar-track { background: transparent; }
.rme-order-list::-webkit-scrollbar-thumb { background: rgba(15,23,42,0.18); border-radius: 4px; border: 2px solid transparent; background-clip: padding-box; }
.rme-order-list::-webkit-scrollbar-thumb:hover { background: rgba(15,23,42,0.32); background-clip: padding-box; }
:deep(.cmm-selector-bar .nf-select-dropdown::-webkit-scrollbar) { width: 8px; }
:deep(.cmm-selector-bar .nf-select-dropdown::-webkit-scrollbar-track) { background: transparent; }
:deep(.cmm-selector-bar .nf-select-dropdown::-webkit-scrollbar-thumb) { background: rgba(15,23,42,0.18); border-radius: 4px; border: 2px solid transparent; background-clip: padding-box; }
:deep(.cmm-selector-bar .nf-select-dropdown::-webkit-scrollbar-thumb:hover) { background: rgba(15,23,42,0.32); background-clip: padding-box; }

/* hierarchy headers */
.rme-grp-header {
  padding: 6px 14px 4px; font-size: 11px; font-weight: 700; color: #0e7490;
  background: rgba(6,182,212,0.06); letter-spacing: 0.02em;
  position: sticky; top: 0; z-index: 1;
}
.rme-grp-subheader { padding: 4px 14px 4px 26px; font-size: 11px; font-weight: 600; color: #64748b; }

/* ordered item */
.rme-ord-item {
  display: flex; align-items: center; gap: 8px; padding: 8px 12px; margin: 2px 8px;
  border-radius: 8px; border: 1px solid transparent; background: rgba(255,255,255,0.5);
  cursor: grab; transition: transform 0.12s, box-shadow 0.12s, opacity 0.12s, border-color 0.12s;
}
.rme-ord-item:hover { background: rgba(6,182,212,0.06); }
.rme-ord-item:active { cursor: grabbing; }
.rme-ord-item.is-dragging { opacity: 0.4; transform: scale(0.97); box-shadow: 0 6px 18px rgba(8,15,40,0.18); }
.rme-ord-item.drag-over { border-color: #06b6d4; border-style: dashed; transform: translateY(2px); box-shadow: 0 -2px 0 0 #06b6d4 inset; }
.rme-drag-grip { color: #cbd5e1; display: flex; align-items: center; flex-shrink: 0; cursor: grab; }
.rme-ord-item:hover .rme-drag-grip { color: #06b6d4; }
.rme-order-badge {
  width: 20px; height: 20px; border-radius: 50%; background: #06b6d4; color: #fff;
  font-size: 11px; font-weight: 700; display: flex; align-items: center; justify-content: center; flex-shrink: 0;
}
.rme-ord-info { flex: 1; overflow: hidden; display: flex; flex-direction: column; gap: 2px; }
.rme-ord-name { font-size: 13px; color: #0f172a; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.rme-ord-surface { font-size: 10px; color: #64748b; }
.rme-remove-btn {
  background: none; border: none; color: #94a3b8; cursor: pointer; font-size: 16px; line-height: 1;
  padding: 2px 4px; border-radius: 4px; flex-shrink: 0; transition: color 0.12s, background 0.12s;
}
.rme-remove-btn:hover { color: #ef4444; background: rgba(239,68,68,0.10); }

/* unordered: reuse ordered card; static (no drag) + colored dot in badge slot */
.rme-ord-item.is-static { cursor: default; }
.rme-ord-item.is-static:active { cursor: default; }
.rme-dot-badge { width: 20px; height: 20px; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
.rme-tree-dot { width: 11px; height: 11px; border-radius: 50%; flex-shrink: 0; display: inline-block; }
.rme-tree-dot.device { background: #06b6d4; }
.rme-tree-dot.virtual { background: #8b5cf6; }

.rme-hint-box {
  padding: 10px 12px; background: rgba(15,23,42,0.02); border-top: 1px solid rgba(15,23,42,0.06);
  font-size: 11px; color: #64748b; line-height: 1.9; flex-shrink: 0;
}

.rme-map-wrap { flex: 1; position: relative; overflow: hidden; }

/* 返回室外 按钮 (室内地图左上) */
.rme-back-outdoor {
  position: absolute; top: 12px; left: 12px; z-index: 6;
  display: flex; align-items: center; gap: 4px; height: 32px; padding: 0 14px;
  border: 1px solid rgba(15,23,42,0.12); border-radius: 8px; cursor: pointer;
  background: rgba(255,255,255,0.95); color: #0f172a; font-size: 13px; font-weight: 600;
  box-shadow: 0 2px 8px rgba(8,15,40,0.12);
}
.rme-back-outdoor:hover { background: #fff; border-color: #06b6d4; color: #0e7490; }

/* 室外双击进入 提示 */
.rme-map-tip {
  position: absolute; top: 12px; left: 12px; z-index: 6;
  padding: 5px 12px; border-radius: 8px; background: rgba(15,23,42,0.62); color: #e2e8f0;
  font-size: 12px; pointer-events: none;
}

/* 流水方向动画 */
.rme-flow { stroke-dasharray: 9 13; animation: rme-flow-dash 0.85s linear infinite; }
@keyframes rme-flow-dash { to { stroke-dashoffset: -22; } }

/* indoor cross-surface annotation labels */
.rme-anno { position: absolute; display: flex; flex-direction: column; gap: 2px; white-space: nowrap; pointer-events: none; }
.rme-anno-in, .rme-anno-out {
  font-size: 11px; font-weight: 600; padding: 1px 7px; border-radius: 8px; box-shadow: 0 1px 4px rgba(0,0,0,0.3);
}
.rme-anno-in  { background: rgba(6,182,212,0.92); color: #fff; }
.rme-anno-out { background: rgba(245,158,11,0.95); color: #1f2937; }
</style>

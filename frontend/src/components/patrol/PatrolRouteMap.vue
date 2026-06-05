<!--
  PatrolRouteMap.vue -- 只读「面 Surface」地图查看器 (可平移缩放, 精简底图).
  自加载 /api/areas + 巡更点; props 驱动图层:
    routes            规划路线(巡更点 + 平滑曲线 + 跨面切换标注 + 室外→区域中心连接)
    records           实走打卡 -> 计划淡显 + 实走轨迹; 已巡检(绿✓)/异常(琥珀!)/未巡检(待巡 空心 或 漏检 灰✕)
    taskStatus        未巡检语义: 'in_progress' => 待巡(空心); 其它 => 漏检(灰✕)
    staffPosition     { surface, coord:[a,b], name } 巡检员当前位置(脉冲)
    focusCheckpointId 单点居中 + 脉冲
  emits: exception-click(checkpoint_id)
-->
<template>
  <div class="prm" :style="{ height }">
    <div v-if="surfaces.length > 1" class="prm-switch">
      <button v-for="s in surfaces" :key="s.key" class="prm-chip" :class="{ on: currentSurface === s.key }" @click="currentSurface = s.key">{{ s.label }}</button>
    </div>

    <div class="prm-stage">
      <div v-if="!hasContent" class="prm-empty">暂无可展示的地图内容</div>

      <LocationMapBase
        v-else-if="!indoorActive"
        ref="mapRef"
        :project-id="projectId"
        :read-only="false"
        :area-fill-scale="0.22"
        :suppress-alarm="true"
        :area-stroke="false"
        :area-label-min-zoom="99"
        :external-indoor-mount="true"
        @map:ready="onMapReady"
        style="position:absolute;inset:0"
      />

      <PatrolFloorPlan
        v-else
        ref="pfpRef"
        :floor="selectedFloorObj"
        :markers="[]"
        :markers-draggable="false"
        style="position:absolute;inset:0;z-index:1"
      >
        <template v-if="selectedFloorObj" #overlay="{ scale, zoom }">
          <svg :width="selectedFloorObj.image_width" :height="selectedFloorObj.image_height" style="position:absolute;inset:0;overflow:visible;pointer-events:none">
            <!-- 规划曲线 -->
            <path v-for="(d, i) in indoorPlannedPaths(scale)" :key="'p'+i" :d="d" fill="none" stroke="#06b6d4" :stroke-width="2.5" :stroke-opacity="records ? 0.32 : 0.9" stroke-linecap="round" stroke-linejoin="round" :stroke-dasharray="records ? '7,5' : ''" />
            <!-- 实走轨迹 -->
            <path v-if="records && indoorTrajPath(scale)" :d="indoorTrajPath(scale)" fill="none" stroke="#10b981" stroke-width="3" stroke-opacity="0.95" stroke-linecap="round" stroke-linejoin="round" />
            <!-- 巡更点状态标记 -->
            <g v-for="m in surfaceMarkers" :key="m.id" :style="{ pointerEvents: m.spec.clickable ? 'auto' : 'none', cursor: m.spec.clickable ? 'pointer' : 'default' }" @click="m.spec.clickable && emit('exception-click', m.id)">
              <circle v-if="focusCheckpointId != null && String(m.id) === String(focusCheckpointId)" :cx="m.x*scale" :cy="m.y*scale" :r="16/zoom" fill="none" :stroke="m.spec.color" :stroke-width="2/zoom" class="prm-pulse" />
              <circle :cx="m.x*scale" :cy="m.y*scale" :r="9/zoom" :fill="m.spec.fill" :stroke="m.spec.color" :stroke-width="2/zoom" :stroke-dasharray="m.spec.dashed ? (3/zoom)+' '+(2.4/zoom) : ''" />
              <text :x="m.x*scale" :y="m.y*scale" :font-size="9/zoom" text-anchor="middle" dominant-baseline="central" :fill="m.spec.textColor" font-weight="700">{{ m.spec.symbol }}</text>
            </g>
            <!-- 巡检员当前位置 -->
            <g v-if="staffOnSurface" :transform="`translate(${staffOnSurface.coord[0]*scale},${staffOnSurface.coord[1]*scale})`">
              <circle :r="20/zoom" fill="none" stroke="#2563eb" :stroke-width="2/zoom" class="prm-pulse" />
              <circle :r="11/zoom" fill="#2563eb" stroke="#fff" :stroke-width="2.5/zoom" />
              <text :font-size="11/zoom" text-anchor="middle" dominant-baseline="central" fill="#fff" font-weight="700">巡</text>
            </g>
          </svg>
          <div style="position:absolute;inset:0;overflow:visible;pointer-events:none">
            <div v-for="(t, ti) in surfaceTransitions" :key="'t'+ti" class="prm-anno" :style="annoStyle(t.cp, scale, zoom)">
              <span v-if="t.enter" class="prm-anno-in">↰ 来自 {{ t.enter }}</span>
              <span v-if="t.exit" class="prm-anno-out">前往 {{ t.exit }} ↳</span>
            </div>
          </div>
        </template>
      </PatrolFloorPlan>

      <div v-if="hasContent" class="prm-legend">
        <template v-if="records">
          <span><i class="lg plan"></i>计划</span><span><i class="lg traj"></i>实走</span><span><i class="lg ok"></i>已巡检</span><span><i class="lg exc"></i>异常</span><span><i class="lg miss"></i>{{ taskStatus === 'in_progress' ? '待巡' : '漏检' }}</span>
        </template>
        <template v-else><span><i class="lg dev"></i>设备点</span><span><i class="lg vir"></i>虚拟点</span></template>
        <span v-if="staffPosition"><i class="lg staff"></i>巡检员</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted, nextTick } from 'vue'
import { useProjectStore } from '../../stores/project'
import LocationMapBase from '../../views/location-map/components/LocationMapBase.vue'
import PatrolFloorPlan from './PatrolFloorPlan.vue'
import { api } from '../../api'
import { patrolApi } from '../../api/patrol'
import { sampleSpline, splinePathD } from '../../services/patrol/curve'
import '../../styles/patrol-map.css'

const props = defineProps({
  routes: { type: Array, default: () => [] },
  records: { type: Array, default: null },
  taskStatus: { type: String, default: null },
  staffPosition: { type: Object, default: null },
  focusCheckpointId: { type: [String, Number], default: null },
  height: { type: String, default: '360px' },
})
const emit = defineEmits(['exception-click'])

const projectStore = useProjectStore()
const projectId = computed(() => projectStore.currentProjectId || 1)

const areasData = ref([])
const cpMap = ref({})
const mapRef = ref(null)
const pfpRef = ref(null)
let mapInst = null

const surfaceOf = (cp) => cp.point_type === 'indoor' ? ('floor:' + cp.floor_id) : 'outdoor'
const cpCoordOut = (cp) => (cp && cp.longitude != null && cp.latitude != null) ? [cp.longitude, cp.latitude] : null
const cpCoordIn = (cp) => (cp && cp.indoor_pos_x != null && cp.indoor_pos_y != null) ? [cp.indoor_pos_x, cp.indoor_pos_y] : null
function surfaceLabelFor(cp) { return cp.point_type !== 'indoor' ? '室外' : (cp.region ? cp.region + ' · ' : '') + (cp.floor_name || ('楼层' + cp.floor_id)) }
function areaCenterFor(cp) {
  if (cp.point_type !== 'indoor') return null
  const a = areasData.value.find(x => x.name === cp.region)
  const c = a && (a.center || (a.center_lng != null ? [a.center_lng, a.center_lat] : null))
  return (Array.isArray(c) && c.length === 2 && c[0] != null) ? c : null
}
function orderedCps(r) { return (r.points || []).slice().sort((a, b) => (a.order || 0) - (b.order || 0)).map(p => cpMap.value[p.checkpoint_id]).filter(Boolean) }

const contentIds = computed(() => {
  const s = new globalThis.Set()
  for (const r of props.routes) for (const p of (r.points || [])) s.add(p.checkpoint_id)
  if (props.records) for (const rec of props.records) s.add(rec.checkpoint_id)
  if (props.focusCheckpointId != null) s.add(props.focusCheckpointId)
  return s
})
const contentCps = computed(() => [...contentIds.value].map(id => cpMap.value[id]).filter(Boolean))
const hasContent = computed(() => contentCps.value.length > 0 || !!props.staffPosition)

const surfaces = computed(() => {
  const out = []; const seen = new globalThis.Set(); let hasOutdoor = false
  for (const cp of contentCps.value) {
    if (cp.point_type !== 'indoor') { hasOutdoor = true; continue }
    const key = 'floor:' + cp.floor_id
    if (!seen.has(key)) { seen.add(key); out.push({ key, label: surfaceLabelFor(cp), floorId: cp.floor_id }) }
  }
  if (props.staffPosition && props.staffPosition.surface && props.staffPosition.surface !== 'outdoor' && !seen.has(props.staffPosition.surface)) {
    const fid = props.staffPosition.surface.slice(6)
    out.push({ key: props.staffPosition.surface, label: '楼层' + fid, floorId: fid })
  }
  const list = []
  if (hasOutdoor || props.staffPosition?.surface === 'outdoor') list.push({ key: 'outdoor', label: '室外' })
  list.push(...out)
  return list
})
const currentSurface = ref('outdoor')
function pickDefaultSurface() {
  if (props.focusCheckpointId != null) { const fcp = cpMap.value[props.focusCheckpointId]; if (fcp) { currentSurface.value = surfaceOf(fcp); return } }
  if (props.staffPosition?.surface) { currentSurface.value = props.staffPosition.surface; return }
  currentSurface.value = surfaces.value[0]?.key || 'outdoor'
}
const indoorActive = computed(() => currentSurface.value.startsWith('floor:'))
const selectedFloorObj = computed(() => {
  if (!indoorActive.value) return null
  const fid = currentSurface.value.slice(6)
  for (const a of areasData.value) { const f = (a.floors || []).find(x => String(x.id) === String(fid)); if (f) return f }
  return null
})

// ---- planned segments ----
function routeSegments(route) {
  const pts = orderedCps(route); const segs = []; const pp = route.polyline_path
  const wpFor = (aId, bId) => { if (pp && !Array.isArray(pp) && pp.version === 2) { const s = (pp.segments || []).find(x => x.from === aId && x.to === bId); return s && !s.cross ? (s.waypoints || []) : null } return null }
  for (let i = 0; i < pts.length - 1; i++) { const a = pts[i], b = pts[i + 1]; if (surfaceOf(a) !== surfaceOf(b)) continue; segs.push({ from: a, to: b, surface: surfaceOf(a), waypoints: wpFor(a.id, b.id) || [] }) }
  return segs
}
function segCtrlPts(seg, outdoor) {
  const A = outdoor ? cpCoordOut(seg.from) : cpCoordIn(seg.from)
  const B = outdoor ? cpCoordOut(seg.to) : cpCoordIn(seg.to)
  return (A && B) ? [A, ...(seg.waypoints || []), B] : null
}
function indoorPlannedPaths(scale) {
  const out = []
  for (const r of props.routes) for (const seg of routeSegments(r)) { if (seg.surface !== currentSurface.value) continue; const P = segCtrlPts(seg, false); if (P) out.push(splinePathD(P, scale)) }
  return out
}
function indoorTrajPath(scale) { const pts = visitedCoordsOnSurface(false); return pts.length >= 2 ? splinePathD(pts, scale) : '' }

// ---- cross-surface transitions ----
const surfaceTransitions = computed(() => {
  const cur = currentSurface.value; const res = []
  for (const r of props.routes) {
    const cps = orderedCps(r)
    for (let i = 0; i < cps.length; i++) {
      const cp = cps[i]; if (surfaceOf(cp) !== cur) continue
      let enter = null, exit = null
      if (i > 0 && surfaceOf(cps[i - 1]) !== cur) enter = surfaceLabelFor(cps[i - 1])
      if (i < cps.length - 1 && surfaceOf(cps[i + 1]) !== cur) exit = surfaceLabelFor(cps[i + 1])
      if (enter || exit) res.push({ cp, enter, exit })
    }
  }
  return res
})
function annoStyle(cp, scale, zoom) {
  return { left: (cp.indoor_pos_x * scale) + 'px', top: (cp.indoor_pos_y * scale - 90 / zoom) + 'px', transform: `translate(-50%,-100%) scale(${1 / zoom})`, transformOrigin: 'center bottom' }
}

// ---- records ----
const checkedIds = computed(() => new globalThis.Set((props.records || []).map(r => r.checkpoint_id)))
const recStatusMap = computed(() => { const m = {}; (props.records || []).forEach(r => { if (r.status === 'exception') m[r.checkpoint_id] = 'exception'; else if (m[r.checkpoint_id] == null) m[r.checkpoint_id] = 'normal' }); return m })
const visitOrder = computed(() => { const m = {}; (props.records || []).forEach((r, i) => { if (m[r.checkpoint_id] == null) m[r.checkpoint_id] = i + 1 }); return m })
function visitedCoordsOnSurface(outdoor) {
  const seen = new globalThis.Set(); const arr = []
  for (const rec of (props.records || [])) {
    if (seen.has(rec.checkpoint_id)) continue; seen.add(rec.checkpoint_id)
    const cp = cpMap.value[rec.checkpoint_id]; if (!cp || surfaceOf(cp) !== currentSurface.value) continue
    const c = outdoor ? cpCoordOut(cp) : cpCoordIn(cp); if (c) arr.push(c)
  }
  return arr
}
const plannedOrder = computed(() => { const m = {}; let n = 0; for (const r of props.routes) for (const cp of orderedCps(r)) { if (m[cp.id] == null) m[cp.id] = ++n } return m })

// ---- unified marker spec ----
function markerSpec(cp) {
  const base = cp.source_type === 'device' ? '#06b6d4' : '#8b5cf6'
  const ord = plannedOrder.value[cp.id]
  const sym = ord != null ? String(ord) : (cp.source_type === 'device' ? 'B' : 'V')   // 顺序号(对应打卡明细行号)
  if (!props.records) return { color: base, fill: base, textColor: '#fff', symbol: sym, dashed: false, clickable: false }
  if (checkedIds.value.has(cp.id)) {
    if (recStatusMap.value[cp.id] === 'exception') return { color: '#f59e0b', fill: '#f59e0b', textColor: '#fff', symbol: sym, dashed: false, clickable: true }
    return { color: '#10b981', fill: '#10b981', textColor: '#fff', symbol: sym, dashed: false, clickable: false }
  }
  if (props.taskStatus === 'in_progress') return { color: '#94a3b8', fill: '#fff', textColor: '#64748b', symbol: sym, dashed: true, clickable: false }   // 待巡(空心)
  return { color: '#94a3b8', fill: '#94a3b8', textColor: '#fff', symbol: sym, dashed: false, clickable: false }   // 漏检
}

// indoor markers for current floor
const surfaceMarkers = computed(() => {
  if (!indoorActive.value) return []
  const fid = currentSurface.value.slice(6); const res = []
  for (const cp of contentCps.value) {
    if (cp.point_type !== 'indoor' || String(cp.floor_id) !== String(fid)) continue
    const c = cpCoordIn(cp); if (!c) continue
    res.push({ id: cp.id, x: c[0], y: c[1], spec: markerSpec(cp) })
  }
  return res
})
const staffOnSurface = computed(() => (props.staffPosition && props.staffPosition.surface === currentSurface.value && Array.isArray(props.staffPosition.coord)) ? props.staffPosition : null)

// ---- outdoor rendering ----
const _outObjs = []
function _clearOut() { for (const o of _outObjs) { try { mapInst && mapInst.remove(o) } catch (_) {} } _outObjs.length = 0 }
function _mkPin(pos, spec, { pulse, dim, label, onClick }) {
  const el = document.createElement('div')
  el.className = 'pmk' + (pulse ? ' pmk-pulse' : '')
  const hollow = spec.fill === '#fff'
  el.style.cssText = '--pmk-color:' + spec.color + (dim ? ';opacity:.6' : '') + (onClick ? ';cursor:pointer' : '')
  el.innerHTML = `<div class="pmk-glow"></div><div class="pmk-line"></div>`
    + `<div class="pmk-cap" style="background:${spec.fill};color:${spec.textColor}${hollow ? ';border-style:dashed' : ''}">${spec.symbol || ''}</div>`
    + `<div class="pmk-name">${(label || '').replace(/[&<>"]/g, '')}</div>`
  if (onClick) { const cap = el.querySelector('.pmk-cap'); cap.style.pointerEvents = 'auto'; cap.addEventListener('click', (e) => { e.stopPropagation(); onClick() }) }
  return new window.AMap.Marker({ position: pos, content: el, offset: new window.AMap.Pixel(0, 0), zIndex: pulse ? 120 : 100 })
}
function _outLabel(pos, html, offsetY, z) {
  const el = document.createElement('div'); el.style.cssText = 'display:flex;flex-direction:column;gap:2px;transform:translate(-50%,-100%);white-space:nowrap;font-size:10px;font-weight:600'; el.innerHTML = html
  return new window.AMap.Marker({ position: pos, content: el, offset: new window.AMap.Pixel(0, offsetY), zIndex: z })
}
function renderOutdoor() {
  if (!mapInst || indoorActive.value) return
  _clearOut()
  for (const r of props.routes) for (const seg of routeSegments(r)) {
    if (seg.surface !== 'outdoor') continue
    const P = segCtrlPts(seg, true); if (!P) continue
    const pl = new window.AMap.Polyline({ path: sampleSpline(P, 16), strokeColor: '#06b6d4', strokeWeight: props.records ? 2.5 : 4, strokeOpacity: props.records ? 0.4 : 0.9, strokeStyle: props.records ? 'dashed' : 'solid', lineJoin: 'round', zIndex: 48 })
    mapInst.add(pl); _outObjs.push(pl)
  }
  for (const r of props.routes) {
    const cps = orderedCps(r)
    for (let i = 0; i < cps.length - 1; i++) {
      const a = cps[i], b = cps[i + 1]; if (surfaceOf(a) === surfaceOf(b)) continue
      const aOut = a.point_type !== 'indoor', bOut = b.point_type !== 'indoor'; if (aOut === bOut) continue
      const outCp = aOut ? a : b, inCp = aOut ? b : a
      const center = areaCenterFor(inCp), oc = cpCoordOut(outCp); if (!center || !oc) continue
      const pl = new window.AMap.Polyline({ path: aOut ? [oc, center] : [center, oc], strokeColor: '#8b5cf6', strokeWeight: 3, strokeOpacity: 0.85, strokeStyle: 'dashed', strokeDasharray: [8, 6], showDir: true, zIndex: 47 })
      mapInst.add(pl); _outObjs.push(pl)
      const el = document.createElement('div'); el.style.cssText = 'transform:translate(-50%,-50%);background:rgba(139,92,246,.92);color:#fff;font-size:10px;font-weight:600;padding:2px 7px;border-radius:8px;white-space:nowrap'
      el.textContent = (aOut ? '进入 ' : '来自 ') + (inCp.region || '室内')
      const mk = new window.AMap.Marker({ position: center, content: el, offset: new window.AMap.Pixel(0, 0), zIndex: 121 }); mapInst.add(mk); _outObjs.push(mk)
    }
  }
  if (props.records) {
    const tp = visitedCoordsOnSurface(true)
    if (tp.length >= 2) { const pl = new window.AMap.Polyline({ path: sampleSpline(tp, 16), strokeColor: '#10b981', strokeWeight: 3.5, strokeOpacity: 0.95, showDir: true, lineJoin: 'round', zIndex: 52 }); mapInst.add(pl); _outObjs.push(pl) }
  }
  for (const cp of contentCps.value) {
    if (cp.point_type === 'indoor') continue
    const c = cpCoordOut(cp); if (!c) continue
    const spec = markerSpec(cp)
    const pulse = props.focusCheckpointId != null && String(cp.id) === String(props.focusCheckpointId)
    const onClick = spec.clickable ? () => emit('exception-click', cp.id) : null
    const mk = _mkPin(c, spec, { pulse, dim: false, label: cp.name, onClick }); mapInst.add(mk); _outObjs.push(mk)
    if (pulse) mapInst.setCenter(c)
  }
  for (const t of surfaceTransitions.value) {
    if (t.cp.point_type === 'indoor') continue
    const oc = cpCoordOut(t.cp); if (!oc) continue
    let html = ''
    if (t.enter) html += `<span style="background:rgba(6,182,212,.92);color:#fff;padding:1px 6px;border-radius:7px">↰ 来自 ${t.enter}</span>`
    if (t.exit) html += `<span style="background:rgba(245,158,11,.95);color:#1f2937;padding:1px 6px;border-radius:7px">前往 ${t.exit} ↳</span>`
    const mk = _outLabel(oc, html, -50, 130); mapInst.add(mk); _outObjs.push(mk)
  }
  // staff
  if (staffOnSurface.value) {
    const el = document.createElement('div'); el.className = 'pmk pmk-pulse'; el.style.cssText = '--pmk-color:#2563eb'
    el.innerHTML = `<div class="pmk-glow"></div><div class="pmk-line"></div><div class="pmk-cap" style="background:#2563eb;color:#fff">巡</div><div class="pmk-name">${(staffOnSurface.value.name || '巡检员').replace(/[&<>"]/g, '')}</div>`
    const mk = new window.AMap.Marker({ position: staffOnSurface.value.coord, content: el, offset: new window.AMap.Pixel(0, 0), zIndex: 140 }); mapInst.add(mk); _outObjs.push(mk)
    mapInst.setCenter(staffOnSurface.value.coord)
  }
}
async function onMapReady(inst) { mapInst = inst; await nextTick(); renderOutdoor() }

async function load() {
  try {
    const [areas, cps] = await Promise.all([api.get('/api/areas?project_id=' + projectId.value), patrolApi.checkpoints.list()])
    areasData.value = Array.isArray(areas) ? areas : []
    const m = {}; (cps || []).forEach(c => { m[c.id] = c }); cpMap.value = m
    pickDefaultSurface()
  } catch (e) { console.error('[PatrolRouteMap] load', e) }
}
watch(() => [props.routes, props.records, props.focusCheckpointId, props.staffPosition], () => pickDefaultSurface(), { deep: true })
watch(currentSurface, () => { if (!indoorActive.value) nextTick(renderOutdoor) })
watch(() => cpMap.value, () => { if (!indoorActive.value) nextTick(renderOutdoor) })
onMounted(load)
onUnmounted(_clearOut)
</script>

<style scoped>
.prm { width: 100%; display: flex; flex-direction: column; border: 1px solid var(--border-light, #e2e8f0); border-radius: 8px; overflow: hidden; background: #f5f4ee; }
.prm-switch { display: flex; gap: 6px; padding: 8px 10px; background: rgba(255,255,255,0.96); border-bottom: 1px solid var(--border-light, #e2e8f0); flex-wrap: wrap; flex-shrink: 0; }
.prm-chip { height: 26px; padding: 0 12px; border: 1px solid #cbd5e1; border-radius: 13px; background: #fff; color: #475569; font-size: 12px; cursor: pointer; font-family: var(--font-cn); }
.prm-chip:hover { border-color: #06b6d4; }
.prm-chip.on { background: #06b6d4; color: #fff; border-color: #06b6d4; }
.prm-stage { position: relative; flex: 1; min-height: 0; overflow: hidden; }
.prm-empty { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; color: #94a3b8; font-size: 13px; }
.prm-legend { position: absolute; right: 10px; bottom: 10px; z-index: 5; display: flex; gap: 12px; background: rgba(255,255,255,0.92); border: 1px solid #e2e8f0; border-radius: 8px; padding: 5px 10px; font-size: 11px; color: #475569; }
.prm-legend span { display: inline-flex; align-items: center; gap: 4px; }
.lg { width: 14px; height: 3px; border-radius: 2px; display: inline-block; }
.lg.plan { background: #06b6d4; opacity: .5; } .lg.traj { background: #10b981; }
.lg.ok, .lg.exc, .lg.miss, .lg.dev, .lg.vir, .lg.staff { width: 9px; height: 9px; border-radius: 50%; }
.lg.ok { background: #10b981; } .lg.exc { background: #f59e0b; } .lg.miss { background: #94a3b8; }
.lg.dev { background: #06b6d4; } .lg.vir { background: #8b5cf6; } .lg.staff { background: #2563eb; }
.prm-anno { position: absolute; display: flex; flex-direction: column; gap: 2px; white-space: nowrap; pointer-events: none; }
.prm-anno-in, .prm-anno-out { font-size: 11px; font-weight: 600; padding: 1px 7px; border-radius: 8px; box-shadow: 0 1px 4px rgba(0,0,0,0.3); }
.prm-anno-in { background: rgba(6,182,212,0.92); color: #fff; }
.prm-anno-out { background: rgba(245,158,11,0.95); color: #1f2937; }
.prm-pulse { animation: prm-pulse 1.4s ease-out infinite; transform-origin: center; transform-box: fill-box; }
@keyframes prm-pulse { 0% { opacity: .9; } 70% { opacity: 0; } 100% { opacity: 0; } }
</style>

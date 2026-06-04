<!--
  PatrolFloorPlan.vue  —  巡更模块的室内平面图视图 (FLAT-ONLY, no 3D).
  Replicates the flat-mode visual from IndoorViewEmbedded.vue:
  dark stage => floor-board (pan/zoom) => img.pfp-img => markers-layer.

  Props:
    floor        Object  { id, scale, image_width, image_height }
    markers      Array   [{ id, x, y, kind, label, order, selected, disabled }]
    pickMode     Boolean  crosshair cursor + hint; board click -> emit floor-click
    highlightId  String|Number  id of marker to pulse-highlight (list click)

  Emits:
    floor-click({ x, y })         world coords of board click
    marker-click(id)
    marker-pointerdown(id)
    marker-drag({ id, x, y })     live during drag
    marker-dragend({ id, x, y })
    ready()                       after image load
-->
<template>
  <div class="pfp-stage" ref="stageEl"
       :class="{ 'pfp-pick': pickMode }"
       @mousedown="onMouseDown"
       @click="onStageClick">

    <!-- pick-mode hint banner -->
    <div v-if="pickMode" class="pfp-pick-hint">点击平面图放置巡更点；蓝点关联已有设备</div>

    <!-- no floor fallback -->
    <div v-if="!floor" class="pfp-state">请从左侧选择楼层</div>

    <!-- floor board -->
    <div v-else class="pfp-board"
         ref="boardEl"
         :class="{ interacting: isInteracting }"
         :style="{ transform: boardTransform }">

      <img
           :src="`/api/floors/${floor.id}/image`"
           class="pfp-img"
           :style="cropPath ? { ...(imgStyle || {}), clipPath: cropPath, WebkitClipPath: cropPath } : imgStyle"
           draggable="false"
           @load="onImgLoad"
           @error="onImgError"
           ref="imgEl" />

      <!-- default overlay slot for route SVG etc. -->
      <slot name="overlay" :scale="floorScale" :zoom="zoom" />

      <!-- markers layer — scaled with board, counter-scaled per marker -->
      <div class="pfp-markers" ref="markersLayerEl"
           :style="{ '--inv-zoom': markerInvScale }">
        <div
          v-for="m in markers"
          :key="m.id"
          class="pfp-mk"
          :class="[
            m.kind === 'assoc' ? 'pfp-mk-assoc' : 'pfp-mk-pin',
            m.kind,
            { selected: m.selected, disabled: m.disabled, highlighted: String(m.id) === String(props.highlightId) },
          ]"
          :style="markerStyle(m)"
          @pointerdown.stop="onMarkerPointerDown(m, $event)"
          @click.stop="onMarkerClick(m)">

          <!-- assoc device: dot style -->
          <template v-if="m.kind === 'assoc'">
            <div class="pfp-mk-dot-inner">
              <span class="pfp-mk-dot-lbl">B</span>
            </div>
            <div class="pfp-mk-dot-name">{{ m.label }}</div>
          </template>

          <!-- pin style: device / virtual / in-route / temp -->
          <template v-else>
            <div class="pfp-mk-inner">
              <div class="pfp-pin-glow"></div>
              <div class="pfp-pin-line"></div>
              <div class="pfp-pin-cap">
                <span v-if="m.kind === 'in-route' && m.order != null" class="pfp-pin-order">{{ m.order }}</span>
                <span v-else class="pfp-pin-ico">
                  {{ m.kind === 'device' ? 'B' : m.kind === 'virtual' ? 'V' : '+' }}
                </span>
              </div>
              <div class="pfp-pin-name">{{ m.label }}</div>
            </div>
          </template>
        </div>
      </div>
    </div>

    <!-- zoom control (bottom-right) -->
    <div class="pfp-ctrl-bar" @mousedown.stop @click.stop>
      <button class="pfp-ctrl-btn" @click="adjustZoom(-0.2)" title="缩小">−</button>
      <div class="pfp-ctrl-zoom">{{ Math.round(zoom * 100) }}%</div>
      <button class="pfp-ctrl-btn" @click="adjustZoom(0.2)" title="放大">+</button>
      <button class="pfp-ctrl-btn pfp-ctrl-reset" @click="resetView" title="复位">复位</button>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted, nextTick } from 'vue'
import '../../styles/patrol-map.css'

// ───────── props / emits ─────────
const props = defineProps({
  floor:            { type: Object,  default: null },
  markers:          { type: Array,   default: () => [] },
  pickMode:         { type: Boolean, default: false },
  markersDraggable: { type: Boolean, default: true },
  highlightId:      { type: [String, Number], default: null },
})
const emit = defineEmits([
  'floor-click',
  'marker-click',
  'marker-pointerdown',
  'marker-drag',
  'marker-dragend',
  'ready',
])

// ───────── refs ─────────
const stageEl        = ref(null)
const boardEl        = ref(null)
const imgEl          = ref(null)
const markersLayerEl = ref(null)

// ───────── pan / zoom state ─────────
const zoom          = ref(1)
const panX          = ref(0)
const panY          = ref(0)
const isInteracting = ref(false)

const boardTransform = computed(() =>
  `translate(${panX.value}px, ${panY.value}px) scale(${zoom.value})`
)
const markerInvScale = computed(() => 1 / (zoom.value || 1))

// ───────── floor image size ─────────
const floorScale = computed(() => Number(props.floor?.scale) || 1)
const imgW       = computed(() => Number(props.floor?.image_width)  || 0)
const imgH       = computed(() => Number(props.floor?.image_height) || 0)

const imgStyle = computed(() => {
  if (imgW.value && imgH.value) {
    return { width: imgW.value + 'px', height: imgH.value + 'px' }
  }
  return {}
})

// ───────── crop path (clips CAD sheet to building outline) ─────────
const cropPath = computed(() => {
  const f = props.floor
  if (!f?.crop_polygon || !Array.isArray(f.crop_polygon) || f.crop_polygon.length < 3) return null
  if (!f.image_width || !f.image_height) return null
  const pts = f.crop_polygon.map(p => {
    const x = Array.isArray(p) ? p[0] : (p?.x ?? 0)
    const y = Array.isArray(p) ? p[1] : (p?.y ?? 0)
    return `${(x / f.image_width * 100).toFixed(3)}% ${(y / f.image_height * 100).toFixed(3)}%`
  })
  return `polygon(${pts.join(', ')})`
})

// ───────── marker positioning ─────────
// markers use world coords (meters); image pixel = world * scale
function markerStyle(m) {
  const px = m.x * floorScale.value
  const py = m.y * floorScale.value
  return {
    left: px + 'px',
    top:  py + 'px',
  }
}

// ───────── wheel zoom (rAF throttled) ─────────
let _pendingDelta = 0
let _rafScheduled = false
let _zoomIdleTimer = null
function _flushZoom() {
  _rafScheduled = false
  if (_pendingDelta === 0) return
  zoom.value = Math.max(0.3, Math.min(10, zoom.value + _pendingDelta))
  _pendingDelta = 0
}
function onWheel(e) {
  e.preventDefault()
  isInteracting.value = true
  if (_zoomIdleTimer) clearTimeout(_zoomIdleTimer)
  _zoomIdleTimer = setTimeout(() => { isInteracting.value = false }, 180)
  _pendingDelta += e.deltaY > 0 ? -0.1 : 0.1
  if (!_rafScheduled) {
    _rafScheduled = true
    requestAnimationFrame(_flushZoom)
  }
}

// ───────── pan drag ─────────
let _drag = null
function onMouseDown(e) {
  if (e.button !== 0) return
  if (e.target && e.target.closest && (
    e.target.closest('.pfp-mk') ||
    e.target.closest('.pfp-ctrl-bar')
  )) return

  isInteracting.value = true
  _drag = { x: e.clientX, y: e.clientY, panX: panX.value, panY: panY.value, moved: false }
  document.addEventListener('mousemove', onDocMouseMove)
  document.addEventListener('mouseup',   onDocMouseUp)
}

function onDocMouseMove(e) {
  if (!_drag) return
  const dx = e.clientX - _drag.x
  const dy = e.clientY - _drag.y
  if (Math.abs(dx) + Math.abs(dy) > 2) _drag.moved = true
  panX.value = _drag.panX + dx
  panY.value = _drag.panY + dy
}

function onDocMouseUp() {
  _drag = null
  isInteracting.value = false
  document.removeEventListener('mousemove', onDocMouseMove)
  document.removeEventListener('mouseup',   onDocMouseUp)
}

// ───────── point-in-polygon helper (ray-casting) ─────────
function _pointInPoly(px, py, poly) {
  let inside = false
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const xi = Array.isArray(poly[i]) ? poly[i][0] : (poly[i]?.x ?? 0)
    const yi = Array.isArray(poly[i]) ? poly[i][1] : (poly[i]?.y ?? 0)
    const xj = Array.isArray(poly[j]) ? poly[j][0] : (poly[j]?.x ?? 0)
    const yj = Array.isArray(poly[j]) ? poly[j][1] : (poly[j]?.y ?? 0)
    if (((yi > py) !== (yj > py)) && (px < (xj - xi) * (py - yi) / (yj - yi) + xi)) inside = !inside
  }
  return inside
}

// ───────── stage click -> floor-click (pick mode) ─────────
function onStageClick(e) {
  if (!props.pickMode) return
  if (e.target && e.target.closest && e.target.closest('.pfp-mk')) return
  if (_drag && _drag.moved) return  // was a pan drag

  const imgRect = imgEl.value && imgEl.value.getBoundingClientRect()
  if (!imgRect) return

  // Natural image dimensions (from img element or from floor prop)
  const natW = (imgEl.value && imgEl.value.naturalWidth)  || imgW.value || 1
  const natH = (imgEl.value && imgEl.value.naturalHeight) || imgH.value || 1

  // Image-pixel coordinates using rendered rect (handles pan/zoom automatically via getBCR)
  const imgPx = (e.clientX - imgRect.left) * (natW / (imgRect.width  || 1))
  const imgPy = (e.clientY - imgRect.top)  * (natH / (imgRect.height || 1))

  // World coords = imgPx / scale
  const worldX = imgPx / floorScale.value
  const worldY = imgPy / floorScale.value

  // In-bounds check against crop_polygon (pixel coords)
  const poly = props.floor?.crop_polygon
  let inBounds = true
  if (Array.isArray(poly) && poly.length >= 3) {
    inBounds = _pointInPoly(imgPx, imgPy, poly)
  }

  emit('floor-click', { x: worldX, y: worldY, inBounds })
}

// ───────── marker events + drag ─────────
function onMarkerClick(m) {
  emit('marker-click', m.id)
}

function onMarkerPointerDown(m, e) {
  emit('marker-pointerdown', m.id)

  // Only drag non-assoc markers; skip entirely when markersDraggable=false or per-marker draggable===false
  if (m.kind === 'assoc') return
  if (!props.markersDraggable) return
  if (m.draggable === false) return

  let dragging = false
  const startX = e.clientX
  const startY = e.clientY

  function onMove(me) {
    if (!dragging && Math.abs(me.clientX - startX) + Math.abs(me.clientY - startY) > 3) {
      dragging = true
    }
    if (!dragging) return

    const imgRect = imgEl.value && imgEl.value.getBoundingClientRect()
    if (!imgRect) return
    const natW = (imgEl.value && imgEl.value.naturalWidth)  || imgW.value || 1
    const natH = (imgEl.value && imgEl.value.naturalHeight) || imgH.value || 1
    const imgPx = (me.clientX - imgRect.left) * (natW / (imgRect.width  || 1))
    const imgPy = (me.clientY - imgRect.top)  * (natH / (imgRect.height || 1))
    emit('marker-drag', { id: m.id, x: imgPx / floorScale.value, y: imgPy / floorScale.value })
  }

  function onUp(me) {
    document.removeEventListener('mousemove', onMove)
    document.removeEventListener('mouseup',   onUp)
    if (!dragging) return

    const imgRect = imgEl.value && imgEl.value.getBoundingClientRect()
    if (!imgRect) return
    const natW = (imgEl.value && imgEl.value.naturalWidth)  || imgW.value || 1
    const natH = (imgEl.value && imgEl.value.naturalHeight) || imgH.value || 1
    const imgPx = (me.clientX - imgRect.left) * (natW / (imgRect.width  || 1))
    const imgPy = (me.clientY - imgRect.top)  * (natH / (imgRect.height || 1))
    emit('marker-dragend', { id: m.id, x: imgPx / floorScale.value, y: imgPy / floorScale.value })
  }

  document.addEventListener('mousemove', onMove)
  document.addEventListener('mouseup',   onUp)
}

// ───────── zoom controls ─────────
function adjustZoom(delta) {
  zoom.value = Math.max(0.3, Math.min(10, zoom.value + delta))
}
function resetView() {
  zoom.value = 1
  panX.value = 0
  panY.value = 0
}

// ───────── img events ─────────
function onImgLoad() { emit('ready') }
function onImgError() {
  console.warn('[PatrolFloorPlan] floor image load error, floor.id=', props.floor && props.floor.id)
}

// ───────── floor change: reset view ─────────
watch(() => props.floor && props.floor.id, () => resetView())

// ───────── wheel binding ─────────
let _wheelTarget = null
function _bindWheel() {
  if (_wheelTarget) {
    _wheelTarget.removeEventListener('wheel', onWheel)
    _wheelTarget = null
  }
  if (stageEl.value) {
    stageEl.value.addEventListener('wheel', onWheel, { passive: false })
    _wheelTarget = stageEl.value
  }
}

// expose clientToWorld for parent SVG overlays
function clientToWorld(clientX, clientY) {
  const imgRect = imgEl.value && imgEl.value.getBoundingClientRect()
  if (!imgRect) return { x: 0, y: 0 }
  const natW = (imgEl.value && imgEl.value.naturalWidth)  || imgW.value || 1
  const natH = (imgEl.value && imgEl.value.naturalHeight) || imgH.value || 1
  const imgPx = (clientX - imgRect.left) * (natW / (imgRect.width  || 1))
  const imgPy = (clientY - imgRect.top)  * (natH / (imgRect.height || 1))
  return { x: imgPx / floorScale.value, y: imgPy / floorScale.value }
}

/**
 * worldToClient(xWorld, yWorld)
 * Converts world-meter coords to viewport client px (for positioning detail cards).
 * Returns { clientX, clientY } or null if image not yet rendered.
 * Uses imgEl.getBoundingClientRect() which already incorporates pan + zoom.
 */
function worldToClient(xWorld, yWorld) {
  const img = imgEl.value
  if (!img || !props.floor) return null
  const rect = img.getBoundingClientRect()
  const iw = props.floor.image_width  || 1
  const ih = props.floor.image_height || 1
  // world meters -> image px
  const imgPx = xWorld * floorScale.value
  const imgPy = yWorld * floorScale.value
  // image px -> screen client px (rect already accounts for pan+zoom)
  return {
    clientX: rect.left + imgPx * (rect.width  / iw),
    clientY: rect.top  + imgPy * (rect.height / ih),
  }
}

defineExpose({ clientToWorld, worldToClient })

onMounted(() => nextTick(_bindWheel))

onUnmounted(() => {
  if (_wheelTarget) _wheelTarget.removeEventListener('wheel', onWheel)
  document.removeEventListener('mousemove', onDocMouseMove)
  document.removeEventListener('mouseup',   onDocMouseUp)
  if (_zoomIdleTimer) clearTimeout(_zoomIdleTimer)
})
</script>

<style scoped>
/* ── Stage (dark background, mirrors indoor-center look) ── */
.pfp-stage {
  position: absolute;
  inset: 0;
  overflow: hidden;
  background: #f5f4ee;
  border: 1px solid rgba(15, 23, 42, 0.08);
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: grab;
  user-select: none;
  border-radius: 12px;
}
.pfp-stage:active { cursor: grabbing; }
.pfp-stage.pfp-pick { cursor: crosshair; }

/* ── Board (pan/zoom container) ── */
.pfp-board {
  position: relative;
  display: inline-block;
  transform-origin: center center;
  transition: transform 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  will-change: transform;
}
.pfp-board.interacting { transition: none; }

/* ── Floor image ── */
.pfp-img {
  display: block;
  max-width: none;
  max-height: none;
  object-fit: contain;
  user-select: none;
  pointer-events: none;
  /* no filter: show CAD drawing as-is (dark lines on light) */
}

/* ── Markers layer ── */
.pfp-markers {
  position: absolute;
  inset: 0;
  pointer-events: none;
}

/* ── Individual marker root: 0x0 anchor ── */
.pfp-mk {
  position: absolute;
  width: 0;
  height: 0;
  overflow: visible;
  pointer-events: auto;
  cursor: pointer;
  transform: scale(var(--inv-zoom, 1));
  transform-origin: center bottom;
}
.pfp-mk.disabled { opacity: 0.55; }

/* -- Highlight (list-click highlight) -- */
/* Cap: scale up slightly for feedback */
.pfp-mk.highlighted .pfp-pin-cap {
  transform: translateX(-50%) scale(1.18);
  box-shadow: 0 6px 20px rgba(8,15,40,0.2), 0 0 20px var(--pfp-color, #06b6d4);
}
/* Expanding ring anchored to pin bottom-center */
.pfp-mk.highlighted::after {
  content: '';
  position: absolute;
  left: 50%;
  bottom: 0;
  width: 30px;
  height: 30px;
  margin-left: -15px;
  border-radius: 50%;
  border: 2px solid var(--pfp-color, #06b6d4);
  animation: pfp-ring 1.1s ease-out infinite;
  pointer-events: none;
  z-index: 0;
}
@keyframes pfp-ring {
  0%   { transform: scale(0.5); opacity: 0.9; }
  100% { transform: scale(2.4); opacity: 0; }
}
/* assoc dot highlighted: amber pulse */
.pfp-mk.assoc.highlighted .pfp-mk-dot-inner {
  animation: pfp-pulse-amber 1.2s ease-out infinite;
}
@keyframes pfp-pulse-amber {
  0%   { box-shadow: 0 0 0 0    rgba(245,158,11,.7); }
  70%  { box-shadow: 0 0 0 12px rgba(245,158,11,0);  }
  100% { box-shadow: 0 0 0 0    rgba(245,158,11,0);  }
}

/* ── Pin inner wrapper ── */
.pfp-mk-inner {
  position: relative;
  width: 0;
  height: 0;
  overflow: visible;
}

/* Glow */
.pfp-pin-glow {
  position: absolute;
  left: 0; bottom: 0;
  width: 14px; height: 7px;
  transform: translateX(-50%);
  border-radius: 50%;
  background: radial-gradient(ellipse, var(--pfp-color, #06b6d4) 0%, transparent 70%);
  animation: pfp-glow 1.8s ease-in-out infinite;
  pointer-events: none;
  z-index: 1;
}
@keyframes pfp-glow {
  0%, 100% { transform: translateX(-50%) scale(1);   opacity: 0.9; }
  50%      { transform: translateX(-50%) scale(1.5); opacity: 0.4; }
}

/* Vertical line */
.pfp-pin-line {
  position: absolute;
  left: 0; bottom: 6px;
  width: 1.5px; height: 16px;
  transform: translateX(-50%);
  background: linear-gradient(to bottom, var(--pfp-color, #06b6d4), transparent);
  border-radius: 1px;
  z-index: 2;
  pointer-events: none;
}

/* Cap (square badge) */
.pfp-pin-cap {
  position: absolute;
  left: 0; bottom: 22px;
  width: 32px; height: 32px;
  transform: translateX(-50%);
  display: flex; align-items: center; justify-content: center;
  background: var(--pfp-color, #06b6d4);
  border: 2px solid rgba(255,255,255,0.9);
  border-radius: 8px;
  box-shadow: 0 6px 16px rgba(8,15,40,0.12), 0 0 14px var(--pfp-color, #06b6d4);
  color: #fff;
  font-size: 13px; font-weight: 700;
  z-index: 3;
  transition: transform 0.15s ease;
}

/* Name label above cap */
.pfp-pin-name {
  position: absolute;
  left: 0; bottom: 58px;
  transform: translateX(-50%);
  font-size: 10px; line-height: 1.4;
  color: #1e293b;
  background: rgba(255,255,255,0.92);
  padding: 0 5px; border-radius: 6px;
  white-space: nowrap;
  box-shadow: 0 1px 3px rgba(8,15,40,0.18);
  max-width: 96px;
  overflow: hidden; text-overflow: ellipsis;
  z-index: 4;
  pointer-events: none;
}

.pfp-pin-order { font-size: 13px; font-weight: 800; }
.pfp-pin-ico   { font-size: 12px; font-weight: 700; }

/* ── Marker color variants ── */
.pfp-mk.device  { --pfp-color: #06b6d4; }
.pfp-mk.virtual { --pfp-color: #8b5cf6; }
.pfp-mk.temp    { --pfp-color: #38bdf8; opacity: 0.82; }

.pfp-mk.in-route .pfp-pin-cap {
  background: #06b6d4; color: #0f172a;
  border-color: #06b6d4;
  box-shadow: 0 0 0 3px rgba(6,182,212,0.35), 0 6px 20px rgba(8,15,40,0.18);
  font-weight: 800;
}
.pfp-mk.selected .pfp-pin-cap {
  box-shadow: 0 6px 20px rgba(8,15,40,0.18),
              0 0 20px var(--pfp-color, #06b6d4),
              0 0 0 3px var(--pfp-color, #06b6d4);
}

/* ── Assoc device: dot style ── */
.pfp-mk.assoc { --pfp-color: #f59e0b; transform-origin: center center; transform: scale(var(--inv-zoom, 1)); }
.pfp-mk-dot-inner {
  position: absolute;
  left: 0; top: 0;
  transform: translate(-50%, -50%);
  width: 20px; height: 20px;
  border-radius: 50%;
  background: rgba(255,255,255,0.92);
  border: 2px solid #f59e0b;
  box-shadow: 0 2px 8px rgba(0,0,0,0.2);
  display: flex; align-items: center; justify-content: center;
  font-size: 9px; color: #f59e0b; font-weight: 700;
}
.pfp-mk-dot-name {
  position: absolute;
  left: 0; top: -4px;
  transform: translate(-50%, -100%);
  font-size: 10px;
  white-space: nowrap;
  background: rgba(15,20,36,0.88);
  color: #e5e7eb;
  padding: 2px 6px; border-radius: 4px;
  pointer-events: none; z-index: 4;
}

/* ── State placeholder ── */
.pfp-state {
  color: #475569; font-size: 14px;
  text-align: center; pointer-events: none;
}

/* ── Pick hint ── */
.pfp-pick-hint {
  position: absolute; top: 14px; left: 50%;
  transform: translateX(-50%);
  padding: 7px 18px;
  background: rgba(6,182,212,0.92); color: #0f172a;
  font-size: 12px; font-weight: 600;
  border-radius: 20px;
  box-shadow: 0 4px 16px rgba(6,182,212,0.4);
  pointer-events: none; white-space: nowrap; z-index: 20;
  animation: pfp-hint-in 0.22s ease;
}
@keyframes pfp-hint-in {
  from { opacity: 0; transform: translateX(-50%) translateY(-8px); }
  to   { opacity: 1; transform: translateX(-50%) translateY(0); }
}

/* ── Zoom control bar (bottom-right) ── */
.pfp-ctrl-bar {
  position: absolute; bottom: 14px; right: 14px;
  display: flex; align-items: center; gap: 2px;
  background: rgba(15,22,40,0.88);
  border: 1px solid rgba(6,182,212,0.2);
  border-radius: 8px;
  padding: 3px 4px;
  box-shadow: 0 4px 16px rgba(0,0,0,0.3);
  z-index: 30;
  pointer-events: auto;
  cursor: default;
  user-select: none;
}
.pfp-ctrl-btn {
  padding: 5px 10px;
  border: none; background: transparent;
  color: #94a3b8; font-size: 14px; font-weight: 600;
  cursor: pointer; border-radius: 6px;
  transition: color 0.15s, background 0.15s;
  line-height: 1;
}
.pfp-ctrl-btn:hover { color: #e2e8f0; background: rgba(255,255,255,0.06); }
.pfp-ctrl-zoom {
  font-size: 11px; color: #94a3b8;
  padding: 0 8px;
  font-variant-numeric: tabular-nums;
  min-width: 40px; text-align: center;
}
.pfp-ctrl-reset {
  font-size: 11px; font-weight: 500;
  padding: 5px 8px;
  border-left: 1px solid rgba(255,255,255,0.08);
  margin-left: 2px;
}
</style>

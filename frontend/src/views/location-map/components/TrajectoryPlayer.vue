<!--
  TrajectoryPlayer.vue — 底部回放控件 dock (多轨版, 2026-06-01 重写).

  多轨模型:
    - 共享一条时间轴 + 一个播放控制 (播放/倍速/逐帧)
    - 每个查询设备一条 track; isActive 条高亮, 唯一可 click/drag seek 的
    - 拖 active 条 → 全部条播放头同步 (共享 currentTs)
    - 非 active 条禁拖动, 只显节点; hover 节点才出标签
    - active 条事件标签始终全显, 碰撞规避上下错位
    - 点设备 chip → 切换 active (与统计卡 statsActiveId 联动)

  Props:
    startTs/endTs/currentTs: number(ms)  受控
    playing: boolean  受控
    speed: 0.5|1|2|4|8  受控
    tracks: [{ device_id, name, color, indoorSegments:[{start_ts,end_ts}], events:[{ts,type,label}], isActive }]
    activeId: number|string  当前选中设备 (受控)

  Emits:
    update:currentTs / update:playing / update:speed / update:activeId
    frame:prev / frame:next
-->
<template>
  <div class="trajectory-player" :class="{ 'tp-collapsed': isCollapsed }"
       @mouseenter="onPlayerEnter" @mouseleave="onPlayerLeave">
    <!-- 正常态内容 (grid-rows 1fr↔0fr 平滑折叠) -->
    <div class="tp-normal"><div class="tp-normal-inner">
    <!-- 顶部: 查询对象 chips + 退出回放 -->
    <div class="tp-objects" v-show="tracks.length">
      <div class="tp-obj-chips">
        <button
          v-for="t in tracks"
          :key="t.device_id"
          class="tp-obj-chip"
          :class="{ active: t.isActive }"
          :style="{ '--c': t.color }"
          @click="onChipClick(t)"
          type="button"
        >
          <span class="tp-obj-dot"></span>{{ t.name }}
        </button>
      </div>
      <label class="tp-dwell" title="室内停留时长标签">
        <input type="checkbox" :checked="dwellLabelVisible"
               @change="$emit('update:dwellLabelVisible', $event.target.checked)" />
        <span>显示停留时长</span>
      </label>
      <label class="tp-dwell tp-autohide" title="开启后: 鼠标移开自动收起为紧凑条; 悬浮 3 秒展开">
        <input type="checkbox" :checked="autoHide" @change="autoHide = $event.target.checked" />
        <span>自动隐藏</span>
      </label>
      <button class="tp-exit" @click="$emit('exit')" title="退出回放, 重新选择" type="button">✕ 退出回放</button>
    </div>

    <!-- 共享控制行: 快退/播放/快进 同款圆钮成组 + 倍速 + 放大时间 -->
    <div class="tp-controls">
      <div class="tp-transport">
        <button class="tp-tbtn" @click="$emit('frame:prev')" title="上一帧 / 快退">⋘</button>
        <button class="tp-tbtn tp-tbtn--play" @click="$emit('update:playing', !playing)" :title="playing ? '暂停' : '播放'">
          <span v-if="!playing">▶</span><span v-else>❚❚</span>
        </button>
        <button class="tp-tbtn" @click="$emit('frame:next')" title="下一帧 / 快进">⋙</button>
      </div>
      <div class="tp-speeds">
        <button v-for="s in SPEEDS" :key="s" class="tp-speed" :class="{ active: speed === s }"
                @click="$emit('update:speed', s)">{{ s }}x</button>
      </div>
      <div class="tp-time">{{ fmtTime(currentTs) }} <small>/ {{ fmtTime(endTs) }}</small></div>
    </div>

    <!-- 多轨区 -->
    <div class="tp-tracks">
      <div class="tp-rows">
        <div v-for="track in tracks" :key="track.device_id"
             class="tp-row" :class="{ active: track.isActive }">
          <button class="tp-row-chip" :class="{ active: track.isActive }" @click="onChipClick(track)" :title="track.name">
            <span class="tp-chip-dot" :style="{ background: track.color }"></span>
            <span class="tp-chip-name">{{ track.name }}</span>
          </button>
          <div class="tp-lane" :class="{ seekable: track.isActive }"
               :ref="(el) => setLaneRef(track, el)"
               @mousedown="onLaneDown($event, track)"
               @mousemove="onLaneHover($event, track)"
               @mouseleave="onLaneLeave">
            <div class="tp-lane-bg"></div>
            <div class="tp-lane-played" :style="{ width: progressPct + '%' }"></div>
            <div v-for="seg in barsFor(track)" :key="seg.key" class="tp-lane-indoor"
                 :style="{ left: seg.leftPct + '%', width: seg.widthPct + '%' }"></div>
            <!-- 事件节点 -->
            <div v-for="node in nodesFor(track)" :key="node.key"
                 class="tp-node tp-node--labeled" :class="`tp-node--${node.type}`"
                 :style="{ left: node.leftPct + '%', color: track.color }">
              <span class="tp-node-flag">{{ node.glyph }}</span>
              <span class="tp-node-label">{{ node.label }}</span>
            </div>
            <!-- #4 收尾区域 tip (仅 active 条): 起点(左) / 终点(右) -->
            <template v-if="track.isActive">
              <span v-if="track.startArea" class="tp-endcap tp-endcap--start" title="起点区域">起 {{ track.startArea }}</span>
              <span v-if="track.endArea" class="tp-endcap tp-endcap--end" title="终点区域">终 {{ track.endArea }}</span>
            </template>
          </div>
        </div>
        <!-- 2026-06-02: 共享时间刻度轴 (与 lane 同 gutter 对齐; 自身可点击/拖动 seek) -->
        <div class="tp-axis-row">
          <div class="tp-axis-spacer"></div>
          <div class="tp-axis" ref="axisEl"
               @mousedown="onAxisDown"
               @mousemove="onAxisHover"
               @mouseleave="onLaneLeave">
            <div class="tp-axis-line"></div>
            <div v-for="tk in axisTicks" :key="tk.key"
                 class="tp-tick" :class="{ 'tp-tick--major': tk.major }"
                 :style="{ left: tk.leftPct + '%' }">
              <span v-if="tk.major" class="tp-tick-label">{{ tk.label }}</span>
            </div>
          </div>
        </div>
        <!-- 共享播放头: 贯穿所有行 -->
        <div class="tp-playhead" :style="playheadStyle"></div>
        <!-- active 条 hover 时间提示 -->
        <div v-if="hoverTs" class="tp-hover-tip"
             :style="{ left: `calc(${GUTTER_PX}px + (100% - ${GUTTER_PX}px) * ${hoverLeftPct / 100})` }">{{ fmtTime(hoverTs) }}</div>
      </div>
    </div>
    </div></div><!-- /tp-normal-inner /tp-normal -->

    <!-- 2026-06-02: 自动隐藏 紧凑条 (grid-rows 0fr↔1fr 平滑展开) -->
    <div class="tp-compact-wrap"><div class="tp-compact-inner">
    <div class="tp-compact" :title="'悬浮 3 秒展开完整播放器'">
      <button class="tp-tbtn tp-tbtn--play tp-compact-play" type="button"
              @click="$emit('update:playing', !playing)" :title="playing ? '暂停' : '播放'">
        <span v-if="!playing">▶</span><span v-else>❚❚</span>
      </button>
      <div v-if="activeTrack" class="tp-compact-mid">
        <span class="tp-compact-name" :title="activeTrack.name">
          <span class="tp-compact-dot" :style="{ background: activeTrack.color }"></span>{{ activeTrack.name }}
        </span>
        <div class="tp-compact-lane" ref="compactLaneEl" @mousedown="onCompactDown">
          <div class="tp-lane-bg"></div>
          <div class="tp-lane-played" :style="{ width: progressPct + '%' }"></div>
          <div v-for="seg in barsFor(activeTrack)" :key="'c' + seg.key" class="tp-lane-indoor"
               :style="{ left: seg.leftPct + '%', width: seg.widthPct + '%' }"></div>
          <div v-for="node in nodesFor(activeTrack)" :key="'cn' + node.key"
               class="tp-cnode" :class="`tp-node--${node.type}`"
               :style="{ left: node.leftPct + '%', color: activeTrack.color }">{{ node.glyph }}</div>
          <div class="tp-compact-playhead" :style="{ left: progressPct + '%' }"></div>
        </div>
      </div>
      <div class="tp-compact-time">{{ fmtTime(currentTs) }} <small>/ {{ fmtTime(endTs) }}</small></div>
    </div>
    </div></div><!-- /tp-compact-inner /tp-compact-wrap -->
  </div>
</template>

<script setup>
import { computed, ref, nextTick, onMounted, onUnmounted, watch } from 'vue'

const props = defineProps({
  startTs: { type: Number, default: 0 },
  endTs: { type: Number, default: 0 },
  currentTs: { type: Number, default: 0 },
  playing: { type: Boolean, default: false },
  speed: { type: Number, default: 1 },
  // 多轨: [{ device_id, name, color, indoorSegments:[{start_ts,end_ts}], events:[{ts,type,label}], isActive }]
  tracks: { type: Array, default: () => [] },
  activeId: { type: [Number, String], default: null },
  dwellLabelVisible: { type: Boolean, default: true },   // 室内停留时长 label 显隐 (传给 indoor view)
})

const emit = defineEmits(['update:currentTs', 'update:playing', 'update:speed', 'frame:prev', 'frame:next', 'update:activeId', 'exit', 'update:dwellLabelVisible'])

const SPEEDS = [0.5, 1, 2, 4, 8]
const GUTTER_PX = 96  // 左侧设备 chip 固定宽度 (须与 CSS .tp-row-chip width 一致)

const hoverTs = ref(0)
const hoverLeftPct = ref(0)

// 2026-06-02: 自动隐藏 (类 Windows 任务栏): 鼠标移开收起为紧凑条, 悬浮 3s 展开
const autoHide = ref(false)
try { autoHide.value = localStorage.getItem('tp.autohide') === '1' } catch (_) {}
const isCollapsed = ref(false)
const EXPAND_DWELL_MS = 3000
const COLLAPSE_DELAY_MS = 400
let _collapseTimer = null
let _expandTimer = null
const activeTrack = computed(() => props.tracks.find(t => t.isActive) || props.tracks[0] || null)
function onPlayerEnter() {
  if (_collapseTimer) { clearTimeout(_collapseTimer); _collapseTimer = null }
  if (autoHide.value && isCollapsed.value && !_expandTimer) {
    _expandTimer = setTimeout(() => { isCollapsed.value = false; _expandTimer = null }, EXPAND_DWELL_MS)
  }
}
function onPlayerLeave() {
  if (_expandTimer) { clearTimeout(_expandTimer); _expandTimer = null }
  if (dragging.value) return   // 拖动中(可能短暂移出)不收起
  if (autoHide.value && !isCollapsed.value && !_collapseTimer) {
    _collapseTimer = setTimeout(() => { isCollapsed.value = true; _collapseTimer = null }, COLLAPSE_DELAY_MS)
  }
}
watch(autoHide, (v) => {
  try { localStorage.setItem('tp.autohide', v ? '1' : '0') } catch (_) {}
  if (!v) {
    isCollapsed.value = false
    if (_expandTimer) { clearTimeout(_expandTimer); _expandTimer = null }
    if (_collapseTimer) { clearTimeout(_collapseTimer); _collapseTimer = null }
  }
})

const totalSpan = computed(() => Math.max(0, props.endTs - props.startTs))
const progressPct = computed(() => totalSpan.value
  ? Math.max(0, Math.min(100, ((props.currentTs - props.startTs) / totalSpan.value) * 100))
  : 0)

// 共享播放头 left: 越过左侧 gutter, 在 lane 区域内按进度定位
const playheadStyle = computed(() => ({
  left: `calc(${GUTTER_PX}px + (100% - ${GUTTER_PX}px) * ${progressPct.value / 100})`,
}))

const NODE_GLYPH = {
  enter_indoor: '▼',
  exit_indoor: '▲',
  floor_change: '⇅',
  area_change: '⇄',
  stop: '●',
}

// 某 track 的 indoor 灰条
function barsFor(track) {
  if (!totalSpan.value) return []
  return (track.indoorSegments || []).map((s, i) => {
    const left = ((s.start_ts - props.startTs) / totalSpan.value) * 100
    const width = ((s.end_ts - s.start_ts) / totalSpan.value) * 100
    return { key: `${s.start_ts}-${i}`, leftPct: Math.max(0, left), widthPct: Math.min(100 - Math.max(0, left), Math.max(0, width)) }
  })
}

// 某 track 的事件节点 (含 leftPct)
function nodesFor(track) {
  if (!totalSpan.value) return []
  return (track.events || []).map((e, i) => ({
    key: `${e.ts}-${e.type}-${i}`,
    leftPct: Math.max(0, Math.min(100, ((e.ts - props.startTs) / totalSpan.value) * 100)),
    type: e.type,
    label: e.label,
    glyph: NODE_GLYPH[e.type] || '•',
  }))
}

// ===== 2026-06-02: 共享时间刻度轴 — 自适应"整数"刻度 =====
const NICE_STEPS_MS = [
  1000, 5000, 10000, 15000, 30000,                 // 秒
  60000, 120000, 300000, 600000, 900000, 1800000,  // 1m..30m
  3600000, 7200000, 10800000, 21600000, 43200000,  // 1h,2h,3h,6h,12h
  86400000, 172800000, 604800000,                  // 1d,2d,7d
]
const TARGET_MAJOR = 8
const AXIS_MINOR_DIV = 4
function fmtTick(ts, multiDay, subMinute) {
  const d = new Date(ts)
  const h = String(d.getHours()).padStart(2, '0')
  const m = String(d.getMinutes()).padStart(2, '0')
  if (subMinute) return `${h}:${m}:${String(d.getSeconds()).padStart(2, '0')}`
  if (multiDay) return `${d.getMonth() + 1}/${d.getDate()} ${h}:${m}`
  return `${h}:${m}`
}
const axisTicks = computed(() => {
  const span = totalSpan.value
  if (!span) return []
  let step = NICE_STEPS_MS[NICE_STEPS_MS.length - 1]
  for (const s of NICE_STEPS_MS) { if (span / s <= TARGET_MAJOR) { step = s; break } }
  const multiDay = span > 86400000
  const subMinute = step < 60000
  const minorStep = step / AXIS_MINOR_DIV
  const out = []
  const first = Math.ceil(props.startTs / minorStep) * minorStep
  for (let ts = first, i = 0; ts <= props.endTs && i < 600; ts += minorStep, i++) {
    const major = (ts % step) === 0
    out.push({
      key: ts,
      leftPct: ((ts - props.startTs) / span) * 100,
      major,
      label: major ? fmtTick(ts, multiDay, subMinute) : '',
    })
  }
  return out
})

// ===== lane refs (seek + 标签测量用) =====
const laneRefs = new globalThis.Map()  // device_id → lane el
function setLaneRef(track, el) {
  if (el) laneRefs.set(track.device_id, el)
  else laneRefs.delete(track.device_id)
}

function _tsFromEvent(e, laneEl) {
  if (!laneEl) return null
  const rect = laneEl.getBoundingClientRect()
  if (!rect.width || !totalSpan.value) return null
  const r = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width))
  return props.startTs + r * totalSpan.value
}

// seek — 2026-06-02: mousedown + 拖动 scrub (拖动时暂停); 可拖对象 = active lane 或刻度轴
const axisEl = ref(null)
const dragging = ref(false)
let _dragEl = null
function _hoverFrom(el, clientX) {
  if (!el) return
  const rect = el.getBoundingClientRect()
  if (!rect.width || !totalSpan.value) return
  const r = Math.max(0, Math.min(1, (clientX - rect.left) / rect.width))
  hoverTs.value = props.startTs + r * totalSpan.value
  hoverLeftPct.value = r * 100
}
function _startDrag(e, el) {
  if (!el) return
  _dragEl = el
  const ts = _tsFromEvent(e, el)
  if (ts != null) emit('update:currentTs', ts)
  if (props.playing) emit('update:playing', false)
  dragging.value = true
  window.addEventListener('mousemove', onDragMove)
  window.addEventListener('mouseup', onDragUp)
  e.preventDefault()
}
function onLaneDown(e, track) {
  if (!track.isActive) return
  _startDrag(e, laneRefs.get(track.device_id))
}
function onAxisDown(e) { _startDrag(e, axisEl.value) }
const compactLaneEl = ref(null)
function onCompactDown(e) { _startDrag(e, compactLaneEl.value) }
function onAxisHover(e) {
  if (dragging.value) return
  _hoverFrom(axisEl.value, e.clientX)
}
function onDragMove(e) {
  if (!dragging.value || !_dragEl) return
  const ts = _tsFromEvent(e, _dragEl)
  if (ts != null) emit('update:currentTs', ts)
  _hoverFrom(_dragEl, e.clientX)
}
function onDragUp() {
  dragging.value = false
  _dragEl = null
  hoverTs.value = 0
  window.removeEventListener('mousemove', onDragMove)
  window.removeEventListener('mouseup', onDragUp)
}
function onLaneHover(e, track) {
  if (dragging.value) return   // 拖动中由 onDragMove 接管
  if (!track.isActive) return
  const laneEl = laneRefs.get(track.device_id)
  if (!laneEl) return
  const rect = laneEl.getBoundingClientRect()
  if (!rect.width || !totalSpan.value) return
  const r = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width))
  hoverTs.value = props.startTs + r * totalSpan.value
  hoverLeftPct.value = r * 100
}
function onLaneLeave() { hoverTs.value = 0 }

function onChipClick(track) {
  if (track.device_id !== props.activeId) emit('update:activeId', track.device_id)
}

function fmtTime(ts) {
  if (!ts) return '--:--:--'
  const d = new Date(ts)
  const h = String(d.getHours()).padStart(2, '0')
  const m = String(d.getMinutes()).padStart(2, '0')
  const s = String(d.getSeconds()).padStart(2, '0')
  return `${h}:${m}:${s}`
}

// ===== 标签碰撞规避: 每条 lane 各自测量标签宽, 贪心分配垂直层级 (上下错位) =====
// 2026-06-02: 改为所有 track 都算 (各 lane 独立), 不再只算 active 条
const LABEL_GAP_PX = 6
const MAX_LEVELS = 4
function _computeLaneLevels(laneEl) {
  if (!laneEl) return
  const laneW = laneEl.getBoundingClientRect().width
  if (!laneW) return
  const nodeEls = laneEl.querySelectorAll('.tp-node--labeled')
  const items = []
  nodeEls.forEach((el) => {
    const labelEl = el.querySelector('.tp-node-label')
    if (!labelEl) return
    const leftPct = parseFloat(el.style.left) || 0
    items.push({ el, centerPx: (leftPct / 100) * laneW, w: labelEl.offsetWidth })
  })
  items.sort((a, b) => a.centerPx - b.centerPx)
  const lastRight = []
  for (const it of items) {
    const half = it.w / 2
    const leftEdge = it.centerPx - half
    let level = 0
    while (level < MAX_LEVELS && lastRight[level] != null && leftEdge < lastRight[level] + LABEL_GAP_PX) level++
    if (level >= MAX_LEVELS) level = MAX_LEVELS - 1
    lastRight[level] = it.centerPx + half
    it.el.style.setProperty('--lvl', String(level))
  }
}
function computeLabelLevels() {
  for (const [, laneEl] of laneRefs) _computeLaneLevels(laneEl)
}

let _resizeObs = null
onMounted(() => {
  _resizeObs = new globalThis.ResizeObserver(() => computeLabelLevels())
  const wrap = document.querySelector('.tp-tracks')
  if (wrap) _resizeObs.observe(wrap)
})
onUnmounted(() => {
  _resizeObs?.disconnect?.()
  window.removeEventListener('mousemove', onDragMove)
  window.removeEventListener('mouseup', onDragUp)
  if (_collapseTimer) clearTimeout(_collapseTimer)
  if (_expandTimer) clearTimeout(_expandTimer)
})
watch(() => [props.tracks, props.activeId], async () => {
  await nextTick()
  computeLabelLevels()
}, { deep: true })
</script>

<style scoped>
.trajectory-player {
  display: flex;
  flex-direction: column;
  gap: 0;
  padding: 10px 14px;
  background: rgba(255, 255, 255, 0.96);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border: 1px solid var(--lmg-panel-border);
  border-radius: var(--lmg-panel-radius);
  box-shadow: var(--lmg-panel-shadow);
  font-size: 12px;
  color: var(--lmg-text-primary);
  transition: padding 0.32s ease;
}
/* 2026-06-02: 隐藏/显示 平滑折叠 (grid-rows 1fr↔0fr) */
.tp-normal, .tp-compact-wrap { display: grid; transition: grid-template-rows 0.32s ease, opacity 0.26s ease; }
.tp-normal { grid-template-rows: 1fr; opacity: 1; }
.tp-compact-wrap { grid-template-rows: 0fr; opacity: 0; }
.tp-normal-inner, .tp-compact-inner { overflow: hidden; min-height: 0; }
.tp-normal-inner { display: flex; flex-direction: column; gap: 8px; }
.tp-collapsed .tp-normal { grid-template-rows: 0fr; opacity: 0; }
.tp-collapsed .tp-compact-wrap { grid-template-rows: 1fr; opacity: 1; }

/* 顶部对象 chips + 退出 */
.tp-objects { display: flex; align-items: center; gap: 10px; }
.tp-obj-chips { display: flex; flex-wrap: wrap; gap: 6px; flex: 1; min-width: 0; }
.tp-obj-chip {
  display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px;
  border: 1px solid rgba(15,23,42,0.12); background: rgba(255,255,255,0.6); border-radius: 14px;
  font-size: 12px; color: var(--lmg-text-secondary); cursor: pointer; transition: all 0.12s;
}
.tp-obj-chip:hover { background: var(--lmg-hover-bg); color: var(--lmg-text-primary); }
.tp-obj-chip.active { border-color: var(--c); color: var(--c); font-weight: 600; background: #fff; box-shadow: 0 1px 3px rgba(0,0,0,0.08); }
.tp-obj-dot { width: 9px; height: 9px; border-radius: 50%; background: var(--c); flex-shrink: 0; }
.tp-exit {
  flex-shrink: 0; padding: 5px 12px; border: 1px solid rgba(15,23,42,0.12); background: rgba(255,255,255,0.6);
  border-radius: 8px; font-size: 12px; color: var(--lmg-text-secondary); cursor: pointer;
}
.tp-exit:hover { background: var(--lmg-hover-bg); color: #dc2626; border-color: rgba(220,38,38,0.3); }
.tp-dwell {
  flex-shrink: 0; display: inline-flex; align-items: center; gap: 6px;
  font-size: 12px; color: var(--lmg-text-secondary); cursor: pointer; user-select: none; white-space: nowrap;
}
.tp-dwell:hover { color: var(--lmg-text-primary); }
.tp-dwell input { cursor: pointer; }

/* 控制行 — 2026-06-02: 快退/播放/快进 同款圆钮成组 + 放大时间 */
.tp-controls { display: flex; align-items: center; gap: 14px; }
.tp-transport { display: inline-flex; align-items: center; gap: 6px; flex-shrink: 0; }
.tp-tbtn {
  width: 34px; height: 34px; border-radius: 50%;
  border: 1px solid var(--lmg-accent); background: rgba(255,255,255,0.85);
  color: var(--lmg-accent-strong, #0891b2); cursor: pointer; font-size: 14px;
  display: inline-flex; align-items: center; justify-content: center;
  transition: background 0.15s, color 0.15s, transform 0.1s;
}
.tp-tbtn:hover { background: var(--lmg-hover-bg); }
.tp-tbtn:active { transform: scale(0.92); }
.tp-tbtn--play {
  width: 42px; height: 42px; font-size: 16px; border: 0;
  background: var(--lmg-accent); color: var(--lmg-text-on-accent);
}
.tp-tbtn--play:hover { background: var(--lmg-accent-strong); }
.tp-speeds { display: inline-flex; gap: 2px; background: var(--lmg-hover-bg); border-radius: 4px; padding: 2px; }
.tp-speed { padding: 5px 9px; border: 0; background: transparent; cursor: pointer; font-size: 12px; color: var(--lmg-text-secondary); border-radius: 3px; }
.tp-speed:hover { color: var(--lmg-text-primary); }
.tp-speed.active { background: #fff; color: var(--lmg-accent-strong); font-weight: 600; box-shadow: 0 1px 2px rgba(0,0,0,0.06); }
.tp-time { font-family: var(--font-mono, monospace); color: var(--lmg-text-primary); font-size: 17px; font-weight: 700; letter-spacing: 0.5px; min-width: 168px; margin-left: auto; }
.tp-time small { color: var(--lmg-text-muted); font-size: 13px; font-weight: 500; }

/* 多轨区 */
.tp-tracks { position: relative; }
.tp-rows { position: relative; display: flex; flex-direction: column; gap: 6px; }
.tp-row { display: flex; align-items: center; gap: 0; min-height: 40px; }

/* 设备 chip (左侧固定 gutter = 96px, 须与 JS GUTTER_PX 一致) */
.tp-row-chip {
  width: 96px; flex-shrink: 0; display: inline-flex; align-items: center; gap: 6px;
  padding: 4px 8px; border: 1px solid transparent; background: transparent;
  border-radius: 6px; cursor: pointer; font-size: 11px; color: var(--lmg-text-secondary);
  overflow: hidden;
}
.tp-row-chip:hover { background: var(--lmg-hover-bg); }
.tp-row-chip.active { background: var(--lmg-hover-bg); color: var(--lmg-text-primary); font-weight: 600; }
.tp-chip-dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }
.tp-chip-name { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

/* lane — 2026-06-02: 加粗便于点击/拖动 (条 6→10px, lane 26→36px) */
.tp-lane { position: relative; flex: 1; height: 36px; display: flex; align-items: center; }
.tp-lane.seekable { cursor: pointer; }
.tp-lane.seekable:hover .tp-lane-bg { background: rgba(15,23,42,0.12); }
.tp-lane-bg { position: absolute; left: 0; right: 0; top: 50%; transform: translateY(-50%); height: 10px; background: rgba(15,23,42,0.08); border-radius: 5px; transition: background 0.12s; }
.tp-row:not(.active) .tp-lane-bg { opacity: 0.6; }
.tp-lane-played { position: absolute; left: 0; top: 50%; transform: translateY(-50%); height: 10px; background: var(--lmg-accent); border-radius: 5px; opacity: 0.85; }
.tp-row:not(.active) .tp-lane-played { opacity: 0.35; }
.tp-lane-indoor {
  position: absolute; top: 50%; transform: translateY(-50%); height: 10px; border-radius: 5px; opacity: 0.7;
  background: repeating-linear-gradient(45deg, var(--lmg-text-muted), var(--lmg-text-muted) 3px, rgba(15,23,42,0.08) 3px, rgba(15,23,42,0.08) 6px);
}
/* #4 收尾区域 tip — 起点(左)/终点(右), 浮于条上方两端 */
.tp-endcap {
  position: absolute; bottom: calc(50% + 8px); z-index: 7;
  max-width: 42%; padding: 1px 7px; font-size: 11px; line-height: 1.5;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  background: rgba(15,23,42,0.82); color: #fff; border-radius: 8px;
  pointer-events: none; box-shadow: 0 1px 4px rgba(8,15,40,0.25);
}
.tp-endcap--start { left: 0; }
.tp-endcap--end { right: 0; }

/* 共享播放头 */
.tp-playhead { position: absolute; top: -2px; bottom: -2px; width: 2px; background: var(--lmg-accent-strong, #0891b2); box-shadow: 0 0 0 1px rgba(255,255,255,0.6); pointer-events: none; z-index: 6; }
.tp-playhead::before { content: ''; position: absolute; top: -3px; left: 50%; transform: translateX(-50%); width: 10px; height: 10px; border-radius: 50%; background: var(--lmg-accent-strong, #0891b2); border: 2px solid #fff; }

/* hover 时间提示 */
.tp-hover-tip { position: absolute; top: -20px; transform: translateX(-50%); padding: 2px 6px; background: rgba(15,23,42,0.9); color: #fff; font-size: 10px; border-radius: 3px; pointer-events: none; white-space: nowrap; z-index: 7; }

/* 2026-06-02: 共享时间刻度轴 */
.tp-axis-row { display: flex; align-items: flex-start; }
.tp-axis-spacer { width: 96px; flex-shrink: 0; }   /* 须 == GUTTER_PX */
.tp-axis { position: relative; flex: 1; height: 26px; cursor: pointer; }
.tp-axis-line { position: absolute; left: 0; right: 0; top: 0; height: 1px; background: rgba(15,23,42,0.18); transition: background 0.12s; }
.tp-axis:hover .tp-axis-line { background: rgba(8,145,178,0.45); }
.tp-tick { position: absolute; top: 0; width: 1px; height: 4px; background: rgba(15,23,42,0.22); transform: translateX(-50%); }
.tp-tick--major { height: 8px; background: rgba(15,23,42,0.42); }
.tp-tick-label {
  position: absolute; top: 10px; left: 50%; transform: translateX(-50%);
  font-size: 10px; color: var(--lmg-text-muted); white-space: nowrap; font-variant-numeric: tabular-nums;
}

/* 事件节点 */
.tp-node { position: absolute; top: 50%; transform: translateX(-50%); z-index: 5; --lvl: 0; }
.tp-node-flag {
  display: block; font-size: 11px; line-height: 1; cursor: default;
  transform: translateY(-50%);
  filter: drop-shadow(0 0 1px rgba(255,255,255,0.9));
}
.tp-node--stop .tp-node-flag { font-size: 9px; }

/* 标签: 默认不显; active 条始终显 (按 --lvl 上方错位堆叠); 任意条 hover 节点也弹出 */
.tp-node-label {
  display: none; position: absolute; left: 50%; transform: translateX(-50%);
  /* 2026-06-02: 统一在条上侧 + 拉开与条的距离 (24px 起), 错位层 16px 步进 */
  bottom: calc(24px + var(--lvl) * 16px);
  padding: 2px 6px; font-size: 11px; line-height: 1.45; white-space: nowrap;
  background: rgba(255,255,255,0.96); border: 1px solid currentColor; border-radius: 4px;
  box-shadow: 0 1px 3px rgba(0,0,0,0.12); pointer-events: none; z-index: 8;
}
.tp-node--labeled .tp-node-label { display: block; }   /* active 条全显 */
.tp-node:hover .tp-node-label { display: block; z-index: 9; }  /* 非 active 条 hover 出 */
/* 标签到节点的引导竖线: 从标签底一直连到条 (base 18px + 错位 lvl*16px), 让每个 tip 清晰对位 */
.tp-node--labeled .tp-node-label::after {
  content: ''; position: absolute; top: 100%; left: 50%; transform: translateX(-50%);
  width: 1px; height: calc(18px + var(--lvl) * 16px); background: currentColor; opacity: 0.35;
}

/* 2026-06-02: 自动隐藏 — 紧凑条 */
.trajectory-player.tp-collapsed { padding: 6px 12px; gap: 0; }
.trajectory-player.tp-collapsed:hover { box-shadow: 0 -4px 20px rgba(8,15,40,0.18); }
.tp-compact { display: flex; align-items: center; gap: 12px; }
.tp-compact-play { width: 32px; height: 32px; font-size: 14px; flex-shrink: 0; }
.tp-compact-mid { flex: 1; min-width: 0; display: flex; align-items: center; gap: 10px; }
.tp-compact-name {
  flex-shrink: 0; display: inline-flex; align-items: center; gap: 5px;
  font-size: 12px; color: var(--lmg-text-secondary); white-space: nowrap;
  max-width: 120px; overflow: hidden; text-overflow: ellipsis;
}
.tp-compact-dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }
.tp-compact-lane { position: relative; flex: 1; min-width: 0; height: 18px; display: flex; align-items: center; cursor: pointer; }
.tp-compact-lane .tp-lane-bg { position: absolute; left: 0; right: 0; top: 50%; transform: translateY(-50%); height: 8px; background: rgba(15,23,42,0.10); border-radius: 4px; }
.tp-compact-lane:hover .tp-lane-bg { background: rgba(15,23,42,0.15); }
.tp-compact-lane .tp-lane-played { position: absolute; left: 0; top: 50%; transform: translateY(-50%); height: 8px; background: var(--lmg-accent); border-radius: 4px; opacity: 0.9; }
.tp-compact-lane .tp-lane-indoor { position: absolute; top: 50%; transform: translateY(-50%); height: 8px; border-radius: 4px; opacity: 0.7; background: repeating-linear-gradient(45deg, var(--lmg-text-muted), var(--lmg-text-muted) 3px, rgba(15,23,42,0.08) 3px, rgba(15,23,42,0.08) 6px); }
.tp-cnode { position: absolute; top: 50%; transform: translate(-50%, -50%); font-size: 10px; line-height: 1; z-index: 3; pointer-events: none; filter: drop-shadow(0 0 1px rgba(255,255,255,0.9)); }
.tp-compact-playhead { position: absolute; top: -3px; bottom: -3px; width: 2px; background: var(--lmg-accent-strong, #0891b2); z-index: 5; pointer-events: none; transform: translateX(-50%); }
.tp-compact-playhead::before { content: ''; position: absolute; top: -2px; left: 50%; transform: translateX(-50%); width: 8px; height: 8px; border-radius: 50%; background: var(--lmg-accent-strong, #0891b2); border: 2px solid #fff; }
.tp-compact-time { flex-shrink: 0; font-family: var(--font-mono, monospace); font-size: 14px; font-weight: 700; color: var(--lmg-text-primary); }
.tp-compact-time small { font-size: 11px; color: var(--lmg-text-muted); font-weight: 500; }
</style>

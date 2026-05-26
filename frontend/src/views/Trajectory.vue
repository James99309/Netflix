<!--
  [DEPRECATED 2026-05-26] 本文件已被 location-map/HistoryTrajectory.vue 替代.
  路由 /trajectory 已重定向到 /location-map/history, 不再引用本文件.
  Sprint 2 落地后本文件将删除. Sprint 0 阶段保留以防回滚.

  原 description:
  Trajectory.vue — 历史轨迹回放 (Sprint D)
  - 选设备 + 时间范围 → 拉 trajectory points
  - AMap 画 polyline + 当前位置 marker
  - 时间轴 slider + play/pause + 倍速
-->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '历史轨迹' }]" />
      <div class="toolbar">
        <NfSelect
          v-model="selectedDevId"
          :options="deviceOptions"
          placeholder="— 选择设备 —"
          style="width:240px"
        />
        <NfSelect
          v-model="timeRange"
          :options="rangeOptions"
          style="width:140px"
        />
        <template v-if="timeRange === 'custom'">
          <input v-model="customFrom" type="datetime-local" class="ctrl" />
          <span class="muted">至</span>
          <input v-model="customTo" type="datetime-local" class="ctrl" />
        </template>
        <button class="ctrl ctrl-primary" :disabled="!selectedDevId || loading" @click="loadTrajectory">
          <Search :size="14" /> {{ loading ? '加载中…' : '查询' }}
        </button>
        <span class="muted" v-if="points.length">共 {{ points.length }} 个点</span>
      </div>
    </template>

    <div class="layout">
      <div class="map-wrap">
        <div ref="mapEl" class="map"></div>
        <div v-if="!points.length" class="map-empty">
          <MapPin :size="32" style="opacity:0.4" />
          <p>{{ selectedDevId ? '点查询拉取轨迹' : '请先选择设备' }}</p>
        </div>
      </div>

      <div class="playback-panel" v-if="points.length">
        <div class="pb-row">
          <button class="ctrl-icon" @click="togglePlay">
            <Play v-if="!playing" :size="16" />
            <Pause v-else :size="16" />
          </button>
          <span class="time-display">{{ formatTime(currentPoint?.reported_at) }}</span>
          <input
            type="range"
            class="time-slider"
            :min="0"
            :max="points.length - 1"
            v-model.number="currentIdx"
          />
          <span class="muted num">{{ currentIdx + 1 }} / {{ points.length }}</span>
          <NfSelect v-model="speed" :options="speedOptions" style="width:90px" />
        </div>
        <div class="pb-info">
          <span class="kv"><b>位置:</b> {{ currentPoint?.lng?.toFixed(5) }}, {{ currentPoint?.lat?.toFixed(5) }}</span>
          <span class="kv" v-if="currentPoint?.battery != null"><b>电量:</b> {{ currentPoint.battery }}%</span>
        </div>
      </div>
    </div>
  </PageLayout>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
import { Search, Play, Pause, MapPin } from 'lucide-vue-next'
import { api } from '../api'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'
import NfSelect from '../components/NfSelect.vue'

const allDevices = ref([])
const selectedDevId = ref('')
const timeRange = ref('24h')
const customFrom = ref('')
const customTo = ref('')
const points = ref([])
const currentIdx = ref(0)
const playing = ref(false)
const speed = ref(2)
const loading = ref(false)

const rangeOptions = [
  { value: '1h', label: '近 1 小时' },
  { value: '24h', label: '近 24 小时' },
  { value: '7d', label: '近 7 天' },
  { value: '30d', label: '近 30 天' },
  { value: 'custom', label: '自定义' },
]

const speedOptions = [
  { value: 1, label: '1×' },
  { value: 2, label: '2×' },
  { value: 4, label: '4×' },
  { value: 8, label: '8×' },
  { value: 16, label: '16×' },
]

const deviceOptions = computed(() => {
  // 仅展示有 mobile_position cap 的设备 (对讲机等)
  // 没有 product_type 信息时也展示 (允许查所有)
  return [
    { value: '', label: '— 选择设备 —' },
    ...allDevices.value.map(d => ({ value: d.id, label: `${d.name} (${d.type})` })),
  ]
})

const currentPoint = computed(() => points.value[currentIdx.value] || null)

// === API ===

async function loadDevices() {
  try {
    allDevices.value = await api.get('/api/devices') || []
  } catch { allDevices.value = [] }
}

function calcRange() {
  const now = new Date()
  let from
  if (timeRange.value === 'custom') {
    return {
      from: customFrom.value ? new Date(customFrom.value).toISOString() : null,
      to:   customTo.value   ? new Date(customTo.value).toISOString()   : null,
    }
  }
  const map = { '1h': 3600000, '24h': 86400000, '7d': 7*86400000, '30d': 30*86400000 }
  from = new Date(now.getTime() - (map[timeRange.value] || 86400000))
  return { from: from.toISOString(), to: now.toISOString() }
}

async function loadTrajectory() {
  if (!selectedDevId.value) return
  loading.value = true
  playing.value = false
  try {
    const { from, to } = calcRange()
    const params = new URLSearchParams()
    if (from) params.set('from', from)
    if (to) params.set('to', to)
    params.set('limit', '5000')
    const r = await api.get(`/api/devices/${selectedDevId.value}/trajectory?${params}`)
    points.value = r.points || []
    currentIdx.value = 0
    drawTrajectory()
  } catch (e) {
    console.error(e)
    points.value = []
  } finally {
    loading.value = false
  }
}

// === AMap ===
const mapEl = ref(null)
let map = null
let polyline = null
let marker = null
let pathLine = null

function initMap() {
  if (!mapEl.value || !window.AMap) return
  map = new window.AMap.Map(mapEl.value, {
    zoom: 12,
    center: [108.9398, 34.3416],
    viewMode: '2D',
  })
}

function clearMapOverlay() {
  if (polyline) { map.remove(polyline); polyline = null }
  if (marker)   { map.remove(marker);   marker = null }
  if (pathLine) { map.remove(pathLine); pathLine = null }
}

function drawTrajectory() {
  if (!map || !points.value.length) return
  clearMapOverlay()
  const path = points.value
    .filter(p => p.lng != null && p.lat != null)
    .map(p => [p.lng, p.lat])
  if (!path.length) return

  // 完整路径浅色
  polyline = new window.AMap.Polyline({
    path,
    strokeColor: '#94a3b8',
    strokeWeight: 4,
    strokeOpacity: 0.6,
  })
  map.add(polyline)

  // 已播放路径 (动态更新)
  pathLine = new window.AMap.Polyline({
    path: path.slice(0, currentIdx.value + 1),
    strokeColor: '#2563eb',
    strokeWeight: 5,
    strokeOpacity: 0.95,
  })
  map.add(pathLine)

  // 当前位置 marker
  marker = new window.AMap.Marker({
    position: path[currentIdx.value],
    offset: new window.AMap.Pixel(-12, -12),
    content: '<div class="trace-dot"></div>',
  })
  map.add(marker)

  map.setFitView([polyline])
}

function updateMarker() {
  if (!map || !points.value.length || !marker) return
  const p = points.value[currentIdx.value]
  if (!p || p.lng == null) return
  marker.setPosition([p.lng, p.lat])
  if (pathLine) {
    const path = points.value
      .slice(0, currentIdx.value + 1)
      .filter(x => x.lng != null && x.lat != null)
      .map(x => [x.lng, x.lat])
    pathLine.setPath(path)
  }
}

watch(currentIdx, updateMarker)

// === playback ===
let playTimer = null
function togglePlay() {
  playing.value = !playing.value
  if (playing.value) {
    if (currentIdx.value >= points.value.length - 1) currentIdx.value = 0
    playTimer = setInterval(() => {
      if (currentIdx.value < points.value.length - 1) {
        currentIdx.value++
      } else {
        playing.value = false
        clearInterval(playTimer)
      }
    }, 500 / speed.value)
  } else {
    clearInterval(playTimer)
  }
}

watch(speed, () => {
  if (playing.value) {
    clearInterval(playTimer)
    playTimer = setInterval(() => {
      if (currentIdx.value < points.value.length - 1) currentIdx.value++
      else { playing.value = false; clearInterval(playTimer) }
    }, 500 / speed.value)
  }
})

function formatTime(iso) {
  if (!iso) return '—'
  const d = new Date(iso)
  if (isNaN(d.getTime())) return iso
  const pad = n => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

onMounted(async () => {
  await nextTick()
  initMap()
  loadDevices()
})

onBeforeUnmount(() => {
  if (playTimer) clearInterval(playTimer)
  if (map) { map.destroy(); map = null }
})
</script>

<style scoped>
.toolbar {
  display: flex; gap: 8px; align-items: center; padding: 8px 0;
  flex-wrap: wrap;
}
.ctrl {
  height: 32px; padding: 0 10px; border: 1px solid var(--border);
  border-radius: var(--radius-sm); font-size: 13px; background: var(--white);
}
.ctrl-primary {
  display: inline-flex; align-items: center; gap: 4px;
  background: var(--primary); color: var(--white); border-color: var(--primary);
  cursor: pointer;
}
.ctrl-primary:disabled { opacity: 0.5; cursor: not-allowed; }
.muted { color: var(--text-3); font-size: 13px; }

.layout {
  height: calc(100vh - 200px); min-height: 480px;
  display: flex; flex-direction: column; gap: 12px;
}
.map-wrap {
  flex: 1; position: relative; background: #f3f4f6;
  border-radius: var(--radius-sm); overflow: hidden;
  border: 1px solid var(--border-light);
}
.map { width: 100%; height: 100%; }
.map-empty {
  position: absolute; inset: 0;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  gap: 8px; color: var(--text-3); pointer-events: none;
  background: var(--surface);
}

.playback-panel {
  padding: 12px 16px; background: var(--white);
  border: 1px solid var(--border-light); border-radius: var(--radius-sm);
  display: flex; flex-direction: column; gap: 6px;
}
.pb-row {
  display: flex; gap: 12px; align-items: center;
}
.ctrl-icon {
  width: 32px; height: 32px; border: 1px solid var(--border);
  background: var(--white); border-radius: var(--radius-sm); cursor: pointer;
  display: flex; align-items: center; justify-content: center;
}
.ctrl-icon:hover { background: var(--surface); }
.time-display {
  font-family: var(--font-num, monospace); font-size: 13px;
  min-width: 160px;
}
.time-slider { flex: 1; }
.pb-info {
  display: flex; gap: 16px;
  font-size: 12px; color: var(--text-2);
  padding-left: 44px;
}
.kv b { color: var(--text); font-weight: 500; }
.num { font-family: var(--font-num, monospace); }
</style>

<style>
/* global: 不要 scoped, 因为 AMap marker 用 innerHTML */
.trace-dot {
  width: 16px; height: 16px; border-radius: 50%;
  background: #2563eb; border: 3px solid #fff;
  box-shadow: 0 0 0 2px rgba(37,99,235,0.3);
}
</style>

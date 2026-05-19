<!--
  S7 实时遥测面板 (大屏右侧 panel 内 section, 2026-05-13)
  - 设备多选 (限 4 台, 防撑出第三轮播屏)
  - 一行 2 个 widget, 每 widget 显示当前值 + 单位 + 阈值色 + mini sparkline + metric 切换 chip
  - 全局 / 区域 模式分开持久化 (localStorage), 切换时自动加载
  - 5s polling latest, 60s 更新 history
-->
<template>
  <div class="ortp">
    <div class="ortp-head">
      <h3 class="ortp-title">实时遥测</h3>
      <div class="ortp-scope" v-if="areaId">
        <span class="ortp-scope-tag">区域级</span>
      </div>
      <div class="ortp-picker-wrap">
        <button class="ortp-picker-btn" @click="togglePicker"
                :title="`已选 ${selectedDevices.length} / ${MAX_DEVICES} (单击展开下拉)`">
          <ListChecks :size="13" />
          已选 {{ selectedDevices.length }} / {{ MAX_DEVICES }}
          <ChevronDown :size="12" :class="{ rotated: pickerOpen }" />
        </button>
        <transition name="ortp-pop">
          <div v-if="pickerOpen" class="ortp-picker-panel" @click.stop>
            <div class="ortp-picker-search">
              <Search :size="12" />
              <input v-model="kw" placeholder="搜索设备名 / 类型..." />
            </div>
            <div class="ortp-picker-list">
              <label v-for="d in filteredDevices" :key="d.id" class="ortp-picker-item"
                     :class="{ disabled: !isSelected(d.id) && atLimit }">
                <input type="checkbox"
                       :checked="isSelected(d.id)"
                       :disabled="!isSelected(d.id) && atLimit"
                       @change="toggleDevice(d)" />
                <span class="ortp-pi-name" :title="d.name">{{ d.name }}</span>
                <span class="ortp-pi-type">{{ d.type || '设备' }}</span>
              </label>
              <div v-if="!filteredDevices.length" class="ortp-picker-empty">暂无可选设备</div>
            </div>
          </div>
        </transition>
      </div>
    </div>

    <div v-if="!selectedDevices.length" class="ortp-empty">
      <Activity :size="24" />
      <div>请选择 1-{{ MAX_DEVICES }} 台设备查看实时参数</div>
    </div>
    <div v-else class="ortp-grid">
      <div v-for="entry in selectedDevices" :key="entry.deviceId" class="ortp-cell">
        <div class="ortp-w-head">
          <span class="ortp-w-name" :title="deviceLookup[entry.deviceId]?.name || `设备 #${entry.deviceId}`">
            {{ deviceLookup[entry.deviceId]?.name || `设备 #${entry.deviceId}` }}
          </span>
          <button class="ortp-w-rm" @click="removeDevice(entry.deviceId)" title="移除">
            <X :size="11" />
          </button>
        </div>
        <div class="ortp-w-metrics">
          <button v-for="m in metricsByDevice[entry.deviceId] || []" :key="m.param_code"
                  class="ortp-w-mchip"
                  :class="{ active: entry.metric === m.param_code }"
                  @click="setMetric(entry, m.param_code)">{{ m.param_name }}</button>
        </div>
        <div class="ortp-w-body">
          <div class="ortp-w-val" :class="`status-${currentStatus(entry)}`">
            <span class="ortp-w-num">{{ formatVal(currentValue(entry)) }}</span>
            <span class="ortp-w-unit">{{ currentUnit(entry) }}</span>
          </div>
          <VChart v-if="historyOptions[entry.deviceId + '|' + entry.metric]"
                  :option="historyOptions[entry.deviceId + '|' + entry.metric]"
                  :autoresize="true"
                  class="ortp-w-chart" />
          <div v-else class="ortp-w-loading">…</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, reactive, onMounted, onUnmounted } from 'vue'
import { Activity, ChevronDown, Search, ListChecks, X } from 'lucide-vue-next'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart } from 'echarts/charts'
import { GridComponent, TooltipComponent } from 'echarts/components'
import VChart from 'vue-echarts'
import { api } from '../api'

use([CanvasRenderer, LineChart, GridComponent, TooltipComponent])

const props = defineProps({
  projectId: { type: Number, required: true },
  areaId: { type: Number, default: null },
})

const MAX_DEVICES = 4

const allDevices = ref([])           // 当前 scope 下所有设备
const selectedDevices = ref([])      // [{ deviceId, metric }]
const metricsByDevice = reactive({}) // deviceId → metric list
const latestByDevice = reactive({})  // deviceId → metric_code → { value, status, unit }
const historyOptions = reactive({})  // `${deviceId}|${metric}` → echarts option
const pickerOpen = ref(false)
const kw = ref('')
let pollTimer = null
let historyTimer = null

const deviceLookup = computed(() => {
  const out = {}
  for (const d of allDevices.value) out[d.id] = d
  return out
})
const filteredDevices = computed(() => {
  const k = kw.value.trim().toLowerCase()
  if (!k) return allDevices.value.slice(0, 100)  // 太多列表卡顿
  return allDevices.value.filter(d => (d.name || '').toLowerCase().includes(k)
                                   || (d.type || '').toLowerCase().includes(k))
                          .slice(0, 100)
})
const atLimit = computed(() => selectedDevices.value.length >= MAX_DEVICES)

function isSelected(id) { return selectedDevices.value.some(e => e.deviceId === id) }
function togglePicker(e) {
  e?.stopPropagation()
  pickerOpen.value = !pickerOpen.value
}

// ── localStorage 持久化 (全局/区域分开) ──
function lsKey() {
  return `overview-realtime:${props.projectId}:${props.areaId || 'global'}`
}
function loadConfig() {
  try {
    const raw = localStorage.getItem(lsKey())
    if (!raw) { selectedDevices.value = []; return }
    const arr = JSON.parse(raw)
    if (Array.isArray(arr)) {
      selectedDevices.value = arr.slice(0, MAX_DEVICES).map(x => ({
        deviceId: Number(x.deviceId),
        metric: String(x.metric || ''),
      })).filter(x => Number.isInteger(x.deviceId))
    }
  } catch (_) { selectedDevices.value = [] }
}
function saveConfig() {
  try {
    localStorage.setItem(lsKey(), JSON.stringify(selectedDevices.value))
  } catch (_) { /* quota / privacy */ }
}

// 死设备清理: 已选 deviceId 不在 allDevices 里(白名单删除/区域切换), 静默剔除
// 注意: allDevices 为空时不动 (API 失败的兜底, 防误伤)
function pruneStaleSelections() {
  if (!allDevices.value.length) return
  const validIds = new Set(allDevices.value.map(d => d.id))
  selectedDevices.value = selectedDevices.value.filter(e => validIds.has(e.deviceId))
}

// ── 数据加载 ──
async function loadAllDevices() {
  if (!props.projectId) return
  try {
    const url = props.areaId
      ? `/api/devices?project_id=${props.projectId}&area_id=${props.areaId}`
      : `/api/devices?project_id=${props.projectId}`
    const res = await api.get(url)
    const items = Array.isArray(res) ? res : (res?.items || [])
    allDevices.value = items
  } catch (_) {
    allDevices.value = []
  }
}
async function loadMetricsFor(deviceId) {
  if (metricsByDevice[deviceId]) return
  try {
    const res = await api.get(`/api/devices/${deviceId}/telemetry/metrics`)
    metricsByDevice[deviceId] = res?.metrics || []
  } catch (_) {
    metricsByDevice[deviceId] = []
  }
}
async function loadLatestFor(deviceId) {
  try {
    const res = await api.get(`/api/devices/${deviceId}/telemetry/latest`)
    latestByDevice[deviceId] = res?.metrics || {}
  } catch (_) { /* keep stale */ }
}
async function loadHistoryFor(deviceId, metric) {
  try {
    const res = await api.get(`/api/devices/${deviceId}/telemetry/history?metric=${metric}&hours=1&agg=1m`)
    historyOptions[`${deviceId}|${metric}`] = buildOption(res)
  } catch (_) {
    historyOptions[`${deviceId}|${metric}`] = null
  }
}
function buildOption(d) {
  if (!d?.series?.length) return null
  return {
    grid: { top: 6, right: 6, bottom: 6, left: 6 },
    xAxis: { type: 'time', show: false },
    yAxis: { type: 'value', show: false },
    tooltip: {
      trigger: 'axis',
      backgroundColor: 'rgba(15,20,36,0.96)',
      borderColor: 'rgba(168,85,247,0.4)',
      textStyle: { color: '#e5e7eb', fontSize: 11 },
      formatter: (p) => {
        const it = p[0]
        const t = new Date(it.data[0]).toLocaleTimeString()
        return `${t}<br>${d.param_name || d.metric}: <b>${it.data[1]}</b> ${d.unit || ''}`
      },
    },
    series: [{
      type: 'line', smooth: true, showSymbol: false,
      data: d.series,
      lineStyle: { color: '#06b6d4', width: 1.6 },
      areaStyle: { color: 'rgba(6,182,212,0.15)' },
    }],
  }
}

// ── 操作 ──
async function toggleDevice(d) {
  if (isSelected(d.id)) {
    removeDevice(d.id)
  } else {
    if (atLimit.value) return
    await loadMetricsFor(d.id)
    const first = (metricsByDevice[d.id] || [])[0]
    if (!first) return  // 没参数也加不了
    selectedDevices.value = [...selectedDevices.value, { deviceId: d.id, metric: first.param_code }]
    await Promise.all([loadLatestFor(d.id), loadHistoryFor(d.id, first.param_code)])
  }
}
function removeDevice(deviceId) {
  selectedDevices.value = selectedDevices.value.filter(e => e.deviceId !== deviceId)
}
async function setMetric(entry, code) {
  if (entry.metric === code) return
  entry.metric = code
  selectedDevices.value = [...selectedDevices.value]  // trigger reactivity
  await loadHistoryFor(entry.deviceId, code)
}

function currentValue(entry) {
  return latestByDevice[entry.deviceId]?.[entry.metric]?.value
}
function currentUnit(entry) {
  return latestByDevice[entry.deviceId]?.[entry.metric]?.unit
    || (metricsByDevice[entry.deviceId] || []).find(m => m.param_code === entry.metric)?.unit
    || ''
}
function currentStatus(entry) {
  return latestByDevice[entry.deviceId]?.[entry.metric]?.status || 'unknown'
}
function formatVal(v) {
  if (v == null) return '—'
  if (typeof v !== 'number') return String(v)
  return Math.abs(v) >= 100 ? v.toFixed(1) : v.toFixed(2)
}

// ── lifecycle ──
async function refreshAllSelected() {
  for (const e of selectedDevices.value) {
    if (!metricsByDevice[e.deviceId]) await loadMetricsFor(e.deviceId)
    await loadLatestFor(e.deviceId)
    if (!historyOptions[`${e.deviceId}|${e.metric}`]) {
      await loadHistoryFor(e.deviceId, e.metric)
    }
  }
}

watch(selectedDevices, () => saveConfig(), { deep: true })

// 切换 scope (project / area) 时: 清缓存, 重新加载配置 + 数据
watch(() => `${props.projectId}|${props.areaId || ''}`, async () => {
  for (const k of Object.keys(metricsByDevice)) delete metricsByDevice[k]
  for (const k of Object.keys(latestByDevice)) delete latestByDevice[k]
  for (const k of Object.keys(historyOptions)) delete historyOptions[k]
  await loadAllDevices()
  loadConfig()
  pruneStaleSelections()
  await refreshAllSelected()
}, { immediate: true })

// 关闭 picker
function onDocClick(e) {
  if (!pickerOpen.value) return
  if (!e.target.closest('.ortp-picker-wrap')) pickerOpen.value = false
}

onMounted(() => {
  document.addEventListener('click', onDocClick)
  pollTimer = setInterval(() => {
    for (const e of selectedDevices.value) loadLatestFor(e.deviceId)
  }, 5000)
  historyTimer = setInterval(() => {
    for (const e of selectedDevices.value) loadHistoryFor(e.deviceId, e.metric)
  }, 60000)
})
onUnmounted(() => {
  document.removeEventListener('click', onDocClick)
  if (pollTimer) clearInterval(pollTimer)
  if (historyTimer) clearInterval(historyTimer)
})
</script>

<style scoped>
.ortp {
  display: flex; flex-direction: column; gap: 8px;
}
.ortp-head {
  display: flex; align-items: center; gap: 8px;
}
.ortp-title {
  margin: 0;
  font-size: 13px; color: #e5e7eb; font-weight: 600; letter-spacing: 1px;
  flex-shrink: 0;
}
.ortp-scope-tag {
  font-size: 9px; color: #06b6d4;
  padding: 1px 5px; border-radius: 3px;
  background: rgba(6,182,212,0.15);
  letter-spacing: 0.5px;
}
.ortp-picker-wrap {
  position: relative;
  margin-left: auto;
}
.ortp-picker-btn {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 4px 10px;
  background: rgba(255,255,255,0.05);
  border: 1px solid rgba(255,255,255,0.10);
  border-radius: 6px;
  color: #cbd5e1;
  font-size: 11px; cursor: pointer;
  font-family: inherit;
  transition: all 0.15s;
}
.ortp-picker-btn:hover { background: rgba(6,182,212,0.10); color: #06b6d4; border-color: rgba(6,182,212,0.3); }
.ortp-picker-btn .rotated { transform: rotate(180deg); }
.ortp-picker-panel {
  position: absolute;
  top: calc(100% + 4px); right: 0;
  width: 240px;
  background: rgba(15,20,36,0.97);
  backdrop-filter: blur(14px);
  border: 1px solid rgba(6,182,212,0.4);
  border-radius: 8px;
  box-shadow: 0 12px 32px rgba(0,0,0,0.6);
  z-index: 100;
  overflow: hidden;
}
.ortp-picker-search {
  display: flex; align-items: center; gap: 4px;
  padding: 6px 10px;
  border-bottom: 1px solid rgba(255,255,255,0.06);
  color: #94a3b8;
}
.ortp-picker-search input {
  flex: 1;
  background: none; border: none; outline: none;
  color: #e5e7eb; font-size: 11px;
  font-family: inherit;
}
.ortp-picker-list {
  max-height: 240px; overflow-y: auto;
}
.ortp-picker-item {
  display: flex; align-items: center; gap: 6px;
  padding: 5px 10px;
  font-size: 11px; color: #cbd5e1;
  cursor: pointer;
  border-bottom: 1px solid rgba(255,255,255,0.04);
  transition: background 0.12s;
}
.ortp-picker-item:hover { background: rgba(6,182,212,0.10); }
.ortp-picker-item.disabled { opacity: 0.4; cursor: not-allowed; }
.ortp-picker-item input[type="checkbox"] {
  margin: 0; cursor: pointer;
  accent-color: #06b6d4;
}
.ortp-picker-item.disabled input { cursor: not-allowed; }
.ortp-pi-name { flex: 1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.ortp-pi-type {
  font-size: 9px; color: #64748b;
  padding: 0 4px; border-radius: 3px;
  background: rgba(255,255,255,0.04);
}
.ortp-picker-empty {
  padding: 16px 12px; text-align: center;
  color: #64748b; font-size: 11px; font-style: italic;
}
.ortp-pop-enter-active, .ortp-pop-leave-active { transition: opacity 0.15s, transform 0.15s; }
.ortp-pop-enter-from, .ortp-pop-leave-to { opacity: 0; transform: translateY(-4px); }

.ortp-empty {
  display: flex; flex-direction: column; align-items: center; gap: 6px;
  padding: 24px 12px;
  color: #64748b; font-size: 11px;
  background: rgba(255,255,255,0.02);
  border: 1px dashed rgba(255,255,255,0.08);
  border-radius: 8px;
}
.ortp-empty svg { color: #475569; }

/* 2x2 grid */
.ortp-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}
.ortp-cell {
  display: flex; flex-direction: column;
  padding: 8px 10px;
  background: rgba(255,255,255,0.03);
  border: 1px solid rgba(255,255,255,0.08);
  border-radius: 8px;
  min-height: 130px;
}
.ortp-w-head {
  display: flex; align-items: center; gap: 4px;
  margin-bottom: 4px;
}
.ortp-w-name {
  flex: 1;
  font-size: 11px; color: #cbd5e1; font-weight: 600;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.ortp-w-rm {
  background: none; border: none; color: #475569; cursor: pointer;
  padding: 2px; line-height: 1;
  transition: color 0.15s;
}
.ortp-w-rm:hover { color: #ef4444; }
.ortp-w-metrics {
  display: flex; flex-wrap: wrap; gap: 3px;
  margin-bottom: 4px;
}
.ortp-w-mchip {
  background: rgba(255,255,255,0.04);
  border: 1px solid rgba(255,255,255,0.08);
  color: #94a3b8;
  padding: 1px 6px;
  border-radius: 3px;
  font-size: 9px; cursor: pointer;
  font-family: inherit;
  transition: all 0.15s;
  white-space: nowrap;
}
.ortp-w-mchip:hover { background: rgba(6,182,212,0.10); color: #06b6d4; }
.ortp-w-mchip.active {
  background: rgba(6,182,212,0.20);
  color: #06b6d4;
  border-color: rgba(6,182,212,0.45);
}
.ortp-w-body {
  flex: 1 1 auto;
  display: flex; flex-direction: column;
  gap: 2px;
  min-height: 0;
}
.ortp-w-val {
  display: flex; align-items: baseline; gap: 4px;
  flex-shrink: 0;
}
.ortp-w-num {
  font-size: 18px; font-weight: 700;
  font-family: 'JetBrains Mono', 'Consolas', monospace;
  color: #e5e7eb;
}
.ortp-w-unit { font-size: 9px; color: #64748b; }
.ortp-w-val.status-green   .ortp-w-num { color: #22c55e; }
.ortp-w-val.status-yellow  .ortp-w-num { color: #eab308; }
.ortp-w-val.status-red     .ortp-w-num { color: #ef4444; animation: ortp-blink 1.2s ease-in-out infinite; }
@keyframes ortp-blink { 0%,100% { opacity: 1; } 50% { opacity: 0.55; } }
.ortp-w-chart {
  flex: 1 1 auto;
  width: 100%;
  min-height: 50px;
  height: 60px;
}
.ortp-w-loading {
  flex: 1 1 auto;
  display: flex; align-items: center; justify-content: center;
  color: #475569; font-size: 10px;
}
</style>

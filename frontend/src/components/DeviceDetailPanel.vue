<!--
  S7.B 通用设备详情面板 (2026-05-13)
  3 tab: 实时遥测数字盘 / 历史时序图 / 设备级告警
  集成 props.deviceId 即可独立工作; 5s polling latest

  触发集成 (S7.C):
    - TopologyView.vue 单击节点 → 弹右侧 panel
    - IndoorView.vue 单击 marker → 右栏切 tab
    - OverviewScreen 地图 marker 单击 → modal
-->
<template>
  <div class="device-detail-panel" v-if="deviceId">
    <header class="ddp-head">
      <div class="ddp-head-left">
        <span class="ddp-name">{{ deviceInfo?.name || `设备 #${deviceId}` }}</span>
        <span class="ddp-type" v-if="deviceInfo?.type">{{ deviceInfo.type }}</span>
        <span v-if="deviceInfo" class="ddp-status-dot"
              :class="`dot-${deviceInfo.is_online ? 'online' : 'offline'}`"
              :title="deviceInfo.is_online ? '在线' : '离线'"></span>
      </div>
      <div class="ddp-head-right">
        <span v-if="lastUpdatedText" class="ddp-update">{{ lastUpdatedText }}</span>
        <button class="ddp-link" @click="copyShareLink" :title="copyTip">
          <Link2 :size="13" />
        </button>
        <button v-if="canClose" class="ddp-close" @click="$emit('close')" title="关闭">
          <X :size="14" />
        </button>
      </div>
    </header>

    <nav class="ddp-tabs">
      <button v-for="t in TABS" :key="t.k" class="ddp-tab"
              :class="{ active: activeTab === t.k }"
              @click="activeTab = t.k">
        {{ t.label }}
        <span v-if="t.k === 'alarms' && alarmCount > 0" class="ddp-tab-badge">{{ alarmCount }}</span>
      </button>
    </nav>

    <!-- TAB: 实时 -->
    <section v-show="activeTab === 'realtime'" class="ddp-body">
      <div v-if="metricsLoading" class="ddp-state">加载中…</div>
      <div v-else-if="!metrics.length" class="ddp-state">暂无可用参数</div>
      <template v-else>
        <div class="ddp-realtime-grid">
          <div v-for="m in metrics" :key="m.param_code" class="ddp-card"
               :class="`status-${latestMap[m.param_code]?.status || 'unknown'}`">
            <div class="ddp-card-name">{{ m.param_name }}</div>
            <div class="ddp-card-value">
              <span class="ddp-card-num">{{ formatValue(latestMap[m.param_code]?.value) }}</span>
              <span class="ddp-card-unit" v-if="m.unit">{{ m.unit }}</span>
            </div>
            <div class="ddp-card-thresh" v-if="m.health_default_thresholds?.greenMin != null">
              正常 {{ m.health_default_thresholds.greenMin }} ~ {{ m.health_default_thresholds.greenMax }}
            </div>
          </div>
        </div>
        <div v-if="metricsSource === 'fallback'" class="ddp-fallback-tip">
          ⚠ 该产品类型未绑定驱动版本, 当前为通用参数模板。去「系统管理 → 产品类型库」配置驱动后可见真实参数。
        </div>
      </template>
    </section>

    <!-- TAB: 历史 (v-if 而非 v-show: 切过来才挂 N 张 ECharts, marker 点击瞬间不付出该开销) -->
    <section v-if="activeTab === 'history'" class="ddp-body">
      <div v-if="!metrics.length" class="ddp-state">暂无可用参数</div>
      <template v-else>
        <div class="ddp-history-toolbar">
          <!-- 单图模式: 显示 metric 选择 chips; 堆叠模式下隐藏 (每个指标都画一张) -->
          <div v-if="!stackedHistory" class="ddp-history-metrics">
            <button v-for="m in metrics" :key="m.param_code"
                    class="ddp-mchip" :class="{ active: selectedMetric === m.param_code }"
                    @click="selectedMetric = m.param_code">
              {{ m.param_name }}
            </button>
          </div>
          <div class="ddp-history-range">
            <button v-for="r in HOURS_OPTIONS" :key="r.h"
                    class="ddp-rchip" :class="{ active: historyHours === r.h }"
                    @click="historyHours = r.h">{{ r.label }}</button>
          </div>
        </div>
        <!-- 堆叠模式: 每个指标一张图 (室内楼层右栏用), 共享上方时间范围 -->
        <template v-if="stackedHistory">
          <div v-for="m in metrics" :key="m.param_code" class="ddp-stack-item">
            <div class="ddp-stack-head">
              <span class="ddp-stack-name">{{ m.param_name }}</span>
              <span v-if="m.unit" class="ddp-stack-unit">{{ m.unit }}</span>
            </div>
            <div class="ddp-chart-wrap ddp-chart-wrap-stack">
              <VChart v-if="historyOptionMap[m.param_code]"
                      :option="historyOptionMap[m.param_code]" :autoresize="true" class="ddp-chart" />
              <div v-else class="ddp-state">{{ historyLoadingMap[m.param_code] ? '加载中…' : '无数据' }}</div>
            </div>
          </div>
        </template>
        <!-- 单图模式 (现有行为: 拓扑 / 跨视图浮层用) -->
        <div v-else class="ddp-chart-wrap">
          <VChart v-if="historyOption" :option="historyOption" :autoresize="true" class="ddp-chart" />
          <div v-else-if="historyLoading" class="ddp-state">加载中…</div>
          <div v-else class="ddp-state">无数据</div>
        </div>
      </template>
    </section>

    <!-- TAB: 告警 (v-if 同理, 减少首屏 DOM) -->
    <section v-if="activeTab === 'alarms'" class="ddp-body">
      <div v-if="alarmsLoading" class="ddp-state">加载中…</div>
      <div v-else-if="!alarms.length" class="ddp-state ddp-state-ok">该设备无活跃告警 ✓</div>
      <ul v-else class="ddp-alarm-list">
        <li v-for="a in alarms" :key="a.id" class="ddp-alarm-item"
            :class="`level-${(a.level || 'medium').toLowerCase()}`">
          <div class="ddp-alarm-row">
            <span class="ddp-alarm-level">{{ levelLabel(a.level) }}</span>
            <span class="ddp-alarm-time">{{ formatTime(a.created_at) }}</span>
          </div>
          <div class="ddp-alarm-name">{{ a.alarm_type || '未分类' }}</div>
          <div class="ddp-alarm-desc" v-if="a.description">{{ a.description }}</div>
          <div class="ddp-alarm-actions">
            <button class="ddp-btn-handle" @click="handleAlarm(a)"
                    title="处置占位 — 等大屏处置 API 落地后接入">处置</button>
          </div>
        </li>
      </ul>
    </section>

    <!-- 跨视图跳转 (S7.D 接入) -->
    <footer class="ddp-foot" v-if="!compact && showJump">
      <button class="ddp-jump" @click="$emit('jump', { target: 'map' })" title="在地图查看">📍 地图</button>
      <button class="ddp-jump" @click="$emit('jump', { target: 'topology' })" title="在拓扑查看">🔀 拓扑</button>
      <button class="ddp-jump" @click="$emit('jump', { target: 'indoor' })" title="在室内查看">🏢 室内</button>
    </footer>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { X, Link2 } from 'lucide-vue-next'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, MarkAreaComponent, MarkLineComponent } from 'echarts/components'
import VChart from 'vue-echarts'
import { api } from '../api'

use([CanvasRenderer, LineChart, GridComponent, TooltipComponent, MarkAreaComponent, MarkLineComponent])

const props = defineProps({
  deviceId: { type: Number, required: true },
  device: { type: Object, default: null },   // 可选: 父级直接传 device 信息避免重复 fetch
  compact: { type: Boolean, default: false },
  canClose: { type: Boolean, default: true },
  showJump: { type: Boolean, default: false },  // 5.13 用户撤销跨视图跳转 tab, 默认关
  // 5.13 室内楼层右栏专用: 历史 tab 不再选单个指标, 把所有指标各自画一张图, 共用上方时间范围
  stackedHistory: { type: Boolean, default: false },
})
const emit = defineEmits(['close', 'jump'])

const TABS = [
  { k: 'realtime', label: '实时' },
  { k: 'history',  label: '历史' },
  { k: 'alarms',   label: '告警' },
]
const HOURS_OPTIONS = [
  { h: 1,   label: '1h' },
  { h: 6,   label: '6h' },
  { h: 24,  label: '24h' },
  { h: 168, label: '7d' },
]

const activeTab = ref('realtime')
const deviceInfo = ref(props.device)
const metrics = ref([])
const metricsSource = ref('driver')
const metricsLoading = ref(false)
const latestMap = ref({})
const lastUpdated = ref(null)
const selectedMetric = ref('')
const historyHours = ref(24)
const historyData = ref(null)
const historyLoading = ref(false)
// 5.13 堆叠模式数据: { param_code -> history } / { param_code -> bool loading }
const historyMap = ref({})
const historyLoadingMap = ref({})
const alarms = ref([])
const alarmsLoading = ref(false)

let pollTimer = null

async function loadMetrics() {
  if (!props.deviceId) return
  metricsLoading.value = true
  try {
    const res = await api.get(`/api/devices/${props.deviceId}/telemetry/metrics`)
    metrics.value = res.metrics || []
    metricsSource.value = res.source || 'driver'
    if (metrics.value.length && !selectedMetric.value) {
      selectedMetric.value = metrics.value[0].param_code
    }
    if (!deviceInfo.value && res.device_name) {
      deviceInfo.value = { id: props.deviceId, name: res.device_name }
    }
  } catch (e) {
    metrics.value = []
  } finally {
    metricsLoading.value = false
  }
}

async function loadLatest() {
  if (!props.deviceId || !metrics.value.length) return
  try {
    const res = await api.get(`/api/devices/${props.deviceId}/telemetry/latest`)
    latestMap.value = res.metrics || {}
    lastUpdated.value = res.ts ? new Date(res.ts) : new Date()
  } catch (e) { /* keep stale */ }
}

async function loadHistory() {
  if (!props.deviceId || !selectedMetric.value) { historyData.value = null; return }
  historyLoading.value = true
  try {
    const agg = historyHours.value > 24 ? '1h' : '1m'
    const res = await api.get(`/api/devices/${props.deviceId}/telemetry/history?metric=${selectedMetric.value}&hours=${historyHours.value}&agg=${agg}`)
    historyData.value = res
  } catch (e) {
    historyData.value = null
  } finally {
    historyLoading.value = false
  }
}

// 5.13 堆叠模式: 并发拉所有 metric 历史; 时间范围切换时整体重拉
// 数据收齐后一次性 commit 到 ref, 避免 N 次增量赋值触发 N 次 ECharts setOption
async function loadHistoryAll() {
  if (!props.deviceId || !metrics.value.length) return
  const agg = historyHours.value > 24 ? '1h' : '1m'
  const hours = historyHours.value
  const devId = props.deviceId
  const loadingInit = {}
  for (const m of metrics.value) loadingInit[m.param_code] = true
  historyLoadingMap.value = loadingInit
  const results = await Promise.all(metrics.value.map(async (m) => {
    try {
      const res = await api.get(`/api/devices/${devId}/telemetry/history?metric=${m.param_code}&hours=${hours}&agg=${agg}`)
      return [m.param_code, res]
    } catch (_) {
      return [m.param_code, null]
    }
  }))
  // 设备已切走 → 丢弃结果
  if (devId !== props.deviceId) return
  const newMap = { ...historyMap.value }
  const newLoading = {}
  for (const [code, res] of results) {
    newMap[code] = res
    newLoading[code] = false
  }
  historyMap.value = newMap
  historyLoadingMap.value = newLoading
}

async function loadAlarms() {
  if (!props.deviceId) return
  alarmsLoading.value = true
  try {
    const res = await api.get(`/api/alarms?device_id=${props.deviceId}&real_time=1&page_size=50`)
    alarms.value = res?.items || []
  } catch (e) {
    alarms.value = []
  } finally {
    alarmsLoading.value = false
  }
}

const alarmCount = computed(() =>
  alarms.value.filter(a => a.status === 'pending' || !a.status).length
)

const lastUpdatedText = computed(() => {
  if (!lastUpdated.value) return ''
  const ago = Math.max(0, Math.floor((Date.now() - lastUpdated.value.getTime()) / 1000))
  if (ago < 60) return `更新于 ${ago}s 前`
  if (ago < 3600) return `更新于 ${Math.floor(ago/60)}min 前`
  return lastUpdated.value.toLocaleString()
})

function formatValue(v) {
  if (v == null) return '—'
  if (typeof v !== 'number') return String(v)
  return Math.abs(v) >= 100 ? v.toFixed(1) : v.toFixed(2)
}
function formatTime(s) {
  if (!s) return ''
  try { return new Date(s).toLocaleString() } catch { return s }
}
function levelLabel(lvl) {
  const m = { critical: '严重', high: '紧急', major: '紧急', medium: '重要', minor: '次要', low: '提示', warning: '提示' }
  return m[(lvl || '').toLowerCase()] || lvl || '—'
}
function handleAlarm(a) {
  alert(`处置占位: 告警 #${a.id} (${a.alarm_type})\n等大屏处置 API 落地后接入二次确认弹窗 + 操作审计.`)
}

// S7.D 复制可分享 URL: 当前页面 URL 加 / 替换 ?device_id=X
const copyTip = ref('复制可分享链接')
function _buildShareUrl() {
  const u = new URL(window.location.href)
  u.searchParams.set('device_id', String(props.deviceId))
  return u.toString()
}
async function copyShareLink() {
  const url = _buildShareUrl()
  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(url)
    } else {
      const ta = document.createElement('textarea')
      ta.value = url; ta.style.position = 'fixed'; ta.style.opacity = '0'
      document.body.appendChild(ta); ta.select()
      document.execCommand('copy')
      document.body.removeChild(ta)
    }
    copyTip.value = '✓ 已复制'
    setTimeout(() => { copyTip.value = '复制可分享链接' }, 2000)
  } catch (e) {
    copyTip.value = '复制失败 — 请手动: ' + url
  }
}

function _buildHistoryOption(d) {
  if (!d || !d.series || !d.series.length) return null
  const th = d.thresholds || {}
  const markAreas = []
  if (th.greenMin != null && th.greenMax != null) {
    markAreas.push([
      { yAxis: th.greenMin, itemStyle: { color: 'rgba(34,197,94,0.12)' } },
      { yAxis: th.greenMax }
    ])
  }
  if (th.yellowMin != null && th.greenMin != null && th.yellowMin < th.greenMin) {
    markAreas.push([
      { yAxis: th.yellowMin, itemStyle: { color: 'rgba(234,179,8,0.12)' } },
      { yAxis: th.greenMin }
    ])
  }
  if (th.greenMax != null && th.yellowMax != null && th.yellowMax > th.greenMax) {
    markAreas.push([
      { yAxis: th.greenMax, itemStyle: { color: 'rgba(234,179,8,0.12)' } },
      { yAxis: th.yellowMax }
    ])
  }
  return {
    grid: { top: 18, right: 14, bottom: 28, left: 46 },
    xAxis: {
      type: 'time',
      axisLabel: { color: '#94a3b8', fontSize: 10, hideOverlap: true },
      axisLine: { lineStyle: { color: 'rgba(255,255,255,0.1)' } },
    },
    yAxis: {
      type: 'value',
      axisLabel: { color: '#94a3b8', fontSize: 10 },
      splitLine: { lineStyle: { color: 'rgba(255,255,255,0.05)' } },
    },
    tooltip: {
      trigger: 'axis',
      backgroundColor: 'rgba(15,20,36,0.96)',
      borderColor: 'rgba(168,85,247,0.4)',
      textStyle: { color: '#e5e7eb' },
      formatter: (p) => {
        if (!p?.length) return ''
        const item = p[0]
        const t = new Date(item.data[0]).toLocaleString()
        return `${t}<br>${d.param_name || d.metric}: <b>${formatValue(item.data[1])}</b> ${d.unit || ''}`
      },
    },
    series: [{
      type: 'line', smooth: true, showSymbol: false,
      data: d.series,
      lineStyle: { color: '#06b6d4', width: 2 },
      areaStyle: { color: 'rgba(6,182,212,0.12)' },
      markArea: markAreas.length ? { data: markAreas, silent: true } : undefined,
    }],
  }
}

const historyOption = computed(() => _buildHistoryOption(historyData.value))

// 5.13 堆叠模式: 每个 metric 一份 option (key 是 param_code)
const historyOptionMap = computed(() => {
  const out = {}
  for (const m of metrics.value) {
    const d = historyMap.value[m.param_code]
    if (!d) continue
    const opt = _buildHistoryOption(d)
    if (opt) out[m.param_code] = opt
  }
  return out
})

watch(() => props.deviceId, async (id) => {
  latestMap.value = {}
  metrics.value = []
  alarms.value = []
  historyData.value = null
  historyMap.value = {}
  historyLoadingMap.value = {}
  selectedMetric.value = ''
  activeTab.value = 'realtime'
  deviceInfo.value = props.device
  if (!id) return
  await loadMetrics()
  // 5.13: marker 点击只拉 realtime 用的 latest + 告警 count 用的 alarms; history 留到用户切 tab 才拉
  // 避免 marker 点击瞬间触发 N 路并发 history + N 个 ECharts mount, 卡顿肉眼可见
  Promise.all([loadLatest(), loadAlarms()])
  // 单图模式 (非室内右栏) 仍保留首次预拉, 因为只 1 张图代价不大
  if (!props.stackedHistory && selectedMetric.value) loadHistory()
}, { immediate: true })

watch([selectedMetric, historyHours], () => {
  if (props.stackedHistory) {
    // 堆叠模式忽略 selectedMetric 变化 (UI 不显示 chip), 仅时间范围触发全量重拉
    if (activeTab.value === 'history') loadHistoryAll()
  } else if (activeTab.value === 'history' || selectedMetric.value) {
    loadHistory()
  }
})

// 切到历史 tab 时, 若堆叠模式且尚未加载, 触发一次
watch(activeTab, (t) => {
  if (t !== 'history') return
  if (props.stackedHistory && Object.keys(historyMap.value).length === 0 && metrics.value.length) {
    loadHistoryAll()
  }
})

onMounted(() => {
  pollTimer = setInterval(() => {
    if (props.deviceId && activeTab.value === 'realtime') loadLatest()
  }, 5000)
})
onUnmounted(() => {
  if (pollTimer) clearInterval(pollTimer)
})
</script>

<style scoped>
.device-detail-panel {
  display: flex; flex-direction: column;
  background: rgba(15, 20, 36, 0.96);
  backdrop-filter: blur(14px);
  border: 1px solid rgba(6,182,212,0.22);
  border-radius: 12px;
  box-shadow: 0 12px 40px rgba(0,0,0,0.6);
  color: #e5e7eb;
  overflow: hidden;
  font-size: 12px;
}

.ddp-head {
  display: flex; align-items: center; justify-content: space-between;
  padding: 10px 14px;
  background: linear-gradient(90deg, rgba(6,182,212,0.10), rgba(168,85,247,0.06));
  border-bottom: 1px solid rgba(255,255,255,0.06);
  flex-shrink: 0;
}
.ddp-head-left { display: flex; align-items: center; gap: 8px; min-width: 0; }
.ddp-name { font-weight: 700; font-size: 13px; color: #e5e7eb; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 180px; }
.ddp-type {
  font-size: 10px; color: #94a3b8;
  padding: 1px 6px; border-radius: 3px;
  background: rgba(255,255,255,0.05);
}
.ddp-status-dot {
  width: 7px; height: 7px; border-radius: 50%;
  flex-shrink: 0;
}
.ddp-status-dot.dot-online  { background: #22c55e; box-shadow: 0 0 6px #22c55e; }
.ddp-status-dot.dot-offline { background: #94a3b8; }
.ddp-head-right { display: flex; align-items: center; gap: 6px; }
.ddp-update { font-size: 10px; color: #64748b; }
.ddp-close, .ddp-link {
  background: none; border: none; color: #94a3b8;
  cursor: pointer; padding: 2px; line-height: 1;
  transition: color 0.15s;
}
.ddp-close:hover, .ddp-link:hover { color: #06b6d4; }

.ddp-tabs {
  display: flex; gap: 0;
  background: rgba(0,0,0,0.18);
  flex-shrink: 0;
}
.ddp-tab {
  flex: 1;
  background: none; border: none;
  padding: 8px 10px;
  color: #94a3b8; font-size: 12px; cursor: pointer;
  border-bottom: 2px solid transparent;
  transition: all 0.15s;
  font-family: inherit;
  position: relative;
}
.ddp-tab:hover { color: #cbd5e1; background: rgba(255,255,255,0.03); }
.ddp-tab.active {
  color: #06b6d4;
  border-bottom-color: #06b6d4;
  background: rgba(6,182,212,0.06);
}
.ddp-tab-badge {
  display: inline-block; min-width: 16px;
  margin-left: 4px;
  padding: 0 5px;
  background: #ef4444;
  color: #fff; font-size: 10px; font-weight: 700;
  border-radius: 8px; line-height: 14px;
}

.ddp-body {
  flex: 1 1 auto;
  overflow: auto;
  padding: 12px;
  min-height: 0;
}
.ddp-state {
  padding: 32px 12px;
  text-align: center;
  color: #64748b;
  font-size: 12px;
}
.ddp-state-ok { color: #22c55e; }

/* === 实时数字盘 === */
.ddp-realtime-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 8px;
}
.ddp-card {
  padding: 10px 12px;
  background: rgba(255,255,255,0.03);
  border: 1px solid rgba(255,255,255,0.08);
  border-radius: 8px;
  position: relative;
  transition: all 0.2s;
}
.ddp-card.status-green   { border-color: rgba(34,197,94,0.45); box-shadow: 0 0 12px rgba(34,197,94,0.15); }
.ddp-card.status-yellow  { border-color: rgba(234,179,8,0.55); box-shadow: 0 0 12px rgba(234,179,8,0.20); }
.ddp-card.status-red     { border-color: rgba(239,68,68,0.6);  box-shadow: 0 0 14px rgba(239,68,68,0.25); animation: ddp-card-pulse 1.4s ease-in-out infinite; }
.ddp-card.status-unknown { border-color: rgba(148,163,184,0.25); }
@keyframes ddp-card-pulse {
  0%, 100% { box-shadow: 0 0 14px rgba(239,68,68,0.25); }
  50%      { box-shadow: 0 0 22px rgba(239,68,68,0.50); }
}
.ddp-card-name {
  font-size: 11px;
  color: #94a3b8;
  margin-bottom: 4px;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.ddp-card-value {
  display: flex; align-items: baseline; gap: 4px;
}
.ddp-card-num {
  font-size: 22px;
  font-weight: 700;
  font-family: 'JetBrains Mono', 'Consolas', monospace;
  color: #e5e7eb;
}
.ddp-card.status-green   .ddp-card-num { color: #22c55e; }
.ddp-card.status-yellow  .ddp-card-num { color: #eab308; }
.ddp-card.status-red     .ddp-card-num { color: #ef4444; }
.ddp-card-unit {
  font-size: 11px; color: #64748b;
}
.ddp-card-thresh {
  margin-top: 4px;
  font-size: 9px; color: #475569;
  font-family: 'JetBrains Mono', 'Consolas', monospace;
}
.ddp-fallback-tip {
  margin-top: 10px;
  padding: 8px 10px;
  background: rgba(234,179,8,0.10);
  border: 1px dashed rgba(234,179,8,0.4);
  border-radius: 6px;
  font-size: 11px;
  color: #fbbf24;
  line-height: 1.5;
}

/* === 历史趋势 === */
.ddp-history-toolbar {
  display: flex; flex-direction: column; gap: 6px;
  margin-bottom: 8px;
}
.ddp-history-metrics, .ddp-history-range {
  display: flex; flex-wrap: wrap; gap: 4px;
}
.ddp-mchip, .ddp-rchip {
  background: rgba(255,255,255,0.04);
  border: 1px solid rgba(255,255,255,0.08);
  color: #94a3b8;
  padding: 3px 8px;
  border-radius: 4px;
  font-size: 11px;
  cursor: pointer;
  transition: all 0.15s;
  font-family: inherit;
}
.ddp-mchip:hover, .ddp-rchip:hover {
  background: rgba(6,182,212,0.10); color: #06b6d4;
}
.ddp-mchip.active, .ddp-rchip.active {
  background: rgba(6,182,212,0.20);
  color: #06b6d4;
  border-color: rgba(6,182,212,0.5);
}
.ddp-chart-wrap {
  height: 220px;
  position: relative;
}
.ddp-chart {
  width: 100%; height: 100%;
}

/* 5.13 堆叠模式: 每个 metric 一个 item, 共享上方时间范围 toolbar */
.ddp-stack-item {
  margin-top: 10px;
  background: rgba(255,255,255,0.025);
  border: 1px solid rgba(255,255,255,0.06);
  border-radius: 6px;
  padding: 8px 10px 4px;
}
.ddp-stack-head {
  display: flex; align-items: baseline; gap: 6px;
  margin-bottom: 2px;
}
.ddp-stack-name {
  font-size: 12px; font-weight: 600; color: #cbd5e1;
}
.ddp-stack-unit {
  font-size: 10px; color: #64748b;
}
.ddp-chart-wrap-stack {
  height: 160px;
}

/* === 告警列表 === */
.ddp-alarm-list {
  list-style: none; padding: 0; margin: 0;
  display: flex; flex-direction: column; gap: 6px;
}
.ddp-alarm-item {
  padding: 8px 10px;
  background: rgba(255,255,255,0.03);
  border-left: 3px solid rgba(148,163,184,0.4);
  border-radius: 4px;
}
.ddp-alarm-item.level-critical { border-left-color: #ef4444; background: rgba(239,68,68,0.08); }
.ddp-alarm-item.level-high, .ddp-alarm-item.level-major     { border-left-color: #f97316; background: rgba(249,115,22,0.06); }
.ddp-alarm-item.level-medium, .ddp-alarm-item.level-minor   { border-left-color: #eab308; }
.ddp-alarm-item.level-low,    .ddp-alarm-item.level-warning { border-left-color: #06b6d4; }
.ddp-alarm-row {
  display: flex; align-items: center; justify-content: space-between;
  font-size: 11px;
}
.ddp-alarm-level { color: #cbd5e1; font-weight: 600; }
.ddp-alarm-time { color: #64748b; font-family: monospace; font-size: 10px; }
.ddp-alarm-name {
  margin-top: 4px;
  font-size: 12px; font-weight: 500; color: #e5e7eb;
}
.ddp-alarm-desc {
  margin-top: 2px;
  font-size: 11px; color: #94a3b8;
  line-height: 1.4;
}
.ddp-alarm-actions {
  margin-top: 6px;
  text-align: right;
}
.ddp-btn-handle {
  background: rgba(6,182,212,0.15);
  border: 1px solid rgba(6,182,212,0.4);
  color: #06b6d4;
  padding: 3px 10px;
  font-size: 11px;
  border-radius: 4px;
  cursor: pointer;
  font-family: inherit;
  transition: all 0.15s;
}
.ddp-btn-handle:hover {
  background: rgba(6,182,212,0.25);
}

/* === 跨视图跳转 === */
.ddp-foot {
  display: flex; gap: 6px;
  padding: 8px 12px;
  background: rgba(0,0,0,0.18);
  border-top: 1px solid rgba(255,255,255,0.05);
  flex-shrink: 0;
}
.ddp-jump {
  flex: 1;
  background: rgba(255,255,255,0.04);
  border: 1px solid rgba(255,255,255,0.08);
  color: #cbd5e1;
  padding: 6px 8px;
  font-size: 11px;
  border-radius: 5px;
  cursor: pointer;
  font-family: inherit;
  transition: all 0.15s;
}
.ddp-jump:hover {
  background: rgba(6,182,212,0.10);
  color: #06b6d4;
  border-color: rgba(6,182,212,0.3);
}
</style>

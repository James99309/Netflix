<!-- src/views/CallRecordingsAnalysis.vue — 通话录音 · 数据分析 (巡更范式: PageLayout + 面包屑) -->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '通话录音' }, { label: '数据分析' }]" />
      <div class="an-head">
        <span class="page-title">数据分析</span>
        <span class="spacer"></span>
        <span class="period-label">统计周期</span>
        <div class="period-tabs">
          <button
            v-for="p in periodOptions"
            :key="p.key"
            class="period-tab"
            :class="{ active: period === p.key }"
            @click="setPeriod(p.key)"
          >{{ p.label }}</button>
        </div>
        <div v-if="period === 'custom'" class="custom-range">
          <input type="date" v-model="customFrom" class="ctrl" @change="loadAnalysis" />
          <span class="unit">-</span>
          <input type="date" v-model="customTo" class="ctrl" @change="loadAnalysis" />
        </div>
        <span class="period-label">系统</span>
        <NfSelect v-model="analysisSystem" :options="systemOpts" placeholder="全部" compact @update:modelValue="loadAnalysis" />
      </div>
    </template>

    <!-- 概览卡 4 张 -->
    <div class="stat-grid">
      <div class="stat-card">
        <div class="stat-icon-wrap accent"><Phone :size="20" /></div>
        <div class="stat-body">
          <div class="stat-label">总通话数</div>
          <div class="stat-value font-num">{{ stats?.count ?? '—' }}</div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon-wrap success"><Clock :size="20" /></div>
        <div class="stat-body">
          <div class="stat-label">总时长</div>
          <div class="stat-value font-num">{{ fmtDurationLong(stats?.duration_sec) }}</div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon-wrap warning"><Radio :size="20" /></div>
        <div class="stat-body">
          <div class="stat-label">活跃设备</div>
          <div class="stat-value font-num">{{ stats?.active_devices ?? '—' }}</div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon-wrap purple"><CheckCircle2 :size="20" /></div>
        <div class="stat-body">
          <div class="stat-label">平均通话时长</div>
          <div class="stat-value font-num">{{ fmtAvgDuration(stats?.avg_duration_sec) }}</div>
          <div class="stat-sub">仅统计 &gt; 0s 通话</div>
        </div>
      </div>
    </div>

    <!-- 第一行: 趋势 (2 列) + 类型饼 (1 列) + 时长 (1 列) -->
    <div class="chart-grid row-3-1-1">
      <div class="card">
        <div class="card-h">
          <span>通话趋势</span>
          <div class="chart-tabs">
            <button v-for="g in granularityOpts" :key="g.key"
                    class="mini-tab" :class="{ active: granularity === g.key }"
                    @click="granularity = g.key; loadTrend()">{{ g.label }}</button>
          </div>
        </div>
        <div class="chart-body">
          <v-chart v-if="trendOption" class="chart" :option="trendOption" autoresize />
          <div v-else class="chart-empty"><BarChart3 :size="28" /><span>暂无趋势数据</span></div>
        </div>
      </div>
      <div class="card">
        <div class="card-h"><span>通话类型分布</span></div>
        <div class="chart-body">
          <v-chart v-if="distributionOption" class="chart" :option="distributionOption" autoresize />
          <div v-else class="chart-empty"><PieChartIcon :size="28" /><span>暂无类型数据</span></div>
        </div>
      </div>
      <div class="card">
        <div class="card-h">
          <span>通话时长分布</span>
          <div class="chart-tabs">
            <button class="mini-tab" :class="{ active: durationMode === 'count' }" @click="durationMode = 'count'">数量</button>
            <button class="mini-tab" :class="{ active: durationMode === 'ratio' }" @click="durationMode = 'ratio'">占比</button>
          </div>
        </div>
        <div class="chart-body">
          <v-chart v-if="durationOption" class="chart" :option="durationOption" autoresize />
          <div v-else class="chart-empty"><BarChart3 :size="28" /><span>暂无时长数据</span></div>
        </div>
      </div>
    </div>

    <!-- 第二行: 设备 TOP10 + 人员 TOP10 -->
    <div class="chart-grid two-col">
      <div class="card">
        <div class="card-h">
          <span>设备 TOP10</span>
          <div class="chart-tabs">
            <button class="mini-tab" :class="{ active: topMetric === 'count' }" @click="topMetric = 'count'; loadTops()">按次数</button>
            <button class="mini-tab" :class="{ active: topMetric === 'duration' }" @click="topMetric = 'duration'; loadTops()">按时长</button>
          </div>
        </div>
        <div class="chart-body">
          <v-chart v-if="topDeviceOption" class="chart chart-tall" :option="topDeviceOption" autoresize />
          <div v-else class="chart-empty"><Radio :size="28" /><span>暂无设备数据</span></div>
        </div>
      </div>
      <div class="card">
        <div class="card-h"><span>人员 TOP10</span></div>
        <div class="chart-body">
          <v-chart v-if="topPersonOption" class="chart chart-tall" :option="topPersonOption" autoresize />
          <div v-else class="chart-empty"><Users :size="28" /><span>暂无人员数据</span></div>
        </div>
      </div>
    </div>
  </PageLayout>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, watch } from 'vue'
import { api } from '../api'
import {
  BarChart3, CheckCircle2, Clock, Mic, Phone,
  PieChart as PieChartIcon, Radio, Users,
} from 'lucide-vue-next'
import NfSelect from '../components/NfSelect.vue'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'
import { useProjectStore } from '../stores/project'

// ECharts: 复用项目已引入的 echarts@6 + vue-echarts@8 (use 幂等)
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { BarChart, LineChart, PieChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent } from 'echarts/components'
import VChart from 'vue-echarts'
use([CanvasRenderer, BarChart, LineChart, PieChart, GridComponent, TooltipComponent, LegendComponent])

const projectStore = useProjectStore()

// ───── 周期切换 ─────
const periodOptions = [
  { key: 'today',  label: '今日' },
  { key: 'week',   label: '本周' },
  { key: 'month',  label: '本月' },
  { key: 'last30', label: '近30天' },
  { key: 'custom', label: '自定义' },
]
const period = ref('today')
const customFrom = ref('')
const customTo = ref('')

function periodRange() {
  const now = new Date()
  const y = now.getFullYear(), m = now.getMonth(), d = now.getDate()
  const fmt = (dt) => `${dt.getFullYear()}-${String(dt.getMonth()+1).padStart(2,"0")}-${String(dt.getDate()).padStart(2,"0")}`
  if (period.value === 'today') {
    const t = fmt(new Date(y, m, d))
    return { from: t, to: t }
  }
  if (period.value === 'week') {
    const dow = now.getDay() || 7
    const start = new Date(y, m, d - (dow - 1))
    return { from: fmt(start), to: fmt(new Date(y, m, d)) }
  }
  if (period.value === 'month') {
    return { from: fmt(new Date(y, m, 1)), to: fmt(new Date(y, m, d)) }
  }
  if (period.value === 'last30') {
    return { from: fmt(new Date(y, m, d - 29)), to: fmt(new Date(y, m, d)) }
  }
  return { from: customFrom.value || '', to: customTo.value || '' }
}

function setPeriod(k) {
  period.value = k
  if (k !== 'custom') loadAnalysis()
  else if (customFrom.value && customTo.value) loadAnalysis()
}

// ───── 趋势粒度 / Top 指标 / 时长模式 ─────
const granularityOpts = [
  { key: 'day',   label: '日' },
  { key: 'week',  label: '周' },
  { key: 'month', label: '月' },
]
const granularity = ref('day')
const topMetric = ref('count')
const durationMode = ref('count')

// ───── 数据状态 ─────
const stats = ref(null)
const trendBuckets = ref([])
const distributionItems = ref([])
const durationBuckets = ref([])
const topDeviceItems = ref([])
const topPersonItems = ref([])
const analysisSystem = ref('')

// 系统下拉数据源 = projectStore.systems
const systemOpts = computed(() => [
  { value: '', label: '全部' },
  ...(projectStore.systems || []).map(s => ({ value: s.id, label: s.name })),
])

// ───── 工具 ─────
function fmtDurationLong(sec) {
  if (sec == null) return '—'
  const h = Math.floor(sec / 3600)
  const m = Math.floor((sec % 3600) / 60)
  const s = sec % 60
  if (h) return `${h}h${m}m`
  if (m) return `${m}m${s}s`
  return `${s}s`
}
function fmtAvgDuration(sec) {
  if (sec == null) return '—'
  if (sec >= 3600) {
    const h = Math.floor(sec / 3600)
    const m = ((sec % 3600) / 60).toFixed(1)
    return `${h}h${m}m`
  }
  if (sec >= 60) {
    const m = Math.floor(sec / 60)
    const s = (sec % 60).toFixed(1)
    return `${m}m${s}s`
  }
  return `${sec.toFixed(1)}s`
}

// ───── 加载: 分析区 ─────
function _analysisParams() {
  const { from, to } = periodRange()
  const params = new URLSearchParams()
  if (from) params.set('date_from', from)
  if (to) params.set('date_to', to)
  if (projectStore.currentProjectId) params.set('project_id', projectStore.currentProjectId)
  if (analysisSystem.value) params.set('system_id', analysisSystem.value)
  return params
}

async function loadStats() {
  try {
    stats.value = await api.get('/api/recordings/stats?' + _analysisParams().toString())
  } catch {
    stats.value = null
  }
}

async function loadTrend() {
  const params = _analysisParams()
  params.set('granularity', granularity.value)
  try {
    const res = await api.get('/api/recordings/trend?' + params.toString())
    trendBuckets.value = res.buckets || []
  } catch {
    trendBuckets.value = []
  }
}

async function loadDistribution() {
  try {
    const res = await api.get('/api/recordings/distribution?' + _analysisParams().toString())
    distributionItems.value = res.items || []
  } catch {
    distributionItems.value = []
  }
}

async function loadDurationBuckets() {
  try {
    const res = await api.get('/api/recordings/duration-buckets?' + _analysisParams().toString())
    durationBuckets.value = res.buckets || []
  } catch {
    durationBuckets.value = []
  }
}

async function loadTops() {
  const baseQS = _analysisParams()
  baseQS.set('limit', '10')
  baseQS.set('metric', topMetric.value)
  try {
    const [d, p] = await Promise.all([
      api.get(`/api/recordings/top?dim=device&${baseQS.toString()}`),
      api.get(`/api/recordings/top?dim=personnel&${baseQS.toString()}`),
    ])
    topDeviceItems.value = d.items || []
    topPersonItems.value = p.items || []
  } catch {
    topDeviceItems.value = []
    topPersonItems.value = []
  }
}

function loadAnalysis() {
  loadStats(); loadTrend(); loadDistribution(); loadDurationBuckets(); loadTops()
}

// ───── ECharts options ─────
const trendOption = computed(() => {
  if (!trendBuckets.value.length) return null
  const xs = trendBuckets.value.map(b => b.bucket)
  const counts = trendBuckets.value.map(b => b.count)
  const durations = trendBuckets.value.map(b => Math.round((b.duration_sec || 0) / 60))
  return {
    grid: { left: 8, right: 8, top: 30, bottom: 6, containLabel: true },
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    legend: { data: ['通话数', '总时长(分)'], top: 0, itemWidth: 12, itemHeight: 8, textStyle: { fontSize: 11 } },
    xAxis: {
      type: 'category', data: xs,
      axisLine: { lineStyle: { color: '#cbd5e1' } },
      axisLabel: { fontSize: 11 },
    },
    yAxis: [
      { type: 'value', name: '次数', nameTextStyle: { fontSize: 10 }, axisLine: { show: false }, axisLabel: { fontSize: 11 } },
      { type: 'value', name: '分钟', nameTextStyle: { fontSize: 10 }, position: 'right',
        axisLine: { show: false }, splitLine: { show: false }, axisLabel: { fontSize: 11 } },
    ],
    series: [
      {
        name: '通话数', type: 'bar', barMaxWidth: 18, data: counts,
        itemStyle: { borderRadius: [4, 4, 0, 0], color: '#3b82f6' },
      },
      {
        name: '总时长(分)', type: 'line', yAxisIndex: 1, data: durations, smooth: true,
        itemStyle: { color: '#10b981' }, lineStyle: { width: 2 }, symbol: 'circle', symbolSize: 5,
      },
    ],
  }
})

const distributionOption = computed(() => {
  if (!distributionItems.value.length) return null
  return {
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    legend: { bottom: 0, itemWidth: 10, itemHeight: 8, textStyle: { fontSize: 11 } },
    color: ['#3b82f6', '#10b981', '#f59e0b'],
    series: [{
      type: 'pie', radius: ['40%', '65%'], center: ['50%', '46%'],
      avoidLabelOverlap: true,
      itemStyle: { borderRadius: 4, borderColor: '#fff', borderWidth: 2 },
      label: { show: true, fontSize: 11, formatter: '{b}\n{d}%' },
      labelLine: { length: 6, length2: 6 },
      data: distributionItems.value.map(x => ({ name: x.label, value: x.count })),
    }],
  }
})

const durationOption = computed(() => {
  if (!durationBuckets.value.length) return null
  const xs = durationBuckets.value.map(b => b.label)
  const values = durationMode.value === 'ratio'
    ? durationBuckets.value.map(b => +(b.ratio * 100).toFixed(1))
    : durationBuckets.value.map(b => b.count)
  return {
    grid: { left: 6, right: 10, top: 28, bottom: 6, containLabel: true },
    tooltip: {
      trigger: 'axis', axisPointer: { type: 'shadow' },
      formatter: (params) => {
        const p = params[0]
        const b = durationBuckets.value[p.dataIndex]
        return `${b.label}<br/>${b.count} 条 (${(b.ratio * 100).toFixed(1)}%)`
      },
    },
    xAxis: {
      type: 'category', data: xs,
      axisLabel: { fontSize: 11, interval: 0, rotate: xs.length > 5 ? 25 : 0 },
    },
    yAxis: {
      type: 'value',
      axisLabel: {
        fontSize: 11,
        formatter: durationMode.value === 'ratio' ? '{value}%' : '{value}',
      },
    },
    series: [{
      type: 'bar', barMaxWidth: 28, data: values,
      itemStyle: {
        borderRadius: [4, 4, 0, 0],
        color: (p) => {
          const palette = ['#94a3b8', '#fbbf24', '#3b82f6', '#10b981', '#10b981', '#0ea5e9', '#8b5cf6']
          return palette[p.dataIndex] || '#3b82f6'
        },
      },
      label: {
        show: true, position: 'top', fontSize: 11,
        formatter: durationMode.value === 'ratio' ? '{c}%' : '{c}',
      },
    }],
  }
})

function makeTopOption(items) {
  if (!items.length) return null
  const sorted = items.slice().reverse()
  const isDuration = topMetric.value === 'duration'
  return {
    grid: { left: 6, right: 40, top: 4, bottom: 4, containLabel: true },
    tooltip: {
      trigger: 'axis', axisPointer: { type: 'shadow' },
      formatter: (params) => {
        const p = params[0]
        const it = sorted[p.dataIndex]
        return `${p.name}<br/>次数: ${it.count}<br/>时长: ${fmtDurationLong(it.duration_sec)}`
      },
    },
    xAxis: { type: 'value', show: false },
    yAxis: {
      type: 'category', data: sorted.map(x => x.name || x.code || `#${x.id}`),
      axisLabel: { color: '#475569', fontSize: 11, width: 110, overflow: 'truncate' },
      axisLine: { show: false }, axisTick: { show: false },
    },
    series: [{
      type: 'bar', barWidth: 12,
      data: sorted.map(x => x.value),
      itemStyle: {
        borderRadius: [0, 4, 4, 0],
        color: { type: 'linear', x: 0, y: 0, x2: 1, y2: 0,
                 colorStops: [{ offset: 0, color: '#3b82f6' }, { offset: 1, color: '#8b5cf6' }] },
      },
      label: {
        show: true, position: 'right', fontSize: 11, color: '#475569',
        formatter: isDuration ? (p) => fmtDurationLong(p.value) : '{c}',
      },
    }],
  }
}
const topDeviceOption = computed(() => makeTopOption(topDeviceItems.value))
const topPersonOption = computed(() => makeTopOption(topPersonItems.value))

// ───── 自动刷新 (今日周期 30s) ─────
let analysisTimer = null
function startAnalysisAutoRefresh() {
  stopAnalysisAutoRefresh()
  if (period.value === 'today') {
    analysisTimer = setInterval(loadAnalysis, 30000)
  }
}
function stopAnalysisAutoRefresh() {
  if (analysisTimer) {
    clearInterval(analysisTimer)
    analysisTimer = null
  }
}
watch(period, startAnalysisAutoRefresh, { immediate: true })

// ───── 项目切换联动 ─────
watch(() => projectStore.currentProjectId, () => {
  analysisSystem.value = ''
  loadAnalysis()
})

onMounted(() => {
  loadAnalysis()
})

onBeforeUnmount(() => {
  stopAnalysisAutoRefresh()
})
</script>

<style scoped>
/* ── 头部 (巡更范式) ── */
.an-head { display: flex; align-items: center; gap: 8px; padding: 8px 0 4px; flex-wrap: wrap; font-family: var(--font-cn); }
.page-title { font-size: 15px; font-weight: 600; color: var(--text); font-family: var(--font-cn); }
.spacer { flex: 1; }
.period-label { font-size: 13px; color: var(--text-2); }
.period-tabs { display: flex; gap: 4px; }
.period-tab {
  padding: 5px 12px; border: 1px solid var(--border); border-radius: 14px;
  background: var(--white); color: var(--text-2); font-size: 12px; cursor: pointer; font-family: var(--font-cn);
}
.period-tab.active { background: var(--black); color: var(--bg); border-color: var(--black); }
.custom-range { display: flex; align-items: center; gap: 6px; }
.unit { font-size: 12px; color: var(--text-3); }
.ctrl {
  display: inline-flex; align-items: center; height: 32px; padding: 0 10px;
  border-radius: var(--radius-sm); border: 1px solid var(--border); background: var(--white);
  color: var(--text); font-size: 13px; font-family: var(--font-num); cursor: pointer;
}

/* ── Stat cards ── */
.stat-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-bottom: 16px; font-family: var(--font-cn); }
.stat-card {
  display: flex; align-items: center; gap: 12px;
  background: var(--white); border: 1px solid var(--border-light); border-radius: var(--radius); padding: 12px 16px;
}
.stat-icon-wrap {
  width: 38px; height: 38px; border-radius: 10px; flex-shrink: 0;
  display: flex; align-items: center; justify-content: center;
}
.stat-icon-wrap.accent { background: var(--accent-bg); color: var(--accent); }
.stat-icon-wrap.success { background: var(--success-bg); color: var(--success); }
.stat-icon-wrap.warning { background: var(--warning-bg); color: var(--warning); }
.stat-icon-wrap.purple { background: rgba(139, 92, 246, 0.12); color: #8b5cf6; }
.stat-body { flex: 1; min-width: 0; }
.stat-label { font-size: 12px; color: var(--text-3); margin-bottom: 2px; }
.stat-value { font-size: 22px; font-weight: 700; color: var(--text); line-height: 1.1; }
.stat-sub { font-size: 11px; color: var(--text-3); margin-top: 2px; }
.font-num { font-family: var(--font-num); }

/* ── Chart cards (巡更 .card 风格) ── */
.chart-grid { display: grid; gap: 16px; margin-bottom: 16px; }
.chart-grid.two-col { grid-template-columns: 1fr 1fr; }
.chart-grid.row-3-1-1 { grid-template-columns: 2fr 1fr 1fr; }
.card {
  background: var(--white); border: 1px solid var(--border-light); border-radius: var(--radius);
  overflow: hidden; display: flex; flex-direction: column; min-width: 0; font-family: var(--font-cn);
}
.card-h {
  display: flex; align-items: center; justify-content: space-between; gap: 8px;
  padding: 12px 16px; font-size: 13px; font-weight: 600; color: var(--text);
  border-bottom: 1px solid var(--border-light); background: var(--surface);
}
.chart-tabs { display: flex; gap: 4px; flex-shrink: 0; }
.mini-tab {
  padding: 3px 8px; border: 1px solid var(--border); border-radius: 10px;
  background: var(--white); color: var(--text-2); font-size: 11px; cursor: pointer; font-family: var(--font-cn);
}
.mini-tab.active { background: var(--accent-bg); color: var(--accent); border-color: transparent; }
.chart-body { position: relative; flex: 1; min-height: 240px; padding: 8px; box-sizing: border-box; }
.chart { width: 100%; height: 240px; }
.chart-tall { height: 280px; }
.chart-empty {
  height: 240px; display: flex; flex-direction: column; align-items: center; justify-content: center;
  gap: 8px; color: var(--text-3); font-size: 12px;
}

@media (max-width: 1200px) {
  .stat-grid { grid-template-columns: repeat(2, 1fr); }
  .chart-grid.row-3-1-1 { grid-template-columns: 1fr 1fr; }
  .chart-grid.row-3-1-1 > :first-child { grid-column: 1 / -1; }
  .chart-grid.two-col { grid-template-columns: 1fr; }
}
</style>

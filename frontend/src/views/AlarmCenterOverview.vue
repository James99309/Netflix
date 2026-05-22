<!--
  AlarmCenterOverview.vue — 告警中心 / 概览 (v0.6 B.11)
  布局:
    顶行: 健康度卡 (跨 2 列) + 4 KPI 卡 (右侧 2x2)
    中行: 24h 趋势 (line, 跨 2 列) + 状态分布 (pie, 1 列)
    底行: Top 故障设备 (跨 2 列) + 当前未处理 Top 5 (1 列)
  数据源:
    GET /api/overview/health/{pid}            → 健康度
    GET /api/alarms/stats?project_id={pid}    → 5 态 + last_24h + trend_24h + devices
    GET /api/overview/top-alarms/{pid}?limit=10&hours=24
    GET /api/alarms?project_id={pid}&status=triggered&page_size=5
  SSE: 复用 useAlarmSSE, 任何 alarm 事件触发轻量 reload (stats + topDevices + topAlarms), 不 reload health (重)
-->
<template>
  <PageLayout>
    <template #top>
      <div class="ovw-top">
        <NfBreadcrumb :items="[{ label: '告警中心' }, { label: '概览' }]" />
        <div class="ovw-actions">
          <span class="sse-indicator" :class="`sse-${sseStatus}`">
            <span class="dot"></span>
            <span class="lbl">{{ sseLabel }}</span>
          </span>
          <button class="btn-refresh" :disabled="loading" @click="reloadAll">
            <RefreshCw :size="14" :class="{ spinning: loading }" /> 刷新
          </button>
        </div>
      </div>
    </template>

    <div class="ovw">
      <!-- ROW 1: 健康度 + KPI -->
      <div class="row row-1">
        <div class="card health-card">
          <div class="card-head"><Heart :size="14" /> 项目健康度</div>
          <div v-if="health" class="health-body">
            <div class="score-block">
              <div class="score" :style="{ color: health.grade_color || '#3b82f6' }">
                {{ health.score != null ? health.score.toFixed(1) : '—' }}
              </div>
              <div class="grade-pill" :style="{ background: (health.grade_color || '#3b82f6') + '22', color: health.grade_color || '#3b82f6' }">
                {{ health.grade || '—' }}
              </div>
            </div>
            <div class="sys-list">
              <div v-for="s in (health.systems || []).slice(0, 6)" :key="s.system_id || s.name" class="sys-item">
                <div class="sys-name" :title="s.name">{{ s.name }}</div>
                <div class="sys-bar">
                  <div class="sys-bar-fill" :style="{ width: ((s.score || 0)) + '%', background: s.grade_color || '#3b82f6' }"></div>
                </div>
                <div class="sys-score">{{ s.score != null ? s.score.toFixed(1) : '—' }}</div>
              </div>
              <div v-if="!(health.systems || []).length" class="empty-tip">暂无系统评分</div>
            </div>
          </div>
          <div v-else class="loading-tip">健康度加载中…</div>
        </div>

        <div class="kpi-grid">
          <div class="kpi" v-for="k in kpiList" :key="k.key">
            <div class="kpi-lbl">{{ k.label }}</div>
            <div class="kpi-num" :style="{ color: k.color || 'var(--text)' }">{{ k.num }}</div>
            <div class="kpi-sub" v-if="k.sub">{{ k.sub }}</div>
          </div>
        </div>
      </div>

      <!-- ROW 2: 24h 趋势 + 状态分布 -->
      <div class="row row-2">
        <div class="card trend-card">
          <div class="card-head"><TrendingUp :size="14" /> 24 小时告警趋势</div>
          <VChart v-if="trendOption" class="chart-area" :option="trendOption" autoresize />
          <div v-else class="loading-tip">趋势加载中…</div>
        </div>
        <div class="card pie-card">
          <div class="card-head"><PieChart :size="14" /> 状态分布</div>
          <VChart v-if="pieOption" class="chart-area" :option="pieOption" autoresize />
          <div v-else class="loading-tip">数据加载中…</div>
        </div>
      </div>

      <!-- ROW 3: Top 故障设备 + 未处理 Top 5 -->
      <div class="row row-3">
        <div class="card top-dev-card">
          <div class="card-head">
            <AlertTriangle :size="14" /> Top 故障设备 (24h)
            <span class="head-meta">{{ topDevices.length }} 台</span>
          </div>
          <div v-if="topDevices.length" class="top-list">
            <div v-for="(d, i) in topDevices" :key="d.device_id" class="top-row" @click="goDevice(d.device_id)">
              <div class="top-rank" :class="rankClass(i)">{{ i + 1 }}</div>
              <div class="top-name" :title="d.device_name">{{ d.device_name }}</div>
              <div class="top-count">{{ d.count }} 次</div>
              <div class="top-time">{{ formatRelative(d.latest_at) }}</div>
            </div>
          </div>
          <div v-else class="empty-tip">24h 内无告警</div>
        </div>

        <div class="card pending-card">
          <div class="card-head">
            <Bell :size="14" /> 当前未处理 Top 5
            <span class="head-meta" v-if="stats">共 {{ activeTotal }} 条</span>
          </div>
          <div v-if="pendingTop5.length" class="pending-list">
            <div v-for="a in pendingTop5" :key="a.id" class="pending-row" @click="goAlarm(a.id)">
              <div class="pending-sev" :class="`sev-${a.severity || 'medium'}`"></div>
              <div class="pending-main">
                <div class="pending-msg" :title="a.message || a.alarm_code">{{ a.message || a.alarm_code || '—' }}</div>
                <div class="pending-meta">
                  <span>{{ a.device_name || `设备#${a.device_id}` }}</span>
                  <span class="dot-sep">·</span>
                  <span>{{ formatRelative(a.created_at) }}</span>
                </div>
              </div>
            </div>
          </div>
          <div v-else class="empty-tip">没有未处理告警</div>
          <div v-if="activeTotal > 5" class="see-all" @click="goRealtime">查看全部 ({{ activeTotal }}) →</div>
        </div>
      </div>
    </div>
  </PageLayout>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { storeToRefs } from 'pinia'
import { useProjectStore } from '../stores/project'
import { api } from '../api'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'
import { useAlarmSSE } from '../composables/useAlarmSSE'
import {
  Heart, TrendingUp, PieChart, AlertTriangle, Bell, RefreshCw,
} from 'lucide-vue-next'

import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart, PieChart as EPieChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent } from 'echarts/components'
import VChart from 'vue-echarts'
use([CanvasRenderer, LineChart, EPieChart, GridComponent, TooltipComponent, LegendComponent])

const router = useRouter()
const projectStore = useProjectStore()
const { currentProjectId } = storeToRefs(projectStore)

const loading = ref(false)
const health = ref(null)
const stats = ref(null)
const topDevices = ref([])
const pendingTop5 = ref([])

// ─── KPI 计算 ─────────
const activeTotal = computed(() => {
  if (!stats.value) return 0
  return (stats.value.triggered || 0) + (stats.value.acknowledged || 0) + (stats.value.processing || 0)
})

const kpiList = computed(() => {
  if (!stats.value) return []
  const s = stats.value
  return [
    { key: 'last24', label: '24h 新增', num: s.last_24h ?? 0, color: '#3b82f6' },
    { key: 'active', label: '当前活跃', num: activeTotal.value, color: '#f97316', sub: `${s.triggered || 0} 待处理` },
    { key: 'resolved', label: '已恢复', num: s.resolved ?? 0, color: '#22c55e' },
    { key: 'ignored', label: '已忽略', num: s.ignored ?? 0, color: '#9ca3af' },
  ]
})

// ─── 24h trend chart ─────────
const trendOption = computed(() => {
  if (!stats.value || !Array.isArray(stats.value.trend_24h)) return null
  const data = stats.value.trend_24h
  const labels = []
  const now = new Date()
  // index 0 = 23h ago, index 23 = current hour
  for (let i = 23; i >= 0; i--) {
    const d = new Date(now.getTime() - i * 3600 * 1000)
    labels.push(d.getHours().toString().padStart(2, '0') + ':00')
  }
  return {
    grid: { top: 24, left: 40, right: 16, bottom: 28 },
    tooltip: { trigger: 'axis', axisPointer: { type: 'line' } },
    xAxis: {
      type: 'category', data: labels, boundaryGap: false,
      axisLabel: { color: '#9ca3af', fontSize: 11, interval: 3 },
      axisLine: { lineStyle: { color: '#e5e7eb' } },
      axisTick: { show: false },
    },
    yAxis: {
      type: 'value', minInterval: 1,
      axisLabel: { color: '#9ca3af', fontSize: 11 },
      splitLine: { lineStyle: { color: '#f3f4f6' } },
      axisLine: { show: false }, axisTick: { show: false },
    },
    series: [{
      name: '告警', type: 'line', smooth: true, data,
      symbol: 'circle', symbolSize: 5,
      itemStyle: { color: '#3b82f6' },
      lineStyle: { width: 2 },
      areaStyle: {
        color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1,
          colorStops: [{ offset: 0, color: 'rgba(59,130,246,0.25)' }, { offset: 1, color: 'rgba(59,130,246,0)' }] },
      },
    }],
  }
})

const pieOption = computed(() => {
  if (!stats.value) return null
  const s = stats.value
  const rows = [
    { name: '触发', value: s.triggered || 0, itemStyle: { color: '#dc2626' } },
    { name: '认领', value: s.acknowledged || 0, itemStyle: { color: '#f97316' } },
    { name: '处理中', value: s.processing || 0, itemStyle: { color: '#3b82f6' } },
    { name: '已恢复', value: s.resolved || 0, itemStyle: { color: '#22c55e' } },
    { name: '已关闭', value: s.closed || 0, itemStyle: { color: '#9ca3af' } },
    { name: '已忽略', value: s.ignored || 0, itemStyle: { color: '#d1d5db' } },
  ].filter(r => r.value > 0)
  if (!rows.length) return null
  return {
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    legend: { bottom: 0, itemWidth: 10, itemHeight: 10, textStyle: { fontSize: 11, color: '#6b7280' } },
    series: [{
      type: 'pie', radius: ['42%', '70%'], center: ['50%', '44%'],
      avoidLabelOverlap: true,
      label: { show: false }, labelLine: { show: false },
      data: rows,
    }],
  }
})

// ─── 加载 ─────────
async function loadHealth() {
  if (!currentProjectId.value) return
  try {
    const res = await api.get(`/api/overview/health/${currentProjectId.value}`)
    health.value = res || null
  } catch (e) { console.warn('[overview] health load failed', e) }
}

async function loadStats() {
  if (!currentProjectId.value) return
  try {
    const res = await api.get(`/api/alarms/stats?project_id=${currentProjectId.value}`)
    stats.value = res || null
  } catch (e) { console.warn('[overview] stats load failed', e) }
}

async function loadTopDevices() {
  if (!currentProjectId.value) return
  try {
    const res = await api.get(`/api/overview/top-alarms/${currentProjectId.value}?limit=10&hours=24`)
    topDevices.value = Array.isArray(res) ? res : []
  } catch (e) { topDevices.value = []; console.warn('[overview] top-devices load failed', e) }
}

async function loadPendingTop5() {
  if (!currentProjectId.value) return
  try {
    const res = await api.get(
      `/api/alarms?project_id=${currentProjectId.value}&status=triggered&page=1&page_size=5`
    )
    pendingTop5.value = Array.isArray(res?.items) ? res.items : (Array.isArray(res?.alarms) ? res.alarms : [])
  } catch (e) { pendingTop5.value = []; console.warn('[overview] pending load failed', e) }
}

async function reloadAll() {
  loading.value = true
  try {
    await Promise.all([loadHealth(), loadStats(), loadTopDevices(), loadPendingTop5()])
  } finally { loading.value = false }
}

// 轻量 reload (SSE 触发, 不重算 health)
async function reloadLight() {
  await Promise.all([loadStats(), loadTopDevices(), loadPendingTop5()])
}

// ─── SSE ─────────
const { sseStatus } = useAlarmSSE(currentProjectId, () => { reloadLight() })
const sseLabel = computed(() => ({
  connected: '实时已连',
  connecting: '连接中…',
  disconnected: '未连接',
  error: '连接错误',
})[sseStatus.value] || sseStatus.value)

// ─── helpers ─────────
function formatRelative(iso) {
  if (!iso) return '—'
  const t = new Date(iso).getTime()
  if (isNaN(t)) return '—'
  const diff = (Date.now() - t) / 1000
  if (diff < 60) return Math.floor(diff) + ' 秒前'
  if (diff < 3600) return Math.floor(diff / 60) + ' 分钟前'
  if (diff < 86400) return Math.floor(diff / 3600) + ' 小时前'
  return Math.floor(diff / 86400) + ' 天前'
}

function rankClass(i) {
  if (i === 0) return 'rank-1'
  if (i === 1) return 'rank-2'
  if (i === 2) return 'rank-3'
  return ''
}

function goDevice(id) { if (id) router.push(`/devices?focus=${id}`) }
function goAlarm(id) { if (id) router.push(`/alarm-center/detail/${id}`) }
function goRealtime() { router.push('/alarm-center/realtime') }

// ─── mount ─────────
onMounted(() => {
  reloadAll()
})

watch(currentProjectId, (v, o) => { if (v && v !== o) reloadAll() })
</script>

<style scoped>
.ovw-top {
  display: flex; align-items: center; justify-content: space-between; gap: 12px;
}
.ovw-actions { display: flex; align-items: center; gap: 10px; }
.sse-indicator {
  display: inline-flex; align-items: center; gap: 6px;
  font-size: 12px; color: var(--text-3);
  padding: 3px 10px; border-radius: 12px; background: var(--bg-2, #f3f4f6);
}
.sse-indicator .dot {
  width: 7px; height: 7px; border-radius: 50%; background: #9ca3af;
}
.sse-indicator.sse-connected .dot { background: #22c55e; box-shadow: 0 0 0 3px rgba(34,197,94,0.18); }
.sse-indicator.sse-connecting .dot { background: #f59e0b; }
.sse-indicator.sse-error .dot { background: #dc2626; }
.btn-refresh {
  display: inline-flex; align-items: center; gap: 4px;
  font-size: 12.5px; padding: 5px 12px;
  border: 1px solid var(--border); background: var(--white);
  border-radius: 6px; cursor: pointer; color: var(--text-2);
}
.btn-refresh:hover:not(:disabled) { background: var(--bg-2, #f3f4f6); }
.btn-refresh:disabled { opacity: 0.55; cursor: not-allowed; }
.spinning { animation: spin 1s linear infinite; }
@keyframes spin { from { transform: rotate(0); } to { transform: rotate(360deg); } }

.ovw { display: flex; flex-direction: column; gap: 14px; }
.row { display: grid; gap: 14px; }
.row-1 { grid-template-columns: minmax(0, 1.6fr) minmax(0, 1fr); align-items: stretch; }
.row-2 { grid-template-columns: minmax(0, 1.6fr) minmax(0, 1fr); }
.row-3 { grid-template-columns: minmax(0, 1.6fr) minmax(0, 1fr); }

.card {
  background: var(--white);
  border: 1px solid var(--border-light);
  border-radius: 8px;
  padding: 14px 16px 12px;
  min-width: 0;
}
.card-head {
  display: flex; align-items: center; gap: 6px;
  font-size: 13px; font-weight: 600; color: var(--text);
  padding-bottom: 10px; border-bottom: 1px solid var(--border-light);
  margin-bottom: 12px;
}
.card-head .head-meta {
  margin-left: auto; font-weight: 400; font-size: 11.5px; color: var(--text-3);
}

/* ─── 健康度卡 ─── */
.health-body { display: flex; gap: 18px; align-items: flex-start; }
.score-block {
  display: flex; flex-direction: column; align-items: center;
  gap: 6px; min-width: 90px;
  padding: 6px 4px;
}
.score-block .score {
  font-family: var(--font-num, ui-monospace);
  font-size: 38px; font-weight: 700; line-height: 1;
}
.grade-pill {
  font-size: 11.5px; font-weight: 600;
  padding: 3px 10px; border-radius: 10px;
}
.sys-list { flex: 1; display: flex; flex-direction: column; gap: 6px; min-width: 0; }
.sys-item {
  display: grid; grid-template-columns: minmax(0, 92px) 1fr auto;
  align-items: center; gap: 10px;
}
.sys-name {
  font-size: 12px; color: var(--text-2);
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.sys-bar {
  height: 5px; background: var(--bg-2, #f3f4f6); border-radius: 3px; overflow: hidden;
}
.sys-bar-fill { height: 100%; border-radius: 3px; transition: width 300ms ease; }
.sys-score {
  font-family: var(--font-num, ui-monospace); font-size: 12px;
  color: var(--text-2); min-width: 32px; text-align: right;
}

/* ─── KPI grid ─── */
.kpi-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  grid-template-rows: 1fr 1fr;
  gap: 10px;
  min-width: 0;
  height: 100%;
}
.kpi {
  background: var(--white); border: 1px solid var(--border-light);
  border-radius: 8px; padding: 12px 14px;
  display: flex; flex-direction: column; gap: 2px;
}
.kpi-lbl { font-size: 12px; color: var(--text-3); }
.kpi-num { font-family: var(--font-num, ui-monospace); font-size: 26px; font-weight: 700; line-height: 1.1; }
.kpi-sub { font-size: 11px; color: var(--text-3); }

/* ─── chart area ─── */
.chart-area { width: 100%; height: 230px; }
.trend-card .chart-area { height: 230px; }
.pie-card .chart-area { height: 230px; }

/* ─── Top list ─── */
.top-list { display: flex; flex-direction: column; }
.top-row {
  display: grid;
  grid-template-columns: 28px minmax(0, 1fr) 70px 80px;
  align-items: center; gap: 10px;
  padding: 8px 4px;
  border-bottom: 1px solid var(--border-light);
  cursor: pointer;
  font-size: 12.5px;
}
.top-row:last-child { border-bottom: none; }
.top-row:hover { background: var(--bg-2, #f8fafc); }
.top-rank {
  display: inline-flex; align-items: center; justify-content: center;
  width: 22px; height: 22px; border-radius: 50%;
  font-size: 11px; font-weight: 700; color: var(--text-3);
  background: var(--bg-2, #f3f4f6);
}
.top-rank.rank-1 { background: #fee2e2; color: #dc2626; }
.top-rank.rank-2 { background: #fed7aa; color: #ea580c; }
.top-rank.rank-3 { background: #fef3c7; color: #ca8a04; }
.top-name {
  color: var(--text); font-weight: 500;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.top-count {
  font-family: var(--font-num, ui-monospace); color: var(--text-2);
  text-align: right;
}
.top-time { font-size: 11px; color: var(--text-3); text-align: right; }

/* ─── pending list ─── */
.pending-list { display: flex; flex-direction: column; }
.pending-row {
  display: flex; align-items: flex-start; gap: 10px;
  padding: 9px 4px;
  border-bottom: 1px solid var(--border-light);
  cursor: pointer;
}
.pending-row:last-child { border-bottom: none; }
.pending-row:hover { background: var(--bg-2, #f8fafc); }
.pending-sev {
  width: 3px; align-self: stretch; border-radius: 2px; flex-shrink: 0;
  background: #6b7280;
}
.pending-sev.sev-critical { background: #dc2626; }
.pending-sev.sev-high     { background: #f97316; }
.pending-sev.sev-medium   { background: #f59e0b; }
.pending-sev.sev-low      { background: #3b82f6; }
.pending-main { flex: 1; min-width: 0; }
.pending-msg {
  font-size: 12.5px; color: var(--text); font-weight: 500;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  margin-bottom: 3px;
}
.pending-meta {
  font-size: 11px; color: var(--text-3);
  display: flex; gap: 5px; align-items: center;
}
.pending-meta .dot-sep { color: var(--text-3); }
.see-all {
  margin-top: 8px; text-align: right;
  font-size: 12px; color: #3b82f6; cursor: pointer;
}
.see-all:hover { text-decoration: underline; }

.loading-tip, .empty-tip {
  padding: 30px 12px; text-align: center;
  font-size: 12.5px; color: var(--text-3);
}

@media (max-width: 1100px) {
  .row-1, .row-2, .row-3 { grid-template-columns: 1fr; }
}
</style>

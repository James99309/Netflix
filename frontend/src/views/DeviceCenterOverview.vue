<!--
  DeviceCenterOverview.vue (S1-4, 2026-05-23)
  设备中心 / 概览页 — 设备视角的统计全景
  布局:
    顶部: system segmented control (全部 / 系统A / 系统B ...)
    ROW 1: KPI 5 卡 (设备总数 / 在线 / 离线 / 故障 / 在线率)
    ROW 2: 24h 在线率趋势 (line, 跨2列) + 类型分布 (donut)
    ROW 3: Top 故障设备 (跨2列, 表) + 按系统对比 (柱状, 始终横向)
  数据源:
    GET /api/devices/stats?project_id=&system_id=
    GET /api/devices/online-trend?project_id=&system_id=&hours=24&bucket=1h
    GET /api/devices/by-type-stats?project_id=&system_id=
    GET /api/overview/top-alarms/<pid>?limit=10&hours=24&system_id=
    GET /api/devices/by-system-stats?project_id=
-->
<template>
  <PageLayout>
    <template #top>
      <div class="dc-ovw-top">
        <NfBreadcrumb :items="[{ label: '设备中心' }, { label: '概览' }]" />
        <button class="btn-refresh" :disabled="loading" @click="reloadAll">
          <RefreshCw :size="14" :class="{ spinning: loading }" /> 刷新
        </button>
      </div>
    </template>

    <div class="dc-ovw">
      <SystemSegmented v-model="systemId" @update:modelValue="onSystemChange" />

      <div class="kpi-row">
        <div v-for="k in kpis" :key="k.key" class="kpi" :class="k.cls"
             :style="k.clickable ? 'cursor: pointer;' : ''"
             @click="k.onClick && k.onClick()">
          <div class="kpi-lbl">{{ k.label }}</div>
          <div class="kpi-num">{{ k.num }}</div>
          <div class="kpi-sub" v-if="k.sub">{{ k.sub }}</div>
        </div>
      </div>

      <div class="row row-2">
        <div class="card trend-card">
          <div class="card-head"><TrendingUp :size="14" /> 24 小时在线率趋势</div>
          <VChart v-if="trendOption" class="chart-area" :option="trendOption" autoresize />
          <div v-else class="loading-tip">加载中…</div>
        </div>
        <div class="card pie-card">
          <div class="card-head"><PieChart :size="14" /> 设备类型分布</div>
          <VChart v-if="pieOption" class="chart-area" :option="pieOption" autoresize />
          <div v-else class="loading-tip">加载中…</div>
        </div>
        <div class="card by-type-alarm-card">
          <div class="card-head"><AlertCircle :size="14" /> 按设备类型告警 (7d)</div>
          <VChart v-if="byTypeAlarmOption" class="chart-area" :option="byTypeAlarmOption" autoresize />
          <div v-else class="loading-tip">加载中…</div>
        </div>
      </div>

      <div class="row row-3">
        <div class="card top-fault-card">
          <div class="card-head"><AlertCircle :size="14" /> Top 故障设备 (7d)</div>
          <table class="top-tbl" v-if="topFault.length">
            <tbody>
              <tr v-for="(item, i) in topFault" :key="item.device_id" @click="onTopFaultClick(item)">
                <td class="rank">{{ i + 1 }}</td>
                <td>{{ item.device_name }}</td>
                <td class="cnt">{{ item.count }} 次</td>
              </tr>
            </tbody>
          </table>
          <div v-else class="loading-tip">暂无</div>
        </div>
        <div class="card by-sys-card">
          <div class="card-head"><BarChart3 :size="14" /> 按系统对比</div>
          <VChart v-if="bySysOption" class="chart-area" :option="bySysOption" autoresize />
          <div v-else class="loading-tip">加载中…</div>
        </div>
      </div>
    </div>
  </PageLayout>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { storeToRefs } from 'pinia'
import { useProjectStore } from '../stores/project'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'
import SystemSegmented from '../components/SystemSegmented.vue'
import { api } from '../api'
import { RefreshCw, TrendingUp, PieChart, AlertCircle, BarChart3 } from 'lucide-vue-next'

import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart, PieChart as EPieChart, BarChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent } from 'echarts/components'
import VChart from 'vue-echarts'
use([CanvasRenderer, LineChart, EPieChart, BarChart, GridComponent, TooltipComponent, LegendComponent])

const route = useRoute()
const router = useRouter()
const projectStore = useProjectStore()
const { currentProjectId } = storeToRefs(projectStore)

const systemId = ref(route.query.system_id ? Number(route.query.system_id) : null)
const loading = ref(false)
const stats = ref(null)
const trend = ref([])
const byType = ref([])
const topFault = ref([])
const bySystem = ref([])
const byTypeAlarm = ref([])   // S2: [{device_type, device_count, alarm_count}]

const kpis = computed(() => stats.value ? [
  { key: 'total',  label: '设备总数', num: stats.value.total ?? 0 },
  { key: 'online', label: '在线',     num: stats.value.online ?? 0,  cls: 'kpi-green' },
  { key: 'offline',label: '离线',     num: stats.value.offline ?? 0, cls: 'kpi-grey' },
  { key: 'fault',  label: '故障',     num: stats.value.fault ?? 0,   cls: 'kpi-red',
    clickable: true, onClick: () => goList({ status: 'fault' }) },
  { key: 'rate',   label: '在线率',
    num: stats.value.total ? ((stats.value.online_rate || 0) * 100).toFixed(1) + '%' : '—',
    sub: deltaSub() },
] : [])

function deltaSub() {
  if (!stats.value || stats.value.yesterday_online_rate == null) return '— vs 昨日'
  const d = (stats.value.online_rate || 0) - stats.value.yesterday_online_rate
  const sign = d >= 0 ? '▲' : '▼'
  return `${sign} ${(Math.abs(d) * 100).toFixed(1)}% vs 昨日`
}

const trendOption = computed(() => trend.value.length ? {
  xAxis: { type: 'category', data: trend.value.map(p => (p.ts || '').slice(11, 16)),
           axisLabel: { fontSize: 10 } },
  yAxis: { type: 'value', max: 1, axisLabel: { formatter: v => (v * 100).toFixed(0) + '%' } },
  tooltip: { trigger: 'axis', formatter: ps =>
    ps.map(p => `${p.axisValue}: ${(p.value * 100).toFixed(1)}%`).join('<br/>') },
  series: [{ type: 'line', smooth: true, showSymbol: false,
             data: trend.value.map(p => p.online_rate),
             areaStyle: { opacity: 0.15 }, lineStyle: { width: 2, color: '#3b82f6' },
             itemStyle: { color: '#3b82f6' } }],
  grid: { left: 50, right: 20, top: 20, bottom: 30 },
} : null)

const pieOption = computed(() => byType.value.length ? {
  tooltip: { trigger: 'item' },
  legend: { type: 'scroll', orient: 'horizontal', bottom: 0 },
  series: [{ type: 'pie', radius: ['40%', '70%'],
    data: byType.value.map(x => ({ name: x.product_type, value: x.count })) }],
} : null)

// S2 user feedback: 按设备类型告警分布 (含 0 告警类型, 7d)
const byTypeAlarmOption = computed(() => {
  if (!byTypeAlarm.value.length) return null
  // 取告警最多的前 8 个 + 强制把 0 告警的类型也展示 (truncate 到 8)
  const items = byTypeAlarm.value.slice(0, 8)
  return {
    tooltip: {
      trigger: 'axis', axisPointer: { type: 'shadow' },
      formatter: ps => {
        const r = items[ps[0].dataIndex]
        return `<b>${r.device_type}</b><br/>告警 ${r.alarm_count} 次<br/>设备 ${r.device_count} 台`
      },
    },
    grid: { left: 80, right: 20, top: 10, bottom: 30 },
    xAxis: { type: 'value', minInterval: 1 },
    yAxis: {
      type: 'category', inverse: true,
      data: items.map(x => x.device_type),
      axisLabel: { fontSize: 11 },
    },
    series: [{
      type: 'bar',
      data: items.map(x => ({
        value: x.alarm_count,
        itemStyle: { color: x.alarm_count > 0 ? '#ef4444' : '#d1d5db' },
      })),
      label: { show: true, position: 'right', fontSize: 11, formatter: '{c}' },
      barMaxWidth: 18,
    }],
  }
})

const bySysOption = computed(() => bySystem.value.length ? {
  tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
  legend: { data: ['在线', '离线', '故障'], bottom: 0, fontSize: 12 },
  xAxis: { type: 'category',
           data: bySystem.value.map(x => x.system_name),
           axisLabel: { fontSize: 11, interval: 0, rotate: bySystem.value.length > 4 ? 30 : 0 } },
  yAxis: { type: 'value' },
  series: [
    { name: '在线', type: 'bar', stack: 's', itemStyle: { color: '#10b981' },
      emphasis: { focus: 'series' },
      data: bySystem.value.map(x => x.online) },
    { name: '离线', type: 'bar', stack: 's', itemStyle: { color: '#9ca3af' },
      emphasis: { focus: 'series' },
      data: bySystem.value.map(x => x.offline) },
    { name: '故障', type: 'bar', stack: 's', itemStyle: { color: '#ef4444' },
      emphasis: { focus: 'series' },
      data: bySystem.value.map(x => x.fault) },
  ],
  grid: { left: 40, right: 20, top: 20, bottom: 50 },
} : null)

async function reloadAll() {
  if (!currentProjectId.value) return
  loading.value = true
  const pid = currentProjectId.value
  const sysQ = systemId.value ? `&system_id=${systemId.value}` : ''
  try {
    const [s, t, bt, tf, bs, bta] = await Promise.all([
      api.get(`/api/devices/stats?project_id=${pid}${sysQ}`),
      api.get(`/api/devices/online-trend?project_id=${pid}${sysQ}&hours=24&bucket=1h`),
      api.get(`/api/devices/by-type-stats?project_id=${pid}${sysQ}`),
      api.get(`/api/overview/top-alarms/${pid}?limit=10&hours=168${sysQ}`),    // S2: 24h -> 7d
      api.get(`/api/devices/by-system-stats?project_id=${pid}`),
      api.get(`/api/alarms/by-device-type-stats?project_id=${pid}${sysQ}&hours=168`),  // S2: 新加
    ])
    stats.value = s
    trend.value = t.points || []
    byType.value = bt.items || []
    topFault.value = Array.isArray(tf) ? tf : (tf.items || [])
    bySystem.value = bs.items || []
    byTypeAlarm.value = bta.items || []
  } catch (e) {
    console.error('[DeviceCenterOverview] reload failed', e)
  } finally { loading.value = false }
}

function onSystemChange(id) {
  router.replace({ query: { ...route.query, system_id: id ?? undefined } })
}

function goList(extra = {}) {
  router.push({ path: '/device-center/list',
    query: { system_id: systemId.value ?? undefined, ...extra } })
}

function onTopFaultClick(item) {
  router.push({ path: '/device-center/list',
    query: { system_id: systemId.value ?? undefined, highlight: item.device_id } })
}

watch(systemId, reloadAll)
onMounted(reloadAll)
</script>

<style scoped>
/* 强制本页 pg-scroll 不滚动 (默认是 auto), 让 dc-ovw 填满后内容自适应 */
:deep(.pg-scroll) { overflow: hidden !important; padding: 12px 16px !important; }

.dc-ovw-top { display: flex; justify-content: space-between; align-items: center; }
.dc-ovw {
  height: 100%;
  display: grid;
  /* KPI auto + segmented auto + 两行 chart 1fr 1fr 等分剩余 */
  grid-template-rows: auto auto 1fr 1fr;
  gap: 8px;
  box-sizing: border-box;
  min-height: 0;
}

.kpi-row { display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px; }
.kpi { background: var(--card-bg, #fff); padding: 8px 12px; border-radius: 8px; border: 1px solid var(--border, #e5e7eb); display: flex; flex-direction: column; justify-content: center; min-height: 0; }
.kpi:hover { transform: translateY(-1px); }
.kpi-lbl { font-size: 11px; color: var(--text-muted, #6b7280); }
.kpi-num { font-size: 20px; font-weight: 700; margin: 1px 0; color: var(--text, #111827); line-height: 1.15; }
.kpi-green .kpi-num { color: #10b981; }
.kpi-grey  .kpi-num { color: #9ca3af; }
.kpi-red   .kpi-num { color: #ef4444; }
.kpi-sub { font-size: 10px; color: var(--text-muted, #6b7280); min-height: 12px; line-height: 1.2; }

.row { display: grid; gap: 8px; min-height: 0; }
.row-2 { grid-template-columns: 1.2fr 1fr 1fr; }
.row-3 { grid-template-columns: 2fr 1fr; }
.card { background: var(--card-bg, #fff); border: 1px solid var(--border, #e5e7eb); border-radius: 8px; padding: 6px 10px; display: flex; flex-direction: column; min-height: 0; min-width: 0; overflow: hidden; }
.card-head { font-size: 12px; font-weight: 600; display: flex; align-items: center; gap: 6px; margin-bottom: 4px; color: var(--text, #111827); flex-shrink: 0; }
.chart-area { flex: 1; min-height: 0; }
.loading-tip { color: var(--text-muted, #6b7280); padding: 16px 0; text-align: center; flex: 1; display: flex; align-items: center; justify-content: center; font-size: 12px; }

.top-tbl { width: 100%; font-size: 12px; border-collapse: collapse; flex: 1; overflow-y: auto; display: block; }
.top-tbl tr { cursor: pointer; }
.top-tbl tr:hover { background: var(--bg-hover, #f9fafb); }
.top-tbl td { padding: 4px 8px; border-bottom: 1px solid var(--border, #e5e7eb); }
.top-tbl td.rank { width: 22px; color: var(--text-muted, #6b7280); font-weight: 600; }
.top-tbl td.cnt { text-align: right; color: #ef4444; font-weight: 600; white-space: nowrap; width: 60px; }

.btn-refresh { padding: 4px 10px; border: 1px solid var(--border, #d1d5db); background: var(--card-bg, #fff); border-radius: 4px; cursor: pointer; display: inline-flex; align-items: center; gap: 4px; font-size: 12px; }
.btn-refresh:disabled { opacity: 0.5; cursor: not-allowed; }
.spinning { animation: spin 1s linear infinite; }
@keyframes spin { from { transform: rotate(0); } to { transform: rotate(360deg); } }

/* 窄屏回退 (笔记本小屏): 允许 pg-scroll 滚动 */
@media (max-width: 1200px) {
  :deep(.pg-scroll) { overflow-y: auto !important; }
  .kpi-row { grid-template-columns: repeat(3, 1fr); }
  .row-2, .row-3 { grid-template-columns: 1fr; }
  .dc-ovw { height: auto; }
}
</style>

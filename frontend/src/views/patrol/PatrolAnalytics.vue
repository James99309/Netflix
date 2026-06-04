<!-- src/views/patrol/PatrolAnalytics.vue — 业务分析 (Phase 6 Task 6.2) -->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '巡更管理' }, { label: '业务分析' }]" />
      <div class="an-head">
        <span class="page-title">业务分析</span>
        <span class="spacer"></span>
        <NfSelect v-model="rangeDays" :options="rangeOptions" compact />
        <button class="ctrl" @click="exportCsv">导出 CSV</button>
        <button class="ctrl" @click="notImpl('PDF')">导出 PDF</button>
        <button class="ctrl" @click="notImpl('Excel')">导出 Excel</button>
      </div>
    </template>

    <NfTabs v-model="tab" :tabs="tabs">
      <!-- 完成率统计 -->
      <template #completion>
        <div class="card mb"><div class="card-h">完成率趋势</div><VChart v-if="tab==='completion'" class="chart" :option="completionTrend" autoresize /></div>
        <div class="card"><div class="card-h">逐日明细</div>
          <table class="mini-tbl">
            <thead><tr><th>日期</th><th>任务数</th><th>已完成</th><th>漏巡</th><th>完成率</th></tr></thead>
            <tbody>
              <tr v-for="r in completionRows" :key="r.date"><td>{{ r.date }}</td><td class="muted">{{ r.total }}</td><td>{{ r.completed }}</td><td class="muted">{{ r.missed }}</td><td><strong>{{ r.rate }}%</strong></td></tr>
            </tbody>
          </table>
        </div>
      </template>

      <!-- 异常统计 -->
      <template #exceptions>
        <div class="an-grid">
          <div class="card"><div class="card-h">异常类型分布</div><VChart v-if="tab==='exceptions'" class="chart" :option="exTypePie" autoresize /></div>
          <div class="card"><div class="card-h">异常趋势</div><VChart v-if="tab==='exceptions'" class="chart" :option="exTrendBar" autoresize /></div>
        </div>
      </template>

      <!-- 巡更员绩效 -->
      <template #performance>
        <div class="card"><div class="card-h">巡更员绩效排行</div>
          <table class="mini-tbl">
            <thead><tr><th>排名</th><th>巡更员</th><th>任务数</th><th>已完成</th><th>异常数</th><th>完成率</th></tr></thead>
            <tbody>
              <tr v-if="!perfRows.length"><td colspan="6" class="state-cell sm">暂无数据</td></tr>
              <tr v-for="(r, i) in perfRows" :key="r.name"><td class="muted">{{ i + 1 }}</td><td><strong>{{ r.name }}</strong></td><td class="muted">{{ r.total }}</td><td>{{ r.completed }}</td><td class="muted">{{ r.exceptions }}</td><td><strong>{{ r.rate }}%</strong></td></tr>
            </tbody>
          </table>
        </div>
      </template>
    </NfTabs>
  </PageLayout>

  <NfToast v-model:visible="toast.visible" :message="toast.message" :type="toast.type" />
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import dayjs from 'dayjs'
import PageLayout from '../../components/PageLayout.vue'
import NfBreadcrumb from '../../components/NfBreadcrumb.vue'
import NfTabs from '../../components/NfTabs.vue'
import NfSelect from '../../components/NfSelect.vue'
import NfToast from '../../components/NfToast.vue'
import { patrolApi } from '../../api/patrol'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart, BarChart, PieChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent } from 'echarts/components'
import VChart from 'vue-echarts'
use([CanvasRenderer, LineChart, BarChart, PieChart, GridComponent, TooltipComponent, LegendComponent])

const toast = reactive({ visible: false, message: '', type: 'success' })
function notImpl(fmt) { toast.message = `${fmt} 导出将在后端阶段提供`; toast.type = 'info'; toast.visible = true }

const tab = ref('completion')
const tabs = [{ key: 'completion', label: '完成率统计' }, { key: 'exceptions', label: '异常统计' }, { key: 'performance', label: '巡更员绩效' }]
const rangeDays = ref(7)
const rangeOptions = [{ value: 7, label: '近 7 天' }, { value: 30, label: '近 30 天' }]

const tasks = ref([])
const exceptions = ref([])

const EX_TYPE = { missed: '漏检', delayed: '迟到', skip: '跳点', overtime: '超时', suspicious: '轨迹异常', report: '上报', duplicate: '重复打卡' }
const EX_COLORS = ['#ef4444', '#f59e0b', '#06b6d4', '#8b5cf6', '#ec4899', '#10b981', '#64748b']

const dateList = computed(() => {
  const arr = []; for (let i = rangeDays.value - 1; i >= 0; i--) arr.push(dayjs().subtract(i, 'day').format('YYYY-MM-DD')); return arr
})
const inRange = (d) => d >= dateList.value[0] && d <= dateList.value[dateList.value.length - 1]
const rangeTasks = computed(() => tasks.value.filter(t => inRange(t.task_date)))
const rangeEx = computed(() => exceptions.value.filter(e => inRange((e.created_at || '').slice(0, 10))))

// 完成率
const completionRows = computed(() => dateList.value.map(d => {
  const ts = tasks.value.filter(t => t.task_date === d)
  const completed = ts.filter(t => ['completed', 'exception'].includes(t.status)).length
  const missed = ts.filter(t => t.status === 'missed').length
  return { date: dayjs(d).format('M/D'), total: ts.length, completed, missed, rate: ts.length ? Math.round(completed / ts.length * 100) : 0 }
}))
const completionTrend = computed(() => ({
  grid: { left: 40, right: 16, top: 20, bottom: 28 },
  tooltip: { trigger: 'axis', valueFormatter: v => v + '%' },
  xAxis: { type: 'category', data: completionRows.value.map(r => r.date), axisLabel: { color: '#94a3b8' }, axisLine: { lineStyle: { color: '#e2e8f0' } } },
  yAxis: { type: 'value', max: 100, splitLine: { lineStyle: { color: '#f1f5f9' } }, axisLabel: { color: '#94a3b8', formatter: '{value}%' } },
  series: [{ type: 'line', data: completionRows.value.map(r => r.rate), smooth: true, symbolSize: 6, lineStyle: { color: '#06b6d4', width: 2.5 }, itemStyle: { color: '#06b6d4' }, areaStyle: { color: 'rgba(6,182,212,0.12)' } }],
}))

// 异常
const exTypePie = computed(() => {
  const byType = {}; rangeEx.value.forEach(e => { byType[e.type] = (byType[e.type] || 0) + 1 })
  const data = Object.entries(byType).map(([k, v], i) => ({ name: EX_TYPE[k] || k, value: v, itemStyle: { color: EX_COLORS[i % EX_COLORS.length] } }))
  return {
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    legend: { bottom: 0, textStyle: { color: '#64748b', fontSize: 11 } },
    series: [{ type: 'pie', radius: ['38%', '62%'], center: ['50%', '44%'], data: data.length ? data : [{ name: '无异常', value: 1, itemStyle: { color: '#e2e8f0' } }], label: { color: '#475569', fontSize: 11 } }],
  }
})
const exTrendBar = computed(() => {
  const counts = dateList.value.map(d => rangeEx.value.filter(e => (e.created_at || '').slice(0, 10) === d).length)
  return {
    grid: { left: 36, right: 16, top: 20, bottom: 28 },
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'category', data: dateList.value.map(d => dayjs(d).format('M/D')), axisLabel: { color: '#94a3b8' }, axisLine: { lineStyle: { color: '#e2e8f0' } } },
    yAxis: { type: 'value', minInterval: 1, splitLine: { lineStyle: { color: '#f1f5f9' } }, axisLabel: { color: '#94a3b8' } },
    series: [{ type: 'bar', data: counts, barWidth: '50%', itemStyle: { color: '#f59e0b', borderRadius: [3, 3, 0, 0] } }],
  }
})

// 绩效
const perfRows = computed(() => {
  const map = {}
  rangeTasks.value.forEach(t => {
    (t.assignee_names || []).forEach(name => {
      const m = map[name] = map[name] || { name, total: 0, completed: 0, exceptions: 0 }
      m.total++; if (['completed', 'exception'].includes(t.status)) m.completed++
    })
  })
  rangeEx.value.forEach(e => { if (e.staff_name && map[e.staff_name]) map[e.staff_name].exceptions++ })
  return Object.values(map).map(m => ({ ...m, rate: m.total ? Math.round(m.completed / m.total * 100) : 0 })).sort((a, b) => b.rate - a.rate || b.total - a.total)
})

function exportCsv() {
  let rows
  if (tab.value === 'completion') { rows = [['日期', '任务数', '已完成', '漏巡', '完成率']]; completionRows.value.forEach(r => rows.push([r.date, r.total, r.completed, r.missed, r.rate + '%'])) }
  else if (tab.value === 'exceptions') { const byType = {}; rangeEx.value.forEach(e => { byType[e.type] = (byType[e.type] || 0) + 1 }); rows = [['异常类型', '数量']]; Object.entries(byType).forEach(([k, v]) => rows.push([EX_TYPE[k] || k, v])) }
  else { rows = [['排名', '巡更员', '任务数', '已完成', '异常数', '完成率']]; perfRows.value.forEach((r, i) => rows.push([i + 1, r.name, r.total, r.completed, r.exceptions, r.rate + '%'])) }
  const csv = '﻿' + rows.map(r => r.map(c => `"${String(c).replace(/"/g, '""')}"`).join(',')).join('\n')
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' })
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `巡更分析_${tab.value}_${dayjs().format('YYYYMMDD')}.csv`; a.click(); URL.revokeObjectURL(a.href)
}

onMounted(async () => {
  const [ts, exs] = await Promise.all([patrolApi.tasks.list(), patrolApi.exceptions.list()])
  tasks.value = ts || []; exceptions.value = exs || []
})
</script>

<style scoped>
.an-head { display: flex; align-items: center; gap: 8px; padding: 8px 0 12px; }
.page-title { font-size: 15px; font-weight: 600; color: var(--text); font-family: var(--font-cn); }
.spacer { flex: 1; }
.ctrl { display: inline-flex; align-items: center; height: 32px; padding: 0 12px; border-radius: var(--radius-sm); border: 1px solid var(--border); background: var(--white); color: var(--text); font-size: 13px; font-family: var(--font-cn); cursor: pointer; }
.ctrl:hover { background: var(--surface); }

.card { background: var(--white); border: 1px solid var(--border-light); border-radius: var(--radius); overflow: hidden; font-family: var(--font-cn); }
.card.mb { margin-bottom: 16px; }
.card-h { padding: 12px 16px; font-size: 13px; font-weight: 600; color: var(--text); border-bottom: 1px solid var(--border-light); background: var(--surface); }
.an-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.chart { height: 280px; width: 100%; padding: 8px; box-sizing: border-box; }

.mini-tbl { width: 100%; border-collapse: separate; border-spacing: 0; font-size: 13px; font-family: var(--font-cn); }
.mini-tbl thead th { text-align: left; font-size: 12px; color: var(--text-3); font-weight: 600; padding: 9px 16px; border-bottom: 1px solid var(--border-light); }
.mini-tbl tbody td { padding: 9px 16px; border-bottom: 1px solid var(--border-light); color: var(--text); }
.mini-tbl tbody tr:last-child td { border-bottom: none; }
.muted { color: var(--text-3); }
.state-cell.sm { text-align: center; padding: 24px; color: var(--text-3); }
</style>

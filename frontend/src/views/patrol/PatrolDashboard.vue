<!-- src/views/patrol/PatrolDashboard.vue — 巡更工作台 (Phase 6 Task 6.1) -->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '巡更管理' }, { label: '工作台' }]" />
      <div class="db-head"><span class="page-title">巡更工作台</span><span class="db-date muted">{{ todayStr }}</span></div>
    </template>

    <div class="db-body">
      <!-- KPI -->
      <div class="kpi-row">
        <div class="kpi"><div class="kv">{{ kpi.total }}</div><div class="kl">今日任务</div></div>
        <div class="kpi"><div class="kv ok">{{ kpi.done }}</div><div class="kl">已完成</div></div>
        <div class="kpi"><div class="kv info">{{ kpi.progress }}</div><div class="kl">进行中</div></div>
        <div class="kpi"><div class="kv muted2">{{ kpi.pending }}</div><div class="kl">未开始</div></div>
        <div class="kpi"><div class="kv accent">{{ kpi.rate }}%</div><div class="kl">完成率</div></div>
      </div>

      <div class="db-cols">
        <!-- 今日任务 -->
        <div class="card">
          <div class="card-h">今日任务 <span class="muted">{{ todayTasks.length }}</span></div>
          <div v-if="!todayTasks.length" class="empty-mini">今日暂无任务</div>
          <div v-for="t in todayTasks" :key="t.id" class="row-clk" @click="router.push('/patrol/tasks/' + t.id)">
            <div class="rc-main"><span class="rc-name">{{ t.plan_name }}</span><span class="rc-sub muted">{{ t.time_start }}–{{ t.time_end }} · {{ (t.assignee_names||[]).join('、') }}</span></div>
            <span class="status-badge" :class="stClass(t.status)">{{ stLabel(t.status) }}</span>
          </div>
        </div>

        <!-- 异常速览 -->
        <div class="card">
          <div class="card-h">异常速览 <span class="muted">{{ pendingEx.length }} 待处理</span><span class="spacer"></span>
            <button class="action-link" @click="router.push('/patrol/exceptions')">全部 →</button></div>
          <div v-if="!pendingEx.length" class="empty-mini">暂无待处理异常</div>
          <div v-for="ex in pendingEx.slice(0,6)" :key="ex.id" class="row-clk" @click="router.push('/patrol/exceptions?open=' + ex.id)">
            <div class="rc-main"><span class="rc-name"><span class="ex-type">{{ exTypeLabel(ex.type) }}</span> {{ ex.checkpoint_name }}</span><span class="rc-sub muted">{{ ex.plan_name }} · {{ ex.staff_name }}</span></div>
            <span class="sev" :class="ex.severity">{{ sevLabel(ex.severity) }}</span>
          </div>
        </div>
      </div>

      <!-- 今日覆盖 -->
      <div class="card">
        <div class="card-h">今日覆盖</div>
        <PatrolRouteMap :routes="todayRoutes" height="320px" />
      </div>

      <!-- 7 日趋势 -->
      <div class="card">
        <div class="card-h">近 7 天完成率趋势</div>
        <VChart v-if="trendOption" class="chart" :option="trendOption" autoresize />
      </div>
    </div>
  </PageLayout>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import dayjs from 'dayjs'
import PageLayout from '../../components/PageLayout.vue'
import NfBreadcrumb from '../../components/NfBreadcrumb.vue'
import { patrolApi } from '../../api/patrol'
import PatrolRouteMap from '../../components/patrol/PatrolRouteMap.vue'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart } from 'echarts/charts'
import { GridComponent, TooltipComponent } from 'echarts/components'
import VChart from 'vue-echarts'
use([CanvasRenderer, LineChart, GridComponent, TooltipComponent])

const router = useRouter()
const todayStr = dayjs().format('YYYY-MM-DD')
const tasks = ref([])
const exceptions = ref([])

const STATUS_META = {
  completed: { label: '完成', cls: 'enabled' }, exception: { label: '异常', cls: 'err' }, missed: { label: '漏巡', cls: 'err' },
  in_progress: { label: '进行中', cls: 'info' }, pending: { label: '待开始', cls: 'disabled' }, skipped: { label: '跳过', cls: 'disabled' }, cancelled: { label: '已取消', cls: 'disabled' },
}
function stLabel(s) { return STATUS_META[s]?.label || s }
function stClass(s) { return STATUS_META[s]?.cls || 'disabled' }
const EX_TYPE = { missed: '漏检', delayed: '迟到', skip: '跳点', overtime: '超时', suspicious: '轨迹异常', report: '上报', duplicate: '重复打卡' }
function exTypeLabel(t) { return EX_TYPE[t] || t }
function sevLabel(s) { return ({ high: '高', medium: '中', low: '低' })[s] || s }

const todayTasks = computed(() => tasks.value.filter(t => t.task_date === todayStr))
const pendingEx = computed(() => exceptions.value.filter(e => e.status === 'pending').sort((a, b) => (b.created_at || '').localeCompare(a.created_at || '')))
const plans = ref([]); const routes = ref([])
const todayRoutes = computed(() => {
  const ids = new globalThis.Set()
  for (const t of todayTasks.value) {
    if (t.route_ids && t.route_ids.length) t.route_ids.forEach(r => ids.add(r))
    else if (t.plan_id) { const pl = plans.value.find(p => p.id === t.plan_id); (pl?.route_ids || []).forEach(r => ids.add(r)) }
  }
  return [...ids].map(id => routes.value.find(r => r.id === id)).filter(Boolean)
})
const kpi = computed(() => {
  const ts = todayTasks.value
  const done = ts.filter(t => ['completed', 'exception'].includes(t.status)).length
  return { total: ts.length, done, progress: ts.filter(t => t.status === 'in_progress').length, pending: ts.filter(t => t.status === 'pending').length, rate: ts.length ? Math.round(done / ts.length * 100) : 0 }
})

const trendOption = computed(() => {
  const days = []; const rates = []
  for (let i = 6; i >= 0; i--) {
    const d = dayjs().subtract(i, 'day').format('YYYY-MM-DD')
    const ts = tasks.value.filter(t => t.task_date === d)
    const done = ts.filter(t => ['completed', 'exception'].includes(t.status)).length
    days.push(dayjs(d).format('M/D'))
    rates.push(ts.length ? Math.round(done / ts.length * 100) : 0)
  }
  return {
    grid: { left: 40, right: 16, top: 20, bottom: 28 },
    tooltip: { trigger: 'axis', valueFormatter: v => v + '%' },
    xAxis: { type: 'category', data: days, axisLine: { lineStyle: { color: '#e2e8f0' } }, axisLabel: { color: '#94a3b8' } },
    yAxis: { type: 'value', max: 100, splitLine: { lineStyle: { color: '#f1f5f9' } }, axisLabel: { color: '#94a3b8', formatter: '{value}%' } },
    series: [{ type: 'line', data: rates, smooth: true, symbolSize: 7, lineStyle: { color: '#06b6d4', width: 2.5 }, itemStyle: { color: '#06b6d4' }, areaStyle: { color: 'rgba(6,182,212,0.12)' } }],
  }
})

onMounted(async () => {
  const [ts, exs, pls, rts] = await Promise.all([patrolApi.tasks.list(), patrolApi.exceptions.list(), patrolApi.plans.list(), patrolApi.routes.list()])
  tasks.value = ts || []; exceptions.value = exs || []; plans.value = pls || []; routes.value = rts || []
})
</script>

<style scoped>
.db-head { display: flex; align-items: baseline; gap: 12px; padding: 8px 0 12px; }
.page-title { font-size: 15px; font-weight: 600; color: var(--text); font-family: var(--font-cn); }
.db-date { font-size: 12px; }
.muted { color: var(--text-3); } .muted2 { color: var(--text-2); }

.db-body { font-family: var(--font-cn); display: flex; flex-direction: column; gap: 16px; padding-bottom: 24px; }
.kpi-row { display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; }
.kpi { background: var(--white); border: 1px solid var(--border-light); border-radius: var(--radius); padding: 18px; text-align: center; }
.kv { font-size: 26px; font-weight: 700; color: var(--text); font-family: var(--font-num); }
.kv.ok { color: var(--success); } .kv.info { color: #2563eb; } .kv.accent { color: #06b6d4; }
.kl { font-size: 12px; color: var(--text-3); margin-top: 4px; }

.db-cols { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.card { background: var(--white); border: 1px solid var(--border-light); border-radius: var(--radius); overflow: hidden; }
.card-h { padding: 12px 16px; font-size: 13px; font-weight: 600; color: var(--text); border-bottom: 1px solid var(--border-light); background: var(--surface); display: flex; align-items: center; gap: 8px; }
.spacer { flex: 1; }
.row-clk { display: flex; align-items: center; gap: 10px; padding: 11px 16px; border-bottom: 1px solid var(--border-light); cursor: pointer; }
.row-clk:last-child { border-bottom: none; }
.row-clk:hover { background: var(--surface-hover); }
.rc-main { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 3px; }
.rc-name { font-size: 13px; color: var(--text); font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.rc-sub { font-size: 11.5px; }
.empty-mini { padding: 28px; text-align: center; color: var(--text-3); font-size: 12.5px; }
.action-link { font-size: 12px; color: var(--accent); cursor: pointer; background: none; border: none; font-family: var(--font-cn); }

.chart { height: 260px; width: 100%; padding: 8px; box-sizing: border-box; }

.ex-type { display: inline-flex; padding: 1px 7px; border-radius: 8px; font-size: 11px; background: #eef2ff; color: #4338ca; }
.sev { display: inline-flex; padding: 2px 9px; border-radius: 10px; font-size: 11.5px; }
.sev.high { background: #fef2f2; color: #b91c1c; } .sev.medium { background: #fffbeb; color: #b45309; } .sev.low { background: var(--surface); color: var(--text-3); }
.status-badge { display: inline-flex; align-items: center; gap: 5px; padding: 2px 9px; border-radius: 12px; font-size: 11.5px; font-weight: 550; }
.status-badge::before { content: ''; width: 6px; height: 6px; border-radius: 50%; }
.status-badge.enabled { background: var(--success-bg); color: var(--success); } .status-badge.enabled::before { background: var(--success); }
.status-badge.err { background: #fef2f2; color: #b91c1c; } .status-badge.err::before { background: #ef4444; }
.status-badge.info { background: #eff6ff; color: #1d4ed8; } .status-badge.info::before { background: #3b82f6; }
.status-badge.disabled { background: var(--surface); color: var(--text-3); } .status-badge.disabled::before { background: var(--text-3); }
</style>

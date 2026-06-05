<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '服务工单' }, { label: '统计分析' }]" />
    </template>

    <div class="wa-wrap">
      <!-- 概览卡 -->
      <div class="wo-kpi-row wa-kpi">
        <div class="wo-kpi"><div class="wo-kv">{{ ov.total }}</div><div class="wo-kl">总工单</div></div>
        <div class="wo-kpi"><div class="wo-kv accent">{{ ov.active }}</div><div class="wo-kl">进行中</div></div>
        <div class="wo-kpi"><div class="wo-kv ok">{{ ov.completed }}</div><div class="wo-kl">已完成</div></div>
        <div class="wo-kpi"><div class="wo-kv bad">{{ ov.overdue }}</div><div class="wo-kl">已逾期</div></div>
        <div class="wo-kpi"><div class="wo-kv">{{ ov.rate }}%</div><div class="wo-kl">完成率</div></div>
      </div>

      <!-- 近 7 日趋势（整行） -->
      <div class="wo-card wa-trend">
        <div class="wo-card-h">近 7 日趋势（派发 / 完成）</div>
        <div class="wo-card-b">
          <VChart v-if="hasData" class="wo-chart" :option="trendOption" autoresize />
          <div v-else class="wa-empty">暂无数据，先在「即时派单」派几张工单。</div>
        </div>
      </div>

      <!-- 按人 / 按类别 / 按部门（一行三列） -->
      <div class="wa-row3">
        <div class="wo-card">
          <div class="wo-card-h">按人完成 / 参与（Top {{ topPersons.length }}）</div>
          <div class="wo-card-b">
            <VChart v-if="topPersons.length" class="wo-chart" :option="personOption" autoresize />
            <div v-else class="wa-empty">暂无数据</div>
          </div>
        </div>

        <div class="wo-card">
          <div class="wo-card-h">按类别分布</div>
          <div class="wo-card-b">
            <VChart v-if="byCategory.length" class="wo-chart" :option="categoryOption" autoresize />
            <div v-else class="wa-empty">暂无数据</div>
          </div>
        </div>

        <div class="wo-card">
          <div class="wo-card-h">按部门</div>
          <div class="wo-card-b">
            <VChart v-if="byDept.length" class="wo-chart" :option="deptOption" autoresize />
            <div v-else class="wa-empty">暂无数据</div>
          </div>
        </div>
      </div>
    </div>
  </PageLayout>
</template>

<script setup>
import './wo-skin.css'
import { ref, computed, onMounted } from 'vue'
import { api } from '../../api'
import { useProjectStore } from '../../stores/project'
import PageLayout from '../../components/PageLayout.vue'
import NfBreadcrumb from '../../components/NfBreadcrumb.vue'
import { isOverdue } from './constants'
import { _db, listCategories } from './mock/workOrdersMock'
import { seedDictionaryOnce, seedOrdersOnce } from './mock/seed'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { BarChart, PieChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent } from 'echarts/components'
import VChart from 'vue-echarts'
use([CanvasRenderer, BarChart, PieChart, GridComponent, TooltipComponent, LegendComponent])

// 明亮科技配色（鲜亮 tailwind 色 + 线性渐变）
const DISP2 = ['#38bdf8', '#2563eb']   // 派发：天蓝→蓝
const DONE2 = ['#34d399', '#10b981']   // 完成：薄荷→翠绿
const PART2 = ['#c4b5fd', '#8b5cf6']   // 参与：淡紫→紫
const CAT_COLORS = ['#3b82f6', '#06b6d4', '#8b5cf6', '#22c55e', '#f59e0b', '#ec4899', '#14b8a6', '#6366f1']
const AXIS_LABEL = '#94a3b8'
const AXIS_LINE = '#e2e8f0'
const SPLIT_LINE = '#f1f5f9'
const NAME_COLOR = '#475569'

const gradV = (c) => ({ type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: c[0] }, { offset: 1, color: c[1] }] })
const gradH = (c) => ({ type: 'linear', x: 0, y: 0, x2: 1, y2: 0, colorStops: [{ offset: 0, color: c[1] }, { offset: 1, color: c[0] }] })

const projectStore = useProjectStore()
const personnelMap = ref({})   // id -> { name, department_id }
const deptMap = ref({})        // id -> name
const tick = ref(0)            // 触发重算

function bump() { tick.value++ }

const orders = computed(() => { tick.value; return _db.orders.slice() })
const recipients = computed(() => { tick.value; return _db.recipients.slice() })
const events = computed(() => { tick.value; return _db.events.slice() })
const categories = computed(() => { tick.value; return listCategories() })
const hasData = computed(() => orders.value.length > 0)

const ov = computed(() => {
  const all = orders.value
  const total = all.length
  const active = all.filter(o => ['dispatched', 'in_progress', 'paused'].includes(o.status)).length
  const completed = all.filter(o => o.status === 'completed').length
  const overdue = all.filter(o => isOverdue(o)).length
  const rate = total ? Math.round(completed / total * 100) : 0
  return { total, active, completed, overdue, rate }
})

const orderById = computed(() => { const m = {}; orders.value.forEach(o => m[o.id] = o); return m })

const byPerson = computed(() => {
  const acc = {}
  function ensure(pid) {
    if (!acc[pid]) acc[pid] = { id: pid, participated: 0, completed: 0, overdue: 0, respSum: 0, respN: 0 }
    return acc[pid]
  }
  recipients.value.forEach(r => {
    const a = ensure(r.personnel_id)
    a.participated++
    if (r.delivered_at && r.read_at) { a.respSum += (new Date(r.read_at) - new Date(r.delivered_at)); a.respN++ }
    const o = orderById.value[r.order_id]
    if (o && isOverdue(o)) a.overdue++
  })
  events.value.forEach(e => {
    if (e.action === 'complete' && e.actor_type === 'personnel') ensure(e.actor_id).completed++
  })
  return Object.values(acc).map(a => {
    const pm = personnelMap.value[a.id] || {}
    return {
      ...a,
      name: pm.name || ('#' + a.id),
      dept: pm.department_id ? (deptMap.value[pm.department_id] || '') : '',
    }
  }).sort((x, y) => y.completed - x.completed || y.participated - x.participated)
})
const topPersons = computed(() => byPerson.value.slice(0, 10))

const byCategory = computed(() => {
  return categories.value.map(c => {
    const list = orders.value.filter(o => o.category_id === c.id)
    return { id: c.id, name: c.name, total: list.length }
  }).filter(c => c.total > 0)
})

const byDept = computed(() => {
  const acc = {}
  function ensure(name) { if (!acc[name]) acc[name] = { name, participated: 0, completed: 0, overdue: 0 }; return acc[name] }
  byPerson.value.forEach(p => {
    const a = ensure(p.dept || '未分部门')
    a.participated += p.participated
    a.completed += p.completed
    a.overdue += p.overdue
  })
  return Object.values(acc).sort((x, y) => y.completed - x.completed)
})

const byDay = computed(() => {
  const days = []
  const base = new Date(); base.setHours(0, 0, 0, 0)
  for (let i = 6; i >= 0; i--) {
    const d = new Date(base.getTime() - i * 86400e3)
    days.push({ key: d.toISOString().slice(0, 10), label: `${d.getMonth() + 1}/${d.getDate()}`, dispatched: 0, completed: 0 })
  }
  const idx = {}; days.forEach(d => idx[d.key] = d)
  orders.value.forEach(o => {
    if (o.dispatched_at) { const k = o.dispatched_at.slice(0, 10); if (idx[k]) idx[k].dispatched++ }
    if (o.finished_at) { const k = o.finished_at.slice(0, 10); if (idx[k]) idx[k].completed++ }
  })
  return days
})

// ---- echarts options ----
const trendOption = computed(() => ({
  grid: { left: 36, right: 16, top: 28, bottom: 22 },
  tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
  legend: { top: 0, right: 2, itemWidth: 12, itemHeight: 12, textStyle: { color: NAME_COLOR, fontSize: 11 } },
  xAxis: { type: 'category', data: byDay.value.map(d => d.label), axisLabel: { color: AXIS_LABEL }, axisLine: { lineStyle: { color: AXIS_LINE } } },
  yAxis: { type: 'value', minInterval: 1, splitLine: { lineStyle: { color: SPLIT_LINE } }, axisLabel: { color: AXIS_LABEL } },
  series: [
    { name: '派发', type: 'bar', data: byDay.value.map(d => d.dispatched), barWidth: '30%', barGap: '20%', itemStyle: { color: gradV(DISP2), borderRadius: [4, 4, 0, 0] } },
    { name: '完成', type: 'bar', data: byDay.value.map(d => d.completed), barWidth: '30%', itemStyle: { color: gradV(DONE2), borderRadius: [4, 4, 0, 0] } },
  ],
}))

const personOption = computed(() => ({
  grid: { left: 66, right: 22, top: 28, bottom: 10 },
  tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
  legend: { top: 0, right: 2, itemWidth: 12, itemHeight: 12, textStyle: { color: NAME_COLOR, fontSize: 11 } },
  xAxis: { type: 'value', minInterval: 1, splitLine: { lineStyle: { color: SPLIT_LINE } }, axisLabel: { color: AXIS_LABEL } },
  yAxis: { type: 'category', inverse: true, data: topPersons.value.map(r => r.name), axisLabel: { color: NAME_COLOR }, axisLine: { lineStyle: { color: AXIS_LINE } }, axisTick: { show: false } },
  series: [
    { name: '完成', type: 'bar', data: topPersons.value.map(r => r.completed), barWidth: 8, itemStyle: { color: gradH(DONE2), borderRadius: [0, 4, 4, 0] } },
    { name: '参与', type: 'bar', data: topPersons.value.map(r => r.participated), barWidth: 8, itemStyle: { color: gradH(PART2), borderRadius: [0, 4, 4, 0] } },
  ],
}))

const categoryOption = computed(() => {
  const data = byCategory.value.map((c, i) => ({ name: c.name, value: c.total, itemStyle: { color: CAT_COLORS[i % CAT_COLORS.length] } }))
  return {
    tooltip: { trigger: 'item', formatter: '{b}: {c} 单 ({d}%)' },
    legend: { bottom: 0, itemWidth: 10, itemHeight: 10, textStyle: { color: NAME_COLOR, fontSize: 11 } },
    series: [{
      type: 'pie', radius: ['44%', '66%'], center: ['50%', '42%'], data,
      itemStyle: { borderColor: '#fff', borderWidth: 2 },
      label: { color: NAME_COLOR, fontSize: 11, formatter: '{b}\n{c} 单' },
      labelLine: { length: 6, length2: 6 },
    }],
  }
})

const deptOption = computed(() => ({
  grid: { left: 40, right: 16, top: 28, bottom: 22 },
  tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
  legend: { top: 0, right: 2, itemWidth: 12, itemHeight: 12, textStyle: { color: NAME_COLOR, fontSize: 11 } },
  xAxis: { type: 'category', data: byDept.value.map(d => d.name), axisLabel: { color: AXIS_LABEL, interval: 0 }, axisLine: { lineStyle: { color: AXIS_LINE } } },
  yAxis: { type: 'value', minInterval: 1, splitLine: { lineStyle: { color: SPLIT_LINE } }, axisLabel: { color: AXIS_LABEL } },
  series: [
    { name: '完成', type: 'bar', data: byDept.value.map(d => d.completed), barWidth: '26%', itemStyle: { color: gradV(DONE2), borderRadius: [4, 4, 0, 0] } },
    { name: '参与', type: 'bar', data: byDept.value.map(d => d.participated), barWidth: '26%', itemStyle: { color: gradV(PART2), borderRadius: [4, 4, 0, 0] } },
  ],
}))

async function loadMeta() {
  const pid = projectStore.currentProjectId
  const q = pid ? ('?project_id=' + pid) : ''
  const [pRes, dRes] = await Promise.all([
    api.get('/api/personnel' + q).catch(() => []),
    api.get('/api/org/departments' + q).catch(() => []),
  ])
  const plist = Array.isArray(pRes) ? pRes : (pRes.items || [])
  const dlist = Array.isArray(dRes) ? dRes : (dRes.items || [])
  const pm = {}; plist.forEach(p => pm[p.id] = { name: p.name, department_id: p.department_id })
  const dm = {}; dlist.forEach(d => dm[d.id] = d.name)
  personnelMap.value = pm
  deptMap.value = dm
  return plist
}

onMounted(async () => {
  const personnel = await loadMeta()
  seedDictionaryOnce()
  seedOrdersOnce(personnel, 0)
  bump()
})
</script>

<style scoped>
/* 整页填满 PageLayout 滚动区, 图表 flex 自适应剩余高度 → 不产生垂直滚动条 */
.wa-wrap { display: flex; flex-direction: column; height: 100%; gap: 14px; min-height: 0; }

/* 概览卡: 固定高, 去掉 wo-skin 自带的 margin-bottom(gap 已负责间距) */
.wa-kpi { flex-shrink: 0; margin-bottom: 0; }
.wa-kpi .wo-kpi { padding: 12px; }

/* 卡片改为 flex 列, 让 card-b 撑满剩余高度; 去掉 margin / border(按需求归 0) */
.wa-wrap .wo-card { margin: 0; border: 0; display: flex; flex-direction: column; min-height: 0; }
.wa-trend { flex: 1 1 36%; }
.wa-row3 { flex: 1 1 64%; display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; min-height: 0; }
.wa-row3 .wo-card { min-height: 0; }

/* card-b 压缩内边距并撑满 */
.wa-wrap .wo-card-b { flex: 1; min-height: 0; padding: 8px 12px; }
.wo-chart { height: 100%; width: 100%; box-sizing: border-box; }
.wa-empty { height: 100%; display: flex; align-items: center; justify-content: center; color: var(--text-3); font-size: 13px; }

@media (max-width: 1100px) {
  .wa-wrap { height: auto; }
  .wa-row3 { grid-template-columns: 1fr; }
  .wa-trend, .wa-row3 .wo-card { min-height: 280px; }
}
</style>

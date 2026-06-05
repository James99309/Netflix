<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '服务工单' }, { label: '统计分析' }]" />
    </template>

    <!-- 概览卡 -->
    <div class="wo-kpi-row">
      <div class="wo-kpi"><div class="wo-kv">{{ ov.total }}</div><div class="wo-kl">总工单</div></div>
      <div class="wo-kpi"><div class="wo-kv accent">{{ ov.active }}</div><div class="wo-kl">进行中</div></div>
      <div class="wo-kpi"><div class="wo-kv ok">{{ ov.completed }}</div><div class="wo-kl">已完成</div></div>
      <div class="wo-kpi"><div class="wo-kv bad">{{ ov.overdue }}</div><div class="wo-kl">已逾期</div></div>
      <div class="wo-kpi"><div class="wo-kv">{{ ov.rate }}%</div><div class="wo-kl">完成率</div></div>
    </div>

    <div class="wa-grid">
      <!-- 按人 -->
      <div class="wo-card wa-wide">
        <div class="wo-card-h">按人排行</div>
        <div class="wo-card-b">
          <table class="wo-tbl">
            <thead><tr><th>姓名</th><th>部门</th><th class="r">参与</th><th class="r">完成</th><th class="r">平均响应</th><th class="r">超时</th><th>完成量</th></tr></thead>
            <tbody>
              <tr v-for="r in byPerson" :key="r.id">
                <td>{{ r.name }}</td>
                <td class="dim">{{ r.dept || '—' }}</td>
                <td class="r">{{ r.participated }}</td>
                <td class="r">{{ r.completed }}</td>
                <td class="r">{{ r.avgRespText }}</td>
                <td class="r" :class="{ bad: r.overdue > 0 }">{{ r.overdue }}</td>
                <td><div class="wo-bar"><div class="wo-bar-fill" :style="{ width: pct(r.completed, maxPersonCompleted) }"></div></div></td>
              </tr>
              <tr v-if="!byPerson.length"><td colspan="7" class="wo-empty">暂无数据，先在「即时派单」派几张工单。</td></tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- 按类别 -->
      <div class="wo-card">
        <div class="wo-card-h">按类别</div>
        <div class="wo-card-b">
          <table class="wo-tbl">
            <thead><tr><th>类别</th><th class="r">工单</th><th class="r">完成率</th><th class="r">平均时长</th></tr></thead>
            <tbody>
              <tr v-for="c in byCategory" :key="c.id">
                <td>{{ c.name }}</td>
                <td class="r">{{ c.total }}</td>
                <td class="r">{{ c.rate }}%</td>
                <td class="r dim">{{ c.avgDurText }}</td>
              </tr>
              <tr v-if="!byCategory.length"><td colspan="4" class="wo-empty">暂无数据</td></tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- 按部门 -->
      <div class="wo-card">
        <div class="wo-card-h">按部门</div>
        <div class="wo-card-b">
          <table class="wo-tbl">
            <thead><tr><th>部门</th><th class="r">参与</th><th class="r">完成</th><th class="r">超时</th></tr></thead>
            <tbody>
              <tr v-for="d in byDept" :key="d.name">
                <td>{{ d.name }}</td>
                <td class="r">{{ d.participated }}</td>
                <td class="r">{{ d.completed }}</td>
                <td class="r" :class="{ bad: d.overdue > 0 }">{{ d.overdue }}</td>
              </tr>
              <tr v-if="!byDept.length"><td colspan="4" class="wo-empty">暂无数据</td></tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- 按时间 -->
      <div class="wo-card wa-wide">
        <div class="wo-card-h">近 7 日趋势（派发 / 完成）</div>
        <div class="wo-card-b">
          <div class="wa-trend">
            <div v-for="d in byDay" :key="d.key" class="wa-trend-col">
              <div class="wa-trend-bars">
                <div class="wa-trend-bar dispatched" :style="{ height: barH(d.dispatched, maxDay) }" :title="'派发 ' + d.dispatched"></div>
                <div class="wa-trend-bar completed" :style="{ height: barH(d.completed, maxDay) }" :title="'完成 ' + d.completed"></div>
              </div>
              <div class="wa-trend-label">{{ d.label }}</div>
            </div>
          </div>
          <div class="wa-legend"><span class="dot dispatched"></span>派发<span class="dot completed"></span>完成</div>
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

const projectStore = useProjectStore()
const personnelMap = ref({})   // id -> { name, department_id }
const deptMap = ref({})        // id -> name
const tick = ref(0)            // 触发重算

function bump() { tick.value++ }

const orders = computed(() => { tick.value; return _db.orders.slice() })
const recipients = computed(() => { tick.value; return _db.recipients.slice() })
const events = computed(() => { tick.value; return _db.events.slice() })
const categories = computed(() => { tick.value; return listCategories() })

const ov = computed(() => {
  const all = orders.value
  const total = all.length
  const active = all.filter(o => ['dispatched', 'in_progress', 'paused'].includes(o.status)).length
  const completed = all.filter(o => o.status === 'completed').length
  const overdue = all.filter(o => isOverdue(o)).length
  const rate = total ? Math.round(completed / total * 100) : 0
  return { total, active, completed, overdue, rate }
})

// 工单 -> 是否逾期 映射
const orderById = computed(() => { const m = {}; orders.value.forEach(o => m[o.id] = o); return m })

const byPerson = computed(() => {
  const acc = {}
  function ensure(pid) {
    if (!acc[pid]) acc[pid] = { id: pid, participated: 0, completed: 0, overdue: 0, respSum: 0, respN: 0 }
    return acc[pid]
  }
  // 参与 + 响应时长 + 超时
  recipients.value.forEach(r => {
    const a = ensure(r.personnel_id)
    a.participated++
    if (r.delivered_at && r.read_at) {
      a.respSum += (new Date(r.read_at) - new Date(r.delivered_at)); a.respN++
    }
    const o = orderById.value[r.order_id]
    if (o && isOverdue(o)) a.overdue++
  })
  // 完成归因：complete 事件的 actor
  events.value.forEach(e => {
    if (e.action === 'complete' && e.actor_type === 'personnel') {
      ensure(e.actor_id).completed++
    }
  })
  return Object.values(acc).map(a => {
    const pm = personnelMap.value[a.id] || {}
    return {
      ...a,
      name: pm.name || ('#' + a.id),
      dept: pm.department_id ? (deptMap.value[pm.department_id] || '') : '',
      avgRespText: a.respN ? fmtDur(a.respSum / a.respN) : '—',
    }
  }).sort((x, y) => y.completed - x.completed || y.participated - x.participated)
})
const maxPersonCompleted = computed(() => Math.max(1, ...byPerson.value.map(r => r.completed)))

const byCategory = computed(() => {
  return categories.value.map(c => {
    const list = orders.value.filter(o => o.category_id === c.id)
    const done = list.filter(o => o.status === 'completed')
    const durs = done.filter(o => o.finished_at && o.dispatched_at).map(o => new Date(o.finished_at) - new Date(o.dispatched_at))
    const avg = durs.length ? durs.reduce((a, b) => a + b, 0) / durs.length : null
    return {
      id: c.id, name: c.name, total: list.length,
      rate: list.length ? Math.round(done.length / list.length * 100) : 0,
      avgDurText: avg != null ? fmtDur(avg) : '—',
    }
  }).filter(c => c.total > 0)
})

const byDept = computed(() => {
  const acc = {}
  function ensure(name) { if (!acc[name]) acc[name] = { name, participated: 0, completed: 0, overdue: 0 }; return acc[name] }
  byPerson.value.forEach(p => {
    const name = p.dept || '未分部门'
    const a = ensure(name)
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
const maxDay = computed(() => Math.max(1, ...byDay.value.flatMap(d => [d.dispatched, d.completed])))

function pct(v, max) { return Math.round((v / max) * 100) + '%' }
function barH(v, max) { return Math.round((v / max) * 100) + '%' }
function fmtDur(ms) {
  const min = Math.round(ms / 60000)
  if (min < 60) return min + ' 分'
  const h = Math.floor(min / 60), m = min % 60
  return m ? `${h} 时 ${m} 分` : `${h} 时`
}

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
/* 页面专属布局(仅排版，颜色全走 tokens / wo-skin) */
.wa-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.wa-wide { grid-column: 1 / -1; }

/* 近 7 日趋势柱状(颜色用 tokens) */
.wa-trend { display: flex; align-items: flex-end; gap: 14px; height: 140px; padding: 8px 4px 0; }
.wa-trend-col { flex: 1; display: flex; flex-direction: column; align-items: center; height: 100%; }
.wa-trend-bars { flex: 1; display: flex; align-items: flex-end; gap: 4px; width: 100%; justify-content: center; }
.wa-trend-bar { width: 22%; min-height: 2px; border-radius: 3px 3px 0 0; }
.wa-trend-bar.dispatched { background: #3b82f6; }
.wa-trend-bar.completed { background: var(--success); }
.wa-trend-label { font-size: 11px; color: var(--text-3); margin-top: 6px; font-family: var(--font-num); }
.wa-legend { display: flex; align-items: center; gap: 6px; font-size: 12px; color: var(--text-3); margin-top: 10px; }
.wa-legend .dot { width: 10px; height: 10px; border-radius: 2px; display: inline-block; }
.wa-legend .dot.dispatched { background: #3b82f6; margin-left: 8px; }
.wa-legend .dot.completed { background: var(--success); margin-left: 8px; }
</style>

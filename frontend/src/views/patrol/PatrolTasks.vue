<!-- src/views/patrol/PatrolTasks.vue — 巡更任务 日历 + 列表 (Phase 4 Task 4.1) -->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '巡更管理' }, { label: '巡更任务' }]" />
      <div class="tabs-bar">
        <button class="tab-btn" :class="{ active: tab === 'calendar' }" @click="tab = 'calendar'">任务日历</button>
        <button class="tab-btn" :class="{ active: tab === 'list' }" @click="tab = 'list'">任务列表 <span class="tab-num">{{ allTasks.length }}</span></button>
        <div class="tabs-actions">
          <button class="ctrl" @click="exportCsv">导出 CSV</button>
          <button class="ctrl ctrl-primary" @click="openCreate">+ 手动创建任务</button>
        </div>
      </div>

      <div v-if="tab === 'list'" class="toolbar">
        <div class="filters">
          <input v-model="filters.from" type="date" class="ctrl" />
          <span class="unit">至</span>
          <input v-model="filters.to" type="date" class="ctrl" />
          <NfSelect v-model="filters.status" :options="statusFilterOptions" placeholder="全部状态" compact />
          <NfSelect v-model="filters.assignee" :options="assigneeOptions" placeholder="全部执行人" compact />
        </div>
      </div>
    </template>

    <!-- ===== 日历 ===== -->
    <div v-if="tab === 'calendar'" class="cal-wrap">
      <div class="cal-main">
        <div class="cal-head">
          <button class="mini" @click="shiftMonth(-1)">‹</button>
          <span class="cal-month">{{ viewMonth.format('YYYY 年 M 月') }}</span>
          <button class="mini" @click="shiftMonth(1)">›</button>
          <button class="ctrl sm" @click="goToday">今日</button>
          <span class="legend"><i class="dot d-ok"></i>全部完成 <i class="dot d-partial"></i>进行中 <i class="dot d-err"></i>有异常/漏巡</span>
        </div>
        <div class="cal-grid">
          <div v-for="w in WEEK" :key="w" class="cal-wd">{{ w }}</div>
          <div v-for="c in calendarCells" :key="c.date" class="cal-cell"
               :class="{ out: !c.inMonth, today: c.isToday, sel: c.date === selectedDate }"
               @click="selectedDate = c.date">
            <span class="cal-day">{{ c.day }}</span>
            <span v-if="dayTasks(c.date).length" class="dot" :class="dayColor(dayTasks(c.date))"></span>
            <span v-if="dayTasks(c.date).length" class="cal-cnt">{{ dayTasks(c.date).length }}</span>
          </div>
        </div>
      </div>
      <aside class="cal-side">
        <div class="cs-head">{{ selectedDate }} · {{ selectedTasks.length }} 个任务</div>
        <div v-if="!selectedTasks.length" class="empty-mini">当日无任务</div>
        <div v-for="t in selectedTasks" :key="t.id" class="cs-task" @click="router.push('/patrol/tasks/' + t.id)">
          <div class="cst-row1"><span class="cst-name">{{ t.plan_name }}</span><span class="status-badge" :class="stClass(t.status)">{{ stLabel(t.status) }}</span></div>
          <div class="cst-row2 muted">{{ t.time_start }}–{{ t.time_end }} · {{ (t.assignee_names || []).join('、') }} · {{ t.checked_points }}/{{ t.total_points }}</div>
        </div>
      </aside>
    </div>

    <!-- ===== 列表 ===== -->
    <div v-else class="table-wrap">
      <table class="loc-tbl">
        <thead><tr>
          <th class="col-seq">#</th><th>日期</th><th>计划</th><th>执行人</th><th>时段</th><th>进度</th><th class="col-status">状态</th><th class="col-ops">操作</th>
        </tr></thead>
        <tbody>
          <template v-if="loading"><tr><td colspan="8" class="state-cell">加载中…</td></tr></template>
          <template v-else-if="!filteredTasks.length"><tr><td colspan="8" class="state-cell">暂无任务</td></tr></template>
          <template v-else>
            <tr v-for="(t, i) in pagedTasks" :key="t.id" class="row-main">
              <td class="col-seq muted">{{ (page - 1) * pageSize + i + 1 }}</td>
              <td>{{ t.task_date }}</td>
              <td><strong>{{ t.plan_name }}</strong></td>
              <td>{{ (t.assignee_names || []).join('、') || '—' }}</td>
              <td class="muted">{{ t.time_start }}–{{ t.time_end }}</td>
              <td class="muted">{{ t.checked_points }}/{{ t.total_points }}</td>
              <td class="col-status"><span class="status-badge" :class="stClass(t.status)">{{ stLabel(t.status) }}</span></td>
              <td class="col-ops"><button class="action-link" @click="router.push('/patrol/tasks/' + t.id)">查看</button></td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>

    <template #bottom>
      <NfPagination v-if="tab === 'list' && filteredTasks.length > 0" :total="filteredTasks.length" v-model:page="page" v-model:page-size="pageSize" />
    </template>
  </PageLayout>

  <!-- 手动创建任务 -->
  <Teleport to="body">
    <Transition name="fade">
      <div v-if="createVisible" class="modal-mask" @click.self="createVisible = false">
        <div class="modal">
          <div class="modal-h">手动创建任务</div>
          <div class="modal-b">
            <div class="frow"><label>日期</label><input v-model="cform.task_date" type="date" class="finput" /></div>
            <div class="frow"><label>路线</label><NfSelect v-model="cform.route_id" :options="routeOptions" placeholder="选择路线" compact /></div>
            <div class="frow"><label>执行人</label><NfSelect v-model="cform.assignee" :options="assigneePickOptions" placeholder="选择执行人" compact /></div>
            <div class="frow"><label>时段</label><input v-model="cform.time_start" type="time" class="finput sm" /> 至 <input v-model="cform.time_end" type="time" class="finput sm" /></div>
          </div>
          <div class="modal-f">
            <button class="ctrl" @click="createVisible = false">取消</button>
            <button class="ctrl ctrl-primary" @click="submitCreate">创建</button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>

  <NfToast v-model:visible="toast.visible" :message="toast.message" :type="toast.type" />
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import dayjs from 'dayjs'
import PageLayout from '../../components/PageLayout.vue'
import NfBreadcrumb from '../../components/NfBreadcrumb.vue'
import NfSelect from '../../components/NfSelect.vue'
import NfPagination from '../../components/NfPagination.vue'
import NfToast from '../../components/NfToast.vue'
import { patrolApi } from '../../api/patrol'
import { refData } from '../../services/patrol/refData'

const router = useRouter()
const toast = reactive({ visible: false, message: '', type: 'success' })
function showToast(message, type = 'success') { toast.message = message; toast.type = type; toast.visible = true }

const WEEK = ['一', '二', '三', '四', '五', '六', '日']
const STATUS_META = {
  completed: { label: '完成', cls: 'enabled' }, exception: { label: '异常', cls: 'err' }, missed: { label: '漏巡', cls: 'err' },
  in_progress: { label: '进行中', cls: 'info' }, pending: { label: '待开始', cls: 'disabled' }, skipped: { label: '跳过', cls: 'disabled' }, cancelled: { label: '已取消', cls: 'disabled' },
}
function stLabel(s) { return STATUS_META[s]?.label || s }
function stClass(s) { return STATUS_META[s]?.cls || 'disabled' }

const tab = ref('calendar')
const allTasks = ref([])
const routes = ref([])
const persons = ref([])
const loading = ref(false)

const statusFilterOptions = [
  { value: '', label: '全部状态' },
  ...Object.entries(STATUS_META).map(([v, m]) => ({ value: v, label: m.label })),
]
const assigneeOptions = computed(() => [{ value: '', label: '全部执行人' }, ...persons.value.map(p => ({ value: p.name, label: p.name }))])
const assigneePickOptions = computed(() => persons.value.map(p => ({ value: p.id, label: p.name })))
const routeOptions = computed(() => routes.value.map(r => ({ value: r.id, label: r.name })))

// ---- calendar ----
const viewMonth = ref(dayjs().startOf('month'))
const selectedDate = ref(dayjs().format('YYYY-MM-DD'))
function shiftMonth(d) { viewMonth.value = viewMonth.value.add(d, 'month') }
function goToday() { viewMonth.value = dayjs().startOf('month'); selectedDate.value = dayjs().format('YYYY-MM-DD') }
const calendarCells = computed(() => {
  const start = viewMonth.value.startOf('month')
  const lead = (start.day() + 6) % 7
  const gridStart = start.subtract(lead, 'day')
  const cells = []
  for (let i = 0; i < 42; i++) {
    const d = gridStart.add(i, 'day')
    cells.push({ date: d.format('YYYY-MM-DD'), day: d.date(), inMonth: d.month() === start.month(), isToday: d.format('YYYY-MM-DD') === dayjs().format('YYYY-MM-DD') })
  }
  return cells
})
const tasksByDate = computed(() => {
  const m = {}
  for (const t of allTasks.value) { (m[t.task_date] = m[t.task_date] || []).push(t) }
  return m
})
function dayTasks(date) { return tasksByDate.value[date] || [] }
function dayColor(ts) {
  if (ts.some(t => ['missed', 'exception'].includes(t.status))) return 'd-err'
  if (ts.every(t => t.status === 'completed')) return 'd-ok'
  return 'd-partial'
}
const selectedTasks = computed(() => dayTasks(selectedDate.value))

// ---- list ----
const filters = reactive({ from: '', to: '', status: '', assignee: '' })
const page = ref(1)
const pageSize = ref(10)
const filteredTasks = computed(() => {
  return allTasks.value.filter(t => {
    if (filters.from && t.task_date < filters.from) return false
    if (filters.to && t.task_date > filters.to) return false
    if (filters.status && t.status !== filters.status) return false
    if (filters.assignee && !(t.assignee_names || []).includes(filters.assignee)) return false
    return true
  }).sort((a, b) => b.task_date.localeCompare(a.task_date))
})
const pagedTasks = computed(() => { const s = (page.value - 1) * pageSize.value; return filteredTasks.value.slice(s, s + pageSize.value) })

function exportCsv() {
  const rows = [['日期', '计划', '执行人', '时段', '进度', '状态']]
  filteredTasks.value.forEach(t => rows.push([t.task_date, t.plan_name, (t.assignee_names || []).join('、'), `${t.time_start}-${t.time_end}`, `${t.checked_points}/${t.total_points}`, stLabel(t.status)]))
  const csv = '﻿' + rows.map(r => r.map(c => `"${String(c).replace(/"/g, '""')}"`).join(',')).join('\n')
  const blob = new Blob([csv], { type: 'text/csv;charset=utf-8' })
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = `巡更任务_${dayjs().format('YYYYMMDD')}.csv`; a.click(); URL.revokeObjectURL(a.href)
}

// ---- manual create ----
const createVisible = ref(false)
const cform = reactive({ task_date: dayjs().format('YYYY-MM-DD'), route_id: '', assignee: '', time_start: '09:00', time_end: '12:00' })
function openCreate() { Object.assign(cform, { task_date: dayjs().format('YYYY-MM-DD'), route_id: '', assignee: '', time_start: '09:00', time_end: '12:00' }); createVisible.value = true }
async function submitCreate() {
  if (!cform.route_id || !cform.assignee) { showToast('请选择路线与执行人', 'error'); return }
  const r = routes.value.find(x => x.id === cform.route_id)
  const p = persons.value.find(x => x.id === cform.assignee)
  await patrolApi.tasks.create({
    plan_id: null, plan_name: '手动任务', task_date: cform.task_date, route_ids: [cform.route_id],
    assignee_ids: [cform.assignee], assignee_names: [p?.name || ''], time_start: cform.time_start, time_end: cform.time_end,
    status: 'pending', total_points: (r?.points || []).length, checked_points: 0, remark: '手动创建',
  })
  createVisible.value = false
  showToast('任务已创建')
  await load()
}

async function load() {
  loading.value = true
  try {
    const [ts, rs, ps] = await Promise.all([patrolApi.tasks.list(), patrolApi.routes.list(), refData.personnel()])
    allTasks.value = ts || []; routes.value = rs || []; persons.value = ps || []
  } catch (e) { console.error('[PatrolTasks] load', e) }
  finally { loading.value = false }
}
onMounted(load)
</script>

<style scoped>
.tabs-bar { display: flex; gap: 4px; align-items: center; border-bottom: 1px solid var(--border-light); margin: 0 0 12px; }
.tab-btn { display: inline-flex; align-items: center; gap: 6px; padding: 10px 16px; border: none; background: transparent; font-size: 13px; color: var(--text-3); cursor: pointer; border-bottom: 2px solid transparent; margin-bottom: -1px; font-family: var(--font-cn); }
.tab-btn.active { color: var(--text); font-weight: 600; border-bottom-color: var(--accent); }
.tab-num { display: inline-flex; align-items: center; justify-content: center; min-width: 18px; height: 18px; padding: 0 6px; border-radius: 9px; background: var(--surface); font-size: 11px; color: var(--text-3); }
.tabs-actions { display: inline-flex; gap: 8px; margin-left: auto; padding: 4px 0 6px; }
.toolbar { display: flex; gap: 12px; margin-bottom: 8px; }
.filters { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.unit { font-size: 12px; color: var(--text-3); }

.ctrl { display: inline-flex; align-items: center; gap: 6px; height: 32px; padding: 0 12px; border-radius: var(--radius-sm); border: 1px solid var(--border); background: var(--white); color: var(--text); font-size: 13px; font-family: var(--font-cn); cursor: pointer; }
.ctrl:hover { background: var(--surface); }
.ctrl.sm { height: 28px; padding: 0 10px; font-size: 12px; }
.ctrl-primary { background: var(--black); color: var(--bg); border-color: var(--black); font-weight: 600; }

/* calendar */
.cal-wrap { display: flex; gap: 16px; font-family: var(--font-cn); }
.cal-main { flex: 1; min-width: 0; }
.cal-head { display: flex; align-items: center; gap: 10px; margin-bottom: 10px; }
.cal-month { font-size: 15px; font-weight: 600; color: var(--text); min-width: 130px; text-align: center; }
.mini { width: 28px; height: 28px; border: 1px solid var(--border); background: var(--white); border-radius: 6px; cursor: pointer; font-size: 16px; color: var(--text-2); }
.legend { margin-left: auto; font-size: 11.5px; color: var(--text-3); display: inline-flex; align-items: center; gap: 6px; }
.legend .dot { margin-left: 8px; }
.cal-grid { display: grid; grid-template-columns: repeat(7, 1fr); gap: 1px; background: var(--border-light); border: 1px solid var(--border-light); border-radius: var(--radius-sm); overflow: hidden; }
.cal-wd { background: var(--surface); text-align: center; padding: 7px 0; font-size: 12px; color: var(--text-3); }
.cal-cell { background: var(--white); min-height: 64px; padding: 6px 8px; cursor: pointer; position: relative; display: flex; flex-direction: column; gap: 4px; }
.cal-cell:hover { background: var(--surface-hover); }
.cal-cell.out { background: #fafafa; }
.cal-cell.out .cal-day { color: var(--text-3); opacity: .5; }
.cal-cell.today .cal-day { background: var(--accent); color: #fff; border-radius: 50%; width: 22px; height: 22px; display: inline-flex; align-items: center; justify-content: center; }
.cal-cell.sel { outline: 2px solid var(--accent); outline-offset: -2px; }
.cal-day { font-size: 13px; color: var(--text); font-family: var(--font-num); }
.cal-cnt { position: absolute; right: 8px; top: 6px; font-size: 11px; color: var(--text-3); }
.dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
.d-ok { background: var(--success); } .d-partial { background: #f59e0b; } .d-err { background: #ef4444; }

.cal-side { width: 280px; flex-shrink: 0; border: 1px solid var(--border-light); border-radius: var(--radius-sm); overflow: hidden; align-self: flex-start; }
.cs-head { padding: 10px 14px; font-size: 13px; font-weight: 600; background: var(--surface); border-bottom: 1px solid var(--border-light); }
.cs-task { padding: 10px 14px; border-bottom: 1px solid var(--border-light); cursor: pointer; }
.cs-task:hover { background: var(--surface-hover); }
.cst-row1 { display: flex; align-items: center; justify-content: space-between; }
.cst-name { font-size: 13px; font-weight: 600; color: var(--text); }
.cst-row2 { font-size: 11.5px; margin-top: 3px; }
.empty-mini { padding: 24px; text-align: center; color: var(--text-3); font-size: 12.5px; }

/* table */
.table-wrap { width: 100%; }
.loc-tbl { width: 100%; border-collapse: separate; border-spacing: 0; font-size: 13px; font-family: var(--font-cn); background: var(--white); }
.loc-tbl thead th { position: sticky; top: 0; z-index: 1; background: var(--surface); text-align: left; font-weight: 600; font-size: 12px; color: var(--text-3); padding: 10px; border-bottom: 1px solid var(--border-light); white-space: nowrap; }
.loc-tbl tbody td { padding: 10px; border-bottom: 1px solid var(--border-light); color: var(--text); background: var(--white); white-space: nowrap; }
.loc-tbl tbody tr.row-main:hover td { background: var(--surface-hover); }
.loc-tbl .state-cell { text-align: center; padding: 60px 10px; color: var(--text-3); }
.col-seq { width: 4%; } .col-status { width: 9%; } .col-ops { width: 10%; white-space: nowrap; }
.muted { color: var(--text-3); }
.action-link { font-size: 12.5px; font-weight: 500; color: var(--accent); cursor: pointer; padding: 4px 8px; border-radius: 4px; background: none; border: none; font-family: var(--font-cn); }
.action-link:hover { background: var(--surface); }

.status-badge { display: inline-flex; align-items: center; gap: 5px; padding: 2px 9px; border-radius: 12px; font-size: 11.5px; font-weight: 550; white-space: nowrap; }
.status-badge::before { content: ''; width: 6px; height: 6px; border-radius: 50%; }
.status-badge.enabled { background: var(--success-bg); color: var(--success); } .status-badge.enabled::before { background: var(--success); }
.status-badge.err { background: #fef2f2; color: #b91c1c; } .status-badge.err::before { background: #ef4444; }
.status-badge.info { background: #eff6ff; color: #1d4ed8; } .status-badge.info::before { background: #3b82f6; }
.status-badge.disabled { background: var(--surface); color: var(--text-3); } .status-badge.disabled::before { background: var(--text-3); }

/* modal */
.modal-mask { position: fixed; inset: 0; background: rgba(15,23,42,0.4); display: flex; align-items: center; justify-content: center; z-index: 1000; }
.modal { width: 420px; background: var(--white); border-radius: var(--radius); overflow: hidden; box-shadow: 0 16px 48px rgba(8,15,40,0.24); font-family: var(--font-cn); }
.modal-h { padding: 14px 18px; font-size: 14px; font-weight: 600; border-bottom: 1px solid var(--border-light); }
.modal-b { padding: 16px 18px; }
.modal-b .frow { display: flex; align-items: center; gap: 10px; margin-bottom: 14px; }
.modal-b label { width: 56px; font-size: 13px; color: var(--text-2); }
.finput { height: 32px; padding: 0 10px; border: 1px solid var(--border); border-radius: var(--radius-sm); font-size: 13px; outline: none; flex: 1; }
.finput.sm { flex: none; width: 110px; }
.finput:focus { border-color: var(--accent); }
.modal-f { padding: 12px 18px; display: flex; justify-content: flex-end; gap: 8px; border-top: 1px solid var(--border-light); }
.fade-enter-active, .fade-leave-active { transition: opacity .15s; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
</style>

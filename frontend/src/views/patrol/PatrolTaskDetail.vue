<!-- src/views/patrol/PatrolTaskDetail.vue — 巡更任务 详情 (Phase 4 Task 4.2) -->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '巡更管理' }, { label: '巡更任务', to: '/patrol/tasks' }, { label: task ? task.plan_name : '任务详情' }]" />
      <div class="dt-topbar">
        <button class="ctrl" @click="router.push('/patrol/tasks')">← 返回</button>
        <div class="dt-title" v-if="task">{{ task.plan_name }} · {{ task.task_date }}
          <span class="status-badge" :class="stClass(task.status)">{{ stLabel(task.status) }}</span>
        </div>
        <span class="spacer"></span>
        <button class="ctrl" v-if="task && !['completed','cancelled'].includes(task.status)" @click="cancelTask">取消任务</button>
      </div>
    </template>

    <div v-if="!task" class="state-cell">{{ loading ? '加载中…' : '未找到任务' }}</div>
    <div v-else class="dt-body">
      <div class="card">
        <div class="card-h">基本信息</div>
        <div class="kv-grid">
          <div class="kv"><span class="k">计划</span><span class="v">{{ task.plan_name }}</span></div>
          <div class="kv"><span class="k">执行人</span><span class="v">{{ (task.assignee_names || []).join('、') || '—' }}</span></div>
          <div class="kv"><span class="k">日期</span><span class="v">{{ task.task_date }}</span></div>
          <div class="kv"><span class="k">时段</span><span class="v">{{ task.time_start }}–{{ task.time_end }}</span></div>
          <div class="kv"><span class="k">进度</span><span class="v">{{ task.checked_points }}/{{ task.total_points }} 点</span></div>
          <div class="kv"><span class="k">备注</span><span class="v">{{ task.remark || '—' }}</span></div>
        </div>
      </div>

      <div class="card">
        <div class="card-h">打卡明细</div>
        <table class="mini-tbl">
          <thead><tr><th>顺序</th><th>巡更点</th><th>预期到点</th><th>实际打卡</th><th>状态</th><th>打卡方式</th><th>信号 / 精度</th><th>备注</th></tr></thead>
          <tbody>
            <tr v-if="!detailRows.length"><td colspan="8" class="state-cell sm">无路线点位信息</td></tr>
            <tr v-for="(r, i) in detailRows" :key="i">
              <td class="muted">{{ i + 1 }}</td>
              <td><strong>{{ r.name }}</strong></td>
              <td class="muted">{{ r.expected_time || '—' }}</td>
              <td :class="{ muted: !r.check_time }">{{ r.check_time || '未打卡' }}</td>
              <td><span class="rec-badge" :class="r.recClass">{{ r.recLabel }}</span></td>
              <td><span class="method" :class="r.method">{{ r.method === 'gps' ? 'GPS打卡' : '蓝牙打卡' }}</span></td>
              <td class="muted">{{ r.signalText }}<span v-if="r.accLabel !== '—'" class="acc" :class="r.accClass">{{ r.accLabel }}</span></td>
              <td class="muted">{{ r.remark || '—' }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="card">
        <div class="card-h">巡更轨迹（计划 vs 实走）</div>
        <PatrolRouteMap :routes="taskRoutes" :records="records" :task-status="task?.status" :staff-position="task?.current_pos || null" @exception-click="onTrajException" />
      </div>

      <div class="card">
        <div class="card-h">关联异常 <span class="muted">{{ taskExceptions.length }}</span>
          <span class="spacer"></span>
          <button class="action-link" @click="router.push('/patrol/exceptions')">异常处置 →</button>
        </div>
        <div v-if="!taskExceptions.length" class="empty-mini">无关联异常</div>
        <table v-else class="mini-tbl">
          <thead><tr><th>类型</th><th>点位</th><th>严重</th><th>状态</th><th>描述</th></tr></thead>
          <tbody>
            <tr v-for="ex in taskExceptions" :key="ex.id" class="clk" @click="router.push('/patrol/exceptions')">
              <td><span class="ex-type">{{ exTypeLabel(ex.type) }}</span></td>
              <td>{{ ex.checkpoint_name }}</td>
              <td><span class="sev" :class="ex.severity">{{ sevLabel(ex.severity) }}</span></td>
              <td class="muted">{{ exStatusLabel(ex.status) }}</td>
              <td class="muted">{{ ex.description }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </PageLayout>

  <NfToast v-model:visible="toast.visible" :message="toast.message" :type="toast.type" />
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import PageLayout from '../../components/PageLayout.vue'
import NfBreadcrumb from '../../components/NfBreadcrumb.vue'
import NfToast from '../../components/NfToast.vue'
import { patrolApi } from '../../api/patrol'
import PatrolRouteMap from '../../components/patrol/PatrolRouteMap.vue'

const route = useRoute()
const router = useRouter()
const taskId = computed(() => route.params.id)

const toast = reactive({ visible: false, message: '', type: 'success' })
function showToast(message, type = 'success') { toast.message = message; toast.type = type; toast.visible = true }

const STATUS_META = {
  completed: { label: '完成', cls: 'enabled' }, exception: { label: '异常', cls: 'err' }, missed: { label: '漏巡', cls: 'err' },
  in_progress: { label: '进行中', cls: 'info' }, pending: { label: '待开始', cls: 'disabled' }, skipped: { label: '跳过', cls: 'disabled' }, cancelled: { label: '已取消', cls: 'disabled' },
}
function stLabel(s) { return STATUS_META[s]?.label || s }
function stClass(s) { return STATUS_META[s]?.cls || 'disabled' }
const EX_TYPE = { missed: '漏检', delayed: '迟到', skip: '跳点', overtime: '超时', suspicious: '轨迹异常', report: '上报', duplicate: '重复打卡' }
function exTypeLabel(t) { return EX_TYPE[t] || t }
function sevLabel(s) { return ({ high: '高', medium: '中', low: '低' })[s] || s }
function exStatusLabel(s) { return ({ pending: '待处理', handled: '已处理', closed: '已关闭' })[s] || s }

const task = ref(null)
const plansMap = ref({})
const routeMap = ref({})
const checkpointMap = ref({})
const records = ref([])
const exceptions = ref([])
const loading = ref(false)

// ordered route points -> merge records
const orderedPoints = computed(() => {
  if (!task.value) return []
  let routeIds = task.value.route_ids
  if ((!routeIds || !routeIds.length) && task.value.plan_id) {
    const pl = plansMap.value[task.value.plan_id]
    routeIds = pl ? (pl.exec_order && pl.exec_order.length ? pl.exec_order : pl.route_ids) : []
  }
  const pts = []
  for (const rid of (routeIds || [])) {
    const r = routeMap.value[rid]; if (!r) continue
    for (const p of (r.points || [])) {
      const cp = checkpointMap.value[p.checkpoint_id]
      pts.push({ checkpoint_id: p.checkpoint_id, name: cp?.name || p.checkpoint_id })
    }
  }
  return pts
})
const detailRows = computed(() => {
  return orderedPoints.value.map(pt => {
    const rec = records.value.find(r => r.checkpoint_id === pt.checkpoint_id)
    const cp = checkpointMap.value[pt.checkpoint_id]
    const isOutdoor = cp && cp.point_type === 'outdoor'
    const method = isOutdoor ? 'gps' : 'beacon'
    let signalText = '—', accLabel = '—', accClass = ''
    if (rec) {
      if (isOutdoor) { const a = rec.gps_accuracy; if (a != null) { signalText = '±' + a + 'm'; accLabel = a <= 10 ? '高' : a <= 30 ? '中' : '弱'; accClass = a <= 10 ? 'acc-ok' : a <= 30 ? 'acc-mid' : 'acc-low' } }
      else { const r = rec.beacon_rssi; if (r != null) { signalText = r + 'dBm'; accLabel = r >= -70 ? '高' : r >= -80 ? '中' : '弱'; accClass = r >= -70 ? 'acc-ok' : r >= -80 ? 'acc-mid' : 'acc-low' } }
    }
    let recLabel = '未打卡', recClass = 'pending'
    if (rec) { if (rec.status === 'exception') { recLabel = '异常'; recClass = 'err' } else { recLabel = '正常'; recClass = 'ok' } }
    return { name: pt.name, expected_time: rec?.expected_time, check_time: rec?.check_time, recLabel, recClass, method, signalText, accLabel, accClass, remark: rec?.remark }
  })
})
const taskExceptions = computed(() => exceptions.value.filter(e => e.task_id === taskId.value))
function onTrajException(cpId) {
  const ex = exceptions.value.find(e => e.task_id === taskId.value && e.checkpoint_id === cpId)
  router.push('/patrol/exceptions' + (ex ? '?open=' + ex.id : ''))
}

const taskRoutes = computed(() => {
  if (!task.value) return []
  let ids = task.value.route_ids
  if ((!ids || !ids.length) && task.value.plan_id) { const pl = plansMap.value[task.value.plan_id]; ids = pl ? (pl.exec_order && pl.exec_order.length ? pl.exec_order : pl.route_ids) : [] }
  return (ids || []).map(id => routeMap.value[id]).filter(Boolean)
})
async function load() {
  loading.value = true
  try {
    const [t, plans, routes, cps, recs, exs] = await Promise.all([
      patrolApi.tasks.get(taskId.value), patrolApi.plans.list(), patrolApi.routes.list(),
      patrolApi.checkpoints.list(), patrolApi.tasks.records(taskId.value), patrolApi.exceptions.list(),
    ])
    task.value = t
    const pm = {}; (plans || []).forEach(p => { pm[p.id] = p }); plansMap.value = pm
    const rm = {}; (routes || []).forEach(r => { rm[r.id] = r }); routeMap.value = rm
    const cm = {}; (cps || []).forEach(c => { cm[c.id] = c }); checkpointMap.value = cm
    records.value = recs || []
    exceptions.value = exs || []
  } catch (e) { console.error('[TaskDetail] load', e) }
  finally { loading.value = false }
}
async function cancelTask() {
  try { await patrolApi.tasks.update(task.value.id, { status: 'cancelled' }); task.value.status = 'cancelled'; showToast('任务已取消') }
  catch { showToast('操作失败', 'error') }
}
onMounted(load)
</script>

<style scoped>
.dt-topbar { display: flex; align-items: center; gap: 10px; padding: 6px 0 10px; }
.dt-title { font-size: 16px; font-weight: 600; color: var(--text); display: inline-flex; align-items: center; gap: 10px; font-family: var(--font-cn); }
.spacer { flex: 1; }
.ctrl { display: inline-flex; align-items: center; height: 32px; padding: 0 14px; border-radius: var(--radius-sm); border: 1px solid var(--border); background: var(--white); color: var(--text); font-size: 13px; font-family: var(--font-cn); cursor: pointer; }
.ctrl:hover { background: var(--surface); }
.state-cell { text-align: center; padding: 60px; color: var(--text-3); }
.state-cell.sm { padding: 24px; }

.dt-body { font-family: var(--font-cn); display: flex; flex-direction: column; gap: 16px; padding-bottom: 24px; }
.card { background: var(--white); border: 1px solid var(--border-light); border-radius: var(--radius); overflow: hidden; }
.card-h { padding: 12px 16px; font-size: 13px; font-weight: 600; color: var(--text); border-bottom: 1px solid var(--border-light); background: var(--surface); display: flex; align-items: center; gap: 8px; }
.kv-grid { display: grid; grid-template-columns: repeat(2, 1fr); }
.kv { display: flex; gap: 12px; padding: 11px 16px; border-bottom: 1px solid var(--border-light); font-size: 13px; }
.kv .k { width: 70px; flex-shrink: 0; color: var(--text-3); }
.kv .v { color: var(--text); }

.mini-tbl { width: 100%; border-collapse: separate; border-spacing: 0; font-size: 13px; }
.mini-tbl thead th { text-align: left; font-size: 12px; color: var(--text-3); font-weight: 600; padding: 9px 16px; border-bottom: 1px solid var(--border-light); }
.mini-tbl tbody td { padding: 9px 16px; border-bottom: 1px solid var(--border-light); color: var(--text); }
.mini-tbl tbody tr:last-child td { border-bottom: none; }
.mini-tbl tbody tr.clk { cursor: pointer; }
.mini-tbl tbody tr.clk:hover td { background: var(--surface-hover); }
.muted { color: var(--text-3); }
.empty-mini { padding: 20px; text-align: center; color: var(--text-3); font-size: 12.5px; }
.action-link { font-size: 12.5px; font-weight: 500; color: var(--accent); cursor: pointer; padding: 2px 6px; border-radius: 4px; background: none; border: none; font-family: var(--font-cn); }
.action-link:hover { background: var(--surface); }

.rec-badge { display: inline-flex; padding: 2px 8px; border-radius: 10px; font-size: 11px; font-weight: 550; }
.rec-badge.ok { background: var(--success-bg); color: var(--success); }
.rec-badge.err { background: #fef2f2; color: #b91c1c; }
.rec-badge.pending { background: var(--surface); color: var(--text-3); }
.method { display: inline-flex; padding: 2px 8px; border-radius: 10px; font-size: 11px; font-weight: 550; }
.method.gps { background: #eff6ff; color: #1d4ed8; }
.method.beacon { background: #ecfeff; color: #0e7490; }
.acc { display: inline-flex; margin-left: 6px; padding: 1px 6px; border-radius: 8px; font-size: 10.5px; font-weight: 600; }
.acc.acc-ok { background: #ecfdf5; color: #047857; }
.acc.acc-mid { background: #fffbeb; color: #b45309; }
.acc.acc-low { background: #fef2f2; color: #b91c1c; }

.ex-type { display: inline-flex; padding: 2px 8px; border-radius: 10px; font-size: 11px; background: #eef2ff; color: #4338ca; }
.sev { display: inline-flex; padding: 1px 7px; border-radius: 10px; font-size: 11px; }
.sev.high { background: #fef2f2; color: #b91c1c; } .sev.medium { background: #fffbeb; color: #b45309; } .sev.low { background: var(--surface); color: var(--text-3); }

.status-badge { display: inline-flex; align-items: center; gap: 5px; padding: 2px 9px; border-radius: 12px; font-size: 11.5px; font-weight: 550; }
.status-badge::before { content: ''; width: 6px; height: 6px; border-radius: 50%; }
.status-badge.enabled { background: var(--success-bg); color: var(--success); } .status-badge.enabled::before { background: var(--success); }
.status-badge.err { background: #fef2f2; color: #b91c1c; } .status-badge.err::before { background: #ef4444; }
.status-badge.info { background: #eff6ff; color: #1d4ed8; } .status-badge.info::before { background: #3b82f6; }
.status-badge.disabled { background: var(--surface); color: var(--text-3); } .status-badge.disabled::before { background: var(--text-3); }
</style>

<template>
  <div class="patrol-tasks-page">
    <!-- Page Header -->
    <div class="page-header">
      <h1 class="page-title">巡更列表</h1>
      <button class="btn-primary" @click="openCreateModal">
        <Plus :size="16" />
        新建
      </button>
    </div>

    <!-- Dashboard Stat Cards -->
    <div class="stat-cards-row">
      <!-- Card 1: 今日完成情况 -->
      <div class="stat-card">
        <div class="stat-card-title">
          <ClipboardCheck :size="16" class="card-icon" />
          今日巡更完成情况
        </div>
        <div class="stat-metrics">
          <div class="stat-metric">
            <span class="stat-metric-value neutral font-num">{{ today.total_tasks ?? '\u2014' }}</span>
            <span class="stat-metric-label">总任务数</span>
          </div>
          <div class="stat-metric">
            <span class="stat-metric-value success-color font-num">{{ today.completed ?? '\u2014' }}</span>
            <span class="stat-metric-label">已完成</span>
          </div>
          <div class="stat-metric">
            <span class="stat-metric-value warning-color font-num">{{ today.running ?? '\u2014' }}</span>
            <span class="stat-metric-label">执行中</span>
          </div>
        </div>
      </div>
      <!-- Card 2: 今日点位打卡量 -->
      <div class="stat-card">
        <div class="stat-card-title">
          <MapPinCheck :size="16" class="card-icon" />
          今日点位打卡量
        </div>
        <div class="stat-metrics">
          <div class="stat-metric">
            <span class="stat-metric-value neutral font-num">{{ today.total_checkpoints ?? '\u2014' }}</span>
            <span class="stat-metric-label">应打卡点位</span>
          </div>
          <div class="stat-metric">
            <span class="stat-metric-value font-num">{{ today.checked_checkpoints ?? '\u2014' }}</span>
            <span class="stat-metric-label">已打卡点位</span>
          </div>
        </div>
      </div>
      <!-- Card 3: 累计统计 -->
      <div class="stat-card">
        <div class="stat-card-title">
          <BarChart2 :size="16" class="card-icon" />
          累计巡更情况统计
        </div>
        <div class="stat-metrics">
          <div class="stat-metric">
            <span class="stat-metric-value neutral font-num">{{ cumulative.total_tasks ?? '\u2014' }}</span>
            <span class="stat-metric-label">累计任务</span>
          </div>
          <div class="stat-metric">
            <span class="stat-metric-value font-num">{{ cumulative.total_checkins ?? '\u2014' }}</span>
            <span class="stat-metric-label">累计打卡</span>
          </div>
          <div class="stat-metric">
            <span class="stat-metric-value warning-color font-num">{{ cumulative.pending_exceptions ?? '\u2014' }}</span>
            <span class="stat-metric-label">待处理异常</span>
          </div>
        </div>
      </div>
    </div>

    <!-- Filter Bar -->
    <div class="filter-bar">
      <div class="filter-group">
        <span class="filter-label">巡更人员</span>
        <NfSelect
          v-model="filterPersonnel"
          :options="personnelFilterOptions"
          placeholder="全部"
          compact
        />
      </div>
      <div class="filter-group">
        <span class="filter-label">巡更类型</span>
        <NfSelect
          v-model="filterType"
          :options="typeFilterOptions"
          placeholder="全部"
          compact
        />
      </div>
      <div class="filter-group">
        <span class="filter-label">巡更日期</span>
        <input v-model="filterDate" class="filter-input" type="date" />
      </div>
      <div class="filter-group">
        <span class="filter-label">巡更状态</span>
        <NfSelect
          v-model="filterTaskStatus"
          :options="statusFilterOptions"
          placeholder="全部"
          compact
        />
      </div>
      <div class="filter-divider"></div>
      <div class="filter-actions">
        <button class="btn-filter primary" @click="doSearch">
          <Search :size="14" />
          查询
        </button>
        <button class="btn-filter secondary" @click="resetFilters">
          <RotateCcw :size="14" />
          重置
        </button>
        <button class="btn-filter primary" @click="handleExport">
          <Download :size="14" />
          导出报表
        </button>
      </div>
    </div>

    <!-- Data Table -->
    <div class="data-table">
      <div class="table-header">
        <span>任务ID</span>
        <span>任务名称</span>
        <span>巡更人员</span>
        <span>开始时间</span>
        <span>结束时间</span>
        <span>状态</span>
        <span>操作</span>
      </div>
      <div v-if="currentTasks.length === 0" class="empty-state">
        <ClipboardList :size="48" class="icon" />
        <p>暂无巡更任务</p>
      </div>
      <div
        v-for="task in currentTasks"
        :key="task.id"
        class="table-row"
      >
        <div class="table-cell id-col">#{{ task.id }}</div>
        <div class="table-cell name-col">
          <span class="task-type-tag" :class="typeMap[task.type]?.cls || 'adhoc'" style="margin-right:6px">
            {{ typeMap[task.type]?.label || task.type }}
          </span>
          {{ task.name }}
        </div>
        <div class="table-cell muted" :title="(task.member_names || []).join('、')">{{ memberLabel(task) }}</div>
        <div class="table-cell muted font-num">{{ fmtDatetime(task.time_start) }}</div>
        <div class="table-cell muted font-num">{{ fmtDatetime(task.time_end) }}</div>
        <div class="table-cell">
          <span class="status-badge" :class="statusMap[task.status]?.cls || 'pending'">
            {{ statusMap[task.status]?.label || task.status }}
          </span>
        </div>
        <div class="table-cell table-actions">
          <button class="action-link" @click="viewTask(task.id)">查看</button>
        </div>
      </div>
    </div>

    <!-- Pagination -->
    <div class="pagination" v-if="currentTasks.length > 0">
      <span class="pagination-info">共计 <span class="font-num">{{ currentTasks.length }}</span> 条</span>
    </div>

    <!-- Detail Modal -->
    <div class="dialog-mask" v-if="detailVisible" @click.self="detailVisible = false">
      <div class="dialog detail-dialog">
        <div class="dialog-header">
          <h3>{{ detailTitle }}</h3>
          <button class="btn-icon" @click="detailVisible = false"><X :size="18" /></button>
        </div>
        <div class="detail-body-wrapper">
          <div class="detail-layout">
            <!-- Left pane -->
            <div class="detail-pane left">
              <div class="detail-section-title">任务信息</div>
              <div class="detail-info-row">
                <span class="detail-info-label">任务ID</span>
                <span class="detail-info-value">#{{ detailTask.id }}</span>
              </div>
              <div class="detail-info-row">
                <span class="detail-info-label">任务名称</span>
                <span class="detail-info-value">{{ detailTask.name || '\u2014' }}</span>
              </div>
              <div class="detail-info-row">
                <span class="detail-info-label">计划ID</span>
                <span class="detail-info-value">{{ detailTask.plan_id ? '#' + detailTask.plan_id : '\u2014（临时任务）' }}</span>
              </div>
              <div class="detail-info-row">
                <span class="detail-info-label">巡更路线</span>
                <span class="detail-info-value">{{ detailTask.route_name || '\u2014' }}</span>
              </div>
              <div class="detail-info-row">
                <span class="detail-info-label">开始时间</span>
                <span class="detail-info-value">{{ fmtDatetime(detailTask.time_start) }}</span>
              </div>
              <div class="detail-info-row">
                <span class="detail-info-label">结束时间</span>
                <span class="detail-info-value">{{ fmtDatetime(detailTask.time_end) }}</span>
              </div>
              <div class="detail-info-row">
                <span class="detail-info-label">任务类型</span>
                <span class="detail-info-value">
                  <span class="task-type-tag" :class="typeMap[detailTask.type]?.cls || 'adhoc'">
                    {{ typeMap[detailTask.type]?.label || detailTask.type || '\u2014' }}
                  </span>
                </span>
              </div>
              <div class="detail-info-row">
                <span class="detail-info-label">当前状态</span>
                <span class="detail-info-value">
                  <span class="status-badge" :class="statusMap[detailTask.status]?.cls || 'pending'">
                    {{ statusMap[detailTask.status]?.label || detailTask.status || '\u2014' }}
                  </span>
                </span>
              </div>
              <div class="detail-divider"></div>
              <div class="detail-section-title">人员信息</div>
              <div class="detail-info-row">
                <span class="detail-info-label">姓名</span>
                <span class="detail-info-value">{{ (detailTask.member_names || []).join('、') || '\u2014' }}</span>
              </div>
              <div class="detail-info-row">
                <span class="detail-info-label">人数</span>
                <span class="detail-info-value">{{ (detailTask.member_ids || []).length }}</span>
              </div>
            </div>
            <!-- Right pane -->
            <div class="detail-pane">
              <div class="detail-section-title">事件时间线</div>
              <ul class="checkin-list" v-if="detailCheckins.length > 0">
                <li v-for="(c, idx) in detailCheckins" :key="idx" class="checkin-item">
                  <span class="event-tag" :class="eventTypeMap[c.event_type]?.cls || 'event-checkpoint'">
                    {{ eventTypeMap[c.event_type]?.label || c.event_type || '打卡' }}
                  </span>
                  <div class="checkin-info">
                    <div class="checkin-name">{{ c.checkpoint_name || (c.event_type === 'start' ? '任务开始' : c.event_type === 'finish' ? '任务结束' : c.event_type === 'exception' ? '上报异常' : '未知点位') }}</div>
                    <div class="checkin-meta">{{ fmtDatetime(c.checkin_at) || '\u2014' }}</div>
                  </div>
                  <span v-if="c.is_success === false" class="checkin-source manual">失败</span>
                  <span v-else class="checkin-source" :class="c.source === 'bluetooth' ? 'bluetooth' : 'manual'">
                    {{ c.source === 'bluetooth' ? '蓝牙' : '手动' }}
                  </span>
                </li>
              </ul>
              <div v-else class="checkin-empty">暂无事件记录</div>
            </div>
          </div>
          <!-- Compliance Bar -->
          <div class="compliance-bar">
            <span class="compliance-text">
              <span class="font-num compliance-num">{{ compChecked }}</span>/<span class="font-num compliance-num">{{ compTotal }}</span>
              <span style="margin-left:4px;color:var(--text-2)">点位已完成 &middot; 完成率</span>
              <span class="font-num compliance-num" style="margin-left:4px;">{{ compRate }}%</span>
            </span>
            <div class="compliance-progress">
              <div
                class="compliance-progress-fill"
                :style="{ width: compRate + '%', background: compRate >= 80 ? 'var(--success)' : compRate >= 50 ? 'var(--warning)' : 'var(--danger)' }"
              ></div>
            </div>
            <span class="compliance-order-badge" :class="compOrderOk ? 'pass' : 'fail'">
              {{ compOrderOk ? '顺序达标' : '顺序未达标' }}
            </span>
          </div>
        </div>
      </div>
    </div>

    <!-- Create Task Modal -->
    <div class="dialog-mask" v-if="createVisible" @click.self="createVisible = false">
      <div class="dialog" style="width:520px">
        <div class="dialog-header">
          <h3>新建巡更任务</h3>
          <button class="btn-icon" @click="createVisible = false"><X :size="18" /></button>
        </div>
        <form @submit.prevent="saveTask" class="dialog-body">
          <div class="form-row">
            <label>任务名称</label>
            <input v-model="createForm.name" class="form-input" placeholder="请输入任务名称" />
          </div>
          <div class="form-row-grid">
            <div class="form-row">
              <label>任务日期</label>
              <input v-model="createForm.date" class="form-input" type="date" />
            </div>
            <div class="form-row">
              <label>巡更路线</label>
              <NfSelect v-model="createForm.route_id" :options="routeSelectOptions" placeholder="请选择" />
            </div>
          </div>
          <div class="form-row">
            <label>巡更人员（可多选）</label>
            <div class="member-group">
              <label v-for="p in allPersonnel" :key="p.id" class="member-cb">
                <input type="checkbox" :value="p.id" v-model="createForm.member_ids" />
                {{ p.name || ('#' + p.id) }}
              </label>
              <span v-if="allPersonnel.length === 0" class="member-empty">暂无人员</span>
            </div>
          </div>
          <div class="form-row-grid">
            <div class="form-row">
              <label>开始时段</label>
              <input v-model="createForm.time_start" class="form-input" type="time" />
            </div>
            <div class="form-row">
              <label>结束时段</label>
              <input v-model="createForm.time_end" class="form-input" type="time" />
            </div>
          </div>
          <div class="dialog-footer">
            <button type="button" class="btn-secondary" @click="createVisible = false">取消</button>
            <button type="submit" class="btn-primary" :disabled="saving">
              <Check :size="16" />
              {{ saving ? '创建中...' : '确认创建' }}
            </button>
          </div>
          <div class="form-error" v-if="formError">{{ formError }}</div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { api, download } from '../api'
import {
  Plus, X, Search, RotateCcw, Download, Check,
  ClipboardCheck, ClipboardList, MapPinCheck, BarChart2,
} from 'lucide-vue-next'
import NfSelect from '../components/NfSelect.vue'
import { useProjectStore } from '../stores/project'

const projectStore = useProjectStore()

// ===== Constants =====
const statusMap = {
  pending:   { label: '待执行', cls: 'pending' },
  running:   { label: '执行中', cls: 'in-progress' },
  completed: { label: '已完成', cls: 'done' },
  cancelled: { label: '已取消', cls: 'cancelled' },
  overdue:   { label: '已逾期', cls: 'overdue' },
}

const typeMap = {
  plan:  { label: '计划任务', cls: 'plan' },
  adhoc: { label: '临时任务', cls: 'adhoc' },
}

// ===== Data State =====
const allPersonnel = ref([])
const allRoutes = ref([])
const currentTasks = ref([])
const stats = ref({ today: {}, cumulative: {} })
const today = computed(() => stats.value.today || {})
const cumulative = computed(() => stats.value.cumulative || {})

// ===== Filter State =====
const filterPersonnel = ref('')
const filterType = ref('')
const filterDate = ref(todayStr())
const filterTaskStatus = ref('')

const typeFilterOptions = [
  { value: '', label: '全部' },
  { value: 'plan', label: '计划任务' },
  { value: 'adhoc', label: '临时任务' },
]
const statusFilterOptions = [
  { value: '', label: '全部' },
  { value: 'pending', label: '待执行' },
  { value: 'running', label: '执行中' },
  { value: 'completed', label: '已完成' },
  { value: 'cancelled', label: '已取消' },
  { value: 'overdue', label: '已逾期' },
]

const personnelFilterOptions = computed(() => [
  { value: '', label: '全部' },
  ...allPersonnel.value.map(p => ({ value: String(p.id), label: p.name || String(p.id) })),
])

const personnelSelectOptions = computed(() =>
  allPersonnel.value.map(p => ({ value: p.id, label: p.name || String(p.id) }))
)

const routeSelectOptions = computed(() =>
  allRoutes.value.map(r => ({ value: r.id, label: r.name || String(r.id) }))
)

// ===== Detail Modal State =====
const detailVisible = ref(false)
const detailTask = ref({})
const detailCheckins = ref([])
const detailTitle = ref('巡更任务详情')

const compTotal = computed(() => detailTask.value.total_checkpoints || detailCheckins.value.length || 0)
const compChecked = computed(() =>
  detailTask.value.checked_checkpoints ?? detailCheckins.value.filter(c => !c.missed).length
)
const compRate = computed(() =>
  compTotal.value > 0 ? Math.round((compChecked.value / compTotal.value) * 100) : 0
)
const compOrderOk = computed(() =>
  detailTask.value.order_compliant !== false && compRate.value >= 80
)

// ===== Create Modal State =====
const createVisible = ref(false)
const saving = ref(false)
const formError = ref('')

const defaultCreateForm = () => ({
  name: '',
  date: todayStr(),
  member_ids: [],
  route_id: '',
  time_start: '',
  time_end: '',
})
const createForm = ref(defaultCreateForm())

// ===== Helpers =====
function todayStr() {
  return new Date().toISOString().slice(0, 10)
}

function fmtDatetime(s) {
  if (!s) return '\u2014'
  return s.replace('T', ' ').replace(/:\d{2}(\.\d+)?Z?$/, '')
}

function memberLabel(task) {
  const names = task.member_names || []
  if (!names.length) return '\u2014'
  return names.length <= 2 ? names.join('、') : `${names[0]} +${names.length - 1}`
}

const eventTypeMap = {
  start:      { label: '开始', cls: 'event-start' },
  checkpoint: { label: '打卡', cls: 'event-checkpoint' },
  exception:  { label: '异常', cls: 'event-exception' },
  finish:     { label: '完成', cls: 'event-finish' },
}

// ===== Data Loading =====
async function loadPersonnel() {
  try {
    allPersonnel.value = await api.get('/api/personnel')
  } catch {
    allPersonnel.value = []
  }
}

async function loadRoutes() {
  try {
    allRoutes.value = await api.get('/api/patrol/routes')
  } catch {
    allRoutes.value = []
  }
}

async function loadStats() {
  const date = filterDate.value || todayStr()
  let url = `/api/patrol/stats?date=${date}`
  if (projectStore.currentProjectId) url += `&project_id=${projectStore.currentProjectId}`
  try {
    stats.value = await api.get(url)
  } catch {
    stats.value = { today: {}, cumulative: {} }
  }
}

async function loadTasks() {
  const date = filterDate.value || todayStr()
  let url = `/api/patrol/tasks?date=${date}`
  if (filterPersonnel.value) url += `&personnel_id=${filterPersonnel.value}`
  if (filterType.value) url += `&type=${filterType.value}`
  if (filterTaskStatus.value) url += `&status=${filterTaskStatus.value}`
  if (projectStore.currentProjectId) url += `&project_id=${projectStore.currentProjectId}`

  try {
    currentTasks.value = await api.get(url)
  } catch {
    currentTasks.value = []
  }
}

watch(() => projectStore.currentProjectId, () => { loadTasks(); loadStats() })

// ===== Filter Actions =====
function doSearch() {
  loadTasks()
  loadStats()
}

function resetFilters() {
  filterPersonnel.value = ''
  filterType.value = ''
  filterDate.value = todayStr()
  filterTaskStatus.value = ''
  loadTasks()
  loadStats()
}

async function handleExport() {
  const params = new URLSearchParams()
  if (filterTaskStatus.value) params.set('status', filterTaskStatus.value)
  if (filterDate.value) params.set('since', filterDate.value)
  if (filterDate.value) params.set('until', filterDate.value)
  const qs = params.toString()
  await download('/api/patrol/tasks/export' + (qs ? '?' + qs : ''))
}

// ===== View Task Detail =====
async function viewTask(id) {
  let task
  try {
    task = await api.get(`/api/patrol/tasks/${id}`)
  } catch {
    task = currentTasks.value.find(t => t.id === id)
    if (!task) return
    task = { ...task }
  }
  detailTask.value = task
  detailCheckins.value = task.checkins || []
  detailTitle.value = `巡更任务详情 #${task.id}`
  detailVisible.value = true
}

// ===== Create Task =====
function openCreateModal() {
  createForm.value = defaultCreateForm()
  formError.value = ''
  createVisible.value = true
}

async function saveTask() {
  formError.value = ''
  const { name, member_ids, route_id, date, time_start, time_end } = createForm.value

  if (!name.trim()) { formError.value = '请输入任务名称'; return }
  if (!member_ids || member_ids.length === 0) { formError.value = '请至少选择一名巡更人员'; return }
  if (!route_id) { formError.value = '请选择巡更路线'; return }
  if (!time_start || !time_end) { formError.value = '请设置巡更时段'; return }

  const payload = {
    name: name.trim(),
    member_ids: member_ids.map(x => parseInt(x)),
    route_id: parseInt(route_id),
    task_date: date,
    time_start,
    time_end,
  }

  saving.value = true
  try {
    await api.post('/api/patrol/tasks', payload)
    createVisible.value = false
    await Promise.all([loadStats(), loadTasks()])
  } catch (e) {
    formError.value = e.message || '创建失败，请重试'
  } finally {
    saving.value = false
  }
}

// ===== Init =====
onMounted(async () => {
  await Promise.all([loadPersonnel(), loadRoutes()])
  await Promise.all([loadStats(), loadTasks()])
})
</script>

<style scoped>
.page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 24px;
}
.page-title {
  font-size: 28px;
  font-weight: 700;
  margin-bottom: 0;
}

.btn-primary {
  display: flex; align-items: center; gap: 8px;
  padding: 10px 20px; border: none;
  border-radius: var(--radius-btn);
  background: var(--black); color: var(--bg);
  font-size: 14px; font-weight: 600; cursor: pointer;
  transition: all var(--duration) var(--ease);
}
.btn-primary:hover { opacity: 0.85; }
.btn-primary:disabled { opacity: 0.5; cursor: not-allowed; }

.btn-secondary {
  padding: 10px 20px; border: 1px solid var(--border);
  border-radius: var(--radius-btn);
  background: var(--white); color: var(--text);
  font-size: 14px; cursor: pointer;
  transition: all var(--duration) var(--ease);
}
.btn-secondary:hover { background: var(--surface); }

.btn-icon {
  width: 32px; height: 32px; border: none;
  border-radius: var(--radius-sm); background: transparent;
  color: var(--text-3); cursor: pointer;
  display: flex; align-items: center; justify-content: center;
  transition: all var(--duration) var(--ease);
}
.btn-icon:hover { background: var(--surface); color: var(--text); }

/* ===== Dashboard Stat Cards ===== */
.stat-cards-row {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
  margin-bottom: 28px;
}
.stat-card {
  background: var(--card-bg);
  border-radius: var(--radius-lg);
  padding: 20px 24px;
  position: relative;
  overflow: hidden;
}
.stat-card-title {
  font-size: 13px; font-weight: 600; color: var(--text-2);
  margin-bottom: 18px;
  display: flex; align-items: center; gap: 7px;
}
.stat-card-title .card-icon {
  color: var(--accent);
}
.stat-metrics {
  display: flex; gap: 0; align-items: flex-end;
}
.stat-metric {
  flex: 1; text-align: center;
  padding: 0 4px;
}
.stat-metric + .stat-metric {
  border-left: 1px solid var(--border-light);
}
.stat-metric-value {
  font-size: 32px; font-weight: 700;
  color: var(--accent);
  line-height: 1.1;
  display: block;
}
.stat-metric-value.neutral { color: var(--text); }
.stat-metric-value.success-color { color: var(--success); }
.stat-metric-value.warning-color { color: var(--warning); }
.stat-metric-label {
  font-size: 12px; color: var(--text-3);
  margin-top: 5px;
  display: block;
}

/* ===== Filter Bar ===== */
.filter-bar {
  display: flex; align-items: center; gap: 12px;
  margin-bottom: 20px;
  flex-wrap: wrap;
}
.filter-group {
  display: flex; align-items: center; gap: 8px;
}
.filter-label {
  font-size: 13px; font-weight: 550; color: var(--text-2);
  white-space: nowrap;
}
.filter-input {
  height: 40px; padding: 0 12px;
  border: 1px solid var(--border); border-radius: var(--radius-sm);
  font-size: 13px; font-family: var(--font-cn);
  color: var(--text); background: var(--white); outline: none;
  transition: border-color var(--duration) var(--ease);
  min-width: 148px;
}
.filter-input:focus { border-color: var(--accent); }
.filter-divider { width: 1px; height: 24px; background: var(--border); }
.filter-actions { display: flex; gap: 8px; margin-left: auto; }
.btn-filter {
  height: 36px; padding: 0 18px;
  border-radius: var(--radius-sm);
  font-size: 13px; font-weight: 550; font-family: var(--font-cn);
  cursor: pointer; transition: all var(--duration) var(--ease);
  display: inline-flex; align-items: center; gap: 6px;
  border: none;
}
.btn-filter.primary {
  background: var(--black); color: var(--bg);
}
.btn-filter.primary:hover { opacity: 0.85; }
.btn-filter.secondary {
  background: var(--white); color: var(--text-2);
  border: 1px solid var(--border);
}
.btn-filter.secondary:hover { background: var(--surface-hover); color: var(--text); }
.btn-filter.disabled {
  background: var(--surface); color: var(--text-3);
  border: 1px solid var(--border);
  cursor: not-allowed; opacity: 0.7;
}

/* ===== Data Table ===== */
.data-table { width: 100%; }
.table-header {
  display: grid;
  grid-template-columns: 100px 1fr 120px 160px 160px 110px 100px;
  padding: 12px 16px;
  font-size: 13px; font-weight: 500;
  color: var(--text-3);
  letter-spacing: 0.3px;
  border-bottom: 1px solid var(--border);
}
.table-row {
  display: grid;
  grid-template-columns: 100px 1fr 120px 160px 160px 110px 100px;
  align-items: center;
  padding: 14px 16px;
  border-bottom: 1px solid var(--border-light);
  transition: background var(--duration) var(--ease);
}
.table-row:hover { background: var(--surface-hover); }
.table-cell {
  font-size: 14px; color: var(--text);
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.table-cell.id-col { font-family: var(--font-num); color: var(--text-3); font-size: 13px; }
.table-cell.name-col { font-weight: 500; }
.table-cell.muted { color: var(--text-2); }
.font-num { font-family: var(--font-num); }

/* Status Badges */
.status-badge {
  display: inline-flex; align-items: center; gap: 5px;
  padding: 3px 10px; border-radius: 12px;
  font-size: 12px; font-weight: 550;
}
.status-badge::before {
  content: ''; width: 6px; height: 6px; border-radius: 50%;
}
.status-badge.pending { background: var(--surface); color: var(--text-3); }
.status-badge.pending::before { background: var(--text-3); }
.status-badge.in-progress { background: var(--warning-bg); color: var(--warning); }
.status-badge.in-progress::before { background: var(--warning); }
.status-badge.done { background: var(--success-bg); color: var(--success); }
.status-badge.done::before { background: var(--success); }
.status-badge.overdue { background: var(--danger-bg); color: var(--danger); }
.status-badge.overdue::before { background: var(--danger); }

/* Task Type Tag */
.task-type-tag {
  display: inline-flex; align-items: center;
  font-size: 11px; font-weight: 600;
  padding: 2px 8px; border-radius: 6px;
}
.task-type-tag.plan { background: var(--accent-bg); color: var(--accent); }
.task-type-tag.adhoc { background: var(--surface); color: var(--text-3); }

/* Table Actions */
.table-actions {
  display: flex; align-items: center; gap: 4px;
}
.action-link {
  font-size: 13px; font-weight: 500; color: var(--accent);
  cursor: pointer; padding: 4px 10px; border-radius: 6px;
  transition: all var(--duration) var(--ease);
  background: none; border: none; font-family: var(--font-cn);
}
.action-link:hover { background: var(--accent-bg); }

/* Empty State */
.empty-state {
  padding: 80px 20px; text-align: center;
  color: var(--text-3);
}
.empty-state .icon { margin-bottom: 16px; opacity: 0.4; }
.empty-state p { font-size: 14px; }

/* Pagination */
.pagination {
  display: flex; align-items: center; justify-content: space-between;
  padding: 20px 16px 0;
}
.pagination-info { font-size: 13px; color: var(--text-3); }

/* ===== Dialog ===== */
.dialog-mask {
  position: fixed; inset: 0;
  background: rgba(0,0,0,0.3); backdrop-filter: blur(4px);
  display: flex; align-items: center; justify-content: center;
  z-index: 500;
}
.dialog {
  background: var(--white); border-radius: var(--radius-lg);
  box-shadow: var(--shadow-dropdown);
  width: 560px; max-height: 90vh; overflow-y: auto;
}
.dialog-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 20px 24px; border-bottom: 1px solid var(--border-light);
}
.dialog-header h3 { font-size: 18px; font-weight: 600; }
.dialog-body { padding: 24px; }
.dialog-footer { display: flex; justify-content: flex-end; gap: 12px; margin-top: 24px; }
.form-row { margin-bottom: 20px; }
.form-row label { display: block; font-size: 14px; font-weight: 500; color: var(--text-2); margin-bottom: 8px; }
.form-row .form-input {
  width: 100%; height: 42px; padding: 0 14px;
  border: 1px solid var(--border); border-radius: var(--radius-md);
  background: var(--white); color: var(--text);
  font-size: 14px; font-family: var(--font-cn); outline: none;
  transition: border-color var(--duration) var(--ease);
}
.form-row .form-input:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-bg); }
.form-row-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
.form-error { margin-top: 12px; padding: 10px 14px; background: var(--danger-bg); color: var(--danger); font-size: 14px; border-radius: var(--radius-sm); }

/* ===== Detail Dialog ===== */
.detail-dialog {
  width: 820px;
  overflow: hidden;
}
.detail-body-wrapper {
  display: flex;
  flex-direction: column;
  max-height: calc(90vh - 65px);
  overflow: hidden;
}
.detail-layout {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0;
  flex: 1;
  overflow: hidden;
}
.detail-pane {
  padding: 20px 24px;
  overflow-y: auto;
}
.detail-pane.left {
  border-right: 1px solid var(--border-light);
}
.detail-section-title {
  font-size: 11px; font-weight: 600; color: var(--text-3);
  letter-spacing: 0.6px; text-transform: uppercase;
  margin-bottom: 12px;
}
.detail-info-row {
  display: flex; align-items: flex-start;
  margin-bottom: 12px; gap: 8px;
}
.detail-info-label {
  font-size: 13px; color: var(--text-3); font-weight: 500;
  min-width: 80px; flex-shrink: 0; padding-top: 1px;
}
.detail-info-value {
  font-size: 14px; color: var(--text);
}
.detail-divider {
  height: 1px; background: var(--border-light);
  margin: 16px 0;
}

/* Checkin List */
.checkin-list { list-style: none; padding: 0; margin: 0; }
.checkin-item {
  display: flex; align-items: flex-start; gap: 10px;
  padding: 10px 0;
  border-bottom: 1px solid var(--border-light);
}
.checkin-item:last-child { border-bottom: none; }
.checkin-dot {
  width: 8px; height: 8px; border-radius: 50%;
  background: var(--success); flex-shrink: 0;
  margin-top: 5px;
}
.checkin-dot.missed { background: var(--danger); }
.checkin-info { flex: 1; }
.checkin-name { font-size: 14px; font-weight: 500; color: var(--text); }
.checkin-meta { font-size: 12px; color: var(--text-3); margin-top: 2px; }
.checkin-source {
  font-size: 11px; font-weight: 600; padding: 2px 8px; border-radius: 8px;
  flex-shrink: 0;
}
.checkin-source.bluetooth { background: var(--accent-bg); color: var(--accent); }
.checkin-source.manual { background: var(--surface); color: var(--text-3); }
.checkin-empty {
  padding: 40px 0; text-align: center; color: var(--text-3); font-size: 13px;
}

/* Compliance Bar */
.compliance-bar {
  padding: 16px 24px;
  border-top: 1px solid var(--border-light);
  display: flex; align-items: center; gap: 16px;
  background: var(--surface);
  border-radius: 0 0 var(--radius-lg) var(--radius-lg);
}
.compliance-text {
  font-size: 14px; color: var(--text);
}
.compliance-num { font-weight: 700; color: var(--accent); }
.compliance-progress {
  flex: 1; height: 6px; background: var(--border);
  border-radius: 3px; overflow: hidden;
}
.compliance-progress-fill {
  height: 100%; border-radius: 3px;
  transition: width 0.6s var(--ease);
}
.compliance-order-badge {
  font-size: 12px; font-weight: 600; padding: 3px 10px; border-radius: 10px;
  white-space: nowrap;
}
.compliance-order-badge.pass { background: var(--success-bg); color: var(--success); }
.compliance-order-badge.fail { background: var(--danger-bg); color: var(--danger); }

/* Event type tags (timeline) */
.event-tag {
  flex-shrink: 0;
  font-size: 11px; font-weight: 600;
  padding: 2px 8px; border-radius: 8px;
  min-width: 32px; text-align: center;
}
.event-tag.event-start      { background: var(--accent-bg); color: var(--accent); }
.event-tag.event-checkpoint { background: var(--success-bg); color: var(--success); }
.event-tag.event-exception  { background: var(--danger-bg); color: var(--danger); }
.event-tag.event-finish     { background: var(--surface); color: var(--text-2); }

/* Status badge cancelled */
.status-badge.cancelled { background: var(--danger-bg); color: var(--danger); }
.status-badge.cancelled::before { background: var(--danger); }

/* Member checkbox group (create task modal) */
.member-group {
  display: flex; gap: 8px; flex-wrap: wrap;
  padding: 12px 14px;
  background: var(--surface); border-radius: var(--radius-sm);
  border: 1px solid var(--border-light);
  max-height: 180px; overflow-y: auto;
}
.member-cb {
  display: flex; align-items: center; gap: 6px;
  font-size: 13px; color: var(--text-2); cursor: pointer;
  user-select: none;
}
.member-cb input[type="checkbox"] {
  width: 15px; height: 15px; cursor: pointer;
  accent-color: var(--accent);
}
.member-empty { color: var(--text-3); font-size: 13px; }
</style>

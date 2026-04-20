<template>
  <div class="patrol-plans-page">
    <!-- Page Header -->
    <div class="page-header">
      <h1 class="page-title">巡更计划</h1>
      <button class="btn-primary" @click="openModal(null)">
        <Plus :size="16" />
        新建
      </button>
    </div>

    <!-- Filter Bar -->
    <div class="filter-bar">
      <input
        v-model="filterPlanId"
        class="filter-input"
        type="text"
        placeholder="计划编号"
      />
      <NfSelect
        v-model="filterStatus"
        :options="statusFilterOptions"
        placeholder="全部状态"
        compact
        @update:modelValue="applyFilter"
      />
      <button class="filter-btn filter-btn-primary" @click="applyFilter">查询</button>
      <button class="filter-btn filter-btn-secondary" @click="resetFilter">重置</button>
    </div>

    <!-- Data Table -->
    <div class="data-table">
      <div class="table-header">
        <span>计划编号</span>
        <span>名称</span>
        <span>巡更路线</span>
        <span>巡更人员</span>
        <span>排班</span>
        <span>状态</span>
        <span>开始日期</span>
        <span class="text-right">操作</span>
      </div>
      <div v-if="filteredPlans.length === 0" class="empty-state">
        <CalendarOff :size="48" class="icon" />
        <p>暂无巡更计划数据</p>
      </div>
      <div
        v-for="plan in filteredPlans"
        :key="plan.id"
        class="table-row"
      >
        <div class="table-cell num-col">{{ plan.serial_number || formatPlanId(plan.id) }}</div>
        <div class="table-cell name-col">{{ plan.name }}</div>
        <div class="table-cell muted">{{ findRouteName(plan.route_id) }}</div>
        <div class="table-cell muted" :title="memberTooltip(plan)">{{ memberLabel(plan) }}</div>
        <div class="table-cell muted">{{ scheduleLabel(plan) }}</div>
        <div class="table-cell">
          <span class="status-badge" :class="statusMap[plan.status]?.cls || 'pending'">
            {{ statusMap[plan.status]?.label || plan.status }}
          </span>
        </div>
        <div class="table-cell muted">{{ plan.start_date || '\u2014' }}</div>
        <div class="table-cell table-actions">
          <button v-if="['pending','cancelled'].includes(plan.status)" class="action-link" @click="doLifecycle(plan,'start')">启动</button>
          <button v-if="plan.status === 'running'" class="action-link" @click="doLifecycle(plan,'finish')">完成</button>
          <button v-if="['pending','running'].includes(plan.status)" class="action-link" @click="doLifecycle(plan,'cancel')">取消</button>
          <button class="action-link" @click="openModal(plan.id)">编辑</button>
          <button class="action-link danger" @click="confirmDelete(plan)">删除</button>
        </div>
      </div>
    </div>

    <!-- Pagination -->
    <div class="pagination" v-if="filteredPlans.length > 0">
      <span class="pagination-info">共计 <span class="font-num">{{ filteredPlans.length }}</span> 条</span>
    </div>

    <!-- Modal: Create / Edit -->
    <div class="dialog-mask" v-if="modalVisible" @click.self="modalVisible = false">
      <div class="dialog">
        <div class="dialog-header">
          <h3>{{ editingPlan ? '编辑巡更计划' : '新建巡更计划' }}</h3>
          <button class="btn-icon" @click="modalVisible = false"><X :size="18" /></button>
        </div>
        <form @submit.prevent="savePlan" class="dialog-body">
          <!-- 名称 -->
          <div class="form-row">
            <label>名称 <span class="required">*</span></label>
            <input v-model="form.name" class="form-input" placeholder="输入计划名称" />
          </div>

          <!-- 计划期限 -->
          <div class="form-row">
            <label>计划期限 <span class="required">*</span></label>
            <div class="date-range-row">
              <input v-model="form.start_date" class="form-input" type="date" title="开始日期" />
              <input v-model="form.end_date" class="form-input" type="date" title="结束日期" />
            </div>
          </div>

          <!-- 巡更人员（多选） -->
          <div class="form-row">
            <label>巡更人员 <span class="required">*</span></label>
            <div class="member-group">
              <label v-for="p in cachedPersonnel" :key="p.id" class="member-cb">
                <input type="checkbox" :value="p.id" v-model="form.member_ids" />
                {{ p.name || p.username || ('#' + p.id) }}
              </label>
              <span v-if="cachedPersonnel.length === 0" class="member-empty">暂无人员</span>
            </div>
          </div>

          <!-- 巡更路线 -->
          <div class="form-row">
            <label>巡更路线 <span class="required">*</span></label>
            <NfSelect v-model="form.route_id" :options="routeOptions" placeholder="请选择路线" />
          </div>

          <!-- 巡更时段 -->
          <div class="form-row">
            <label>巡更时段 <span class="required">*</span></label>
            <div class="date-range-row">
              <input v-model="form.time_start" class="form-input" type="time" title="开始时间" />
              <input v-model="form.time_end" class="form-input" type="time" title="结束时间" />
            </div>
          </div>

          <!-- 排班日期 -->
          <div class="form-row">
            <label>排班日期 <span class="required">*</span></label>
            <div class="radio-group">
              <label class="radio-label">
                <input type="radio" v-model="form.schedule" value="daily" />
                每天
              </label>
              <label class="radio-label">
                <input type="radio" v-model="form.schedule" value="weekly" />
                每周
              </label>
            </div>
            <div v-if="form.schedule === 'weekly'" class="weekday-group">
              <label v-for="day in weekdayList" :key="day.value" class="weekday-cb">
                <input type="checkbox" :value="day.value" v-model="form.week_days" />
                {{ day.label }}
              </label>
            </div>
          </div>

          <div class="dialog-footer">
            <button type="button" class="btn-secondary" @click="modalVisible = false">取消</button>
            <button type="submit" class="btn-primary" :disabled="saving">{{ saving ? '保存中...' : '保存' }}</button>
          </div>
          <div class="form-error" v-if="formError">{{ formError }}</div>
        </form>
      </div>
    </div>

    <!-- Delete Confirm -->
    <NfConfirm
      v-model:visible="deleteConfirmVisible"
      title="确认删除"
      :message="`确定要删除巡更计划「${deletingPlan?.name}」吗？`"
      confirm-text="确定删除"
      @confirm="doDelete"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { api } from '../api'
import { Plus, X, CalendarOff } from 'lucide-vue-next'
import NfSelect from '../components/NfSelect.vue'
import NfConfirm from '../components/NfConfirm.vue'
import { useProjectStore } from '../stores/project'

const projectStore = useProjectStore()

// ===== Data State =====
const allPlans = ref([])
const cachedPersonnel = ref([])
const cachedRoutes = ref([])

// ===== Filter State =====
const filterPlanId = ref('')
const filterStatus = ref('')

const statusFilterOptions = [
  { value: '', label: '全部状态' },
  { value: 'pending', label: '待启动' },
  { value: 'running', label: '进行中' },
  { value: 'completed', label: '已完成' },
  { value: 'cancelled', label: '已取消' },
]

const statusMap = {
  pending:   { label: '待启动', cls: 'pending-plan' },
  running:   { label: '进行中', cls: 'active-plan' },
  completed: { label: '已完成', cls: 'done-plan' },
  cancelled: { label: '已取消', cls: 'cancelled-plan' },
}

// ===== Modal State =====
const modalVisible = ref(false)
const editingPlan = ref(null)
const saving = ref(false)
const formError = ref('')

const defaultForm = () => ({
  name: '',
  start_date: '',
  end_date: '',
  member_ids: [],
  route_id: '',
  time_start: '',
  time_end: '',
  schedule: 'daily',
  week_days: [],
})
const form = ref(defaultForm())

// ===== Delete State =====
const deleteConfirmVisible = ref(false)
const deletingPlan = ref(null)

// ===== Weekday Options =====
const weekdayList = [
  { value: 1, label: '周一' },
  { value: 2, label: '周二' },
  { value: 3, label: '周三' },
  { value: 4, label: '周四' },
  { value: 5, label: '周五' },
  { value: 6, label: '周六' },
  { value: 0, label: '周日' },
]

// ===== Computed Options =====
const routeOptions = computed(() =>
  cachedRoutes.value.map(r => ({
    value: r.id,
    label: r.name || String(r.id),
  }))
)

// ===== Helpers =====
function formatPlanId(id) {
  return 'JH' + String(id).padStart(6, '0')
}

function scheduleLabel(plan) {
  return plan.schedule === 'weekly' ? '每周' : '每天'
}

function memberLabel(plan) {
  const names = plan.member_names || []
  if (!names.length) return '\u2014'
  return names.length <= 2 ? names.join('、') : `${names[0]} +${names.length - 1}`
}

function memberTooltip(plan) {
  return (plan.member_names || []).join('、')
}

function findRouteName(id) {
  if (!id) return '\u2014'
  const r = cachedRoutes.value.find(x => x.id === id || x.id === parseInt(id))
  return r ? (r.name || String(r.id)) : String(id)
}

// ===== Filtered List =====
const filteredPlans = computed(() => {
  return allPlans.value.filter(p => {
    const idVal = filterPlanId.value.trim()
    const idMatch = !idVal || formatPlanId(p.id).includes(idVal.toUpperCase()) || String(p.id).includes(idVal)
    const statusMatch = !filterStatus.value || p.status === filterStatus.value
    return idMatch && statusMatch
  })
})

function applyFilter() {
  // filteredPlans is computed, no extra action needed
}

function resetFilter() {
  filterPlanId.value = ''
  filterStatus.value = ''
}

// ===== Data Loading =====
async function loadPlans() {
  try {
    allPlans.value = await api.get('/api/patrol/plans' + (projectStore.currentProjectId ? '?project_id=' + projectStore.currentProjectId : ''))
  } catch {
    allPlans.value = []
  }
}

watch(() => projectStore.currentProjectId, () => { loadPlans() })

async function loadPersonnel() {
  try {
    cachedPersonnel.value = await api.get('/api/personnel')
  } catch {
    cachedPersonnel.value = []
  }
}

async function loadRoutes() {
  try {
    cachedRoutes.value = await api.get('/api/patrol/routes')
  } catch {
    cachedRoutes.value = []
  }
}

// ===== Modal Open =====
function openModal(planId) {
  const plan = planId ? allPlans.value.find(p => p.id === planId) : null
  editingPlan.value = plan
  formError.value = ''

  if (plan) {
    form.value = {
      name: plan.name || '',
      start_date: plan.start_date || '',
      end_date: plan.end_date || '',
      member_ids: Array.isArray(plan.member_ids) ? [...plan.member_ids] : [],
      route_id: plan.route_id || '',
      time_start: plan.time_start || '',
      time_end: plan.time_end || '',
      schedule: plan.schedule || 'daily',
      week_days: Array.isArray(plan.week_days) ? [...plan.week_days] : [],
    }
  } else {
    form.value = defaultForm()
  }
  modalVisible.value = true
}

// ===== Save Plan =====
async function savePlan() {
  formError.value = ''

  if (!form.value.name.trim()) { formError.value = '请输入计划名称'; return }
  if (!form.value.start_date || !form.value.end_date) { formError.value = '请选择计划期限'; return }
  if (!form.value.member_ids || form.value.member_ids.length === 0) { formError.value = '请至少选择一名巡更人员'; return }
  if (!form.value.route_id) { formError.value = '请选择巡更路线'; return }
  if (!form.value.time_start || !form.value.time_end) { formError.value = '请设置巡更时段'; return }
  if (form.value.schedule === 'weekly' && form.value.week_days.length === 0) {
    formError.value = '请至少选择一天排班'; return
  }

  const payload = {
    name: form.value.name.trim(),
    start_date: form.value.start_date,
    end_date: form.value.end_date,
    member_ids: form.value.member_ids.map(x => parseInt(x)),
    route_id: parseInt(form.value.route_id),
    time_start: form.value.time_start,
    time_end: form.value.time_end,
    schedule: form.value.schedule,
    week_days: form.value.schedule === 'weekly' ? form.value.week_days : null,
  }

  saving.value = true
  try {
    if (editingPlan.value) {
      await api.put(`/api/patrol/plans/${editingPlan.value.id}`, payload)
    } else {
      if (projectStore.currentProjectId) payload.project_id = projectStore.currentProjectId
      await api.post('/api/patrol/plans', payload)
    }
    modalVisible.value = false
    await loadPlans()
  } catch (e) {
    formError.value = e.message || '操作失败，请重试'
  } finally {
    saving.value = false
  }
}

// ===== Lifecycle Actions =====
async function doLifecycle(plan, action) {
  try {
    await api.post(`/api/patrol/plans/${plan.id}/${action}`)
    await loadPlans()
  } catch (e) {
    alert(e.message || '操作失败')
  }
}

// ===== Delete =====
function confirmDelete(plan) {
  deletingPlan.value = plan
  deleteConfirmVisible.value = true
}

async function doDelete() {
  if (!deletingPlan.value) return
  try {
    await api.delete(`/api/patrol/plans/${deletingPlan.value.id}`)
    await loadPlans()
  } catch (e) {
    formError.value = e.message || '删除失败'
  }
  deletingPlan.value = null
}

// ===== Init =====
onMounted(async () => {
  await Promise.all([loadPersonnel(), loadRoutes()])
  await loadPlans()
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

/* Filter Bar */
.filter-bar {
  display: flex; align-items: center; gap: 12px;
  margin-bottom: 20px;
  flex-wrap: wrap;
}
.filter-input {
  height: 40px; padding: 0 14px;
  border: 1px solid var(--border); border-radius: var(--radius-md);
  background: var(--white); color: var(--text);
  font-size: 14px; font-family: var(--font-cn);
  outline: none; transition: border-color var(--duration) var(--ease);
  width: 180px;
}
.filter-input:focus { border-color: var(--accent); }
.filter-input::placeholder { color: var(--text-3); }

.filter-btn {
  height: 40px; padding: 0 20px;
  border: none; border-radius: var(--radius-sm);
  font-size: 14px; font-weight: 500; font-family: var(--font-cn);
  cursor: pointer; transition: all var(--duration) var(--ease);
  display: inline-flex; align-items: center; gap: 6px;
}
.filter-btn-primary {
  background: var(--black); color: var(--bg);
}
.filter-btn-primary:hover { opacity: 0.85; }
.filter-btn-secondary {
  background: var(--white); color: var(--text-2);
  border: 1px solid var(--border);
}
.filter-btn-secondary:hover { background: var(--surface-hover); color: var(--text); border-color: var(--text-3); }

/* Data Table */
.data-table { width: 100%; }
.table-header {
  display: grid;
  grid-template-columns: 110px 1fr 160px 140px 90px 90px 120px 140px;
  padding: 12px 16px;
  font-size: 13px; font-weight: 500;
  color: var(--text-3);
  letter-spacing: 0.3px;
  border-bottom: 1px solid var(--border);
}
.table-row {
  display: grid;
  grid-template-columns: 110px 1fr 160px 140px 90px 90px 120px 140px;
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
.table-cell.num-col { font-family: var(--font-num); color: var(--text-3); font-size: 13px; }
.table-cell.name-col { font-weight: 500; }
.table-cell.muted { color: var(--text-2); }
.text-right { text-align: right; }

/* Status Badge */
.status-badge {
  display: inline-flex; align-items: center; gap: 5px;
  padding: 3px 10px; border-radius: 12px;
  font-size: 12px; font-weight: 550;
}
.status-badge::before {
  content: ''; width: 6px; height: 6px; border-radius: 50%;
}
.status-badge.pending-plan { background: var(--surface); color: var(--text-2); }
.status-badge.pending-plan::before { background: var(--text-3); }
.status-badge.active-plan { background: var(--warning-bg); color: var(--warning); }
.status-badge.active-plan::before { background: var(--warning); }
.status-badge.done-plan { background: var(--success-bg); color: var(--success); }
.status-badge.done-plan::before { background: var(--success); }
.status-badge.cancelled-plan { background: var(--danger-bg); color: var(--danger); }
.status-badge.cancelled-plan::before { background: var(--danger); }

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

/* Table Actions */
.table-actions {
  display: flex; align-items: center; gap: 4px;
  justify-content: flex-end;
  white-space: nowrap;
}
.action-link {
  font-size: 13px; font-weight: 500; color: var(--accent);
  cursor: pointer; padding: 4px 10px; border-radius: 6px;
  transition: all var(--duration) var(--ease);
  background: none; border: none; font-family: var(--font-cn);
}
.action-link:hover { background: var(--accent-bg); }
.action-link.danger { color: var(--danger); }
.action-link.danger:hover { background: var(--danger-bg); }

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
.font-num { font-family: var(--font-num); }

/* Dialog */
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
.required { color: var(--danger); }
.form-row .form-input {
  width: 100%; height: 42px; padding: 0 14px;
  border: 1px solid var(--border); border-radius: var(--radius-md);
  background: var(--white); color: var(--text);
  font-size: 14px; font-family: var(--font-cn); outline: none;
  transition: border-color var(--duration) var(--ease);
}
.form-row .form-input:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-bg); }
.form-error { margin-top: 12px; padding: 10px 14px; background: var(--danger-bg); color: var(--danger); font-size: 14px; border-radius: var(--radius-sm); }

/* Date Range Row */
.date-range-row {
  display: grid; grid-template-columns: 1fr 1fr; gap: 12px;
}

/* Radio Group */
.radio-group { display: flex; gap: 20px; align-items: center; }
.radio-label {
  display: flex; align-items: center; gap: 8px;
  font-size: 14px; color: var(--text); cursor: pointer;
  user-select: none;
}
.radio-label input[type="radio"] {
  width: 16px; height: 16px; cursor: pointer;
  accent-color: var(--accent);
}

/* Weekday Group */
.weekday-group {
  display: flex; gap: 8px; flex-wrap: wrap;
  margin-top: 10px; padding: 12px 14px;
  background: var(--surface); border-radius: var(--radius-sm);
  border: 1px solid var(--border-light);
}
.weekday-cb {
  display: flex; align-items: center; gap: 6px;
  font-size: 13px; color: var(--text-2); cursor: pointer;
  user-select: none;
}
.weekday-cb input[type="checkbox"] {
  width: 15px; height: 15px; cursor: pointer;
  accent-color: var(--accent);
}
</style>

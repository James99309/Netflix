<template>
  <div class="work-orders-page">
    <!-- Page Header -->
    <div class="page-header">
      <h1 class="page-title">服务工单</h1>
      <div class="header-actions">
        <button class="btn-secondary" @click="handleExport">
          <Download :size="16" />
          导出
        </button>
        <button class="btn-primary" @click="openCreate">
          <Plus :size="16" />
          新建工单
        </button>
      </div>
    </div>

    <!-- Stats Cards -->
    <div class="stats-row">
      <div class="stat-card" v-for="s in statCards" :key="s.key" @click="setStatusFilter(s.filterVal)">
        <div class="stat-label">{{ s.label }}</div>
        <div class="stat-value">{{ s.value }}</div>
      </div>
    </div>

    <!-- Filter Bar -->
    <div class="filter-bar">
      <div class="tab-group">
        <button v-for="tab in statusTabs" :key="tab.value"
          class="tab-btn" :class="{ active: filterStatus === tab.value }"
          @click="filterStatus = tab.value; loadOrders()">{{ tab.label }}</button>
      </div>
      <NfSelect v-model="filterType" :options="typeFilterOptions" placeholder="全部类型" compact @update:modelValue="loadOrders" />
      <input v-model="filterQuery" class="filter-input" placeholder="工单编号/名称" @keydown.enter="loadOrders" />
      <button class="filter-btn filter-btn-primary" @click="loadOrders">查询</button>
      <button class="filter-btn filter-btn-secondary" @click="resetFilter">重置</button>
    </div>

    <!-- Data Table -->
    <div class="data-table">
      <div class="table-header">
        <span>编号</span>
        <span>名称</span>
        <span>类型</span>
        <span>执行人</span>
        <span>创建时间</span>
        <span>状态</span>
        <span class="text-right">操作</span>
      </div>
      <div v-if="orders.length === 0" class="empty-state">
        <ClipboardList :size="48" class="icon" />
        <p>暂无工单数据</p>
      </div>
      <div v-for="o in orders" :key="o.id" class="table-row">
        <div class="table-cell num-col">{{ o.order_no }}</div>
        <div class="table-cell name-col clickable" @click="openDetail(o.id)">{{ o.name }}</div>
        <div class="table-cell">
          <span class="type-badge" :class="o.type === 0 ? 'repair' : 'maintenance'">{{ o.type_label }}</span>
        </div>
        <div class="table-cell muted" :title="(o.personnel_names||[]).join('、')">
          {{ (o.personnel_names||[]).join('、') || '—' }}
        </div>
        <div class="table-cell muted">{{ formatDate(o.created_at) }}</div>
        <div class="table-cell">
          <span class="status-badge" :class="statusClass(o.status)">{{ o.status_label }}</span>
        </div>
        <div class="table-cell table-actions">
          <button class="action-link" @click="openDetail(o.id)">详情</button>
          <button v-if="o.status === 0" class="action-link" @click="changeStatus(o, 1)">开始</button>
          <button v-if="o.status === 2" class="action-link" @click="changeStatus(o, 4)">通过</button>
          <button v-if="o.status === 2" class="action-link danger" @click="openReject(o)">驳回</button>
          <button v-if="![4,5].includes(o.status)" class="action-link danger" @click="confirmCancel(o)">取消</button>
          <button v-if="[4,5].includes(o.status)" class="action-link danger" @click="confirmDelete(o)">删除</button>
        </div>
      </div>
    </div>

    <!-- Pagination -->
    <div class="pagination" v-if="totalCount > 0">
      <span class="pagination-info">共计 <span class="font-num">{{ totalCount }}</span> 条</span>
      <div class="pagination-btns" v-if="totalPages > 1">
        <button class="page-btn" :disabled="page <= 1" @click="page--; loadOrders()">上一页</button>
        <span class="page-num">{{ page }} / {{ totalPages }}</span>
        <button class="page-btn" :disabled="page >= totalPages" @click="page++; loadOrders()">下一页</button>
      </div>
    </div>

    <!-- Create Modal -->
    <div class="dialog-mask" v-if="createVisible" @click.self="createVisible = false">
      <div class="dialog dialog-lg">
        <div class="dialog-header">
          <h3>新建工单</h3>
          <button class="btn-icon" @click="createVisible = false"><X :size="18" /></button>
        </div>
        <form @submit.prevent="doCreate" class="dialog-body">
          <div class="form-row">
            <label>工单类型 <span class="required">*</span></label>
            <div class="radio-group">
              <label class="radio-label"><input type="radio" v-model="form.type" :value="0" /> 维修工单</label>
              <label class="radio-label"><input type="radio" v-model="form.type" :value="1" /> 维保工单</label>
            </div>
          </div>
          <div class="form-row">
            <label>工单名称 <span class="required">*</span></label>
            <input v-model="form.name" class="form-input" placeholder="输入工单名称" />
          </div>
          <div class="form-row">
            <label>描述</label>
            <textarea v-model="form.description" class="form-input form-textarea" placeholder="工单描述（可选）" rows="3"></textarea>
          </div>
          <div class="form-row">
            <label>执行人员</label>
            <div class="member-group">
              <label v-for="p in cachedPersonnel" :key="p.id" class="member-cb">
                <input type="checkbox" :value="p.id" v-model="form.personnel_ids" />
                {{ p.name || ('#' + p.id) }}
              </label>
              <span v-if="cachedPersonnel.length === 0" class="member-empty">暂无人员</span>
            </div>
          </div>

          <!-- Repair: alarm picker -->
          <div class="form-row" v-if="form.type === 0">
            <label>关联告警 <span class="required">*</span></label>
            <div class="alarm-list" v-if="unlinkedAlarms.length > 0">
              <label v-for="a in unlinkedAlarms" :key="a.id" class="alarm-item">
                <input type="checkbox" :value="a.id" v-model="form.alarm_ids" />
                <div class="alarm-info">
                  <span class="alarm-name">{{ a.alarm_name || a.alarm_type }}</span>
                  <span class="alarm-device">{{ a.device_name || '' }}</span>
                </div>
              </label>
            </div>
            <div v-else class="member-empty">暂无未关联告警</div>
          </div>

          <!-- Maintenance: type picker -->
          <div class="form-row" v-if="form.type === 1">
            <label>维保类型 <span class="required">*</span></label>
            <div class="member-group">
              <label v-for="mt in maintenanceTypeOptions" :key="mt.value" class="member-cb">
                <input type="checkbox" :value="mt.value" v-model="form.maintenance_types" />
                {{ mt.label }}
              </label>
            </div>
          </div>

          <div class="dialog-footer">
            <button type="button" class="btn-secondary" @click="createVisible = false">取消</button>
            <button type="submit" class="btn-primary" :disabled="saving">{{ saving ? '提交中...' : '创建工单' }}</button>
          </div>
          <div class="form-error" v-if="formError">{{ formError }}</div>
        </form>
      </div>
    </div>

    <!-- Detail Modal -->
    <div class="dialog-mask" v-if="detailVisible" @click.self="detailVisible = false">
      <div class="dialog dialog-xl">
        <div class="dialog-header">
          <h3>工单详情 - {{ detail?.order_no }}</h3>
          <button class="btn-icon" @click="detailVisible = false"><X :size="18" /></button>
        </div>
        <div class="dialog-body" v-if="detail">
          <!-- Info section -->
          <div class="detail-info">
            <div class="info-grid">
              <div class="info-item"><span class="info-label">编号</span><span class="info-value mono">{{ detail.order_no }}</span></div>
              <div class="info-item"><span class="info-label">类型</span><span class="info-value">{{ detail.type_label }}</span></div>
              <div class="info-item"><span class="info-label">状态</span><span class="status-badge" :class="statusClass(detail.status)">{{ detail.status_label }}</span></div>
              <div class="info-item"><span class="info-label">创建人</span><span class="info-value">{{ detail.created_by }}</span></div>
              <div class="info-item"><span class="info-label">执行人</span><span class="info-value">{{ (detail.personnel_names||[]).join('、') || '—' }}</span></div>
              <div class="info-item"><span class="info-label">创建时间</span><span class="info-value">{{ formatDate(detail.created_at) }}</span></div>
              <div class="info-item" v-if="detail.started_at"><span class="info-label">开始时间</span><span class="info-value">{{ formatDate(detail.started_at) }}</span></div>
              <div class="info-item" v-if="detail.finished_at"><span class="info-label">完成时间</span><span class="info-value">{{ formatDate(detail.finished_at) }}</span></div>
            </div>
            <div v-if="detail.description" class="info-desc">{{ detail.description }}</div>
            <div v-if="detail.audit_remarks" class="info-reject">驳回原因：{{ detail.audit_remarks }}</div>
          </div>

          <!-- Sub-items: Alarm Items (type=0) -->
          <div class="sub-section" v-if="detail.type === 0 && detail.alarm_items?.length">
            <h4>维修项</h4>
            <div class="sub-table">
              <div v-for="item in detail.alarm_items" :key="item.id" class="sub-row">
                <span class="sub-name">{{ item.alarm_info }}</span>
                <span class="sub-device" v-if="item.device_name">{{ item.device_name }}</span>
                <span class="status-badge small" :class="alarmItemClass(item.status)">{{ item.status_label }}</span>
                <button v-if="item.status !== 1 && [1,3].includes(detail.status)"
                  class="action-link small" @click="completeAlarmItem(item)">完成</button>
                <span class="sub-remark" v-if="item.remark">{{ item.remark }}</span>
              </div>
            </div>
          </div>

          <!-- Sub-items: Maintenance Items (type=1) -->
          <div class="sub-section" v-if="detail.type === 1 && detail.maintenance_items?.length">
            <h4>维保项</h4>
            <div class="sub-table">
              <div v-for="item in detail.maintenance_items" :key="item.id" class="sub-row">
                <span class="sub-name">{{ item.title }}</span>
                <span class="status-badge small" :class="item.status === 1 ? 'done' : 'pending-item'">{{ item.status_label }}</span>
                <button v-if="item.status !== 1 && [1,3].includes(detail.status)"
                  class="action-link small" @click="completeMaintenanceItem(item)">完成</button>
                <span class="sub-remark" v-if="item.remark">{{ item.remark }}</span>
              </div>
            </div>
          </div>

          <!-- History Timeline -->
          <div class="sub-section" v-if="detail.history?.length">
            <h4>操作记录</h4>
            <div class="timeline">
              <div v-for="h in detail.history" :key="h.id" class="timeline-item">
                <div class="timeline-dot"></div>
                <div class="timeline-content">
                  <span class="timeline-title">{{ h.title }}</span>
                  <span class="timeline-time">{{ formatDate(h.created_at) }}</span>
                </div>
              </div>
            </div>
          </div>

          <!-- Detail actions -->
          <div class="detail-actions" v-if="detail.status < 4">
            <button v-if="detail.status === 0" class="btn-primary" @click="changeStatusFromDetail(1)">开始执行</button>
            <button v-if="[1,3].includes(detail.status)" class="btn-primary" @click="changeStatusFromDetail(2)">提交验收</button>
            <button v-if="detail.status === 2" class="btn-primary" @click="changeStatusFromDetail(4)">验收通过</button>
            <button v-if="detail.status === 2" class="btn-secondary btn-danger" @click="openReject(detail)">验收驳回</button>
            <button v-if="![4,5].includes(detail.status)" class="btn-secondary btn-danger" @click="confirmCancel(detail)">取消工单</button>
          </div>
        </div>
      </div>
    </div>

    <!-- Reject Modal -->
    <div class="dialog-mask" v-if="rejectVisible" @click.self="rejectVisible = false">
      <div class="dialog">
        <div class="dialog-header">
          <h3>驳回工单</h3>
          <button class="btn-icon" @click="rejectVisible = false"><X :size="18" /></button>
        </div>
        <form @submit.prevent="doReject" class="dialog-body">
          <div class="form-row">
            <label>驳回原因 <span class="required">*</span></label>
            <textarea v-model="rejectRemarks" class="form-input form-textarea" placeholder="请填写驳回原因" rows="3"></textarea>
          </div>
          <div class="dialog-footer">
            <button type="button" class="btn-secondary" @click="rejectVisible = false">取消</button>
            <button type="submit" class="btn-primary btn-danger-solid">确认驳回</button>
          </div>
        </form>
      </div>
    </div>

    <!-- Confirm dialogs -->
    <NfConfirm v-model:visible="cancelConfirmVisible" title="取消工单"
      :message="`确定要取消工单「${actionTarget?.name}」？`" confirm-text="确认取消"
      @confirm="doCancel" />
    <NfConfirm v-model:visible="deleteConfirmVisible" title="删除工单"
      :message="`确定要删除工单「${actionTarget?.name}」？删除后不可恢复。`" confirm-text="确认删除"
      @confirm="doDelete" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { api, download } from '../api'
import { Plus, X, ClipboardList, Download } from 'lucide-vue-next'
import NfSelect from '../components/NfSelect.vue'
import NfConfirm from '../components/NfConfirm.vue'
import { useProjectStore } from '../stores/project'

const projectStore = useProjectStore()

// ===== Data =====
const orders = ref([])
const stats = ref({})
const totalCount = ref(0)
const page = ref(1)
const pageSize = 20
const cachedPersonnel = ref([])
const unlinkedAlarms = ref([])
const detail = ref(null)

// ===== Filters =====
const filterStatus = ref('')
const filterType = ref('')
const filterQuery = ref('')

const statusTabs = [
  { value: '', label: '全部' },
  { value: '0', label: '待处理' },
  { value: '1,2,3', label: '处理中' },
  { value: '4', label: '已完成' },
  { value: '5', label: '已取消' },
]

const typeFilterOptions = [
  { value: '', label: '全部类型' },
  { value: '0', label: '维修工单' },
  { value: '1', label: '维保工单' },
]

const maintenanceTypeOptions = [
  { value: 1, label: '设备清灰' },
  { value: 2, label: '设备运行检查' },
  { value: 3, label: '设备指标测试' },
  { value: 4, label: '通话质量测试' },
]

// ===== Modal State =====
const createVisible = ref(false)
const detailVisible = ref(false)
const rejectVisible = ref(false)
const cancelConfirmVisible = ref(false)
const deleteConfirmVisible = ref(false)
const actionTarget = ref(null)
const rejectRemarks = ref('')
const saving = ref(false)
const formError = ref('')

const form = ref({ type: 0, name: '', description: '', personnel_ids: [], alarm_ids: [], maintenance_types: [] })

// ===== Computed =====
const totalPages = computed(() => Math.ceil(totalCount.value / pageSize))

const statCards = computed(() => [
  { key: 'pending', label: '待处理', value: stats.value.pending || 0, filterVal: '0' },
  { key: 'in_progress', label: '处理中', value: stats.value.in_progress || 0, filterVal: '1,2,3' },
  { key: 'completed', label: '已完成', value: stats.value.completed || 0, filterVal: '4' },
  { key: 'cancelled', label: '已取消', value: stats.value.cancelled || 0, filterVal: '5' },
])

// ===== Helpers =====
function formatDate(iso) {
  if (!iso) return '—'
  return iso.replace('T', ' ').substring(0, 16)
}

function statusClass(s) {
  return { 0: 'pending-wo', 1: 'active-wo', 2: 'review-wo', 3: 'rejected-wo', 4: 'done-wo', 5: 'cancelled-wo' }[s] || ''
}

function alarmItemClass(s) {
  return { 0: 'pending-item', 1: 'done', 2: 'active-wo' }[s] || ''
}

function setStatusFilter(val) {
  filterStatus.value = val
  page.value = 1
  loadOrders()
}

function resetFilter() {
  filterStatus.value = ''
  filterType.value = ''
  filterQuery.value = ''
  page.value = 1
  loadOrders()
}

// ===== API =====
async function loadStats() {
  try { stats.value = await api.get('/api/work-orders/stats' + (projectStore.currentProjectId ? '?project_id=' + projectStore.currentProjectId : '')) } catch {}
}

async function handleExport() {
  const params = new URLSearchParams()
  if (filterStatus.value) params.set('status', filterStatus.value)
  if (filterType.value) params.set('type', filterType.value)
  const qs = params.toString()
  await download('/api/work-orders/export' + (qs ? '?' + qs : ''))
}

async function loadOrders() {
  try {
    const params = new URLSearchParams()
    params.set('page', page.value)
    params.set('page_size', pageSize)
    if (filterStatus.value) params.set('status', filterStatus.value)
    if (filterType.value) params.set('type', filterType.value)
    if (filterQuery.value.trim()) params.set('q', filterQuery.value.trim())
    if (projectStore.currentProjectId) params.set('project_id', projectStore.currentProjectId)
    const data = await api.get(`/api/work-orders?${params}`)
    orders.value = data.items || []
    totalCount.value = data.total || 0
  } catch {}
}

watch(() => projectStore.currentProjectId, () => { loadOrders(); loadStats() })

async function loadPersonnel() {
  try { cachedPersonnel.value = (await api.get('/api/personnel')).items || await api.get('/api/personnel') } catch {}
  if (!Array.isArray(cachedPersonnel.value)) cachedPersonnel.value = cachedPersonnel.value?.items || []
}

async function loadUnlinkedAlarms() {
  try { unlinkedAlarms.value = await api.get('/api/work-orders/unlinked-alarms') } catch {}
}

// ===== Create =====
function openCreate() {
  form.value = { type: 0, name: '', description: '', personnel_ids: [], alarm_ids: [], maintenance_types: [] }
  formError.value = ''
  loadUnlinkedAlarms()
  createVisible.value = true
}

async function doCreate() {
  formError.value = ''
  const f = form.value
  if (!f.name.trim()) { formError.value = '工单名称不能为空'; return }
  if (f.type === 0 && (!f.alarm_ids || f.alarm_ids.length === 0)) { formError.value = '维修工单必须关联至少一条告警'; return }
  if (f.type === 1 && (!f.maintenance_types || f.maintenance_types.length === 0)) { formError.value = '维保工单必须选择至少一种维保类型'; return }
  if (projectStore.currentProjectId) f.project_id = projectStore.currentProjectId
  saving.value = true
  try {
    await api.post('/api/work-orders', f)
    createVisible.value = false
    await Promise.all([loadOrders(), loadStats()])
  } catch (e) {
    formError.value = e.message || '创建失败'
  } finally {
    saving.value = false
  }
}

// ===== Detail =====
async function openDetail(id) {
  try {
    detail.value = await api.get(`/api/work-orders/${id}`)
    detailVisible.value = true
  } catch {}
}

async function refreshDetail() {
  if (!detail.value) return
  try { detail.value = await api.get(`/api/work-orders/${detail.value.id}`) } catch {}
}

// ===== Status Changes =====
async function changeStatus(order, target) {
  try {
    await api.put(`/api/work-orders/${order.id}/status`, { status: target })
    await Promise.all([loadOrders(), loadStats()])
  } catch (e) {
    alert(e.message || '操作失败')
  }
}

async function changeStatusFromDetail(target) {
  if (!detail.value) return
  try {
    await api.put(`/api/work-orders/${detail.value.id}/status`, { status: target })
    await Promise.all([refreshDetail(), loadOrders(), loadStats()])
  } catch (e) {
    alert(e.message || '操作失败')
  }
}

// ===== Reject =====
function openReject(order) {
  actionTarget.value = order
  rejectRemarks.value = ''
  rejectVisible.value = true
}

async function doReject() {
  if (!rejectRemarks.value.trim()) return
  try {
    await api.put(`/api/work-orders/${actionTarget.value.id}/status`, {
      status: 3, audit_remarks: rejectRemarks.value.trim()
    })
    rejectVisible.value = false
    await Promise.all([loadOrders(), loadStats()])
    if (detailVisible.value) await refreshDetail()
  } catch (e) {
    alert(e.message || '操作失败')
  }
}

// ===== Cancel =====
function confirmCancel(order) {
  actionTarget.value = order
  cancelConfirmVisible.value = true
}

async function doCancel() {
  try {
    await api.put(`/api/work-orders/${actionTarget.value.id}/status`, { status: 5 })
    await Promise.all([loadOrders(), loadStats()])
    if (detailVisible.value) await refreshDetail()
  } catch (e) {
    alert(e.message || '操作失败')
  }
}

// ===== Complete Sub-Items =====
async function completeAlarmItem(item) {
  try {
    await api.put(`/api/work-orders/${detail.value.id}/alarm-items/${item.id}/complete`, {})
    await refreshDetail()
  } catch (e) { alert(e.message || '操作失败') }
}

async function completeMaintenanceItem(item) {
  try {
    await api.put(`/api/work-orders/${detail.value.id}/maintenance-items/${item.id}/complete`, {})
    await refreshDetail()
  } catch (e) { alert(e.message || '操作失败') }
}

// ===== Delete =====
function confirmDelete(order) {
  actionTarget.value = order
  deleteConfirmVisible.value = true
}

async function doDelete() {
  try {
    await api.delete(`/api/work-orders/${actionTarget.value.id}`)
    await Promise.all([loadOrders(), loadStats()])
    if (detailVisible.value) detailVisible.value = false
  } catch (e) {
    alert(e.message || '删除失败')
  }
}

// ===== Init =====
onMounted(async () => {
  await loadPersonnel()
  await Promise.all([loadOrders(), loadStats()])
})
</script>

<style scoped>
/* Layout */
.page-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 24px; }
.page-title { font-size: 28px; font-weight: 700; margin-bottom: 0; }

/* Buttons */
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
.btn-danger { color: var(--danger); border-color: var(--danger); }
.btn-danger:hover { background: var(--danger-bg); }
.btn-danger-solid { background: var(--danger); color: #fff; border: none; }
.btn-danger-solid:hover { opacity: 0.85; }
.btn-icon {
  width: 32px; height: 32px; border: none;
  border-radius: var(--radius-sm); background: transparent;
  color: var(--text-3); cursor: pointer;
  display: flex; align-items: center; justify-content: center;
}
.btn-icon:hover { background: var(--surface); color: var(--text); }

/* Stats Cards */
.stats-row { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 24px; }
.stat-card {
  padding: 20px; border-radius: var(--radius-md);
  background: var(--white); border: 1px solid var(--border-light);
  cursor: pointer; transition: all var(--duration) var(--ease);
}
.stat-card:hover { border-color: var(--accent); }
.stat-label { font-size: 13px; color: var(--text-3); margin-bottom: 8px; }
.stat-value { font-size: 28px; font-weight: 700; font-family: var(--font-num); color: var(--text); }

/* Filter Bar */
.filter-bar { display: flex; align-items: center; gap: 12px; margin-bottom: 20px; flex-wrap: wrap; }
.tab-group { display: flex; gap: 4px; margin-right: 8px; }
.tab-btn {
  padding: 8px 16px; border: 1px solid var(--border); border-radius: var(--radius-sm);
  background: var(--white); color: var(--text-2); font-size: 13px; font-weight: 500;
  cursor: pointer; transition: all var(--duration) var(--ease); font-family: var(--font-cn);
}
.tab-btn.active { background: var(--black); color: var(--bg); border-color: var(--black); }
.tab-btn:hover:not(.active) { background: var(--surface-hover); }
.filter-input {
  height: 40px; padding: 0 14px;
  border: 1px solid var(--border); border-radius: var(--radius-md);
  background: var(--white); color: var(--text);
  font-size: 14px; font-family: var(--font-cn); outline: none;
  width: 180px;
}
.filter-input:focus { border-color: var(--accent); }
.filter-input::placeholder { color: var(--text-3); }
.filter-btn {
  height: 40px; padding: 0 20px; border: none; border-radius: var(--radius-sm);
  font-size: 14px; font-weight: 500; font-family: var(--font-cn);
  cursor: pointer; display: inline-flex; align-items: center;
}
.filter-btn-primary { background: var(--black); color: var(--bg); }
.filter-btn-primary:hover { opacity: 0.85; }
.filter-btn-secondary { background: var(--white); color: var(--text-2); border: 1px solid var(--border); }
.filter-btn-secondary:hover { background: var(--surface-hover); }

/* Data Table */
.data-table { width: 100%; }
.table-header {
  display: grid; grid-template-columns: 140px 1fr 90px 140px 150px 90px 200px;
  padding: 12px 16px; font-size: 13px; font-weight: 500;
  color: var(--text-3); border-bottom: 1px solid var(--border);
}
.table-row {
  display: grid; grid-template-columns: 140px 1fr 90px 140px 150px 90px 200px;
  align-items: center; padding: 14px 16px;
  border-bottom: 1px solid var(--border-light);
  transition: background var(--duration) var(--ease);
}
.table-row:hover { background: var(--surface-hover); }
.table-cell { font-size: 14px; color: var(--text); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.table-cell.num-col { font-family: var(--font-num); color: var(--text-3); font-size: 13px; }
.table-cell.name-col { font-weight: 500; }
.table-cell.clickable { cursor: pointer; color: var(--accent); }
.table-cell.clickable:hover { text-decoration: underline; }
.table-cell.muted { color: var(--text-2); }
.text-right { text-align: right; }

/* Status Badges */
.status-badge {
  display: inline-flex; align-items: center; gap: 5px;
  padding: 3px 10px; border-radius: 12px; font-size: 12px; font-weight: 550;
}
.status-badge::before { content: ''; width: 6px; height: 6px; border-radius: 50%; }
.status-badge.small { font-size: 11px; padding: 2px 8px; }
.status-badge.small::before { width: 5px; height: 5px; }
.pending-wo { background: var(--surface); color: var(--text-2); }
.pending-wo::before { background: var(--text-3); }
.active-wo { background: var(--warning-bg); color: var(--warning); }
.active-wo::before { background: var(--warning); }
.review-wo { background: #eef4ff; color: #3b82f6; }
.review-wo::before { background: #3b82f6; }
.rejected-wo { background: var(--danger-bg); color: var(--danger); }
.rejected-wo::before { background: var(--danger); }
.done-wo, .done { background: var(--success-bg); color: var(--success); }
.done-wo::before, .done::before { background: var(--success); }
.cancelled-wo { background: var(--surface); color: var(--text-3); }
.cancelled-wo::before { background: var(--text-3); }
.pending-item { background: var(--surface); color: var(--text-2); }
.pending-item::before { background: var(--text-3); }

.type-badge {
  display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 12px; font-weight: 500;
}
.type-badge.repair { background: var(--danger-bg); color: var(--danger); }
.type-badge.maintenance { background: var(--warning-bg); color: var(--warning); }

/* Table Actions */
.table-actions { display: flex; align-items: center; gap: 2px; justify-content: flex-end; white-space: nowrap; }
.action-link {
  font-size: 13px; font-weight: 500; color: var(--accent);
  cursor: pointer; padding: 4px 8px; border-radius: 6px;
  background: none; border: none; font-family: var(--font-cn);
}
.action-link:hover { background: var(--accent-bg); }
.action-link.danger { color: var(--danger); }
.action-link.danger:hover { background: var(--danger-bg); }
.action-link.small { font-size: 12px; padding: 2px 6px; }

/* Empty State */
.empty-state { padding: 80px 20px; text-align: center; color: var(--text-3); }
.empty-state .icon { margin-bottom: 16px; opacity: 0.4; }

/* Pagination */
.pagination { display: flex; align-items: center; justify-content: space-between; padding: 20px 16px 0; }
.pagination-info { font-size: 13px; color: var(--text-3); }
.font-num { font-family: var(--font-num); }
.pagination-btns { display: flex; align-items: center; gap: 12px; }
.page-btn {
  padding: 6px 14px; border: 1px solid var(--border); border-radius: var(--radius-sm);
  background: var(--white); color: var(--text-2); font-size: 13px; cursor: pointer;
}
.page-btn:disabled { opacity: 0.4; cursor: not-allowed; }
.page-num { font-size: 13px; color: var(--text-3); font-family: var(--font-num); }

/* Dialog */
.dialog-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.3); backdrop-filter: blur(4px);
  display: flex; align-items: center; justify-content: center; z-index: 500;
}
.dialog {
  background: var(--white); border-radius: var(--radius-lg);
  box-shadow: var(--shadow-dropdown); width: 560px; max-height: 90vh; overflow-y: auto;
}
.dialog-lg { width: 640px; }
.dialog-xl { width: 760px; }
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
}
.form-row .form-input:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-bg); }
.form-textarea { height: auto; padding: 10px 14px; resize: vertical; }
.form-error { margin-top: 12px; padding: 10px 14px; background: var(--danger-bg); color: var(--danger); font-size: 14px; border-radius: var(--radius-sm); }

/* Member Group */
.member-group {
  display: flex; gap: 8px; flex-wrap: wrap;
  padding: 12px 14px; background: var(--surface); border-radius: var(--radius-sm);
  border: 1px solid var(--border-light); max-height: 180px; overflow-y: auto;
}
.member-cb {
  display: flex; align-items: center; gap: 6px;
  font-size: 13px; color: var(--text-2); cursor: pointer; user-select: none;
}
.member-cb input[type="checkbox"] { width: 15px; height: 15px; cursor: pointer; accent-color: var(--accent); }
.member-empty { color: var(--text-3); font-size: 13px; padding: 8px 0; }

/* Alarm picker */
.alarm-list {
  max-height: 200px; overflow-y: auto; padding: 8px;
  background: var(--surface); border: 1px solid var(--border-light); border-radius: var(--radius-sm);
}
.alarm-item {
  display: flex; align-items: center; gap: 10px; padding: 8px 6px;
  border-bottom: 1px solid var(--border-light); cursor: pointer; user-select: none;
}
.alarm-item:last-child { border-bottom: none; }
.alarm-item input[type="checkbox"] { width: 15px; height: 15px; accent-color: var(--accent); flex-shrink: 0; }
.alarm-info { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.alarm-name { font-size: 13px; color: var(--text); }
.alarm-device { font-size: 12px; color: var(--text-3); }

/* Radio Group */
.radio-group { display: flex; gap: 20px; }
.radio-label { display: flex; align-items: center; gap: 8px; font-size: 14px; color: var(--text); cursor: pointer; }
.radio-label input[type="radio"] { width: 16px; height: 16px; accent-color: var(--accent); }

/* Detail */
.detail-info { margin-bottom: 24px; }
.info-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 14px 24px; }
.info-item { display: flex; flex-direction: column; gap: 4px; }
.info-label { font-size: 12px; color: var(--text-3); }
.info-value { font-size: 14px; color: var(--text); }
.info-value.mono { font-family: var(--font-num); }
.info-desc { margin-top: 16px; padding: 12px; background: var(--surface); border-radius: var(--radius-sm); font-size: 14px; color: var(--text-2); }
.info-reject { margin-top: 12px; padding: 10px 14px; background: var(--danger-bg); color: var(--danger); border-radius: var(--radius-sm); font-size: 13px; }

/* Sub-items section */
.sub-section { margin-bottom: 24px; }
.sub-section h4 { font-size: 15px; font-weight: 600; margin-bottom: 12px; color: var(--text); }
.sub-table { background: var(--surface); border-radius: var(--radius-sm); border: 1px solid var(--border-light); }
.sub-row {
  display: flex; align-items: center; gap: 12px; padding: 10px 14px;
  border-bottom: 1px solid var(--border-light);
}
.sub-row:last-child { border-bottom: none; }
.sub-name { font-size: 14px; color: var(--text); flex: 1; }
.sub-device { font-size: 12px; color: var(--text-3); }
.sub-remark { font-size: 12px; color: var(--text-3); }

/* Timeline */
.timeline { padding-left: 12px; }
.timeline-item { display: flex; gap: 12px; padding-bottom: 16px; position: relative; }
.timeline-item:not(:last-child)::after {
  content: ''; position: absolute; left: 4px; top: 14px;
  width: 1px; height: calc(100% - 6px); background: var(--border);
}
.timeline-dot { width: 9px; height: 9px; border-radius: 50%; background: var(--accent); margin-top: 5px; flex-shrink: 0; }
.timeline-content { display: flex; flex-direction: column; gap: 4px; }
.timeline-title { font-size: 13px; color: var(--text); }
.timeline-time { font-size: 12px; color: var(--text-3); font-family: var(--font-num); }

/* Detail actions */
.detail-actions { display: flex; gap: 12px; padding-top: 16px; border-top: 1px solid var(--border-light); }
</style>

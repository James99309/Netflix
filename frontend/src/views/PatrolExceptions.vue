<template>
  <div class="patrol-exceptions-page">
    <!-- Page Header -->
    <div class="page-header">
      <h1 class="page-title">巡更异常</h1>
      <button class="btn-primary" @click="openCreateModal">
        <Plus :size="16" />
        新建异常
      </button>
    </div>

    <!-- Filter Bar -->
    <div class="filter-bar">
      <div class="filter-group">
        <span class="filter-label">异常类型</span>
        <NfSelect
          v-model="filterType"
          :options="typeFilterOptions"
          placeholder="全部"
          compact
        />
      </div>
      <div class="filter-group">
        <span class="filter-label">处理状态</span>
        <NfSelect
          v-model="filterStatus"
          :options="statusFilterOptions"
          placeholder="全部"
          compact
        />
      </div>
      <div class="filter-divider"></div>
      <div class="filter-actions">
        <button class="btn-filter primary" @click="loadList">
          <Search :size="14" />
          查询
        </button>
        <button class="btn-filter secondary" @click="resetFilters">
          <RotateCcw :size="14" />
          重置
        </button>
      </div>
    </div>

    <!-- Data Table -->
    <div class="data-table">
      <div class="table-header">
        <span>ID</span>
        <span>类型</span>
        <span>位置描述</span>
        <span>上报人</span>
        <span>关联任务</span>
        <span>上报时间</span>
        <span>状态</span>
        <span class="text-right">操作</span>
      </div>
      <div v-if="exceptions.length === 0" class="empty-state">
        <AlertTriangle :size="48" class="icon" />
        <p>暂无异常数据</p>
      </div>
      <div
        v-for="exc in exceptions"
        :key="exc.id"
        class="table-row"
      >
        <div class="table-cell id-col">#{{ exc.id }}</div>
        <div class="table-cell">
          <span class="type-tag" :class="typeMap[exc.exception_type]?.cls || 'other'">
            {{ typeMap[exc.exception_type]?.label || exc.exception_type }}
          </span>
        </div>
        <div class="table-cell muted">{{ exc.location_desc || '\u2014' }}</div>
        <div class="table-cell muted">{{ exc.reporter_name || '\u2014' }}</div>
        <div class="table-cell muted">{{ exc.task_name || '\u2014' }}</div>
        <div class="table-cell muted font-num">{{ fmtDatetime(exc.created_at) }}</div>
        <div class="table-cell">
          <span class="status-badge" :class="statusMap[exc.status]?.cls || 'pending'">
            {{ statusMap[exc.status]?.label || exc.status }}
          </span>
        </div>
        <div class="table-cell table-actions">
          <button class="action-link" @click="openDetail(exc)">查看</button>
          <button v-if="exc.status === 'pending'" class="action-link" @click="openResolve(exc)">处理</button>
          <button class="action-link danger" @click="confirmDelete(exc)">删除</button>
        </div>
      </div>
    </div>

    <div class="pagination" v-if="exceptions.length > 0">
      <span class="pagination-info">共计 <span class="font-num">{{ exceptions.length }}</span> 条</span>
    </div>

    <!-- Detail Modal -->
    <div class="dialog-mask" v-if="detailVisible" @click.self="detailVisible = false">
      <div class="dialog">
        <div class="dialog-header">
          <h3>异常详情 #{{ current?.id }}</h3>
          <button class="btn-icon" @click="detailVisible = false"><X :size="18" /></button>
        </div>
        <div class="dialog-body">
          <div class="detail-row"><span class="detail-label">类型</span><span>{{ typeMap[current?.exception_type]?.label || current?.exception_type }}</span></div>
          <div class="detail-row"><span class="detail-label">状态</span><span>{{ statusMap[current?.status]?.label || current?.status }}</span></div>
          <div class="detail-row"><span class="detail-label">位置描述</span><span>{{ current?.location_desc || '—' }}</span></div>
          <div class="detail-row"><span class="detail-label">上报人</span><span>{{ current?.reporter_name || '—' }}</span></div>
          <div class="detail-row"><span class="detail-label">关联任务</span><span>{{ current?.task_name || '—' }}</span></div>
          <div class="detail-row"><span class="detail-label">上报时间</span><span class="font-num">{{ fmtDatetime(current?.created_at) }}</span></div>
          <div class="detail-row"><span class="detail-label">备注</span><span>{{ current?.remark || '—' }}</span></div>
          <div v-if="current?.status === 'resolved'" class="detail-row"><span class="detail-label">处理时间</span><span class="font-num">{{ fmtDatetime(current?.resolved_at) }}</span></div>
          <div v-if="current?.status === 'resolved'" class="detail-row"><span class="detail-label">处理说明</span><span>{{ current?.resolution_note || '—' }}</span></div>
        </div>
      </div>
    </div>

    <!-- Resolve Modal -->
    <div class="dialog-mask" v-if="resolveVisible" @click.self="resolveVisible = false">
      <div class="dialog">
        <div class="dialog-header">
          <h3>处理异常 #{{ current?.id }}</h3>
          <button class="btn-icon" @click="resolveVisible = false"><X :size="18" /></button>
        </div>
        <form @submit.prevent="doResolve" class="dialog-body">
          <div class="form-row">
            <label>处理说明</label>
            <textarea v-model="resolveNote" class="form-input" rows="4" placeholder="填写处理经过或结论"></textarea>
          </div>
          <div class="dialog-footer">
            <button type="button" class="btn-secondary" @click="resolveVisible = false">取消</button>
            <button type="submit" class="btn-primary">确认处理</button>
          </div>
          <div class="form-error" v-if="formError">{{ formError }}</div>
        </form>
      </div>
    </div>

    <!-- Create Modal -->
    <div class="dialog-mask" v-if="createVisible" @click.self="createVisible = false">
      <div class="dialog">
        <div class="dialog-header">
          <h3>新建异常上报</h3>
          <button class="btn-icon" @click="createVisible = false"><X :size="18" /></button>
        </div>
        <form @submit.prevent="doCreate" class="dialog-body">
          <div class="form-row">
            <label>异常类型 <span class="required">*</span></label>
            <NfSelect v-model="createForm.exception_type" :options="typeOptions" placeholder="请选择类型" />
          </div>
          <div class="form-row">
            <label>位置描述</label>
            <input v-model="createForm.location_desc" class="form-input" placeholder="描述异常发生位置" />
          </div>
          <div class="form-row">
            <label>关联任务（可选）</label>
            <input v-model="createForm.task_id" class="form-input" type="number" placeholder="巡更任务 ID，选填" />
          </div>
          <div class="form-row">
            <label>上报人（可选）</label>
            <NfSelect v-model="createForm.reporter_id" :options="personnelOptions" placeholder="请选择人员" />
          </div>
          <div class="form-row">
            <label>详细说明</label>
            <textarea v-model="createForm.remark" class="form-input" rows="3" placeholder="描述异常情况"></textarea>
          </div>
          <div class="dialog-footer">
            <button type="button" class="btn-secondary" @click="createVisible = false">取消</button>
            <button type="submit" class="btn-primary">提交</button>
          </div>
          <div class="form-error" v-if="formError">{{ formError }}</div>
        </form>
      </div>
    </div>

    <NfConfirm
      v-model:visible="deleteConfirmVisible"
      title="确认删除"
      :message="`确定要删除异常 #${deletingExc?.id} 吗？`"
      confirm-text="确定删除"
      @confirm="doDelete"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { api } from '../api'
import { Plus, X, Search, RotateCcw, AlertTriangle } from 'lucide-vue-next'
import NfSelect from '../components/NfSelect.vue'
import NfConfirm from '../components/NfConfirm.vue'
import { useProjectStore } from '../stores/project'

const projectStore = useProjectStore()

const typeMap = {
  device_fault:       { label: '设备故障',   cls: 'device' },
  access_control:     { label: '门禁问题',   cls: 'access' },
  safety_hazard:      { label: '安全隐患',   cls: 'hazard' },
  suspicious_person:  { label: '可疑人员',   cls: 'person' },
  suspicious_item:    { label: '可疑物品',   cls: 'item' },
  suspicious_smell:   { label: '可疑气味',   cls: 'smell' },
  suspicious_sound:   { label: '可疑声音',   cls: 'sound' },
  suspicious_vehicle: { label: '可疑车辆',   cls: 'vehicle' },
  other:              { label: '其他',       cls: 'other' },
}

const statusMap = {
  pending:  { label: '待处理', cls: 'pending' },
  resolved: { label: '已处理', cls: 'done' },
}

const typeOptions = Object.entries(typeMap).map(([value, v]) => ({ value, label: v.label }))

const typeFilterOptions = [{ value: '', label: '全部' }, ...typeOptions]
const statusFilterOptions = [
  { value: '', label: '全部' },
  { value: 'pending', label: '待处理' },
  { value: 'resolved', label: '已处理' },
]

const exceptions = ref([])
const personnel = ref([])
const filterType = ref('')
const filterStatus = ref('')

const personnelOptions = computed(() => [
  { value: '', label: '无' },
  ...personnel.value.map(p => ({ value: p.id, label: p.name || String(p.id) })),
])

// modals
const detailVisible = ref(false)
const resolveVisible = ref(false)
const createVisible = ref(false)
const current = ref(null)
const resolveNote = ref('')
const formError = ref('')

const createForm = ref({
  exception_type: 'other',
  location_desc: '',
  task_id: '',
  reporter_id: '',
  remark: '',
})

// delete confirm
const deleteConfirmVisible = ref(false)
const deletingExc = ref(null)

function fmtDatetime(s) {
  if (!s) return '\u2014'
  return s.replace('T', ' ').replace(/:\d{2}(\.\d+)?Z?$/, '')
}

async function loadList() {
  const params = new URLSearchParams()
  if (filterType.value) params.set('exception_type', filterType.value)
  if (filterStatus.value) params.set('status', filterStatus.value)
  if (projectStore.currentProjectId) params.set('project_id', projectStore.currentProjectId)
  const qs = params.toString()
  try {
    exceptions.value = await api.get('/api/patrol/exceptions' + (qs ? '?' + qs : ''))
  } catch {
    exceptions.value = []
  }
}

watch(() => projectStore.currentProjectId, () => { loadList() })

async function loadPersonnel() {
  try {
    personnel.value = await api.get('/api/personnel')
  } catch {
    personnel.value = []
  }
}

function resetFilters() {
  filterType.value = ''
  filterStatus.value = ''
  loadList()
}

function openDetail(exc) {
  current.value = exc
  detailVisible.value = true
}

function openResolve(exc) {
  current.value = exc
  resolveNote.value = ''
  formError.value = ''
  resolveVisible.value = true
}

async function doResolve() {
  formError.value = ''
  try {
    await api.post(`/api/patrol/exceptions/${current.value.id}/resolve`, { resolution_note: resolveNote.value })
    resolveVisible.value = false
    await loadList()
  } catch (e) {
    formError.value = e.message || '处理失败'
  }
}

function openCreateModal() {
  createForm.value = {
    exception_type: 'other',
    location_desc: '',
    task_id: '',
    reporter_id: '',
    remark: '',
  }
  formError.value = ''
  createVisible.value = true
}

async function doCreate() {
  formError.value = ''
  const payload = {
    exception_type: createForm.value.exception_type,
    location_desc: createForm.value.location_desc || null,
    remark: createForm.value.remark || null,
  }
  if (createForm.value.task_id) payload.task_id = parseInt(createForm.value.task_id)
  if (createForm.value.reporter_id) payload.reporter_id = parseInt(createForm.value.reporter_id)
  try {
    await api.post('/api/patrol/exceptions', payload)
    createVisible.value = false
    await loadList()
  } catch (e) {
    formError.value = e.message || '创建失败'
  }
}

function confirmDelete(exc) {
  deletingExc.value = exc
  deleteConfirmVisible.value = true
}

async function doDelete() {
  if (!deletingExc.value) return
  try {
    await api.delete(`/api/patrol/exceptions/${deletingExc.value.id}`)
    await loadList()
  } catch {}
  deletingExc.value = null
}

onMounted(async () => {
  await Promise.all([loadList(), loadPersonnel()])
})
</script>

<style scoped>
.page-header {
  display: flex; align-items: center; justify-content: space-between;
  margin-bottom: 24px;
}
.page-title { font-size: 28px; font-weight: 700; }

.btn-primary {
  display: flex; align-items: center; gap: 8px;
  padding: 10px 20px; border: none;
  border-radius: var(--radius-btn);
  background: var(--black); color: var(--bg);
  font-size: 14px; font-weight: 600; cursor: pointer;
}
.btn-primary:hover { opacity: 0.85; }
.btn-secondary {
  padding: 10px 20px; border: 1px solid var(--border);
  border-radius: var(--radius-btn);
  background: var(--white); color: var(--text);
  font-size: 14px; cursor: pointer;
}
.btn-secondary:hover { background: var(--surface); }
.btn-icon {
  width: 32px; height: 32px; border: none;
  border-radius: var(--radius-sm); background: transparent;
  color: var(--text-3); cursor: pointer;
  display: flex; align-items: center; justify-content: center;
}
.btn-icon:hover { background: var(--surface); color: var(--text); }

/* Filter Bar */
.filter-bar {
  display: flex; align-items: center; gap: 16px;
  background: var(--card-bg); border-radius: var(--radius-lg);
  padding: 14px 18px; margin-bottom: 20px; flex-wrap: wrap;
}
.filter-group { display: flex; align-items: center; gap: 8px; }
.filter-label { font-size: 13px; color: var(--text-2); white-space: nowrap; }
.filter-divider { flex: 1; }
.filter-actions { display: flex; gap: 8px; }
.btn-filter {
  display: inline-flex; align-items: center; gap: 6px;
  height: 36px; padding: 0 16px;
  border: none; border-radius: var(--radius-sm);
  font-size: 13px; font-weight: 500; cursor: pointer;
}
.btn-filter.primary { background: var(--black); color: var(--bg); }
.btn-filter.primary:hover { opacity: 0.85; }
.btn-filter.secondary { background: var(--surface); color: var(--text-2); }
.btn-filter.secondary:hover { background: var(--surface-hover); color: var(--text); }

/* Data Table */
.data-table { width: 100%; }
.table-header {
  display: grid;
  grid-template-columns: 60px 110px 1fr 100px 140px 160px 100px 160px;
  padding: 12px 16px;
  font-size: 13px; font-weight: 500; color: var(--text-3);
  border-bottom: 1px solid var(--border);
}
.table-row {
  display: grid;
  grid-template-columns: 60px 110px 1fr 100px 140px 160px 100px 160px;
  align-items: center;
  padding: 14px 16px;
  border-bottom: 1px solid var(--border-light);
}
.table-row:hover { background: var(--surface-hover); }
.table-cell {
  font-size: 14px; color: var(--text);
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.table-cell.id-col { font-family: var(--font-num); color: var(--text-3); font-size: 13px; }
.table-cell.muted { color: var(--text-2); }
.text-right { text-align: right; }

.type-tag {
  display: inline-block;
  padding: 3px 10px; border-radius: 10px;
  font-size: 12px; font-weight: 550;
}
.type-tag.device   { background: var(--warning-bg); color: var(--warning); }
.type-tag.access   { background: var(--accent-bg); color: var(--accent); }
.type-tag.hazard   { background: var(--danger-bg); color: var(--danger); }
.type-tag.person,
.type-tag.item,
.type-tag.smell,
.type-tag.sound,
.type-tag.vehicle  { background: var(--surface); color: var(--text-2); }
.type-tag.other    { background: var(--surface); color: var(--text-3); }

.status-badge {
  display: inline-flex; align-items: center; gap: 5px;
  padding: 3px 10px; border-radius: 12px;
  font-size: 12px; font-weight: 550;
}
.status-badge::before { content: ''; width: 6px; height: 6px; border-radius: 50%; }
.status-badge.pending { background: var(--warning-bg); color: var(--warning); }
.status-badge.pending::before { background: var(--warning); }
.status-badge.done { background: var(--success-bg); color: var(--success); }
.status-badge.done::before { background: var(--success); }

.table-actions {
  display: flex; align-items: center; gap: 4px;
  justify-content: flex-end; white-space: nowrap;
}
.action-link {
  font-size: 13px; font-weight: 500; color: var(--accent);
  cursor: pointer; padding: 4px 10px; border-radius: 6px;
  background: none; border: none;
}
.action-link:hover { background: var(--accent-bg); }
.action-link.danger { color: var(--danger); }
.action-link.danger:hover { background: var(--danger-bg); }

.empty-state {
  padding: 80px 20px; text-align: center; color: var(--text-3);
}
.empty-state .icon { margin-bottom: 16px; opacity: 0.4; }
.empty-state p { font-size: 14px; }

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
  width: 520px; max-height: 90vh; overflow-y: auto;
}
.dialog-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 20px 24px; border-bottom: 1px solid var(--border-light);
}
.dialog-header h3 { font-size: 18px; font-weight: 600; }
.dialog-body { padding: 24px; }
.dialog-footer { display: flex; justify-content: flex-end; gap: 12px; margin-top: 24px; }
.form-row { margin-bottom: 18px; }
.form-row label {
  display: block; font-size: 14px; font-weight: 500;
  color: var(--text-2); margin-bottom: 8px;
}
.required { color: var(--danger); }
.form-input {
  width: 100%; min-height: 42px; padding: 10px 14px;
  border: 1px solid var(--border); border-radius: var(--radius-md);
  background: var(--white); color: var(--text);
  font-size: 14px; font-family: var(--font-cn); outline: none;
  resize: vertical;
}
.form-input:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-bg); }
.form-error {
  margin-top: 12px; padding: 10px 14px;
  background: var(--danger-bg); color: var(--danger);
  font-size: 14px; border-radius: var(--radius-sm);
}

.detail-row {
  display: flex; gap: 12px; margin-bottom: 12px;
  font-size: 14px;
}
.detail-label {
  width: 90px; flex-shrink: 0;
  color: var(--text-3); font-size: 13px;
}
</style>

<template>
  <div class="device-bindings-page">
    <!-- Page Header -->
    <div class="page-header">
      <h1 class="page-title">设备绑定</h1>
      <button class="btn-primary" @click="openBindModal()">
        <Plus :size="16" />
        手动绑定
      </button>
    </div>

    <!-- Filter Bar -->
    <div class="filter-bar">
      <button
        class="filter-tab"
        :class="{ active: currentFilter === 'active' }"
        @click="setFilter('active')"
      >当前绑定</button>
      <button
        class="filter-tab"
        :class="{ active: currentFilter === 'all' }"
        @click="setFilter('all')"
      >全部记录</button>
    </div>

    <!-- Data Table -->
    <div class="data-table">
      <div class="table-header">
        <span>序号</span>
        <span>绑定人员</span>
        <span>绑定设备</span>
        <span>设备类型</span>
        <span>绑定时间</span>
        <span>绑定状态</span>
        <span style="text-align:right">操作</span>
      </div>

      <!-- Table rows -->
      <template v-if="filteredBindings.length > 0">
        <div v-for="(b, i) in filteredBindings" :key="b.id" class="table-row">
          <div class="table-cell num-col">{{ i + 1 }}</div>
          <div class="table-cell name-col">{{ getPersonnelName(b.personnel_id) }}</div>
          <div class="table-cell">{{ getDeviceName(b.device_id) }}</div>
          <div class="table-cell type-col">{{ getDeviceType(b.device_id) }}</div>
          <div class="table-cell time-col">{{ formatDateTime(b.bound_at || b.created_at) }}</div>
          <div class="table-cell">
            <span class="status-badge" :class="b.unbound_at ? 'unbound' : 'bound'">
              {{ b.unbound_at ? '已解绑' : '已绑定' }}
            </span>
          </div>
          <div class="table-cell table-actions">
            <button class="action-link" @click="openEditModal(b.id)">编辑</button>
            <button
              v-if="!b.unbound_at"
              class="action-link danger"
              @click="confirmUnbind(b)"
            >解绑</button>
          </div>
        </div>
      </template>

      <!-- Empty state -->
      <div v-else class="empty-state">
        <Unlink :size="48" class="empty-icon" />
        <p>{{ currentFilter === 'active' ? '暂无有效绑定记录' : '暂无绑定记录' }}</p>
      </div>
    </div>

    <!-- Pagination -->
    <div class="pagination" v-if="filteredBindings.length > 0">
      <span class="pagination-info">
        共计 <span class="font-num">{{ filteredBindings.length }}</span> 条
        <template v-if="currentFilter === 'all'">
          ，其中 <span class="font-num">{{ activeCount }}</span> 条有效
        </template>
      </span>
    </div>

    <!-- Modal: 手动绑定 / 编辑绑定 -->
    <div class="dialog-mask" v-if="modalVisible" @click.self="modalVisible = false">
      <div class="dialog">
        <div class="dialog-header">
          <h3>{{ editBindingId ? '编辑绑定' : '手动绑定' }}</h3>
          <button class="btn-icon" @click="modalVisible = false"><X :size="18" /></button>
        </div>
        <form @submit.prevent="submitBinding" class="dialog-body">
          <div class="form-group">
            <label class="form-label">绑定设备</label>
            <NfSelect v-model="bindForm.device_id" :options="deviceSelectOptions" placeholder="— 请选择设备 —" />
          </div>
          <div class="form-group">
            <label class="form-label">绑定人员</label>
            <NfSelect v-model="bindForm.personnel_id" :options="personnelSelectOptions" placeholder="— 请选择人员 —" />
          </div>
          <div class="dialog-footer">
            <button type="button" class="btn-secondary" @click="modalVisible = false">取消</button>
            <button type="submit" class="btn-primary">提交</button>
          </div>
          <div class="form-error" v-if="formError">{{ formError }}</div>
        </form>
      </div>
    </div>

    <!-- Unbind Confirm -->
    <NfConfirm
      v-model:visible="unbindConfirmVisible"
      title="确认解绑"
      :message="unbindConfirmMessage"
      confirm-text="确认解绑"
      @confirm="doUnbind"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { api } from '../api'
import { Plus, X, Link, Unlink } from 'lucide-vue-next'
import NfSelect from '../components/NfSelect.vue'
import NfConfirm from '../components/NfConfirm.vue'
import { useProjectStore } from '../stores/project'

const projectStore = useProjectStore()

// Data state
const allBindings = ref([])
const cachedDevices = ref([])
const cachedPersonnel = ref([])
const currentFilter = ref('active')

// Modal state
const modalVisible = ref(false)
const editBindingId = ref(null)
const formError = ref('')
const bindForm = ref({
  device_id: '',
  personnel_id: '',
})

// Unbind confirm state
const unbindConfirmVisible = ref(false)
const unbindingBinding = ref(null)

// Lookup maps
const deviceMap = computed(() => {
  const map = {}
  cachedDevices.value.forEach(d => { map[d.id] = d })
  return map
})

const personnelMap = computed(() => {
  const map = {}
  cachedPersonnel.value.forEach(p => { map[p.id] = p })
  return map
})

// Filtered bindings based on current filter
const filteredBindings = computed(() => {
  if (currentFilter.value === 'active') {
    return allBindings.value.filter(b => !b.unbound_at)
  }
  return allBindings.value
})

// Active count for pagination info
const activeCount = computed(() => {
  return filteredBindings.value.filter(b => !b.unbound_at).length
})

// Unbind confirm message
const unbindConfirmMessage = computed(() => {
  if (!unbindingBinding.value) return ''
  const pName = getPersonnelName(unbindingBinding.value.personnel_id)
  const dName = getDeviceName(unbindingBinding.value.device_id)
  return `确定要解除「${pName}」与设备「${dName}」的绑定吗？`
})

// Device select options: for new binding, only show unbound devices; for edit, include current device
const deviceSelectOptions = computed(() => {
  const boundDeviceIds = new Set(
    allBindings.value
      .filter(b => !b.unbound_at && b.id !== editBindingId.value)
      .map(b => b.device_id)
  )
  const available = cachedDevices.value.filter(d => !boundDeviceIds.has(d.id))

  // If editing, ensure the current binding's device is in the list
  if (editBindingId.value) {
    const binding = allBindings.value.find(b => b.id === editBindingId.value)
    if (binding) {
      const currentDevice = cachedDevices.value.find(d => d.id === binding.device_id)
      if (currentDevice && !available.find(d => d.id === currentDevice.id)) {
        available.unshift(currentDevice)
      }
    }
  }

  return [
    { value: '', label: '— 请选择设备 —' },
    ...available.map(d => ({
      value: d.id,
      label: d.name + (d.type ? ' \u00B7 ' + d.type : ''),
    })),
  ]
})

// Personnel select options
const personnelSelectOptions = computed(() => {
  return [
    { value: '', label: '— 请选择人员 —' },
    ...cachedPersonnel.value.map(p => ({
      value: p.id,
      label: p.name + (p.department ? ' \u00B7 ' + p.department : ''),
    })),
  ]
})

// Helpers
function getPersonnelName(id) {
  const p = personnelMap.value[id]
  return p ? p.name : (id || '—')
}

function getDeviceName(id) {
  const d = deviceMap.value[id]
  return d ? d.name : (id || '—')
}

function getDeviceType(id) {
  const d = deviceMap.value[id]
  return d ? (d.type || '—') : '—'
}

function formatDateTime(iso) {
  if (!iso) return '—'
  const d = new Date(iso)
  if (isNaN(d)) return iso
  const pad = n => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

// Filter
function setFilter(filter) {
  currentFilter.value = filter
}

// Load all data
async function loadData() {
  const pid = projectStore.currentProjectId
  const qs = pid ? '?project_id=' + pid : ''
  try {
    const [bindings, devices, personnel] = await Promise.all([
      api.get('/api/device-bindings' + qs),
      api.get('/api/devices' + qs),
      api.get('/api/personnel' + qs),
    ])
    allBindings.value = bindings
    cachedDevices.value = devices
    cachedPersonnel.value = personnel
  } catch (e) {
    allBindings.value = []
    cachedDevices.value = []
    cachedPersonnel.value = []
  }
}

// Open bind modal (new)
function openBindModal() {
  editBindingId.value = null
  formError.value = ''
  bindForm.value = { device_id: '', personnel_id: '' }
  modalVisible.value = true
}

// Open edit modal
function openEditModal(id) {
  const binding = allBindings.value.find(b => b.id === id)
  if (!binding) return
  editBindingId.value = binding.id
  formError.value = ''
  bindForm.value = {
    device_id: binding.device_id || '',
    personnel_id: binding.personnel_id || '',
  }
  modalVisible.value = true
}

// Submit binding (create or update)
async function submitBinding() {
  formError.value = ''

  if (!bindForm.value.device_id) {
    formError.value = '请选择绑定设备'
    return
  }
  if (!bindForm.value.personnel_id) {
    formError.value = '请选择绑定人员'
    return
  }

  const payload = {
    device_id: parseInt(bindForm.value.device_id),
    personnel_id: parseInt(bindForm.value.personnel_id),
  }

  try {
    if (editBindingId.value) {
      await api.put(`/api/device-bindings/${editBindingId.value}`, payload)
    } else {
      await api.post('/api/device-bindings', payload)
    }
    modalVisible.value = false
    await loadData()
  } catch (e) {
    formError.value = e.message || '操作失败，请重试'
  }
}

// Unbind
function confirmUnbind(binding) {
  unbindingBinding.value = binding
  unbindConfirmVisible.value = true
}

async function doUnbind() {
  if (!unbindingBinding.value) return
  try {
    await api.post(`/api/device-bindings/${unbindingBinding.value.id}/unbind`)
    await loadData()
  } catch (e) {
    formError.value = e.message || '解绑失败，请重试'
  }
  unbindingBinding.value = null
}

watch(() => projectStore.currentProjectId, () => { loadData() })

// Init
onMounted(loadData)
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
  color: var(--text);
  display: flex;
  align-items: center;
  gap: 12px;
}
.page-title::before {
  content: '';
  width: 4px;
  height: 28px;
  background: var(--accent);
  border-radius: 2px;
}

.btn-primary {
  height: 40px;
  padding: 0 24px;
  background: var(--black);
  color: var(--bg);
  border: none;
  border-radius: var(--radius-btn);
  font-size: 14px;
  font-weight: 550;
  font-family: var(--font-cn);
  cursor: pointer;
  transition: all var(--duration) var(--ease);
  display: inline-flex;
  align-items: center;
  gap: 8px;
}
.btn-primary:hover { opacity: 0.85; }

.btn-secondary {
  height: 40px;
  padding: 0 24px;
  background: var(--white);
  color: var(--text-2);
  border: 1px solid var(--border);
  border-radius: var(--radius-btn);
  font-size: 14px;
  font-weight: 450;
  font-family: var(--font-cn);
  cursor: pointer;
  transition: all var(--duration) var(--ease);
  display: inline-flex;
  align-items: center;
  gap: 8px;
}
.btn-secondary:hover { background: var(--surface-hover); color: var(--text); border-color: var(--text-3); }

.btn-icon {
  width: 32px;
  height: 32px;
  border: none;
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--text-3);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all var(--duration) var(--ease);
}
.btn-icon:hover { background: var(--surface); color: var(--text); }

/* Filter Bar */
.filter-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 20px;
}
.filter-tab {
  padding: 6px 16px;
  font-size: 13px;
  font-weight: 500;
  color: var(--text-3);
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 20px;
  cursor: pointer;
  transition: all var(--duration) var(--ease);
  font-family: var(--font-cn);
}
.filter-tab:hover { color: var(--text-2); border-color: var(--text-3); }
.filter-tab.active {
  color: var(--accent);
  background: var(--accent-bg);
  border-color: var(--accent);
  font-weight: 600;
}

/* Data Table */
.data-table { width: 100%; }
.table-header {
  display: grid;
  grid-template-columns: 50px 1fr 1fr 120px 160px 90px 160px;
  padding: 12px 16px;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-3);
  letter-spacing: 0.3px;
  border-bottom: 1px solid var(--border);
}
.table-row {
  display: grid;
  grid-template-columns: 50px 1fr 1fr 120px 160px 90px 160px;
  align-items: center;
  padding: 14px 16px;
  border-bottom: 1px solid var(--border-light);
  transition: background var(--duration) var(--ease);
}
.table-row:hover { background: var(--surface-hover); }
.table-cell {
  font-size: 14px;
  color: var(--text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.table-cell.num-col {
  font-family: var(--font-num);
  color: var(--text-3);
}
.table-cell.name-col { font-weight: 500; }
.table-cell.type-col { color: var(--text-2); }
.time-col {
  color: var(--text-2);
  font-family: var(--font-num);
  font-size: 13px;
}
.font-num { font-family: var(--font-num); }

/* Status badge */
.status-badge {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 3px 10px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 550;
}
.status-badge::before {
  content: '';
  width: 6px;
  height: 6px;
  border-radius: 50%;
}
.status-badge.bound { background: var(--success-bg); color: var(--success); }
.status-badge.bound::before { background: var(--success); }
.status-badge.unbound { background: var(--surface); color: var(--text-3); }
.status-badge.unbound::before { background: var(--text-3); }

/* Table actions */
.table-actions {
  display: flex;
  align-items: center;
  gap: 4px;
  justify-content: flex-end;
  white-space: nowrap;
}
.action-link {
  font-size: 13px;
  font-weight: 500;
  color: var(--accent);
  cursor: pointer;
  padding: 4px 10px;
  border-radius: 6px;
  transition: all var(--duration) var(--ease);
  background: none;
  border: none;
  font-family: var(--font-cn);
}
.action-link:hover { background: var(--accent-bg); }
.action-link.danger { color: var(--danger); }
.action-link.danger:hover { background: var(--danger-bg); }

/* Empty state */
.empty-state {
  padding: 80px 20px;
  text-align: center;
  color: var(--text-3);
}
.empty-icon {
  margin-bottom: 16px;
  opacity: 0.4;
}
.empty-state p { font-size: 14px; }

/* Pagination */
.pagination {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20px 16px 0;
}
.pagination-info {
  font-size: 13px;
  color: var(--text-3);
}

/* Dialog */
.dialog-mask {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.35);
  backdrop-filter: blur(4px);
  -webkit-backdrop-filter: blur(4px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 500;
}
.dialog {
  background: var(--white);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-dropdown);
  width: 520px;
  max-height: 90vh;
  overflow-y: auto;
}
.dialog-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px 28px 16px;
}
.dialog-header h3 {
  font-size: 20px;
  font-weight: 600;
  color: var(--text);
}
.dialog-body { padding: 0 28px 24px; }
.dialog-footer {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  margin-top: 16px;
  padding-top: 16px;
}

.form-group { margin-bottom: 16px; }
.form-label {
  display: block;
  font-size: 13px;
  font-weight: 550;
  color: var(--text-2);
  margin-bottom: 6px;
}

.form-error {
  margin-top: 12px;
  padding: 10px 14px;
  background: var(--danger-bg);
  color: var(--danger);
  font-size: 14px;
  border-radius: var(--radius-sm);
}
</style>

<template>
  <div class="personnel-page">
    <!-- Page Header -->
    <div class="page-header">
      <h1 class="page-title">人员列表</h1>
      <button class="btn-primary" @click="openPersonModal()">
        <Plus :size="16" />
        添加人员
      </button>
    </div>

    <!-- Search Bar -->
    <div class="search-bar">
      <div class="search-input-wrap">
        <Search :size="16" class="search-icon" />
        <input
          v-model="searchQuery"
          type="text"
          class="search-input"
          placeholder="搜索姓名"
          @input="loadPersonnel"
        />
      </div>
    </div>

    <!-- Data Table -->
    <div class="data-table">
      <div class="table-header">
        <span>序号</span>
        <span>工号</span>
        <span>姓名</span>
        <span>手机号</span>
        <span>部门</span>
        <span>性别</span>
        <span>年龄</span>
        <span>对讲机</span>
        <span>位置描述</span>
        <span style="text-align:right">操作</span>
      </div>

      <!-- Table rows -->
      <template v-if="allPersonnel.length > 0">
        <div v-for="(p, i) in allPersonnel" :key="p.id" class="table-row">
          <div class="table-cell num-col">{{ i + 1 }}</div>
          <div class="table-cell font-num">{{ p.employee_id || '—' }}</div>
          <div class="table-cell name-col">{{ p.name }}</div>
          <div class="table-cell font-num">{{ p.phone || '—' }}</div>
          <div class="table-cell">{{ p.department || '—' }}</div>
          <div class="table-cell">{{ p.gender || '—' }}</div>
          <div class="table-cell num-col">{{ p.age || '—' }}</div>
          <div class="table-cell">{{ p.bound_device_name || '—' }}</div>
          <div class="table-cell location-col">{{ p.location_desc || '—' }}</div>
          <div class="table-cell table-actions">
            <button class="action-link" @click="openEditModal(p.id)">编辑</button>
            <button class="action-link danger" @click="confirmDeletePerson(p)">移除</button>
          </div>
        </div>
      </template>

      <!-- Empty state -->
      <div v-else class="empty-state">
        <Users :size="48" class="empty-icon" />
        <p>暂无人员数据</p>
      </div>
    </div>

    <!-- Pagination -->
    <div class="pagination" v-if="allPersonnel.length > 0">
      <span class="pagination-info">共计 <span class="font-num">{{ allPersonnel.length }}</span> 条</span>
    </div>

    <!-- Modal: 添加/编辑人员 -->
    <div class="dialog-mask" v-if="modalVisible" @click.self="modalVisible = false">
      <div class="dialog">
        <div class="dialog-header">
          <h3>{{ editPersonId ? '编辑人员' : '添加人员' }}</h3>
          <button class="btn-icon" @click="modalVisible = false"><X :size="18" /></button>
        </div>
        <form @submit.prevent="submitPerson" class="dialog-body">
          <div class="form-grid">
            <div class="form-group">
              <label class="form-label">姓名</label>
              <input v-model="form.name" class="form-input" type="text" placeholder="请输入姓名" />
            </div>
            <div class="form-group">
              <label class="form-label">手机号</label>
              <input v-model="form.phone" class="form-input" type="text" placeholder="请输入手机号" />
            </div>
            <div class="form-group">
              <label class="form-label">性别</label>
              <NfSelect v-model="form.gender" :options="genderOptions" placeholder="请选择" />
            </div>
            <div class="form-group">
              <label class="form-label">年龄</label>
              <input v-model="form.age" class="form-input" type="number" placeholder="请输入年龄" />
            </div>
            <div class="form-group">
              <label class="form-label">部门</label>
              <input v-model="form.department" class="form-input" type="text" placeholder="请输入部门" />
            </div>
            <div class="form-group">
              <label class="form-label">工号</label>
              <input v-model="form.employee_id" class="form-input" type="text" placeholder="请输入工号" />
            </div>
            <div class="form-group">
              <label class="form-label">昵称</label>
              <input v-model="form.nickname" class="form-input" type="text" placeholder="请输入昵称" />
            </div>
            <div class="form-group">
              <label class="form-label">邮箱</label>
              <input v-model="form.email" class="form-input" type="email" placeholder="example@domain.com" />
            </div>
            <div class="form-group">
              <label class="form-label">生日</label>
              <input v-model="form.birthday" class="form-input" type="date" />
            </div>
            <div class="form-group">
              <label class="form-label">角色</label>
              <NfSelect v-model="form.role" :options="roleOptions" placeholder="请选择" />
            </div>
            <div class="form-group">
              <label class="form-label">状态</label>
              <NfSelect v-model="form.status" :options="statusOptions" placeholder="请选择" />
            </div>
            <div class="form-group full-width">
              <label class="form-label">头像 URL</label>
              <input v-model="form.avatar" class="form-input" type="text" placeholder="https://..." />
            </div>
            <div class="form-group full-width">
              <label class="form-label">绑定对讲机</label>
              <NfSelect v-model="form.bound_device_id" :options="availableDeviceOptions" placeholder="— 未绑定 —" />
            </div>
            <div class="form-group full-width">
              <label class="form-label">备注</label>
              <textarea v-model="form.remark" class="form-input form-textarea" rows="3" placeholder="请输入备注"></textarea>
            </div>
          </div>
          <div class="dialog-footer">
            <button type="button" class="btn-secondary" @click="modalVisible = false">取消</button>
            <button type="submit" class="btn-primary">提交</button>
          </div>
          <div class="form-error" v-if="formError">{{ formError }}</div>
        </form>
      </div>
    </div>

    <!-- Delete Confirm -->
    <NfConfirm
      v-model:visible="deleteConfirmVisible"
      title="确认移除"
      :message="`确定要移除人员「${deletingPerson?.name}」吗？`"
      confirm-text="确定移除"
      @confirm="doDelete"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { api } from '../api'
import { Plus, Search, Users, X, Pencil, Trash2 } from 'lucide-vue-next'
import NfSelect from '../components/NfSelect.vue'
import NfConfirm from '../components/NfConfirm.vue'
import { useProjectStore } from '../stores/project'

const projectStore = useProjectStore()

// Data state
const allPersonnel = ref([])
const searchQuery = ref('')
const cachedDevices = ref([])

// Modal state
const modalVisible = ref(false)
const editPersonId = ref(null)
const formError = ref('')
const form = ref({
  name: '',
  phone: '',
  gender: '',
  age: '',
  department: '',
  employee_id: '',
  nickname: '',
  email: '',
  birthday: '',
  role: 'engineer',
  status: 'active',
  avatar: '',
  remark: '',
  bound_device_id: '',
})

// Delete confirm state
const deleteConfirmVisible = ref(false)
const deletingPerson = ref(null)

// Options
const genderOptions = [
  { value: '', label: '请选择' },
  { value: '男', label: '男' },
  { value: '女', label: '女' },
]

const roleOptions = [
  { value: 'engineer', label: '工程人员' },
  { value: 'security', label: '保安' },
]

const statusOptions = [
  { value: 'active', label: '正常' },
  { value: 'disabled', label: '冻结' },
]

// Computed: available devices for binding (exclude already-bound devices, except current person's own)
const availableDeviceOptions = computed(() => {
  const boundIds = allPersonnel.value
    .filter(p => p.bound_device_id && (!editPersonId.value || p.id !== editPersonId.value))
    .map(p => p.bound_device_id)
  const available = cachedDevices.value.filter(d => !boundIds.includes(d.id))
  return [
    { value: '', label: '— 未绑定 —' },
    ...available.map(d => ({ value: d.id, label: d.name })),
  ]
})

// Load personnel list
async function loadPersonnel() {
  try {
    const params = new URLSearchParams()
    if (searchQuery.value) params.set('q', searchQuery.value)
    if (projectStore.currentProjectId) params.set('project_id', projectStore.currentProjectId)
    const qs = params.toString()
    allPersonnel.value = await api.get(`/api/personnel${qs ? '?' + qs : ''}`)
  } catch (e) {
    allPersonnel.value = []
  }
}

watch(() => projectStore.currentProjectId, () => { loadPersonnel() })

// Load devices (intercom/walkie-talkie type only)
async function loadDevices() {
  try {
    cachedDevices.value = await api.get('/api/devices?type=对讲机')
  } catch (e) {
    cachedDevices.value = []
  }
}

// Open modal for creating
function openPersonModal(person = null) {
  editPersonId.value = person ? person.id : null
  formError.value = ''
  if (person) {
    form.value = {
      name: person.name || '',
      phone: person.phone || '',
      gender: person.gender || '',
      age: person.age || '',
      department: person.department || '',
      employee_id: person.employee_id || '',
      nickname: person.nickname || '',
      email: person.email || '',
      birthday: person.birthday || '',
      role: person.role || 'engineer',
      status: person.status || 'active',
      avatar: person.avatar || '',
      remark: person.remark || '',
      bound_device_id: person.bound_device_id || '',
    }
  } else {
    form.value = {
      name: '',
      phone: '',
      gender: '',
      age: '',
      department: '',
      employee_id: '',
      nickname: '',
      email: '',
      birthday: '',
      role: 'engineer',
      status: 'active',
      avatar: '',
      remark: '',
      bound_device_id: '',
    }
  }
  modalVisible.value = true
}

// Open modal for editing
function openEditModal(id) {
  const person = allPersonnel.value.find(p => p.id === id)
  if (person) openPersonModal(person)
}

// Submit (create or update)
async function submitPerson() {
  formError.value = ''
  const name = form.value.name.trim()
  if (!name) {
    formError.value = '请输入姓名'
    return
  }

  const payload = {
    name,
    phone: form.value.phone.trim() || null,
    gender: form.value.gender || null,
    age: form.value.age ? parseInt(form.value.age) : null,
    department: form.value.department.trim() || null,
    employee_id: form.value.employee_id.trim() || null,
    nickname: form.value.nickname.trim() || null,
    email: form.value.email.trim() || null,
    birthday: form.value.birthday || null,
    role: form.value.role || 'engineer',
    status: form.value.status || 'active',
    avatar: form.value.avatar.trim() || null,
    remark: form.value.remark.trim() || null,
    bound_device_id: form.value.bound_device_id ? parseInt(form.value.bound_device_id) : null,
  }

  try {
    if (editPersonId.value) {
      await api.put(`/api/personnel/${editPersonId.value}`, payload)
    } else {
      if (projectStore.currentProjectId) payload.project_id = projectStore.currentProjectId
      await api.post('/api/personnel', payload)
    }
    modalVisible.value = false
    await loadPersonnel()
  } catch (e) {
    formError.value = e.message || '操作失败'
  }
}

// Delete
function confirmDeletePerson(person) {
  deletingPerson.value = person
  deleteConfirmVisible.value = true
}

async function doDelete() {
  if (!deletingPerson.value) return
  try {
    await api.delete(`/api/personnel/${deletingPerson.value.id}`)
    await loadPersonnel()
  } catch (e) {
    formError.value = e.message || '移除失败'
  }
  deletingPerson.value = null
}

// Init
onMounted(() => {
  loadPersonnel()
  loadDevices()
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

/* Search Bar */
.search-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}
.search-input-wrap {
  position: relative;
  flex: 1;
  max-width: 360px;
}
.search-icon {
  position: absolute;
  left: 12px;
  top: 50%;
  transform: translateY(-50%);
  color: var(--text-3);
}
.search-input {
  width: 100%;
  padding: 8px 12px 8px 36px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--bg);
  color: var(--text);
  font-size: 14px;
  font-family: var(--font-cn);
  outline: none;
  transition: border-color 0.2s;
}
.search-input:focus { border-color: var(--accent); }

/* Data Table */
.data-table { width: 100%; }
.table-header {
  display: grid;
  grid-template-columns: 50px 80px 1fr 120px 80px 60px 60px 100px 140px 140px;
  padding: 12px 16px;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-3);
  letter-spacing: 0.3px;
  border-bottom: 1px solid var(--border);
}
.table-row {
  display: grid;
  grid-template-columns: 50px 80px 1fr 120px 80px 60px 60px 100px 140px 140px;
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
.font-num { font-family: var(--font-num); }
.location-col { color: var(--text-2); }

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

/* Form grid */
.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}
.form-grid .form-group.full-width { grid-column: 1 / -1; }

.form-group { margin-bottom: 0; }
.form-label {
  display: block;
  font-size: 13px;
  font-weight: 550;
  color: var(--text-2);
  margin-bottom: 6px;
}
.form-input {
  width: 100%;
  height: 42px;
  padding: 0 14px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  font-size: 14px;
  font-family: var(--font-cn);
  color: var(--text);
  background: var(--bg);
  outline: none;
  transition: border-color var(--duration) var(--ease);
}
.form-input:focus { border-color: var(--text-3); }
.form-input::placeholder { color: var(--text-3); }
.form-textarea {
  height: auto;
  padding: 10px 14px;
  resize: vertical;
  line-height: 1.5;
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

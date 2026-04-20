<template>
  <div class="units-page">
    <div class="page-header">
      <div>
        <h1 class="page-title">单位管理</h1>
        <p class="page-desc">管理服务、消防、运营三类单位</p>
      </div>
      <button class="btn-primary" @click="openDialog()">
        <Plus :size="18" />
        新增单位
      </button>
    </div>

    <!-- Filters -->
    <div class="filters">
      <input v-model="search" class="filter-input" placeholder="搜索单位名称..." @input="fetchUnits" />
      <NfSelect v-model="filterType" :options="typeFilterOptions" placeholder="全部类型" compact @update:modelValue="fetchUnits" />
    </div>

    <!-- Table -->
    <div class="table-wrapper">
      <table class="data-table">
        <thead>
          <tr>
            <th>名称</th>
            <th>类型</th>
            <th>负责人</th>
            <th>联系电话</th>
            <th>所在地</th>
            <th>状态</th>
            <th>创建时间</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="unit in units" :key="unit.id">
            <td class="td-account">{{ unit.name }}</td>
            <td><span class="role-badge" :class="typeClass(unit.type)">{{ typeLabels[unit.type] || '-' }}</span></td>
            <td>{{ unit.leader || '-' }}</td>
            <td><span class="font-num">{{ unit.contact || '-' }}</span></td>
            <td>{{ formatLocation(unit) }}</td>
            <td><span class="status-badge" :class="unit.status === 1 ? 'active' : 'frozen'">{{ unit.status === 1 ? '启用' : '停用' }}</span></td>
            <td>{{ formatDate(unit.created_at) }}</td>
            <td class="td-actions">
              <button class="btn-icon" @click="openDialog(unit)" title="编辑"><Pencil :size="16" /></button>
              <button class="btn-icon danger" @click="confirmDelete(unit)" title="删除"><Trash2 :size="16" /></button>
            </td>
          </tr>
          <tr v-if="units.length === 0">
            <td colspan="8" class="empty-row">暂无数据</td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Dialog -->
    <div class="dialog-mask" v-if="dialogVisible" @click.self="dialogVisible = false">
      <div class="dialog">
        <div class="dialog-header">
          <h3>{{ editingUnit ? '编辑单位' : '新增单位' }}</h3>
          <button class="btn-icon" @click="dialogVisible = false"><X :size="18" /></button>
        </div>
        <form @submit.prevent="handleSave" class="dialog-body">

          <!-- Section: 基本信息 -->
          <div class="form-section">
            <div class="form-section-title">基本信息</div>
            <div class="form-grid-2">
              <div class="form-row">
                <label>名称 <span class="required">*</span></label>
                <input v-model="form.name" class="form-input" placeholder="请输入单位名称" />
              </div>
              <div class="form-row">
                <label>类型 <span class="required">*</span></label>
                <NfSelect v-model="form.type" :options="typeOptions" placeholder="请选择类型" @update:modelValue="onTypeChange" />
              </div>
              <div class="form-row">
                <label>状态</label>
                <NfSelect v-model="form.status" :options="statusOptions" />
              </div>
              <div class="form-row">
                <label>负责人</label>
                <input v-model="form.leader" class="form-input" placeholder="请输入负责人" />
              </div>
              <div class="form-row">
                <label>联系电话</label>
                <input v-model="form.contact" class="form-input" placeholder="请输入联系电话" />
              </div>
            </div>
          </div>

          <!-- Section: 上级单位 -->
          <div class="form-section">
            <div class="form-section-title">上级单位</div>
            <div class="form-row">
              <label>上级单位</label>
              <NfSelect v-model="form.parent_id" :options="parentOptions" placeholder="无上级单位" />
            </div>
          </div>

          <!-- Section: 地址信息 -->
          <div class="form-section">
            <div class="form-section-title">地址信息</div>
            <div class="form-grid-3">
              <div class="form-row">
                <label>省份</label>
                <input v-model="form.province" class="form-input" placeholder="省" />
              </div>
              <div class="form-row">
                <label>城市</label>
                <input v-model="form.city" class="form-input" placeholder="市" />
              </div>
              <div class="form-row">
                <label>区县</label>
                <input v-model="form.county" class="form-input" placeholder="区" />
              </div>
            </div>
            <div class="form-row">
              <label>详细地址</label>
              <input v-model="form.address" class="form-input" placeholder="请输入详细地址" />
            </div>
          </div>

          <div class="dialog-footer">
            <button type="button" class="btn-secondary" @click="dialogVisible = false">取消</button>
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
      :message="`确定删除单位「${deletingUnit?.name}」？`"
      confirm-text="删除"
      @confirm="doDelete"
    />

    <NfToast v-model:visible="toastVisible" :message="toastMsg" :type="toastType" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'
import { Plus, Pencil, Trash2, X } from 'lucide-vue-next'
import NfSelect from '../components/NfSelect.vue'
import NfConfirm from '../components/NfConfirm.vue'
import NfToast from '../components/NfToast.vue'

const toastVisible = ref(false)
const toastMsg = ref('')
const toastType = ref('error')
function showToast(msg, type = 'error') { toastMsg.value = msg; toastType.value = type; toastVisible.value = true }

const typeLabels = { 1: '服务单位', 2: '消防单位', 3: '运营单位' }
const typeClassMap = { 1: 'service', 2: 'fire', 3: 'operator' }
function typeClass(t) { return typeClassMap[t] || '' }

const typeOptions = [
  { value: 1, label: '服务单位' },
  { value: 2, label: '消防单位' },
  { value: 3, label: '运营单位' },
]
const typeFilterOptions = [
  { value: '', label: '全部类型' },
  ...typeOptions,
]
const statusOptions = [
  { value: 1, label: '启用' },
  { value: 0, label: '停用' },
]

const units = ref([])
const search = ref('')
const filterType = ref('')
const dialogVisible = ref(false)
const editingUnit = ref(null)
const saving = ref(false)
const formError = ref('')

const emptyForm = () => ({
  name: '', type: 1, status: 1, leader: '', contact: '',
  parent_id: null,
  province: '', city: '', county: '', address: '',
})
const form = ref(emptyForm())

// Parent options: same type, excluding self
const parentOptions = computed(() => {
  const opts = [{ value: null, label: '无上级单位' }]
  const currentType = form.value.type
  const editId = editingUnit.value?.id
  for (const u of units.value) {
    if (u.type !== currentType) continue
    if (editId && u.id === editId) continue
    opts.push({ value: u.id, label: u.name })
  }
  return opts
})

function onTypeChange() {
  form.value.parent_id = null
}

async function fetchUnits() {
  const params = new URLSearchParams()
  if (search.value) params.set('q', search.value)
  if (filterType.value !== '' && filterType.value !== null && filterType.value !== undefined) {
    params.set('type', filterType.value)
  }
  const qs = params.toString()
  try {
    units.value = await api.get(`/api/work_units${qs ? '?' + qs : ''}`)
  } catch (e) {
    showToast(e.message)
    units.value = []
  }
}

function openDialog(unit = null) {
  editingUnit.value = unit
  formError.value = ''
  if (unit) {
    form.value = {
      name: unit.name || '',
      type: unit.type,
      status: unit.status,
      leader: unit.leader || '',
      contact: unit.contact || '',
      parent_id: unit.parent_id || null,
      province: unit.province || '',
      city: unit.city || '',
      county: unit.county || '',
      address: unit.address || '',
    }
  } else {
    form.value = emptyForm()
  }
  dialogVisible.value = true
}

async function handleSave() {
  formError.value = ''
  if (!form.value.name || !form.value.name.trim()) {
    formError.value = '请输入单位名称'
    return
  }
  if (form.value.type === '' || form.value.type === null || form.value.type === undefined) {
    formError.value = '请选择单位类型'
    return
  }
  saving.value = true
  try {
    const data = { ...form.value }
    if (data.parent_id === '' || data.parent_id === undefined) data.parent_id = null
    if (editingUnit.value) {
      await api.put(`/api/work_units/${editingUnit.value.id}`, data)
    } else {
      await api.post('/api/work_units', data)
    }
    dialogVisible.value = false
    fetchUnits()
  } catch (e) {
    formError.value = e.message
  } finally {
    saving.value = false
  }
}

const deleteConfirmVisible = ref(false)
const deletingUnit = ref(null)

function confirmDelete(unit) {
  deletingUnit.value = unit
  deleteConfirmVisible.value = true
}

async function doDelete() {
  if (!deletingUnit.value) return
  try {
    await api.delete(`/api/work_units/${deletingUnit.value.id}`)
    fetchUnits()
  } catch (e) {
    showToast(e.message)
  }
  deletingUnit.value = null
}

function formatLocation(u) {
  const parts = [u.province, u.city, u.county].filter(Boolean)
  return parts.length ? parts.join('') : '—'
}

function formatDate(iso) {
  if (!iso) return '—'
  try {
    const d = new Date(iso)
    const y = d.getFullYear()
    const m = String(d.getMonth() + 1).padStart(2, '0')
    const day = String(d.getDate()).padStart(2, '0')
    return `${y}-${m}-${day}`
  } catch {
    return iso
  }
}

onMounted(() => {
  fetchUnits()
})
</script>

<style scoped>
.page-header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 24px; }
.page-title { font-size: 28px; font-weight: 700; margin-bottom: 4px; }
.page-desc { font-size: 15px; color: var(--text-3); }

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
.btn-icon.danger:hover { background: var(--danger-bg); color: var(--danger); }

.filters { display: flex; gap: 12px; margin-bottom: 16px; }
.filter-input {
  height: 40px; padding: 0 14px;
  border: 1px solid var(--border); border-radius: var(--radius-md);
  background: var(--white); color: var(--text);
  font-size: 14px; font-family: var(--font-cn);
  outline: none; transition: border-color var(--duration) var(--ease);
  flex: 1; min-width: 200px;
}
.filter-input:focus { border-color: var(--accent); }

.table-wrapper {
  background: var(--white);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-lg);
  overflow: hidden;
  overflow-x: auto;
}
.data-table { width: 100%; border-collapse: collapse; min-width: 1000px; }
.data-table th {
  text-align: left; padding: 12px 16px;
  font-size: 13px; font-weight: 500;
  color: var(--text-3); border-bottom: 1px solid var(--border-light);
  background: var(--surface); white-space: nowrap;
}
.data-table td {
  padding: 14px 16px; font-size: 14px;
  border-bottom: 1px solid var(--border-light);
}
.data-table tr:last-child td { border-bottom: none; }
.data-table tr:hover td { background: var(--surface); }
.td-account { font-weight: 500; }
.td-actions { display: flex; gap: 4px; }
.font-num { font-family: var(--font-num); }
.empty-row { text-align: center; color: var(--text-3); padding: 40px !important; }

.role-badge {
  display: inline-block; padding: 3px 10px;
  border-radius: 20px; font-size: 12px; font-weight: 500;
}
.role-badge.service { background: rgba(90,122,191,0.08); color: #5a7abf; }
.role-badge.fire { background: var(--danger-bg); color: var(--danger); }
.role-badge.operator { background: var(--success-bg); color: var(--success); }

.status-badge {
  display: inline-block; padding: 3px 10px;
  border-radius: 20px; font-size: 12px; font-weight: 500;
}
.status-badge.active { background: var(--success-bg); color: var(--success); }
.status-badge.frozen { background: var(--danger-bg); color: var(--danger); }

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
  width: 720px; max-width: 92vw; max-height: 90vh; overflow-y: auto;
}
.dialog-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 20px 24px; border-bottom: 1px solid var(--border-light);
}
.dialog-header h3 { font-size: 18px; font-weight: 600; }
.dialog-body { padding: 24px; }
.dialog-footer { display: flex; justify-content: flex-end; gap: 12px; margin-top: 24px; }

.form-section {
  padding: 16px 0 4px;
  border-bottom: 1px solid var(--border-light);
  margin-bottom: 16px;
}
.form-section:last-of-type { border-bottom: none; }
.form-section-title {
  font-size: 13px; font-weight: 600;
  color: var(--text-2);
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: 14px;
}

.form-grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 0 16px; }
.form-grid-3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 0 12px; }

.form-row { margin-bottom: 16px; }
.form-row label { display: block; font-size: 13px; font-weight: 500; color: var(--text-2); margin-bottom: 6px; }
.required { color: var(--danger); }
.form-row .form-input {
  width: 100%; height: 40px; padding: 0 14px;
  border: 1px solid var(--border); border-radius: var(--radius-md);
  background: var(--white); color: var(--text);
  font-size: 14px; font-family: var(--font-cn); outline: none;
  transition: border-color var(--duration) var(--ease);
}
.form-row .form-input:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-bg); }

.form-error { margin-top: 12px; padding: 10px 14px; background: var(--danger-bg); color: var(--danger); font-size: 14px; border-radius: var(--radius-sm); }
</style>

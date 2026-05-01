<template>
  <div class="projects-page">
    <div class="page-header">
      <div>
        <h1 class="page-title">项目管理</h1>
        <p class="page-desc">管理项目信息、单位归属与授权配置</p>
      </div>
      <button class="btn-primary" @click="openDialog()">
        <Plus :size="18" />
        新增项目
      </button>
    </div>

    <!-- Filters -->
    <div class="filters">
      <input v-model="search" class="filter-input" placeholder="搜索项目名称..." @input="fetchProjects" />
      <NfSelect
        v-model="filterOperating"
        :options="operatingUnitFilterOptions"
        placeholder="全部运营单位"
        compact
        @update:modelValue="fetchProjects"
      />
      <NfSelect
        v-model="filterEngineering"
        :options="engineeringUnitFilterOptions"
        placeholder="全部服务单位"
        compact
        @update:modelValue="fetchProjects"
      />
    </div>

    <!-- Table -->
    <div class="table-wrapper">
      <table v-data-table="'project-management'" class="data-table">
        <thead>
          <tr>
            <th>项目编码</th>
            <th>项目名称</th>
            <th>类型</th>
            <th>服务单位</th>
            <th>运营单位</th>
            <th>所在地</th>
            <th>状态</th>
            <th>创建时间</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="project in projects" :key="project.id">
            <td><span class="td-account font-num">{{ project.code || '—' }}</span></td>
            <td class="td-name">{{ project.name }}</td>
            <td><span class="type-badge">{{ projectTypeLabel(project.type) }}</span></td>
            <td>{{ project.engineering_unit_name || '—' }}</td>
            <td>{{ project.operating_unit_name || '—' }}</td>
            <td>{{ formatLocation(project) }}</td>
            <td>
              <span class="status-badge" :class="project.status === 1 ? 'active' : 'frozen'">
                {{ project.status === 1 ? '启用' : '停用' }}
              </span>
            </td>
            <td>{{ formatDate(project.created_at) }}</td>
            <td class="td-actions">
              <button class="btn-icon" @click="openDialog(project)" title="编辑"><Pencil :size="16" /></button>
              <button class="btn-text" @click="openSyncCode(project)">同步码</button>
              <button class="btn-icon danger" @click="confirmDelete(project)" title="删除"><Trash2 :size="16" /></button>
            </td>
          </tr>
          <tr v-if="projects.length === 0">
            <td colspan="9" class="empty-row">暂无数据</td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Dialog -->
    <div class="dialog-mask" v-if="dialogVisible" @click.self="dialogVisible = false">
      <div class="dialog">
        <div class="dialog-header">
          <h3>{{ editingProject ? '编辑项目' : '新增项目' }}</h3>
          <button class="btn-icon" @click="dialogVisible = false"><X :size="18" /></button>
        </div>
        <form @submit.prevent="handleSave" class="dialog-body">

          <!-- Section: 基本信息 -->
          <div class="form-section">
            <div class="form-section-title">基本信息</div>
            <div class="form-grid-2">
              <div class="form-row">
                <label>项目名称 <span class="required">*</span></label>
                <input v-model="form.name" class="form-input" placeholder="请输入项目名称" />
              </div>
              <div class="form-row">
                <label>类型 <span class="required">*</span></label>
                <NfSelect v-model="form.type" :options="typeOptions" placeholder="请选择类型" />
              </div>
              <div class="form-row">
                <label>状态</label>
                <NfSelect v-model="form.status" :options="statusOptions" />
              </div>
              <div class="form-row" v-if="editingProject">
                <label>项目编码</label>
                <input :value="editingProject.code" readonly disabled class="form-input" />
              </div>
            </div>
          </div>

          <!-- Section: 组织归属 -->
          <div class="form-section">
            <div class="form-section-title">组织归属</div>
            <div class="form-grid-2">
              <div class="form-row">
                <label>运营单位</label>
                <NfSelect v-model="form.operating_unit_id" :options="operatingUnitDialogOptions" placeholder="未指定" />
              </div>
              <div class="form-row">
                <label>服务单位</label>
                <NfSelect v-model="form.engineering_unit_id" :options="engineeringUnitDialogOptions" placeholder="未指定" />
              </div>
            </div>
          </div>

          <!-- Section: 授权配置 -->
          <div class="form-section">
            <div class="form-section-title">授权配置</div>
            <div class="form-grid-3">
              <div class="form-row">
                <label>通道机数量</label>
                <input v-model.number="form.channel_machine_num" type="number" class="form-input" placeholder="0" />
              </div>
              <div class="form-row">
                <label>终端数量</label>
                <input v-model.number="form.terminal_num" type="number" class="form-input" placeholder="0" />
              </div>
              <div class="form-row">
                <label>对讲机数量</label>
                <input v-model.number="form.intercom_num" type="number" class="form-input" placeholder="0" />
              </div>
            </div>
          </div>

          <!-- Section: 项目人员 -->
          <div class="form-section">
            <div class="form-section-title">项目人员</div>
            <div class="form-row">
              <label>工程人员</label>
              <NfMultiSelect
                v-model="form.engineering_user_ids"
                :options="userOptions"
                placeholder="选择工程人员"
              />
            </div>
            <div class="form-row">
              <label>维保人员</label>
              <NfMultiSelect
                v-model="form.maintenance_user_ids"
                :options="userOptions"
                placeholder="选择维保人员"
              />
            </div>
            <div class="form-row">
              <label>联系人</label>
              <NfMultiSelect
                v-model="form.contact_user_ids"
                :options="userOptions"
                placeholder="选择联系人"
              />
            </div>
          </div>

          <!-- Section: 定位参数 -->
          <div class="form-section">
            <div class="form-section-title">定位参数</div>
            <div class="form-grid-3">
              <div class="form-row">
                <label>信标阈值下限</label>
                <input v-model.number="form.beacon_threshold_min" type="number" class="form-input" placeholder="0-100" />
              </div>
              <div class="form-row">
                <label>信标阈值上限</label>
                <input v-model.number="form.beacon_threshold_max" type="number" class="form-input" placeholder="0-100" />
              </div>
              <div class="form-row">
                <label>有效时长</label>
                <input v-model.number="form.effective_time" type="number" class="form-input" placeholder="分钟" />
              </div>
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
              <textarea v-model="form.address" rows="2" class="form-input form-textarea" placeholder="请输入详细地址"></textarea>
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
      :message="`确定删除项目「${deletingProject?.name}」？`"
      confirm-text="删除"
      @confirm="doDelete"
    />

    <SyncCodeDialog
      v-model:visible="syncCodeVisible"
      :project-id="syncCodeProject?.id || null"
      :project-name="syncCodeProject?.name || ''"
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
import NfMultiSelect from '../components/NfMultiSelect.vue'
import SyncCodeDialog from '../components/SyncCodeDialog.vue'

const toastVisible = ref(false)
const toastMsg = ref('')
const toastType = ref('error')
function showToast(msg, type = 'error') { toastMsg.value = msg; toastType.value = type; toastVisible.value = true }

const typeLabels = { 1: '消控室', 2: '写字楼', 3: '住宅小区', 99: '其他' }
function projectTypeLabel(t) { return typeLabels[t] || '—' }

const typeOptions = [
  { value: 1, label: '消控室' },
  { value: 2, label: '写字楼' },
  { value: 3, label: '住宅小区' },
  { value: 99, label: '其他' },
]
const statusOptions = [
  { value: 1, label: '启用' },
  { value: 0, label: '停用' },
]

const projects = ref([])
const operatingUnits = ref([])
const engineeringUnits = ref([])
const userOptions = ref([])

function roleLabel(role) {
  return { service: '服务单位', fire: '消防', operator: '运营' }[role] || role
}

async function fetchUsers() {
  try {
    const resp = await api.get('/api/users')
    const list = Array.isArray(resp) ? resp : (resp.items || [])
    userOptions.value = list
      .filter(u => u.role !== 'admin')
      .map(u => ({
        value: u.id,
        label: u.realname || u.account,
        desc: roleLabel(u.role),
      }))
  } catch (e) {}
}

const search = ref('')
const filterOperating = ref('')
const filterEngineering = ref('')

const dialogVisible = ref(false)
const editingProject = ref(null)
const saving = ref(false)
const formError = ref('')

const operatingUnitFilterOptions = computed(() => [
  { value: '', label: '全部运营单位' },
  ...operatingUnits.value.map(u => ({ value: u.id, label: u.name })),
])
const engineeringUnitFilterOptions = computed(() => [
  { value: '', label: '全部服务单位' },
  ...engineeringUnits.value.map(u => ({ value: u.id, label: u.name })),
])
const operatingUnitDialogOptions = computed(() => [
  { value: null, label: '未指定' },
  ...operatingUnits.value.map(u => ({ value: u.id, label: u.name })),
])
const engineeringUnitDialogOptions = computed(() => [
  { value: null, label: '未指定' },
  ...engineeringUnits.value.map(u => ({ value: u.id, label: u.name })),
])

const emptyForm = () => ({
  name: '', type: 1, status: 1,
  operating_unit_id: null, engineering_unit_id: null,
  channel_machine_num: null, terminal_num: null, intercom_num: null,
  beacon_threshold_min: null, beacon_threshold_max: null, effective_time: null,
  province: '', city: '', county: '', address: '',
  engineering_user_ids: [],
  maintenance_user_ids: [],
  contact_user_ids: [],
})
const form = ref(emptyForm())

async function fetchUnits() {
  try {
    const [ops, engs] = await Promise.all([
      api.get('/api/work_units?type=3'),
      api.get('/api/work_units?type=1'),
    ])
    operatingUnits.value = Array.isArray(ops) ? ops : []
    engineeringUnits.value = Array.isArray(engs) ? engs : []
  } catch (e) {
    showToast(e.message)
  }
}

async function fetchProjects() {
  const params = new URLSearchParams()
  if (search.value) params.set('q', search.value)
  if (filterOperating.value !== '' && filterOperating.value !== null && filterOperating.value !== undefined) {
    params.set('operating_unit_id', filterOperating.value)
  }
  if (filterEngineering.value !== '' && filterEngineering.value !== null && filterEngineering.value !== undefined) {
    params.set('engineering_unit_id', filterEngineering.value)
  }
  const qs = params.toString()
  try {
    projects.value = await api.get(`/api/projects${qs ? '?' + qs : ''}`)
  } catch (e) {
    showToast(e.message)
    projects.value = []
  }
}

function openDialog(project = null) {
  editingProject.value = project
  formError.value = ''
  if (project) {
    form.value = {
      name: project.name || '',
      type: project.type ?? 1,
      status: project.status ?? 1,
      operating_unit_id: project.operating_unit_id || null,
      engineering_unit_id: project.engineering_unit_id || null,
      channel_machine_num: project.channel_machine_num ?? null,
      terminal_num: project.terminal_num ?? null,
      intercom_num: project.intercom_num ?? null,
      beacon_threshold_min: project.beacon_threshold_min ?? null,
      beacon_threshold_max: project.beacon_threshold_max ?? null,
      effective_time: project.effective_time ?? null,
      province: project.province || '',
      city: project.city || '',
      county: project.county || '',
      address: project.address || '',
      engineering_user_ids: project.engineering_user_ids || [],
      maintenance_user_ids: project.maintenance_user_ids || [],
      contact_user_ids: project.contact_user_ids || [],
    }
  } else {
    form.value = emptyForm()
  }
  dialogVisible.value = true
}

function normalizeInt(v) {
  if (v === '' || v === null || v === undefined) return null
  return v
}
function normalizeId(v) {
  if (v === '' || v === undefined) return null
  return v
}

async function handleSave() {
  formError.value = ''
  if (!form.value.name || !form.value.name.trim()) {
    formError.value = '请输入项目名称'
    return
  }
  if (form.value.type === '' || form.value.type === null || form.value.type === undefined) {
    formError.value = '请选择项目类型'
    return
  }
  saving.value = true
  try {
    const data = {
      name: form.value.name.trim(),
      type: form.value.type,
      status: form.value.status,
      operating_unit_id: normalizeId(form.value.operating_unit_id),
      engineering_unit_id: normalizeId(form.value.engineering_unit_id),
      channel_machine_num: normalizeInt(form.value.channel_machine_num),
      terminal_num: normalizeInt(form.value.terminal_num),
      intercom_num: normalizeInt(form.value.intercom_num),
      beacon_threshold_min: normalizeInt(form.value.beacon_threshold_min),
      beacon_threshold_max: normalizeInt(form.value.beacon_threshold_max),
      effective_time: normalizeInt(form.value.effective_time),
      province: form.value.province || '',
      city: form.value.city || '',
      county: form.value.county || '',
      address: form.value.address || '',
      engineering_user_ids: form.value.engineering_user_ids || [],
      maintenance_user_ids: form.value.maintenance_user_ids || [],
      contact_user_ids: form.value.contact_user_ids || [],
    }
    if (editingProject.value) {
      await api.put(`/api/projects/${editingProject.value.id}`, data)
    } else {
      await api.post('/api/projects', data)
    }
    dialogVisible.value = false
    fetchProjects()
  } catch (e) {
    formError.value = e.message
  } finally {
    saving.value = false
  }
}

const deleteConfirmVisible = ref(false)
const deletingProject = ref(null)

const syncCodeVisible = ref(false)
const syncCodeProject = ref(null)

function openSyncCode(project) {
  syncCodeProject.value = project
  syncCodeVisible.value = true
}

function confirmDelete(project) {
  deletingProject.value = project
  deleteConfirmVisible.value = true
}

async function doDelete() {
  if (!deletingProject.value) return
  try {
    await api.delete(`/api/projects/${deletingProject.value.id}`)
    fetchProjects()
  } catch (e) {
    showToast(e.message)
  }
  deletingProject.value = null
}

function formatLocation(p) {
  const parts = [p.province, p.city, p.county].filter(Boolean)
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

onMounted(async () => {
  await Promise.all([fetchUnits(), fetchUsers()])
  fetchProjects()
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

.btn-text {
  height: 32px; padding: 0 10px; border: none;
  border-radius: var(--radius-sm); background: transparent;
  color: var(--text-2); cursor: pointer;
  font-size: 13px; font-family: var(--font-cn);
  transition: all var(--duration) var(--ease);
}
.btn-text:hover { background: var(--surface); color: var(--text); }

.filters { display: flex; gap: 12px; margin-bottom: 16px; flex-wrap: wrap; }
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
.data-table { width: max-content; min-width: 100%; border-collapse: collapse; table-layout: auto; }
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
.td-name { font-weight: 500; }
.td-actions { display: flex; gap: 4px; }
.font-num { font-family: var(--font-num); }
.empty-row { text-align: center; color: var(--text-3); padding: 40px !important; }

.type-badge {
  display: inline-block; padding: 3px 10px;
  border-radius: 20px; font-size: 12px; font-weight: 500;
  background: var(--surface); color: var(--text-2);
  border: 1px solid var(--border-light);
}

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
  width: 760px; max-width: 92vw; max-height: 90vh; overflow-y: auto;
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
.form-row .form-input:disabled { background: var(--surface); color: var(--text-3); cursor: not-allowed; }
.form-textarea { height: auto; padding: 10px 14px; resize: vertical; }

.form-error { margin-top: 12px; padding: 10px 14px; background: var(--danger-bg); color: var(--danger); font-size: 14px; border-radius: var(--radius-sm); }
</style>

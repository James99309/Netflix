<template>
  <div class="device-bindings-page">
    <!-- Page Header -->
    <div class="page-header">
      <div>
        <h1 class="page-title">对讲机绑定</h1>
        <p class="page-desc">
          一位现场人员可在不同系统下各持有一台对讲机; 每个设备同一时间只能属于一个人。
          历史记录可通过"全部记录"查看。
        </p>
      </div>
      <button class="btn-primary" @click="openBindModal()">
        <Plus :size="16" />
        手动绑定
      </button>
    </div>

    <!-- Filter Bar -->
    <div class="filter-bar">
      <div class="filter-tabs">
        <button class="filter-tab" :class="{ active: currentFilter === 'active' }"
                @click="setFilter('active')">当前绑定</button>
        <button class="filter-tab" :class="{ active: currentFilter === 'all' }"
                @click="setFilter('all')">全部记录</button>
      </div>
      <div class="filter-controls">
        <NfSelect v-model="filterSystemId" :options="systemFilterOptions" placeholder="全部系统" compact />
        <input v-model="filterKw" class="filter-input" placeholder="搜索人员 / 设备 / 系统..." />
      </div>
    </div>

    <!-- Data Table -->
    <div class="data-table">
      <div class="table-header">
        <span>序号</span>
        <span>绑定人员</span>
        <span>对讲机</span>
        <span>所属系统</span>
        <span>设备类型</span>
        <span>绑定时间</span>
        <span>状态</span>
        <span style="text-align:right">操作</span>
      </div>

      <template v-if="displayBindings.length > 0">
        <div v-for="(b, i) in displayBindings" :key="b.id" class="table-row">
          <div class="table-cell num-col">{{ i + 1 }}</div>
          <div class="table-cell">
            <div class="p-cell">
              <span class="p-name">{{ b.personnel_name || getPersonnelName(b.personnel_id) }}</span>
              <span class="p-dep" v-if="b.personnel_department">{{ b.personnel_department }}</span>
            </div>
          </div>
          <div class="table-cell">
            <div class="d-cell">
              <span class="d-name">{{ b.device_name || getDeviceName(b.device_id) }}</span>
              <span class="d-code" v-if="b.device_code">{{ b.device_code }}</span>
            </div>
          </div>
          <div class="table-cell">
            <span v-if="b.system_name" class="sys-chip">{{ b.system_name }}</span>
            <span v-else class="muted">—</span>
          </div>
          <div class="table-cell type-col">{{ b.device_type || getDeviceType(b.device_id) || '—' }}</div>
          <div class="table-cell time-col">{{ formatDateTime(b.bound_at) }}</div>
          <div class="table-cell">
            <span class="status-badge" :class="b.unbound_at ? 'unbound' : 'bound'">
              {{ b.unbound_at ? '已解绑' : '已绑定' }}
            </span>
          </div>
          <div class="table-cell table-actions">
            <button class="action-link" v-if="!b.unbound_at" @click="openEditModal(b.id)">编辑</button>
            <button v-if="!b.unbound_at" class="action-link danger" @click="confirmUnbind(b)">解绑</button>
          </div>
        </div>
      </template>

      <div v-else class="empty-state">
        <Unlink :size="48" class="empty-icon" />
        <p>{{ currentFilter === 'active' ? '暂无有效绑定记录' : '暂无绑定记录' }}</p>
      </div>
    </div>

    <div class="pagination" v-if="displayBindings.length > 0">
      <span class="pagination-info">
        共计 <span class="font-num">{{ displayBindings.length }}</span> 条
        <template v-if="currentFilter === 'all'">
          ，其中 <span class="font-num">{{ activeInDisplay }}</span> 条有效
        </template>
      </span>
    </div>

    <!-- Modal: 手动绑定 / 编辑 -->
    <div class="dialog-mask" v-if="modalVisible" @click.self="modalVisible = false">
      <div class="dialog">
        <div class="dialog-header">
          <h3>{{ editBindingId ? '编辑绑定' : '手动绑定' }}</h3>
          <button class="btn-icon" @click="modalVisible = false"><X :size="18" /></button>
        </div>
        <form @submit.prevent="submitBinding" class="dialog-body">
          <div class="form-row">
            <label>绑定人员</label>
            <NfSelect v-model="bindForm.personnel_id" :options="personnelSelectOptions" placeholder="— 请选择人员 —" />
            <div v-if="personnelActiveSummary" class="form-hint">
              该人员当前已持: {{ personnelActiveSummary }}
            </div>
          </div>
          <div class="form-row">
            <label>所属系统</label>
            <NfSelect v-model="bindForm.system_id" :options="systemDialogOptions" placeholder="— 请选择系统 —" />
            <div class="form-hint">一位人员可在不同系统各绑一台设备</div>
          </div>
          <div class="form-row">
            <label>对讲机设备</label>
            <NfSelect v-model="bindForm.device_id" :options="deviceDialogOptions" placeholder="— 请先选系统 —" :disabled="!bindForm.system_id" />
          </div>
          <div class="form-error" v-if="formError">{{ formError }}</div>
          <div class="dialog-footer">
            <button type="button" class="btn-secondary" @click="modalVisible = false">取消</button>
            <button type="submit" class="btn-primary">提交</button>
          </div>
        </form>
      </div>
    </div>

    <NfConfirm v-model:visible="unbindConfirmVisible" title="确认解绑"
               :message="unbindConfirmMessage" confirm-text="确认解绑" @confirm="doUnbind" />
    <NfToast v-model:visible="toastVisible" :message="toastMsg" :type="toastType" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { api } from '../api'
import { Plus, X, Unlink } from 'lucide-vue-next'
import NfSelect from '../components/NfSelect.vue'
import NfConfirm from '../components/NfConfirm.vue'
import NfToast from '../components/NfToast.vue'

const toastVisible = ref(false)
const toastMsg = ref('')
const toastType = ref('success')
function showToast(msg, type = 'success') { toastMsg.value = msg; toastType.value = type; toastVisible.value = true }

// 数据
const allBindings = ref([])
const cachedDevices = ref([])
const cachedPersonnel = ref([])
const cachedSystems = ref([])

// 过滤
const currentFilter = ref('active')
const filterSystemId = ref('')
const filterKw = ref('')

// 弹窗
const modalVisible = ref(false)
const editBindingId = ref(null)
const formError = ref('')
const bindForm = ref({ personnel_id: '', system_id: '', device_id: '' })

const unbindConfirmVisible = ref(false)
const unbindingBinding = ref(null)

// Lookup
const deviceMap = computed(() => {
  const m = {}
  cachedDevices.value.forEach(d => { m[d.id] = d })
  return m
})
const personnelMap = computed(() => {
  const m = {}
  cachedPersonnel.value.forEach(p => { m[p.id] = p })
  return m
})
const systemMap = computed(() => {
  const m = {}
  cachedSystems.value.forEach(s => { m[s.id] = s })
  return m
})

// Filter options
const systemFilterOptions = computed(() => [
  { value: '', label: '全部系统' },
  ...cachedSystems.value.map(s => ({ value: String(s.id), label: s.name })),
])
const systemDialogOptions = computed(() => [
  { value: '', label: '— 请选择系统 —' },
  ...cachedSystems.value.map(s => ({ value: String(s.id), label: s.name })),
])
const personnelSelectOptions = computed(() => [
  { value: '', label: '— 请选择人员 —' },
  ...cachedPersonnel.value.map(p => ({
    value: String(p.id),
    label: p.name + (p.department ? ' · ' + p.department : ''),
  })),
])

// 当前已选人员的活动绑定概要
const personnelActiveSummary = computed(() => {
  const pid = bindForm.value.personnel_id
  if (!pid) return ''
  const list = allBindings.value.filter(b => !b.unbound_at && String(b.personnel_id) === String(pid)
    && (!editBindingId.value || b.id !== editBindingId.value))
  if (!list.length) return ''
  return list.map(b => {
    const sysLabel = b.system_name || '(未归属系统)'
    return `${sysLabel}:${b.device_name || b.device_code || '设备#' + b.device_id}`
  }).join(', ')
})

// 弹窗设备选项: 选了 system_id 后, 该系统下未被占用的设备
const deviceDialogOptions = computed(() => {
  const sid = bindForm.value.system_id
  if (!sid) return [{ value: '', label: '— 请先选系统 —' }]
  const bound = new Set(
    allBindings.value
      .filter(b => !b.unbound_at && b.id !== editBindingId.value)
      .map(b => b.device_id),
  )
  const candidates = cachedDevices.value.filter(d =>
    String(d.system_id) === String(sid) && (!bound.has(d.id) || d.id === editBindingId.value),
  )
  // 编辑模式: 把当前设备放首位
  if (editBindingId.value) {
    const b = allBindings.value.find(x => x.id === editBindingId.value)
    if (b) {
      const cur = cachedDevices.value.find(d => d.id === b.device_id)
      if (cur && !candidates.find(d => d.id === cur.id)) candidates.unshift(cur)
    }
  }
  return [
    { value: '', label: '— 请选择设备 —' },
    ...candidates.map(d => ({
      value: String(d.id),
      label: (d.name || d.device_code) + (d.device_type ? ' · ' + d.device_type : ''),
    })),
  ]
})

const displayBindings = computed(() => {
  const kw = filterKw.value.trim().toLowerCase()
  let list = allBindings.value
  if (currentFilter.value === 'active') list = list.filter(b => !b.unbound_at)
  if (filterSystemId.value) list = list.filter(b => String(b.system_id) === filterSystemId.value)
  if (kw) {
    list = list.filter(b => {
      const hay = [
        b.personnel_name, b.device_name, b.device_code, b.system_name,
        getPersonnelName(b.personnel_id), getDeviceName(b.device_id),
      ].filter(Boolean).join(' ').toLowerCase()
      return hay.includes(kw)
    })
  }
  return list
})
const activeInDisplay = computed(() => displayBindings.value.filter(b => !b.unbound_at).length)

const unbindConfirmMessage = computed(() => {
  if (!unbindingBinding.value) return ''
  const b = unbindingBinding.value
  const p = b.personnel_name || getPersonnelName(b.personnel_id)
  const d = b.device_name || getDeviceName(b.device_id)
  const sys = b.system_name ? `(${b.system_name})` : ''
  return `确定解除「${p}」与设备「${d}」${sys}的绑定吗?`
})

function getPersonnelName(id) { return personnelMap.value[id]?.name || id || '—' }
function getDeviceName(id) { return deviceMap.value[id]?.name || id || '—' }
function getDeviceType(id) { return deviceMap.value[id]?.device_type || deviceMap.value[id]?.type || '—' }

function formatDateTime(iso) {
  if (!iso) return '—'
  const d = new Date(iso)
  if (isNaN(d)) return iso
  const pad = n => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

function setFilter(f) { currentFilter.value = f }

async function loadData() {
  try {
    const params = new URLSearchParams()
    params.set('active', currentFilter.value === 'all' ? 'false' : 'true')
    if (filterSystemId.value) params.set('system_id', filterSystemId.value)

    const [bindings, devices, personnel, systems] = await Promise.all([
      api.get('/api/device-bindings?' + params.toString()),
      api.get('/api/devices'),
      api.get('/api/personnel'),
      api.get('/api/systems').catch(() => []),
    ])
    allBindings.value = bindings
    cachedDevices.value = devices
    cachedPersonnel.value = personnel
    cachedSystems.value = systems
  } catch (e) {
    showToast(e.message || '加载失败', 'error')
  }
}

function openBindModal() {
  editBindingId.value = null
  formError.value = ''
  bindForm.value = { personnel_id: '', system_id: '', device_id: '' }
  modalVisible.value = true
}

function openEditModal(id) {
  const b = allBindings.value.find(x => x.id === id)
  if (!b) return
  const dev = cachedDevices.value.find(d => d.id === b.device_id)
  editBindingId.value = b.id
  formError.value = ''
  bindForm.value = {
    personnel_id: String(b.personnel_id || ''),
    system_id: String(dev?.system_id || b.system_id || ''),
    device_id: String(b.device_id || ''),
  }
  modalVisible.value = true
}

async function submitBinding() {
  formError.value = ''
  if (!bindForm.value.personnel_id) { formError.value = '请选择人员'; return }
  if (!bindForm.value.system_id) { formError.value = '请选择系统'; return }
  if (!bindForm.value.device_id) { formError.value = '请选择设备'; return }
  const payload = {
    personnel_id: parseInt(bindForm.value.personnel_id),
    device_id: parseInt(bindForm.value.device_id),
  }
  try {
    if (editBindingId.value) {
      await api.put(`/api/device-bindings/${editBindingId.value}`, payload)
      showToast('绑定已更新', 'success')
    } else {
      await api.post('/api/device-bindings', payload)
      showToast('绑定已创建', 'success')
    }
    modalVisible.value = false
    await loadData()
  } catch (e) {
    formError.value = e.message || '操作失败'
  }
}

function confirmUnbind(b) { unbindingBinding.value = b; unbindConfirmVisible.value = true }
async function doUnbind() {
  if (!unbindingBinding.value) return
  try {
    await api.post(`/api/device-bindings/${unbindingBinding.value.id}/unbind`)
    showToast('已解绑', 'success')
    await loadData()
  } catch (e) { showToast(e.message || '解绑失败', 'error') }
  unbindingBinding.value = null
}

// 切 tab / 系统筛选时重拉
watch([currentFilter, filterSystemId], loadData)
// 切系统时清空设备选择
watch(() => bindForm.value.system_id, () => { bindForm.value.device_id = '' })

onMounted(loadData)
</script>

<style scoped>
.device-bindings-page { padding: 0; }
.page-header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 20px; gap: 16px; }
.page-title { font-size: 28px; font-weight: 700; margin-bottom: 4px; }
.page-desc { font-size: 14px; color: var(--text-3); max-width: 60em; }

.btn-primary {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 10px 18px; border: none; background: var(--black); color: var(--bg);
  font-size: 14px; font-weight: 500; border-radius: var(--radius-btn); cursor: pointer;
  transition: opacity var(--duration) var(--ease);
}
.btn-primary:hover { opacity: 0.85; }
.btn-secondary {
  padding: 10px 18px; background: var(--white); color: var(--text);
  border: 1px solid var(--border); border-radius: var(--radius-btn);
  font-size: 14px; cursor: pointer; transition: background var(--duration) var(--ease);
}
.btn-secondary:hover { background: var(--surface); }
.btn-icon {
  width: 28px; height: 28px; border: none; background: transparent; color: var(--text-3);
  border-radius: var(--radius-sm); cursor: pointer;
  display: inline-flex; align-items: center; justify-content: center;
}
.btn-icon:hover { background: var(--surface); color: var(--text); }

.filter-bar {
  display: flex; justify-content: space-between; align-items: center; gap: 16px;
  margin-bottom: 16px; flex-wrap: wrap;
}
.filter-tabs { display: flex; gap: 4px; }
.filter-tab {
  padding: 7px 14px; background: transparent; border: 1px solid var(--border-light);
  border-radius: var(--radius-btn); font-size: 13px; color: var(--text-2); cursor: pointer;
  transition: all var(--duration) var(--ease);
}
.filter-tab:hover { background: var(--surface); }
.filter-tab.active { background: var(--black); color: var(--bg); border-color: var(--black); }
.filter-controls { display: flex; gap: 8px; align-items: center; }
.filter-input {
  height: 36px; padding: 0 12px; min-width: 260px;
  border: 1px solid var(--border); border-radius: var(--radius-md);
  background: var(--white); color: var(--text); font-size: 13px; outline: none;
}
.filter-input:focus { border-color: var(--accent); }

.data-table {
  background: var(--white); border: 1px solid var(--border-light);
  border-radius: var(--radius-lg); overflow: hidden;
}
.table-header, .table-row {
  display: grid;
  grid-template-columns: 60px 1fr 1fr 1fr 120px 160px 90px 130px;
  gap: 12px; padding: 12px 16px; align-items: center;
}
.table-header {
  background: var(--surface); font-size: 12px; font-weight: 500;
  color: var(--text-3); border-bottom: 1px solid var(--border-light);
}
.table-row { font-size: 13px; border-bottom: 1px solid var(--border-light); }
.table-row:last-child { border-bottom: none; }
.table-row:hover { background: var(--surface); }
.num-col { color: var(--text-3); }
.p-cell, .d-cell { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.p-name, .d-name { color: var(--text); font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.p-dep, .d-code { color: var(--text-3); font-size: 12px; font-family: var(--font-num); }
.sys-chip {
  display: inline-block; padding: 3px 8px; background: var(--accent-bg); color: var(--accent);
  font-size: 11px; border-radius: 4px; max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.type-col { color: var(--text-2); font-size: 12px; }
.time-col { color: var(--text-3); font-family: var(--font-num); font-size: 12px; }
.muted { color: var(--text-3); font-size: 12px; }
.status-badge { display: inline-block; padding: 3px 10px; border-radius: 20px; font-size: 12px; font-weight: 500; }
.status-badge.bound { background: var(--success-bg); color: var(--success); }
.status-badge.unbound { background: var(--surface); color: var(--text-3); }
.table-actions { display: flex; gap: 10px; justify-content: flex-end; }
.action-link {
  background: none; border: none; padding: 0; font-size: 13px;
  color: var(--accent); cursor: pointer;
}
.action-link:hover { text-decoration: underline; }
.action-link.danger { color: var(--danger); }

.empty-state {
  padding: 60px 20px; text-align: center; color: var(--text-3);
  display: flex; flex-direction: column; align-items: center; gap: 12px;
}
.empty-icon { color: var(--border); }

.pagination { padding: 14px 0; text-align: right; font-size: 13px; color: var(--text-3); }
.font-num { font-family: var(--font-num); color: var(--text-2); }

/* Dialog */
.dialog-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.3); backdrop-filter: blur(4px);
  display: flex; align-items: center; justify-content: center; z-index: 500;
}
.dialog {
  background: var(--white); border-radius: var(--radius-lg);
  box-shadow: var(--shadow-dropdown);
  width: 500px; max-width: 92vw;
}
.dialog-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 16px 20px; border-bottom: 1px solid var(--border-light);
}
.dialog-header h3 { font-size: 16px; font-weight: 600; }
.dialog-body { padding: 20px; }
.form-row { margin-bottom: 16px; }
.form-row label { display: block; font-size: 13px; font-weight: 500; color: var(--text-2); margin-bottom: 6px; }
.form-hint { font-size: 12px; color: var(--text-3); margin-top: 6px; line-height: 1.5; }
.form-error {
  padding: 10px 14px; background: var(--danger-bg); color: var(--danger);
  font-size: 13px; border-radius: var(--radius-sm); margin-top: 10px;
}
.dialog-footer { display: flex; justify-content: flex-end; gap: 10px; margin-top: 16px; }
</style>

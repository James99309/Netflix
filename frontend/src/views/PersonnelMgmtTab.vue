<!--
  项目信息 / 人员管理 Tab
  - 列表 + 分页 + 部门过滤
  - 新建/编辑抽屉: 姓名 / 性别 / 部门 / 职务 / 手机 / 邮箱
-->
<template>
  <div class="pm-tab">
    <div class="toolbar">
      <div class="filter-bar">
        <input v-model="search" class="ctrl ctrl-input" style="width:260px"
               placeholder="搜索姓名" @input="debouncedFetch" />
        <NfSelect v-model="filterDept" :options="deptFilterOptions" placeholder="全部部门"
                  compact @update:modelValue="onFilter" />
        <span class="muted sm">共 <strong>{{ personnel.length }}</strong> 人</span>
      </div>
      <div>
        <button class="ctrl ctrl-primary" @click="openDrawer()">
          <Plus :size="13" /> 新建人员
        </button>
      </div>
    </div>

    <div class="table-card">
      <table class="data-table">
        <colgroup>
          <col style="width:8%"/><col style="width:16%"/><col style="width:10%"/>
          <col style="width:18%"/><col style="width:16%"/><col style="width:14%"/>
          <col style="width:18%"/>
        </colgroup>
        <thead>
          <tr>
            <th>序号</th><th>姓名</th><th>性别</th>
            <th>所属部门</th><th>职务</th><th>手机号</th><th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="loading"><td colspan="7" class="muted center" style="padding:30px">加载中…</td></tr>
          <tr v-else-if="!personnel.length"><td colspan="7" class="muted center" style="padding:30px">
            暂无人员 — 点右上角<strong>新建人员</strong>
          </td></tr>
          <tr v-for="(p, i) in personnel" :key="p.id">
            <td class="mono">{{ i + 1 }}</td>
            <td>{{ p.name }}</td>
            <td>{{ p.gender === 'M' ? '男' : p.gender === 'F' ? '女' : '—' }}</td>
            <td>
              <span v-if="p.department_name">{{ p.department_name }}</span>
              <span v-else class="muted sm">未分配</span>
            </td>
            <td>{{ p.title || '—' }}</td>
            <td class="mono">{{ p.phone || '—' }}</td>
            <td>
              <button class="btn-icon" @click="openDrawer(p)" title="编辑"><Pencil :size="14" /></button>
              <button class="btn-icon danger" @click="askDelete(p)" title="删除"><Trash2 :size="14" /></button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- 抽屉 -->
    <Teleport to="body">
      <Transition name="drawer-fade">
        <div class="drawer-mask" v-if="drawer.visible" @click.self="closeDrawer"></div>
      </Transition>
      <Transition name="drawer-slide">
        <aside class="drawer-panel" v-if="drawer.visible">
          <header class="drawer-header">
            <h3 class="drawer-title">{{ drawer.editing ? '编辑人员' : '新建人员' }}</h3>
            <button class="btn-icon" @click="closeDrawer"><X :size="18" /></button>
          </header>
          <form class="drawer-body" @submit.prevent="save">
            <div class="form-grid-2">
              <div class="form-row">
                <label>姓名 <span class="req">*</span></label>
                <input v-model="form.name" class="ctrl ctrl-input" placeholder="真实姓名" />
              </div>
              <div class="form-row">
                <label>性别</label>
                <NfSelect v-model="form.gender" :options="genderOptions" />
              </div>
              <div class="form-row">
                <label>所属部门</label>
                <NfSelect v-model="form.department_id" :options="deptOptions" placeholder="未分配" />
              </div>
              <div class="form-row">
                <label>职务</label>
                <input v-model="form.title" class="ctrl ctrl-input" placeholder="例: 保安组长 / 运维工程师" />
              </div>
              <div class="form-row">
                <label>手机号</label>
                <input v-model="form.phone" class="ctrl ctrl-input" placeholder="11 位手机号" />
              </div>
              <div class="form-row">
                <label>邮箱</label>
                <input v-model="form.email" type="email" class="ctrl ctrl-input"
                       placeholder="example@domain.com" />
              </div>
            </div>
            <div v-if="formError" class="error-box">{{ formError }}</div>
          </form>
          <footer class="drawer-footer">
            <button class="ctrl ctrl-ghost" :disabled="saving" @click="closeDrawer">取消</button>
            <button class="ctrl ctrl-primary" :disabled="saving" @click="save">
              {{ saving ? '保存中…' : (drawer.editing ? '保存修改' : '创建人员') }}
            </button>
          </footer>
        </aside>
      </Transition>
    </Teleport>

    <NfConfirm v-model:visible="deleteVisible" title="确认删除"
               :message="`确定删除人员「${deleteTarget?.name}」?`"
               confirm-text="删除" @confirm="doDelete" />
    <NfToast v-model:visible="toast.visible" :message="toast.msg" :type="toast.type" />
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { Plus, Pencil, Trash2, X } from 'lucide-vue-next'
import { api } from '../api'
import NfSelect from '../components/NfSelect.vue'
import NfConfirm from '../components/NfConfirm.vue'
import NfToast from '../components/NfToast.vue'

const toast = reactive({ visible: false, msg: '', type: 'success' })
function showToast(msg, type = 'success') { toast.msg = msg; toast.type = type; toast.visible = true }

const personnel = ref([])
const loading = ref(false)
const deps = ref([])

const search = ref('')
const filterDept = ref('')

const genderOptions = [
  { value: '', label: '未设置' },
  { value: 'M', label: '男' },
  { value: 'F', label: '女' },
]

const deptOptions = computed(() => [
  { value: null, label: '— 未分配 —' },
  ...deps.value.map(d => ({ value: d.id, label: d.name })),
])
const deptFilterOptions = computed(() => [
  { value: '', label: '全部部门' },
  { value: 'unassigned', label: '未分配' },
  ...deps.value.map(d => ({ value: String(d.id), label: d.name })),
])

let fetchTimer = null
function debouncedFetch() { clearTimeout(fetchTimer); fetchTimer = setTimeout(fetch, 300) }
function onFilter() { fetch() }

async function fetch() {
  loading.value = true
  try {
    const params = new URLSearchParams()
    if (search.value) params.set('q', search.value)
    if (filterDept.value === 'unassigned') params.set('unassigned', '1')
    else if (filterDept.value) params.set('department_id', filterDept.value)
    personnel.value = await api.get('/api/personnel' + (params.toString() ? '?' + params.toString() : ''))
  } catch (e) {
    showToast(e.message || '加载失败', 'error')
  } finally { loading.value = false }
}

async function fetchDeps() {
  try { deps.value = await api.get('/api/departments') }
  catch { deps.value = [] }
}

// ── 抽屉 ──
const drawer = reactive({ visible: false, editing: null })
const form = reactive({ name: '', gender: '', department_id: null, title: '', phone: '', email: '' })
const saving = ref(false)
const formError = ref('')

function openDrawer(p = null) {
  drawer.editing = p
  formError.value = ''
  if (p) {
    Object.assign(form, {
      name: p.name || '',
      gender: p.gender || '',
      department_id: p.department_id || null,
      title: p.title || '',
      phone: p.phone || '',
      email: p.email || '',
    })
  } else {
    Object.assign(form, { name: '', gender: '', department_id: null, title: '', phone: '', email: '' })
  }
  drawer.visible = true
}
function closeDrawer() { if (saving.value) return; drawer.visible = false }

async function save() {
  if (!form.name.trim()) { formError.value = '姓名不能为空'; return }
  saving.value = true; formError.value = ''
  try {
    const body = {
      name: form.name.trim(),
      gender: form.gender || null,
      department_id: form.department_id || null,
      title: form.title,
      phone: form.phone,
      email: form.email,
    }
    if (drawer.editing) {
      await api.put(`/api/personnel/${drawer.editing.id}`, body)
    } else {
      await api.post('/api/personnel', body)
    }
    drawer.visible = false
    showToast(drawer.editing ? '已更新' : '已创建', 'success')
    await fetch()
  } catch (e) {
    formError.value = e.message || '保存失败'
  } finally { saving.value = false }
}

// ── 删除 ──
const deleteVisible = ref(false)
const deleteTarget = ref(null)
function askDelete(p) { deleteTarget.value = p; deleteVisible.value = true }
async function doDelete() {
  if (!deleteTarget.value) return
  try {
    await api.delete(`/api/personnel/${deleteTarget.value.id}`)
    showToast('已删除', 'success')
    await fetch()
  } catch (e) { showToast(e.message, 'error') }
  deleteTarget.value = null
}

onMounted(async () => {
  await Promise.all([fetch(), fetchDeps()])
})
</script>

<style scoped>
.pm-tab { padding: 0; }
.toolbar {
  display: flex; justify-content: space-between; align-items: center; gap: 12px;
  margin-bottom: 14px; flex-wrap: wrap;
}
.filter-bar { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }
.filter-bar .muted { margin-left: 6px; }
.filter-bar strong { color: var(--text); font-family: var(--font-num); }

.table-card {
  background: var(--white); border: 1px solid var(--border-light);
  border-radius: var(--radius-md); overflow-x: auto;
}
.data-table { width: 100%; border-collapse: collapse; min-width: 720px; table-layout: fixed; }
.data-table th, .data-table td {
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  padding: 10px 12px; text-align: left; font-size: 13px;
  border-bottom: 1px solid var(--border-light);
}
.data-table th { font-size: 12px; font-weight: 500; color: var(--text-3); background: var(--surface); }
.data-table tbody tr:last-child td { border-bottom: none; }
.data-table tbody tr:hover td { background: var(--surface); }
.mono { font-family: var(--font-num); }
:deep(.nf-select .nf-select-trigger) { height: 32px; }

.btn-icon {
  width: 28px; height: 28px; border: none; background: transparent;
  color: var(--text-3); cursor: pointer;
  border-radius: var(--radius-sm);
  display: inline-flex; align-items: center; justify-content: center;
}
.btn-icon:hover { background: var(--surface); color: var(--text); }
.btn-icon.danger:hover { background: var(--danger-bg); color: var(--danger); }

.muted { color: var(--text-3); }
.sm { font-size: 11px; }
.center { text-align: center; }
.req { color: var(--danger); }

/* Drawer */
.drawer-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.3); backdrop-filter: blur(3px); z-index: 500;
}
.drawer-panel {
  position: fixed; top: 0; right: 0; bottom: 0;
  width: 520px; max-width: 100vw;
  background: var(--white); box-shadow: -2px 0 20px rgba(0,0,0,0.15);
  display: flex; flex-direction: column; z-index: 501;
}
.drawer-header {
  padding: 16px 20px; border-bottom: 1px solid var(--border-light);
  display: flex; justify-content: space-between; align-items: center;
}
.drawer-title { font-size: 16px; font-weight: 600; }
.drawer-body { flex: 1; overflow-y: auto; padding: 18px 20px; }
.drawer-footer {
  padding: 12px 20px; border-top: 1px solid var(--border-light);
  display: flex; justify-content: flex-end; gap: 10px;
}
.form-grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px 14px; }
.form-row { display: flex; flex-direction: column; gap: 5px; margin-bottom: 12px; }
.form-row label { font-size: 12px; font-weight: 500; color: var(--text-2); }
.ctrl-input { width: 100%; }
.error-box {
  padding: 8px 12px; background: var(--danger-bg); color: var(--danger);
  font-size: 12px; border-radius: var(--radius-sm); margin-top: 8px;
}

.drawer-fade-enter-active, .drawer-fade-leave-active { transition: opacity .18s ease; }
.drawer-fade-enter-from, .drawer-fade-leave-to { opacity: 0; }
.drawer-slide-enter-active, .drawer-slide-leave-active { transition: transform .22s cubic-bezier(.22,.61,.36,1); }
.drawer-slide-enter-from, .drawer-slide-leave-to { transform: translateX(100%); }
</style>

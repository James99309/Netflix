<!--
  RolesPermissions.vue — 角色与权限管理
  左侧: 角色列表 (新建/编辑/删除)
  右侧: 选中角色后展示它的权限集合, 按 module 分组勾选
-->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '角色与权限' }]" />
      <div class="toolbar">
        <p class="tip">
          内置角色 (灰色图标 <Lock :size="12" />) 不可删除,slug 不可改,但权限集合可调整
          (admin 除外 — 永远拥有全部权限)。
        </p>
      </div>
    </template>

    <div class="layout">
      <aside class="role-list">
        <div class="role-list-head">
          <strong>角色列表</strong>
          <button class="ctrl ctrl-sm ctrl-primary"
                  @click="openCreate" v-if="auth.hasPermission('role:create')">
            <Plus :size="14" /> 新建
          </button>
        </div>
        <div class="role-list-body">
          <div v-if="loading" class="muted center" style="padding:30px">加载中…</div>
          <div v-else-if="!roles.length" class="muted center" style="padding:30px">暂无角色</div>
          <div v-for="r in roles" :key="r.id"
               class="role-item" :class="{ active: selected?.id === r.id }"
               @click="selectRole(r)">
            <div class="role-item-main">
              <Lock v-if="r.is_system" :size="12" class="lock-icon" />
              <strong>{{ r.name }}</strong>
              <code class="mono dim">{{ r.slug }}</code>
            </div>
            <div v-if="r.description" class="role-item-desc">{{ r.description }}</div>
          </div>
        </div>
      </aside>

      <main class="role-detail" v-if="selected">
        <div class="detail-head">
          <div>
            <h3>{{ selected.name }} <code class="mono dim">{{ selected.slug }}</code></h3>
            <p class="muted sm">{{ selected.description || '—' }}</p>
          </div>
          <div class="detail-actions">
            <button class="ctrl ctrl-ghost" @click="openEdit"
                    v-if="auth.hasPermission('role:edit')">
              编辑基本信息
            </button>
            <button class="ctrl ctrl-danger" @click="doDelete"
                    v-if="auth.hasPermission('role:delete') && !selected.is_system">
              删除角色
            </button>
          </div>
        </div>

        <div class="perm-section" v-if="selected.slug === 'admin'">
          <div class="admin-note">
            ℹ admin 角色隐式拥有全部权限 (包括未来新增的),不单独维护权限列表。
          </div>
        </div>

        <div class="perm-section" v-else>
          <div class="perm-section-head">
            <strong>权限集合 ({{ localPermissions.length }} / {{ totalPermCount }})</strong>
            <div class="perm-actions">
              <button class="ctrl ctrl-sm ctrl-ghost" @click="selectAll"
                      :disabled="!auth.hasPermission('role:edit')">全选</button>
              <button class="ctrl ctrl-sm ctrl-ghost" @click="selectNone"
                      :disabled="!auth.hasPermission('role:edit')">清空</button>
              <button class="ctrl ctrl-sm ctrl-primary" @click="savePermissions"
                      :disabled="!dirty || saving || !auth.hasPermission('role:edit')">
                {{ saving ? '保存中…' : (dirty ? '保存变更' : '已保存') }}
              </button>
            </div>
          </div>
          <div class="perm-grid">
            <div v-for="(group, mod) in groupedPerms" :key="mod" class="perm-module">
              <div class="perm-module-head">
                <input type="checkbox" :checked="moduleFullySelected(mod)"
                       :indeterminate.prop="moduleIndeterminate(mod)"
                       @change="toggleModule(mod, $event.target.checked)"
                       :disabled="!auth.hasPermission('role:edit')" />
                <strong>{{ MODULE_LABELS[mod] || mod }}</strong>
                <span class="muted sm">
                  {{ countInModule(mod) }} / {{ group.length }}
                </span>
              </div>
              <div class="perm-module-body">
                <label v-for="p in group" :key="p.code" class="perm-item">
                  <input type="checkbox" :value="p.code" v-model="localPermissions"
                         :disabled="!auth.hasPermission('role:edit')" />
                  <span class="perm-code mono">{{ p.code }}</span>
                  <span class="perm-label">{{ p.label }}</span>
                  <span v-if="p.description" class="perm-desc muted sm">{{ p.description }}</span>
                </label>
              </div>
            </div>
          </div>
        </div>
      </main>

      <main class="role-detail empty" v-else>
        <p class="muted">← 左侧选择一个角色查看详情</p>
      </main>
    </div>

    <!-- 新建/编辑角色弹窗 -->
    <div v-if="editDialog.visible" class="dialog-mask" @click.self="editDialog.visible = false">
      <div class="dialog">
        <div class="dialog-header">
          <h3>{{ editDialog.mode === 'create' ? '新建角色' : '编辑角色' }}</h3>
          <button class="btn-icon" @click="editDialog.visible = false"><X :size="18" /></button>
        </div>
        <div class="dialog-body">
          <div class="form-row">
            <label>Slug (唯一标识) <span class="required">*</span></label>
            <input v-model="editDialog.slug" class="ctrl"
                   :disabled="editDialog.mode === 'edit' && editDialog.isSystem"
                   placeholder="如 project_manager" />
            <p class="hint-sm">只允许小写字母/数字/下划线, 且不能以数字开头。一经分配给用户后不建议修改。</p>
          </div>
          <div class="form-row">
            <label>角色名称 <span class="required">*</span></label>
            <input v-model="editDialog.name" class="ctrl" placeholder="如 项目经理" />
          </div>
          <div class="form-row">
            <label>描述</label>
            <input v-model="editDialog.description" class="ctrl" placeholder="可选, 一句话说明职责" />
          </div>
          <div class="form-row">
            <label>排序 (数字越小越靠前)</label>
            <input v-model.number="editDialog.sort_order" type="number" class="ctrl" style="width:120px" />
          </div>
          <div v-if="editDialog.error" class="form-error">{{ editDialog.error }}</div>
        </div>
        <div class="dialog-footer">
          <button class="ctrl ctrl-ghost" @click="editDialog.visible = false" :disabled="editDialog.saving">取消</button>
          <button class="ctrl ctrl-primary" @click="submitEdit"
                  :disabled="editDialog.saving || !editDialog.slug || !editDialog.name">
            {{ editDialog.saving ? '保存中…' : '保存' }}
          </button>
        </div>
      </div>
    </div>
  </PageLayout>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { api } from '../api'
import { useAuthStore } from '../stores/auth'
import { Plus, Lock, X } from 'lucide-vue-next'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'

const auth = useAuthStore()

const MODULE_LABELS = {
  account: '账户与角色',
  project: '项目信息',
  system: '系统与网关',
  device: '设备',
  org: '人员与组织',
  map: '地图',
  alarm: '告警',
  patrol: '巡更',
  workorder: '工单',
  recording: '录音',
  driver: '驱动',
  unit: '单位',
  product_type: '产品类型库',
  audit: '审计',
  config: '系统配置',
}

const roles = ref([])
const allPerms = ref([])
const groupedPerms = ref({})
const loading = ref(false)
const selected = ref(null)
const localPermissions = ref([])
const saving = ref(false)

const totalPermCount = computed(() => allPerms.value.length)
const originalPerms = ref([])
const dirty = computed(() => {
  const a = new Set(localPermissions.value)
  const b = new Set(originalPerms.value)
  if (a.size !== b.size) return true
  for (const x of a) if (!b.has(x)) return true
  return false
})

function moduleFullySelected(mod) {
  const group = groupedPerms.value[mod] || []
  return group.length > 0 && group.every(p => localPermissions.value.includes(p.code))
}
function moduleIndeterminate(mod) {
  const group = groupedPerms.value[mod] || []
  const selected = group.filter(p => localPermissions.value.includes(p.code)).length
  return selected > 0 && selected < group.length
}
function countInModule(mod) {
  const group = groupedPerms.value[mod] || []
  return group.filter(p => localPermissions.value.includes(p.code)).length
}
function toggleModule(mod, checked) {
  const codes = (groupedPerms.value[mod] || []).map(p => p.code)
  if (checked) {
    for (const c of codes) if (!localPermissions.value.includes(c)) localPermissions.value.push(c)
  } else {
    localPermissions.value = localPermissions.value.filter(c => !codes.includes(c))
  }
}
function selectAll() { localPermissions.value = allPerms.value.map(p => p.code) }
function selectNone() { localPermissions.value = [] }

async function loadAll() {
  loading.value = true
  try {
    const [rs, ps] = await Promise.all([
      api.get('/api/roles'),
      api.get('/api/permissions'),
    ])
    roles.value = rs.items || []
    allPerms.value = ps.items || []
    groupedPerms.value = ps.by_module || {}
    if (selected.value) {
      const fresh = roles.value.find(r => r.id === selected.value.id)
      if (fresh) selectRole(fresh)
      else selected.value = null
    }
  } finally { loading.value = false }
}

function selectRole(r) {
  selected.value = r
  localPermissions.value = [...(r.permissions || [])]
  originalPerms.value = [...(r.permissions || [])]
}

const editDialog = reactive({
  visible: false, mode: 'create',
  id: null, slug: '', name: '', description: '', sort_order: 0,
  isSystem: false, saving: false, error: '',
})
function openCreate() {
  Object.assign(editDialog, {
    visible: true, mode: 'create',
    id: null, slug: '', name: '', description: '', sort_order: 100,
    isSystem: false, saving: false, error: '',
  })
}
function openEdit() {
  if (!selected.value) return
  Object.assign(editDialog, {
    visible: true, mode: 'edit',
    id: selected.value.id,
    slug: selected.value.slug,
    name: selected.value.name,
    description: selected.value.description || '',
    sort_order: selected.value.sort_order,
    isSystem: selected.value.is_system,
    saving: false, error: '',
  })
}
async function submitEdit() {
  editDialog.saving = true
  editDialog.error = ''
  try {
    const body = {
      slug: editDialog.slug.trim().toLowerCase(),
      name: editDialog.name.trim(),
      description: editDialog.description.trim() || null,
      sort_order: Number(editDialog.sort_order) || 0,
    }
    if (editDialog.mode === 'create') {
      await api.post('/api/roles', body)
    } else {
      if (editDialog.isSystem) delete body.slug
      await api.patch(`/api/roles/${editDialog.id}`, body)
    }
    editDialog.visible = false
    await loadAll()
  } catch (e) {
    editDialog.error = e.message || '保存失败'
  } finally { editDialog.saving = false }
}

async function savePermissions() {
  if (!selected.value) return
  saving.value = true
  try {
    await api.patch(`/api/roles/${selected.value.id}`, {
      permissions: localPermissions.value,
    })
    await loadAll()
  } catch (e) {
    alert('保存失败: ' + (e.message || '未知错误'))
  } finally { saving.value = false }
}

async function doDelete() {
  if (!selected.value) return
  if (!confirm(`确定删除角色 "${selected.value.name}" 吗?\n仅在没有用户绑定此角色时可删除。`)) return
  try {
    await api.delete(`/api/roles/${selected.value.id}`)
    selected.value = null
    await loadAll()
  } catch (e) {
    alert('删除失败: ' + (e.message || '未知错误'))
  }
}

onMounted(loadAll)
</script>

<style scoped>
.toolbar { padding: 0 0 8px; }
.tip { font-size: 12px; color: var(--text-3); margin: 4px 0 0;
       display: flex; align-items: center; gap: 6px; }

.layout { display: flex; gap: 16px; height: 100%; }
.role-list {
  width: 300px; flex-shrink: 0;
  background: var(--white); border: 1px solid var(--border-light); border-radius: var(--radius-md);
  display: flex; flex-direction: column; overflow: hidden;
}
.role-list-head {
  display: flex; justify-content: space-between; align-items: center;
  padding: 12px 14px; border-bottom: 1px solid var(--border-light);
}
.role-list-body { flex: 1; overflow-y: auto; }
.role-item {
  padding: 10px 14px; cursor: pointer; border-bottom: 1px solid var(--border-light);
}
.role-item:hover { background: var(--surface-hover); }
.role-item.active { background: var(--accent-bg); }
.role-item-main { display: flex; align-items: center; gap: 6px; font-size: 13px; }
.role-item-main strong { color: var(--text); }
.role-item-main .lock-icon { color: var(--text-3); }
.role-item-desc { font-size: 11px; color: var(--text-3); margin-top: 2px; }

.role-detail {
  flex: 1;
  background: var(--white); border: 1px solid var(--border-light); border-radius: var(--radius-md);
  padding: 20px; overflow-y: auto;
}
.role-detail.empty { display: flex; align-items: center; justify-content: center; }

.detail-head {
  display: flex; justify-content: space-between; align-items: flex-start;
  padding-bottom: 16px; border-bottom: 1px solid var(--border-light);
  margin-bottom: 16px;
}
.detail-head h3 { font-size: 16px; font-weight: 600; display: flex; gap: 10px; align-items: baseline; }
.detail-head p.sm { font-size: 12px; margin: 4px 0 0; }
.detail-actions { display: flex; gap: 8px; }

.admin-note {
  padding: 14px; background: var(--accent-bg); color: var(--accent);
  border-radius: var(--radius-sm); font-size: 13px;
}

.perm-section-head {
  display: flex; justify-content: space-between; align-items: center;
  margin-bottom: 12px;
}
.perm-actions { display: flex; gap: 6px; }

.perm-grid {
  display: flex; flex-direction: column; gap: 16px;
}
.perm-module {
  border: 1px solid var(--border-light); border-radius: var(--radius-sm);
  overflow: hidden;
}
.perm-module-head {
  display: flex; align-items: center; gap: 8px;
  padding: 10px 12px; background: var(--surface);
  border-bottom: 1px solid var(--border-light);
  font-size: 13px;
}
.perm-module-head input[type=checkbox] { cursor: pointer; }
.perm-module-body { padding: 6px 12px; }

.perm-item {
  display: grid;
  grid-template-columns: 20px 180px 160px 1fr;
  gap: 10px; align-items: center; padding: 5px 0;
  font-size: 12px;
}
.perm-item:hover { background: var(--surface-hover); }
.perm-item input[type=checkbox] { cursor: pointer; }
.perm-code { color: var(--text-2); }
.perm-label { color: var(--text); }
.perm-desc { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

.mono { font-family: var(--font-num); font-size: 11px; }
.muted { color: var(--text-3); }
.dim { color: var(--text-3); }
.sm { font-size: 12px; }
.center { text-align: center; }

/* Dialog */
.dialog-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.3); backdrop-filter: blur(4px);
  display: flex; align-items: center; justify-content: center; z-index: 500;
}
.dialog {
  background: var(--white); border-radius: var(--radius-lg);
  box-shadow: var(--shadow-dropdown); width: 480px; max-height: 90vh;
  display: flex; flex-direction: column; overflow: hidden;
}
.dialog-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 16px 20px; border-bottom: 1px solid var(--border-light);
}
.dialog-header h3 { font-size: 16px; font-weight: 600; }
.dialog-body { padding: 18px 20px; display: flex; flex-direction: column; gap: 12px; }
.dialog-footer {
  padding: 12px 20px; border-top: 1px solid var(--border-light);
  display: flex; justify-content: flex-end; gap: 8px;
}
.form-row { display: flex; flex-direction: column; gap: 6px; }
.form-row label { font-size: 13px; font-weight: 500; color: var(--text-2); }
.hint-sm { font-size: 11px; color: var(--text-3); margin: 0; }
.required { color: var(--danger); }
.form-error { padding: 8px 12px; background: var(--danger-bg); color: var(--danger); font-size: 12px; border-radius: var(--radius-sm); }
.btn-icon {
  width: 28px; height: 28px; background: transparent; border: 0; cursor: pointer;
  color: var(--text-3); display: flex; align-items: center; justify-content: center;
  border-radius: var(--radius-sm);
}
.btn-icon:hover { background: var(--surface); color: var(--text); }

.ctrl-danger {
  background: transparent; color: var(--danger); border: 1px solid var(--danger);
}
.ctrl-danger:hover:not(:disabled) { background: var(--danger-bg); }
</style>

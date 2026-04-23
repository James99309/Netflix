<!--
  项目信息 / 组织构建 Tab
  - 左: 部门树 (递归渲染, 节点操作: 新增子级 / 重命名 / 删除)
  - 右: 选中节点详情 + 下属人员预览
-->
<template>
  <div class="org-tab">
    <div class="layout">
      <!-- 左: 树 -->
      <aside class="panel panel-tree">
        <div class="panel-head">
          <strong>组织架构</strong>
          <button class="ctrl ctrl-ghost ctrl-sm" @click="openCreate(null)">
            <Plus :size="13" /> 顶级部门
          </button>
        </div>
        <div class="tree-body">
          <div v-if="loading" class="muted center pad">加载中…</div>
          <div v-else-if="!tree.length" class="muted center pad">暂无部门, 点击"顶级部门"开始创建</div>
          <TreeNode v-else
                    v-for="node in tree"
                    :key="node.id"
                    :node="node"
                    :selected-id="selectedId"
                    :depth="0"
                    @select="selectNode"
                    @add-child="openCreate"
                    @rename="openRename"
                    @delete="askDelete" />
        </div>
      </aside>

      <!-- 右: 详情 -->
      <section class="panel panel-detail">
        <div v-if="!selected" class="empty-state">
          <Users :size="40" />
          <p>选择左侧一个部门查看详情</p>
        </div>
        <template v-else>
          <div class="detail-head">
            <div>
              <h2 class="dep-name">{{ selected.name }}</h2>
              <div class="dep-path muted sm">{{ depPath(selected) }}</div>
            </div>
            <div class="detail-actions">
              <button class="ctrl ctrl-ghost" @click="openCreate(selected)">
                <Plus :size="13" /> 添加子部门
              </button>
              <button class="ctrl ctrl-ghost" @click="openRename(selected)">
                <Pencil :size="13" /> 重命名
              </button>
              <button class="ctrl ctrl-danger" @click="askDelete(selected)">
                <Trash2 :size="13" /> 删除
              </button>
            </div>
          </div>

          <div class="stat-grid">
            <div class="stat-card">
              <div class="stat-label">直属人员</div>
              <div class="stat-num">{{ selected.personnel_count || 0 }}</div>
            </div>
            <div class="stat-card">
              <div class="stat-label">子部门</div>
              <div class="stat-num">{{ (selected.children || []).length }}</div>
            </div>
            <div class="stat-card">
              <div class="stat-label">部门 ID</div>
              <div class="stat-num">#{{ selected.id }}</div>
            </div>
          </div>

          <div class="panel-sub">
            <strong>直属人员 ({{ personnelList.length }})</strong>
            <div v-if="personnelLoading" class="muted sm">加载中…</div>
            <div v-else-if="!personnelList.length" class="muted sm">该部门下暂无人员</div>
            <ul v-else class="person-list">
              <li v-for="p in personnelList" :key="p.id">
                <span class="person-name">{{ p.name }}</span>
                <span class="muted sm">{{ p.title || '—' }}</span>
                <span class="muted sm">{{ p.phone || '' }}</span>
              </li>
            </ul>
          </div>
        </template>
      </section>
    </div>

    <!-- 新建 / 重命名 弹窗 -->
    <Teleport to="body">
      <div class="dialog-mask" v-if="editDialog.visible" @click.self="editDialog.visible = false">
        <div class="dialog">
          <div class="dialog-header">
            <h3>{{ editDialog.mode === 'create' ? '新建部门' : '重命名部门' }}</h3>
            <button class="btn-icon" @click="editDialog.visible = false"><X :size="16" /></button>
          </div>
          <div class="dialog-body">
            <p v-if="editDialog.mode === 'create' && editDialog.parentName" class="muted sm" style="margin-bottom:10px">
              上级: <strong>{{ editDialog.parentName }}</strong>
            </p>
            <div class="form-row">
              <label>部门名称 <span class="req">*</span></label>
              <input v-model="editDialog.name" class="ctrl ctrl-input" placeholder="例: 保安一部 / 运维组" />
            </div>
            <div v-if="editDialog.error" class="error-box">{{ editDialog.error }}</div>
            <div class="actions">
              <button class="ctrl ctrl-ghost" @click="editDialog.visible = false">取消</button>
              <button class="ctrl ctrl-primary" :disabled="editDialog.saving" @click="saveEdit">
                {{ editDialog.saving ? '保存中…' : '保存' }}
              </button>
            </div>
          </div>
        </div>
      </div>
    </Teleport>

    <!-- 删除确认 (带 has_personnel 选项) -->
    <Teleport to="body">
      <div class="dialog-mask" v-if="deleteDialog.visible" @click.self="deleteDialog.visible = false">
        <div class="dialog">
          <div class="dialog-header">
            <h3>{{ deleteDialog.title || '删除部门' }}</h3>
            <button class="btn-icon" @click="deleteDialog.visible = false"><X :size="16" /></button>
          </div>
          <div class="dialog-body">
            <p>{{ deleteDialog.message }}</p>
            <ul v-if="deleteDialog.options?.length" class="opt-list">
              <li v-for="(opt, i) in deleteDialog.options" :key="i">
                <button class="ctrl"
                        :class="opt.action === 'detach' ? 'ctrl-danger' : 'ctrl-ghost'"
                        @click="handleDeleteOption(opt)">{{ opt.label }}</button>
              </li>
            </ul>
            <div class="actions" v-if="!deleteDialog.options?.length">
              <button class="ctrl ctrl-ghost" @click="deleteDialog.visible = false">取消</button>
              <button class="ctrl ctrl-danger" :disabled="deleteDialog.saving" @click="confirmDelete(null)">
                {{ deleteDialog.saving ? '删除中…' : '确认删除' }}
              </button>
            </div>
          </div>
        </div>
      </div>
    </Teleport>

    <NfToast v-model:visible="toast.visible" :message="toast.msg" :type="toast.type" />
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, h, defineComponent } from 'vue'
import { Plus, Pencil, Trash2, X, Users, ChevronRight, ChevronDown } from 'lucide-vue-next'
import { api } from '../api'
import NfToast from '../components/NfToast.vue'

// 递归树节点组件 (内联定义避免多文件)
const TreeNode = defineComponent({
  name: 'TreeNode',
  props: ['node', 'selectedId', 'depth'],
  emits: ['select', 'add-child', 'rename', 'delete'],
  setup(props, { emit }) {
    const open = ref(true)
    return () => {
      const n = props.node
      const hasChildren = (n.children || []).length > 0
      const isActive = props.selectedId === n.id
      return h('div', { class: 'tree-node' }, [
        h('div', {
          class: ['tree-row', { active: isActive }],
          style: { paddingLeft: (props.depth * 16 + 8) + 'px' },
          onClick: () => emit('select', n),
        }, [
          h('span', {
            class: 'chevron',
            onClick: (e) => { e.stopPropagation(); if (hasChildren) open.value = !open.value },
          }, hasChildren ? [h(open.value ? ChevronDown : ChevronRight, { size: 13 })] : []),
          h('span', { class: 'tree-name' }, n.name),
          h('span', { class: 'tree-count muted sm' }, `· ${n.personnel_count || 0} 人`),
          h('span', { class: 'tree-actions' }, [
            h('button', {
              class: 'btn-mini', title: '添加子部门',
              onClick: (e) => { e.stopPropagation(); emit('add-child', n) },
            }, [h(Plus, { size: 12 })]),
            h('button', {
              class: 'btn-mini', title: '重命名',
              onClick: (e) => { e.stopPropagation(); emit('rename', n) },
            }, [h(Pencil, { size: 12 })]),
            h('button', {
              class: 'btn-mini danger', title: '删除',
              onClick: (e) => { e.stopPropagation(); emit('delete', n) },
            }, [h(Trash2, { size: 12 })]),
          ]),
        ]),
        hasChildren && open.value ? h('div', { class: 'tree-children' },
          n.children.map(c => h(TreeNode, {
            node: c, selectedId: props.selectedId, depth: props.depth + 1,
            onSelect: (x) => emit('select', x),
            'onAdd-child': (x) => emit('add-child', x),
            onRename: (x) => emit('rename', x),
            onDelete: (x) => emit('delete', x),
          }))) : null,
      ])
    }
  },
})

const loading = ref(true)
const tree = ref([])
const flatMap = ref({})  // id -> node (含 children, 用于查路径)
const selectedId = ref(null)
const selected = ref(null)

const toast = reactive({ visible: false, msg: '', type: 'success' })
function showToast(msg, type = 'success') { toast.msg = msg; toast.type = type; toast.visible = true }

function rebuildFlatMap() {
  const m = {}
  function walk(nodes, parent) {
    for (const n of nodes) {
      m[n.id] = { ...n, _parent: parent }
      if (n.children) walk(n.children, n)
    }
  }
  walk(tree.value, null)
  flatMap.value = m
}

async function loadTree() {
  loading.value = true
  try {
    tree.value = await api.get('/api/departments/tree')
    rebuildFlatMap()
    // 保持选中, 若节点不再存在则清空
    if (selectedId.value && !flatMap.value[selectedId.value]) {
      selectedId.value = null
      selected.value = null
    } else if (selectedId.value) {
      selected.value = flatMap.value[selectedId.value]
    }
  } catch (e) {
    showToast(e.message || '加载失败', 'error')
  } finally { loading.value = false }
}

function selectNode(n) {
  selectedId.value = n.id
  selected.value = flatMap.value[n.id]
  loadPersonnel(n.id)
}

function depPath(node) {
  const chain = []
  let cur = flatMap.value[node.id]
  while (cur) {
    chain.unshift(cur.name)
    cur = cur._parent ? flatMap.value[cur._parent.id] : null
  }
  return chain.join(' / ')
}

// 直属人员列表
const personnelList = ref([])
const personnelLoading = ref(false)
async function loadPersonnel(depId) {
  personnelLoading.value = true
  try {
    personnelList.value = await api.get(`/api/personnel?department_id=${depId}`)
  } catch {
    personnelList.value = []
  } finally { personnelLoading.value = false }
}

// ── 新建 / 重命名 ──
const editDialog = reactive({
  visible: false, mode: 'create',  // 'create' | 'rename'
  target: null, parentName: '',
  name: '', error: '', saving: false,
})
function openCreate(parent) {
  Object.assign(editDialog, {
    visible: true, mode: 'create',
    target: parent, parentName: parent?.name || '', name: '', error: '', saving: false,
  })
}
function openRename(node) {
  Object.assign(editDialog, {
    visible: true, mode: 'rename',
    target: node, parentName: '', name: node.name, error: '', saving: false,
  })
}
async function saveEdit() {
  const name = editDialog.name.trim()
  if (!name) { editDialog.error = '名称不能为空'; return }
  editDialog.saving = true
  editDialog.error = ''
  try {
    if (editDialog.mode === 'create') {
      await api.post('/api/departments', {
        name, parent_id: editDialog.target?.id || null,
      })
      showToast('已创建', 'success')
    } else {
      await api.patch(`/api/departments/${editDialog.target.id}`, { name })
      showToast('已重命名', 'success')
    }
    editDialog.visible = false
    await loadTree()
  } catch (e) {
    editDialog.error = e.message || '保存失败'
  } finally { editDialog.saving = false }
}

// ── 删除 (直接 fetch 以解析 options 字段, 不走 api.delete 吞 error body) ──
async function rawDelete(path) {
  const token = localStorage.getItem('netflex_token')
  const resp = await fetch(path, {
    method: 'DELETE',
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  })
  const data = await resp.json().catch(() => ({}))
  return { ok: resp.ok, status: resp.status, data }
}

const deleteDialog = reactive({
  visible: false, title: '', target: null, message: '', options: null, saving: false,
})
function askDelete(node) {
  Object.assign(deleteDialog, {
    visible: true, title: `删除 "${node.name}"`, target: node,
    message: `确定删除部门 "${node.name}"? 此操作不可撤销。`,
    options: null, saving: false,
  })
}
async function confirmDelete(url) {
  if (!deleteDialog.target) return
  deleteDialog.saving = true
  try {
    const { ok, status, data } = await rawDelete(url || `/api/departments/${deleteDialog.target.id}`)
    if (ok) {
      deleteDialog.visible = false
      showToast('已删除', 'success')
      if (selectedId.value === deleteDialog.target.id) {
        selectedId.value = null
        selected.value = null
      }
      await loadTree()
      return
    }
    if (status === 409 && data.reason === 'has_personnel' && data.options) {
      deleteDialog.message = data.error
      deleteDialog.options = data.options
      return
    }
    showToast(data.error || '删除失败', 'error')
    deleteDialog.visible = false
  } finally {
    deleteDialog.saving = false
  }
}
function handleDeleteOption(opt) {
  if (opt.action === 'detach' && opt.url) {
    confirmDelete(opt.url)
  } else {
    deleteDialog.visible = false
  }
}

onMounted(loadTree)
</script>

<style scoped>
.org-tab { padding: 0; }
.layout { display: grid; grid-template-columns: 320px 1fr; gap: 16px; min-height: 520px; }
@media (max-width: 900px) { .layout { grid-template-columns: 1fr; } }

.panel {
  background: var(--white); border: 1px solid var(--border-light);
  border-radius: var(--radius-md); display: flex; flex-direction: column;
  overflow: hidden;
}
.panel-tree .panel-head {
  padding: 10px 14px; display: flex; justify-content: space-between; align-items: center;
  border-bottom: 1px solid var(--border-light);
}
.tree-body { flex: 1; overflow-y: auto; padding: 4px 0; }

.tree-row {
  display: flex; align-items: center; gap: 4px;
  padding: 5px 10px 5px 0; cursor: pointer;
  font-size: 13px; color: var(--text);
  transition: background var(--duration) var(--ease);
}
.tree-row:hover { background: var(--surface); }
.tree-row.active { background: var(--accent-bg); color: var(--accent); }
.chevron { width: 16px; display: inline-flex; justify-content: center; color: var(--text-3); }
.tree-name { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tree-count { color: var(--text-3); font-size: 11px; margin-left: 4px; }
.tree-actions {
  display: none; gap: 2px; align-items: center;
}
.tree-row:hover .tree-actions { display: flex; }

.btn-mini {
  width: 22px; height: 22px; border: none; background: transparent;
  color: var(--text-3); cursor: pointer; border-radius: 3px;
  display: inline-flex; align-items: center; justify-content: center;
}
.btn-mini:hover { background: var(--white); color: var(--text); }
.btn-mini.danger:hover { color: var(--danger); }

.tree-children { }

.panel-detail { padding: 20px; }
.empty-state {
  flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center;
  color: var(--text-3); gap: 10px; min-height: 320px;
}

.detail-head {
  display: flex; justify-content: space-between; align-items: flex-start; gap: 12px;
  padding-bottom: 14px; margin-bottom: 14px; border-bottom: 1px solid var(--border-light);
}
.dep-name { font-size: 18px; font-weight: 600; }
.dep-path { margin-top: 3px; }
.detail-actions { display: flex; gap: 6px; flex-wrap: wrap; flex-shrink: 0; }

.stat-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-bottom: 18px; }
.stat-card {
  padding: 12px 14px; background: var(--surface);
  border: 1px solid var(--border-light); border-radius: var(--radius-sm);
}
.stat-label { font-size: 11px; color: var(--text-3); margin-bottom: 4px; }
.stat-num { font-size: 20px; font-weight: 600; color: var(--text); font-family: var(--font-num); }

.panel-sub { font-size: 13px; color: var(--text-2); }
.panel-sub strong { display: block; margin-bottom: 8px; color: var(--text); }
.person-list { list-style: none; margin: 0; padding: 0; max-height: 240px; overflow-y: auto; }
.person-list li {
  display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 8px; padding: 6px 0;
  font-size: 12px; border-bottom: 1px solid var(--border-light);
}
.person-list li:last-child { border-bottom: none; }
.person-name { color: var(--text); font-weight: 500; }

.dialog-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.3); backdrop-filter: blur(3px);
  display: flex; align-items: center; justify-content: center; z-index: 500;
}
.dialog {
  background: var(--white); border-radius: var(--radius-md);
  box-shadow: var(--shadow-dropdown); width: 420px; max-width: 92vw;
}
.dialog-header {
  padding: 14px 18px; border-bottom: 1px solid var(--border-light);
  display: flex; justify-content: space-between; align-items: center;
}
.dialog-header h3 { font-size: 15px; font-weight: 600; }
.dialog-body { padding: 16px 18px; }
.btn-icon {
  width: 28px; height: 28px; border: none; background: transparent;
  color: var(--text-3); cursor: pointer;
  border-radius: var(--radius-sm);
  display: inline-flex; align-items: center; justify-content: center;
}
.btn-icon:hover { background: var(--surface); color: var(--text); }
.form-row { display: flex; flex-direction: column; gap: 5px; margin-bottom: 12px; }
.form-row label { font-size: 12px; font-weight: 500; color: var(--text-2); }
.ctrl-input { width: 100%; }
.req { color: var(--danger); }
.error-box {
  padding: 8px 12px; background: var(--danger-bg); color: var(--danger);
  font-size: 12px; border-radius: var(--radius-sm); margin-top: 8px;
}
.actions { display: flex; gap: 10px; justify-content: flex-end; margin-top: 14px; }
.opt-list { list-style: none; padding: 0; margin: 12px 0 0; display: flex; flex-direction: column; gap: 8px; }
.opt-list .ctrl { width: 100%; justify-content: flex-start; }

.muted { color: var(--text-3); }
.sm { font-size: 11px; }
.center { text-align: center; }
.pad { padding: 30px 10px; }
</style>

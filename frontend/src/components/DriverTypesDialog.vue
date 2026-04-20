<!--
  DriverTypesDialog — 驱动类型增删改查
  约束:
    - 删除前端校验 driver_count===0 才允许
    - slug 变更需显式确认 (会断开边缘槽位)
-->
<template>
  <div class="dialog-mask" @click.self="close()">
    <div class="dialog dialog-wide">
      <div class="dialog-header">
        <h3>驱动类型管理</h3>
        <button class="btn-icon" @click="close()"><X :size="18" /></button>
      </div>
      <div class="dialog-body">
        <div class="dt-toolbar">
          <button class="ctrl ctrl-primary" @click="startCreate()" :disabled="editingId !== null">
            <Plus :size="14" /> 新建类型
          </button>
          <span class="hint-sm">类型是管理员维护的驱动分类词汇表。slug 用作边缘槽位键,一旦有网关在用,请勿随意修改。</span>
        </div>

        <div v-if="loading" class="empty-cell">加载中…</div>
        <div v-else-if="!items.length && !creating" class="empty-cell">暂无类型</div>

        <table v-else class="dt-tbl">
          <thead>
            <tr>
              <th>类型名称</th>
              <th>slug</th>
              <th>描述</th>
              <th class="num-cell">驱动数</th>
              <th class="num-cell">排序</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="creating" class="dt-row dt-edit">
              <td><input v-model="form.name" class="ctrl" placeholder="如 道闸控制器" /></td>
              <td><input v-model="form.slug" class="ctrl" placeholder="channel_machine" /></td>
              <td><input v-model="form.description" class="ctrl" placeholder="可选" /></td>
              <td class="num-cell muted">—</td>
              <td class="num-cell"><input v-model.number="form.sort_order" class="ctrl" type="number" style="width:70px" /></td>
              <td>
                <button class="action-link" :disabled="saving" @click="doCreate">保存</button>
                <button class="action-link" :disabled="saving" @click="cancelEdit">取消</button>
              </td>
            </tr>
            <template v-for="t in items" :key="t.id">
              <tr v-if="editingId === t.id" class="dt-row dt-edit">
                <td><input v-model="form.name" class="ctrl" /></td>
                <td>
                  <input v-model="form.slug" class="ctrl" />
                  <div v-if="form.slug !== t.slug && t.driver_count > 0"
                       class="hint-sm danger">
                    ⚠ slug 变更会断开现有指派,下次 driver_sync 边缘会卸载旧槽位
                  </div>
                </td>
                <td><input v-model="form.description" class="ctrl" /></td>
                <td class="num-cell muted">{{ t.driver_count }}</td>
                <td class="num-cell"><input v-model.number="form.sort_order" class="ctrl" type="number" style="width:70px" /></td>
                <td>
                  <button class="action-link" :disabled="saving" @click="doUpdate(t)">保存</button>
                  <button class="action-link" :disabled="saving" @click="cancelEdit">取消</button>
                </td>
              </tr>
              <tr v-else class="dt-row">
                <td><strong>{{ t.name }}</strong></td>
                <td><code class="mono">{{ t.slug }}</code></td>
                <td class="muted">{{ t.description || '—' }}</td>
                <td class="num-cell">{{ t.driver_count || 0 }}</td>
                <td class="num-cell muted">{{ t.sort_order }}</td>
                <td>
                  <button class="action-link" @click="startEdit(t)">编辑</button>
                  <button class="action-link danger"
                          :disabled="t.driver_count > 0"
                          :title="t.driver_count > 0 ? '请先把该类型下所有驱动删除或迁走' : ''"
                          @click="doDelete(t)">删除</button>
                </td>
              </tr>
            </template>
          </tbody>
        </table>

        <div v-if="err" class="form-error" style="margin-top:12px">{{ err }}</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { api } from '../api'
import { X, Plus } from 'lucide-vue-next'

const emit = defineEmits(['update:visible', 'changed'])

const items = ref([])
const loading = ref(false)
const err = ref('')

const creating = ref(false)
const editingId = ref(null)
const saving = ref(false)
const form = reactive({ name: '', slug: '', description: '', sort_order: 0 })

function close() {
  emit('update:visible', false)
}

async function reload() {
  loading.value = true
  err.value = ''
  try {
    const data = await api.get('/api/driver-types')
    items.value = data.items || []
  } catch (e) {
    err.value = e.message || '加载失败'
  } finally {
    loading.value = false
  }
}

function resetForm() {
  form.name = ''
  form.slug = ''
  form.description = ''
  form.sort_order = 0
}

function startCreate() {
  resetForm()
  creating.value = true
  editingId.value = null
}
function startEdit(t) {
  form.name = t.name
  form.slug = t.slug
  form.description = t.description || ''
  form.sort_order = t.sort_order || 0
  creating.value = false
  editingId.value = t.id
}
function cancelEdit() {
  creating.value = false
  editingId.value = null
  resetForm()
}

async function doCreate() {
  err.value = ''
  if (!form.name.trim()) { err.value = '请填写类型名称'; return }
  if (!form.slug.trim()) { err.value = '请填写 slug'; return }
  saving.value = true
  try {
    await api.post('/api/driver-types', {
      name: form.name.trim(),
      slug: form.slug.trim().toLowerCase(),
      description: form.description.trim() || null,
      sort_order: Number(form.sort_order) || 0,
    })
    creating.value = false
    resetForm()
    await reload()
    emit('changed')
  } catch (e) {
    err.value = e.message || '创建失败'
  } finally {
    saving.value = false
  }
}

async function doUpdate(t) {
  err.value = ''
  saving.value = true
  const slugChanged = form.slug.trim().toLowerCase() !== t.slug
  const needForce = slugChanged && t.driver_count > 0
  const suffix = needForce ? '?force_slug_change=true' : ''
  try {
    await api.patch(`/api/driver-types/${t.id}${suffix}`, {
      name: form.name.trim(),
      slug: form.slug.trim().toLowerCase(),
      description: form.description.trim() || null,
      sort_order: Number(form.sort_order) || 0,
    })
    editingId.value = null
    resetForm()
    await reload()
    emit('changed')
  } catch (e) {
    err.value = e.message || '更新失败'
  } finally {
    saving.value = false
  }
}

async function doDelete(t) {
  if (!confirm(`确定删除类型 "${t.name}"?`)) return
  try {
    await api.delete(`/api/driver-types/${t.id}`)
    await reload()
    emit('changed')
  } catch (e) {
    err.value = e.message || '删除失败'
  }
}

onMounted(reload)
</script>

<style scoped>
.dialog-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.3); backdrop-filter: blur(4px);
  display: flex; align-items: center; justify-content: center; z-index: 600;
}
.dialog {
  background: var(--white); border-radius: var(--radius-lg);
  box-shadow: var(--shadow-dropdown);
  width: 840px; max-height: 80vh;
  display: flex; flex-direction: column; overflow: hidden;
}
.dialog-wide { width: 840px; }
.dialog-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 18px 24px; flex-shrink: 0;
  border-bottom: 1px solid var(--border-light);
}
.dialog-header h3 { font-size: 16px; font-weight: 600; }
.dialog-body { padding: 16px 24px 24px; overflow-y: auto; flex: 1; }
.btn-icon {
  width: 28px; height: 28px; border: none; border-radius: var(--radius-sm);
  background: transparent; color: var(--text-3); cursor: pointer;
  display: flex; align-items: center; justify-content: center;
}
.btn-icon:hover { background: var(--surface); color: var(--text); }

.dt-toolbar {
  display: flex; align-items: center; gap: 12px;
  margin-bottom: 12px;
}
.dt-tbl {
  width: 100%; border-collapse: collapse; font-size: 13px;
}
.dt-tbl th {
  text-align: left; padding: 8px 10px;
  color: var(--text-3); font-size: 12px; font-weight: 600;
  background: var(--surface);
  border-bottom: 1px solid var(--border-light);
}
.dt-tbl td {
  padding: 8px 10px; border-bottom: 1px solid var(--border-light);
  vertical-align: middle;
}
.dt-row:hover td { background: var(--surface-hover); }
.dt-edit td { background: var(--surface); }
.num-cell { text-align: right; }
.mono { font-family: var(--font-num); font-size: 12px; color: var(--text-2); }
.action-link {
  font-size: 13px; color: var(--accent);
  cursor: pointer; padding: 2px 8px; border-radius: 4px;
  background: none; border: none; font-family: var(--font-cn);
  margin-right: 4px;
}
.action-link:hover:not(:disabled) { background: var(--accent-bg); }
.action-link.danger { color: var(--danger); }
.action-link.danger:hover:not(:disabled) { background: var(--danger-bg); }
.action-link:disabled { color: var(--text-3); cursor: not-allowed; }
.empty-cell { padding: 40px; text-align: center; color: var(--text-3); }
.hint-sm { font-size: 12px; color: var(--text-3); }
.hint-sm.danger { color: var(--danger); margin-top: 4px; }
.form-error { padding: 10px 14px; background: var(--danger-bg); color: var(--danger); font-size: 13px; border-radius: var(--radius-sm); }
.muted { color: var(--text-3); }
</style>

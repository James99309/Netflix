<!--
  AlarmStandardCodesDrawer.vue — 标准化映射 (2026-05-22)

  作用: admin 维护 30 条平台标准告警码 (alarm_codes).
  复用 CreateAreaDrawer 的 Teleport-to-body + slide 模式.
  DELETE 守护: 若 mapped_count>0 后端返 409, 弹 toast 拒绝.
-->
<template>
  <Teleport to="body">
    <Transition name="drawer-slide">
      <aside v-if="visible" class="drawer-panel std-codes-drawer">
        <header class="drawer-header">
          <h3 class="drawer-title">
            <Library :size="16" /> 平台标准告警码
          </h3>
          <button class="btn-icon" @click="close"><X :size="18" /></button>
        </header>

        <div class="drawer-body">
          <p class="hint muted">
            跨驱动归类的"权威"字典. 编辑 code 会同步更新所有引用 (driver_alarm_codes + alarms).
            删除前必须先解除所有引用映射.
          </p>

          <!-- 新增表单 -->
          <div v-if="!editing" class="add-form">
            <h4 class="sec-title">+ 新增标准码</h4>
            <div class="form-grid">
              <div class="form-row">
                <label>Code <span class="req">*</span></label>
                <input v-model.trim="newRow.code" class="ctrl ctrl-input" placeholder="如 38" maxlength="20" />
              </div>
              <div class="form-row">
                <label>名称 <span class="req">*</span></label>
                <input v-model.trim="newRow.name" class="ctrl ctrl-input" placeholder="如 温度过高" maxlength="100" />
              </div>
              <div class="form-row">
                <label>类别</label>
                <select v-model="newRow.category" class="ctrl ctrl-input">
                  <option value="fault">故障</option>
                  <option value="performance">性能</option>
                  <option value="connectivity">连通</option>
                  <option value="environment">环境</option>
                </select>
              </div>
              <div class="form-row">
                <label>等级</label>
                <select v-model="newRow.level" class="ctrl ctrl-input">
                  <option value="critical">严重</option>
                  <option value="high">高</option>
                  <option value="medium">中</option>
                  <option value="low">低</option>
                </select>
              </div>
            </div>
            <button class="ctrl ctrl-primary" :disabled="!newRow.code || !newRow.name" @click="doCreate">
              新增
            </button>
          </div>

          <!-- 编辑表单 -->
          <div v-else class="add-form edit-form">
            <h4 class="sec-title">编辑 #{{ editing.id }}</h4>
            <div class="form-grid">
              <div class="form-row">
                <label>Code <span class="req">*</span></label>
                <input v-model.trim="editing.code" class="ctrl ctrl-input" maxlength="20" />
              </div>
              <div class="form-row">
                <label>名称 <span class="req">*</span></label>
                <input v-model.trim="editing.name" class="ctrl ctrl-input" maxlength="100" />
              </div>
              <div class="form-row">
                <label>类别</label>
                <select v-model="editing.category" class="ctrl ctrl-input">
                  <option value="fault">故障</option>
                  <option value="performance">性能</option>
                  <option value="connectivity">连通</option>
                  <option value="environment">环境</option>
                </select>
              </div>
              <div class="form-row">
                <label>等级</label>
                <select v-model="editing.level" class="ctrl ctrl-input">
                  <option value="critical">严重</option>
                  <option value="high">高</option>
                  <option value="medium">中</option>
                  <option value="low">低</option>
                </select>
              </div>
            </div>
            <div class="edit-actions">
              <button class="ctrl ctrl-ghost" @click="cancelEdit">取消</button>
              <button class="ctrl ctrl-primary" @click="doSave">保存</button>
            </div>
          </div>

          <h4 class="sec-title list-title">字典 ({{ stdCodes.length }})</h4>
          <table class="std-table">
            <thead>
              <tr>
                <th>Code</th>
                <th>名称</th>
                <th>类别</th>
                <th>引用</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="ac in stdCodes" :key="ac.id">
                <td><code class="code-chip">{{ ac.code }}</code></td>
                <td>{{ ac.name }}</td>
                <td><span class="muted sm">{{ ac.category || '—' }}</span></td>
                <td>
                  <span :class="ac.mapped_count > 0 ? 'tag tag-accent' : 'tag tag-gray'">
                    {{ ac.mapped_count || 0 }}
                  </span>
                </td>
                <td class="row-actions">
                  <button class="btn-icon-mini" title="编辑" @click="startEdit(ac)">
                    <Pencil :size="13" />
                  </button>
                  <button class="btn-icon-mini btn-danger" title="删除" @click="askDelete(ac)">
                    <Trash2 :size="13" />
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <footer class="drawer-footer">
          <button class="ctrl ctrl-ghost" @click="close">关闭</button>
        </footer>
      </aside>
    </Transition>

    <NfConfirm v-model:visible="confirmOpen"
               title="删除标准码"
               :message="`确认删除 ${pendingDelete?.code} · ${pendingDelete?.name}?`"
               confirm-text="删除" @confirm="doDelete" />
    <NfToast v-model:visible="toast.visible" :message="toast.msg" :type="toast.type" />
  </Teleport>
</template>

<script setup>
import { ref, reactive, watch } from 'vue'
import { X, Library, Pencil, Trash2 } from 'lucide-vue-next'
import { api } from '../../api'
import NfConfirm from '../NfConfirm.vue'
import NfToast from '../NfToast.vue'

const props = defineProps({
  visible: { type: Boolean, default: false },
  stdCodes: { type: Array, default: () => [] },
})
const emit = defineEmits(['update:visible', 'changed'])

const newRow = reactive({ code: '', name: '', category: 'fault', level: 'medium' })
const editing = ref(null)
const confirmOpen = ref(false)
const pendingDelete = ref(null)

const toast = reactive({ visible: false, msg: '', type: 'success' })
function showToast(msg, type = 'success') { toast.msg = msg; toast.type = type; toast.visible = true }

function close() { emit('update:visible', false) }

function resetNewRow() {
  newRow.code = ''; newRow.name = ''
  newRow.category = 'fault'; newRow.level = 'medium'
}

watch(() => props.visible, (v) => { if (!v) { editing.value = null; resetNewRow() } })

async function doCreate() {
  try {
    await api.post('/api/alarm_codes', { ...newRow })
    resetNewRow()
    showToast('已新增', 'success')
    emit('changed')
  } catch (e) { showToast(e?.message || '新增失败', 'error') }
}

function startEdit(ac) { editing.value = { ...ac } }
function cancelEdit() { editing.value = null }

async function doSave() {
  if (!editing.value) return
  try {
    await api.patch(`/api/alarm_codes/${editing.value.id}`, {
      code: editing.value.code,
      name: editing.value.name,
      category: editing.value.category,
      level: editing.value.level,
    })
    editing.value = null
    showToast('已保存', 'success')
    emit('changed')
  } catch (e) { showToast(e?.message || '保存失败', 'error') }
}

function askDelete(ac) {
  pendingDelete.value = ac
  confirmOpen.value = true
}

async function doDelete() {
  if (!pendingDelete.value) return
  try {
    await api.delete(`/api/alarm_codes/${pendingDelete.value.id}`)
    showToast('已删除', 'success')
    emit('changed')
  } catch (e) {
    const m = e?.message || ''
    if (m.includes('mapped_count') || m.includes('已被')) {
      showToast('该标准码已被引用, 请先解除映射', 'error')
    } else {
      showToast(m || '删除失败', 'error')
    }
  } finally {
    pendingDelete.value = null
  }
}
</script>

<style scoped>
.drawer-panel {
  position: fixed; top: 0; right: 0; bottom: 0;
  width: 560px; max-width: 100vw;
  background: var(--white); box-shadow: -2px 0 20px rgba(0,0,0,0.15);
  display: flex; flex-direction: column; z-index: 541;
}
.drawer-header {
  padding: 16px 20px; border-bottom: 1px solid var(--border-light);
  display: flex; justify-content: space-between; align-items: center;
}
.drawer-title { display: flex; align-items: center; gap: 8px; font-size: 16px; font-weight: 600; }
.btn-icon { width: 28px; height: 28px; border: none; background: transparent; color: var(--text-3); cursor: pointer; border-radius: 4px; display: inline-flex; align-items: center; justify-content: center; }
.btn-icon:hover { background: var(--surface); color: var(--text); }

.drawer-body { flex: 1; overflow-y: auto; padding: 18px 20px; }
.drawer-footer { padding: 12px 20px; border-top: 1px solid var(--border-light); display: flex; justify-content: flex-end; gap: 8px; }

.hint { font-size: 12px; line-height: 1.6; margin: 0 0 14px; }
.sec-title { font-size: 13px; font-weight: 600; margin: 16px 0 8px; color: var(--text-2); }
.list-title { margin-top: 22px; }

.add-form { background: var(--surface); padding: 12px 14px; border-radius: 6px; border: 1px solid var(--border-light); }
.edit-form { background: rgba(34, 197, 94, 0.06); border-color: #16a34a; }
.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px 14px; margin-bottom: 10px; }
.form-row { display: flex; flex-direction: column; gap: 4px; }
.form-row label { font-size: 12px; color: var(--text-2); font-weight: 500; }
.req { color: var(--danger); }
.ctrl-input { width: 100%; padding: 6px 8px; border: 1px solid var(--border-light); border-radius: 4px; font-size: 13px; background: var(--bg); color: var(--text); }
.ctrl-primary { background: var(--accent); color: white; border: none; padding: 6px 14px; border-radius: 4px; cursor: pointer; font-size: 13px; }
.ctrl-primary:disabled { background: var(--border-light); cursor: not-allowed; }
.ctrl-ghost { background: transparent; border: 1px solid var(--border-light); padding: 6px 14px; border-radius: 4px; cursor: pointer; font-size: 13px; color: var(--text); }
.edit-actions { display: flex; gap: 8px; justify-content: flex-end; }

.std-table { width: 100%; border-collapse: collapse; font-size: 13px; }
.std-table th, .std-table td { padding: 7px 8px; text-align: left; border-bottom: 1px solid var(--border-light); }
.std-table th { background: var(--surface); font-weight: 600; color: var(--text-2); font-size: 12px; }
.row-actions { white-space: nowrap; text-align: right; }
.btn-icon-mini { width: 24px; height: 24px; border: none; background: transparent; color: var(--text-3); cursor: pointer; border-radius: 4px; display: inline-flex; align-items: center; justify-content: center; }
.btn-icon-mini:hover { background: var(--surface); color: var(--text); }
.btn-icon-mini.btn-danger:hover { background: var(--danger-bg); color: var(--danger); }

.code-chip { font-family: var(--font-num); font-size: 12px; background: var(--bg); padding: 2px 6px; border-radius: 4px; color: var(--accent); }
.tag { font-size: 11px; padding: 2px 8px; border-radius: 10px; display: inline-block; }
.tag-accent { background: var(--accent-bg); color: var(--accent); }
.tag-gray { background: var(--surface); color: var(--text-3); }
.muted { color: var(--text-3); }
.sm { font-size: 12px; }

.drawer-slide-enter-active, .drawer-slide-leave-active { transition: transform 0.25s ease; }
.drawer-slide-enter-from, .drawer-slide-leave-to { transform: translateX(100%); }
</style>

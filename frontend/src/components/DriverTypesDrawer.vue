<!--
  DriverTypesDrawer — 驱动类型管理抽屉
  约束:
    - slug 是边缘网关的槽位 ID,默认只读;改它会打断现有指派,必须进"高级"并强确认
    - 只能删除无驱动引用的类型
  关闭抽屉时触发 @changed, 父页面应同时 loadOptions + reload list
-->
<template>
  <Teleport to="body">
    <Transition name="drawer-fade">
      <div class="drawer-mask" v-if="visible" @click.self="close"></div>
    </Transition>
    <Transition name="drawer-slide">
      <aside class="drawer-panel drawer-wide" v-if="visible" role="dialog">
        <header class="drawer-header">
          <div>
            <h3 class="drawer-title">驱动类型管理</h3>
            <p class="sub">类型是驱动的分类词汇表。slug 是边缘网关用来识别槽位的 ID。</p>
          </div>
          <button class="btn-icon" @click="close"><X :size="18" /></button>
        </header>

        <div class="drawer-body">
          <div class="dt-toolbar">
            <button class="ctrl ctrl-primary" @click="startCreate()"
                    :disabled="editing || creating">
              <Plus :size="14" /> 新建类型
            </button>
          </div>

          <div v-if="loading" class="empty">加载中…</div>
          <div v-else-if="!items.length && !creating" class="empty">暂无类型,点上方"新建类型"开始</div>

          <!-- 新建卡片 -->
          <div v-if="creating" class="card card-edit">
            <div class="card-header">
              <span class="title-name">新建类型</span>
            </div>
            <div class="card-body">
              <div class="form-row">
                <label>类型名称 <span class="required">*</span></label>
                <input v-model="form.name" class="ctrl" placeholder="如 道闸控制器" />
              </div>
              <div class="form-row">
                <label>slug (边缘槽位 ID) <span class="required">*</span></label>
                <input v-model="form.slug" class="ctrl"
                       placeholder="如 channel_machine"
                       @input="form.slug = form.slug.toLowerCase()" />
                <p class="hint-sm">
                  边缘网关的内部标识,字母/数字/下划线/连字符,首字母非数字。一经指派网关后不要随意修改。
                </p>
              </div>
              <div class="form-row">
                <label>描述</label>
                <input v-model="form.description" class="ctrl" placeholder="可选" />
              </div>
              <div class="form-row">
                <label>排序</label>
                <input v-model.number="form.sort_order" type="number" class="ctrl"
                       style="width:120px" placeholder="0" />
              </div>
            </div>
            <div class="card-footer">
              <button class="ctrl ctrl-ghost" @click="cancelEdit" :disabled="saving">取消</button>
              <button class="ctrl ctrl-primary" @click="doCreate" :disabled="saving">
                {{ saving ? '保存中…' : '创建' }}
              </button>
            </div>
          </div>

          <!-- 已有类型卡片 -->
          <div v-for="t in items" :key="t.id" class="card"
               :class="{ 'card-edit': editing?.id === t.id }">
            <!-- 查看模式 -->
            <template v-if="!editing || editing.id !== t.id">
              <div class="card-header">
                <div class="card-title">
                  <span class="title-name">{{ t.name }}</span>
                  <span class="pill">{{ t.driver_count || 0 }} 驱动</span>
                </div>
                <div class="card-actions">
                  <button class="action-link" @click="startEdit(t)" :disabled="!!(editing || creating)">编辑</button>
                  <button class="action-link danger"
                          :disabled="t.driver_count > 0 || !!(editing || creating)"
                          :title="t.driver_count > 0 ? '请先删除该类型下所有驱动' : ''"
                          @click="doDelete(t)">删除</button>
                </div>
              </div>
              <div class="card-body compact">
                <div class="row-kv">
                  <span class="k">slug</span>
                  <code class="v mono">{{ t.slug }}</code>
                </div>
                <div class="row-kv" v-if="t.description">
                  <span class="k">描述</span>
                  <span class="v muted">{{ t.description }}</span>
                </div>
                <div class="row-kv">
                  <span class="k">排序</span>
                  <span class="v muted num">{{ t.sort_order }}</span>
                </div>
              </div>
            </template>

            <!-- 编辑模式 -->
            <template v-else>
              <div class="card-header">
                <span class="title-name">编辑 · {{ t.name }}</span>
              </div>
              <div class="card-body">
                <div class="form-row">
                  <label>类型名称 <span class="required">*</span></label>
                  <input v-model="form.name" class="ctrl" />
                </div>
                <div class="form-row">
                  <label>描述</label>
                  <input v-model="form.description" class="ctrl" />
                </div>
                <div class="form-row">
                  <label>排序</label>
                  <input v-model.number="form.sort_order" type="number" class="ctrl" style="width:120px" />
                </div>

                <!-- 高级区: slug 修改 -->
                <div class="adv-toggle">
                  <button class="action-link" @click="showAdv = !showAdv">
                    {{ showAdv ? '▼' : '▶' }} 高级 (slug / 槽位 ID)
                  </button>
                </div>
                <div v-if="showAdv" class="adv-box">
                  <div class="form-row">
                    <label>slug</label>
                    <input v-model="form.slug" class="ctrl"
                           @input="form.slug = form.slug.toLowerCase()" />
                    <p class="hint-sm danger" v-if="form.slug !== t.slug && t.driver_count > 0">
                      ⚠ 修改 slug 将中断现有 {{ t.driver_count }} 个驱动对应的所有网关指派,边缘下次
                      driver_sync 会卸载旧槽位并以新 slug 重装。保存时需再次确认。
                    </p>
                    <p v-else class="hint-sm">
                      slug 是边缘识别此槽位的内部 ID,建议保持不变。
                    </p>
                  </div>
                </div>
              </div>
              <div class="card-footer">
                <button class="ctrl ctrl-ghost" @click="cancelEdit" :disabled="saving">取消</button>
                <button class="ctrl ctrl-primary" @click="doUpdate(t)" :disabled="saving">
                  {{ saving ? '保存中…' : '保存' }}
                </button>
              </div>
            </template>
          </div>

          <div v-if="err" class="form-error">{{ err }}</div>
        </div>
      </aside>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, reactive, onMounted, watch } from 'vue'
import { api } from '../api'
import { X, Plus } from 'lucide-vue-next'

const props = defineProps({ visible: Boolean })
const emit = defineEmits(['update:visible', 'changed'])

const items = ref([])
const loading = ref(false)
const err = ref('')

const creating = ref(false)
const editing = ref(null)  // { id } or null
const showAdv = ref(false)
const saving = ref(false)
const form = reactive({ name: '', slug: '', description: '', sort_order: 0 })

// 记录本次抽屉内是否有任何变更,关闭时统一发信号
const dirty = ref(false)

function close() {
  emit('update:visible', false)
  if (dirty.value) {
    emit('changed')
    dirty.value = false
  }
}

async function reload() {
  loading.value = true; err.value = ''
  try {
    const data = await api.get('/api/driver-types')
    items.value = data.items || []
  } catch (e) {
    err.value = e.message || '加载失败'
  } finally {
    loading.value = false
  }
}

watch(() => props.visible, (v) => {
  if (v) {
    reload()
    creating.value = false
    editing.value = null
    showAdv.value = false
    dirty.value = false
  }
})

function resetForm() {
  form.name = ''; form.slug = ''; form.description = ''; form.sort_order = 0
}
function startCreate() {
  resetForm(); creating.value = true; editing.value = null; showAdv.value = false
}
function startEdit(t) {
  form.name = t.name; form.slug = t.slug
  form.description = t.description || ''; form.sort_order = t.sort_order || 0
  creating.value = false; editing.value = { id: t.id }; showAdv.value = false
}
function cancelEdit() {
  creating.value = false; editing.value = null; showAdv.value = false
  resetForm()
}

async function doCreate() {
  err.value = ''
  if (!form.name.trim()) { err.value = '请填写类型名称'; return }
  if (!form.slug.trim()) { err.value = '请填写 slug'; return }
  saving.value = true
  try {
    await api.post('/api/driver-types', {
      name: form.name.trim(), slug: form.slug.trim(),
      description: form.description.trim() || null,
      sort_order: Number(form.sort_order) || 0,
    })
    dirty.value = true
    cancelEdit()
    await reload()
  } catch (e) { err.value = e.message || '创建失败' }
  finally { saving.value = false }
}

async function doUpdate(t) {
  err.value = ''
  const slugChanged = form.slug.trim() !== t.slug
  const needForce = slugChanged && t.driver_count > 0
  if (needForce) {
    if (!confirm(`确定修改 slug "${t.slug}" → "${form.slug.trim()}"?\n` +
                 `这将重建 ${t.driver_count} 个驱动对应的所有网关指派,\n` +
                 `边缘下次 driver_sync 会卸载旧槽位并以新 slug 重装。`)) {
      return
    }
  }
  const suffix = needForce ? '?force_slug_change=true' : ''
  saving.value = true
  try {
    await api.patch(`/api/driver-types/${t.id}${suffix}`, {
      name: form.name.trim(), slug: form.slug.trim(),
      description: form.description.trim() || null,
      sort_order: Number(form.sort_order) || 0,
    })
    dirty.value = true
    cancelEdit()
    await reload()
  } catch (e) { err.value = e.message || '更新失败' }
  finally { saving.value = false }
}

async function doDelete(t) {
  if (!confirm(`确定删除类型 "${t.name}"?`)) return
  try {
    await api.delete(`/api/driver-types/${t.id}`)
    dirty.value = true
    await reload()
  } catch (e) { err.value = e.message || '删除失败' }
}

onMounted(() => { if (props.visible) reload() })
</script>

<style scoped>
.drawer-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.3);
  backdrop-filter: blur(3px); z-index: 500;
}
.drawer-panel {
  position: fixed; top: 0; right: 0; bottom: 0;
  width: 560px; max-width: 100vw;
  background: var(--white); box-shadow: -2px 0 20px rgba(0,0,0,0.15);
  display: flex; flex-direction: column; z-index: 501;
}
.drawer-wide { width: 560px; }
.drawer-header {
  padding: 16px 20px; border-bottom: 1px solid var(--border-light);
  display: flex; justify-content: space-between; align-items: flex-start; gap: 12px;
  flex-shrink: 0;
}
.drawer-title { font-size: 16px; font-weight: 600; }
.drawer-header .sub { font-size: 12px; color: var(--text-3); margin: 2px 0 0; }
.btn-icon {
  width: 32px; height: 32px; border: none; border-radius: var(--radius-sm);
  background: transparent; color: var(--text-3); cursor: pointer;
  display: flex; align-items: center; justify-content: center; flex-shrink: 0;
}
.btn-icon:hover { background: var(--surface); color: var(--text); }

.drawer-body { flex: 1; overflow-y: auto; padding: 16px 20px; }

.dt-toolbar { margin-bottom: 12px; }

.card {
  border: 1px solid var(--border-light); border-radius: var(--radius-sm);
  margin-bottom: 10px; background: var(--white);
}
.card.card-edit { border-color: var(--accent); background: var(--surface); }
.card-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 10px 14px; border-bottom: 1px solid var(--border-light);
}
.card-title { display: flex; align-items: center; gap: 8px; }
.title-name { font-size: 13px; font-weight: 600; color: var(--text); }
.card-actions { display: flex; gap: 4px; }
.card-body { padding: 12px 14px; display: flex; flex-direction: column; gap: 10px; }
.card-body.compact { gap: 4px; padding: 8px 14px; }
.card-footer {
  padding: 10px 14px; border-top: 1px solid var(--border-light);
  display: flex; justify-content: flex-end; gap: 8px;
}

.row-kv { display: flex; gap: 10px; font-size: 13px; align-items: baseline; }
.row-kv .k { width: 56px; color: var(--text-3); font-size: 12px; flex-shrink: 0; }
.row-kv .v { color: var(--text-2); }

.form-row { display: flex; flex-direction: column; gap: 6px; }
.form-row > label { font-size: 13px; font-weight: 500; color: var(--text-2); }
.ctrl { height: 36px; }
.required { color: var(--danger); }
.hint-sm { font-size: 12px; color: var(--text-3); margin: 0; }
.hint-sm.danger { color: var(--danger); }

.adv-toggle { margin-top: 4px; }
.adv-toggle .action-link { padding: 2px 0; font-size: 12px; color: var(--text-3); }
.adv-box { padding: 10px; background: var(--white); border: 1px dashed var(--border); border-radius: var(--radius-sm); }

.empty { padding: 30px; text-align: center; color: var(--text-3); font-size: 13px; }
.form-error {
  padding: 10px 12px; background: var(--danger-bg); color: var(--danger);
  font-size: 13px; border-radius: var(--radius-sm); margin-top: 12px;
}

.action-link {
  font-size: 13px; color: var(--accent); cursor: pointer;
  padding: 2px 8px; border-radius: 4px;
  background: none; border: none; font-family: var(--font-cn);
}
.action-link:hover:not(:disabled) { background: var(--accent-bg); }
.action-link.danger { color: var(--danger); }
.action-link.danger:hover:not(:disabled) { background: var(--danger-bg); }
.action-link:disabled { color: var(--text-3); cursor: not-allowed; }

.pill {
  display: inline-block; padding: 1px 8px;
  background: var(--surface); color: var(--text-2);
  border-radius: 10px; font-size: 11px;
}
.mono { font-family: var(--font-num); font-size: 12px; color: var(--text-2); }
.num { font-family: var(--font-num); }
.muted { color: var(--text-3); }

.drawer-fade-enter-active,.drawer-fade-leave-active { transition: opacity .18s ease; }
.drawer-fade-enter-from,.drawer-fade-leave-to { opacity: 0; }
.drawer-slide-enter-active,.drawer-slide-leave-active { transition: transform .22s cubic-bezier(.22,.61,.36,1); }
.drawer-slide-enter-from,.drawer-slide-leave-to { transform: translateX(100%); }
</style>

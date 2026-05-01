<!--
  ProductTypeDrawer — 新增 / 编辑产品
  props:
    visible     Boolean  (v-model)
    editing     Object | null   (null = create)
    capDict     Array   capability list from /api/capabilities
    typeOptions Array   device type strings
  emits:
    update:visible, saved
-->
<template>
  <Teleport to="body">
    <Transition name="drawer-fade">
      <div class="drawer-mask" v-if="visible" @click.self="close" />
    </Transition>
    <Transition name="drawer-slide">
      <aside class="drawer-panel" v-if="visible" role="dialog">
        <header class="drawer-header">
          <h3 class="drawer-title">{{ editing ? '编辑产品' : '新增产品' }}</h3>
          <button class="btn-icon" @click="close"><X :size="18" /></button>
        </header>

        <form class="drawer-form" @submit.prevent="handleSave">
          <div class="drawer-body">
          <!-- 设备类型 -->
          <div class="form-row">
            <label>设备类型</label>
            <NfSelect v-model="form.product_type" :options="typeSelectOptions" />
          </div>

          <!-- 产品名称 -->
          <div class="form-row">
            <label>产品名称 <span class="required">*</span></label>
            <input v-model="form.name" class="ctrl-input" placeholder="输入产品名称" />
          </div>

          <!-- 型号 / 品牌 两列 -->
          <div class="form-row-2col">
            <div class="form-row">
              <label>型号</label>
              <input v-model="form.model" class="ctrl-input" placeholder="型号" />
            </div>
            <div class="form-row">
              <label>品牌</label>
              <input v-model="form.brand" class="ctrl-input" placeholder="品牌" />
            </div>
          </div>

          <!-- MN -->
          <div class="form-row">
            <label>MN</label>
            <input v-model="form.mn" class="ctrl-input" placeholder="产品MN号" />
          </div>

          <!-- 频率范围 / 发射功率 两列 -->
          <div class="form-row-2col">
            <div class="form-row">
              <label>频率范围</label>
              <input v-model="form.frequency_range" class="ctrl-input" placeholder="如 150-160 MHz" />
            </div>
            <div class="form-row">
              <label>发射功率</label>
              <input v-model="form.transmit_power" class="ctrl-input" placeholder="如 10W" />
            </div>
          </div>

          <!-- 能力 multi-select chips -->
          <div class="form-row" v-if="capDict && capDict.length">
            <label>能力 (capabilities)</label>
            <div class="cap-groups">
              <div v-for="group in capGroups" :key="group.key" class="cap-group-section">
                <div class="cap-group-label">{{ group.label }}</div>
                <div class="cap-chips-row">
                  <span
                    v-for="cap in group.items"
                    :key="cap.code"
                    class="capability-chip cap-toggle"
                    :class="['cap-group-' + group.key, { 'cap-selected': form.capabilities.includes(cap.code) }]"
                    @click="toggleCap(cap.code)"
                  >{{ cap.name }}</span>
                </div>
              </div>
            </div>
          </div>

          <!-- 产品规格 -->
          <div class="form-row">
            <label>产品规格</label>
            <textarea v-model="form.spec" class="ctrl-textarea" rows="3" placeholder="输入产品规格"></textarea>
          </div>

          <!-- 产品描述 -->
          <div class="form-row">
            <label>产品描述</label>
            <textarea v-model="form.description" class="ctrl-textarea" rows="3" placeholder="输入产品描述"></textarea>
          </div>

          </div><!-- /drawer-body -->

          <!-- error -->
          <div class="form-error" v-if="formError">{{ formError }}</div>

          <!-- footer buttons -->
          <div class="drawer-footer">
            <button type="button" class="ctrl ctrl-ghost" @click="close">取消</button>
            <button type="submit" class="ctrl ctrl-primary" :disabled="saving">
              {{ saving ? '提交中…' : '保存' }}
            </button>
          </div>
        </form>
      </aside>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { X } from 'lucide-vue-next'
import { api } from '../api'
import NfSelect from './NfSelect.vue'

const CAP_GROUP_LABELS = {
  source: '数据来源',
  position: '位置',
  ble: '蓝牙',
  comm: '通信',
  binding: '绑定',
}

const props = defineProps({
  visible:     { type: Boolean, default: false },
  editing:     { type: Object,  default: null },
  capDict:     { type: Array,   default: () => [] },
  typeOptions: { type: Array,   default: () => ['信道机', '近端机', '远端机', '对讲机', '智能座充'] },
})

const emit = defineEmits(['update:visible', 'saved'])

const saving    = ref(false)
const formError = ref('')

const form = ref(emptyForm())

function emptyForm() {
  return {
    product_type:    '信道机',
    name:            '',
    model:           '',
    brand:           '',
    mn:              '',
    frequency_range: '',
    transmit_power:  '',
    spec:            '',
    description:     '',
    capabilities:    [],
  }
}

// sync form when drawer opens
watch(() => props.visible, (v) => {
  if (v) {
    formError.value = ''
    if (props.editing) {
      const p = props.editing
      form.value = {
        product_type:    p.product_type || '信道机',
        name:            p.name || '',
        model:           p.model || '',
        brand:           p.brand || '',
        mn:              p.mn || '',
        frequency_range: p.frequency_range || '',
        transmit_power:  p.transmit_power || '',
        spec:            p.spec || '',
        description:     p.description || '',
        capabilities:    Array.isArray(p.capabilities) ? [...p.capabilities] : [],
      }
    } else {
      form.value = emptyForm()
    }
  }
})

// NfSelect options
const typeSelectOptions = computed(() =>
  props.typeOptions.map(t => ({ value: t, label: t }))
)

// cap groups
const capGroups = computed(() => {
  const order = ['source', 'position', 'ble', 'comm', 'binding']
  return order
    .map(key => ({
      key,
      label: CAP_GROUP_LABELS[key] || key,
      items: props.capDict.filter(c => c.group === key),
    }))
    .filter(g => g.items.length > 0)
})

function toggleCap(code) {
  const idx = form.value.capabilities.indexOf(code)
  if (idx === -1) {
    form.value.capabilities = [...form.value.capabilities, code]
  } else {
    form.value.capabilities = form.value.capabilities.filter(c => c !== code)
  }
}

function close() {
  emit('update:visible', false)
}

async function handleSave() {
  formError.value = ''
  const name = form.value.name.trim()
  if (!name) { formError.value = '请输入产品名称'; return }

  saving.value = true
  try {
    const payload = {
      product_type:    form.value.product_type,
      name,
      model:           form.value.model.trim()           || null,
      brand:           form.value.brand.trim()           || null,
      mn:              form.value.mn.trim()              || null,
      frequency_range: form.value.frequency_range.trim() || null,
      transmit_power:  form.value.transmit_power.trim()  || null,
      spec:            form.value.spec.trim()            || null,
      description:     form.value.description.trim()     || null,
      capabilities:    form.value.capabilities,
    }

    if (props.editing) {
      await api.put(`/api/product-types/${props.editing.id}`, payload)
    } else {
      await api.post('/api/product-types', payload)
    }
    emit('saved')
  } catch (e) {
    formError.value = e.message || '操作失败'
  } finally {
    saving.value = false
  }
}
</script>

<style scoped>
.drawer-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.3);
  backdrop-filter: blur(3px); z-index: 500;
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
  gap: 12px; flex-shrink: 0;
}
.drawer-title { font-size: 16px; font-weight: 600; margin: 0; }
.btn-icon {
  width: 32px; height: 32px; border: none; border-radius: var(--radius-sm);
  background: transparent; color: var(--text-3); cursor: pointer;
  display: flex; align-items: center; justify-content: center; flex-shrink: 0;
}
.btn-icon:hover { background: var(--surface); color: var(--text); }

.drawer-form {
  flex: 1;
  display: flex; flex-direction: column;
  min-height: 0;
}
.drawer-body {
  flex: 1; overflow-y: auto; padding: 20px;
  display: flex; flex-direction: column; gap: 0;
}
.drawer-footer {
  flex-shrink: 0;
  padding: 12px 20px;
  display: flex; justify-content: flex-end; gap: 12px;
  border-top: 1px solid var(--border-light);
  background: var(--white);
}
.form-error { margin: 0 20px 8px; flex-shrink: 0; }

.form-row { margin-bottom: 18px; }
.form-row label {
  display: block; font-size: 13px; font-weight: 500;
  color: var(--text-2); margin-bottom: 6px;
}
.required { color: var(--danger); }

.form-row-2col {
  display: grid; grid-template-columns: 1fr 1fr; gap: 0 16px;
}

.ctrl-input {
  width: 100%; height: 38px; padding: 0 12px;
  border: 1px solid var(--border); border-radius: var(--radius-md);
  background: var(--white); color: var(--text);
  font-size: 13px; font-family: var(--font-cn); outline: none;
  transition: border-color var(--duration) var(--ease);
  box-sizing: border-box;
}
.ctrl-input:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-bg); }

.ctrl-textarea {
  width: 100%; padding: 8px 12px;
  border: 1px solid var(--border); border-radius: var(--radius-md);
  background: var(--white); color: var(--text);
  font-size: 13px; font-family: var(--font-cn); outline: none;
  transition: border-color var(--duration) var(--ease);
  resize: vertical; line-height: 1.5; box-sizing: border-box;
}
.ctrl-textarea:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-bg); }
.ctrl-textarea::placeholder { color: var(--text-3); }

/* cap chips */
.cap-groups { display: flex; flex-direction: column; gap: 10px; }
.cap-group-label {
  font-size: 11px; color: var(--text-3); font-weight: 600;
  margin-bottom: 5px; letter-spacing: 0.3px;
}
.cap-chips-row { display: flex; flex-wrap: wrap; gap: 6px; }
.capability-chip {
  display: inline-flex; align-items: center;
  padding: 4px 10px; border-radius: 12px;
  font-size: 12px; font-weight: 500; line-height: 1.2; white-space: nowrap;
}
.cap-group-source   { background: #f0f0f0; color: #555; }
.cap-group-position { background: #e8f0fe; color: #1a73e8; }
.cap-group-ble      { background: #f3e8fd; color: #8b22d9; }
.cap-group-comm     { background: #e6f4ea; color: #1e8e3e; }
.cap-group-binding  { background: #fef3e2; color: #e07b00; }
.cap-toggle {
  cursor: pointer; border: 1.5px solid transparent;
  transition: all 0.15s ease; user-select: none;
}
.cap-toggle:hover { filter: brightness(0.95); }
.cap-toggle.cap-selected {
  border-color: currentColor;
  box-shadow: 0 0 0 2px rgba(0,0,0,0.08);
  font-weight: 700;
}

.form-error {
  padding: 10px 12px; background: var(--danger-bg); color: var(--danger);
  font-size: 13px; border-radius: var(--radius-sm); margin-bottom: 12px;
}

/* transitions */
.drawer-fade-enter-active, .drawer-fade-leave-active { transition: opacity .18s ease; }
.drawer-fade-enter-from, .drawer-fade-leave-to { opacity: 0; }
.drawer-slide-enter-active, .drawer-slide-leave-active { transition: transform .22s cubic-bezier(.22,.61,.36,1); }
.drawer-slide-enter-from, .drawer-slide-leave-to { transform: translateX(100%); }
</style>

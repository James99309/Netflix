<!--
  DeviceDrawer — 新增 / 编辑设备 (Sprint B.2)
  capability-driven 动态字段:
    - fixed_position  → 楼层 + 室内坐标
    - ble_locator     → major / minor / tx_power / mac
    - voice_talkie    → mac (对讲机)
  props:
    visible            Boolean (v-model)
    editing            Object | null
    capDict            Array
    productTypes       Array (cached, 用于按 device_type 过滤型号)
    floors             Array
    typeOptions        Array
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
          <h3 class="drawer-title">{{ editing ? '编辑设备' : '新增设备' }}</h3>
          <button class="btn-icon" @click="close"><X :size="18" /></button>
        </header>

        <form class="drawer-body" @submit.prevent="handleSave">

          <!-- 基础区 -->
          <section class="sect">
            <div class="sect-title">基础信息</div>

            <div class="form-row">
              <label>设备名称 <span class="required">*</span></label>
              <input v-model="form.name" class="ctrl-input" placeholder="输入设备名称" />
            </div>

            <div class="form-row-2col">
              <div class="form-row">
                <label>设备类型</label>
                <NfSelect v-model="form.type" :options="typeSelectOptions" />
              </div>
              <div class="form-row">
                <label>状态</label>
                <NfSelect v-model="form.status" :options="statusSelectOptions" />
              </div>
            </div>

            <div class="form-row">
              <label>产品型号 <span class="hint">（决定字段集 & 校验规则）</span></label>
              <NfSelect v-model="form.product_type_id" :options="productModelOptions" placeholder="— 请选择 —" />
            </div>

            <!-- 命中产品的能力提示 -->
            <div v-if="caps.length" class="cap-hint">
              <span class="hint-label">该型号能力:</span>
              <span
                v-for="c in caps"
                :key="c"
                class="cap-chip"
                :class="'cap-grp-' + capGroup(c)"
              >{{ capName(c) }}</span>
            </div>

            <!-- Sprint H.1: device_ip 字段 (driver_managed 必填, 网关白名单匹配 key) -->
            <div class="form-row" v-if="hasCap('driver_managed')">
              <label>设备 IP <span class="required">*</span> <span class="hint">(网关白名单匹配, 必填)</span></label>
              <input v-model="form.device_ip" class="ctrl-input" placeholder="如：192.168.2.21" />
            </div>

            <div class="form-row">
              <label>位置描述</label>
              <input v-model="form.location_desc" class="ctrl-input" placeholder="如：公司大楼 · 1层" />
            </div>
          </section>

          <!-- 位置区 (fixed_position) -->
          <section class="sect" v-if="hasCap('fixed_position')">
            <div class="sect-title">室内位置 <span class="sect-cap">fixed_position</span></div>

            <div class="form-row">
              <label>所在楼层</label>
              <NfSelect v-model="form.floor_id" :options="floorOptions" placeholder="— 请选择楼层 —" />
            </div>

            <div class="form-row-2col" v-if="form.floor_id">
              <div class="form-row">
                <label>X (米)</label>
                <input v-model.number="form.indoor_pos_x" type="number" step="0.1" class="ctrl-input" placeholder="0.0" />
              </div>
              <div class="form-row">
                <label>Y (米)</label>
                <input v-model.number="form.indoor_pos_y" type="number" step="0.1" class="ctrl-input" placeholder="0.0" />
              </div>
            </div>
            <div v-if="form.floor_id" class="row-hint">
              提示: 从楼层左下角原点起算的物理米点. 也可保存后用"设备定位"按钮在地图上点选.
            </div>
          </section>

          <!-- 移动定位提示 (mobile_position) -->
          <section class="sect-info" v-if="hasCap('mobile_position')">
            <Info :size="14" />
            <span>该设备能力为 <strong>移动定位 (mobile_position)</strong>, 位置由蓝牙 SDK 实时计算, 无需手填坐标.</span>
          </section>

          <!-- BLE 信标区 (ble_locator) -->
          <section class="sect" v-if="hasCap('ble_locator')">
            <div class="sect-title">BLE 信标 <span class="sect-cap">ble_locator</span></div>

            <div class="form-row-2col">
              <div class="form-row">
                <label>Major <span class="required">*</span></label>
                <input v-model.number="form.major" type="number" min="0" max="65535" class="ctrl-input" placeholder="0~65535" />
              </div>
              <div class="form-row">
                <label>Minor <span class="required">*</span></label>
                <input v-model.number="form.minor" type="number" min="0" max="65535" class="ctrl-input" placeholder="0~65535" />
              </div>
            </div>

            <div class="form-row-2col">
              <div class="form-row">
                <label>RSSI @1m (dBm)</label>
                <input v-model.number="form.tx_power" type="number" class="ctrl-input" placeholder="如 -59" />
              </div>
              <div class="form-row">
                <label>MAC 地址</label>
                <input v-model="form.mac_address" class="ctrl-input" placeholder="aa:bb:cc:dd:ee:ff" />
              </div>
            </div>
          </section>

          <!-- 对讲机 MAC (voice_talkie 但非 ble_locator) -->
          <section class="sect" v-if="hasCap('voice_talkie') && !hasCap('ble_locator')">
            <div class="sect-title">对讲机 MAC <span class="sect-cap">voice_talkie</span></div>
            <div class="form-row">
              <label>MAC 地址</label>
              <input v-model="form.mac_address" class="ctrl-input" placeholder="aa:bb:cc:dd:ee:ff" />
            </div>
          </section>

          <!-- 网关托管标识 (driver_managed, 只读提示) -->
          <section class="sect-info" v-if="hasCap('driver_managed')">
            <Info :size="14" />
            <span>该设备由 <strong>网关驱动管理</strong>. 设备工号 device_code 由系统自动生成 (32 位 uuid), 网关靠 IP + 类型匹配设备身份.</span>
          </section>

          <div class="form-error" v-if="formError">{{ formError }}</div>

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
import { X, Info } from 'lucide-vue-next'
import { api } from '../api'
import NfSelect from './NfSelect.vue'

const props = defineProps({
  visible:      { type: Boolean, default: false },
  editing:      { type: Object,  default: null },
  capDict:      { type: Array,   default: () => [] },
  productTypes: { type: Array,   default: () => [] },
  floors:       { type: Array,   default: () => [] },
  typeOptions:  { type: Array,   default: () => ['信道机', '近端机', '远端机', '对讲机', '蓝牙标签', 'RF天线', '定位天线'] },
  projectId:    { type: [Number, String], default: null },
  // Sprint H.5: 从陌生访问转正预填 (device_ip + type)
  prefill:      { type: Object,  default: null },
})

const emit = defineEmits(['update:visible', 'saved'])

const saving    = ref(false)
const formError = ref('')

const STATUS_OPTIONS = [
  { value: 'online',  label: '在线' },
  { value: 'offline', label: '离线' },
  { value: 'fault',   label: '故障' },
]

const form = ref(emptyForm())

function emptyForm() {
  return {
    name:            '',
    type:            '信道机',
    product_type_id: '',
    status:          'offline',
    location_desc:   '',
    device_ip:       '',
    floor_id:        '',
    indoor_pos_x:    null,
    indoor_pos_y:    null,
    major:           null,
    minor:           null,
    tx_power:        null,
    mac_address:     '',
    source:          'manual_managed',
  }
}

watch(() => props.visible, (v) => {
  if (v) {
    formError.value = ''
    if (props.editing) {
      const d = props.editing
      form.value = {
        name:            d.name || '',
        type:            d.type || '信道机',
        product_type_id: d.product_type_id || '',
        status:          d.status || 'offline',
        location_desc:   d.location_desc || '',
        device_ip:       d.device_ip || '',
        floor_id:        d.floor_id || '',
        indoor_pos_x:    d.indoor_pos_x ?? null,
        indoor_pos_y:    d.indoor_pos_y ?? null,
        major:           d.major ?? null,
        minor:           d.minor ?? null,
        tx_power:        d.tx_power ?? null,
        mac_address:     d.mac_address || '',
      }
    } else {
      form.value = emptyForm()
      // Sprint H.5+H.7: 从陌生访问转正过来的, 预填 device_ip + type + source
      if (props.prefill) {
        if (props.prefill.device_ip) form.value.device_ip = props.prefill.device_ip
        if (props.prefill.type) form.value.type = props.prefill.type
        if (props.prefill.source) form.value.source = props.prefill.source
      }
    }
  }
})

const typeSelectOptions   = computed(() => props.typeOptions.map(t => ({ value: t, label: t })))
const statusSelectOptions = computed(() => STATUS_OPTIONS)

const productModelOptions = computed(() => {
  const filtered = (props.productTypes || []).filter(p => p.product_type === form.value.type)
  return [
    { value: '', label: '— 请选择 —' },
    ...filtered.map(p => ({ value: p.id, label: p.model || p.name })),
  ]
})

const floorOptions = computed(() => [
  { value: '', label: '— 请选择楼层 —' },
  ...(props.floors || []).map(f => ({ value: f.id, label: f.name })),
])

const caps = computed(() => {
  if (!form.value.product_type_id) return []
  const pt = (props.productTypes || []).find(p => p.id === form.value.product_type_id)
  return (pt && Array.isArray(pt.capabilities)) ? pt.capabilities : []
})

function hasCap(c) { return caps.value.includes(c) }
function capName(code) {
  const cap = props.capDict.find(c => c.code === code)
  return cap ? cap.name : code
}
function capGroup(code) {
  const cap = props.capDict.find(c => c.code === code)
  return cap ? cap.group : 'source'
}

// 设备类型变化时, 自动选单一匹配型号
watch(() => form.value.type, () => {
  const filtered = (props.productTypes || []).filter(p => p.product_type === form.value.type)
  if (filtered.length === 1) form.value.product_type_id = filtered[0].id
  else form.value.product_type_id = ''
})

function close() { emit('update:visible', false) }

async function handleSave() {
  formError.value = ''
  const name = form.value.name.trim()
  if (!name) { formError.value = '请输入设备名称'; return }

  // Sprint H.1: driver_managed 设备必须填 IP (网关白名单匹配 key)
  if (hasCap('driver_managed')) {
    const ip = (form.value.device_ip || '').trim()
    if (!ip) {
      formError.value = '该产品为网关托管类, 必须填写设备 IP (用于网关白名单)'
      return
    }
    // 简单 IP 格式校验
    if (!/^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$/.test(ip)) {
      formError.value = `IP 格式不正确: ${ip}`
      return
    }
  }

  saving.value = true
  try {
    const payload = {
      name,
      type:           form.value.type,
      status:         form.value.status,
      location_desc:  form.value.location_desc.trim() || null,
      product_type_id: form.value.product_type_id ? parseInt(form.value.product_type_id) : null,
      device_ip:      (form.value.device_ip || '').trim() || null,
    }
    // Sprint H.1c: 设备必须带 project_id (边缘 JWT 按 project 切片)
    if (props.projectId) {
      payload.project_id = parseInt(props.projectId)
    }
    // Sprint H.7: source 字段 (区分手动新增 / 陌生访问转正)
    if (form.value.source) {
      payload.source = form.value.source
    }

    // 楼层 + 室内坐标 (fixed_position)
    if (hasCap('fixed_position')) {
      if (form.value.floor_id) {
        payload.floor_id = parseInt(form.value.floor_id)
        if (form.value.indoor_pos_x != null && form.value.indoor_pos_y != null) {
          payload.indoorPos = [Number(form.value.indoor_pos_x), Number(form.value.indoor_pos_y)]
        }
      }
    }

    // BLE 字段
    if (hasCap('ble_locator')) {
      payload.major       = form.value.major
      payload.minor       = form.value.minor
      payload.tx_power    = form.value.tx_power
      payload.mac_address = form.value.mac_address.trim() || null
    } else if (hasCap('voice_talkie')) {
      payload.mac_address = form.value.mac_address.trim() || null
    }

    if (props.editing) {
      await api.put(`/api/devices/${props.editing.id}`, payload)
    } else {
      await api.post('/api/devices', payload)
    }
    emit('saved')
    close()
  } catch (e) {
    // Sprint H.5: 409 IP 重复 → 后端会带友好 message
    if (e && e.status === 409) {
      formError.value = e.message || '该项目下此 IP 已存在, 请换 IP'
    } else {
      formError.value = e.message || '操作失败'
    }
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
  width: 540px; max-width: 100vw;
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

.drawer-body {
  flex: 1; overflow-y: auto; padding: 20px;
  display: flex; flex-direction: column; gap: 18px;
}

.sect { display: flex; flex-direction: column; gap: 12px; }
.sect-title {
  font-size: 13px; font-weight: 600; color: var(--text-2);
  border-bottom: 1px dashed var(--border-light); padding-bottom: 6px;
  display: flex; align-items: center; gap: 8px;
}
.sect-cap {
  font-size: 11px; font-weight: 400; color: var(--text-3);
  background: var(--surface); padding: 1px 6px; border-radius: 4px;
  font-family: var(--font-num);
}

.sect-info {
  display: flex; align-items: center; gap: 8px;
  padding: 10px 12px; background: #eff6ff; color: #1e40af;
  border-radius: var(--radius-sm); font-size: 13px;
}

.form-row { display: flex; flex-direction: column; gap: 6px; }
.form-row-2col { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.form-row label {
  font-size: 13px; color: var(--text-2); font-weight: 500;
}
.required { color: #dc2626; font-weight: 700; }
.hint { font-weight: 400; color: var(--text-3); font-size: 12px; }
.row-hint { font-size: 12px; color: var(--text-3); padding: 2px 0; }

.ctrl-input {
  height: 36px; padding: 0 10px;
  border: 1px solid var(--border); border-radius: var(--radius-sm);
  font-size: 14px; outline: none; transition: border-color 0.15s;
  background: var(--white);
}
.ctrl-input:focus { border-color: var(--primary); }

.cap-hint {
  display: flex; flex-wrap: wrap; gap: 4px; align-items: center;
  padding: 8px 10px; background: var(--surface); border-radius: var(--radius-sm);
  font-size: 12px;
}
.hint-label { color: var(--text-3); margin-right: 4px; }
.cap-chip {
  display: inline-block; padding: 1px 6px; border-radius: 8px;
  font-size: 11px; font-weight: 500; line-height: 1.5;
}
.cap-grp-source   { background: #fef3c7; color: #92400e; }
.cap-grp-position { background: #dcfce7; color: #15803d; }
.cap-grp-ble      { background: #dbeafe; color: #1d4ed8; }
.cap-grp-comm     { background: #fce7f3; color: #be185d; }
.cap-grp-binding  { background: #e0e7ff; color: #4338ca; }

.form-error {
  padding: 8px 12px; background: #fee2e2; color: #b91c1c;
  border-radius: var(--radius-sm); font-size: 13px;
}

.drawer-footer {
  margin-top: auto; padding-top: 12px;
  border-top: 1px solid var(--border-light);
  display: flex; justify-content: flex-end; gap: 8px;
}
.ctrl {
  height: 36px; padding: 0 16px; border-radius: var(--radius-sm);
  font-size: 14px; cursor: pointer; border: 1px solid var(--border);
  background: var(--white); color: var(--text);
}
.ctrl-ghost:hover { background: var(--surface); }
.ctrl-primary {
  background: var(--primary); color: var(--white); border-color: var(--primary);
}
.ctrl-primary:disabled { opacity: 0.6; cursor: not-allowed; }

/* transitions */
.drawer-fade-enter-active, .drawer-fade-leave-active { transition: opacity 0.2s; }
.drawer-fade-enter-from, .drawer-fade-leave-to { opacity: 0; }
.drawer-slide-enter-active, .drawer-slide-leave-active { transition: transform 0.25s ease; }
.drawer-slide-enter-from, .drawer-slide-leave-to { transform: translateX(100%); }
</style>

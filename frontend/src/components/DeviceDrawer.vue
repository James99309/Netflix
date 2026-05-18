<!--
  DeviceDrawer — 新增 / 编辑设备 (Sprint B.2)
  capability-driven 动态字段:
    - fixed_position  → 楼层 + 室内坐标
    - ble_beacon      → ble_uuid / major / minor / tx_power / mac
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
          <h3 class="drawer-title">{{ titleText }}</h3>
          <button class="btn-icon" @click="close"><X :size="18" /></button>
        </header>

        <form class="drawer-form" @submit.prevent="handleSave">
          <div class="drawer-body">

          <!-- 基础区 -->
          <section class="sect">
            <div class="sect-title">基础信息</div>

            <div class="form-row">
              <label>设备类型 <span class="required">*</span></label>
              <NfSelect v-model="form.type" :options="typeSelectOptions" placeholder="— 请选择设备类型 —" :disabled="!!editing" />
            </div>

            <div class="form-row">
              <label>产品型号 <span class="required">*</span> <span class="hint">（决定字段集 & 校验规则）</span></label>
              <NfSelect v-model="form.product_type_id" :options="productModelOptions" placeholder="— 请选择 —" :disabled="!!editing" />
            </div>

            <!-- Sprint 0 R2: 系统 + 网关 联动下拉 -->
            <div class="form-row">
              <label>所属系统</label>
              <NfSelect v-model="form.system_id" :options="systemOptions" placeholder="— 请选择系统 —" clearable />
            </div>
            <div class="form-row">
              <label>所属网关</label>
              <NfSelect v-model="form.gateway_id" :options="gatewayOptions" placeholder="— 请选择网关 —" :disabled="!form.system_id" clearable />
              <div v-if="!form.system_id" class="hint">请先选择系统</div>
              <div v-else-if="gatewayOptions.length === 0" class="hint">该系统下暂无网关</div>
            </div>

            <div class="form-row">
              <label>设备别名 <span class="required">*</span> <span class="hint">（项目内唯一, 区分同型号多台设备）</span></label>
              <input v-model="form.name" class="ctrl-input" placeholder="如：1层入口信道机A" :disabled="!!editing" />
            </div>

            <!-- 对讲机 Radio ID (1~65535, 项目内唯一) -->
            <div class="form-row" v-if="form.type === '对讲机'">
              <label>对讲机 ID <span class="required">*</span> <span class="hint">（1~65535, 项目内唯一）</span></label>
              <input v-model.number="form.talkie_id" type="number" min="1" max="65535" step="1"
                     class="ctrl-input mono" placeholder="如 1001" />
            </div>

            <!-- 信道机 Repeater ID (1~65535, 项目内唯一) -->
            <div class="form-row" v-if="form.type === '信道机'">
              <label>中继器 ID <span class="required">*</span> <span class="hint">（1~65535, 项目内唯一）</span></label>
              <input v-model.number="form.repeater_id" type="number" min="1" max="65535" step="1"
                     class="ctrl-input mono" placeholder="如 2001" />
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

            <!-- 远端机: 选择上级近端机 (parent_id) -->
            <div class="form-row" v-if="form.type === '远端机'">
              <label>上级近端机 <span class="required">*</span> <span class="hint">（按近端机别名关联, 项目内）</span></label>
              <NfSelect v-model="form.parent_id" :options="parentNearEndOptions" placeholder="— 请选择上级近端机 —" />
            </div>

            <!-- G-024 N-4: 远端机分批安装提示 (上级近端机已在线时新增需重启驱动) -->
            <div class="form-row hint-remote-restart-row" v-if="form.type === '远端机'">
              <div class="hint-banner">
                ⚠️ 新增远端机后, 如果上级近端机已经在线, 需要在【网关详情】页重启对应驱动才能让新远端机被识别. 建议把同一近端机下的远端机批量录入完毕再做现场安装.
              </div>
            </div>

            <!-- 跨频合路器: 选择上级远端机 (parent_id) — 5.13 加 -->
            <div class="form-row" v-if="isCrossBandCombiner">
              <label>上级远端机 <span class="required">*</span> <span class="hint">（跨频合路器关联到具体远端机, 在二级拓扑显示）</span></label>
              <NfSelect v-model="form.parent_id" :options="parentRemoteOptions" placeholder="— 请选择上级远端机 —" />
            </div>

            <!-- 设备 IP — 天线/信标/远端机 不显示
                 G-024 B-4: 远端机自己没有以太网, 共享上级近端机的 IP, 改为只读提示 -->
            <div class="form-row" v-if="form.type !== '天线' && form.type !== '信标' && form.type !== '远端机'">
              <label>
                设备 IP
                <span v-if="hasCap('driver_managed')" class="required">*</span>
                <span class="hint">{{ hasCap('driver_managed') ? '(网关白名单匹配, 必填)' : '(可选)' }}</span>
              </label>
              <input v-model="form.device_ip" class="ctrl-input" placeholder="如：192.168.2.21" />
            </div>

            <!-- G-024 B-4: 远端机的 IP 字段只读提示 (共享近端机 IP, 驱动按 parent_id 关联) -->
            <div class="form-row" v-if="form.type === '远端机'">
              <label>设备 IP <span class="hint">(自动继承上级近端机, 无需填写)</span></label>
              <div class="ctrl-input-readonly">共享上级近端机的 IP — 驱动按 parent_id 关联</div>
            </div>

            <!-- G-024 N-1: 设备编号 (SBBH) — 近端机/远端机的驱动协议路由 key (出厂烧录) -->
            <!-- G-024 S2.5: 强化提示 — 必须跟驱动协议字节解码后的 devNumber 字面一致.
                 实际坑 (sim 1.0.1): 设备 LCD 显示 0x00, 但驱动协议层字面是 "0" 不是 "00".
                 填错的话 driver codeMap 反查不命中 → 设备永久 OFFLINE. -->
            <div class="form-row" v-if="form.type === '近端机' || form.type === '远端机'">
              <label>
                设备编号 (SBBH) <span class="required">*</span>
                <span class="hint">驱动协议字面值 — <b>不一定等于机身/LCD 显示值</b>. 优先查驱动文档或抓 tcpdump 看上行字节. {{ form.type === '远端机' ? '同一近端机下不能重复' : '近端机间不能重复' }}.</span>
              </label>
              <input v-model="form.device_channel_id" class="ctrl-input mono" placeholder='如 "0" / "00" / "00000001" — 看驱动文档' maxlength="64" />
            </div>

            <!-- 产品规格 + 产品描述: 来自所选产品型号, 只读, 与详情抽屉同源 -->
            <div v-if="selectedProductType" class="pt-info-panel">
              <div class="pt-info-row">
                <span class="pt-info-label">产品规格</span>
                <span class="pt-info-val">{{ selectedProductType.spec || '—' }}</span>
              </div>
              <div class="pt-info-row">
                <span class="pt-info-label">产品描述</span>
                <span class="pt-info-val">{{ selectedProductType.description || '—' }}</span>
              </div>
            </div>
          </section>

          <!-- Sprint 2.4: 位置归属 互斥单选 (室内/室外) — 对讲机不需要 (随人移动) -->
          <section class="sect" v-if="form.type !== '对讲机'">
            <div class="sect-title">位置归属</div>

            <div class="form-row">
              <label>归属类型 <span class="required">*</span></label>
              <div class="loc-mode-radios">
                <label class="loc-mode-radio">
                  <input type="radio" value="indoor" :checked="form.location_mode === 'indoor'"
                         @change="onLocationModeChange('indoor')" />
                  🏢 室内 (区域+楼层)
                </label>
                <label class="loc-mode-radio">
                  <input type="radio" value="outdoor" :checked="form.location_mode === 'outdoor'"
                         @change="onLocationModeChange('outdoor')" />
                  🌍 室外 (GPS 经纬度)
                </label>
              </div>
            </div>

            <!-- 室内字段 -->
            <template v-if="form.location_mode === 'indoor'">
              <div class="form-row">
                <label>区域 <span class="hint">(项目内可选)</span></label>
                <NfSelect v-model="form.area_id" :options="areaOptions" placeholder="— 选择区域 —" clearable />
              </div>

              <div class="form-row">
                <label>楼层 <span class="hint">(选区域后可选)</span></label>
                <NfSelect v-model="form.floor_id" :options="floorOptions" placeholder="— 选择楼层 —" clearable :disabled="!form.area_id" />
              </div>
            </template>

            <!-- 室外字段 -->
            <template v-else>
              <div class="form-row">
                <label>经度 <span class="hint">(可选, 也可到 [室外 GPS] 页拖拽设置)</span></label>
                <input v-model.number="form.position_lng" type="number" step="0.000001" class="ctrl-input mono" placeholder="如 121.473701" />
              </div>
              <div class="form-row">
                <label>纬度 <span class="hint">(可选)</span></label>
                <input v-model.number="form.position_lat" type="number" step="0.000001" class="ctrl-input mono" placeholder="如 31.230416" />
              </div>
            </template>

            <div class="form-row">
              <label>位置描述 <span class="hint">(如 1F 大厅入口)</span></label>
              <input v-model="form.location_desc" class="ctrl-input" placeholder="选填" maxlength="100" />
            </div>

            <div class="form-row">
              <label>序列号 (SN)</label>
              <input v-model="form.sn" class="ctrl-input mono" placeholder="选填" maxlength="64" />
            </div>

            <div v-if="form.floor_id" class="form-row">
              <label>室内坐标</label>
              <div class="loc-coord-hint">
                <Info :size="14" />
                <span v-if="form.indoor_pos_x != null && form.indoor_pos_y != null">
                  当前 X={{ form.indoor_pos_x }}m  Y={{ form.indoor_pos_y }}m · 改坐标到 [楼层标定] 页拖拽
                </span>
                <span v-else>
                  未设置 · 保存后到 [楼层标定] 页拖拽设置
                </span>
              </div>
            </div>
          </section>

          <!-- BLE 信标区 (ble_beacon) -->
          <section class="sect" v-if="hasCap('ble_beacon')">
            <div class="sect-title">BLE 信标 <span class="sect-cap">ble_beacon</span></div>

            <div class="form-row">
              <label>UUID <span class="required">*</span> <span class="hint">(iBeacon 协议 8-4-4-4-12 形式)</span></label>
              <input v-model="form.ble_uuid" class="ctrl-input mono"
                     placeholder="例如: f7826da6-4fa2-4e98-8024-bc5b71e0893e" maxlength="36" />
            </div>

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

          <!-- 网关托管标识 (driver_managed, 只读提示) -->
          <section class="sect-info" v-if="hasCap('driver_managed')">
            <Info :size="14" />
            <span>该设备由 <strong>网关驱动管理</strong>. 设备工号 device_code 由系统自动生成 (32 位 uuid), 网关靠 IP + 类型匹配设备身份.</span>
          </section>

          </div><!-- /drawer-body -->

          <div class="form-error" v-if="formError">{{ formError }}</div>

          <div class="drawer-footer">
            <button type="button" class="dwf-btn dwf-cancel" @click="close">取消</button>
            <button type="submit" class="dwf-btn dwf-confirm" :disabled="saving">
              {{ saving ? '提交中…' : '确定' }}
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
  allDevices:   { type: Array,   default: () => [] },
  floors:       { type: Array,   default: () => [] },
  areas:        { type: Array,   default: () => [] },
  typeOptions:  { type: Array,   default: () => [] },  // H.7+: 已废弃, 改用 productTypes 派生
  projectId:    { type: [Number, String], default: null },
  systems:      { type: Array,   default: () => [] },  // Sprint 0 R2
  gateways:     { type: Array,   default: () => [] },  // Sprint 0 R2
  // Sprint H.5: 从陌生访问转正预填 (device_ip + type)
  prefill:      { type: Object,  default: null },
})

const emit = defineEmits(['update:visible', 'saved'])

const saving    = ref(false)
const formError = ref('')

const titleText = computed(() => {
  if (props.editing) return '编辑设备'
  if (props.prefill && props.prefill.source === 'promoted') return '设备转正'
  return '新增设备'
})

const isPromote = computed(() => !props.editing && props.prefill && props.prefill.source === 'promoted')

const form = ref(emptyForm())

function emptyForm() {
  return {
    name:            '',
    type:            '',
    product_type_id: '',
    location_desc:   '',
    device_ip:       '',
    device_channel_id: '',  // G-024 N-1: 出厂烧录的设备编号 SBBH (驱动协议路由 key, 近端机/远端机用)
    area_id:         '',
    floor_id:        '',
    indoor_pos_x:    null,
    indoor_pos_y:    null,
    sn:              '',
    major:           null,
    minor:           null,
    tx_power:        null,
    mac_address:     '',
    ble_uuid:        '',
    parent_id:       null,
    talkie_id:       null,
    repeater_id:     null,
    source:          'manual_managed',
    location_mode:   'indoor',  // Sprint 2.4: 默认 indoor
    position_lng:    null,
    position_lat:    null,
    // Sprint 0 R2
    system_id:       null,
    gateway_id:      null,
  }
}

watch(() => props.visible, (v) => {
  if (v) {
    formError.value = ''
    if (props.editing) {
      const d = props.editing
      // T5 BugFix: 历史数据 area_id 空 + floor_id 有值 → 反推 area_id from floor.area_id
      // 防 filteredFloors return [] 导致 NfSelect 找不到 option, 楼层框看着空白
      let _effArea = d.area_id ?? ''
      if (!_effArea && d.floor_id) {
        const _f = (props.floors || []).find(ff => ff.id === d.floor_id)
        if (_f && _f.area_id) _effArea = _f.area_id
      }
      form.value = {
        name:            d.name || '',
        type:            d.type || '',
        product_type_id: d.product_type_id || '',
        location_desc:   d.location_desc || '',
        device_ip:       d.device_ip || '',
        device_channel_id: d.device_channel_id || '',  // G-024 N-1
        area_id:         _effArea,
        floor_id:        d.floor_id || '',
        indoor_pos_x:    d.indoor_pos_x ?? null,
        indoor_pos_y:    d.indoor_pos_y ?? null,
        sn:              d.sn || '',
        major:           d.major ?? null,
        minor:           d.minor ?? null,
        tx_power:        d.tx_power ?? null,
        mac_address:     d.mac_address || '',
        ble_uuid:        d.ble_uuid || '',
        parent_id:       d.parent_id ?? null,
        talkie_id:       d.talkie_id ?? null,
        repeater_id:     d.repeater_id ?? null,
        location_mode:   d.location_mode || 'indoor',  // Sprint 2.4: 默认 indoor
        position_lng:    (d.pos && d.pos[0]) || null,
        position_lat:    (d.pos && d.pos[1]) || null,
        // Sprint 0 R2
        system_id:       d.system_id || null,
        gateway_id:      d.gateway_id || null,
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

// T5: area + floor 联动选项
// Sprint 0 R2: 系统 / 网关 下拉 + 联动
const systemOptions = computed(() =>
  (props.systems || []).map(s => ({ value: s.id, label: s.name + (s.spectrum ? ' (' + s.spectrum + ')' : '') }))
)
const gatewayOptions = computed(() => {
  if (!form.value.system_id) return []
  return (props.gateways || [])
    .filter(g => g.system_id === form.value.system_id)
    .map(g => ({ value: g.id, label: g.name }))
})
// 切换系统时清空网关选择 (避免脏数据)
watch(() => form.value.system_id, (newSys, oldSys) => {
  if (newSys !== oldSys) {
    // only clear when not loading initial state
    if (oldSys !== null && oldSys !== undefined) {
      form.value.gateway_id = null
    }
  }
})

const areaOptions = computed(() =>
  (props.areas || []).map(a => ({ value: a.id, label: a.name }))
)
const filteredFloors = computed(() => {
  if (!form.value.area_id) return []
  return (props.floors || []).filter(f => f.area_id === form.value.area_id)
})
const floorOptions = computed(() =>
  filteredFloors.value.map(f => ({ value: f.id, label: f.name }))
)
watch(() => form.value.area_id, () => {
  // 切区域时清空已选楼层 (编辑回显守门: 仅清"无效"floor)
  const cur = form.value.floor_id
  if (cur && !filteredFloors.value.find(f => f.id === cur)) {
    form.value.floor_id = ''
  }
})

// H.7+: 设备类型从产品类型库派生 (distinct product_type), 不再 hardcode
const typeSelectOptions = computed(() => {
  const set = new Set()
  for (const p of (props.productTypes || [])) {
    if (p && p.product_type) set.add(p.product_type)
  }
  return Array.from(set).map(t => ({ value: t, label: t }))
})

const productModelOptions = computed(() => {
  const filtered = (props.productTypes || []).filter(p => p.product_type === form.value.type)
  return [
    { value: '', label: '— 请选择 —' },
    ...filtered.map(p => {
      const m = p.model || ''
      const n = p.name || ''
      // 显示 "型号 · 产品名称"; 空字段时退化为单字段
      const label = m && n ? `${m} · ${n}` : (m || n || '未命名')
      return { value: p.id, label }
    }),
  ]
})

// 远端机选择上级近端机 — 来源 allDevices 中 type='近端机' 的设备
// label 含已关联远端机数量, 让用户避免单近端机过载
const parentNearEndOptions = computed(() => {
  const all = props.allDevices || []
  const childCount = new Map()
  for (const d of all) {
    if (d.type === '远端机' && d.parent_id != null) {
      childCount.set(d.parent_id, (childCount.get(d.parent_id) || 0) + 1)
    }
  }
  // 排除自身 (编辑远端机时不应列入, 但远端机也不可能 type='近端机', 仅做防御)
  const editingId = props.editing ? props.editing.id : null
  return all
    .filter(d => d.type === '近端机' && d.id !== editingId)
    .map(n => ({
      value: n.id,
      label: `${n.name} (已关联 ${childCount.get(n.id) || 0} 台远端机)`,
    }))
})

// 当前选中的产品型号对象 — 驱动产品规格/描述展示
const selectedProductType = computed(() => {
  if (!form.value.product_type_id) return null
  return (props.productTypes || []).find(p => p.id === form.value.product_type_id) || null
})

// 5.13 跨频合路器: 合路器 + sub_type='cross_band'
const isCrossBandCombiner = computed(() =>
  form.value.type === '合路器' && selectedProductType.value?.sub_type === 'cross_band'
)
// 跨频合路器选择上级远端机 — 来源 allDevices type='远端机'
const parentRemoteOptions = computed(() => {
  const all = props.allDevices || []
  const editingId = props.editing ? props.editing.id : null
  return all
    .filter(d => d.type === '远端机' && d.id !== editingId)
    .map(r => ({
      value: r.id,
      label: r.system_id ? r.name : `${r.name} [无系统]`,
    }))
})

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

// 设备类型变化时, 自动选单一匹配型号 (编辑模式不重置—— product_type_id 已从 device 取)
watch(() => form.value.type, () => {
  if (props.editing) return  // I3: 编辑模式初始化时 type 赋值会触发 watch, 此时 product_type_id 已正确赋值, 不再清空
  const filtered = (props.productTypes || []).filter(p => p.product_type === form.value.type)
  if (filtered.length === 1) form.value.product_type_id = filtered[0].id
  else form.value.product_type_id = ''
})

// Sprint 2.4: 切换位置归属时弹确认 (如有反向字段值会被清)
function onLocationModeChange(newMode) {
  if (form.value.location_mode === newMode) return
  // 检查反向字段是否有值
  let warning = ''
  if (newMode === 'outdoor') {
    if (form.value.area_id || form.value.floor_id || form.value.indoor_pos_x != null) {
      warning = '切换到室外将清除已设置的区域/楼层/室内坐标. 确定切换吗?'
    }
  } else {
    if (form.value.position_lng != null || form.value.position_lat != null) {
      warning = '切换到室内将清除已设置的 GPS 经纬度. 确定切换吗?'
    }
  }
  if (warning && !window.confirm(warning + '\n\n切换后请重新标定位置.')) return
  form.value.location_mode = newMode
  // 清反向字段
  if (newMode === 'indoor') {
    form.value.position_lng = null
    form.value.position_lat = null
  } else {
    form.value.area_id = ''
    form.value.floor_id = ''
    form.value.indoor_pos_x = null
    form.value.indoor_pos_y = null
  }
}

function close() { emit('update:visible', false) }

async function handleSave() {
  formError.value = ''
  if (!form.value.type) { formError.value = '请选择设备类型'; return }
  if (!form.value.product_type_id) { formError.value = '请选择产品型号'; return }
  const name = form.value.name.trim()
  if (!name) { formError.value = '请输入设备别名'; return }
  // 远端机必填上级近端机 (业务约束: 远端机挂载在某台近端机下)
  if (form.value.type === '远端机' && !form.value.parent_id) {
    formError.value = '请选择上级近端机'; return
  }
  // 5.13 跨频合路器必填上级远端机 (二级拓扑显示用)
  if (isCrossBandCombiner.value && !form.value.parent_id) {
    formError.value = '请为跨频合路器选择上级远端机'; return
  }
  // 对讲机必填 talkie_id, 范围 1~65535, 项目内查重
  if (form.value.type === '对讲机') {
    const tid = form.value.talkie_id
    if (tid == null || tid === '') { formError.value = '请输入对讲机 ID'; return }
    const n = Number(tid)
    if (!Number.isInteger(n) || n < 1 || n > 65535) {
      formError.value = '对讲机 ID 必须为 [1, 65535] 整数'; return
    }
    const editingId = props.editing ? props.editing.id : null
    const dup = (props.allDevices || []).find(d => d.id !== editingId && d.talkie_id != null && Number(d.talkie_id) === n)
    if (dup) { formError.value = `对讲机 ID ${n} 已被设备「${dup.name}」占用`; return }
    form.value.talkie_id = n  // normalize
  }
  // 信道机必填 repeater_id, 范围 1~65535, 项目内查重
  if (form.value.type === '信道机') {
    const rid = form.value.repeater_id
    if (rid == null || rid === '') { formError.value = '请输入中继器 ID'; return }
    const n = Number(rid)
    if (!Number.isInteger(n) || n < 1 || n > 65535) {
      formError.value = '中继器 ID 必须为 [1, 65535] 整数'; return
    }
    const editingId = props.editing ? props.editing.id : null
    const dup = (props.allDevices || []).find(d => d.id !== editingId && d.repeater_id != null && Number(d.repeater_id) === n)
    if (dup) { formError.value = `中继器 ID ${n} 已被设备「${dup.name}」占用`; return }
    form.value.repeater_id = n
  }
  if (hasCap('ble_beacon')) {
    const u = (form.value.ble_uuid || '').trim()
    if (!u) { formError.value = '请输入 BLE 信标 UUID'; return }
    if (!/^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$/.test(u)) {
      formError.value = 'UUID 格式不正确, 应为 8-4-4-4-12 (如 f7826da6-4fa2-4e98-8024-bc5b71e0893e)'
      return
    }
  }

  // Sprint H.1: driver_managed 设备必须填 IP (网关白名单匹配 key)
  // G-024 B-4: 远端机自己没有以太网, 共享上级近端机的 IP, 跳过 IP 强校验
  if (hasCap('driver_managed') && form.value.type !== '远端机') {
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

  // G-024 N-1: 设备编号 (SBBH) 校验 — 近端机/远端机的驱动协议路由 key
  if (form.value.type === '近端机' || form.value.type === '远端机') {
    const sbbh = (form.value.device_channel_id || '').trim()
    if (!sbbh) {
      formError.value = '请输入设备编号 (SBBH), 这是驱动协议路由 key (出厂烧录值)'
      return
    }
    const editingId = props.editing ? props.editing.id : null
    if (form.value.type === '远端机') {
      // 同一 parent_id (上级近端机) 下不能重复
      const dup = (props.allDevices || []).find(d =>
        d.id !== editingId &&
        d.type === '远端机' &&
        d.parent_id != null && d.parent_id === form.value.parent_id &&
        ((d.device_channel_id || '').trim() === sbbh)
      )
      if (dup) {
        formError.value = `设备编号 "${sbbh}" 已被同近端机下设备「${dup.name}」占用`
        return
      }
    } else {
      // 近端机: 跨近端机不能重复 (同 type)
      const dup = (props.allDevices || []).find(d =>
        d.id !== editingId &&
        d.type === '近端机' &&
        ((d.device_channel_id || '').trim() === sbbh)
      )
      if (dup) {
        formError.value = `设备编号 "${sbbh}" 已被近端机「${dup.name}」占用`
        return
      }
    }
  }

  saving.value = true
  try {
    const payload = {
      name,
      type:           form.value.type,
      location_desc:  form.value.location_desc.trim() || null,
      product_type_id: form.value.product_type_id ? parseInt(form.value.product_type_id) : null,
      // G-024 B-4: 远端机 device_ip 留空 (共享上级近端机 IP, 让 uq_proj_ip partial unique 不触发)
      device_ip:      form.value.type === '远端机' ? null : ((form.value.device_ip || '').trim() || null),
      location_mode:  form.value.location_mode || 'indoor',  // Sprint 2.4
    }
    // G-024 N-1: 近端机/远端机的设备编号 (SBBH) → device_channel_id
    if (form.value.type === '近端机' || form.value.type === '远端机') {
      payload.device_channel_id = (form.value.device_channel_id || '').trim() || null
    }
    // 室外 mode 带 GPS (如填了)
    if (form.value.location_mode === 'outdoor') {
      const lng = form.value.position_lng
      const lat = form.value.position_lat
      if (lng != null && lat != null) {
        payload.pos = [lng, lat]
      }
    }
    // Sprint H.1c: 设备必须带 project_id (边缘 JWT 按 project 切片)
    if (props.projectId) {
      payload.project_id = parseInt(props.projectId)
    }
    // Sprint 0 R2: 系统 + 网关
    payload.system_id = form.value.system_id || null
    payload.gateway_id = form.value.gateway_id || null
    // Sprint H.7: source 字段 (区分手动新增 / 陌生访问转正)
    if (form.value.source) {
      payload.source = form.value.source
    }
    // H.7+: 远端机父级关联
    if (form.value.type === '远端机') {
      payload.parent_id = form.value.parent_id || null
    }
    // 5.13: 跨频合路器父级关联 (远端机)
    if (isCrossBandCombiner.value) {
      payload.parent_id = form.value.parent_id || null
    }
    // 对讲机 Radio ID
    if (form.value.type === '对讲机') {
      payload.talkie_id = form.value.talkie_id
    }
    // 信道机 Repeater ID
    if (form.value.type === '信道机') {
      payload.repeater_id = form.value.repeater_id
    }

    // T5: area_id + sn (全类型可选)
    if (form.value.area_id) {
      payload.area_id = parseInt(form.value.area_id)
    }
    if (form.value.sn && form.value.sn.trim()) {
      payload.sn = form.value.sn.trim()
    }

    // T5: floor_id (capability 解耦 — 全类型如 driver_managed/ble_beacon 均可绑楼层)
    // indoor_pos_x/y 不再由 modal 提交, 由 T11 楼层标定页拖拽 PUT
    if (form.value.floor_id) {
      payload.floor_id = parseInt(form.value.floor_id)
    }

    // BLE 字段 (ble_beacon)
    if (hasCap('ble_beacon')) {
      payload.major       = form.value.major
      payload.minor       = form.value.minor
      // H.7+: RSSI 默认 -56 (通用 iBeacon 1m 标定经验值)
      payload.tx_power    = Number.isFinite(form.value.tx_power) ? form.value.tx_power : -56
      payload.mac_address = form.value.mac_address.trim() || null
      payload.ble_uuid    = (form.value.ble_uuid || '').trim() || null
    }

    if (props.editing) {
      await api.put(`/api/devices/${props.editing.id}`, payload)
    } else {
      await api.post('/api/devices', payload)
    }
    emit('saved')
    close()
  } catch (e) {
    // 409 ip_conflict (编辑时新 IP 被其他设备占用) → 提供互换选项
    if (e && e.status === 409 && e.data && e.data.error === 'ip_conflict' && props.editing) {
      const cd = e.data.conflict_device
      const ok = confirm(
        `IP ${form.value.device_ip} 当前属于设备「${cd.name}」
是否互换两台设备的 IP？`
      )
      if (ok) {
        try {
          await api.post('/api/devices/swap-ips', {
            device_a_id: props.editing.id,
            device_b_id: cd.id,
          })
          emit('saved')
          close()
        } catch (swapErr) {
          formError.value = swapErr.message || 'IP 互换失败'
        }
      }
    } else if (e && e.status === 409 && e.data && e.data.error === 'alias_conflict') {
      formError.value = e.data.message || '该项目下已存在同名设备别名, 请改用其它别名'
    } else if (e && e.status === 409) {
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

.drawer-form {
  flex: 1;
  display: flex; flex-direction: column;
  min-height: 0;  /* 允许内部 flex 子元素 overflow */
}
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
.ctrl-input:disabled,
.ctrl-input[disabled] {
  background: #f3f4f6;
  color: #9ca3af;
  cursor: not-allowed;
  border-color: #e5e7eb;
}
.ctrl-input:disabled:hover,
.ctrl-input[disabled]:hover { border-color: #e5e7eb; }
textarea.ctrl-input:disabled { resize: none; }

/* G-024 B-4: 远端机 IP 字段只读提示框 (跟 ctrl-input 视觉一致但不可输入) */
.ctrl-input-readonly {
  height: 36px;
  padding: 0 10px;
  display: flex;
  align-items: center;
  border: 1px dashed var(--border);
  border-radius: var(--radius-sm);
  font-size: 13px;
  color: var(--text-3);
  background: #f9fafb;
}

/* G-024 N-4: 远端机分批安装的橙色提示横幅 */
.hint-remote-restart-row .hint-banner {
  padding: 8px 12px;
  background: #fff7ed;
  border: 1px solid #fdba74;
  border-radius: var(--radius-sm);
  color: #9a3412;
  font-size: 12px;
  line-height: 1.6;
}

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
  flex-shrink: 0;
  padding: 12px 20px;
  border-top: 1px solid #e5e7eb;
  display: flex; justify-content: flex-end; gap: 8px;
  background: #ffffff;
}
/* Sprint H.7 fix: 专属按钮 (避免 var(--primary) 未定义导致透明) */
.dwf-btn {
  height: 36px; min-width: 88px; padding: 0 20px;
  border-radius: 6px; font-size: 14px; line-height: 1; cursor: pointer;
  font-family: inherit;
  display: inline-flex; align-items: center; justify-content: center; gap: 6px;
  border: 1px solid;
  transition: all 0.15s ease;
}
.dwf-cancel {
  background: #ffffff; color: #1f2937; border-color: #d1d5db;
}
.dwf-cancel:hover { background: #f3f4f6; }
.dwf-confirm {
  background: #1f2937; color: #ffffff; border-color: #1f2937;
}
.dwf-confirm:hover:not(:disabled) { background: #374151; border-color: #374151; }
.dwf-confirm:disabled { opacity: 0.5; cursor: not-allowed; }
.form-error {
  margin: 0 20px 8px;
  flex-shrink: 0;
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
/* 设置位置占位链接按钮 */
.pt-info-panel {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 10px 12px;
  display: flex; flex-direction: column; gap: 6px;
}
.pt-info-row { display: flex; gap: 12px; align-items: flex-start; }
.pt-info-label {
  flex: 0 0 70px;
  font-size: 12px; color: #64748b; font-weight: 500;
  padding-top: 1px;
}
.pt-info-val {
  flex: 1; font-size: 13px; color: #1f2937;
  word-break: break-all; line-height: 1.5;
  white-space: pre-wrap;
}
.loc-coord-hint {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  padding: 8px 10px;
  background: #f0f9ff;
  border: 1px solid #bae6fd;
  border-radius: 6px;
  font-size: 12px;
  line-height: 1.5;
  color: #0369a1;
}
.loc-coord-hint :deep(svg) { flex: 0 0 auto; margin-top: 2px; }
.mono { font-family: 'JetBrains Mono', Consolas, Monaco, 'SF Mono', monospace; font-size: 12px; }

/* Sprint 2.4: 位置归属 互斥单选 */
.loc-mode-radios {
  display: flex;
  gap: 16px;
  padding: 6px 0;
}
.loc-mode-radio {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  padding: 6px 12px;
  border: 1px solid var(--border, #ddd);
  border-radius: 4px;
  background: var(--white, #fff);
  font-size: 13px;
  transition: all 0.15s;
}
.loc-mode-radio:hover {
  border-color: var(--primary, #d97757);
}
.loc-mode-radio input[type="radio"] {
  cursor: pointer;
}
.loc-mode-radio input[type="radio"]:checked + * {
  color: var(--primary, #d97757);
}
</style>
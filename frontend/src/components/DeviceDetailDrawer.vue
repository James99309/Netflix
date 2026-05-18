<template>
  <Teleport to="body">
    <Transition name="drawer-fade">
      <div class="drawer-mask" v-if="visible" @click.self="handleClose"></div>
    </Transition>
    <Transition name="drawer-slide">
      <aside class="drawer-panel" v-if="visible" role="dialog" aria-label="设备详情">
        <header class="drawer-header">
          <div class="drawer-title-wrap">
            <h3 class="drawer-title">{{ device?.name || '设备详情' }}</h3>
            <span v-if="device" class="status-badge" :class="device.status">
              {{ STATUS_LABELS[device.status] || device.status }}
            </span>
          </div>
          <div class="drawer-header-actions">
            <button class="btn-icon" @click="refreshAll" :disabled="loading" aria-label="刷新" title="刷新所有数据">
              <RefreshCw :size="16" :class="{ spinning: loading }" />
            </button>
            <button class="btn-icon" @click="handleClose" aria-label="关闭">
              <X :size="18" />
            </button>
          </div>
        </header>

        <div class="drawer-body-wrap">
          <NfTabs v-model="activeTab" :tabs="tabList">
            <!-- ==================== Tab 1: 设备信息 ==================== -->
            <template #device>
              <div class="tab-scroll" v-if="device">
                <section class="detail-section">
                  <h4 class="section-title">基本信息</h4>
                  <dl class="detail-grid">
                    <div class="detail-item">
                      <dt>设备名称</dt>
                      <dd>{{ device.name || '—' }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>设备类型</dt>
                      <dd>{{ device.type || '—' }}</dd>
                    </div>
                    <div class="detail-item" v-if="device.type === '对讲机'">
                      <dt>对讲机 ID</dt>
                      <dd class="mono">{{ device.talkie_id ?? '—' }}</dd>
                    </div>
                    <div class="detail-item" v-if="device.type === '信道机'">
                      <dt>中继器 ID</dt>
                      <dd class="mono">{{ device.repeater_id ?? '—' }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>产品型号</dt>
                      <dd>{{ device.product_model || '—' }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>品牌</dt>
                      <dd>{{ device.product_brand || '—' }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>产品名称</dt>
                      <dd>{{ device.product_name || '—' }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>在线状态</dt>
                      <dd>
                        <span class="status-badge" :class="device.status">
                          {{ STATUS_LABELS[device.status] || device.status }}
                        </span>
                      </dd>
                    </div>
                    <div class="detail-item detail-item-wide">
                      <dt>产品规格</dt>
                      <dd class="pre-line">{{ productTypeInfo?.spec || '—' }}</dd>
                    </div>
                    <div class="detail-item detail-item-wide">
                      <dt>产品描述</dt>
                      <dd class="pre-line">{{ productTypeInfo?.description || '—' }}</dd>
                    </div>
                  </dl>
                </section>

                <section class="detail-section">
                  <h4 class="section-title">
                    位置信息
                    <span class="loc-mode-badge" :class="'mode-' + (device.location_mode || 'indoor')">
                      {{ (device.location_mode || 'indoor') === 'indoor' ? '🏢 室内' : '🌍 室外' }}
                    </span>
                  </h4>
                  <dl class="detail-grid">
                    <div class="detail-item detail-item-wide">
                      <dt>位置描述</dt>
                      <dd>{{ device.location_desc || '—' }}</dd>
                    </div>
                    <!-- 室内字段 -->
                    <template v-if="(device.location_mode || 'indoor') === 'indoor'">
                      <div class="detail-item">
                        <dt>所在区域</dt>
                        <dd>{{ areaName || '—' }}</dd>
                      </div>
                      <div class="detail-item">
                        <dt>所在楼层</dt>
                        <dd>{{ floorName || '—' }}</dd>
                      </div>
                      <div class="detail-item" v-if="device.indoorPos">
                        <dt>室内坐标</dt>
                        <dd class="mono">{{ device.indoorPos[0].toFixed(1) }}m, {{ device.indoorPos[1].toFixed(1) }}m</dd>
                      </div>
                    </template>
                    <!-- 室外字段 -->
                    <template v-else>
                      <div class="detail-item">
                        <dt>经度</dt>
                        <dd class="mono">{{ formatCoord(device.pos?.[0]) }}</dd>
                      </div>
                      <div class="detail-item">
                        <dt>纬度</dt>
                        <dd class="mono">{{ formatCoord(device.pos?.[1]) }}</dd>
                      </div>
                    </template>
                    <div class="detail-item" v-if="device.address">
                      <dt>详细地址</dt>
                      <dd>{{ device.address }}</dd>
                    </div>
                  </dl>
                </section>

                <section class="detail-section" v-if="hasCap('ble_beacon')">
                  <h4 class="section-title">BLE 信标信息</h4>
                  <dl class="detail-grid">
                    <div class="detail-item detail-item-wide">
                      <dt>UUID</dt>
                      <dd class="mono">{{ device.ble_uuid || '—' }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>Major</dt>
                      <dd class="mono">{{ device.major ?? '—' }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>Minor</dt>
                      <dd class="mono">{{ device.minor ?? '—' }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>RSSI @1m (dBm)</dt>
                      <dd class="mono">{{ device.tx_power ?? '—' }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>MAC 地址</dt>
                      <dd class="mono">{{ device.mac_address || '—' }}</dd>
                    </div>
                  </dl>
                </section>

                <section class="detail-section" v-if="hasCap('driver_managed') && hasNetworkInfo">
                  <h4 class="section-title">网络与编码</h4>
                  <dl class="detail-grid">
                    <div class="detail-item" v-if="device.sn">
                      <dt>序列号 (SN)</dt>
                      <dd class="mono">{{ device.sn }}</dd>
                    </div>
                    <div class="detail-item" v-if="device.device_code">
                      <dt>设备编码</dt>
                      <dd class="mono">{{ device.device_code }}</dd>
                    </div>
                    <div class="detail-item" v-if="device.device_ip && device.type !== '天线' && device.type !== '信标'">
                      <dt>IP 地址</dt>
                      <dd class="mono">{{ device.device_ip }}</dd>
                    </div>
                    <div class="detail-item" v-if="device.device_port">
                      <dt>端口</dt>
                      <dd class="mono">{{ device.device_port }}</dd>
                    </div>
                    <div class="detail-item" v-if="device.tag">
                      <dt>标签</dt>
                      <dd>{{ device.tag }}</dd>
                    </div>
                  </dl>
                </section>

                <section class="detail-section" v-if="device.cabinet_no || device.cabinet_sub_no">
                  <h4 class="section-title">充电柜信息</h4>
                  <dl class="detail-grid">
                    <div class="detail-item" v-if="device.cabinet_no">
                      <dt>柜编号</dt>
                      <dd class="mono">{{ device.cabinet_no }}</dd>
                    </div>
                    <div class="detail-item" v-if="device.cabinet_sub_no">
                      <dt>子编号</dt>
                      <dd class="mono">{{ device.cabinet_sub_no }}</dd>
                    </div>
                  </dl>
                </section>

                <section class="detail-section">
                  <h4 class="section-title">其他信息</h4>
                  <dl class="detail-grid">
                    <div class="detail-item" v-if="systemName">
                      <dt>所属系统</dt>
                      <dd>{{ systemName }}</dd>
                    </div>
                    <div class="detail-item" v-if="gatewayName">
                      <dt>所属网关</dt>
                      <dd>{{ gatewayName }}</dd>
                    </div>
                    <div class="detail-item" v-if="device.active_time">
                      <dt>激活时间</dt>
                      <dd>{{ formatTimestamp(device.active_time) }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>最后活动</dt>
                      <dd>{{ device.last_seen_at ? formatISO(device.last_seen_at) : '从未上报' }}</dd>
                    </div>
                  </dl>
                </section>
              </div>
            </template>

            <!-- ==================== Tab 2: 驱动基本信息 ==================== -->
            <template #driver>
              <div class="tab-scroll">
                <!-- 顶部状态条: active_target 状态非 running 时提醒 -->
                <div v-if="driverInfo?.active_target?.status === 'stopped'"
                     class="dict-banner warning">
                  ⚠️ 驱动已停止，参数值可能未实时更新
                </div>
                <div v-else-if="driverInfo?.active_target?.status === 'failed'"
                     class="dict-banner error">
                  ⚠️ 驱动启动失败：{{ driverInfo?.active_target?.last_error || '原因未知' }}
                </div>
                <div v-else-if="driverInfo?.dict_source === 'fallback_product_type'"
                     class="dict-banner info">
                  ℹ️ 字典来自产品库手动绑定，未匹配到该网关的激活驱动
                </div>

                <div class="empty-inline" v-if="!driverInfo?.driver">
                  <p v-if="loading">加载中…</p>
                  <p v-else-if="driverInfo?.dict_source_reason === 'device_no_gateway'">
                    设备未绑定网关，请先在设备管理中分配网关
                  </p>
                  <p v-else-if="driverInfo?.dict_source_reason === 'no_product_type'">
                    设备未设置产品类型
                  </p>
                  <p v-else-if="driverInfo?.dict_source_reason === 'no_active_target'">
                    该网关未激活「{{ driverInfo?.matched_model || device?.product_model || '?' }}」类型的驱动
                  </p>
                  <p v-else-if="driverInfo?.dict_source_reason === 'not_driver_managed'">
                    该设备通过手动方式管理，无驱动字典
                  </p>
                  <p v-else>未匹配到驱动。设备型号「{{ driverInfo?.matched_model || device?.product_model || '未知' }}」未在任何驱动的支持机型列表中。</p>
                </div>
                <section v-else class="detail-section">
                  <dl class="detail-grid">
                    <div class="detail-item">
                      <dt>驱动名称</dt>
                      <dd>{{ driverInfo.driver.xml_name || driverInfo.driver.name }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>驱动代号 (code)</dt>
                      <dd class="mono">{{ driverInfo.driver.xml_code || '—' }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>UniqueKey</dt>
                      <dd class="mono">{{ driverInfo.driver.unique_key || '—' }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>版本</dt>
                      <dd class="mono">{{ driverInfo.driver.driver_version || driverInfo.driver.version }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>驱动类型</dt>
                      <dd class="mono">{{ driverInfo.driver.drive_type || '—' }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>端口</dt>
                      <dd class="mono">{{ driverInfo.driver.xml_port || driverInfo.driver.spring_port || '—' }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>Spring Port</dt>
                      <dd class="mono">{{ driverInfo.driver.spring_port || '—' }}</dd>
                    </div>
                    <div class="detail-item">
                      <dt>Application Name</dt>
                      <dd class="mono">{{ driverInfo.driver.application_name || '—' }}</dd>
                    </div>
                    <div class="detail-item detail-item-wide">
                      <dt>描述</dt>
                      <dd>{{ driverInfo.driver.xml_description || driverInfo.driver.description || '—' }}</dd>
                    </div>
                    <div class="detail-item detail-item-wide">
                      <dt>支持机型</dt>
                      <dd>
                        <span v-for="m in driverInfo.driver.device_models" :key="m" class="model-chip">{{ m }}</span>
                        <span v-if="!driverInfo.driver.device_models?.length">—</span>
                      </dd>
                    </div>
                  </dl>
                </section>
              </div>
            </template>

            <!-- ==================== Tab 3: 设备参数 ==================== -->
            <template #params>
              <div class="tab-scroll">
                <!-- 顶部状态条复用驱动 tab 的状态提示 -->
                <div v-if="driverInfo?.active_target?.status === 'stopped'"
                     class="dict-banner warning">
                  ⚠️ 驱动已停止，参数值可能未实时更新
                </div>
                <div v-else-if="driverInfo?.active_target?.status === 'failed'"
                     class="dict-banner error">
                  ⚠️ 驱动启动失败
                </div>

                <div class="empty-inline" v-if="!driverInfo?.params?.length">
                  <p v-if="loading">加载中…</p>
                  <p v-else-if="driverInfo?.dict_source_reason === 'no_active_target'">
                    该网关未激活对应驱动，无参数字典
                  </p>
                  <p v-else-if="driverInfo?.dict_source_reason === 'device_no_gateway'">
                    设备未绑定网关
                  </p>
                  <p v-else-if="driverInfo?.dict_source_reason === 'not_driver_managed'">
                    该设备通过手动方式管理，无参数字典
                  </p>
                  <p v-else>无参数定义（未匹配到驱动或该驱动未定义参数）</p>
                </div>
                <!-- G-019.5: 按 data_class 分块 (telemetry → config → 其他); 空 group 不渲染 -->
                <template v-else>
                  <section v-for="g in paramGroups" :key="g.key" class="param-group">
                    <h4 class="param-group-title">
                      <span class="param-group-icon">{{ g.icon }}</span>
                      {{ g.label }}
                      <span class="param-group-count">({{ g.items.length }})</span>
                    </h4>
                    <div class="param-table">
                      <div class="param-head">
                        <span>参数名</span>
                        <span>参数码</span>
                        <span>当前值</span>
                        <span>单位</span>
                        <span style="text-align:right">读写</span>
                      </div>
                      <div v-for="p in g.items" :key="p.param_code" class="param-row">
                        <div class="param-cell name">{{ p.param_name || '—' }}</div>
                        <div class="param-cell mono code">{{ p.param_code }}</div>
                        <div class="param-cell mono value" :title="p.value_updated_at ? `更新于 ${formatISO(p.value_updated_at)}` : '未上报'">
                          <span v-if="p.current_value != null" class="value-has">{{ p.current_value }}</span>
                          <span v-else class="value-none">—</span>
                        </div>
                        <div class="param-cell unit">{{ p.unit || '—' }}</div>
                        <div class="param-cell rw" style="display:flex;align-items:center;gap:6px;justify-content:flex-end">
                          <!-- G-024 Fix C: RW 参数加 "下发" 按钮, 调 PATCH /api/devices/<id>/params -->
                          <button v-if="p.power_rw === 'RW'"
                                  class="btn-mini-edit"
                                  :disabled="writingParam"
                                  @click="onWriteParam(p)"
                                  :title="`下发新值到设备 (当前 ${p.current_value ?? '未上报'})`">
                            下发
                          </button>
                          <span class="rw-badge" :class="p.power_rw === 'RW' ? 'writable' : 'readonly'">
                            {{ p.power_rw || 'R' }}
                          </span>
                        </div>
                      </div>
                    </div>
                  </section>
                </template>
              </div>
            </template>

            <!-- ==================== Tab 4: 告警 ==================== -->
            <template #alarms>
              <div class="tab-scroll">
                <section class="detail-section">
                  <h4 class="section-title">当前告警状态</h4>
                  <div class="empty-inline" v-if="!driverInfo?.alarms?.length">
                    <p v-if="loading">加载中…</p>
                    <p v-else>该设备所属驱动未定义告警类型</p>
                  </div>
                  <div v-else class="alarm-status-list">
                    <div v-for="a in driverInfo.alarms" :key="a.code" class="alarm-status-row">
                      <span class="alarm-name">{{ a.name }}</span>
                      <span class="alarm-code mono">{{ a.code }}</span>
                      <span class="alarm-state" :class="alarmStateClass(a.code)">
                        {{ alarmStateLabel(a.code) }}
                      </span>
                    </div>
                  </div>
                </section>

                <section class="detail-section">
                  <div class="section-title-row">
                    <h4 class="section-title">历史告警</h4>
                    <div class="range-switch">
                      <button v-for="r in ALARM_RANGES" :key="r.key"
                              :class="['range-btn', { active: alarmRange === r.key }]"
                              @click="alarmRange = r.key">
                        {{ r.label }}
                      </button>
                    </div>
                  </div>
                  <div class="empty-inline" v-if="!alarmHistory.length">
                    <p v-if="loading">加载中…</p>
                    <p v-else>所选时段内无告警记录</p>
                  </div>
                  <div v-else class="alarm-hist-list">
                    <div v-for="h in alarmHistory" :key="h.id" class="alarm-hist-row">
                      <span class="alarm-hist-time mono">{{ formatISO(h.created_at) }}</span>
                      <span class="alarm-hist-name">{{ h.alarm_name || h.alarm_type }}</span>
                      <span class="alarm-hist-status" :class="'hist-' + h.status">
                        {{ ALARM_HIST_STATUS[h.status] || h.status }}
                      </span>
                    </div>
                  </div>
                </section>
              </div>
            </template>
          </NfTabs>
        </div>

        <footer class="drawer-footer">
          <button class="btn-secondary" @click="handleClose">关闭</button>
          <button class="btn-primary" @click="handleEdit" v-if="device">
            <Edit2 :size="14" />
            编辑信息
          </button>
        </footer>
      </aside>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { X, Edit2, RefreshCw } from 'lucide-vue-next'
import { api } from '../api'
import NfTabs from './NfTabs.vue'

const STATUS_LABELS = { online: '在线', offline: '离线', alert: '告警' }
const ALARM_HIST_STATUS = { pending: '待处理', processing: '处理中', handled: '已处理' }
const ALARM_RANGES = [
  { key: '1h', label: '1 小时', seconds: 3600 },
  { key: '24h', label: '24 小时', seconds: 86400 },
  { key: '7d', label: '7 天', seconds: 604800 },
  { key: 'all', label: '全部', seconds: null },
]

const props = defineProps({
  visible: { type: Boolean, default: false },
  device: { type: Object, default: null },
  areas: { type: Array, default: () => [] },
  systems: { type: Array, default: () => [] },
  gateways: { type: Array, default: () => [] },  // Sprint 0 R2
  productTypes: { type: Array, default: () => [] },
})

// 当前设备绑定的产品型号 (用于派生规格/描述)
const productTypeInfo = computed(() => {
  if (!props.device || !props.device.product_type_id) return null
  return (props.productTypes || []).find(p => p.id === props.device.product_type_id) || null
})

const emit = defineEmits(['update:visible', 'edit'])

const activeTab = ref('device')
const driverInfo = ref(null)       // { driver, params, alarms, matched_model }
const alarmHistory = ref([])
const alarmRange = ref('24h')
const loading = ref(false)

const activeAlarmCount = computed(() => {
  const defs = driverInfo.value?.alarms || []
  const latest = latestAlarmByType.value
  return defs.filter(a => {
    const h = latest[a.code]
    return h && (h.status === 'pending' || h.status === 'processing')
  }).length
})

// G-019.5: 按 data_class 分块参数 (顺序: telemetry → config → 其他兜底)
// 老驱动字典无 data_class → 全部归"其他"块; 不显示空组
const paramGroups = computed(() => {
  const params = driverInfo.value?.params || []
  const groups = [
    { key: 'telemetry', label: '实时遥测', icon: '📈', items: [] },
    { key: 'config',    label: '配置参数', icon: '⚙️',  items: [] },
    { key: 'other',     label: '其他参数', icon: '📋', items: [] },
  ]
  for (const p of params) {
    const cls = p.data_class
    if (cls === 'telemetry') groups[0].items.push(p)
    else if (cls === 'config') groups[1].items.push(p)
    else groups[2].items.push(p)  // status / null / 未识别 全归"其他"
  }
  return groups.filter(g => g.items.length > 0)
})

// 设备能力快查 (派生 productTypeInfo.capabilities)
function hasCap(code) {
  const caps = productTypeInfo.value?.capabilities
  return Array.isArray(caps) && caps.includes(code)
}

const tabList = computed(() => {
  const tabs = [{ key: 'device', label: '设备信息' }]
  if (hasCap('remote_control')) {
    tabs.push({ key: 'driver', label: '驱动基本信息' })
    tabs.push({ key: 'params', label: '设备参数', badge: driverInfo.value?.params?.length || '' })
  }
  if (hasCap('alarm_report')) {
    tabs.push({ key: 'alarms', label: '告警', badge: activeAlarmCount.value || '' })
  }
  return tabs
})

// 当前激活 tab 被隐藏 (能力变化或切设备) -> 自动回退到 device
watch(tabList, (newTabs) => {
  if (!newTabs.find(t => t.key === activeTab.value)) {
    activeTab.value = 'device'
  }
})

const areaName = computed(() => {
  // I2: 先用 area_id, 否则通过 floor_id 反推
  if (props.device?.area_id) {
    return props.areas.find(a => a.id === props.device.area_id)?.name || ''
  }
  if (props.device?.floor_id) {
    for (const a of (props.areas || [])) {
      if ((a.floors || []).some(x => x.id === props.device.floor_id)) return a.name
    }
  }
  return ''
})
const floorName = computed(() => {
  // I2: 不短路依赖 area_id——历史数据只有 floor_id 时遍历找
  if (!props.device?.floor_id) return ''
  for (const a of (props.areas || [])) {
    const f = (a.floors || []).find(x => x.id === props.device.floor_id)
    if (f) return f.name
  }
  return ''
})
const systemName = computed(() => {
  if (!props.device?.system_id) return ''
  return props.systems.find(s => s.id === props.device.system_id)?.name || ''
})
const gatewayName = computed(() => {  // Sprint 0 R2
  if (!props.device?.gateway_id) return ''
  return props.gateways.find(g => g.id === props.device.gateway_id)?.name || ''
})
const hasNetworkInfo = computed(() => {
  const d = props.device
  if (!d) return false
  return d.sn || d.device_code || d.device_ip || d.device_port || d.tag
})

// 每个 alarm_code 的最新记录 — 遍历历史取首条（假设 API 已按 created_at DESC）
const latestAlarmByType = computed(() => {
  const map = {}
  for (const h of alarmHistory.value) {
    if (!(h.alarm_type in map)) map[h.alarm_type] = h
  }
  return map
})
function alarmStateClass(code) {
  const h = latestAlarmByType.value[code]
  if (!h) return 'ok'
  if (h.status === 'pending' || h.status === 'processing') return 'active'
  return 'recovered'
}
function alarmStateLabel(code) {
  const h = latestAlarmByType.value[code]
  if (!h) return '● 正常'
  if (h.status === 'pending') return '⚠ 激活'
  if (h.status === 'processing') return '⚠ 处理中'
  return '✓ 已恢复'
}

function formatCoord(v) {
  if (v == null || v === '') return '—'
  const n = Number(v)
  return Number.isFinite(n) ? n.toFixed(6) : '—'
}
function formatTimestamp(sec) {
  if (!sec) return '—'
  const d = new Date(Number(sec) * 1000)
  if (isNaN(d.getTime())) return '—'
  return d.toLocaleString('zh-CN', { hour12: false })
}
function formatISO(iso) {
  if (!iso) return '—'
  const d = new Date(iso)
  if (isNaN(d.getTime())) return iso
  return d.toLocaleString('zh-CN', { hour12: false })
}

async function refreshAll() {
  if (!props.device?.id) return
  loading.value = true
  try {
    const r = ALARM_RANGES.find(x => x.key === alarmRange.value) || ALARM_RANGES[1]
    const since = r.seconds ? new Date(Date.now() - r.seconds * 1000).toISOString() : null
    const alarmsQs = new URLSearchParams()
    alarmsQs.append('device_id', String(props.device.id))
    alarmsQs.append('page_size', '200')
    if (since) alarmsQs.append('since', since)

    const [di, al] = await Promise.all([
      api.get(`/api/devices/${props.device.id}/driver-info`),
      api.get(`/api/alarms?${alarmsQs.toString()}`),
    ])
    driverInfo.value = di
    alarmHistory.value = Array.isArray(al) ? al : (al?.items || al?.alarms || [])
  } catch (e) {
    console.error('[DeviceDetailDrawer] refreshAll failed', e)
  } finally {
    loading.value = false
  }
}

watch(() => props.visible, (v) => {
  if (v && props.device) {
    activeTab.value = 'device'
    refreshAll()
  } else if (!v) {
    driverInfo.value = null
    alarmHistory.value = []
  }
})
watch(() => props.device?.id, () => { if (props.visible) refreshAll() })
watch(alarmRange, () => { if (props.visible) refreshAll() })

function handleClose() { emit('update:visible', false) }
function handleEdit() { emit('edit', props.device); emit('update:visible', false) }

// G-024 Fix C: 参数下发 — 弹 prompt 输入新值, 调平台 PATCH /api/devices/<id>/params,
// 平台转发到 edge → driver:8039 /operation/modify → 设备硬件设值.
const writingParam = ref(false)
async function onWriteParam(p) {
  if (writingParam.value) return
  const promptTitle = `下发 ${p.param_name || p.param_code} 到 ${props.device?.name || '设备'}`
  const promptMsg = `当前值: ${p.current_value ?? '未上报'}${p.unit ? p.unit : ''}\n输入新值${p.unit ? ` (${p.unit})` : ''}:`
  // eslint-disable-next-line no-alert
  const newVal = window.prompt(`${promptTitle}\n\n${promptMsg}`, p.current_value ?? '')
  if (newVal === null) return  // 用户取消
  if (newVal === '') {
    // eslint-disable-next-line no-alert
    window.alert('值不能为空')
    return
  }
  writingParam.value = true
  try {
    const result = await api.patch(`/api/devices/${props.device.id}/params`, {
      params: [{ paramCode: p.param_code, paramValue: newVal }],
    })
    if (result?.success) {
      // eslint-disable-next-line no-alert
      window.alert(`下发成功${result.data ? ' (' + result.data + ')' : ''}。设备会在下个轮询周期反馈最新值。`)
      // 立即刷新一次, 后续会通过 SynchronizationTask 自动同步真实新值
      setTimeout(refreshAll, 1500)
    } else {
      // eslint-disable-next-line no-alert
      window.alert(`下发失败: ${result?.errorMsg || '未知错误'}`)
    }
  } catch (e) {
    // eslint-disable-next-line no-alert
    window.alert(`下发失败: ${e?.message || e}`)
  } finally {
    writingParam.value = false
  }
}
</script>

<style scoped>
.drawer-mask {
  position: fixed; inset: 0;
  background: rgba(0, 0, 0, 0.3);
  backdrop-filter: blur(2px);
  z-index: 550;
}

.drawer-panel {
  position: fixed;
  top: 0; right: 0; bottom: 0;
  width: 560px;
  max-width: 96vw;
  background: var(--white);
  box-shadow: -4px 0 24px rgba(0, 0, 0, 0.08);
  z-index: 560;
  display: flex; flex-direction: column;
  font-family: var(--font-cn);
}

.drawer-header {
  display: flex; align-items: center; justify-content: space-between;
  padding: 20px 24px;
  border-bottom: 1px solid var(--border-light);
  flex-shrink: 0;
}
.drawer-title-wrap {
  display: flex; align-items: center; gap: 12px;
  min-width: 0; flex: 1;
}
.drawer-title {
  font-size: 18px; font-weight: 600; color: var(--text);
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.drawer-header-actions { display: flex; gap: 4px; }

.btn-icon {
  width: 32px; height: 32px; border: none;
  border-radius: var(--radius-sm); background: transparent;
  color: var(--text-3); cursor: pointer;
  display: flex; align-items: center; justify-content: center;
  transition: all var(--duration) var(--ease);
  flex-shrink: 0;
}
.btn-icon:hover:not(:disabled) { background: var(--surface); color: var(--text); }
.btn-icon:disabled { opacity: 0.5; cursor: not-allowed; }
.spinning { animation: spin 1s linear infinite; }
@keyframes spin { from { transform: rotate(0); } to { transform: rotate(360deg); } }

/* Body is NfTabs host - takes remaining vertical space */
.drawer-body-wrap {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}
/* NfTabs header 自管左右 padding (原由 wrap 提供) */
.drawer-body-wrap :deep(.nf-tabs-header) {
  padding-left: 24px;
  padding-right: 24px;
}
.tab-scroll {
  flex: 1;
  overflow-y: auto;
  padding: 12px 24px 20px;
  min-height: 0;
}

/* 字典状态条 (active_target 状态 / fallback 来源提示) */
.dict-banner {
  padding: 8px 12px;
  border-radius: 6px;
  font-size: 13px;
  margin-bottom: 12px;
  border-left: 3px solid transparent;
}
.dict-banner.warning {
  background: #fff7e6;
  border-left-color: #faad14;
  color: #ad6800;
}
.dict-banner.error {
  background: #fff1f0;
  border-left-color: #f5222d;
  color: #a8071a;
}
.dict-banner.info {
  background: #e6f4ff;
  border-left-color: #1677ff;
  color: #003a8c;
}

/* Sections */
.detail-section { padding: 14px 0; border-bottom: 1px dashed var(--border-light); }
.detail-section:last-child { border-bottom: none; }
.section-title {
  font-size: 13px; font-weight: 600;
  color: var(--text-3); letter-spacing: 0.5px;
  margin-bottom: 12px; text-transform: uppercase;
}
.section-title-row {
  display: flex; align-items: center; justify-content: space-between;
  margin-bottom: 12px;
}
.section-title-row .section-title { margin-bottom: 0; }

.detail-grid {
  display: grid; grid-template-columns: 1fr 1fr;
  gap: 14px 20px; margin: 0;
}
.detail-item { min-width: 0; }
.detail-item-wide { grid-column: 1 / -1; }
.detail-item dt {
  font-size: 12px; color: var(--text-3);
  margin-bottom: 4px; font-weight: 450;
}
.detail-item dd {
  font-size: 14px; color: var(--text);
  margin: 0; font-weight: 500;
  word-break: break-all; line-height: 1.5;
}
.detail-item dd.mono { font-family: var(--font-num); font-weight: 450; }
.mono { font-family: var(--font-num); }

/* Status badge */
.status-badge {
  display: inline-flex; align-items: center; gap: 5px;
  padding: 3px 10px; border-radius: 12px;
  font-size: 12px; font-weight: 550;
}
.status-badge::before {
  content: ''; width: 6px; height: 6px; border-radius: 50%;
}
.status-badge.online { background: var(--success-bg); color: var(--success); }
.status-badge.online::before { background: var(--success); }
.status-badge.offline { background: var(--surface); color: var(--text-3); }
.status-badge.offline::before { background: var(--text-3); }
.status-badge.alert { background: var(--danger-bg); color: var(--danger); }
.status-badge.alert::before { background: var(--danger); }

.empty-inline {
  padding: 32px 20px; text-align: center;
  color: var(--text-3); font-size: 13px;
}

.model-chip {
  display: inline-block;
  padding: 2px 10px;
  margin: 0 6px 4px 0;
  border-radius: 10px;
  background: var(--accent-bg);
  color: var(--accent);
  font-size: 12px;
  font-family: var(--font-num);
}

/* Param table */
/* G-019.5: 参数分组 */
.param-group { margin-bottom: 18px; }
.param-group:last-child { margin-bottom: 0; }
.param-group-title {
  display: flex; align-items: center; gap: 6px;
  font-size: 13px; font-weight: 600;
  color: var(--text-2);
  margin: 0 0 8px;
  padding-bottom: 6px;
  border-bottom: 1px solid var(--border-light);
}
.param-group-icon { font-size: 14px; }
.param-group-count {
  font-size: 12px; font-weight: normal;
  color: var(--text-3);
  margin-left: auto;
}

.param-table { width: 100%; }
.param-head {
  display: grid;
  grid-template-columns: 1.4fr 1.3fr 1fr 70px 50px;
  padding: 10px 4px;
  font-size: 12px; font-weight: 600; color: var(--text-3);
  letter-spacing: 0.3px;
  border-bottom: 1px solid var(--border);
}
.param-row {
  display: grid;
  grid-template-columns: 1.4fr 1.3fr 1fr 70px 50px;
  align-items: center;
  padding: 10px 4px;
  border-bottom: 1px solid var(--border-light);
  font-size: 13px;
}
.param-row:hover { background: var(--surface-hover); }
.param-cell { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.param-cell.name { font-weight: 500; }
.param-cell.code { color: var(--text-2); font-size: 12px; }
.param-cell.value .value-has { color: var(--accent); font-weight: 600; }
.param-cell.value .value-none { color: var(--text-3); }
.param-cell.unit { color: var(--text-3); font-size: 12px; }
.param-cell.rw { text-align: right; }
.rw-badge {
  display: inline-block;
  padding: 1px 8px;
  border-radius: 8px;
  font-size: 11px;
  font-weight: 600;
  font-family: var(--font-num);
}
.rw-badge.readonly { background: var(--surface); color: var(--text-3); }
.rw-badge.writable { background: var(--accent-bg); color: var(--accent); }
/* G-024 Fix C: 参数下发按钮 */
.btn-mini-edit {
  padding: 2px 8px;
  font-size: 11px;
  border: 1px solid var(--accent);
  background: var(--white);
  color: var(--accent);
  border-radius: 4px;
  cursor: pointer;
  font-family: var(--font-cn);
  transition: all 0.15s ease;
}
.btn-mini-edit:hover:not(:disabled) { background: var(--accent); color: var(--white); }
.btn-mini-edit:disabled { opacity: 0.5; cursor: not-allowed; }

/* Alarm status */
.alarm-status-list { display: flex; flex-direction: column; gap: 8px; }
.alarm-status-row {
  display: grid;
  grid-template-columns: 1.2fr 1.3fr auto;
  align-items: center;
  padding: 10px 12px;
  background: var(--surface);
  border-radius: var(--radius-sm);
  font-size: 13px;
}
.alarm-name { font-weight: 500; }
.alarm-code { color: var(--text-3); font-size: 12px; }
.alarm-state {
  padding: 3px 10px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 550;
}
.alarm-state.ok { background: var(--success-bg); color: var(--success); }
.alarm-state.active { background: var(--danger-bg); color: var(--danger); }
.alarm-state.recovered { background: var(--accent-bg); color: var(--accent); }

/* Range switch */
.range-switch { display: inline-flex; gap: 2px; }
.range-btn {
  padding: 4px 10px;
  font-size: 12px;
  border: 1px solid var(--border);
  background: var(--white);
  color: var(--text-2);
  cursor: pointer;
  font-family: var(--font-cn);
  transition: all var(--duration) var(--ease);
}
.range-btn:first-child { border-radius: 6px 0 0 6px; }
.range-btn:last-child { border-radius: 0 6px 6px 0; }
.range-btn:not(:last-child) { border-right: none; }
.range-btn:hover { background: var(--surface); }
.range-btn.active {
  background: var(--accent);
  color: var(--white);
  border-color: var(--accent);
}

/* Alarm history */
.alarm-hist-list { display: flex; flex-direction: column; gap: 4px; }
.alarm-hist-row {
  display: grid;
  grid-template-columns: 160px 1fr auto;
  align-items: center;
  gap: 12px;
  padding: 8px 10px;
  border-bottom: 1px solid var(--border-light);
  font-size: 13px;
}
.alarm-hist-row:hover { background: var(--surface-hover); }
.alarm-hist-time { color: var(--text-3); font-size: 12px; }
.alarm-hist-name { font-weight: 500; }
.alarm-hist-status {
  padding: 2px 8px;
  border-radius: 10px;
  font-size: 11px;
  font-weight: 550;
}
.alarm-hist-status.hist-pending { background: var(--danger-bg); color: var(--danger); }
.alarm-hist-status.hist-processing { background: var(--accent-bg); color: var(--accent); }
.alarm-hist-status.hist-handled { background: var(--success-bg); color: var(--success); }

/* Footer */
.drawer-footer {
  display: flex; justify-content: flex-end; gap: 12px;
  padding: 16px 24px;
  border-top: 1px solid var(--border-light);
  flex-shrink: 0;
  background: var(--white);
}

.btn-primary {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 9px 18px; border: none;
  border-radius: var(--radius-btn);
  background: var(--black); color: var(--bg);
  font-size: 14px; font-weight: 600; cursor: pointer;
  font-family: var(--font-cn);
  transition: all var(--duration) var(--ease);
}
.btn-primary:hover { opacity: 0.85; }

.btn-secondary {
  padding: 9px 18px; border: 1px solid var(--border);
  border-radius: var(--radius-btn);
  background: var(--white); color: var(--text);
  font-size: 14px; cursor: pointer;
  font-family: var(--font-cn);
  transition: all var(--duration) var(--ease);
}
.btn-secondary:hover { background: var(--surface); }

/* Transitions */
.drawer-fade-enter-active,
.drawer-fade-leave-active { transition: opacity 0.25s ease; }
.drawer-fade-enter-from,
.drawer-fade-leave-to { opacity: 0; }

.drawer-slide-enter-active,
.drawer-slide-leave-active { transition: transform 0.28s cubic-bezier(0.4, 0, 0.2, 1); }
.drawer-slide-enter-from,
.drawer-slide-leave-to { transform: translateX(100%); }
.pre-line { white-space: pre-wrap; word-break: break-all; line-height: 1.5; }

/* Sprint 2.4: 位置归属徽章 */
.loc-mode-badge {
  display: inline-block;
  padding: 1px 8px;
  border-radius: 10px;
  font-size: 11px;
  font-weight: 500;
  margin-left: 8px;
  vertical-align: middle;
}
.mode-indoor {
  background: rgba(76, 175, 80, 0.12);
  color: #2e7d32;
}
.mode-outdoor {
  background: rgba(33, 150, 243, 0.12);
  color: #1565c0;
}
</style>
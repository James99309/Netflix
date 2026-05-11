<template>
  <PageLayout title="健康度规则">
    <template #toolbar>
      <button class="ctrl ctrl-primary" @click="createDraft">+ 新建规则</button>
    </template>

    <div class="hr-layout">
      <!-- 左: 规则集列表 -->
      <aside class="hr-list">
        <div class="hr-list-head">规则集 <span class="count-badge">{{ rules.length }}</span></div>
        <div v-if="rules.length === 0" class="hr-empty">加载中…</div>
        <ul v-else class="hr-list-items">
          <li
            v-for="r in rules"
            :key="r.id"
            class="hr-list-item"
            :class="{ active: editing?.id === r.id }"
            @click="selectRule(r)"
          >
            <div class="hr-list-row">
              <div class="hr-list-name">
                <span v-if="r.name === 'default-global'" class="hr-builtin" title="内置规则">★</span>
                {{ r.name }}
              </div>
              <button
                v-if="r.name !== 'default-global'"
                class="hr-delete-btn"
                title="删除"
                @click.stop="confirmDelete(r)"
              >×</button>
            </div>
            <div class="hr-list-meta">
              <span class="badge-scope">{{ scopeBadgeLabel(r) }}</span>
              <span class="meta-version">v{{ r.version }}</span>
            </div>
          </li>
        </ul>
      </aside>

      <!-- 右: 编辑器 -->
      <section v-if="editing" class="hr-editor">
        <h3 class="sec-title">基本信息</h3>
        <div class="form-row-3col">
          <div class="form-row">
            <label>规则名称</label>
            <input v-model="editing.name" class="ctrl-input" placeholder="如 350M-系统规则" />
          </div>
          <div class="form-row">
            <label>作用域</label>
            <NfSelect v-model="editing.scope_type" :options="scopeOptions" @update:modelValue="onScopeChange" />
          </div>
          <div class="form-row">
            <label v-if="editing.scope_type === 'system'">绑定系统</label>
            <label v-else-if="editing.scope_type === 'product_type'">绑定产品类型</label>
            <label v-else>—</label>
            <NfSelect
              v-if="editing.scope_type === 'system'"
              v-model="editing.scope_id"
              :options="systemOptions"
              placeholder="选系统"
            />
            <NfSelect
              v-else-if="editing.scope_type === 'product_type'"
              v-model="editing.scope_id"
              :options="productOptions"
              placeholder="选产品类型"
            />
            <div v-else class="hint-inline">全局规则, 无需绑定</div>
          </div>
        </div>

        <h3 class="sec-title">
          维度权重
          <span class="sec-hint">合计 {{ weightsSumPct }}% (拖滑块自动等比分摊保持 100%)</span>
        </h3>
        <div class="weights-grid">
          <div v-for="k in WEIGHT_KEYS" :key="k" class="weight-row">
            <label class="weight-label">{{ WEIGHT_LABEL[k] }}</label>
            <input
              type="range" min="0" max="100" step="1"
              :value="weightPct(k)"
              @input="onWeightChange(k, Number($event.target.value))"
              class="weight-slider"
            />
            <input
              type="number" min="0" max="100" step="1"
              :value="weightPct(k)"
              @input="onWeightChange(k, Number($event.target.value))"
              class="weight-num ctrl-input"
            />
            <span class="weight-unit">%</span>
          </div>
        </div>

        <h3 class="sec-title">告警严重度权重</h3>
        <div class="severity-grid">
          <div v-for="level in SEVERITY_KEYS" :key="level" class="severity-row">
            <label>{{ level }}</label>
            <input
              type="number" step="0.1" min="0" max="2"
              :value="editing.alarm_severity_weights[level] ?? 0"
              @input="onSeverityInput(level, $event)"
              class="ctrl-input"
            />
          </div>
        </div>
        <div class="hint">
          DB AlarmCode.level 实际取值: critical/high/medium/low. plan 默认用 critical/major/minor/warning. 配置外的 level 权重 0.
        </div>

        <h3 class="sec-title">
          评估范围
          <span class="sec-hint">控制哪些设备参与此规则下的健康度评估</span>
        </h3>
        <div class="scope-modes">
          <label class="radio-pill">
            <input type="radio" v-model="scopeMode" value="all" />
            全部参与 (默认)
          </label>
          <label class="radio-pill">
            <input type="radio" v-model="scopeMode" value="custom" />
            自定义白名单 ({{ editing.included_device_ids.length }} 已选)
          </label>
        </div>
        <div v-if="scopeMode === 'custom'" class="device-picker">
          <div class="device-picker-head">
            <NfSelect
              v-model="deviceTypeFilter"
              :options="deviceTypeOptions"
              placeholder="按类型筛选"
              style="max-width: 240px"
            />
            <span class="picker-stat">
              共 {{ filteredDevices.length }} 台 / 已选 {{ filteredSelectedCount }}
            </span>
            <button class="ctrl ctrl-sm" @click="selectAllFiltered">全选筛选</button>
            <button class="ctrl ctrl-sm" @click="clearAllFiltered">清空筛选</button>
          </div>
          <div class="device-grid">
            <label
              v-for="d in filteredDevices"
              :key="d.id"
              class="device-chip"
              :class="{ selected: isDeviceSelected(d.id) }"
            >
              <input
                type="checkbox"
                :checked="isDeviceSelected(d.id)"
                @change="toggleDevice(d.id)"
              />
              <span class="dev-name">{{ d.name }}</span>
              <span class="dev-type">{{ d.product_type || '—' }}</span>
            </label>
            <div v-if="filteredDevices.length === 0" class="hint">无设备匹配筛选</div>
          </div>
        </div>

        <h3 class="sec-title">实时预览 — 系统级</h3>
        <div class="preview-block">
          <div class="form-row" style="max-width: 320px">
            <label>选择系统</label>
            <NfSelect
              v-model="previewSystemId"
              :options="systemOptions"
              placeholder="选系统看聚合分"
              @update:modelValue="runPreviewSystem"
            />
          </div>
          <div v-if="previewSystemLoading" class="preview-state">计算中…</div>
          <div v-else-if="previewSystemResult" class="preview-card">
            <div class="preview-score" :style="{ color: previewSystemResult.grade_color }">
              <span class="score-val">{{ previewSystemResult.score ?? '—' }}</span>
              <span class="score-grade">{{ previewSystemResult.grade ?? '' }}</span>
            </div>
            <div class="preview-meta">
              聚合 {{ previewSystemResult.aggregated_count }} 台 ·
              跳过跨频 {{ previewSystemResult.skipped_cross_band_combiner }} ·
              规则排除 {{ previewSystemResult.skipped_excluded_by_rule }} ·
              非加权类型 {{ previewSystemResult.skipped_non_weighted }}
            </div>
            <div v-if="previewSystemResult.devices?.length" class="device-contrib">
              <div class="contrib-title">设备贡献:</div>
              <div v-for="d in previewSystemResult.devices.slice(0, 8)" :key="d.device_id" class="contrib-row">
                <span class="contrib-id">设备 #{{ d.device_id }}</span>
                <span class="contrib-weight">w={{ d.weight }}</span>
                <span class="contrib-score">{{ d.score }}</span>
              </div>
              <div v-if="previewSystemResult.devices.length > 8" class="hint">
                +还有 {{ previewSystemResult.devices.length - 8 }} 台…
              </div>
            </div>
          </div>
          <div v-else class="preview-state hint">选系统后自动算分</div>
        </div>

        <h3 class="sec-title">实时预览 — 设备级</h3>
        <div class="preview-block">
          <div class="form-row" style="max-width: 320px">
            <label>选择设备 (受白名单筛选)</label>
            <NfSelect
              v-model="previewDeviceId"
              :options="previewDeviceOptions"
              placeholder="选一个设备"
              @update:modelValue="runPreviewDevice"
            />
          </div>
          <div v-if="previewDeviceLoading" class="preview-state">计算中…</div>
          <div v-else-if="previewDeviceResult" class="preview-card">
            <div class="preview-score" :style="{ color: previewDeviceResult.grade_color }">
              <span class="score-val">{{ previewDeviceResult.score ?? '—' }}</span>
              <span class="score-grade">{{ previewDeviceResult.grade ?? '' }}</span>
            </div>
            <div v-if="previewDeviceResult.is_cross_band_combiner" class="hint hint-info">
              跨频合路器: {{ previewDeviceResult.note }}
            </div>
            <div v-else class="preview-breakdown">
              <div v-for="dim in ['online','alarm','param','link']" :key="dim" class="bd-row">
                <span class="bd-label">{{ WEIGHT_LABEL[dim] }}</span>
                <div class="bd-bar"><div :style="{ width: (previewDeviceResult.breakdown[dim] || 0) + '%' }"></div></div>
                <span class="bd-val">{{ previewDeviceResult.breakdown[dim] ?? 0 }}</span>
              </div>
            </div>
            <div v-if="previewDeviceResult.top_issues?.length" class="preview-issues">
              <div class="issues-title">扣分主因:</div>
              <ul>
                <li v-for="it in previewDeviceResult.top_issues" :key="it.dim">
                  <b>{{ WEIGHT_LABEL[it.dim] || it.dim }}</b> 扣 {{ it.lost_points }} 分
                </li>
              </ul>
            </div>
          </div>
          <div v-else class="preview-state hint">选设备后自动算分</div>
        </div>

        <div class="hr-actions">
          <button class="ctrl ctrl-primary" :disabled="saving" @click="saveRule">
            {{ saving ? '保存中…' : (editing.id ? '保存修改' : '创建规则') }}
          </button>
          <button v-if="editing.id && editing.name !== 'default-global'"
                  class="ctrl ctrl-danger" @click="confirmDelete(editing)">删除规则</button>
          <button class="ctrl" @click="cancelEdit">取消</button>
          <span v-if="saveMsg" class="save-msg" :class="{ 'err': saveErr }">{{ saveMsg }}</span>
        </div>
      </section>

      <section v-else class="hr-editor hr-empty">
        请从左侧选择一条规则编辑, 或点 [+ 新建规则].
      </section>
    </div>
  </PageLayout>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { api } from '../api'
import PageLayout from '../components/PageLayout.vue'
import NfSelect from '../components/NfSelect.vue'

const WEIGHT_KEYS = ['online', 'alarm', 'param', 'link']
const WEIGHT_LABEL = { online: '在线', alarm: '告警', param: '参数', link: '链路' }
const SEVERITY_KEYS = ['critical', 'major', 'minor', 'warning']

const scopeOptions = [
  { value: 'global', label: '全局 (global)' },
  { value: 'system', label: '按系统 (system)' },
  { value: 'product_type', label: '按产品类型 (product_type)' },
]

// ── state ──
const rules = ref([])
const editing = ref(null)
const devices = ref([])
const systems = ref([])
const productTypes = ref([])
const scopeMode = ref('all')        // 'all' | 'custom'
const deviceTypeFilter = ref('')

const previewSystemId = ref('')
const previewSystemResult = ref(null)
const previewSystemLoading = ref(false)

const previewDeviceId = ref('')
const previewDeviceResult = ref(null)
const previewDeviceLoading = ref(false)

const saving = ref(false)
const saveMsg = ref('')
const saveErr = ref(false)

// ── computed ──
const systemOptions = computed(() =>
  systems.value.map(s => ({ value: s.id, label: `${s.name} (id=${s.id})` })),
)
const productOptions = computed(() =>
  productTypes.value.map(p => ({ value: p.id, label: `${p.product_type}/${p.name}` })),
)
const deviceTypeOptions = computed(() => {
  const types = new Set(devices.value.map(d => d.product_type).filter(Boolean))
  return [{ value: '', label: '— 全部类型 —' }, ...Array.from(types).map(t => ({ value: t, label: t }))]
})
const filteredDevices = computed(() => {
  if (!deviceTypeFilter.value) return devices.value
  return devices.value.filter(d => d.product_type === deviceTypeFilter.value)
})
const filteredSelectedCount = computed(() => {
  if (!editing.value) return 0
  const idsSet = new Set(editing.value.included_device_ids || [])
  return filteredDevices.value.filter(d => idsSet.has(d.id)).length
})
const previewDeviceOptions = computed(() => {
  if (!editing.value) return []
  // 白名单非空: 只显示白名单内; 空白名单 (scopeMode all): 全部
  const idsSet = new Set(editing.value.included_device_ids || [])
  const pool = (idsSet.size > 0) ? devices.value.filter(d => idsSet.has(d.id)) : devices.value
  return pool.map(d => ({ value: d.id, label: `${d.name} (id=${d.id})` }))
})
const weightsSumPct = computed(() =>
  WEIGHT_KEYS.reduce((s, k) => s + weightPct(k), 0),
)

function weightPct(k) {
  return Math.round((editing.value?.weights?.[k] || 0) * 100)
}

function scopeBadgeLabel(r) {
  if (r.scope_type === 'global') return 'global'
  if (r.scope_type === 'system') return `system #${r.scope_id ?? '?'}`
  if (r.scope_type === 'product_type') return `pt #${r.scope_id ?? '?'}`
  return r.scope_type
}

// ── 数据加载 ──
async function loadRules() {
  const data = await api.get('/api/health-rules')
  rules.value = data.items || []
  if (!editing.value && rules.value.length > 0) selectRule(rules.value[0])
}
async function loadDevices() {
  try {
    const data = await api.get('/api/devices')
    devices.value = ((data.items || data || []) || []).filter(d => d && d.id)
  } catch (e) { console.warn('loadDevices', e) }
}
async function loadSystems() {
  try {
    const data = await api.get('/api/systems')
    systems.value = data.items || data || []
  } catch (e) { console.warn('loadSystems', e) }
}
async function loadProductTypes() {
  try {
    const data = await api.get('/api/product-types')
    productTypes.value = data.items || data || []
  } catch (e) { console.warn('loadProductTypes', e) }
}

// ── 选规则 ──
function selectRule(r) {
  editing.value = {
    id: r.id,
    name: r.name,
    scope_type: r.scope_type,
    scope_id: r.scope_id,
    weights: { ...(r.weights || {}) },
    alarm_severity_weights: { ...(r.alarm_severity_weights || {}) },
    param_thresholds: { ...(r.param_thresholds || {}) },
    included_device_ids: [...(r.included_device_ids || [])],
    version: r.version,
  }
  scopeMode.value = editing.value.included_device_ids.length > 0 ? 'custom' : 'all'
  saveMsg.value = ''
  saveErr.value = false
  previewSystemResult.value = null
  previewDeviceResult.value = null
  if (previewSystemId.value) runPreviewSystem()
  if (previewDeviceId.value) runPreviewDevice()
}

function createDraft() {
  editing.value = {
    id: null,
    name: '',
    scope_type: 'global',
    scope_id: null,
    weights: { online: 0.4, alarm: 0.3, param: 0.2, link: 0.1 },
    alarm_severity_weights: { critical: 1.0, major: 0.6, minor: 0.3, warning: 0.1 },
    param_thresholds: {},
    included_device_ids: [],
    version: 0,
  }
  scopeMode.value = 'all'
  saveMsg.value = ''
  saveErr.value = false
}
function cancelEdit() { editing.value = null }

function onScopeChange(newScope) {
  // 切换 scope_type 时清空 scope_id (避免错配)
  if (newScope === 'global') editing.value.scope_id = null
  else editing.value.scope_id = null  // 等用户重新选
}

// ── 问题 3: 权重联动 (按比例分摊) ──
function onWeightChange(changedKey, newPct) {
  if (!editing.value) return
  const newVal = Math.max(0, Math.min(100, Number(newPct) || 0))
  const oldPct = weightPct(changedKey)
  const diff = newVal - oldPct       // 正 = 增加, 其他要分摊扣减
  if (diff === 0) return

  editing.value.weights[changedKey] = newVal / 100

  // 其他 3 个键按当前比例分摊 -diff
  const others = WEIGHT_KEYS.filter(k => k !== changedKey)
  const others_pct_sum = others.reduce((s, k) => s + weightPct(k), 0)

  if (others_pct_sum === 0) {
    // 其他三个都是 0 — 平均放回剩余 (100 - newVal)
    const remaining = 100 - newVal
    others.forEach(k => { editing.value.weights[k] = (remaining / 3) / 100 })
  } else {
    // 按当前比例分摊扣减 (或增加)
    others.forEach(k => {
      const oldOtherPct = weightPct(k)
      const ratio = oldOtherPct / others_pct_sum
      const newOtherPct = oldOtherPct - diff * ratio
      editing.value.weights[k] = Math.max(0, Math.min(100, newOtherPct)) / 100
    })
  }

  // 最终归一化处理浮点误差 (合计 ≈ 100)
  schedulePreview()
}

function onSeverityInput(level, e) {
  const v = Number(e.target.value)
  editing.value.alarm_severity_weights[level] = isNaN(v) ? 0 : Math.max(0, Math.min(2, v))
  schedulePreview()
}

// ── 问题 4: 设备白名单 toggle ──
function isDeviceSelected(id) {
  return editing.value?.included_device_ids?.includes(id)
}
function toggleDevice(id) {
  if (!editing.value) return
  const arr = editing.value.included_device_ids
  const idx = arr.indexOf(id)
  if (idx >= 0) arr.splice(idx, 1)
  else arr.push(id)
  schedulePreview()
}
function selectAllFiltered() {
  if (!editing.value) return
  const set = new Set(editing.value.included_device_ids)
  filteredDevices.value.forEach(d => set.add(d.id))
  editing.value.included_device_ids = Array.from(set)
  schedulePreview()
}
function clearAllFiltered() {
  if (!editing.value) return
  const filteredIds = new Set(filteredDevices.value.map(d => d.id))
  editing.value.included_device_ids = editing.value.included_device_ids.filter(id => !filteredIds.has(id))
  schedulePreview()
}

// scopeMode 切回 all → 清空 included_device_ids
watch(scopeMode, (v) => {
  if (v === 'all' && editing.value) editing.value.included_device_ids = []
})

// ── 预览 (节流) ──
let previewTimer = null
function schedulePreview() {
  clearTimeout(previewTimer)
  previewTimer = setTimeout(() => {
    if (previewSystemId.value) runPreviewSystem()
    if (previewDeviceId.value) runPreviewDevice()
  }, 300)
}

async function runPreviewSystem() {
  if (!previewSystemId.value || !editing.value) {
    previewSystemResult.value = null
    return
  }
  previewSystemLoading.value = true
  try {
    const r = await api.post('/api/health-rules/preview', {
      scope: 'system',
      system_id: previewSystemId.value,
      weights: editing.value.weights,
      alarm_severity_weights: editing.value.alarm_severity_weights,
      included_device_ids: editing.value.included_device_ids,
    })
    previewSystemResult.value = r
  } catch (e) {
    previewSystemResult.value = null
    console.warn('preview-system failed', e)
  } finally {
    previewSystemLoading.value = false
  }
}

async function runPreviewDevice() {
  if (!previewDeviceId.value || !editing.value) {
    previewDeviceResult.value = null
    return
  }
  previewDeviceLoading.value = true
  try {
    const r = await api.post('/api/health-rules/preview', {
      scope: 'device',
      device_id: previewDeviceId.value,
      weights: editing.value.weights,
      alarm_severity_weights: editing.value.alarm_severity_weights,
      included_device_ids: editing.value.included_device_ids,
    })
    previewDeviceResult.value = r
  } catch (e) {
    previewDeviceResult.value = null
    console.warn('preview-device failed', e)
  } finally {
    previewDeviceLoading.value = false
  }
}

// ── 保存 ──
async function saveRule() {
  if (!editing.value.name?.trim()) {
    saveMsg.value = '名称不能为空'; saveErr.value = true; return
  }
  if (editing.value.scope_type !== 'global' && !editing.value.scope_id) {
    saveMsg.value = `scope=${editing.value.scope_type} 时必须选 scope_id`; saveErr.value = true; return
  }
  saving.value = true; saveMsg.value = ''; saveErr.value = false
  try {
    let r
    const payload = {
      name: editing.value.name,
      weights: editing.value.weights,
      param_thresholds: editing.value.param_thresholds,
      alarm_severity_weights: editing.value.alarm_severity_weights,
      included_device_ids: scopeMode.value === 'custom' ? editing.value.included_device_ids : [],
      scope_id: editing.value.scope_id,
    }
    if (editing.value.id) {
      payload.scope_type = editing.value.scope_type
      r = await api.put(`/api/health-rules/${editing.value.id}`, payload)
    } else {
      payload.scope_type = editing.value.scope_type
      r = await api.post('/api/health-rules', payload)
    }
    saveMsg.value = `已保存 (v${r.version})`
    await loadRules()
    selectRule(r)
  } catch (e) {
    saveMsg.value = e?.message || '保存失败'; saveErr.value = true
  } finally {
    saving.value = false
  }
}

async function confirmDelete(rule) {
  if (rule.name === 'default-global') {
    alert('default-global 是内置规则, 不允许删除')
    return
  }
  if (!confirm(`确定删除规则 "${rule.name}"? (软删, 可后期恢复)`)) return
  try {
    await api.delete(`/api/health-rules/${rule.id}`)
    if (editing.value?.id === rule.id) cancelEdit()
    await loadRules()
  } catch (e) {
    alert(e?.message || '删除失败')
  }
}

onMounted(() => {
  loadRules()
  loadDevices()
  loadSystems()
  loadProductTypes()
})
</script>

<style scoped>
.hr-layout { display: grid; grid-template-columns: 300px 1fr; gap: 16px; min-height: 70vh; }
.hr-list {
  background: var(--surface-elevated, #fafafa);
  border: 1px solid var(--border, #e5e7eb);
  border-radius: 8px;
  padding: 12px;
  overflow-y: auto;
  max-height: calc(100vh - 200px);
}
.hr-list-head { font-weight: 600; margin-bottom: 8px; display: flex; align-items: center; gap: 8px; }
.count-badge {
  background: var(--surface, #e5e7eb); color: var(--text-secondary, #6b7280);
  font-size: 11px; padding: 1px 6px; border-radius: 10px;
}
.hr-list-items { list-style: none; padding: 0; margin: 0; }
.hr-list-item {
  padding: 8px 10px; border-radius: 6px; cursor: pointer; margin-bottom: 4px;
  border: 1px solid transparent;
}
.hr-list-item:hover { background: rgba(99, 102, 241, 0.06); }
.hr-list-item.active { background: rgba(99, 102, 241, 0.12); border-color: rgba(99, 102, 241, 0.3); }
.hr-list-row { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.hr-list-name { font-weight: 500; font-size: 13px; display: flex; align-items: center; gap: 4px; }
.hr-builtin { color: #f59e0b; }
.hr-delete-btn {
  border: none; background: transparent; cursor: pointer; color: #9ca3af;
  font-size: 18px; line-height: 1; padding: 0 4px; border-radius: 4px;
}
.hr-delete-btn:hover { color: #ef4444; background: rgba(239, 68, 68, 0.1); }
.hr-list-meta { font-size: 11px; color: var(--text-secondary, #6b7280); display: flex; gap: 8px; margin-top: 4px; }
.badge-scope { background: rgba(99, 102, 241, 0.1); color: #6366f1; padding: 1px 6px; border-radius: 4px; }

.hr-editor {
  padding: 20px; background: var(--surface, #fff);
  border: 1px solid var(--border, #e5e7eb); border-radius: 8px;
  overflow-y: auto; max-height: calc(100vh - 200px);
}
.hr-editor.hr-empty { display: flex; align-items: center; justify-content: center; color: var(--text-secondary, #9ca3af); }
.sec-title {
  font-size: 14px; font-weight: 600; margin: 20px 0 10px;
  padding-bottom: 6px; border-bottom: 1px solid var(--border, #e5e7eb);
}
.sec-title:first-child { margin-top: 0; }
.sec-hint { font-weight: normal; font-size: 12px; color: var(--text-secondary, #9ca3af); margin-left: 8px; }
.hint-inline { font-size: 12px; color: var(--text-secondary, #9ca3af); padding-top: 8px; }
.form-row-3col { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 16px; }
.form-row { display: flex; flex-direction: column; gap: 4px; }
.form-row label { font-size: 12px; color: var(--text-secondary, #6b7280); }

/* ctrl-input — 对齐 ProductTypeDrawer (问题 2) */
.ctrl-input {
  width: 100%; height: 38px; padding: 0 12px;
  border: 1px solid var(--border, #d1d5db); border-radius: 6px;
  background: var(--white, #fff); color: var(--text, #111827);
  font-size: 13px; outline: none; box-sizing: border-box;
  transition: border-color 0.15s;
}
.ctrl-input:focus { border-color: var(--accent, #6366f1); box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.1); }

.weights-grid { display: flex; flex-direction: column; gap: 10px; }
.weight-row { display: grid; grid-template-columns: 60px 1fr 70px 20px; gap: 10px; align-items: center; }
.weight-label { font-size: 13px; }
.weight-slider { width: 100%; }
.weight-num { width: 70px; }
.weight-unit { color: var(--text-secondary, #9ca3af); font-size: 12px; }

.severity-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
.severity-row { display: flex; flex-direction: column; gap: 4px; }
.severity-row label { font-size: 12px; color: var(--text-secondary, #6b7280); }

.hint { font-size: 12px; color: var(--text-secondary, #9ca3af); margin-top: 6px; line-height: 1.5; }
.hint-info {
  color: #6366f1; background: rgba(99, 102, 241, 0.06);
  border-left: 3px solid #6366f1; padding: 8px 10px; border-radius: 4px;
}

.scope-modes { display: flex; gap: 12px; flex-wrap: wrap; }
.radio-pill {
  display: inline-flex; align-items: center; gap: 6px; padding: 6px 12px;
  border: 1px solid var(--border, #d1d5db); border-radius: 6px; cursor: pointer; font-size: 13px;
}
.device-picker {
  margin-top: 12px; background: var(--surface-elevated, #fafafa); border-radius: 8px; padding: 12px;
}
.device-picker-head { display: flex; align-items: center; gap: 12px; margin-bottom: 10px; flex-wrap: wrap; }
.picker-stat { font-size: 12px; color: var(--text-secondary, #6b7280); }
.ctrl-sm { height: 30px; padding: 0 10px; font-size: 12px; border-radius: 4px; border: 1px solid var(--border, #d1d5db); background: #fff; cursor: pointer; }
.ctrl-sm:hover { border-color: var(--accent, #6366f1); }
.device-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 6px; max-height: 280px; overflow-y: auto; }
.device-chip {
  display: flex; align-items: center; gap: 6px; padding: 6px 8px;
  background: var(--white, #fff); border: 1px solid var(--border, #e5e7eb); border-radius: 4px;
  font-size: 12px; cursor: pointer;
}
.device-chip:hover { background: rgba(99, 102, 241, 0.04); }
.device-chip.selected { background: rgba(99, 102, 241, 0.08); border-color: rgba(99, 102, 241, 0.3); }
.dev-name { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.dev-type { color: var(--text-secondary, #9ca3af); font-size: 11px; }

.preview-block { background: var(--surface-elevated, #fafafa); border-radius: 8px; padding: 12px; }
.preview-state { text-align: center; padding: 16px; color: var(--text-secondary, #9ca3af); }
.preview-card { margin-top: 12px; }
.preview-score { font-size: 36px; font-weight: 700; display: flex; align-items: baseline; gap: 12px; margin-bottom: 12px; }
.score-grade { font-size: 16px; }
.preview-meta { font-size: 12px; color: var(--text-secondary, #6b7280); margin-bottom: 12px; }
.preview-breakdown { display: flex; flex-direction: column; gap: 6px; }
.bd-row { display: grid; grid-template-columns: 60px 1fr 60px; gap: 8px; align-items: center; font-size: 12px; }
.bd-bar { background: rgba(0, 0, 0, 0.06); height: 8px; border-radius: 4px; overflow: hidden; }
.bd-bar > div { height: 100%; background: #22c55e; transition: width 0.3s; }
.bd-val { font-weight: 600; text-align: right; }
.preview-issues { margin-top: 12px; padding: 10px; background: rgba(245, 158, 11, 0.06); border-radius: 6px; font-size: 12px; }
.issues-title { margin-bottom: 4px; color: #92400e; }
.preview-issues ul { margin: 0; padding-left: 18px; }

.device-contrib { margin-top: 10px; padding: 10px; background: var(--white, #fff); border-radius: 6px; }
.contrib-title { font-size: 12px; font-weight: 600; margin-bottom: 6px; }
.contrib-row { display: grid; grid-template-columns: 1fr auto auto; gap: 12px; font-size: 12px; padding: 2px 0; }
.contrib-id { color: var(--text, #111827); }
.contrib-weight { color: var(--text-secondary, #9ca3af); }
.contrib-score { font-weight: 600; }

.hr-actions {
  display: flex; align-items: center; gap: 12px; margin-top: 24px; padding-top: 12px;
  border-top: 1px solid var(--border, #e5e7eb);
}
.ctrl-danger { background: #ef4444; color: #fff; border: none; padding: 8px 14px; border-radius: 6px; cursor: pointer; }
.ctrl-danger:hover { background: #dc2626; }
.save-msg { font-size: 12px; color: #22c55e; }
.save-msg.err { color: #ef4444; }
</style>

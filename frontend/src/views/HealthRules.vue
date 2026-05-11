<template>
  <PageLayout title="健康度规则">
    <template #toolbar>
      <button class="ctrl ctrl-primary" @click="createDraft">+ 新建规则</button>
    </template>

    <div class="hr-layout">
      <!-- 左: 规则列表 -->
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
            <div class="hr-list-name">
              <span v-if="r.name === 'default-global'" class="hr-builtin">★</span>
              {{ r.name }}
            </div>
            <div class="hr-list-meta">
              <span class="badge-scope">{{ r.scope_type }}</span>
              <span class="meta-version">v{{ r.version }}</span>
            </div>
          </li>
        </ul>
      </aside>

      <!-- 右: 编辑器 -->
      <section class="hr-editor" v-if="editing">
        <h3 class="sec-title">基本信息</h3>
        <div class="form-row-2col">
          <div class="form-row">
            <label>名称</label>
            <input v-model="editing.name" class="ctrl-input" placeholder="规则名称" />
          </div>
          <div class="form-row">
            <label>作用域</label>
            <NfSelect v-model="editing.scope_type" :options="scopeOptions" />
          </div>
        </div>

        <h3 class="sec-title">维度权重 <span class="sec-hint">合计 {{ weightsSumPct }}% (建议 100)</span></h3>
        <div class="weights-grid">
          <div v-for="k in WEIGHT_KEYS" :key="k" class="weight-row">
            <label class="weight-label">{{ WEIGHT_LABEL[k] }}</label>
            <input
              type="range"
              min="0"
              max="100"
              step="1"
              :value="Math.round((editing.weights[k] || 0) * 100)"
              @input="onWeightSlide(k, $event)"
              class="weight-slider"
            />
            <input
              type="number"
              min="0"
              max="100"
              step="1"
              :value="Math.round((editing.weights[k] || 0) * 100)"
              @input="onWeightInput(k, $event)"
              class="weight-num ctrl-input"
            />
            <span class="weight-unit">%</span>
          </div>
        </div>
        <div v-if="weightsSumPct !== 100" class="hint hint-warn">
          合计不等于 100%, 算分时按相对比例归一. 推荐保持 100%.
        </div>

        <h3 class="sec-title">告警严重度权重 <span class="sec-hint">某级别告警发生时扣分系数</span></h3>
        <div class="severity-grid">
          <div v-for="level in SEVERITY_KEYS" :key="level" class="severity-row">
            <label>{{ level }}</label>
            <input
              type="number"
              step="0.1"
              min="0"
              max="2"
              :value="editing.alarm_severity_weights[level] ?? 0"
              @input="onSeverityInput(level, $event)"
              class="ctrl-input"
            />
          </div>
        </div>
        <div class="hint">
          DB AlarmCode.level 实际取值: critical / high / medium / low. plan 默认用 critical / major / minor / warning.
          若 DB 出现非配置项 level → 权重 0 (不扣分降级).
        </div>

        <h3 class="sec-title">参量阈值 <span class="sec-hint">用于"参数分" 维度</span></h3>
        <div class="hint hint-info">
          一期暂未对接 — 当前 ProductType 与 DriverVersion 尚未建立绑定,
          算法引擎对参数维度返回 1.0 (不扣分).<br>
          产品库改造完成后, 此处将列出 is_common_metric=true 的参量并支持行内编辑阈值.
          上传驱动时 XML 已支持 &lt;healthMetric&gt;/&lt;isCommonMetric&gt;/&lt;healthDefaultThresholds&gt; 三标签.
        </div>

        <h3 class="sec-title">实时预览</h3>
        <div class="preview-block">
          <div class="form-row" style="max-width: 320px">
            <label>选择设备</label>
            <NfSelect
              v-model="previewDeviceId"
              :options="deviceOptions"
              placeholder="选一个设备"
              @update:modelValue="runPreview"
            />
          </div>
          <div v-if="previewLoading" class="preview-state">计算中…</div>
          <div v-else-if="previewResult" class="preview-card">
            <div class="preview-score" :style="{ color: previewResult.grade_color }">
              <span class="score-val">{{ previewResult.score ?? '—' }}</span>
              <span class="score-grade">{{ previewResult.grade ?? '' }}</span>
            </div>
            <div v-if="previewResult.is_cross_band_combiner" class="hint hint-info">
              跨频合路器: {{ previewResult.note }}
            </div>
            <div v-else class="preview-breakdown">
              <div v-for="dim in ['online','alarm','param','link']" :key="dim" class="bd-row">
                <span class="bd-label">{{ WEIGHT_LABEL[dim] }}</span>
                <div class="bd-bar"><div :style="{ width: (previewResult.breakdown[dim] || 0) + '%' }"></div></div>
                <span class="bd-val">{{ previewResult.breakdown[dim] ?? 0 }}</span>
              </div>
            </div>
            <div v-if="previewResult.top_issues?.length" class="preview-issues">
              <div class="issues-title">扣分主因 (top {{ previewResult.top_issues.length }}):</div>
              <ul>
                <li v-for="it in previewResult.top_issues" :key="it.dim">
                  <b>{{ WEIGHT_LABEL[it.dim] || it.dim }}</b> 扣 {{ it.lost_points }} 分
                </li>
              </ul>
            </div>
          </div>
          <div v-else class="preview-state hint">选设备后自动算分.</div>
        </div>

        <div class="hr-actions">
          <button class="ctrl ctrl-primary" :disabled="saving" @click="saveRule">
            {{ saving ? '保存中…' : (editing.id ? '保存修改' : '创建规则') }}
          </button>
          <button class="ctrl" @click="cancelEdit">取消</button>
          <span v-if="saveMsg" class="hint" :class="{ 'hint-warn': saveErr }">{{ saveMsg }}</span>
        </div>
      </section>

      <section class="hr-editor hr-empty" v-else>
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

// ── 常量 ──
const WEIGHT_KEYS = ['online', 'alarm', 'param', 'link']
const WEIGHT_LABEL = { online: '在线', alarm: '告警', param: '参数', link: '链路' }
const SEVERITY_KEYS = ['critical', 'major', 'minor', 'warning']

const scopeOptions = [
  { value: 'global', label: '全局 (global)' },
  { value: 'product_type', label: '按产品型号 (product_type)' },
]

// ── state ──
const rules = ref([])
const editing = ref(null)  // 当前编辑中的规则草稿 {id?, name, scope_type, weights, alarm_severity_weights, version}
const devices = ref([])
const previewDeviceId = ref('')
const previewResult = ref(null)
const previewLoading = ref(false)
const saving = ref(false)
const saveMsg = ref('')
const saveErr = ref(false)

const deviceOptions = computed(() =>
  devices.value
    .filter(d => d && d.id && d.name)
    .map(d => ({ value: d.id, label: `${d.name} (id=${d.id})` })),
)

const weightsSumPct = computed(() =>
  WEIGHT_KEYS.reduce((s, k) => s + Math.round((editing.value?.weights?.[k] || 0) * 100), 0),
)

// ── 数据 ──
async function loadRules() {
  const data = await api.get('/api/health-rules')
  rules.value = data.items || []
  if (!editing.value && rules.value.length > 0) {
    selectRule(rules.value[0])
  }
}

async function loadDevices() {
  try {
    const data = await api.get('/api/devices')
    devices.value = (data.items || data || []).slice(0, 200)  // 一期取 200 个
  } catch (e) {
    console.warn('loadDevices failed', e)
  }
}

function selectRule(r) {
  // 深拷贝, 防直接改 list 项
  editing.value = {
    id: r.id,
    name: r.name,
    scope_type: r.scope_type,
    scope_id: r.scope_id,
    weights: { ...(r.weights || {}) },
    alarm_severity_weights: { ...(r.alarm_severity_weights || {}) },
    param_thresholds: { ...(r.param_thresholds || {}) },
    version: r.version,
  }
  saveMsg.value = ''
  if (previewDeviceId.value) runPreview()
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
    version: 0,
  }
  saveMsg.value = ''
}

function cancelEdit() {
  editing.value = null
}

// ── 权重 ──
function onWeightSlide(k, e) {
  const v = Number(e.target.value) / 100
  editing.value.weights[k] = Math.max(0, Math.min(1, v))
  schedulePreview()
}
function onWeightInput(k, e) {
  const v = Number(e.target.value) / 100
  editing.value.weights[k] = Math.max(0, Math.min(1, v))
  schedulePreview()
}
function onSeverityInput(level, e) {
  const v = Number(e.target.value)
  editing.value.alarm_severity_weights[level] = isNaN(v) ? 0 : Math.max(0, Math.min(2, v))
  schedulePreview()
}

// ── 预览 (节流) ──
let previewTimer = null
function schedulePreview() {
  if (!previewDeviceId.value) return
  clearTimeout(previewTimer)
  previewTimer = setTimeout(runPreview, 300)
}

async function runPreview() {
  if (!previewDeviceId.value || !editing.value) {
    previewResult.value = null
    return
  }
  previewLoading.value = true
  try {
    const r = await api.post('/api/health-rules/preview', {
      device_id: previewDeviceId.value,
      weights: editing.value.weights,
      param_thresholds: editing.value.param_thresholds,
      alarm_severity_weights: editing.value.alarm_severity_weights,
    })
    previewResult.value = r
  } catch (e) {
    previewResult.value = null
    console.warn('preview failed', e)
  } finally {
    previewLoading.value = false
  }
}

// ── 保存 ──
async function saveRule() {
  if (!editing.value.name?.trim()) {
    saveMsg.value = '名称不能为空'
    saveErr.value = true
    return
  }
  saving.value = true
  saveMsg.value = ''
  saveErr.value = false
  try {
    let r
    if (editing.value.id) {
      r = await api.put(`/api/health-rules/${editing.value.id}`, {
        name: editing.value.name,
        weights: editing.value.weights,
        param_thresholds: editing.value.param_thresholds,
        alarm_severity_weights: editing.value.alarm_severity_weights,
        scope_id: editing.value.scope_id,
      })
    } else {
      r = await api.post('/api/health-rules', {
        name: editing.value.name,
        scope_type: editing.value.scope_type,
        scope_id: editing.value.scope_id,
        weights: editing.value.weights,
        param_thresholds: editing.value.param_thresholds,
        alarm_severity_weights: editing.value.alarm_severity_weights,
      })
    }
    saveMsg.value = `已保存 (v${r.version})`
    await loadRules()
    selectRule(r)
  } catch (e) {
    saveMsg.value = e?.message || '保存失败'
    saveErr.value = true
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  loadRules()
  loadDevices()
})

watch(previewDeviceId, () => runPreview())
</script>

<style scoped>
.hr-layout {
  display: grid;
  grid-template-columns: 280px 1fr;
  gap: 16px;
  min-height: 70vh;
}
.hr-list {
  background: var(--surface-elevated, #fafafa);
  border: 1px solid var(--border-color, #e5e7eb);
  border-radius: 8px;
  padding: 12px;
  overflow-y: auto;
}
.hr-list-head {
  font-weight: 600;
  margin-bottom: 8px;
  display: flex;
  align-items: center;
  gap: 8px;
}
.count-badge {
  background: var(--surface, #e5e7eb);
  color: var(--text-secondary, #6b7280);
  font-size: 11px;
  padding: 1px 6px;
  border-radius: 10px;
}
.hr-list-items { list-style: none; padding: 0; margin: 0; }
.hr-list-item {
  padding: 8px 10px;
  border-radius: 6px;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin-bottom: 4px;
  border: 1px solid transparent;
}
.hr-list-item:hover { background: rgba(99, 102, 241, 0.06); }
.hr-list-item.active {
  background: rgba(99, 102, 241, 0.12);
  border-color: rgba(99, 102, 241, 0.3);
}
.hr-list-name {
  font-weight: 500;
  font-size: 13px;
  display: flex;
  align-items: center;
  gap: 4px;
}
.hr-builtin { color: #f59e0b; }
.hr-list-meta {
  font-size: 11px;
  color: var(--text-secondary, #6b7280);
  display: flex;
  gap: 8px;
}
.badge-scope {
  background: rgba(99, 102, 241, 0.1);
  color: #6366f1;
  padding: 1px 6px;
  border-radius: 4px;
}
.hr-editor {
  padding: 20px;
  background: var(--surface, #fff);
  border: 1px solid var(--border-color, #e5e7eb);
  border-radius: 8px;
  overflow-y: auto;
}
.hr-editor.hr-empty {
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-secondary, #9ca3af);
}
.sec-title {
  font-size: 14px;
  font-weight: 600;
  margin: 20px 0 10px;
  padding-bottom: 6px;
  border-bottom: 1px solid var(--border-color, #e5e7eb);
}
.sec-title:first-child { margin-top: 0; }
.sec-hint {
  font-weight: normal;
  font-size: 12px;
  color: var(--text-secondary, #9ca3af);
  margin-left: 8px;
}
.form-row-2col {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}
.form-row { display: flex; flex-direction: column; gap: 4px; }
.form-row label { font-size: 12px; color: var(--text-secondary, #6b7280); }
.weights-grid { display: flex; flex-direction: column; gap: 10px; }
.weight-row {
  display: grid;
  grid-template-columns: 60px 1fr 70px 20px;
  gap: 10px;
  align-items: center;
}
.weight-label { font-size: 13px; }
.weight-slider { width: 100%; }
.weight-num { width: 70px; }
.weight-unit { color: var(--text-secondary, #9ca3af); font-size: 12px; }
.severity-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}
.severity-row {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.severity-row label { font-size: 12px; color: var(--text-secondary, #6b7280); }
.hint {
  font-size: 12px;
  color: var(--text-secondary, #9ca3af);
  margin-top: 6px;
  line-height: 1.5;
}
.hint-warn { color: #f59e0b; }
.hint-info {
  color: #6366f1;
  background: rgba(99, 102, 241, 0.06);
  border-left: 3px solid #6366f1;
  padding: 8px 10px;
  border-radius: 4px;
}
.preview-block {
  background: var(--surface-elevated, #fafafa);
  border-radius: 8px;
  padding: 12px;
}
.preview-state {
  text-align: center;
  padding: 16px;
  color: var(--text-secondary, #9ca3af);
}
.preview-card { margin-top: 12px; }
.preview-score {
  font-size: 36px;
  font-weight: 700;
  display: flex;
  align-items: baseline;
  gap: 12px;
  margin-bottom: 12px;
}
.score-grade { font-size: 16px; }
.preview-breakdown {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.bd-row {
  display: grid;
  grid-template-columns: 60px 1fr 60px;
  gap: 8px;
  align-items: center;
  font-size: 12px;
}
.bd-bar {
  background: rgba(0, 0, 0, 0.06);
  height: 8px;
  border-radius: 4px;
  overflow: hidden;
}
.bd-bar > div {
  height: 100%;
  background: #22c55e;
  transition: width 0.3s;
}
.bd-val { font-weight: 600; text-align: right; }
.preview-issues {
  margin-top: 12px;
  padding: 10px;
  background: rgba(245, 158, 11, 0.06);
  border-radius: 6px;
  font-size: 12px;
}
.issues-title { margin-bottom: 4px; color: #92400e; }
.preview-issues ul { margin: 0; padding-left: 18px; }
.hr-actions {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 24px;
  padding-top: 12px;
  border-top: 1px solid var(--border-color, #e5e7eb);
}
</style>

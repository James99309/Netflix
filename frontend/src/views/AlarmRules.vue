<template>
  <div class="rules-page">
    <!-- Page Header -->
    <div class="page-header">
      <h1 class="page-title">告警规则</h1>
      <div class="header-stats">
        <div class="stat-chip">
          <Settings :size="14" />
          <span>代码</span>
          <span class="stat-num">{{ codes.length }}</span>
        </div>
        <div class="stat-chip">
          <CheckSquare :size="14" />
          <span>已启用</span>
          <span class="stat-num">{{ enabledRulesCount }}</span>
        </div>
        <button class="btn-primary" :disabled="saving" @click="save">
          <Save :size="16" />
          {{ saving ? '保存中…' : '保存' }}
        </button>
      </div>
    </div>

    <!-- Section 1: Alarm code levels -->
    <section class="rules-section">
      <div class="section-header">
        <h2 class="section-title">告警代码等级</h2>
        <p class="section-hint">设置每个告警代码的严重等级（影响列表中等级徽章显示）</p>
      </div>

      <div class="data-table">
        <div class="table-header codes-grid">
          <span>代码</span>
          <span>告警名称</span>
          <span>等级</span>
        </div>
        <div v-for="c in codes" :key="c.code" class="table-row codes-grid">
          <div class="table-cell font-num">{{ c.code }}</div>
          <div class="table-cell name-col">{{ c.name }}</div>
          <div class="table-cell level-cell">
            <NfSelect
              v-model="c.level"
              :options="levelOptions"
              compact
              class="level-select"
            />
          </div>
        </div>
      </div>
    </section>

    <!-- Section 2: Device type rules (tabs) -->
    <section class="rules-section">
      <div class="section-header">
        <h2 class="section-title">设备类型规则</h2>
        <p class="section-hint">选择每种设备类型启用的告警代码（未选中的代码上报时会被忽略）</p>
      </div>

      <div class="tabs-bar">
        <button
          v-for="tab in deviceTabs"
          :key="tab.value"
          class="tab-btn"
          :class="{ active: activeTab === tab.value }"
          @click="activeTab = tab.value"
        >
          {{ tab.label }}
          <span class="tab-count">{{ tabEnabledCount(tab.value) }}</span>
        </button>
      </div>

      <div class="tab-actions">
        <button class="btn-link" @click="selectAll">全选</button>
        <button class="btn-link" @click="selectNone">清空</button>
        <button class="btn-link" @click="copyFromPrevious">复制上一个 Tab</button>
      </div>

      <div class="checkbox-grid">
        <label
          v-for="c in codes"
          :key="c.code"
          class="check-item"
          :class="{ checked: isChecked(activeTab, c.code) }"
        >
          <input
            type="checkbox"
            :checked="isChecked(activeTab, c.code)"
            @change="toggle(activeTab, c.code, $event.target.checked)"
          />
          <span class="check-code font-num">[{{ c.code }}]</span>
          <span class="check-name">{{ c.name }}</span>
          <span
            class="check-level"
            :style="alarmLevelStyle(c.level)"
          >{{ alarmLevelLabel(c.level) }}</span>
        </label>
      </div>
    </section>

    <!-- Save toast -->
    <div v-if="toastVisible" class="save-toast" :class="{ error: toastIsError }">
      {{ toastMessage }}
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { Settings, CheckSquare, Save } from 'lucide-vue-next'
import { api } from '../api'
import NfSelect from '../components/NfSelect.vue'
import { ALARM_LEVELS, alarmLevelLabel, alarmLevelStyle } from '../utils/constants'

const codes = ref([]) // [{ code, name, level }]
const rules = reactive({}) // { device_type: { alarm_code: true } }
const saving = ref(false)

const deviceTabs = [
  { value: 'channel_machine',  label: '信道机' },
  { value: 'proximal_machine', label: '近端机' },
  { value: 'remote_machine',   label: '远端机' },
  { value: 'combiner',         label: '合路器' },
]
const activeTab = ref(deviceTabs[0].value)

const levelOptions = ALARM_LEVELS.map((l) => ({ value: l.value, label: l.label }))

const toastVisible = ref(false)
const toastMessage = ref('')
const toastIsError = ref(false)

function showToast(msg, isError = false) {
  toastMessage.value = msg
  toastIsError.value = isError
  toastVisible.value = true
  setTimeout(() => { toastVisible.value = false }, 2500)
}

function ensureTab(type) {
  if (!rules[type]) rules[type] = {}
}

function isChecked(type, code) {
  return !!(rules[type] && rules[type][code])
}

function toggle(type, code, checked) {
  ensureTab(type)
  if (checked) rules[type][code] = true
  else delete rules[type][code]
}

function selectAll() {
  ensureTab(activeTab.value)
  for (const c of codes.value) rules[activeTab.value][c.code] = true
}

function selectNone() {
  ensureTab(activeTab.value)
  rules[activeTab.value] = {}
}

function copyFromPrevious() {
  const idx = deviceTabs.findIndex((t) => t.value === activeTab.value)
  if (idx <= 0) return
  const prev = deviceTabs[idx - 1].value
  ensureTab(activeTab.value)
  rules[activeTab.value] = { ...(rules[prev] || {}) }
}

function tabEnabledCount(type) {
  const r = rules[type]
  return r ? Object.keys(r).length : 0
}

const enabledRulesCount = computed(() => {
  return deviceTabs.reduce((sum, t) => sum + tabEnabledCount(t.value), 0)
})

async function load() {
  const [codeData, ruleData] = await Promise.all([
    api.get('/api/alarm-codes'),
    api.get('/api/alarm-rules'),
  ])
  codes.value = codeData.map((c) => ({ code: c.code, name: c.name, level: c.level }))
  // Initialize rules map
  for (const t of deviceTabs) rules[t.value] = {}
  for (const r of ruleData) {
    if (!rules[r.device_type]) rules[r.device_type] = {}
    if (r.enabled) rules[r.device_type][r.alarm_code] = true
  }
}

async function save() {
  saving.value = true
  try {
    const payload = {
      codes: codes.value.map((c) => ({ code: c.code, level: c.level })),
      rules: [],
    }
    for (const t of deviceTabs) {
      const r = rules[t.value] || {}
      for (const code of Object.keys(r)) {
        payload.rules.push({
          device_type: t.value,
          alarm_code: code,
          enabled: true,
        })
      }
    }
    const res = await api.put('/api/alarm-rules', payload)
    showToast(`已保存（等级 ${res.codes_updated} 项，规则 ${res.rules_saved} 条）`)
  } catch (e) {
    showToast('保存失败', true)
  } finally {
    saving.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.rules-page { padding: 24px 32px; }

/* Page Header */
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}
.page-title {
  font-size: 24px;
  font-weight: 600;
  color: var(--text);
  display: flex;
  align-items: center;
  gap: 12px;
}
.page-title::before {
  content: '';
  width: 4px;
  height: 28px;
  background: var(--accent);
  border-radius: 2px;
}
.header-stats {
  display: flex;
  align-items: center;
  gap: 12px;
}
.stat-chip {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 14px;
  border-radius: var(--radius-btn);
  background: var(--white);
  border: 1px solid var(--border);
  font-size: 13px;
  color: var(--text-2);
}
.stat-num { font-family: var(--font-num); font-weight: 600; color: var(--text); }

.btn-primary {
  height: 40px;
  padding: 0 24px;
  background: var(--black);
  color: var(--bg);
  border: none;
  border-radius: var(--radius-btn);
  font-size: 14px;
  font-weight: 550;
  font-family: var(--font-cn);
  cursor: pointer;
  transition: all var(--duration) var(--ease);
  display: inline-flex;
  align-items: center;
  gap: 8px;
}
.btn-primary:hover:not(:disabled) { opacity: 0.85; }
.btn-primary:disabled { opacity: 0.4; cursor: not-allowed; }

.btn-link {
  background: none;
  border: none;
  color: var(--accent);
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  font-family: var(--font-cn);
  padding: 4px 10px;
  border-radius: 6px;
}
.btn-link:hover { background: var(--accent-bg); }

/* Sections */
.rules-section {
  margin-bottom: 32px;
  padding: 24px;
  background: var(--white);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
}
.section-header { margin-bottom: 16px; }
.section-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--text);
  margin-bottom: 4px;
}
.section-hint {
  font-size: 13px;
  color: var(--text-3);
}

/* Codes table */
.data-table { width: 100%; }
.codes-grid {
  display: grid;
  grid-template-columns: 100px 1fr 160px;
  padding: 10px 16px;
  align-items: center;
}
.table-header.codes-grid {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-3);
  letter-spacing: 0.3px;
  border-bottom: 1px solid var(--border);
}
.table-row.codes-grid {
  border-bottom: 1px solid var(--border-light);
  transition: background var(--duration) var(--ease);
}
.table-row.codes-grid:hover { background: var(--surface-hover); }
.table-cell {
  font-size: 14px;
  color: var(--text);
}
.table-cell.name-col { font-weight: 500; }
.font-num { font-family: var(--font-num); }
.level-cell { display: flex; justify-content: flex-end; }
.level-select { width: 140px; }

/* Tabs */
.tabs-bar {
  display: flex;
  gap: 4px;
  border-bottom: 1px solid var(--border);
  margin-bottom: 16px;
}
.tab-btn {
  background: none;
  border: none;
  padding: 10px 20px;
  font-size: 14px;
  font-family: var(--font-cn);
  color: var(--text-3);
  cursor: pointer;
  border-bottom: 2px solid transparent;
  transition: all var(--duration) var(--ease);
  display: inline-flex;
  align-items: center;
  gap: 8px;
}
.tab-btn:hover { color: var(--text); }
.tab-btn.active {
  color: var(--accent);
  border-bottom-color: var(--accent);
  font-weight: 600;
}
.tab-count {
  display: inline-block;
  min-width: 20px;
  padding: 0 6px;
  background: var(--border-light);
  color: var(--text-3);
  border-radius: 10px;
  font-size: 11px;
  font-family: var(--font-num);
  font-weight: 600;
}
.tab-btn.active .tab-count { background: var(--accent-bg); color: var(--accent); }

.tab-actions {
  display: flex;
  gap: 4px;
  margin-bottom: 12px;
}

/* Checkbox grid */
.checkbox-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 8px;
}
.check-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 14px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: all var(--duration) var(--ease);
  background: var(--bg);
}
.check-item:hover { border-color: var(--text-3); }
.check-item.checked {
  border-color: var(--accent);
  background: var(--accent-bg);
}
.check-item input[type='checkbox'] {
  width: 16px;
  height: 16px;
  accent-color: var(--accent);
  cursor: pointer;
}
.check-code {
  color: var(--text-3);
  font-size: 12px;
  min-width: 32px;
}
.check-name {
  flex: 1;
  font-size: 13px;
  color: var(--text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.check-level {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 8px;
  font-size: 11px;
  font-weight: 600;
}

/* Save toast */
.save-toast {
  position: fixed;
  bottom: 32px;
  right: 32px;
  padding: 12px 20px;
  background: var(--text);
  color: var(--white);
  border-radius: var(--radius-btn);
  font-size: 13px;
  box-shadow: var(--shadow-dropdown);
  z-index: 1000;
  animation: slide-in 0.25s var(--ease);
}
.save-toast.error { background: var(--danger); }
@keyframes slide-in {
  from { transform: translateX(20px); opacity: 0; }
  to { transform: translateX(0); opacity: 1; }
}
</style>

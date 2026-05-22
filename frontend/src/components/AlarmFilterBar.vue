<!--
  AlarmFilterBar.vue — 告警中心通用过滤工具栏 (v0.6 B.15, 2026-05-22)
  跨 overview/realtime/history 复用 — 通过 show-* props 控制各组开关
  v-model: { statuses: string[], severities: string[], systemIds: number[], suppress: 'hidden'|'mark'|'only' }
  系统数 <=1 时不渲染系统组 (单系统场景信息冗余)
-->
<template>
  <div class="alarm-filter-bar">
    <!-- 状态 -->
    <div class="filter-group" v-if="showStatuses">
      <span class="filter-label">状态:</span>
      <button
        v-for="opt in statusOpts" :key="opt.value"
        type="button"
        class="chip"
        :class="{ active: isStatusActive(opt.value) }"
        @click="toggleStatus(opt.value)"
      >
        {{ opt.label }}<span class="chip-count" v-if="opt.count != null">({{ opt.count }})</span>
      </button>
    </div>

    <!-- 严重度 -->
    <div class="filter-group" v-if="showSeverities">
      <span class="filter-label">严重度:</span>
      <button
        v-for="opt in severityOpts" :key="opt.value"
        type="button"
        class="chip sev-chip"
        :class="{ active: isSeverityActive(opt.value), [`sev-${opt.value}`]: true }"
        @click="toggleSeverity(opt.value)"
      >
        <span class="sev-dot" :class="`sev-dot-${opt.value}`"></span>{{ opt.label }}
      </button>
    </div>

    <!-- 系统 (单系统时隐藏) -->
    <div class="filter-group" v-if="showSystems && systems.length > 1">
      <span class="filter-label">系统:</span>
      <button
        v-for="sys in systems" :key="sys.id"
        type="button"
        class="chip"
        :class="{ active: isSystemActive(sys.id) }"
        @click="toggleSystem(sys.id)"
      >{{ sys.name }}</button>
    </div>

    <!-- 降噪 三态 -->
    <div class="filter-group" v-if="showSuppress">
      <span class="filter-label">降噪:</span>
      <select class="suppress-select"
              :value="modelValue.suppress || 'hidden'"
              @change="setField('suppress', $event.target.value)">
        <option value="hidden">隐藏被压</option>
        <option value="mark">显示标记</option>
        <option value="only">仅看被压</option>
      </select>
    </div>

    <slot name="trailing" />
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  modelValue: {
    type: Object,
    default: () => ({ statuses: [], severities: [], systemIds: [], suppress: 'hidden' }),
  },
  showStatuses: { type: Boolean, default: false },
  showSeverities: { type: Boolean, default: false },
  showSystems: { type: Boolean, default: true },
  showSuppress: { type: Boolean, default: true },
  systems: { type: Array, default: () => [] },     // [{id, name}]
  statusOpts: { type: Array, default: () => [] },  // [{value, label, count?}]
})

const emit = defineEmits(['update:modelValue'])

const severityOpts = computed(() => [
  { value: 'critical', label: '严重' },
  { value: 'high',     label: '高' },
  { value: 'medium',   label: '中' },
  { value: 'low',      label: '低' },
])

function isStatusActive(v) { return (props.modelValue.statuses || []).includes(v) }
function isSeverityActive(v) { return (props.modelValue.severities || []).includes(v) }
function isSystemActive(v) { return (props.modelValue.systemIds || []).includes(v) }

function setField(key, value) {
  emit('update:modelValue', { ...props.modelValue, [key]: value })
}
function toggleInArray(key, value) {
  const arr = [...(props.modelValue[key] || [])]
  const i = arr.indexOf(value)
  if (i >= 0) arr.splice(i, 1)
  else arr.push(value)
  setField(key, arr)
}
function toggleStatus(v)   { toggleInArray('statuses', v) }
function toggleSeverity(v) { toggleInArray('severities', v) }
function toggleSystem(v)   { toggleInArray('systemIds', v) }
</script>

<style scoped>
.alarm-filter-bar {
  display: flex; flex-wrap: wrap; align-items: center;
  gap: 14px 18px;
  padding: 10px 12px;
  background: var(--surface, #f8fafc);
  border: 1px solid var(--border-light, #e5e7eb);
  border-radius: 6px;
  margin-top: 10px;
}
.filter-group {
  display: inline-flex; align-items: center; gap: 6px;
  flex-wrap: wrap;
}
.filter-label {
  font-size: 12px; color: var(--text-3, #6b7280);
  white-space: nowrap;
}
.chip {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 4px 10px; font-size: 12.5px;
  border: 1px solid var(--border, #d1d5db);
  background: var(--white, #fff);
  border-radius: 14px; cursor: pointer;
  color: var(--text-2, #4b5563);
  transition: border-color 0.15s, background 0.15s, color 0.15s;
  user-select: none;
  line-height: 1.4;
}
.chip:hover { border-color: var(--primary, #2563eb); color: var(--text, #1f2937); }
.chip.active {
  background: var(--primary, #2563eb);
  border-color: var(--primary, #2563eb);
  color: #fff;
}
.chip.active .chip-count { color: rgba(255,255,255,0.8); }
.chip-count {
  font-size: 11px; color: var(--text-3, #9ca3af); margin-left: 2px;
}
.sev-chip { padding-left: 8px; }
.sev-dot {
  width: 8px; height: 8px; border-radius: 50%;
  display: inline-block;
}
.sev-dot-critical { background: #dc2626; }
.sev-dot-high     { background: #f97316; }
.sev-dot-medium   { background: #f59e0b; }
.sev-dot-low      { background: #10b981; }
.suppress-select {
  font-size: 12.5px;
  padding: 4px 8px;
  border: 1px solid var(--border, #d1d5db);
  border-radius: 4px;
  background: var(--white, #fff);
  color: var(--text-2, #4b5563);
  cursor: pointer;
}
</style>

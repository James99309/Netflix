<!--
  TrajectoryQueryBar.vue — 历史轨迹查询配置浮窗
  HT-S4.1 (2026-05-28): 从 chrome 横条改成内部浮窗 + head 折叠 + 玻璃主题.
  父组件可通过 ref + collapse() 方法在查询后自动折叠.

  Props:
    selectedDeviceIds: number[]                  受控目标 ≤3
    timeRange: { mode, preset?, start?, end? }   受控时间范围
    devices: Array<Device>                        全设备列表 (供"+"按钮搜索, 名称解析)

  Emits:
    update:selectedDeviceIds (ids)
    update:timeRange (range)
    query  ()                                     用户点查询按钮

  Expose:
    collapse ()                                   父组件查询后调, 自动折叠 head
-->
<template>
  <div class="trajectory-query-bar lmg-panel" :class="{ collapsed }">
    <button class="qb-head" @click="collapsed = !collapsed" type="button">
      <span class="qb-head-title">查询配置</span>
      <span v-if="collapsed && summary" class="qb-head-summary">{{ summary }}</span>
      <span class="qb-head-chev">{{ collapsed ? '▾' : '▴' }}</span>
    </button>

    <div v-if="!collapsed" class="qb-body">
      <div class="qb-section">
        <label class="qb-label">目标</label>
        <div class="qb-chips">
          <span v-for="id in selectedDeviceIds" :key="id" class="qb-chip">
            <span class="qb-chip-name">{{ deviceName(id) }}</span>
            <button class="qb-chip-x" @click="removeTarget(id)" title="移除" type="button">×</button>
          </span>
          <button
            v-if="selectedDeviceIds.length < 3"
            class="qb-add"
            @click="addOpen = !addOpen"
            type="button"
          >+ 添加</button>
          <small v-else class="qb-full">已达 3 个上限</small>
        </div>
        <div v-if="addOpen" class="qb-add-dropdown" @click.stop>
          <input v-model="addSearch" placeholder="搜索设备..." class="qb-add-search" />
          <ul class="qb-add-list">
            <li v-for="d in addCandidates" :key="d.device_id" @click="addTarget(d.device_id)">
              {{ d.name }} <small>{{ d.device_code }}</small>
            </li>
            <li v-if="!addCandidates.length" class="qb-add-empty">无匹配</li>
          </ul>
        </div>
      </div>

      <div class="qb-section">
        <label class="qb-label">时间范围</label>
        <div class="qb-presets">
          <button
            v-for="p in PRESETS"
            :key="p.value"
            class="qb-preset"
            :class="{ active: timeRange.mode === 'preset' && timeRange.preset === p.value }"
            @click="selectPreset(p.value)"
            type="button"
          >{{ p.label }}</button>
          <button
            class="qb-preset"
            :class="{ active: timeRange.mode === 'custom' }"
            @click="customOpen = !customOpen"
            type="button"
          >自定义</button>
        </div>
        <div v-if="customOpen" class="qb-custom">
          <input type="datetime-local" v-model="customStart" />
          <span class="qb-custom-sep">—</span>
          <input type="datetime-local" v-model="customEnd" />
          <button class="qb-custom-apply" @click="applyCustom" type="button">应用</button>
        </div>
      </div>

      <button class="qb-go" :disabled="!canQuery" @click="$emit('query')" type="button">
        ▶ 查询
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'

const props = defineProps({
  selectedDeviceIds: { type: Array, default: () => [] },
  timeRange: { type: Object, default: () => ({ mode: 'preset', preset: '24h' }) },
  devices: { type: Array, default: () => [] },
})

const emit = defineEmits(['update:selectedDeviceIds', 'update:timeRange', 'query'])

const PRESETS = [
  { value: '1h', label: '近 1h' },
  { value: '6h', label: '近 6h' },
  { value: '24h', label: '近 24h' },
  { value: '7d', label: '近 7d' },
]

const collapsed = ref(false)
const addOpen = ref(false)
const addSearch = ref('')
const customOpen = ref(false)
const customStart = ref('')
const customEnd = ref('')

const deviceMap = computed(() => {
  const m = new globalThis.Map()
  for (const d of props.devices) m.set(d.device_id, d)
  return m
})

function deviceName(id) {
  return deviceMap.value.get(id)?.name || `设备 ${id}`
}

const summary = computed(() => {
  const n = props.selectedDeviceIds.length
  const tr = props.timeRange?.mode === 'preset' ? props.timeRange.preset : '自定义'
  return n > 0 ? `${n} 目标 · ${tr}` : ''
})

const addCandidates = computed(() => {
  const q = addSearch.value.trim().toLowerCase()
  return props.devices.filter(d => {
    if (props.selectedDeviceIds.includes(d.device_id)) return false
    if (!q) return true
    return (`${d.name || ''} ${d.device_code || ''}`).toLowerCase().includes(q)
  }).slice(0, 20)
})

function addTarget(id) {
  if (props.selectedDeviceIds.length >= 3) return
  emit('update:selectedDeviceIds', [...props.selectedDeviceIds, id])
  addOpen.value = false
  addSearch.value = ''
}

function removeTarget(id) {
  emit('update:selectedDeviceIds', props.selectedDeviceIds.filter(x => x !== id))
}

function selectPreset(preset) {
  emit('update:timeRange', { mode: 'preset', preset })
  customOpen.value = false
}

function applyCustom() {
  if (!customStart.value || !customEnd.value) return
  emit('update:timeRange', {
    mode: 'custom',
    start: new Date(customStart.value).toISOString(),
    end: new Date(customEnd.value).toISOString(),
  })
  customOpen.value = false
}

const canQuery = computed(() => props.selectedDeviceIds.length > 0 && props.timeRange?.mode)

// HT-S4.1: 父组件 ref.collapse() 调用, 查询后自动折叠
defineExpose({
  collapse: () => { collapsed.value = true },
})
</script>

<style scoped>
.trajectory-query-bar {
  width: 320px;
  font-size: 13px;
  overflow: hidden;
  position: relative;
}
.trajectory-query-bar.collapsed { width: 280px; }

.qb-head {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding: 10px 14px;
  border: 0;
  background: transparent;
  cursor: pointer;
  font-size: 13px;
  color: var(--lmg-text-primary);
}
.qb-head-title { flex: 1; text-align: left; font-weight: 600; }
.qb-head-summary { color: var(--lmg-text-muted); font-size: 11px; }
.qb-head-chev { color: var(--lmg-text-muted); font-size: 10px; }

.qb-body {
  padding: 12px 14px 12px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  border-top: 1px solid rgba(15,23,42,0.06);
}

.qb-section {
  display: flex;
  flex-direction: column;
  gap: 6px;
  position: relative;
}
.qb-label {
  color: var(--lmg-text-muted);
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

/* 目标 chip */
.qb-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  align-items: center;
}
.qb-chip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 8px;
  background: var(--lmg-accent-soft);
  border: 1px solid var(--lmg-accent);
  border-radius: 12px;
  font-size: 11px;
  color: var(--lmg-accent-strong);
}
.qb-chip-x {
  border: 0;
  background: transparent;
  color: var(--lmg-accent-strong);
  cursor: pointer;
  font-size: 14px;
  padding: 0 2px;
  line-height: 1;
}
.qb-chip-x:hover { color: var(--lmg-text-on-accent); background: var(--lmg-accent); border-radius: 50%; }

.qb-add {
  padding: 3px 10px;
  border: 1px dashed var(--lmg-accent);
  background: transparent;
  color: var(--lmg-accent-strong);
  border-radius: 12px;
  cursor: pointer;
  font-size: 11px;
}
.qb-add:hover { background: var(--lmg-accent-soft); }

.qb-full { color: var(--lmg-text-muted); font-size: 11px; }

.qb-add-dropdown {
  position: absolute;
  top: calc(100% + 6px);
  left: 0;
  right: 0;
  background: rgba(255,255,255,0.96);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border: 1px solid rgba(15,23,42,0.08);
  border-radius: 8px;
  box-shadow: 0 4px 12px rgba(8,15,40,0.10);
  z-index: 50;
  overflow: hidden;
}
.qb-add-search {
  width: 100%;
  padding: 6px 10px;
  border: 0;
  border-bottom: 1px solid rgba(15,23,42,0.06);
  font-size: 13px;
  box-sizing: border-box;
  background: transparent;
  color: var(--lmg-text-primary);
  outline: none;
}
.qb-add-list {
  list-style: none;
  margin: 0;
  padding: 4px 0;
  max-height: 240px;
  overflow-y: auto;
}
.qb-add-list li {
  padding: 6px 12px;
  cursor: pointer;
  font-size: 13px;
  color: var(--lmg-text-primary);
}
.qb-add-list li:hover { background: var(--lmg-hover-bg); }
.qb-add-list li small { color: var(--lmg-text-muted); font-size: 11px; margin-left: 6px; }
.qb-add-empty { color: var(--lmg-text-muted); text-align: center; cursor: default !important; }
.qb-add-empty:hover { background: transparent !important; }

/* 时间 preset */
.qb-presets {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}
.qb-preset {
  padding: 4px 10px;
  border: 1px solid rgba(15,23,42,0.08);
  background: rgba(255,255,255,0.6);
  border-radius: 6px;
  font-size: 11px;
  cursor: pointer;
  color: var(--lmg-text-primary);
}
.qb-preset:hover { background: var(--lmg-hover-bg); }
.qb-preset.active {
  background: var(--lmg-accent);
  color: var(--lmg-text-on-accent);
  border-color: var(--lmg-accent);
}

.qb-custom {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  align-items: center;
}
.qb-custom input {
  font-size: 11px;
  padding: 3px 6px;
  border: 1px solid rgba(15,23,42,0.08);
  border-radius: 4px;
  background: rgba(255,255,255,0.6);
  color: var(--lmg-text-primary);
  flex: 1;
  min-width: 0;
}
.qb-custom-sep { color: var(--lmg-text-muted); }
.qb-custom-apply {
  padding: 3px 10px;
  background: var(--lmg-status-online);
  color: #fff;
  border: 0;
  border-radius: 4px;
  cursor: pointer;
  font-size: 11px;
}

.qb-go {
  width: 100%;
  padding: 8px 18px;
  background: var(--lmg-accent);
  color: var(--lmg-text-on-accent);
  border: 0;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  margin-top: 4px;
  transition: background 0.15s, opacity 0.15s;
}
.qb-go:hover:not(:disabled) { background: var(--lmg-accent-strong); }
.qb-go:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}
</style>

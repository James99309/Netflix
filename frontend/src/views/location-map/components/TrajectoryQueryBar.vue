<!--
  TrajectoryQueryBar.vue — 历史轨迹顶部查询条.
  spec §2.3

  Props:
    selectedDeviceIds: number[]                  受控目标 ≤3
    timeRange: { mode, preset?, start?, end? }   受控时间范围
    devices: Array<Device>                        全设备列表 (供"+"按钮搜索, 名称解析)

  Emits:
    update:selectedDeviceIds (ids)
    update:timeRange (range)
    query  ()                                     用户点查询按钮
-->
<template>
  <div class="trajectory-query-bar">
    <div class="qb-section qb-targets">
      <label class="qb-label">目标:</label>
      <div class="qb-chips">
        <span v-for="id in selectedDeviceIds" :key="id" class="qb-chip">
          <span class="qb-chip-name">{{ deviceName(id) }}</span>
          <button class="qb-chip-x" @click="removeTarget(id)" title="移除">×</button>
        </span>
        <button class="qb-add" v-if="selectedDeviceIds.length < 3" @click="addOpen = !addOpen">+ 添加</button>
        <small v-else class="qb-full">已达 3 个上限</small>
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
    </div>

    <div class="qb-section qb-time">
      <label class="qb-label">时间:</label>
      <div class="qb-presets">
        <button v-for="p in PRESETS" :key="p.value"
                class="qb-preset"
                :class="{ active: timeRange.mode === 'preset' && timeRange.preset === p.value }"
                @click="selectPreset(p.value)">{{ p.label }}</button>
        <button class="qb-preset" :class="{ active: timeRange.mode === 'custom' }" @click="customOpen = !customOpen">自定义</button>
      </div>
      <div v-if="customOpen" class="qb-custom">
        <input type="datetime-local" v-model="customStart" />
        <span>—</span>
        <input type="datetime-local" v-model="customEnd" />
        <button class="qb-custom-apply" @click="applyCustom">应用</button>
      </div>
    </div>

    <button class="qb-go" :disabled="!canQuery" @click="$emit('query')">查询</button>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'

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
</script>

<style scoped>
.trajectory-query-bar {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 8px 16px;
  background: #fff;
  border-bottom: 1px solid #e5e7eb;
  font-size: 13px;
  position: relative;
}

.qb-section { display: inline-flex; align-items: center; gap: 8px; position: relative; }
.qb-label { color: #6b7280; font-size: 12px; }

.qb-chips { display: inline-flex; gap: 4px; align-items: center; }
.qb-chip {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 4px 8px; background: #eff6ff; border: 1px solid #bfdbfe; border-radius: 4px;
  font-size: 12px; color: #1e40af;
}
.qb-chip-x {
  border: 0; background: transparent; color: #1e40af; cursor: pointer; font-size: 14px;
  padding: 0 2px;
}
.qb-add {
  padding: 4px 10px; border: 1px dashed #93c5fd; background: #fff; color: #2563eb;
  border-radius: 4px; cursor: pointer; font-size: 12px;
}
.qb-full { color: #9ca3af; font-size: 11px; }
.qb-add-dropdown {
  position: absolute; top: 38px; left: 60px;
  width: 240px; background: #fff; border: 1px solid #e5e7eb; border-radius: 6px;
  box-shadow: 0 4px 12px rgba(0,0,0,0.1); z-index: 50;
}
.qb-add-search {
  width: 100%; padding: 6px 10px; border: 0; border-bottom: 1px solid #f3f4f6;
  font-size: 13px; box-sizing: border-box;
}
.qb-add-list { list-style: none; margin: 0; padding: 4px 0; max-height: 240px; overflow-y: auto; }
.qb-add-list li {
  padding: 6px 12px; cursor: pointer; font-size: 13px;
}
.qb-add-list li:hover { background: #f3f4f6; }
.qb-add-list li small { color: #9ca3af; font-size: 11px; margin-left: 6px; }
.qb-add-empty { color: #9ca3af; text-align: center; cursor: default; }

.qb-presets { display: inline-flex; gap: 4px; }
.qb-preset {
  padding: 4px 10px; border: 1px solid #d1d5db; background: #fff; border-radius: 4px;
  font-size: 12px; cursor: pointer;
}
.qb-preset.active { background: #2563eb; color: #fff; border-color: #2563eb; }
.qb-custom {
  display: inline-flex; gap: 4px; align-items: center; margin-left: 8px;
}
.qb-custom input { font-size: 12px; padding: 3px 6px; border: 1px solid #d1d5db; border-radius: 4px; }
.qb-custom-apply {
  padding: 4px 10px; background: #10b981; color: #fff; border: 0; border-radius: 4px;
  cursor: pointer; font-size: 12px;
}

.qb-go {
  margin-left: auto;
  padding: 6px 18px; background: #2563eb; color: #fff; border: 0; border-radius: 6px;
  font-size: 13px; cursor: pointer;
}
.qb-go:disabled { background: #d1d5db; cursor: not-allowed; }
</style>

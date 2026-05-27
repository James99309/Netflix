<!--
  DeviceListPanel.vue — 实时定位左侧设备列表 + chip filters + 搜索 + 多选跟踪.
  spec §3.9.

  Props:
    devices: Array<Device>              — 全量设备 (含 position / status / icon_asset)
    mode: 'outdoor' | 'indoor'          — 当前模式 (影响默认折叠 + 列表项 floor 标签显示)
    productTypes: Array<{id,name}>
    systems: Array<{id,name}>
    areas: Array<{id,name}>
    collapsed: boolean                  — 受控折叠态

  Emits:
    update:collapsed (bool)
    hover-device (deviceId | null)
    click-device (deviceId)             — 单击列表项: viewport 飞 + 开抽屉 (父组件做)
-->
<template>
  <aside
    class="device-list-panel"
    :class="{ collapsed }"
  >
    <button class="device-list-panel__toggle" @click="$emit('update:collapsed', !collapsed)">
      <span v-if="collapsed">▶</span>
      <span v-else>◀</span>
    </button>

    <div v-if="!collapsed" class="device-list-panel__body">
      <div class="device-list-panel__head">
        <input
          v-model="search"
          class="device-list-panel__search"
          placeholder="搜索设备名/编号..."
        />
      </div>

      <div class="device-list-panel__filters">
        <details open class="filter-group">
          <summary>类型 ({{ filterTypes.size || '全部' }})</summary>
          <div class="filter-chips">
            <button
              v-for="pt in productTypes"
              :key="pt.id"
              class="chip"
              :class="{ active: filterTypes.has(pt.id) }"
              @click="toggleFilter('types', pt.id)"
            >{{ pt.name }}</button>
          </div>
        </details>

        <details class="filter-group">
          <summary>状态 ({{ filterStatuses.size || '全部' }})</summary>
          <div class="filter-chips">
            <button
              v-for="s in STATUSES"
              :key="s.value"
              class="chip chip--status"
              :class="[`chip--${s.value}`, { active: filterStatuses.has(s.value) }]"
              @click="toggleFilter('statuses', s.value)"
            >{{ s.label }}</button>
          </div>
        </details>

        <details class="filter-group">
          <summary>系统 ({{ filterSystems.size || '全部' }})</summary>
          <div class="filter-chips">
            <button
              v-for="s in systems"
              :key="s.id"
              class="chip"
              :class="{ active: filterSystems.has(s.id) }"
              @click="toggleFilter('systems', s.id)"
            >{{ s.name }}</button>
          </div>
        </details>

        <details class="filter-group">
          <summary>区域 ({{ filterAreas.size || '全部' }})</summary>
          <div class="filter-chips">
            <button
              v-for="a in areas"
              :key="a.id"
              class="chip"
              :class="{ active: filterAreas.has(a.id) }"
              @click="toggleFilter('areas', a.id)"
            >{{ a.name }}</button>
          </div>
        </details>
      </div>

      <div class="device-list-panel__counter">{{ filtered.length }} / {{ devices.length }}</div>

      <ul class="device-list">
        <li
          v-for="d in filtered"
          :key="d.device_id"
          class="device-list__item"
          :class="{ tracked: tracking.isTracked(d.device_id), primary: tracking.isPrimary(d.device_id) }"
          @mouseenter="$emit('hover-device', d.device_id)"
          @mouseleave="$emit('hover-device', null)"
        >
          <input
            type="checkbox"
            class="device-list__checkbox"
            :checked="isItemChecked(d)"
            :disabled="!isItemChecked(d) && isItemDisabled(d)"
            @change="toggleTrack(d)"
            @click.stop
          />
          <span class="device-list__icon" v-html="getIcon(d)"></span>
          <span class="device-list__name" @click.stop="$emit('click-device', d.device_id)">{{ d.name }}</span>
          <span :class="['device-list__status-dot', `is-${d._status}`]"></span>
          <span v-if="mode === 'indoor' && d._floorLabel" class="device-list__floor">{{ d._floorLabel }}</span>
        </li>
        <li v-if="filtered.length === 0" class="device-list__empty">无匹配设备</li>
      </ul>
    </div>
  </aside>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { useTrackingStore } from '../../../stores/tracking'

const props = defineProps({
  devices: { type: Array, default: () => [] },
  mode: { type: String, default: 'outdoor' },
  productTypes: { type: Array, default: () => [] },
  systems: { type: Array, default: () => [] },
  areas: { type: Array, default: () => [] },
  collapsed: { type: Boolean, default: false },
  // Sprint 2A: realtime 模式下 checkbox/单击 = addToTrack (Pinia useTrackingStore);
  //           history 模式下 = addToQuery (父组件通过 click-device emit 接收, 加到查询目标)
  clickAction: { type: String, default: 'addToTrack' }, // 'addToTrack' | 'addToQuery'
})

const emit = defineEmits(['update:collapsed', 'hover-device', 'click-device'])

const tracking = useTrackingStore()
const search = ref('')
const filterTypes = ref(new Set())
const filterStatuses = ref(new Set())
const filterSystems = ref(new Set())
const filterAreas = ref(new Set())

const STATUSES = [
  { value: 'online', label: '在线' },
  { value: 'alarm', label: '告警' },
  { value: 'offline', label: '离线' },
]

function toggleFilter(kind, value) {
  const ref_ = {
    types: filterTypes,
    statuses: filterStatuses,
    systems: filterSystems,
    areas: filterAreas,
  }[kind]
  const next = new Set(ref_.value)
  if (next.has(value)) next.delete(value); else next.add(value)
  ref_.value = next
}

// Sprint 2A: checkbox 状态因 clickAction 而异
function isItemChecked(d) {
  if (props.clickAction === 'addToTrack') return tracking.isTracked(d.device_id)
  // addToQuery: 由父组件 selectedDeviceIds 决定, 通过 prop 暗示. 这里简化用 hover-device 不存; 真正状态在父组件
  return false
}
function isItemDisabled(d) {
  if (props.clickAction === 'addToTrack') return tracking.isFull
  return false  // history 模式上限由父组件 (TrajectoryQueryBar) 判断 + 提示
}

function toggleTrack(d) {
  if (props.clickAction === 'addToTrack') {
    if (tracking.isTracked(d.device_id)) {
      tracking.untrack(d.device_id)
    } else {
      tracking.track(d.device_id)
      // 满了由 store 触发 lastFullError, 父组件 watch 后弹 toast
    }
  } else if (props.clickAction === 'addToQuery') {
    // history 模式: checkbox 等价于 click-device emit, 父组件管理 selectedDeviceIds
    emit('click-device', d.device_id)
  }
}

function _iconAssetHtml(iconAsset, size) {
  if (!iconAsset) return `<span class="rt-list__icon-placeholder">?</span>`
  const url = iconAsset.file_url || ''
  if (iconAsset.file_format === 'emoji' || url.startsWith('emoji:')) {
    const char = url.startsWith('emoji:') ? url.substring(6) : url
    const emojiPx = Math.round(size * 0.78)
    return `<span class="rt-list__icon-emoji" style="font-size:${emojiPx}px;line-height:1;">${char}</span>`
  }
  if (url) {
    return `<img class="rt-list__icon-img" src="${url}" width="${size}" height="${size}" alt="" />`
  }
  return `<span class="rt-list__icon-placeholder">?</span>`
}

function getIcon(d) {
  return _iconAssetHtml(d.icon_asset, 16)
}

const filtered = computed(() => {
  const q = search.value.trim().toLowerCase()
  return props.devices.filter(d => {
    if (q && !(`${d.name || ''} ${d.device_code || ''}`).toLowerCase().includes(q)) return false
    if (filterTypes.value.size && !filterTypes.value.has(d.product_type_id)) return false
    if (filterStatuses.value.size && !filterStatuses.value.has(d._status)) return false
    if (filterSystems.value.size && !filterSystems.value.has(d.system_id)) return false
    if (filterAreas.value.size && !filterAreas.value.has(d.area_id)) return false
    return true
  })
})

// 默认折叠规则 (spec §3.9): outdoor 折叠 / indoor 展开
watch(() => props.mode, (m) => {
  emit('update:collapsed', m === 'outdoor')
}, { immediate: false })
</script>

<style scoped>
.device-list-panel {
  position: relative;
  width: 280px;
  background: #fff;
  border-right: 1px solid #e5e7eb;
  display: flex;
  flex-direction: column;
  transition: width 0.15s ease;
}
.device-list-panel.collapsed { width: 28px; }

.device-list-panel__toggle {
  position: absolute;
  top: 8px;
  right: -14px;
  width: 14px;
  height: 28px;
  background: #fff;
  border: 1px solid #e5e7eb;
  border-left: 0;
  border-radius: 0 4px 4px 0;
  cursor: pointer;
  font-size: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2;
}

.device-list-panel__body {
  display: flex;
  flex-direction: column;
  height: 100%;
  overflow: hidden;
}

.device-list-panel__head { padding: 8px; border-bottom: 1px solid #f3f4f6; }
.device-list-panel__search {
  width: 100%;
  padding: 6px 10px;
  border: 1px solid #d1d5db;
  border-radius: 6px;
  font-size: 13px;
}

.device-list-panel__filters {
  padding: 8px;
  border-bottom: 1px solid #f3f4f6;
  max-height: 35%;
  overflow-y: auto;
}
.filter-group + .filter-group { margin-top: 6px; }
.filter-group summary {
  cursor: pointer;
  font-size: 12px;
  color: #6b7280;
  padding: 4px 0;
}
.filter-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-top: 4px;
}
.chip {
  padding: 3px 8px;
  border: 1px solid #d1d5db;
  background: #fff;
  border-radius: 12px;
  font-size: 11px;
  cursor: pointer;
}
.chip.active { background: #2563eb; color: #fff; border-color: #2563eb; }
.chip--status.chip--online.active { background: #10b981; border-color: #10b981; }
.chip--status.chip--alarm.active { background: #ef4444; border-color: #ef4444; }
.chip--status.chip--offline.active { background: #6b7280; border-color: #6b7280; }

.device-list-panel__counter {
  padding: 4px 12px;
  font-size: 11px;
  color: #9ca3af;
  border-bottom: 1px solid #f3f4f6;
}

.device-list {
  flex: 1;
  overflow-y: auto;
  margin: 0;
  padding: 0;
  list-style: none;
}
.device-list__item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  font-size: 13px;
  cursor: pointer;
  border-bottom: 1px solid #f9fafb;
}
.device-list__item:hover { background: #f9fafb; }
.device-list__item.tracked { background: #eff6ff; }
.device-list__item.primary { background: #dbeafe; font-weight: 600; }
.device-list__checkbox { margin: 0; cursor: pointer; }
.device-list__icon {
  display: inline-flex;
  width: 16px;
  height: 16px;
  align-items: center;
  justify-content: center;
}
.device-list__name { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.device-list__status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}
.device-list__status-dot.is-online { background: #10b981; }
.device-list__status-dot.is-alarm { background: #ef4444; animation: pulse 1.5s infinite; }
.device-list__status-dot.is-offline { background: #9ca3af; opacity: 0.5; }
.device-list__floor {
  font-size: 11px;
  color: #6b7280;
  padding: 1px 6px;
  background: #f3f4f6;
  border-radius: 3px;
}
.device-list__empty {
  padding: 32px 12px;
  text-align: center;
  color: #9ca3af;
  font-size: 12px;
}

@keyframes pulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50%      { opacity: 0.6; transform: scale(1.2); }
}
</style>

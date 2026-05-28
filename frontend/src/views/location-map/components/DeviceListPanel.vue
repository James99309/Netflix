<!--
  DeviceListPanel.vue — 实时定位左侧设备列表 + chip filters + 搜索 + 多选跟踪.
  S3.5 升级: 分组方式 dropdown + 视图模式 toggle + filter popover + 收起态竖条.
  spec §3.9 / §7.2 / §7.3.

  Props:
    devices: Array<Device>              — 全量设备 (含 position / status / icon_asset)
    mode: 'outdoor' | 'indoor'          — 当前模式 (影响默认折叠 + 列表项 floor 标签显示)
    productTypes: Array<{id,name}>
    systems: Array<{id,name}>
    areas: Array<{id,name}>
    collapsed: boolean                  — 受控折叠态
    clickAction: 'addToTrack'|'addToQuery'  — 实时定位/历史轨迹区分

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
    <button
      class="device-list-panel__toggle"
      :title="collapsed ? '展开列表' : '收起列表'"
      @click="$emit('update:collapsed', !collapsed)"
    >
      <span v-if="collapsed">▶</span>
      <span v-else>◀</span>
    </button>

    <!-- S3.5 特性 4: 收起态竖条 + 跟踪头像 stack -->
    <div v-if="collapsed" class="device-list-panel__rail" @click="$emit('update:collapsed', false)">
      <div class="rail-counter">≡{{ trackedCount > 0 ? trackedCount : '' }}</div>
      <div class="rail-avatars">
        <span
          v-for="d in trackedDevices.slice(0, 5)"
          :key="d.device_id"
          class="rail-avatar"
          v-html="getIcon(d, 14)"
          :title="d.name"
        ></span>
      </div>
    </div>

    <!-- 展开态 body -->
    <div v-else class="device-list-panel__body">
      <!-- 搜索 -->
      <div class="device-list-panel__head">
        <input
          v-model="search"
          class="device-list-panel__search"
          placeholder="搜索设备名/编号..."
        />
      </div>

      <!-- S3.5 特性 1+2: 分组方式 + 视图模式 一排 -->
      <div class="dlp-control-row">
        <select class="dlp-group-sel" v-model="groupBy" title="分组方式">
          <option value="flat">扁平</option>
          <option value="area">按区域</option>
          <option value="floor">按楼层</option>
          <option value="type">按类型</option>
          <option value="system">按系统</option>
        </select>
        <div class="dlp-view-toggle">
          <button :class="{ active: viewMode === 'list' }" @click="viewMode = 'list'" title="列表视图">⊟</button>
          <button :class="{ active: viewMode === 'card' }" @click="viewMode = 'card'" title="卡片视图">▦</button>
        </div>
      </div>

      <!-- S3.5 特性 3: 4 个 chip filter 按钮 (popover 触发) -->
      <div class="dlp-filters">
        <button
          v-for="f in FILTER_DEFS"
          :key="f.key"
          class="dlp-filter-btn"
          :class="{ active: getFilterSet(f.key).size > 0 }"
          @click.stop="toggleFilterPopover(f.key)"
        >
          {{ f.label }}
          <span v-if="getFilterSet(f.key).size > 0" class="dlp-filter-cnt">{{ getFilterSet(f.key).size }}</span>
          <span class="dlp-filter-chev">▾</span>
        </button>
      </div>

      <!-- Filter popover (一次只开一个) -->
      <div
        v-if="openFilterKey"
        class="dlp-filter-popover"
        @click.stop
      >
        <div class="dlp-fp-head">
          <span>{{ FILTER_DEFS.find(f => f.key === openFilterKey)?.label }}</span>
          <button class="dlp-fp-clear" @click="clearFilter(openFilterKey)" v-if="getFilterSet(openFilterKey).size > 0">清空</button>
          <button class="dlp-fp-close" @click="openFilterKey = null">×</button>
        </div>
        <div class="dlp-fp-chips">
          <button
            v-for="opt in filterOptions(openFilterKey)"
            :key="opt.value"
            class="chip"
            :class="[
              openFilterKey === 'statuses' ? `chip--${opt.value}` : 'chip--plain',
              { active: getFilterSet(openFilterKey).has(opt.value) }
            ]"
            @click="toggleFilter(openFilterKey, opt.value)"
          >{{ opt.label }}</button>
        </div>
      </div>

      <div class="device-list-panel__counter">{{ filtered.length }} / {{ devices.length }}</div>

      <!-- 列表主体: 按 groupBy 分组 -->
      <div class="device-list-wrap">
        <!-- 扁平模式 -->
        <template v-if="groupBy === 'flat'">
          <ul class="device-list" :class="`view-${viewMode}`">
            <li
              v-for="d in filtered"
              :key="d.device_id"
              class="device-list__item"
              :class="{
                tracked: clickAction === 'addToTrack' && tracking.isTracked(d.device_id),
                primary: clickAction === 'addToTrack' && tracking.isPrimary(d.device_id),
              }"
              @mouseenter="$emit('hover-device', d.device_id)"
              @mouseleave="$emit('hover-device', null)"
            >
              <div class="dli-main">
                <input
                  type="checkbox"
                  class="device-list__checkbox"
                  :checked="isItemChecked(d)"
                  :disabled="!isItemChecked(d) && isItemDisabled(d)"
                  @change="toggleTrack(d)"
                  @click.stop
                />
                <span class="device-list__icon" v-html="getIcon(d, 16)"></span>
                <span class="device-list__name" @click.stop="$emit('click-device', d.device_id)">{{ d.name }}</span>
                <span :class="['device-list__status-dot', `is-${d._status}`]"></span>
                <span v-if="mode === 'indoor' && d._floorLabel" class="device-list__floor">{{ d._floorLabel }}</span>
              </div>
              <!-- card 模式第二行 -->
              <div v-if="viewMode === 'card'" class="dli-sub">
                <span class="dli-pos">{{ shortPos(d) }}</span>
                <div v-if="d.battery_percent != null" class="dli-batt">
                  <div class="dli-batt-bar">
                    <div
                      class="dli-batt-fill"
                      :class="batteryColor(d.battery_percent)"
                      :style="{ width: d.battery_percent + '%' }"
                    ></div>
                  </div>
                  <span>{{ d.battery_percent }}%</span>
                </div>
              </div>
            </li>
            <li v-if="filtered.length === 0" class="device-list__empty">无匹配设备</li>
          </ul>
        </template>

        <!-- 分组模式: v-for 外层 div, v-if/ul 内层分开, 避免 v-if+v-for 同层 bug -->
        <template v-else>
          <div
            v-for="g in grouped"
            :key="g.key"
            class="dlp-group"
          >
            <div class="dlp-group-head" @click="toggleGroup(g.key)">
              <span class="dlp-group-chev">{{ isGroupOpen(g.key) ? '▾' : '▸' }}</span>
              <span class="dlp-group-name">{{ g.name }}</span>
              <span class="dlp-group-cnt">{{ g.items.length }}</span>
            </div>
            <ul v-if="isGroupOpen(g.key)" class="device-list" :class="`view-${viewMode}`">
              <li
                v-for="d in g.items"
                :key="d.device_id"
                class="device-list__item"
                :class="{
                  tracked: clickAction === 'addToTrack' && tracking.isTracked(d.device_id),
                  primary: clickAction === 'addToTrack' && tracking.isPrimary(d.device_id),
                }"
                @mouseenter="$emit('hover-device', d.device_id)"
                @mouseleave="$emit('hover-device', null)"
              >
                <div class="dli-main">
                  <input
                    type="checkbox"
                    class="device-list__checkbox"
                    :checked="isItemChecked(d)"
                    :disabled="!isItemChecked(d) && isItemDisabled(d)"
                    @change="toggleTrack(d)"
                    @click.stop
                  />
                  <span class="device-list__icon" v-html="getIcon(d, 16)"></span>
                  <span class="device-list__name" @click.stop="$emit('click-device', d.device_id)">{{ d.name }}</span>
                  <span :class="['device-list__status-dot', `is-${d._status}`]"></span>
                  <span v-if="mode === 'indoor' && d._floorLabel" class="device-list__floor">{{ d._floorLabel }}</span>
                </div>
                <div v-if="viewMode === 'card'" class="dli-sub">
                  <span class="dli-pos">{{ shortPos(d) }}</span>
                  <div v-if="d.battery_percent != null" class="dli-batt">
                    <div class="dli-batt-bar">
                      <div
                        class="dli-batt-fill"
                        :class="batteryColor(d.battery_percent)"
                        :style="{ width: d.battery_percent + '%' }"
                      ></div>
                    </div>
                    <span>{{ d.battery_percent }}%</span>
                  </div>
                </div>
              </li>
            </ul>
          </div>
          <div v-if="filtered.length === 0" class="device-list__empty">无匹配设备</div>
        </template>
      </div>
    </div>
  </aside>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useTrackingStore } from '../../../stores/tracking'

const props = defineProps({
  devices: { type: Array, default: () => [] },
  mode: { type: String, default: 'outdoor' },
  productTypes: { type: Array, default: () => [] },
  systems: { type: Array, default: () => [] },
  areas: { type: Array, default: () => [] },
  collapsed: { type: Boolean, default: false },
  // Sprint 2A: realtime 模式 checkbox/单击 = addToTrack (Pinia useTrackingStore);
  //           history 模式 = addToQuery (父组件通过 click-device emit 接收)
  clickAction: { type: String, default: 'addToTrack' }, // 'addToTrack' | 'addToQuery'
})

const emit = defineEmits(['update:collapsed', 'hover-device', 'click-device'])

const tracking = useTrackingStore()
const search = ref('')

// ===== S3.5 特性 1: groupBy + localStorage =====
const STORAGE_GROUP = 'lmg.list.groupBy'
const groupBy = ref('flat')
onMounted(() => {
  try {
    const v = localStorage.getItem(STORAGE_GROUP)
    if (v) groupBy.value = v
  } catch (_) {}
})
watch(groupBy, (v) => {
  try { localStorage.setItem(STORAGE_GROUP, v) } catch (_) {}
})

// ===== S3.5 特性 2: viewMode + localStorage =====
const STORAGE_VIEW = 'lmg.list.viewMode'
const viewMode = ref('list')
onMounted(() => {
  try {
    const v = localStorage.getItem(STORAGE_VIEW)
    if (v) viewMode.value = v
  } catch (_) {}
})
watch(viewMode, (v) => {
  try { localStorage.setItem(STORAGE_VIEW, v) } catch (_) {}
})

// ===== Filters =====
const filterTypes = ref(new Set())
const filterStatuses = ref(new Set())
const filterSystems = ref(new Set())
const filterAreas = ref(new Set())

const STATUSES = [
  { value: 'online', label: '在线' },
  { value: 'alarm', label: '告警' },
  { value: 'offline', label: '离线' },
]

const FILTER_DEFS = [
  { key: 'types',    label: '类型' },
  { key: 'statuses', label: '状态' },
  { key: 'systems',  label: '系统' },
  { key: 'areas',    label: '区域' },
]

const _filterRefMap = {
  types:    filterTypes,
  statuses: filterStatuses,
  systems:  filterSystems,
  areas:    filterAreas,
}

function getFilterSet(key) {
  return _filterRefMap[key].value
}

function filterOptions(key) {
  if (key === 'types')    return props.productTypes.map(t => ({ value: t.id,    label: t.name }))
  if (key === 'statuses') return STATUSES
  if (key === 'systems')  return props.systems.map(s  => ({ value: s.id,    label: s.name }))
  if (key === 'areas')    return props.areas.map(a    => ({ value: a.id,    label: a.name }))
  return []
}

function toggleFilter(key, value) {
  const r = _filterRefMap[key]
  const next = new Set(r.value)
  if (next.has(value)) next.delete(value); else next.add(value)
  r.value = next
}

function clearFilter(key) {
  _filterRefMap[key].value = new Set()
}

// ===== S3.5 特性 3: filter popover =====
const openFilterKey = ref(null)
function toggleFilterPopover(key) {
  openFilterKey.value = openFilterKey.value === key ? null : key
}

// ===== S3.5 特性 4: 收起态头像 (addToTrack 模式才有意义) =====
const trackedCount = computed(() =>
  props.clickAction === 'addToTrack' ? tracking.tracked.length : 0
)
const trackedDevices = computed(() => {
  if (props.clickAction !== 'addToTrack') return []
  return tracking.tracked
    .map(id => props.devices.find(d => d.device_id === id))
    .filter(Boolean)
})

// ===== Checkbox 状态因 clickAction 而异 (现状保持) =====
function isItemChecked(d) {
  if (props.clickAction === 'addToTrack') return tracking.isTracked(d.device_id)
  return false
}
function isItemDisabled(d) {
  if (props.clickAction === 'addToTrack') return tracking.isFull
  return false
}
function toggleTrack(d) {
  if (props.clickAction === 'addToTrack') {
    if (tracking.isTracked(d.device_id)) {
      tracking.untrack(d.device_id)
    } else {
      tracking.track(d.device_id)
    }
  } else if (props.clickAction === 'addToQuery') {
    emit('click-device', d.device_id)
  }
}

// ===== Icon 渲染 (现状保持) =====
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

function getIcon(d, size = 16) {
  return _iconAssetHtml(d.icon_asset, size)
}

// ===== Card 模式辅助 =====
function shortPos(d) {
  const p = d._position
  if (!p) return '未定位'
  if (p.mode === 'outdoor' && p.outdoor) {
    return `${p.outdoor.lng.toFixed(4)}, ${p.outdoor.lat.toFixed(4)}`
  }
  if (p.mode === 'indoor' && p.indoor) {
    return `${p.indoor.area_name || ''} ${p.indoor.floor_label || ''}`.trim()
  }
  return '-'
}

function batteryColor(pc) {
  if (pc < 20) return 'is-danger'
  if (pc < 50) return 'is-warning'
  return 'is-ok'
}

// ===== Filtered list =====
const filtered = computed(() => {
  const q = search.value.trim().toLowerCase()
  return props.devices.filter(d => {
    if (q && !(`${d.name || ''} ${d.device_code || ''}`).toLowerCase().includes(q)) return false
    if (filterTypes.value.size    && !filterTypes.value.has(d.product_type_id))  return false
    if (filterStatuses.value.size && !filterStatuses.value.has(d._status))       return false
    if (filterSystems.value.size  && !filterSystems.value.has(d.system_id))      return false
    if (filterAreas.value.size    && !filterAreas.value.has(d.area_id))          return false
    return true
  })
})

// ===== Grouped =====
const grouped = computed(() => {
  if (groupBy.value === 'flat') return []
  const map = new globalThis.Map()
  for (const d of filtered.value) {
    let key, name
    if (groupBy.value === 'area') {
      key  = d.area_id ?? '__none__'
      name = props.areas.find(a => a.id === d.area_id)?.name || '未分配区域'
    } else if (groupBy.value === 'floor') {
      key  = d._floorLabel || '__outdoor__'
      name = d._floorLabel || '室外'
    } else if (groupBy.value === 'type') {
      key  = d.product_type_id ?? '__none__'
      name = d.product_type_name || '未分类'
    } else if (groupBy.value === 'system') {
      key  = d.system_id ?? '__none__'
      name = d.system_name || '未分组'
    }
    if (!map.has(key)) map.set(key, { key, name, items: [] })
    map.get(key).items.push(d)
  }
  return Array.from(map.values())
})

// ===== Group expand state =====
const closedGroups = ref(new Set())
function toggleGroup(key) {
  const next = new Set(closedGroups.value)
  if (next.has(key)) next.delete(key); else next.add(key)
  closedGroups.value = next
}
function isGroupOpen(key) {
  return !closedGroups.value.has(key)
}

// 默认折叠规则 (spec §3.9): outdoor 折叠 / indoor 展开
watch(() => props.mode, (m) => {
  emit('update:collapsed', m === 'outdoor')
}, { immediate: false })
</script>

<style scoped>
/* 注意: RealtimePositioning :deep(.device-list-panel) 可能强制 position/height,
 * 这里只定义内部 layout */
.device-list-panel {
  position: relative;
  width: 320px;
  background: #fff;
  border-right: 1px solid rgba(15,23,42,0.06);
  display: flex;
  flex-direction: column;
  transition: width 0.15s ease;
  /* 2026-05-28: 不设 overflow:hidden, 否则 __toggle 按钮 (right:-12px) 被裁掉, 用户找不到入口 */
}
/* S3.5 特性 4: 收起态 36px (原 28px) */
.device-list-panel.collapsed { width: 36px; }

/* 2026-05-28 优化: 折叠按钮加大 + 玻璃主题 + 鼠标 hover 更明显, 提高可发现性 */
.device-list-panel__toggle {
  position: absolute;
  top: 12px;
  right: -22px;
  width: 22px;
  height: 36px;
  background: rgba(255, 255, 255, 0.92);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  border: 1px solid rgba(15,23,42,0.08);
  border-left: 0;
  border-radius: 0 8px 8px 0;
  cursor: pointer;
  font-size: 14px;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 51;     /* > lmg-z-list (50), 否则被列表浮窗的子元素遮 */
  color: var(--lmg-text-secondary);
  box-shadow: 2px 0 8px rgba(8,15,40,0.08);
  transition: background 0.12s, color 0.12s, transform 0.12s;
}
.device-list-panel__toggle:hover {
  background: var(--lmg-accent);
  color: var(--lmg-text-on-accent);
  transform: scale(1.08);
}

/* S3.5 特性 4: 收起态竖条 */
.device-list-panel__rail {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 12px 4px;
  gap: 8px;
  cursor: pointer;
}
.rail-counter {
  font-size: 11px;
  color: #6b7280;
  font-weight: 600;
  writing-mode: vertical-rl;
}
.rail-avatars {
  display: flex;
  flex-direction: column;
  gap: 4px;
  align-items: center;
}
.rail-avatar {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #eff6ff;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: #1d4ed8;
  font-size: 11px;
  border: 1px solid #bfdbfe;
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
  background: #fff;
  color: #111827;
  box-sizing: border-box;
}

/* S3.5 特性 1+2: 分组 + 视图 控制行 */
.dlp-control-row {
  display: flex;
  gap: 6px;
  padding: 6px 8px;
  border-bottom: 1px solid #f3f4f6;
  align-items: center;
}
.dlp-group-sel {
  flex: 1;
  padding: 4px 8px;
  border: 1px solid #d1d5db;
  border-radius: 6px;
  background: #fff;
  font-size: 11px;
  color: #111827;
  cursor: pointer;
}
.dlp-view-toggle {
  display: inline-flex;
  background: #f3f4f6;
  border-radius: 6px;
  padding: 2px;
}
.dlp-view-toggle button {
  width: 24px;
  height: 24px;
  border: 0;
  background: transparent;
  border-radius: 4px;
  cursor: pointer;
  color: #6b7280;
  font-size: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.dlp-view-toggle button.active {
  background: #fff;
  color: #1d4ed8;
  box-shadow: 0 1px 2px rgba(0,0,0,0.06);
}

/* S3.5 特性 3: filter chip 按钮 */
.dlp-filters {
  display: flex;
  gap: 4px;
  padding: 6px 8px;
  border-bottom: 1px solid #f3f4f6;
}
.dlp-filter-btn {
  flex: 1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 2px;
  padding: 4px 4px;
  border: 1px solid #d1d5db;
  background: #fff;
  border-radius: 6px;
  font-size: 11px;
  cursor: pointer;
  color: #6b7280;
  white-space: nowrap;
}
.dlp-filter-btn:hover { background: #f9fafb; color: #111827; }
.dlp-filter-btn.active {
  background: #eff6ff;
  color: #1d4ed8;
  border-color: #bfdbfe;
}
.dlp-filter-cnt {
  background: #2563eb;
  color: #fff;
  border-radius: 8px;
  font-size: 10px;
  padding: 0 4px;
  min-width: 14px;
  text-align: center;
}
.dlp-filter-chev { color: #9ca3af; font-size: 9px; }

/* filter popover */
.dlp-filter-popover {
  margin: 0 8px;
  padding: 8px;
  background: rgba(255,255,255,0.98);
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  box-shadow: 0 4px 12px rgba(8,15,40,0.10);
  max-height: 220px;
  overflow-y: auto;
}
.dlp-fp-head {
  display: flex;
  align-items: center;
  gap: 6px;
  padding-bottom: 6px;
  border-bottom: 1px solid #f3f4f6;
  margin-bottom: 6px;
  font-size: 12px;
  font-weight: 600;
  color: #111827;
}
.dlp-fp-head > span:first-child { flex: 1; }
.dlp-fp-clear, .dlp-fp-close {
  border: 0;
  background: transparent;
  cursor: pointer;
  font-size: 11px;
  color: #9ca3af;
  padding: 2px 4px;
}
.dlp-fp-clear:hover { color: #ef4444; }
.dlp-fp-close { font-size: 16px; line-height: 1; }
.dlp-fp-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}
.chip {
  padding: 3px 8px;
  border: 1px solid #d1d5db;
  background: #fff;
  border-radius: 12px;
  font-size: 11px;
  cursor: pointer;
  color: #111827;
}
.chip.active { background: #2563eb; color: #fff; border-color: #2563eb; }
.chip--online.active { background: #10b981; border-color: #10b981; }
.chip--alarm.active  { background: #ef4444; border-color: #ef4444; }
.chip--offline.active { background: #6b7280; border-color: #6b7280; }

.device-list-panel__counter {
  padding: 4px 12px;
  font-size: 11px;
  color: #9ca3af;
  border-bottom: 1px solid #f3f4f6;
}

.device-list-wrap {
  flex: 1;
  overflow-y: auto;
}

/* 分组 header */
.dlp-group + .dlp-group { border-top: 1px solid #f3f4f6; }
.dlp-group-head {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  background: #f9fafb;
  cursor: pointer;
  user-select: none;
  font-size: 12px;
  color: #6b7280;
}
.dlp-group-head:hover { background: #f3f4f6; }
.dlp-group-chev { font-size: 10px; color: #9ca3af; }
.dlp-group-name { flex: 1; font-weight: 500; color: #374151; }
.dlp-group-cnt { color: #9ca3af; }

.device-list {
  margin: 0;
  padding: 0;
  list-style: none;
}

/* list 行: flex column, dli-main 单行 */
.device-list__item {
  display: flex;
  flex-direction: column;
  cursor: pointer;
  border-bottom: 1px solid #f9fafb;
}
.device-list__item:hover { background: #f9fafb; }
.device-list__item.tracked { background: #eff6ff; }
.device-list__item.primary { background: #dbeafe; font-weight: 600; }

.dli-main {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  font-size: 13px;
}
.device-list.view-card .dli-main { padding-bottom: 2px; }

/* card 模式第二行 */
.dli-sub {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 12px 6px 36px;
  font-size: 11px;
  color: #9ca3af;
}
.dli-pos { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.dli-batt { display: inline-flex; align-items: center; gap: 4px; }
.dli-batt-bar { width: 36px; height: 4px; background: #e5e7eb; border-radius: 2px; overflow: hidden; }
.dli-batt-fill { height: 100%; background: #10b981; }
.dli-batt-fill.is-warning { background: #f59e0b; }
.dli-batt-fill.is-danger  { background: #ef4444; }

.device-list__checkbox { margin: 0; cursor: pointer; }
.device-list__icon {
  display: inline-flex;
  width: 16px;
  height: 16px;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.device-list__name { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: #111827; }
.device-list__status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}
.device-list__status-dot.is-online { background: #10b981; }
.device-list__status-dot.is-alarm  { background: #ef4444; animation: pulse 1.5s infinite; }
.device-list__status-dot.is-offline { background: #9ca3af; opacity: 0.5; }
.device-list__floor {
  font-size: 11px;
  color: #6b7280;
  padding: 1px 6px;
  background: #f3f4f6;
  border-radius: 3px;
  flex-shrink: 0;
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

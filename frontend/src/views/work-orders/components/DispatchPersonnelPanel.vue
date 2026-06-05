<!--
  DispatchPersonnelPanel.vue — 即时派单左侧人员浮窗 (沉浸式外壳变体).
  克隆自 location-map/components/PersonnelListPanel.vue, 保持其玻璃样式 / 行渲染 / 搜索 / 部门筛选 / 收起按钮一致.
  改两处:
    1. tab 改为 全部 / 任务中 ("任务中" = props.inTaskIds 命中的人员, 即进行中工单的参与人).
    2. 每行加「添加」按钮 → emit('add', person_id); 已在 selectedIds 里的人显示禁用「已加入」态.
       原 locate(⌖) 按钮保留 → emit('locate', key).

  Props:
    personnel / devices / departments / positions — 同 RTP
    inTaskIds (Set<number>)   — 进行中工单参与人 personnel_id 集合 ("任务中" tab 过滤源)
    selectedIds (Set<number>) — 已加入即时任务的 personnel_id 集合 (行内禁用态)
  Emits:
    locate (key)              — 一键定位
    add (person_id)           — 加入即时任务
    collapse-change (bool)    — 收起态透传 (给 IndoorViewEmbedded 的 personnel-list-collapsed)
-->
<template>
  <div class="personnel-list-shell">
  <button
    v-if="collapsed"
    class="plp-fab lmg-panel"
    @click="setCollapsed(false)"
    title="展开人员列表"
    type="button"
  >
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/>
      <circle cx="9" cy="7" r="4"/>
      <path d="M22 21v-2a4 4 0 0 0-3-3.87"/>
      <path d="M16 3.13a4 4 0 0 1 0 7.75"/>
    </svg>
  </button>
  <div v-else class="personnel-list-panel lmg-panel">
    <button
      class="plp-collapse-btn"
      @click="setCollapsed(true)"
      title="收起列表"
      type="button"
    >
      <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/>
        <circle cx="9" cy="7" r="4"/>
        <path d="M22 21v-2a4 4 0 0 0-3-3.87"/>
        <path d="M16 3.13a4 4 0 0 1 0 7.75"/>
      </svg>
    </button>
    <header class="plp-header">
      <span class="plp-title">参与人</span>
      <span class="plp-counter">{{ totalRowCount }} 项 · {{ groups.length }} 组</span>
    </header>

    <div class="plp-tabs">
      <button
        v-for="t in TABS"
        :key="t.key"
        class="plp-tab"
        :class="{ 'is-active': activeTab === t.key }"
        type="button"
        @click="activeTab = t.key"
      >
        {{ t.label }}<span v-if="t.count != null" class="plp-tab-count">{{ t.count }}</span>
      </button>
    </div>

    <div class="plp-search-bar">
      <div class="plp-search-input-wrap">
        <input
          v-model="searchInput"
          type="text"
          class="plp-search-input"
          placeholder="搜索 部门/姓名/工号/对讲机ID..."
        />
        <button v-if="searchInput" class="plp-search-clear" @click="searchInput = ''">×</button>
      </div>
      <select
        v-if="activeTab === 'all' && departments.length > 0"
        v-model="selectedDeptId"
        class="plp-dep-select"
      >
        <option :value="null">部门: 全部</option>
        <option v-for="dep in departments" :key="dep.id" :value="dep.id">{{ dep.name }}</option>
      </select>
    </div>

    <div class="plp-body">
      <div v-for="g in groups" :key="g.key" class="plp-group">
        <div class="plp-group-head" @click="toggleGroup(g.key)">
          <span class="plp-group-label">{{ g.label }} ({{ g.rows.length }})</span>
          <button
            class="plp-group-selectall"
            type="button"
            :class="{ 'is-deselect': isGroupAllSelected(g) }"
            :title="isGroupAllSelected(g) ? '取消本组全部选择' : ('全选本组 (' + selectableCount(g) + ' 人可添加)')"
            :disabled="groupSelectableIds(g).length === 0"
            @click.stop="selectGroup(g)"
          >{{ isGroupAllSelected(g) ? '全部取消' : '全选' }}</button>
          <span class="plp-group-chev">{{ collapsedGroups.has(g.key) ? '▶' : '▼' }}</span>
        </div>
        <template v-if="!collapsedGroups.has(g.key)">
        <div
          v-for="r in g.rows"
          :key="r.key"
          class="plp-row"
          :class="{
            'is-selected': selectedIds.has(r.person_id),
            'is-offline': !r.is_online,
          }"
        >
          <div class="plp-row-track-ind"></div>
          <div
            class="plp-row-avatar"
            :class="r.is_online ? 'is-online' : 'is-offline'"
          >
            <img v-if="r.kind === 'person' && r.avatar" :src="r.avatar" @error="$event.target.style.display='none'" />
            <div v-else-if="r.kind === 'person'" class="plp-avatar-initials" :style="initialsStyle(r)">{{ initialsOf(r.name) }}</div>
            <div v-else class="plp-avatar-device">📻</div>
          </div>
          <div class="plp-row-main">
            <div class="plp-row-line1">
              <span class="plp-row-name">{{ r.name }}</span>
              <span
                v-if="activeTab === 'all' && inTaskIds.has(r.person_id)"
                class="plp-row-tasking-chip"
                title="该员当前有进行中的工单任务"
              >任务中</span>
              <span class="plp-row-loc" :class="locClass(r)">{{ locText(r) }}</span>
            </div>
            <div class="plp-row-line2">
              <span v-if="primaryTalkieIdOf(r)" class="plp-row-tid">#{{ primaryTalkieIdOf(r) }}</span>
              <span v-else class="plp-row-tid plp-row-tid--empty">—</span>
              <button class="plp-row-btn" @click.stop="$emit('locate', r.key)" title="一键定位" type="button">
                <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                  <circle cx="12" cy="12" r="10"/>
                  <line x1="22" y1="12" x2="18" y2="12"/>
                  <line x1="6" y1="12" x2="2" y2="12"/>
                  <line x1="12" y1="6" x2="12" y2="2"/>
                  <line x1="12" y1="22" x2="12" y2="18"/>
                </svg>
              </button>
            </div>
          </div>
          <button
            v-if="selectedIds.has(r.person_id)"
            class="plp-row-add is-added"
            @click.stop="$emit('cancel-request', r.person_id)"
            title="取消选择 (处理该员所属任务)"
            type="button"
          >
            <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <line x1="18" y1="6" x2="6" y2="18"/>
              <line x1="6" y1="6" x2="18" y2="18"/>
            </svg>
            <span class="plp-add-txt">取消选择</span>
          </button>
          <button
            v-else
            class="plp-row-add"
            @click.stop="$emit('add', r.person_id)"
            title="添加到任务"
            type="button"
          >
            <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <line x1="12" y1="5" x2="12" y2="19"/>
              <line x1="5" y1="12" x2="19" y2="12"/>
            </svg>
            <span class="plp-add-txt">添加</span>
          </button>
        </div>
        </template>
      </div>
      <div v-if="groups.length === 0" class="plp-empty">{{ activeTab === 'tasking' ? '当前无进行中工单的参与人' : '无对讲机相关人员' }}</div>
    </div>
  </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import {
  filterTalkieDevices,
  derivePersonRows,
  groupRowsByDepartment,
} from '../../location-map/realtime/personnelRows.js'

// 折叠状态 (localStorage 持久化, 独立 key 防与 RTP 互相影响)
const STORAGE_COLLAPSED = 'wo.dpp.collapsed'
const collapsed = ref(false)
try {
  if (localStorage.getItem(STORAGE_COLLAPSED) === '1') collapsed.value = true
} catch (_) {}
function setCollapsed(v) {
  collapsed.value = !!v
  try { localStorage.setItem(STORAGE_COLLAPSED, v ? '1' : '0') } catch (_) {}
  emit('collapse-change', collapsed.value)
}

const props = defineProps({
  personnel: { type: Array, default: () => [] },
  devices: { type: Array, default: () => [] },
  departments: { type: Array, default: () => [] },
  positions: { type: Object, default: () => ({}) },
  inTaskIds: { type: Set, default: () => new Set() },     // 进行中工单参与人 (任务中 tab)
  selectedIds: { type: Set, default: () => new Set() },   // 已加入即时任务 (行内禁用态)
})
const emit = defineEmits(['locate', 'add', 'deselect', 'cancel-request', 'collapse-change'])
onMounted(() => emit('collapse-change', collapsed.value))

const talkieDevices = computed(() => filterTalkieDevices(props.devices))
const talkieIdSet = computed(() => new Set(talkieDevices.value.map(d => d.id ?? d.device_id)))
const personRows = computed(() => derivePersonRows(props.personnel, talkieIdSet.value, props.positions))

// 检索 — 4 维 OR + debounce 200ms
const searchInput = ref('')
const searchQuery = ref('')
let _searchTimer = null
watch(searchInput, (v) => {
  if (_searchTimer) clearTimeout(_searchTimer)
  _searchTimer = setTimeout(() => { searchQuery.value = String(v || '').trim() }, 200)
})
function _rowMatches(row, q) {
  if (!q) return true
  const ql = q.toLowerCase()
  if ((row.name || '').toLowerCase().includes(ql)) return true
  if ((row.employee_id || '').toLowerCase().includes(ql)) return true
  if ((row.department_name || '').toLowerCase().includes(ql)) return true
  for (const b of (row.talkie_bindings || [])) {
    if (String(b.talkie_id || '').toLowerCase().includes(ql)) return true
    if ((b.device_code || '').toLowerCase().includes(ql)) return true
  }
  return false
}

// 两 tab: 全部 / 任务中
const activeTab = ref('all')
const taskingRows = computed(() => personRows.value.filter(r => props.inTaskIds.has(r.person_id)))
const TABS = computed(() => [
  { key: 'all', label: '全部', count: null },
  { key: 'tasking', label: '任务中', count: taskingRows.value.length },
])

// 组折叠 (本地 state, 不持久化)
const collapsedGroups = ref(new Set())
function toggleGroup(key) {
  const next = new Set(collapsedGroups.value)
  if (next.has(key)) next.delete(key)
  else next.add(key)
  collapsedGroups.value = next
}

// 部门单选下拉 (null = 全部部门; 仅 all tab 用)
const selectedDeptId = ref(null)

// #1 组头「全选 / 全部取消」toggle:
//   groupSelectableIds = 本组当前 tab 可见、且可选 (有 person_id) 的去重行集合.
//   全部已选 → 显示「全部取消」, 点击逐个 emit('deselect') (仅从当前派单移除, 不走跨任务弹框).
//   否则 → 显示「全选」, 点击对未选的逐个 emit('add').
function groupSelectableIds(g) {
  const ids = []
  const seen = new Set()
  for (const r of g.rows) {
    if (r.person_id == null || seen.has(r.person_id)) continue
    seen.add(r.person_id)
    ids.push(r.person_id)
  }
  return ids
}
function selectableCount(g) {
  let n = 0
  for (const id of groupSelectableIds(g)) {
    if (!props.selectedIds.has(id)) n++
  }
  return n
}
function isGroupAllSelected(g) {
  const ids = groupSelectableIds(g)
  if (ids.length === 0) return false
  return ids.every(id => props.selectedIds.has(id))
}
function selectGroup(g) {
  const ids = groupSelectableIds(g)
  if (ids.length === 0) return
  if (isGroupAllSelected(g)) {
    for (const id of ids) emit('deselect', id)
  } else {
    for (const id of ids) {
      if (!props.selectedIds.has(id)) emit('add', id)
    }
  }
}

const filteredAllRows = computed(() => personRows.value.filter(r => {
  if (selectedDeptId.value != null && r.department_id !== selectedDeptId.value) return false
  return _rowMatches(r, searchQuery.value)
}))
const filteredTaskingRows = computed(() => taskingRows.value.filter(r => _rowMatches(r, searchQuery.value)))

const groups = computed(() => {
  if (activeTab.value === 'tasking') {
    if (filteredTaskingRows.value.length === 0) return []
    return [{ key: '__tasking__', label: '任务中', rows: filteredTaskingRows.value }]
  }
  return groupRowsByDepartment(filteredAllRows.value, [], props.departments)
})
const totalRowCount = computed(() =>
  groups.value.reduce((sum, g) => sum + g.rows.length, 0)
)

// 取姓首字 (中文取第一字; 英文取首字母大写)
function initialsOf(name) {
  if (!name) return '?'
  const first = String(name).trim()[0] || '?'
  return first.toUpperCase()
}

// 性别色: 男蓝 / 女粉 / 未填灰
function initialsStyle(row) {
  const g = row.gender || ''
  let bg = '#94a3b8'
  if (g === '男') bg = '#3b82f6'
  else if (g === '女') bg = '#ec4899'
  return { background: bg, color: '#fff' }
}

// 位置摘要文本
function locText(row) {
  const p = row.position
  if (!row.is_online) return '--'
  if (!p) return '等待…'
  if (p.mode === 'indoor' && p.indoor) {
    const area = p.indoor.area_name || `A${p.indoor.area_id ?? ''}`
    const floor = p.indoor.floor_label || (p.indoor.floor_id != null ? `${p.indoor.floor_id}F` : '')
    return `室内 ${area}${floor ? ' ' + floor : ''}`.trim()
  }
  if (p.mode === 'outdoor') return '室外'
  return '--'
}

// 位置胶囊语义色: 室外绿 / 室内 cyan / 离线·等待·无 灰
function locClass(row) {
  if (!row.is_online) return 'loc-unknown'
  const p = row.position
  if (!p) return 'loc-unknown'
  if (p.mode === 'indoor') return 'loc-indoor'
  if (p.mode === 'outdoor') return 'loc-outdoor'
  return 'loc-unknown'
}

// 行内 #talkie_id 显示
function _talkieIdOf(binding) {
  return binding?.talkie_id || binding?.device_code || ''
}
function primaryTalkieIdOf(row) {
  if (row.talkie_count === 1) return _talkieIdOf(row.talkie_bindings?.[0])
  if (row.talkie_count > 1) return `${row.talkie_count} 台`
  return ''
}
</script>

<style scoped>
.personnel-list-shell {
  width: 100%;
  height: 100%;
}

.personnel-list-panel {
  position: relative;
  width: 360px;
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  font-size: 12px;
  color: var(--lmg-text-primary);
}

.plp-fab {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  border: 0;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: var(--lmg-text-secondary);
  padding: 0;
  background: rgba(255, 255, 255, 0.96);
  transition: color 0.15s, background 0.15s;
}
.plp-fab:hover {
  color: var(--lmg-accent, #06b6d4);
  background: rgba(255, 255, 255, 1);
}
.plp-fab svg { width: 22px; height: 22px; display: block; }

.plp-collapse-btn {
  position: absolute;
  top: 8px;
  left: 8px;
  z-index: 5;
  width: 32px;
  height: 32px;
  border-radius: 8px;
  border: 0;
  background: transparent;
  cursor: pointer;
  color: var(--lmg-text-secondary);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0;
  transition: background 0.15s, color 0.15s;
}
.plp-collapse-btn:hover {
  background: var(--lmg-hover-bg, rgba(15,23,42,0.04));
  color: var(--lmg-accent, #06b6d4);
}
.plp-collapse-btn svg { width: 18px; height: 18px; display: block; }

.plp-tabs {
  display: flex;
  padding: 8px 14px 0;
  gap: 4px;
  flex-shrink: 0;
}
.plp-tab {
  flex: 1;
  height: 28px;
  padding: 0 10px;
  border: 0;
  background: var(--lmg-hover-bg, rgba(15,23,42,0.04));
  border-radius: 6px 6px 0 0;
  font-size: 12px;
  color: var(--lmg-text-secondary);
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  transition: all 0.12s;
}
.plp-tab:hover { color: var(--lmg-text-primary); background: rgba(15,23,42,0.06); }
.plp-tab.is-active {
  background: #fff;
  color: var(--lmg-accent-strong, #0891b2);
  font-weight: 600;
}
.plp-tab-count {
  font-size: 10px;
  background: rgba(15,23,42,0.10);
  padding: 1px 5px;
  border-radius: 8px;
}
.plp-tab.is-active .plp-tab-count {
  background: var(--lmg-accent, #06b6d4);
  color: #fff;
}

.plp-header {
  display: flex;
  align-items: baseline;
  padding: 12px 14px 8px 48px;
  flex-shrink: 0;
}
.plp-title {
  flex: 1;
  font-size: 13px;
  font-weight: 600;
  color: var(--lmg-text-primary);
}
.plp-counter {
  color: var(--lmg-text-muted);
  font-size: 11px;
}

.plp-body {
  flex: 1;
  overflow-y: auto;
  padding: 4px 0;
}

.plp-group { margin-bottom: 6px; }
.plp-group-head {
  position: sticky;
  top: 0;
  height: 24px;
  display: flex;
  align-items: center;
  padding: 0 14px;
  background: rgba(248,250,252,0.95);
  font-size: 11px;
  color: var(--lmg-text-secondary);
  font-weight: 600;
  z-index: 2;
  cursor: pointer;
  user-select: none;
}
.plp-group-head:hover { background: rgba(241,245,249,0.95); }
.plp-group-label { flex: 1; }
.plp-group-chev {
  font-size: 9px;
  color: var(--lmg-text-muted);
}
.plp-group-head:hover .plp-group-chev { color: var(--lmg-text-primary); }

.plp-empty {
  padding: 20px;
  color: var(--lmg-text-muted);
  text-align: center;
}

.plp-row {
  position: relative;
  display: flex;
  align-items: center;
  height: 60px;
  padding: 0 6px 0 0;
  cursor: default;
  transition: background 0.1s;
}
.plp-row:hover { background: rgba(6,182,212,0.07); }
.plp-row.is-selected { background: rgba(6,182,212,0.10); }
.plp-row.is-selected:hover { background: rgba(6,182,212,0.15); }
.plp-row.is-offline { opacity: 0.7; }

.plp-row-track-ind {
  width: 3px;
  align-self: stretch;
  background: transparent;
  flex-shrink: 0;
}
.plp-row.is-selected .plp-row-track-ind { background: var(--lmg-accent, #06b6d4); }

.plp-row-avatar {
  width: 28px;
  height: 28px;
  margin: 0 8px 0 9px;
  border-radius: 50%;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f1f5f9;
  flex-shrink: 0;
  border: 2px solid #cbd5e1;
  box-sizing: border-box;
}
.plp-row-avatar.is-online { border-color: var(--lmg-status-online, #10b981); }
.plp-row-avatar.is-offline { border-color: #cbd5e1; }
.plp-row-avatar img { width: 100%; height: 100%; object-fit: cover; display: block; }
.plp-avatar-initials {
  width: 100%; height: 100%;
  display: flex; align-items: center; justify-content: center;
  font-size: 11px; font-weight: 700;
}
.plp-avatar-device { font-size: 14px; line-height: 1; }

.plp-row-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding-right: 4px;
  overflow: hidden;
}

.plp-row-line1 {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
}
.plp-row-line2 {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  height: 22px;
}

.plp-row-name {
  font-size: 13px;
  font-weight: 600;
  color: var(--lmg-text-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  flex: 1;
  min-width: 0;
}

.plp-row-tid {
  font-size: 11px;
  color: var(--lmg-text-muted);
  flex: 1;
  min-width: 0;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.plp-row-tid--empty { color: var(--lmg-text-muted); opacity: 0.5; }

.plp-row-loc {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 10px;
  font-size: 11px;
  line-height: 1.4;
  white-space: nowrap;
  flex-shrink: 0;
  max-width: 140px;
  overflow: hidden;
  text-overflow: ellipsis;
}
.plp-row-loc.loc-outdoor {
  background: rgba(16, 185, 129, 0.10);
  color: #047857;
}
.plp-row-loc.loc-indoor {
  background: rgba(6, 182, 212, 0.10);
  color: #0891b2;
}
.plp-row-loc.loc-unknown {
  background: rgba(148, 163, 184, 0.10);
  color: #64748b;
}

.plp-row-btn {
  width: 22px;
  height: 22px;
  border: 0;
  background: transparent;
  color: var(--lmg-text-secondary);
  cursor: pointer;
  border-radius: 4px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  padding: 0;
}
.plp-row-btn:hover {
  background: var(--lmg-hover-bg, rgba(15,23,42,0.04));
  color: var(--lmg-accent, #06b6d4);
}
.plp-row-btn svg {
  width: 14px;
  height: 14px;
  display: block;
}

/* 右侧「添加」按钮 — 垂直居中跨两行, 文字+图标胶囊态 */
.plp-row-add {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 28px;
  margin-left: 4px;
  padding: 0 10px;
  border: 1px solid var(--lmg-accent, #06b6d4);
  background: var(--lmg-accent, #06b6d4);
  color: #fff;
  cursor: pointer;
  border-radius: 14px;
  font-size: 12px;
  font-weight: 600;
  flex-shrink: 0;
  align-self: center;
  transition: background 0.15s, border-color 0.15s, color 0.15s, opacity 0.15s;
}
.plp-row-add:hover:not(:disabled) {
  background: var(--lmg-accent-strong, #0891b2);
  border-color: var(--lmg-accent-strong, #0891b2);
}
.plp-row-add svg { width: 13px; height: 13px; display: block; }
/* 已选态 = 「取消选择」按钮 (可点): 中性描边胶囊, hover 转告警红 */
.plp-row-add.is-added {
  background: rgba(255, 255, 255, 0.7);
  border-color: rgba(15, 23, 42, 0.18);
  color: var(--lmg-text-secondary);
}
.plp-row-add.is-added:hover {
  background: rgba(239, 68, 68, 0.10);
  border-color: rgba(239, 68, 68, 0.45);
  color: var(--lmg-status-alarm, #ef4444);
}
.plp-add-txt { line-height: 1; }

/* #1 「任务中」小标签 (浅色 chip) — 仅全部 tab 行内 */
.plp-row-tasking-chip {
  flex-shrink: 0;
  padding: 1px 7px;
  border-radius: 9px;
  font-size: 10px;
  line-height: 1.5;
  font-weight: 600;
  background: rgba(245, 158, 11, 0.14);
  color: #b45309;
  white-space: nowrap;
}

/* #3 组头「全选」按钮 */
.plp-group-selectall {
  flex-shrink: 0;
  margin-right: 8px;
  height: 18px;
  padding: 0 8px;
  border: 1px solid rgba(6, 182, 212, 0.35);
  border-radius: 9px;
  background: rgba(6, 182, 212, 0.08);
  color: var(--lmg-accent-strong, #0891b2);
  font-size: 10px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.12s, border-color 0.12s, opacity 0.12s;
}
.plp-group-selectall:hover:not(:disabled) {
  background: rgba(6, 182, 212, 0.18);
  border-color: var(--lmg-accent, #06b6d4);
}
.plp-group-selectall:disabled { opacity: 0.4; cursor: not-allowed; }
/* #1 「全部取消」态 — 中性灰描边, 区别于「全选」cyan */
.plp-group-selectall.is-deselect {
  border-color: rgba(15, 23, 42, 0.18);
  background: rgba(15, 23, 42, 0.05);
  color: var(--lmg-text-secondary);
}
.plp-group-selectall.is-deselect:hover:not(:disabled) {
  background: rgba(239, 68, 68, 0.10);
  border-color: rgba(239, 68, 68, 0.4);
  color: var(--lmg-status-alarm, #ef4444);
}

.plp-search-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 14px 10px;
  flex-shrink: 0;
  border-bottom: 1px solid rgba(15,23,42,0.04);
}
.plp-search-input-wrap {
  position: relative;
  flex: 1;
  min-width: 0;
}
.plp-search-input {
  width: 100%;
  height: 28px;
  padding: 0 28px 0 10px;
  border: 1px solid rgba(15,23,42,0.10);
  border-radius: 4px;
  font-size: 12px;
  color: var(--lmg-text-primary);
  background: rgba(255,255,255,0.6);
  box-sizing: border-box;
}
.plp-search-input:focus {
  outline: none;
  border-color: var(--lmg-accent, #06b6d4);
}
.plp-search-clear {
  position: absolute;
  right: 4px;
  top: 50%;
  transform: translateY(-50%);
  width: 20px; height: 20px;
  border: 0; background: transparent;
  cursor: pointer;
  font-size: 16px;
  color: var(--lmg-text-muted);
  border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
}
.plp-search-clear:hover { background: var(--lmg-hover-bg, rgba(15,23,42,0.04)); }

.plp-dep-select {
  height: 28px;
  padding: 0 22px 0 8px;
  border: 1px solid rgba(15,23,42,0.10);
  border-radius: 4px;
  font-size: 12px;
  color: var(--lmg-text-primary);
  background: rgba(255,255,255,0.6);
  cursor: pointer;
  flex-shrink: 0;
  max-width: 130px;
}
.plp-dep-select:focus {
  outline: none;
  border-color: var(--lmg-accent, #06b6d4);
}

.personnel-list-panel {
  background: rgba(255, 255, 255, 0.96);
}
</style>

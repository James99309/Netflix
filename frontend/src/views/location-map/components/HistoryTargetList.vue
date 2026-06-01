<!--
  HistoryTargetList.vue — 历史轨迹「查询目标」独立列表 (2026-06-01).
  完全独立于实时定位 PersonnelListPanel, 仅复用纯函数 personnelRows.js.
  内容: 绑定对讲机的人员 + 未绑定对讲机. tab: 全部 / 收藏 / 未绑定 (无跟踪).
  行交互: 点整行 = 加入/移出查询目标 (toggle-select); 选中高亮+勾; 右侧详情按钮.
  满额 (selectMaxReached) 时未选行弱化禁点.

  Props:
    personnel/devices/departments/positions — 同 personnelRows.js 入参
    selectedKeys: Set<string>   — 已选 key 高亮
    favoriteKeys: Set<string>   — 收藏 (★ + 收藏 tab)
    selectMaxReached: Boolean   — 已选满 3, 未选行弱化
  Emits:
    toggle-select (target)      — target = { key, kind, device_id, name }
    open-detail (key, btnEl)
    collapse-change (bool)
-->
<template>
  <div class="ht-target-list">
      <div class="htl-tabs">
        <button
          v-for="t in TABS"
          :key="t.key"
          class="htl-tab"
          :class="{ 'is-active': activeTab === t.key }"
          type="button"
          @click="activeTab = t.key"
        >
          {{ t.label }}<span v-if="t.count != null" class="htl-tab-count">{{ t.count }}</span>
        </button>
      </div>

      <div class="htl-search-bar">
        <div class="htl-search-input-wrap">
          <input
            v-model="searchInput"
            type="text"
            class="htl-search-input"
            placeholder="搜索 部门/姓名/工号/对讲机ID..."
          />
          <button v-if="searchInput" class="htl-search-clear" @click="searchInput = ''">×</button>
        </div>
        <select
          v-if="activeTab === 'all' && departments.length > 0"
          v-model="selectedDeptId"
          class="htl-dep-select"
        >
          <option :value="null">部门: 全部</option>
          <option v-for="dep in departments" :key="dep.id" :value="dep.id">{{ dep.name }}</option>
        </select>
      </div>

      <div class="htl-body">
        <div v-for="g in groups" :key="g.key" class="htl-group">
          <div class="htl-group-head" @click="toggleGroup(g.key)">
            <span class="htl-group-label">{{ g.label }} ({{ g.rows.length }})</span>
            <span class="htl-group-chev">{{ collapsedGroups.has(g.key) ? '▶' : '▼' }}</span>
          </div>
          <template v-if="!collapsedGroups.has(g.key)">
            <div
              v-for="r in g.rows"
              :key="r.key"
              class="htl-row"
              :class="{
                'is-selected': selectedKeys.has(r.key),
                'is-disabled': selectMaxReached && !selectedKeys.has(r.key),
                'is-offline': !r.is_online,
              }"
              @click="onRowClick(r)"
            >
              <div class="htl-row-sel-ind"></div>
              <div class="htl-row-avatar" :class="r.is_online ? 'is-online' : 'is-offline'">
                <img v-if="r.kind === 'person' && r.avatar" :src="r.avatar" @error="$event.target.style.display='none'" />
                <div v-else-if="r.kind === 'person'" class="htl-avatar-initials" :style="initialsStyle(r)">{{ initialsOf(r.name) }}</div>
                <div v-else class="htl-avatar-device">📻</div>
              </div>
              <div class="htl-row-main">
                <div class="htl-row-line1">
                  <span class="htl-row-name">{{ r.name }}<span v-if="favoriteKeys.has(r.key)" class="htl-name-fav">★</span></span>
                  <span v-if="selectedKeys.has(r.key)" class="htl-row-check">✓</span>
                </div>
                <div class="htl-row-line2">
                  <span v-if="primaryTalkieIdOf(r)" class="htl-row-tid">#{{ primaryTalkieIdOf(r) }}</span>
                  <span v-else class="htl-row-tid htl-row-tid--empty">—</span>
                </div>
              </div>
              <button
                class="htl-row-detail"
                @click.stop="$emit('open-detail', r.key, $event.currentTarget)"
                title="查看详情"
                type="button"
              >
                <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                  <polyline points="9 18 15 12 9 6"/>
                </svg>
              </button>
            </div>
          </template>
        </div>
        <div v-if="groups.length === 0" class="htl-empty">无匹配数据</div>
      </div>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import {
  filterTalkieDevices,
  derivePersonRows,
  deriveOrphanTalkieRows,
  groupRowsByDepartment,
} from '../realtime/personnelRows.js'

const props = defineProps({
  personnel: { type: Array, default: () => [] },
  devices: { type: Array, default: () => [] },
  departments: { type: Array, default: () => [] },
  positions: { type: Object, default: () => ({}) },
  selectedKeys: { type: Set, default: () => new Set() },
  favoriteKeys: { type: Set, default: () => new Set() },
  selectMaxReached: { type: Boolean, default: false },
})
const emit = defineEmits(['toggle-select', 'open-detail'])

// 数据派生
const talkieDevices = computed(() => filterTalkieDevices(props.devices))
const talkieIdSet = computed(() => new Set(talkieDevices.value.map(d => d.id)))
const personRows = computed(() => derivePersonRows(props.personnel, talkieIdSet.value, props.positions))
const orphanRows = computed(() => deriveOrphanTalkieRows(talkieDevices.value, props.personnel, props.positions))

// 检索 debounce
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
  if (row.kind === 'person') {
    if ((row.name || '').toLowerCase().includes(ql)) return true
    if ((row.employee_id || '').toLowerCase().includes(ql)) return true
    if ((row.department_name || '').toLowerCase().includes(ql)) return true
    for (const b of (row.talkie_bindings || [])) {
      if (String(b.talkie_id || '').toLowerCase().includes(ql)) return true
      if ((b.device_code || '').toLowerCase().includes(ql)) return true
    }
    return false
  }
  if (String(row.talkie_id || '').toLowerCase().includes(ql)) return true
  if ((row.device_code || '').toLowerCase().includes(ql)) return true
  if ((row.name || '').toLowerCase().includes(ql)) return true
  return false
}

// tab: 全部 / 收藏 / 未绑定 (无跟踪)
const activeTab = ref('all')
const TABS = computed(() => [
  { key: 'all', label: '全部', count: null },
  { key: 'favorited', label: '收藏', count: props.favoriteKeys.size },
  { key: 'orphan', label: '未绑定', count: orphanRows.value.length },
])

// 组折叠
const collapsedGroups = ref(new Set())
function toggleGroup(key) {
  const next = new Set(collapsedGroups.value)
  if (next.has(key)) next.delete(key)
  else next.add(key)
  collapsedGroups.value = next
}

const selectedDeptId = ref(null)
const filteredPersonRows = computed(() => personRows.value.filter(r => {
  if (selectedDeptId.value != null && r.department_id !== selectedDeptId.value) return false
  return _rowMatches(r, searchQuery.value)
}))
const filteredOrphanRows = computed(() => orphanRows.value.filter(r => _rowMatches(r, searchQuery.value)))

const groups = computed(() => {
  if (activeTab.value === 'orphan') {
    return filteredOrphanRows.value.length
      ? [{ key: '__orphan__', label: '未绑定对讲机', rows: filteredOrphanRows.value }]
      : []
  }
  if (activeTab.value === 'favorited') {
    const all = [...filteredPersonRows.value, ...filteredOrphanRows.value].filter(r => props.favoriteKeys.has(r.key))
    return all.length ? [{ key: '__fav__', label: '已收藏', rows: all }] : []
  }
  return groupRowsByDepartment(filteredPersonRows.value, [], props.departments)
})
const totalRowCount = computed(() => groups.value.reduce((s, g) => s + g.rows.length, 0))

// row → 查询目标
function rowToTarget(r) {
  return {
    key: r.key,
    kind: r.kind,
    device_id: r.kind === 'person' ? r.primary_device_id : r.device_id,
    name: r.name,
  }
}
function onRowClick(r) {
  // 满额且未选 → 不触发 (父侧仍兜底 toast)
  if (props.selectMaxReached && !props.selectedKeys.has(r.key)) return
  emit('toggle-select', rowToTarget(r))
}

// 显示 helper
function initialsOf(name) {
  if (!name) return '?'
  const first = String(name).trim()[0] || '?'
  return first.toUpperCase()
}
function initialsStyle(row) {
  const g = row.gender || ''
  let bg = '#94a3b8'
  if (g === '男') bg = '#3b82f6'
  else if (g === '女') bg = '#ec4899'
  return { background: bg, color: '#fff' }
}
function _talkieIdOf(binding) { return binding?.talkie_id || binding?.device_code || '' }
function primaryTalkieIdOf(row) {
  if (row.kind === 'person') {
    if (row.talkie_count === 1) return _talkieIdOf(row.talkie_bindings?.[0])
    if (row.talkie_count > 1) return `${row.talkie_count} 台`
    return ''
  }
  const tid = row.talkie_id
  if (tid && String(tid) !== String(row.name)) return tid
  return ''
}
</script>

<style scoped>
/* list-body-only: 面板 chrome / 标题 / 收起 由 HistoryQueryPanel 提供 */
.ht-target-list {
  position: relative;
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  font-size: 12px;
  color: var(--lmg-text-primary);
}

.htl-tabs { display: flex; padding: 4px 14px 0; gap: 4px; flex-shrink: 0; }
.htl-tab {
  flex: 1; height: 28px; padding: 0 10px; border: 0;
  background: var(--lmg-hover-bg, rgba(15,23,42,0.04)); border-radius: 6px 6px 0 0;
  font-size: 12px; color: var(--lmg-text-secondary); cursor: pointer;
  display: inline-flex; align-items: center; justify-content: center; gap: 4px; transition: all 0.12s;
}
.htl-tab:hover { color: var(--lmg-text-primary); background: rgba(15,23,42,0.06); }
.htl-tab.is-active { background: #fff; color: var(--lmg-accent-strong, #0891b2); font-weight: 600; }
.htl-tab-count { font-size: 10px; background: rgba(15,23,42,0.10); padding: 1px 5px; border-radius: 8px; }
.htl-tab.is-active .htl-tab-count { background: var(--lmg-accent, #06b6d4); color: #fff; }

.htl-search-bar {
  display: flex; align-items: center; gap: 8px; padding: 6px 14px 10px; flex-shrink: 0;
  border-bottom: 1px solid rgba(15,23,42,0.04);
}
.htl-search-input-wrap { position: relative; flex: 1; min-width: 0; }
.htl-search-input {
  width: 100%; height: 28px; padding: 0 28px 0 10px;
  border: 1px solid rgba(15,23,42,0.10); border-radius: 4px; font-size: 12px;
  color: var(--lmg-text-primary); background: rgba(255,255,255,0.6); box-sizing: border-box;
}
.htl-search-input:focus { outline: none; border-color: var(--lmg-accent, #06b6d4); }
.htl-search-clear {
  position: absolute; right: 4px; top: 50%; transform: translateY(-50%);
  width: 20px; height: 20px; border: 0; background: transparent; cursor: pointer;
  font-size: 16px; color: var(--lmg-text-muted); border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
}
.htl-search-clear:hover { background: var(--lmg-hover-bg, rgba(15,23,42,0.04)); }
.htl-dep-select {
  height: 28px; padding: 0 22px 0 8px; border: 1px solid rgba(15,23,42,0.10); border-radius: 4px;
  font-size: 12px; color: var(--lmg-text-primary); background: rgba(255,255,255,0.6); cursor: pointer;
  flex-shrink: 0; max-width: 130px;
}
.htl-dep-select:focus { outline: none; border-color: var(--lmg-accent, #06b6d4); }

.htl-body { flex: 1; overflow-y: auto; padding: 4px 0; }
.htl-group { margin-bottom: 6px; }
.htl-group-head {
  position: sticky; top: 0; height: 24px; display: flex; align-items: center; padding: 0 14px;
  background: rgba(248,250,252,0.95); font-size: 11px; color: var(--lmg-text-secondary);
  font-weight: 600; z-index: 2; cursor: pointer; user-select: none;
}
.htl-group-head:hover { background: rgba(241,245,249,0.95); }
.htl-group-label { flex: 1; }
.htl-group-chev { font-size: 9px; color: var(--lmg-text-muted); }
.htl-empty { padding: 20px; color: var(--lmg-text-muted); text-align: center; }

/* 行 (选中语义) */
.htl-row {
  position: relative; display: flex; align-items: center; height: 56px; padding: 0 6px 0 0;
  cursor: pointer; transition: background 0.1s;
}
.htl-row:hover { background: rgba(6,182,212,0.07); }
.htl-row.is-selected { background: rgba(6,182,212,0.12); }
.htl-row.is-selected:hover { background: rgba(6,182,212,0.16); }
.htl-row.is-offline { opacity: 0.7; }
.htl-row.is-disabled { opacity: 0.4; pointer-events: none; cursor: not-allowed; }

.htl-row-sel-ind { width: 3px; align-self: stretch; background: transparent; flex-shrink: 0; }
.htl-row.is-selected .htl-row-sel-ind { background: var(--lmg-accent, #06b6d4); }

.htl-row-avatar {
  width: 28px; height: 28px; margin: 0 8px 0 9px; border-radius: 50%; overflow: hidden;
  display: flex; align-items: center; justify-content: center; background: #f1f5f9;
  flex-shrink: 0; border: 2px solid #cbd5e1; box-sizing: border-box;
}
.htl-row-avatar.is-online { border-color: var(--lmg-status-online, #10b981); }
.htl-row-avatar.is-offline { border-color: #cbd5e1; }
.htl-row-avatar img { width: 100%; height: 100%; object-fit: cover; display: block; }
.htl-avatar-initials { width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; font-size: 11px; font-weight: 700; }
.htl-avatar-device { font-size: 14px; line-height: 1; }

.htl-row-main { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 4px; padding-right: 4px; overflow: hidden; }
.htl-row-line1 { display: flex; align-items: center; gap: 6px; min-width: 0; }
.htl-row-line2 { display: flex; align-items: center; gap: 6px; min-width: 0; height: 18px; }
.htl-row-name {
  font-size: 13px; font-weight: 600; color: var(--lmg-text-primary);
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; flex: 1; min-width: 0;
}
.htl-name-fav { color: var(--lmg-accent, #06b6d4); margin-left: 4px; font-size: 11px; }
.htl-row-check { color: var(--lmg-accent, #06b6d4); font-weight: 700; font-size: 13px; flex-shrink: 0; }
.htl-row-tid {
  font-size: 11px; color: var(--lmg-text-muted); flex: 1; min-width: 0;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.htl-row-tid--empty { color: var(--lmg-text-muted); opacity: 0.5; }

.htl-row-detail {
  width: 32px; height: 32px; margin-left: 4px; border: 0; background: transparent;
  color: var(--lmg-text-muted); cursor: pointer; border-radius: 4px;
  display: flex; align-items: center; justify-content: center; flex-shrink: 0; align-self: center; padding: 0;
}
.htl-row-detail:hover { background: var(--lmg-hover-bg, rgba(15,23,42,0.04)); color: var(--lmg-text-primary); }
.htl-row-detail svg { width: 18px; height: 18px; display: block; }
</style>

<!--
  PersonnelListPanel.vue — 实时定位左侧浮窗 (S1)
  RTP-PL Spec (2026-05-29): 按对讲机+人员组织结构展现, 32px 紧凑行.
  S1: 数据派生 / 列表渲染 / 检索 / 部门筛选 / 3 tab 占位.

  Props:
    personnel:  Array<Personnel>   — /api/personnel 原始返回
    devices:    Array<Device>      — /api/devices 原始返回 (含全部 product_type)
    departments: Array<Department> — /api/departments flat list
    positions:  Object<device_id, position> — 位置 snapshot
    trackedKeys: Set<string>       — S2 才填; S1 传 new Set()
    favoriteKeys: Set<string>      — S2 才填; S1 传 new Set()
  Emits:
    click-row (key)
    hover-row (key | null)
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
      <span class="plp-title">人员</span>
      <span class="plp-counter">{{ totalRowCount }} 项 · {{ groups.length }} 组</span>
    </header>

    <div class="plp-tabs">
      <button
        v-for="t in TABS"
        :key="t.key"
        class="plp-tab"
        :class="{ 'is-active': activeTab === t.key }"
        :disabled="t.disabled"
        :title="t.disabled ? 'S2 阶段实现' : ''"
        type="button"
        @click="t.disabled || (activeTab = t.key)"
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
          <span class="plp-group-chev">{{ collapsedGroups.has(g.key) ? '▶' : '▼' }}</span>
        </div>
        <template v-if="!collapsedGroups.has(g.key)">
        <div
          v-for="r in g.rows"
          :key="r.key"
          class="plp-row"
          :class="{
            'is-tracked': trackedKeys.has(r.key),
            'is-favorited': favoriteKeys.has(r.key),
            'is-offline': !r.is_online,
          }"
          @mouseenter="$emit('hover-row', r.key)"
          @mouseleave="$emit('hover-row', null)"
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
              <span class="plp-row-name">{{ r.name }}<span v-if="favoriteKeys.has(r.key)" class="plp-name-fav">★</span></span>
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
              <button
                class="plp-row-btn plp-row-btn--track"
                :class="{ 'is-active': trackedKeys.has(r.key) }"
                @click.stop="$emit('track-toggle', r.key)"
                :title="trackedKeys.has(r.key) ? '取消跟踪' : '加入跟踪'"
                type="button"
              >
                <!-- Lucide Route: 跟踪 = 轨迹含义 (Star 留作收藏) -->
                <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" :fill="trackedKeys.has(r.key) ? 'currentColor' : 'none'" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                  <circle cx="6" cy="19" r="3"/>
                  <path d="M9 19h8.5a3.5 3.5 0 0 0 0-7h-11a3.5 3.5 0 0 1 0-7H15" fill="none"/>
                  <circle cx="18" cy="5" r="3"/>
                </svg>
              </button>
            </div>
          </div>
          <button
            class="plp-row-detail"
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
      <div v-if="groups.length === 0" class="plp-empty">无对讲机相关数据</div>
    </div>
  </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import {
  filterTalkieDevices,
  derivePersonRows,
  deriveOrphanTalkieRows,
  groupRowsByDepartment,
} from '../realtime/personnelRows.js'

// T11.6: 折叠状态 (localStorage 持久化)
const STORAGE_COLLAPSED = 'lmg.plp.collapsed'
const collapsed = ref(false)
try {
  if (localStorage.getItem(STORAGE_COLLAPSED) === '1') collapsed.value = true
} catch (_) {}
function setCollapsed(v) {
  collapsed.value = !!v
  try { localStorage.setItem(STORAGE_COLLAPSED, v ? '1' : '0') } catch (_) {}
  emit('collapse-change', collapsed.value)   // 2026-06-01: 告知父组件 (楼栋缩略条定位跟随)
}

const props = defineProps({
  personnel: { type: Array, default: () => [] },
  devices: { type: Array, default: () => [] },
  departments: { type: Array, default: () => [] },
  positions: { type: Object, default: () => ({}) },
  trackedKeys: { type: Set, default: () => new Set() },
  favoriteKeys: { type: Set, default: () => new Set() },
})
const emit = defineEmits(['locate', 'track-toggle', 'open-detail', 'hover-row', 'collapse-change'])
// 2026-06-01: 挂载时抛初始折叠态, 让父组件拿到初值定位楼栋缩略条
onMounted(() => emit('collapse-change', collapsed.value))

const talkieDevices = computed(() => filterTalkieDevices(props.devices))
const talkieIdSet = computed(() => new Set(talkieDevices.value.map(d => d.id)))
const personRows = computed(() => derivePersonRows(props.personnel, talkieIdSet.value, props.positions))
const orphanRows = computed(() => deriveOrphanTalkieRows(talkieDevices.value, props.personnel, props.positions))

// 2026-06-05 修 #1: 跟踪 tab 显示"全部被跟踪对象".
// personRows/orphanRows 已含的直接复用; 跟踪了但当前无对讲机绑定的人 / 已解绑的独立机 → 用
// personnel/devices 兜底建最简 row (标记无位置), 避免徽标计数与内容不一致 (徽标 2 / 内容 0).
const trackedRows = computed(() => {
  const present = new globalThis.Map()
  for (const r of personRows.value) present.set(r.key, r)
  for (const r of orphanRows.value) present.set(r.key, r)
  const out = []
  for (const key of props.trackedKeys) {
    if (present.has(key)) { out.push(present.get(key)); continue }
    const [kind, idStr] = String(key).split(':')
    const id = Number(idStr)
    if (kind === 'person') {
      const p = (props.personnel || []).find(x => x.id === id)
      if (p) out.push({
        kind: 'person', key, person_id: p.id, name: p.name,
        avatar: p.avatar || null, gender: p.gender || null, title: p.title || '',
        employee_id: p.employee_id || '', department_id: p.department_id || null,
        department_name: p.department_name || '', is_online: !!p.online,
        talkie_count: 0, talkie_bindings: [], primary_device_id: null,
        position: null, _noTalkie: true,
      })
    } else if (kind === 'device') {
      const d = (props.devices || []).find(x => (x.id ?? x.device_id) === id)
      if (d) out.push({
        kind: 'device', key, device_id: id,
        device_code: d.device_code || '', talkie_id: d.talkie_id || null,
        name: d.name || d.device_code || `设备 ${id}`, is_online: false, position: null,
      })
    }
  }
  return out
})

// T8: 检索 — 4 维 OR + debounce 200ms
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
// T10/T11.5: 4 segmented tab — S1 跟踪/收藏 disabled, 独立机激活
const activeTab = ref('all')
const TABS = computed(() => [
  { key: 'all', label: '全部', count: null, disabled: false },
  { key: 'tracked', label: '跟踪', count: trackedRows.value.length, disabled: false },
  { key: 'favorited', label: '收藏', count: props.favoriteKeys.size, disabled: false },
  { key: 'orphan', label: '未绑定', count: orphanRows.value.length, disabled: false },
])
// headerTitle 已删 (header 固定显示"人员", T11.5 用户规格)

// T11: 组折叠 (本地 state, 不持久化)
const collapsedGroups = ref(new Set())
function toggleGroup(key) {
  const next = new Set(collapsedGroups.value)
  if (next.has(key)) next.delete(key)
  else next.add(key)
  collapsedGroups.value = next
}

// T11.5: 部门单选下拉 (取代 T9 多选 chip)
const selectedDeptId = ref(null)  // null = 全部部门

const filteredPersonRows = computed(() => personRows.value.filter(r => {
  if (selectedDeptId.value != null && r.department_id !== selectedDeptId.value) return false
  return _rowMatches(r, searchQuery.value)
}))
const filteredOrphanRows = computed(() => orphanRows.value.filter(r => _rowMatches(r, searchQuery.value)))
const filteredTrackedRows = computed(() => trackedRows.value.filter(r => _rowMatches(r, searchQuery.value)))

// T11.5: groups 按 activeTab 切换数据源
// 'all' = 仅 person rows by department; 'orphan' = 仅 orphan rows; tracked/favorited S1 占位空
const groups = computed(() => {
  if (activeTab.value === 'orphan') {
    if (filteredOrphanRows.value.length === 0) return []
    return [{ key: '__orphan__', label: '独立对讲机', rows: filteredOrphanRows.value }]
  }
  if (activeTab.value === 'tracked') {
    // 2026-06-05 修 #1: 显示全部被跟踪对象 (含无对讲机绑定/无位置者), 与徽标计数同源 trackedRows
    if (filteredTrackedRows.value.length === 0) return []
    return [{ key: '__tracked__', label: '已跟踪', rows: filteredTrackedRows.value }]
  }
  if (activeTab.value === 'favorited') {
    const all = [...filteredPersonRows.value, ...filteredOrphanRows.value]
      .filter(r => props.favoriteKeys.has(r.key))
    if (all.length === 0) return []
    return [{ key: '__favorited__', label: '已收藏', rows: all }]
  }
  // 'all': 仅 person rows (orphan 已移到独立 tab)
  return groupRowsByDepartment(filteredPersonRows.value, [], props.departments)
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
  let bg = '#94a3b8'  // 灰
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

// T7.8: 行内 #talkie_id 显示 (38px 单行布局, subText/部门/职务移到详情卡 S2)
// 对讲机 ID 优先用 talkie_id (用户设置的, 如 2001), fallback device_code (uuid)
function _talkieIdOf(binding) {
  return binding?.talkie_id || binding?.device_code || ''
}
function primaryTalkieIdOf(row) {
  if (row.kind === 'person') {
    if (row.talkie_count === 1) return _talkieIdOf(row.talkie_bindings?.[0])
    if (row.talkie_count > 1) return `${row.talkie_count} 台`
    return ''
  }
  // device row: 行名已经是 device.name, talkie_id 是独立 ID
  // 若 name 已经是 talkie_id (e.g. Mock 对讲机-A-01 没设 talkie_id), 不重复
  const tid = row.talkie_id
  if (tid && String(tid) !== String(row.name)) return tid
  return ''
}
</script>

<style scoped>
/* T11.7: shell 容器 — 接受外部 class (如 .realtime__list absolute 定位), fab/list 在内部不受 absolute 影响 */
.personnel-list-shell {
  width: 100%;
  height: 100%;
  /* 当 collapsed 时 shell 仍占满 wrapper, 但内部 fab 是 inline-flex 44x44, 自然落 top-left */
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

/* T11.6: 收起态浮窗按钮 — 44x44 圆形 (跟其他玻璃浮窗呼应) */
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

/* T11.6: 展开态左上角收起按钮 — 覆盖在标题左侧 */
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

/* T10: 3 segmented tab — S1 跟踪/收藏 disabled */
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
.plp-tab:hover:not(:disabled) { color: var(--lmg-text-primary); background: rgba(15,23,42,0.06); }
.plp-tab.is-active {
  background: #fff;
  color: var(--lmg-accent-strong, #0891b2);
  font-weight: 600;
}
.plp-tab:disabled { opacity: 0.4; cursor: not-allowed; }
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
  padding: 12px 14px 8px 48px;        /* padding-left 48 = 8 (margin) + 32 (btn) + 8 (gap) 让位 .plp-collapse-btn */
  flex-shrink: 0;
}
.plp-title {
  flex: 1;
  font-size: 13px;                    /* T11.6: 跟 ModeCapsule 一致 */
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
.plp-row-debug {
  padding: 4px 14px;
  font-size: 12px;
}

.plp-empty {
  padding: 20px;
  color: var(--lmg-text-muted);
  text-align: center;
}

/* RTP-PL S1 T7.9: 60px 双行布局 (用户精确规格) — line1 姓名+位置胶囊, line2 #talkie_id+定位+跟踪, 右侧详情按钮居中 */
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
.plp-row.is-tracked { background: rgba(6,182,212,0.10); }
.plp-row.is-tracked:hover { background: rgba(6,182,212,0.15); }
.plp-row.is-offline { opacity: 0.7; }

.plp-row-track-ind {
  width: 3px;
  align-self: stretch;
  background: transparent;
  flex-shrink: 0;
}
.plp-row.is-tracked .plp-row-track-ind { background: var(--lmg-accent, #06b6d4); }

/* 头像 28px 圆 + 2px 状态色边框 (在线绿/离线灰) — 替代状态 dot */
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

/* 主区 — flex column 装 line1 + line2 */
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
.plp-name-fav { color: var(--lmg-accent, #06b6d4); margin-left: 4px; font-size: 11px; }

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

/* 位置胶囊 — line1 右侧, 按语义着色 (室外绿 / 室内 cyan / 无灰) */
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

/* line2 小图标按钮 (定位 + 跟踪) — 22×22 + 14px svg */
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
.plp-row-btn--track.is-active {
  color: var(--lmg-accent, #06b6d4);
}

/* 右侧详情按钮 — 垂直居中跨两行, 32×32 + 18 svg */
.plp-row-detail {
  width: 32px;
  height: 32px;
  margin-left: 4px;
  border: 0;
  background: transparent;
  color: var(--lmg-text-muted);
  cursor: pointer;
  border-radius: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  align-self: center;
  padding: 0;
}
.plp-row-detail:hover {
  background: var(--lmg-hover-bg, rgba(15,23,42,0.04));
  color: var(--lmg-text-primary);
}
.plp-row-detail svg {
  width: 18px;
  height: 18px;
  display: block;
}

/* T8/T11.5: 检索框 + 部门下拉 同行 */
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


/* T7.7: 整体浮窗背景 0.96 跟其他卡片一致 (覆盖 .lmg-panel 默认 0.72) */
.personnel-list-panel {
  background: rgba(255, 255, 255, 0.96);
}
</style>

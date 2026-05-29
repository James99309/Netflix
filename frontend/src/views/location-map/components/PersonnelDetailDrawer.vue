<!--
  PersonnelDetailDrawer.vue — RTP-PL S2 T8.
  人员/独立机详情卡 (右侧 360px 抽屉, 替换 RealtimePositioning 的旧 DeviceDetailDrawer).
  HistoryTrajectory 仍用旧 DeviceDetailDrawer, 不互相影响 (memory: 三方独立).
-->
<template>
  <transition name="pdd-slide">
    <div v-if="open && (person || device)" class="personnel-detail-drawer lmg-panel">
      <button class="pdd-close" @click="$emit('update:open', false)" title="关闭" type="button">×</button>

      <!-- ===== person 详情 ===== -->
      <template v-if="person">
        <header class="pdd-head">
          <div class="pdd-avatar pdd-avatar--big" :class="online(person) ? 'is-online' : 'is-offline'">
            <img v-if="person.avatar" :src="person.avatar" @error="$event.target.style.display='none'" />
            <div v-else class="pdd-avatar-initials" :style="initialsStyle(person)">{{ initialsOf(person.name) }}</div>
          </div>
          <div class="pdd-head-text">
            <div class="pdd-name">
              {{ person.name }}<span v-if="person.nickname" class="pdd-nickname">{{ person.nickname }}</span>
            </div>
            <div class="pdd-sub">{{ person.department_name || '未分部门' }}{{ person.title ? ' · ' + person.title : '' }}</div>
            <div v-if="person.employee_id" class="pdd-eid">#{{ person.employee_id }}</div>
          </div>
        </header>

        <!-- 主操作行 -->
        <div class="pdd-actions">
          <button
            class="pdd-btn"
            :class="{ 'is-active': isTracked }"
            :title="isTracked ? '取消跟踪' : '加入跟踪'"
            @click="$emit('track-toggle', activeKey)"
            type="button"
          >
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <circle cx="6" cy="19" r="3"/>
              <path d="M9 19h8.5a3.5 3.5 0 0 0 0-7h-11a3.5 3.5 0 0 1 0-7H15" fill="none"/>
              <circle cx="18" cy="5" r="3" :fill="isTracked ? 'currentColor' : 'none'"/>
            </svg>
            <span>跟踪</span>
          </button>
          <button
            class="pdd-btn"
            :class="{ 'is-active': isFavorited }"
            :title="isFavorited ? '取消收藏' : '加入收藏'"
            @click="$emit('favorite-toggle', activeKey)"
            type="button"
          >
            <svg viewBox="0 0 24 24" :fill="isFavorited ? 'currentColor' : 'none'" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>
            </svg>
            <span>收藏</span>
          </button>
          <button class="pdd-btn" title="一键定位" @click="$emit('locate', activeKey)" type="button">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <circle cx="12" cy="12" r="10"/>
              <line x1="22" y1="12" x2="18" y2="12"/>
              <line x1="6" y1="12" x2="2" y2="12"/>
              <line x1="12" y1="6" x2="12" y2="2"/>
              <line x1="12" y1="22" x2="12" y2="18"/>
            </svg>
            <span>定位</span>
          </button>
          <button class="pdd-btn" title="历史轨迹" @click="$emit('jump-history', activeKey)" type="button">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <path d="M3 12a9 9 0 1 0 9-9 9.74 9.74 0 0 0-6.74 2.74L3 8"/>
              <polyline points="3 3 3 8 8 8"/>
              <line x1="12" y1="7" x2="12" y2="12"/>
              <line x1="12" y1="12" x2="15.5" y2="14.5"/>
            </svg>
            <span>历史</span>
          </button>
        </div>

        <!-- 关键指标 -->
        <div class="pdd-section">
          <div class="pdd-metric">
            <span class="pdd-metric-icon">📍</span>
            <span class="pdd-metric-label">位置</span>
            <span class="pdd-metric-value">{{ personLocText(person) }}</span>
          </div>
          <div v-if="person.phone" class="pdd-metric">
            <span class="pdd-metric-icon">📞</span>
            <span class="pdd-metric-label">手机</span>
            <a class="pdd-metric-value pdd-metric-link" :href="`tel:${person.phone}`">{{ person.phone }}</a>
          </div>
          <div v-if="person.role" class="pdd-metric">
            <span class="pdd-metric-icon">🛡</span>
            <span class="pdd-metric-label">角色</span>
            <span class="pdd-metric-value">{{ roleText(person.role) }}</span>
          </div>
          <div class="pdd-metric">
            <span class="pdd-metric-icon">🕐</span>
            <span class="pdd-metric-label">最后活跃</span>
            <span class="pdd-metric-value">{{ relTime(person.last_active_at) }}</span>
          </div>
        </div>

        <!-- 绑定对讲机 -->
        <div v-if="bindings.length > 0" class="pdd-section">
          <div class="pdd-section-title">绑定对讲机 ({{ bindings.length }} 台)</div>
          <div v-for="b in bindings" :key="b.binding_id || b.device_id" class="pdd-binding-card">
            <div class="pdd-binding-icon">📻</div>
            <div class="pdd-binding-body">
              <div class="pdd-binding-name">{{ b.device_name || `设备 ${b.device_id}` }}</div>
              <div class="pdd-binding-meta">
                <span class="pdd-binding-tid">#{{ b.talkie_id || b.device_code || b.device_id }}</span>
                <span class="pdd-binding-dot" :class="bindingOnlineClass(b)"></span>
                <span class="pdd-binding-loc">{{ bindingLocText(b) }}</span>
              </div>
            </div>
            <button class="pdd-binding-jump" @click="$emit('open-device', b.device_id)" title="查看设备详情" type="button">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <polyline points="9 18 15 12 9 6"/>
              </svg>
            </button>
          </div>
        </div>

        <!-- 备注 (默认折叠) -->
        <details v-if="person.remark" class="pdd-section pdd-remark">
          <summary>备注</summary>
          <div class="pdd-remark-text">{{ person.remark }}</div>
        </details>
      </template>

      <!-- ===== 独立对讲机详情 ===== -->
      <template v-if="device">
        <header class="pdd-head">
          <div class="pdd-avatar pdd-avatar--device">📻</div>
          <div class="pdd-head-text">
            <div class="pdd-name">{{ device.name || `对讲机 ${device.id || device.device_id}` }}</div>
            <div class="pdd-sub">独立对讲机 (未绑人员)</div>
            <div class="pdd-eid">#{{ device.talkie_id || device.device_code || device.id || device.device_id }}</div>
          </div>
        </header>

        <div class="pdd-actions">
          <button
            class="pdd-btn"
            :class="{ 'is-active': isTracked }"
            @click="$emit('track-toggle', activeKey)"
            type="button"
          >
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <circle cx="6" cy="19" r="3"/>
              <path d="M9 19h8.5a3.5 3.5 0 0 0 0-7h-11a3.5 3.5 0 0 1 0-7H15" fill="none"/>
              <circle cx="18" cy="5" r="3" :fill="isTracked ? 'currentColor' : 'none'"/>
            </svg>
            <span>跟踪</span>
          </button>
          <button
            class="pdd-btn"
            :class="{ 'is-active': isFavorited }"
            @click="$emit('favorite-toggle', activeKey)"
            type="button"
          >
            <svg viewBox="0 0 24 24" :fill="isFavorited ? 'currentColor' : 'none'" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/>
            </svg>
            <span>收藏</span>
          </button>
          <button class="pdd-btn" @click="$emit('locate', activeKey)" type="button">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <circle cx="12" cy="12" r="10"/>
              <line x1="22" y1="12" x2="18" y2="12"/>
              <line x1="6" y1="12" x2="2" y2="12"/>
              <line x1="12" y1="6" x2="12" y2="2"/>
              <line x1="12" y1="22" x2="12" y2="18"/>
            </svg>
            <span>定位</span>
          </button>
          <button class="pdd-btn" @click="$emit('jump-history', activeKey)" type="button">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <path d="M3 12a9 9 0 1 0 9-9 9.74 9.74 0 0 0-6.74 2.74L3 8"/>
              <polyline points="3 3 3 8 8 8"/>
              <line x1="12" y1="7" x2="12" y2="12"/>
              <line x1="12" y1="12" x2="15.5" y2="14.5"/>
            </svg>
            <span>历史</span>
          </button>
        </div>

        <div class="pdd-section">
          <div class="pdd-metric">
            <span class="pdd-metric-icon">📍</span>
            <span class="pdd-metric-label">位置</span>
            <span class="pdd-metric-value">{{ deviceLocText(device) }}</span>
          </div>
          <div class="pdd-metric">
            <span class="pdd-metric-icon">●</span>
            <span class="pdd-metric-label">状态</span>
            <span class="pdd-metric-value">{{ deviceOnline(device) ? '在线' : '离线' }}</span>
          </div>
        </div>
      </template>
    </div>
  </transition>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  open: { type: Boolean, default: false },
  activeKey: { type: String, default: null },
  personnel: { type: Array, default: () => [] },
  devices: { type: Array, default: () => [] },
  positions: { type: Object, default: () => ({}) },
  tracking: { type: Object, required: true },
  favorites: { type: Object, required: true },
})
defineEmits(['update:open', 'track-toggle', 'favorite-toggle', 'locate', 'jump-history', 'open-device'])

function _parseKey(key) {
  if (!key) return null
  const [kind, id] = String(key).split(':')
  return { kind, id: Number(id) }
}

const parsedKey = computed(() => _parseKey(props.activeKey))

const person = computed(() => {
  const p = parsedKey.value
  if (!p || p.kind !== 'person') return null
  return props.personnel.find(x => x.id === p.id) || null
})

const device = computed(() => {
  const p = parsedKey.value
  if (!p || p.kind !== 'device') return null
  return props.devices.find(d => (d.id ?? d.device_id) === p.id) || null
})

const isTracked = computed(() => props.tracking.isTracked(props.activeKey))
const isFavorited = computed(() => props.favorites.isFavorite(props.activeKey))

const bindings = computed(() => person.value?.active_bindings || [])

// ===== helpers =====
function initialsOf(name) {
  if (!name) return '?'
  return String(name).trim()[0].toUpperCase()
}
function initialsStyle(p) {
  const g = p?.gender || ''
  let bg = '#94a3b8'
  if (g === '男') bg = '#3b82f6'
  else if (g === '女') bg = '#ec4899'
  return { background: bg, color: '#fff' }
}
function online(p) { return !!p.online }
function roleText(role) {
  if (role === 'engineer') return '工程'
  if (role === 'security') return '保安'
  return role
}
function relTime(iso) {
  if (!iso) return '—'
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  const diff = (Date.now() - d.getTime()) / 1000
  if (diff < 30) return '刚刚'
  if (diff < 60) return Math.round(diff) + ' 秒前'
  if (diff < 3600) return Math.round(diff / 60) + ' 分钟前'
  if (diff < 86400) return Math.round(diff / 3600) + ' 小时前'
  if (diff < 86400 * 30) return Math.round(diff / 86400) + ' 天前'
  return d.toLocaleDateString('zh-CN')
}
function personLocText(p) {
  // 取第一个对讲机的位置作 person 位置
  const firstBind = (p.active_bindings || [])[0]
  if (!firstBind) return '未绑对讲机'
  const pos = props.positions[firstBind.device_id]
  return _locText(pos, !!p.online)
}
function bindingOnlineClass(b) {
  const pos = props.positions[b.device_id]
  return pos && !pos.is_stale ? 'is-online' : 'is-offline'
}
function bindingLocText(b) {
  const pos = props.positions[b.device_id]
  return _locText(pos, !!(pos && !pos.is_stale))
}
function deviceLocText(d) {
  const id = d.id ?? d.device_id
  const pos = props.positions[id]
  return _locText(pos, !!(pos && !pos.is_stale))
}
function deviceOnline(d) {
  const id = d.id ?? d.device_id
  const pos = props.positions[id]
  return !!(pos && !pos.is_stale)
}
function _locText(pos, isOnline) {
  if (!isOnline) return '--'
  if (!pos) return '等待…'
  if (pos.mode === 'indoor' && pos.indoor) {
    const area = pos.indoor.area_name || `A${pos.indoor.area_id ?? ''}`
    const floor = pos.indoor.floor_label || (pos.indoor.floor_id != null ? `${pos.indoor.floor_id}F` : '')
    return `室内 ${area}${floor ? ' ' + floor : ''}`.trim()
  }
  if (pos.mode === 'outdoor') return '室外'
  return '--'
}
</script>

<style scoped>
.personnel-detail-drawer {
  position: relative;
  width: 360px;
  height: auto;                       /* T8.1: 自适应内容高度, 由父 wrapper max-height 限超屏 */
  max-height: 100%;
  display: flex;
  flex-direction: column;
  overflow-y: auto;
  overflow-x: hidden;
  font-size: 12px;
  color: var(--lmg-text-primary);
  background: rgba(255, 255, 255, 0.96);
}

.pdd-close {
  position: absolute;
  top: 8px;
  right: 8px;
  z-index: 5;
  width: 28px;
  height: 28px;
  border: 0;
  background: transparent;
  font-size: 20px;
  color: var(--lmg-text-muted);
  cursor: pointer;
  border-radius: 4px;
  line-height: 1;
}
.pdd-close:hover { background: var(--lmg-hover-bg, rgba(15,23,42,0.04)); color: var(--lmg-text-primary); }

/* ===== Head ===== */
.pdd-head {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 16px 36px 12px 16px;
  border-bottom: 1px solid rgba(15,23,42,0.06);
}
.pdd-avatar {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  overflow: hidden;
  flex-shrink: 0;
  background: #f1f5f9;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 2px solid #cbd5e1;
  box-sizing: border-box;
}
.pdd-avatar.is-online { border-color: var(--lmg-status-online, #10b981); }
.pdd-avatar.is-offline { border-color: #cbd5e1; }
.pdd-avatar--device { background: #f1f5f9; font-size: 28px; border: 0; }
.pdd-avatar img { width: 100%; height: 100%; object-fit: cover; display: block; }
.pdd-avatar-initials {
  width: 100%; height: 100%;
  display: flex; align-items: center; justify-content: center;
  font-size: 22px; font-weight: 700;
}

.pdd-head-text { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px; }
.pdd-name { font-size: 16px; font-weight: 600; color: var(--lmg-text-primary); }
.pdd-nickname {
  margin-left: 6px;
  font-size: 12px;
  font-weight: 400;
  color: var(--lmg-text-muted);
}
.pdd-sub { font-size: 12px; color: var(--lmg-text-secondary); }
.pdd-eid { font-size: 11px; color: var(--lmg-text-muted); font-family: ui-monospace, monospace; }

/* ===== 主操作行 ===== */
.pdd-actions {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 4px;
  padding: 10px 12px;
  border-bottom: 1px solid rgba(15,23,42,0.04);
}
.pdd-btn {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 3px;
  padding: 8px 4px;
  border: 0;
  background: transparent;
  border-radius: 6px;
  cursor: pointer;
  color: var(--lmg-text-secondary);
  font-size: 11px;
  transition: all 0.12s;
}
.pdd-btn:hover {
  background: var(--lmg-hover-bg, rgba(15,23,42,0.04));
  color: var(--lmg-accent, #06b6d4);
}
.pdd-btn.is-active {
  background: rgba(6, 182, 212, 0.10);
  color: var(--lmg-accent-strong, #0891b2);
}
.pdd-btn svg { width: 18px; height: 18px; display: block; }

/* ===== Section ===== */
.pdd-section {
  padding: 12px 16px;
  border-bottom: 1px solid rgba(15,23,42,0.04);
}
.pdd-section:last-child { border-bottom: 0; }
.pdd-section-title {
  font-size: 11px;
  font-weight: 600;
  color: var(--lmg-text-secondary);
  margin-bottom: 8px;
}

.pdd-metric {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 0;
  font-size: 12px;
}
.pdd-metric-icon { width: 18px; text-align: center; flex-shrink: 0; }
.pdd-metric-label {
  width: 56px;
  color: var(--lmg-text-muted);
  flex-shrink: 0;
}
.pdd-metric-value {
  flex: 1;
  color: var(--lmg-text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.pdd-metric-link { color: var(--lmg-accent-strong, #0891b2); text-decoration: none; }
.pdd-metric-link:hover { text-decoration: underline; }

/* ===== 绑定对讲机卡 ===== */
.pdd-binding-card {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 10px;
  margin-top: 6px;
  background: rgba(248, 250, 252, 0.6);
  border: 1px solid rgba(15,23,42,0.06);
  border-radius: 8px;
}
.pdd-binding-icon { font-size: 20px; flex-shrink: 0; }
.pdd-binding-body { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 2px; }
.pdd-binding-name {
  font-size: 13px;
  font-weight: 500;
  color: var(--lmg-text-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.pdd-binding-meta {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 11px;
  color: var(--lmg-text-muted);
}
.pdd-binding-tid { font-family: ui-monospace, monospace; }
.pdd-binding-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #94a3b8;
}
.pdd-binding-dot.is-online { background: var(--lmg-status-online, #10b981); }
.pdd-binding-loc { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.pdd-binding-jump {
  width: 24px;
  height: 24px;
  border: 0;
  background: transparent;
  cursor: pointer;
  color: var(--lmg-text-muted);
  border-radius: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.pdd-binding-jump:hover {
  background: var(--lmg-hover-bg, rgba(15,23,42,0.04));
  color: var(--lmg-text-primary);
}
.pdd-binding-jump svg { width: 14px; height: 14px; display: block; }

/* ===== 备注 ===== */
.pdd-remark summary {
  cursor: pointer;
  font-size: 12px;
  font-weight: 600;
  color: var(--lmg-text-secondary);
  user-select: none;
}
.pdd-remark-text {
  margin-top: 6px;
  font-size: 12px;
  color: var(--lmg-text-primary);
  white-space: pre-wrap;
  line-height: 1.5;
}

/* ===== Slide in/out ===== */
.pdd-slide-enter-active, .pdd-slide-leave-active { transition: transform 0.22s ease-out, opacity 0.18s; }
.pdd-slide-enter-from { transform: translateX(20px); opacity: 0; }
.pdd-slide-leave-to { transform: translateX(20px); opacity: 0; }
</style>

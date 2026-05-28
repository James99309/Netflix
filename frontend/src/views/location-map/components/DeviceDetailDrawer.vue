<!--
  DeviceDetailDrawer.vue — 右侧详情抽屉 (Sprint 3.4 重排, 2026-05-28)

  改动 (Spec §8):
    C1 主操作区上移: "设为主目标 / 跟踪中" 互斥大按钮 + 取消跟踪
    C2 关键指标分区: 状态 / 位置 / 电量 / 信号 4-5 行 highlight
    C3 详细字段折叠 (默认收起): 类型 / 系统 / 网关 / 注册时间
    C4 多目标 tabs 溢出: ≥6 个改 "+N ▾" popover (实际跟踪上限 5, 防御性留)
    C5 主目标标识: tab 上 ★ + cyan 高亮
    C6 信号 0-1 → dBm 单位 (`-100 + 70*v` 估算)

  Props:
    open: boolean
    devices: Array<DeviceWithPosition>     — 当前选中跟踪目标 (≤5), 抽屉 tabs 切换
    activeId: number | null                — 当前 tab 高亮 (primary)
    mode: 'outdoor' | 'indoor'

  Emits:
    update:open (bool)
    update:activeId (id)
    set-primary (id)                        — 新增: 主操作"设为主目标"
    track (id)                              — 开始跟踪 (现有, 列表里点)
    untrack (id)
    jump-history (id)
    jump-floor (id)
    open-device (id)
-->
<template>
  <transition name="drawer-slide">
    <aside v-if="open" class="device-detail-drawer">
      <!-- Head: 关闭 -->
      <div class="drawer__head">
        <span class="drawer__head-title">详情</span>
        <button class="drawer__close" @click="$emit('update:open', false)">×</button>
      </div>

      <!-- 多目标 tabs (溢出 +N ▾) -->
      <div v-if="devices.length > 0" class="drawer__tabs">
        <button
          v-for="d in visibleTabs"
          :key="d.device_id"
          class="drawer__tab"
          :class="{ active: d.device_id === activeId, primary: tracking.isPrimary(d.device_id) }"
          @click="$emit('update:activeId', d.device_id)"
        >
          <span :class="['drawer__tab-dot', `is-${d._status}`]"></span>
          <span class="drawer__tab-name">{{ d.name }}</span>
          <span v-if="tracking.isPrimary(d.device_id)" class="drawer__tab-star">★</span>
        </button>
        <button v-if="overflowTabs.length > 0" class="drawer__tab drawer__tab--more" @click="overflowOpen = !overflowOpen">
          +{{ overflowTabs.length }} ▾
        </button>
        <div v-if="overflowOpen" class="drawer__tab-popover" @click.stop>
          <button
            v-for="d in overflowTabs"
            :key="d.device_id"
            class="drawer__tab-pop-item"
            :class="{ active: d.device_id === activeId }"
            @click="$emit('update:activeId', d.device_id); overflowOpen = false"
          >
            <span :class="['drawer__tab-dot', `is-${d._status}`]"></span>
            {{ d.name }}
          </button>
        </div>
      </div>

      <!-- Body -->
      <div v-if="activeDevice" class="drawer__body">
        <!-- 设备名 + ID copy -->
        <div class="drawer__name-row">
          <strong class="drawer__name">{{ activeDevice.name }}</strong>
          <small class="drawer__code copy" @click="copy(activeDevice.device_code)" title="点击复制设备编号">{{ activeDevice.device_code }} ⎘</small>
        </div>

        <!-- C1: 主操作区 (互斥大按钮) -->
        <div class="drawer__main-action">
          <button
            v-if="!isTracked"
            class="action-btn action-btn--primary"
            @click="$emit('track', activeDevice.device_id)"
          >⊕ 开始跟踪</button>
          <template v-else>
            <button
              class="action-btn"
              :class="{ 'action-btn--primary': !isPrimary }"
              :disabled="isPrimary"
              @click="$emit('set-primary', activeDevice.device_id)"
            >⊕ {{ isPrimary ? '主目标' : '设为主目标' }}</button>
            <button class="action-btn action-btn--ghost" @click="$emit('untrack', activeDevice.device_id)">✗ 取消跟踪</button>
          </template>
        </div>

        <!-- C2: 关键指标分区 -->
        <div class="drawer__key-section">
          <!-- 状态 -->
          <div class="row">
            <div class="row__label">状态</div>
            <div class="row__value">
              <span :class="['status-badge', `is-${activeDevice._status}`]">{{ statusLabel(activeDevice._status) }}</span>
              <small v-if="activeDevice.last_heartbeat_at" class="muted">心跳 {{ relativeTime(activeDevice.last_heartbeat_at) }}</small>
            </div>
          </div>

          <!-- 位置 -->
          <div class="row">
            <div class="row__label">位置</div>
            <div class="row__value">
              <template v-if="activeDevice._position?.mode === 'outdoor'">
                <code class="loc">{{ fmtLngLat(activeDevice._position.outdoor) }}</code>
                <small v-if="activeDevice.location_desc" class="muted">{{ activeDevice.location_desc }}</small>
              </template>
              <template v-else-if="activeDevice._position?.mode === 'indoor'">
                <span>{{ activeDevice._position.indoor.area_name }} → {{ activeDevice._position.indoor.floor_label }}</span>
                <small class="muted">({{ activeDevice._position.indoor.x.toFixed(1) }}, {{ activeDevice._position.indoor.y.toFixed(1) }}) m</small>
                <small v-if="activeDevice._position.indoor.nearest_beacon_name" class="muted">
                  近 {{ activeDevice._position.indoor.nearest_beacon_name }} ({{ activeDevice._position.indoor.distance_to_beacon_m?.toFixed(1) }}m)
                </small>
              </template>
              <template v-else>
                <small class="muted">未定位</small>
              </template>
            </div>
          </div>

          <!-- 电量 -->
          <div v-if="activeDevice.battery_percent != null" class="row">
            <div class="row__label">电量</div>
            <div class="row__value">
              <div class="bar">
                <div class="bar__fill" :style="{ width: activeDevice.battery_percent + '%' }"
                     :class="batteryColor(activeDevice.battery_percent)"></div>
              </div>
              <small>{{ activeDevice.battery_percent }}%</small>
            </div>
          </div>

          <!-- 信号 (C6: 0-1 → dBm 估算) -->
          <div v-if="activeDevice.signal_strength != null" class="row">
            <div class="row__label">信号</div>
            <div class="row__value">
              <div class="bar">
                <div class="bar__fill is-info" :style="{ width: (activeDevice.signal_strength * 100) + '%' }"></div>
              </div>
              <small>{{ formatDbm(activeDevice.signal_strength) }}</small>
            </div>
          </div>
        </div>

        <!-- C3: 详细字段 (折叠) -->
        <details class="drawer__more">
          <summary>详细字段</summary>
          <div class="drawer__more-body">
            <div class="row">
              <div class="row__label">类型</div>
              <div class="row__value">
                <span class="row__icon" v-html="getIcon(activeDevice)"></span>
                {{ activeDevice.product_type_name || '-' }}
              </div>
            </div>
            <div class="row">
              <div class="row__label">系统</div>
              <div class="row__value"><small class="muted">{{ activeDevice.system_name || '-' }}</small></div>
            </div>
            <div class="row">
              <div class="row__label">网关</div>
              <div class="row__value"><small class="muted">{{ activeDevice.gateway_id || '-' }}</small></div>
            </div>
          </div>
        </details>

        <!-- 次要操作 -->
        <div class="drawer__sub-actions">
          <button class="action-btn action-btn--ghost" @click="$emit('jump-history', activeDevice.device_id)">查看历史轨迹</button>
          <button
            v-if="mode === 'outdoor' && activeDevice._position?.mode === 'indoor'"
            class="action-btn action-btn--ghost"
            @click="$emit('jump-floor', activeDevice.device_id)"
          >跳到该楼层</button>
          <button class="action-btn action-btn--ghost" @click="$emit('open-device', activeDevice.device_id)">设备详情</button>
        </div>
      </div>

      <div v-else class="drawer__empty">未选中设备</div>
    </aside>
  </transition>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useTrackingStore } from '../../../stores/tracking'

const props = defineProps({
  open: { type: Boolean, default: false },
  devices: { type: Array, default: () => [] },
  activeId: { type: Number, default: null },
  mode: { type: String, default: 'outdoor' },
})

defineEmits([
  'update:open', 'update:activeId',
  'set-primary', 'track', 'untrack',
  'jump-history', 'jump-floor', 'open-device',
])

const tracking = useTrackingStore()
const STATUS_LABEL = { online: '在线', alarm: '告警', offline: '离线' }

const MAX_VISIBLE_TABS = 4
const overflowOpen = ref(false)

const visibleTabs = computed(() => props.devices.slice(0, MAX_VISIBLE_TABS))
const overflowTabs = computed(() => props.devices.slice(MAX_VISIBLE_TABS))

const activeDevice = computed(() => props.devices.find(d => d.device_id === props.activeId))
const isTracked = computed(() => activeDevice.value && tracking.isTracked(activeDevice.value.device_id))
const isPrimary = computed(() => activeDevice.value && tracking.isPrimary(activeDevice.value.device_id))

function statusLabel(s) { return STATUS_LABEL[s] || s }

function _iconAssetHtml(iconAsset, size) {
  if (!iconAsset) return `<span class="drawer__icon-placeholder">?</span>`
  const url = iconAsset.file_url || ''
  if (iconAsset.file_format === 'emoji' || url.startsWith('emoji:')) {
    const char = url.startsWith('emoji:') ? url.substring(6) : url
    return `<span style="font-size:${Math.round(size * 0.85)}px;">${char}</span>`
  }
  if (url) {
    return `<img src="${url}" width="${size}" height="${size}" alt="" />`
  }
  return `<span class="drawer__icon-placeholder">?</span>`
}

function getIcon(d) { return _iconAssetHtml(d.icon_asset, 16) }

function fmtLngLat(o) { return o ? `${o.lng.toFixed(5)}, ${o.lat.toFixed(5)}` : '-' }

// Sprint 3.4 C6: 信号 0-1 → dBm 估算 (-100 + 70*v 简单线性映射)
function formatDbm(v) {
  if (v == null) return '-'
  if (v > 1) return `${Math.round(v)} dBm`  // 后端已是 dBm 直接显示
  const dbm = Math.round(-100 + v * 70)
  return `${dbm} dBm`
}

function relativeTime(iso) {
  if (!iso) return '-'
  const ms = Date.now() - new Date(iso).getTime()
  if (ms < 60_000) return '刚刚'
  if (ms < 3_600_000) return `${Math.floor(ms / 60_000)} 分钟前`
  return `${Math.floor(ms / 3_600_000)} 小时前`
}

function batteryColor(p) {
  if (p < 20) return 'is-danger'
  if (p < 50) return 'is-warning'
  return 'is-ok'
}

function copy(text) {
  if (!text) return
  navigator.clipboard?.writeText(text)
}
</script>

<style scoped>
.device-detail-drawer {
  /* RealtimePositioning :deep() 会强制 position: relative + 浮窗外层定位; 这里只定义内部布局 */
  position: absolute;
  top: 0;
  right: 0;
  bottom: 0;
  width: 400px;
  background: #fff;
  border-left: 1px solid #e5e7eb;
  box-shadow: -4px 0 12px rgba(0,0,0,0.06);
  display: flex;
  flex-direction: column;
  z-index: 50;
}

/* Head: 简洁, 关闭右上角 */
.drawer__head {
  display: flex;
  align-items: center;
  padding: 12px 16px;
  border-bottom: 1px solid rgba(15,23,42,0.06);
}
.drawer__head-title { flex: 1; font-weight: 600; color: var(--lmg-text-primary); font-size: 13px; }
.drawer__close {
  width: 28px;
  height: 28px;
  border: 0;
  background: transparent;
  font-size: 20px;
  cursor: pointer;
  color: var(--lmg-text-muted);
  line-height: 1;
  border-radius: 6px;
}
.drawer__close:hover { background: var(--lmg-hover-bg); color: var(--lmg-text-primary); }

/* Tabs: 横向滚动 + 溢出 popover */
.drawer__tabs {
  display: flex;
  gap: 4px;
  padding: 8px 12px;
  border-bottom: 1px solid rgba(15,23,42,0.06);
  position: relative;
  overflow-x: auto;
}
.drawer__tab {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  border: 1px solid rgba(15,23,42,0.08);
  background: transparent;
  border-radius: 14px;
  font-size: 12px;
  cursor: pointer;
  color: var(--lmg-text-primary);
  white-space: nowrap;
  flex-shrink: 0;
  transition: background 0.12s, color 0.12s;
}
.drawer__tab:hover { background: var(--lmg-hover-bg); }
.drawer__tab.active {
  background: var(--lmg-accent);
  color: var(--lmg-text-on-accent);
  border-color: var(--lmg-accent);
}
.drawer__tab--more { color: var(--lmg-text-muted); }
.drawer__tab-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
}
.drawer__tab-dot.is-online { background: var(--lmg-status-online); }
.drawer__tab-dot.is-alarm { background: var(--lmg-status-alarm); }
.drawer__tab-dot.is-offline { background: var(--lmg-status-offline); }
.drawer__tab-star { color: #facc15; font-size: 11px; }

.drawer__tab-popover {
  position: absolute;
  top: calc(100% + 4px);
  right: 12px;
  background: rgba(255,255,255,0.96);
  border: 1px solid rgba(15,23,42,0.08);
  border-radius: 8px;
  box-shadow: 0 6px 20px rgba(8,15,40,0.12);
  padding: 4px;
  min-width: 160px;
  z-index: 100;
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.drawer__tab-pop-item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 10px;
  border: 0;
  background: transparent;
  text-align: left;
  cursor: pointer;
  border-radius: 4px;
  font-size: 12px;
  color: var(--lmg-text-primary);
}
.drawer__tab-pop-item:hover { background: var(--lmg-hover-bg); }
.drawer__tab-pop-item.active { background: var(--lmg-accent-soft); color: var(--lmg-accent-strong); }

/* Body */
.drawer__body {
  flex: 1;
  overflow-y: auto;
  padding: 12px 16px;
}

.drawer__name-row {
  display: flex;
  align-items: baseline;
  gap: 8px;
  padding-bottom: 10px;
  border-bottom: 1px solid rgba(15,23,42,0.06);
  margin-bottom: 10px;
}
.drawer__name { color: var(--lmg-text-primary); font-size: 14px; }
.drawer__code {
  color: var(--lmg-text-muted);
  cursor: pointer;
  font-size: 11px;
  font-family: var(--font-mono, monospace);
}
.drawer__code:hover { color: var(--lmg-accent-strong); }

/* C1: 主操作 */
.drawer__main-action {
  display: flex;
  gap: 8px;
  margin-bottom: 14px;
}
.drawer__main-action .action-btn {
  flex: 1;
}

/* C2: 关键指标 */
.drawer__key-section {
  padding: 6px 0;
  border-top: 1px solid rgba(15,23,42,0.06);
  border-bottom: 1px solid rgba(15,23,42,0.06);
}

.row { display: flex; padding: 8px 0; }
.row + .row { border-top: 1px solid rgba(15,23,42,0.04); }
.row__label { width: 56px; flex-shrink: 0; color: var(--lmg-text-muted); font-size: 12px; padding-top: 2px; }
.row__value { flex: 1; display: flex; flex-direction: column; gap: 2px; font-size: 13px; color: var(--lmg-text-primary); }
.row__icon { display: inline-flex; width: 16px; height: 16px; vertical-align: middle; margin-right: 4px; align-items: center; justify-content: center; }

.loc { font-family: var(--font-mono, monospace); font-size: 12px; color: var(--lmg-text-primary); }
.copy { cursor: pointer; }

.status-badge {
  display: inline-block;
  padding: 2px 10px;
  border-radius: 12px;
  font-size: 12px;
  color: #fff;
  background: var(--lmg-status-online);
  align-self: flex-start;
}
.status-badge.is-alarm { background: var(--lmg-status-alarm); }
.status-badge.is-offline { background: var(--lmg-status-offline); }
.muted { color: var(--lmg-text-muted); font-size: 11px; }

.bar {
  width: 100%;
  height: 6px;
  background: rgba(15,23,42,0.06);
  border-radius: 3px;
  overflow: hidden;
}
.bar__fill {
  height: 100%;
  background: var(--lmg-status-online);
  transition: width 0.2s;
}
.bar__fill.is-warning { background: var(--lmg-status-warning); }
.bar__fill.is-danger { background: var(--lmg-status-alarm); }
.bar__fill.is-info { background: var(--lmg-accent); }

/* C3: 详细字段折叠 */
.drawer__more {
  margin-top: 10px;
}
.drawer__more summary {
  cursor: pointer;
  padding: 6px 0;
  color: var(--lmg-text-secondary);
  font-size: 12px;
  user-select: none;
}
.drawer__more summary:hover { color: var(--lmg-text-primary); }
.drawer__more-body {
  padding-top: 4px;
}

/* 次要操作 */
.drawer__sub-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  padding: 14px 0 4px;
  margin-top: 10px;
  border-top: 1px solid rgba(15,23,42,0.06);
}

.action-btn {
  padding: 8px 12px;
  border: 1px solid rgba(15,23,42,0.08);
  background: rgba(255,255,255,0.9);
  border-radius: 6px;
  cursor: pointer;
  font-size: 12px;
  color: var(--lmg-text-primary);
  transition: background 0.12s, color 0.12s, border-color 0.12s;
}
.action-btn--primary {
  background: var(--lmg-accent);
  color: var(--lmg-text-on-accent);
  border-color: var(--lmg-accent);
}
.action-btn--primary:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}
.action-btn--ghost {
  background: transparent;
  color: var(--lmg-text-secondary);
}
.action-btn--ghost:hover { background: var(--lmg-hover-bg); color: var(--lmg-text-primary); }
.action-btn:hover:not(:disabled) { filter: brightness(0.97); }

.drawer__empty {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--lmg-text-muted);
  font-size: 12px;
}

/* Transition */
.drawer-slide-enter-active, .drawer-slide-leave-active {
  transition: transform 0.2s, opacity 0.2s;
}
.drawer-slide-enter-from, .drawer-slide-leave-to {
  transform: translateX(20px);
  opacity: 0;
}
</style>

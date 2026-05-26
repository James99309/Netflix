<!--
  DeviceDetailDrawer.vue — 右侧详情抽屉.
  spec §3.5: 360px 抽屉, 字段列表, 多目标 tabs, 5 个快捷按钮.

  Props:
    open: boolean
    devices: Array<DeviceWithPosition>     — 当前选中跟踪目标 (≤5), 抽屉 tabs 切换
    activeId: number | null                — 当前 tab 高亮 (primary)
    mode: 'outdoor' | 'indoor'

  Emits:
    update:open (bool)
    update:activeId (id)
    switch-primary (id)
    track (id)                              — 开始跟踪 (若未在 tracking)
    untrack (id)
    jump-history (id)                       — 跳历史轨迹
    jump-floor (id)                         — outdoor 选中室内设备时 [跳到该楼层]
    open-device (id)                        — [设备详情]: 跳设备中心抽屉
-->
<template>
  <transition name="drawer-slide">
    <aside v-if="open" class="device-detail-drawer">
      <div class="drawer__head">
        <div class="drawer__tabs">
          <button
            v-for="d in devices"
            :key="d.device_id"
            class="drawer__tab"
            :class="{ active: d.device_id === activeId }"
            @click="$emit('update:activeId', d.device_id)"
          >
            <span :class="['drawer__tab-dot', `is-${d._status}`]"></span>
            <span class="drawer__tab-name">{{ d.name }}</span>
          </button>
        </div>
        <button class="drawer__close" @click="$emit('update:open', false)">×</button>
      </div>

      <div v-if="activeDevice" class="drawer__body">
        <!-- 设备名 + ID -->
        <div class="row">
          <div class="row__label">设备</div>
          <div class="row__value">
            <strong>{{ activeDevice.name }}</strong>
            <small class="copy" @click="copy(activeDevice.device_code)">{{ activeDevice.device_code }} ⎘</small>
          </div>
        </div>

        <!-- 类型 -->
        <div class="row">
          <div class="row__label">类型</div>
          <div class="row__value">
            <span class="row__icon" v-html="getIcon(activeDevice)"></span>
            {{ activeDevice.product_type_name || '-' }}
          </div>
        </div>

        <!-- 状态 -->
        <div class="row">
          <div class="row__label">状态</div>
          <div class="row__value">
            <span :class="['status-badge', `is-${activeDevice._status}`]">{{ statusLabel(activeDevice._status) }}</span>
            <small v-if="activeDevice.last_heartbeat_at" class="muted">最后心跳 {{ relativeTime(activeDevice.last_heartbeat_at) }}</small>
          </div>
        </div>

        <!-- 位置 -->
        <div class="row">
          <div class="row__label">位置</div>
          <div class="row__value">
            <template v-if="activeDevice._position?.mode === 'outdoor'">
              <code>{{ fmtLngLat(activeDevice._position.outdoor) }}</code>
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

        <!-- 信号 -->
        <div v-if="activeDevice.signal_strength != null" class="row">
          <div class="row__label">信号</div>
          <div class="row__value">
            <div class="bar">
              <div class="bar__fill is-info" :style="{ width: (activeDevice.signal_strength * 100) + '%' }"></div>
            </div>
            <small>{{ Math.round(activeDevice.signal_strength * 100) }}</small>
          </div>
        </div>

        <!-- 所属系统 / 网关 -->
        <div class="row">
          <div class="row__label">所属</div>
          <div class="row__value">
            <small class="muted">{{ activeDevice.system_name || '-' }} / 网关 {{ activeDevice.gateway_id || '-' }}</small>
          </div>
        </div>

        <!-- 操作区 -->
        <div class="drawer__actions">
          <button v-if="!isTracked" class="action-btn primary" @click="$emit('track', activeDevice.device_id)">开始跟踪</button>
          <button v-else class="action-btn" @click="$emit('untrack', activeDevice.device_id)">停止跟踪</button>

          <button class="action-btn" @click="$emit('jump-history', activeDevice.device_id)">查看历史轨迹</button>

          <button
            v-if="mode === 'outdoor' && activeDevice._position?.mode === 'indoor'"
            class="action-btn"
            @click="$emit('jump-floor', activeDevice.device_id)"
          >跳到该楼层</button>

          <button class="action-btn ghost" @click="$emit('open-device', activeDevice.device_id)">设备详情</button>
        </div>
      </div>
    </aside>
  </transition>
</template>

<script setup>
import { computed } from 'vue'
import { useTrackingStore } from '../../../stores/tracking'

const props = defineProps({
  open: { type: Boolean, default: false },
  devices: { type: Array, default: () => [] },
  activeId: { type: Number, default: null },
  mode: { type: String, default: 'outdoor' },
})

defineEmits(['update:open', 'update:activeId', 'track', 'untrack', 'jump-history', 'jump-floor', 'open-device', 'switch-primary'])

const tracking = useTrackingStore()
const STATUS_LABEL = { online: '在线', alarm: '告警', offline: '离线' }

const activeDevice = computed(() => props.devices.find(d => d.device_id === props.activeId))
const isTracked = computed(() => activeDevice.value && tracking.isTracked(activeDevice.value.device_id))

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
  position: absolute;
  top: 0;
  right: 0;
  bottom: 0;
  width: 360px;
  background: #fff;
  border-left: 1px solid #e5e7eb;
  box-shadow: -4px 0 12px rgba(0,0,0,0.06);
  display: flex;
  flex-direction: column;
  z-index: 50;
}

.drawer__head {
  display: flex;
  align-items: center;
  border-bottom: 1px solid #e5e7eb;
  padding: 8px;
  gap: 4px;
}
.drawer__tabs {
  flex: 1;
  display: flex;
  gap: 4px;
  overflow-x: auto;
}
.drawer__tab {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  border: 1px solid #e5e7eb;
  background: #f9fafb;
  border-radius: 4px;
  font-size: 12px;
  cursor: pointer;
  white-space: nowrap;
}
.drawer__tab.active { background: #2563eb; color: #fff; border-color: #2563eb; }
.drawer__tab-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
}
.drawer__tab-dot.is-online { background: #10b981; }
.drawer__tab-dot.is-alarm { background: #ef4444; }
.drawer__tab-dot.is-offline { background: #9ca3af; }
.drawer__close {
  width: 28px;
  height: 28px;
  border: 0;
  background: transparent;
  font-size: 20px;
  cursor: pointer;
  color: #9ca3af;
}

.drawer__body {
  flex: 1;
  overflow-y: auto;
  padding: 12px 16px;
}
.row { display: flex; padding: 8px 0; border-bottom: 1px solid #f3f4f6; }
.row__label { width: 64px; flex-shrink: 0; color: #6b7280; font-size: 12px; padding-top: 2px; }
.row__value { flex: 1; display: flex; flex-direction: column; gap: 2px; font-size: 13px; }
.row__icon { display: inline-flex; width: 16px; height: 16px; vertical-align: middle; margin-right: 4px; align-items: center; justify-content: center; }

.copy { color: #9ca3af; cursor: pointer; font-size: 11px; }
.copy:hover { color: #2563eb; }

.status-badge {
  display: inline-block;
  padding: 2px 10px;
  border-radius: 12px;
  font-size: 12px;
  color: #fff;
  background: #10b981;
  align-self: flex-start;
}
.status-badge.is-alarm { background: #ef4444; }
.status-badge.is-offline { background: #9ca3af; }
.muted { color: #9ca3af; font-size: 11px; }

.bar {
  width: 100%;
  height: 6px;
  background: #f3f4f6;
  border-radius: 3px;
  overflow: hidden;
}
.bar__fill {
  height: 100%;
  background: #10b981;
  transition: width 0.2s;
}
.bar__fill.is-warning { background: #f59e0b; }
.bar__fill.is-danger { background: #ef4444; }
.bar__fill.is-info { background: #3b82f6; }

.drawer__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding: 16px 0 8px;
  border-top: 1px solid #f3f4f6;
  margin-top: 8px;
}
.action-btn {
  flex: 1;
  min-width: 110px;
  padding: 8px 12px;
  border: 1px solid #d1d5db;
  background: #fff;
  border-radius: 6px;
  cursor: pointer;
  font-size: 12px;
}
.action-btn.primary { background: #2563eb; color: #fff; border-color: #2563eb; }
.action-btn.ghost { background: transparent; color: #6b7280; }
.action-btn:hover { filter: brightness(0.95); }

.drawer-slide-enter-active, .drawer-slide-leave-active {
  transition: transform 0.2s, opacity 0.2s;
}
.drawer-slide-enter-from, .drawer-slide-leave-to {
  transform: translateX(20px);
  opacity: 0;
}
</style>

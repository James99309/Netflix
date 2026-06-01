<!--
  DeviceMarkerTooltip.vue — hover marker 富 tooltip (Spec §12)
  Sprint 3.3 (2026-05-28): 升级 — 钉位 marker 上方, 富信息 (类型/位置/楼层/电量/信号)

  Props:
    device: Object | null    (含 _position / _status / battery_percent / signal_strength / product_type_name)
    pinPosition: { x:number, y:number } | null
       — marker 在 viewport 的屏幕坐标 (取代旧 mouse-follow position)
    status: 'online' | 'alarm' | 'offline'
    isPrimary: boolean
-->
<template>
  <transition name="tooltip-fade">
    <div
      v-if="device"
      class="marker-tooltip lmg-panel lmg-z-tooltip"
      :style="style"
    >
      <div v-if="boundPersonnel" class="mt-person-section">
        <div class="mt-person-avatar">
          <img v-if="boundPersonnel.avatar" :src="boundPersonnel.avatar" @error="$event.target.style.display='none'" />
          <div v-else class="mt-person-initials">{{ (boundPersonnel.name || '?')[0] }}</div>
        </div>
        <div class="mt-person-body">
          <div class="mt-person-name">{{ boundPersonnel.name }}</div>
          <div class="mt-person-meta">{{ boundPersonnel.department_name || '' }}{{ boundPersonnel.title ? ' · ' + boundPersonnel.title : '' }}</div>
        </div>
      </div>
      <div class="mt-head">
        <span class="mt-name">{{ device.name }}</span>
        <span v-if="isPrimary" class="mt-badge mt-badge--primary">◎ 聚焦中</span>
      </div>
      <div class="mt-row">
        <span class="mt-key">类型</span>
        <span class="mt-val">{{ device.product_type_name || '-' }}</span>
      </div>
      <div class="mt-row">
        <span class="mt-key">状态</span>
        <span :class="`mt-val mt-status mt-status--${effectiveStatus}`">{{ effectiveStatusLabel }}</span>
      </div>
      <div class="mt-row" v-if="device._position">
        <span class="mt-key">位置</span>
        <span class="mt-val mt-pos">{{ posText }}</span>
      </div>
      <div class="mt-row mt-bars" v-if="device.battery_percent != null || device.signal_strength != null">
        <div class="mt-bar" v-if="device.battery_percent != null">
          <span class="mt-bar-lbl">电量 {{ device.battery_percent }}%</span>
          <div class="mt-bar-track"><div class="mt-bar-fill" :style="{ width: device.battery_percent + '%' }"></div></div>
        </div>
        <div class="mt-bar" v-if="device.signal_strength != null">
          <span class="mt-bar-lbl">信号</span>
          <div class="mt-bar-track"><div class="mt-bar-fill mt-bar-fill--info" :style="{ width: (device.signal_strength * 100) + '%' }"></div></div>
        </div>
      </div>
    </div>
  </transition>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  device: { type: Object, default: null },
  pinPosition: { type: Object, default: null },
  status: { type: String, default: 'online' },
  isPrimary: { type: Boolean, default: false },
  // S2 T10: 反查 device 绑定的人员 (一人多绑时取第一个), 用于 tooltip 顶部显示
  boundPersonnel: { type: Object, default: null },
  // T9: 当 true 时将 alarm 状态视为 online, 隐藏告警高亮样式 (RealtimePositioning 用)
  hideAlarm: { type: Boolean, default: false },
})

const STATUS_LABEL = { online: '在线', alarm: '告警', offline: '离线' }
// T9: hideAlarm 时将 alarm 降级为 online (视觉静默)
const effectiveStatus = computed(() => (props.hideAlarm && props.status === 'alarm') ? 'online' : props.status)
const effectiveStatusLabel = computed(() => STATUS_LABEL[effectiveStatus.value] || effectiveStatus.value)

const style = computed(() => {
  if (!props.pinPosition) return { display: 'none' }
  // 钉 marker 上方: marker 高度 ~36px (含 offset), tooltip 在 marker 上方 12px gap
  return {
    left: `${props.pinPosition.x}px`,
    top: `${props.pinPosition.y - 48}px`,
    transform: 'translate(-50%, -100%)',
  }
})

const posText = computed(() => {
  const p = props.device?._position
  if (!p) return '-'
  if (p.mode === 'outdoor' && p.outdoor) {
    return `${p.outdoor.lng.toFixed(5)}, ${p.outdoor.lat.toFixed(5)}`
  }
  if (p.mode === 'indoor' && p.indoor) {
    const xy = `(${p.indoor.x?.toFixed(1)}, ${p.indoor.y?.toFixed(1)})m`
    return `${p.indoor.area_name || ''} ${p.indoor.floor_label || ''} ${xy}`.trim()
  }
  return '-'
})
</script>

<style scoped>
.marker-tooltip {
  position: fixed;
  min-width: 220px;
  max-width: 280px;
  padding: 10px 12px;
  font-size: 12px;
  color: var(--lmg-text-primary);
  pointer-events: none;
  /* 2026-05-28 用户反馈: tooltip 透明度过高让地图文字穿透干扰阅读, 提高到 0.96 接近不透明
   * 仍保留 backdrop-blur 和细描边, 视觉上跟其他浮窗呼应但信息可读性优先 */
  background: rgba(255, 255, 255, 0.96) !important;
}

.mt-head {
  display: flex;
  align-items: center;
  gap: 6px;
  padding-bottom: 6px;
  border-bottom: 1px solid rgba(15,23,42,0.06);
  margin-bottom: 6px;
}
.mt-name { font-weight: 600; flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.mt-badge {
  font-size: 10px;
  padding: 1px 6px;
  border-radius: 8px;
}
.mt-badge--primary { background: var(--lmg-accent); color: var(--lmg-text-on-accent); }

.mt-row {
  display: flex;
  gap: 8px;
  padding: 2px 0;
  font-size: 11px;
}
.mt-key { width: 36px; color: var(--lmg-text-muted); flex-shrink: 0; }
.mt-val { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.mt-pos { font-family: var(--font-mono, monospace); font-size: 11px; }

.mt-status--online  { color: var(--lmg-status-online); }
.mt-status--alarm   { color: var(--lmg-status-alarm); font-weight: 600; }
.mt-status--offline { color: var(--lmg-status-offline); }

.mt-bars {
  flex-direction: column;
  gap: 4px;
  border-top: 1px solid rgba(15,23,42,0.06);
  margin-top: 4px;
  padding-top: 4px;
}
.mt-bar { display: flex; flex-direction: column; gap: 2px; }
.mt-bar-lbl { font-size: 10px; color: var(--lmg-text-muted); }
.mt-bar-track { height: 4px; background: rgba(15,23,42,0.06); border-radius: 2px; overflow: hidden; }
.mt-bar-fill { height: 100%; background: var(--lmg-status-online); transition: width 0.2s; }
.mt-bar-fill--info { background: var(--lmg-accent); }

.tooltip-fade-enter-active, .tooltip-fade-leave-active { transition: opacity 0.15s; }
.tooltip-fade-enter-from, .tooltip-fade-leave-to { opacity: 0; }

/* T10: 关联人员 (hover device 时显示其绑定的 person) */
.mt-person-section {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 10px;
  border-bottom: 1px solid rgba(15,23,42,0.06);
  background: rgba(6, 182, 212, 0.04);
  margin: -10px -12px 8px -12px;
}
.mt-person-avatar {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  overflow: hidden;
  background: #f1f5f9;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  border: 1px solid rgba(15,23,42,0.06);
}
.mt-person-avatar img { width: 100%; height: 100%; object-fit: cover; display: block; }
.mt-person-initials { font-size: 12px; font-weight: 700; color: #475569; }
.mt-person-body { flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 1px; }
.mt-person-name { font-size: 12px; font-weight: 600; color: var(--lmg-text-primary); }
.mt-person-meta {
  font-size: 10px;
  color: var(--lmg-text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
</style>

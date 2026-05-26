<!--
  DeviceMarkerTooltip.vue — hover marker 简略 tooltip.
  spec §3.5: 设备名 + 状态 两行, ~150ms 延迟.

  Props:
    device: Object | null    — null 时不显示
    position: {x:number, y:number}  — 屏幕像素 (相对 viewport), null 时跟随鼠标
-->
<template>
  <transition name="tooltip-fade">
    <div
      v-if="device"
      class="marker-tooltip"
      :style="style"
    >
      <div class="marker-tooltip__name">{{ device.name }}</div>
      <div class="marker-tooltip__status" :class="`is-${status}`">{{ statusLabel }}</div>
    </div>
  </transition>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  device: { type: Object, default: null },
  position: { type: Object, default: null },
  status: { type: String, default: 'online' },
})

const STATUS_LABEL = { online: '在线', alarm: '告警', offline: '离线' }
const statusLabel = computed(() => STATUS_LABEL[props.status] || props.status)

const style = computed(() => {
  if (!props.position) return {}
  return {
    left: `${props.position.x + 12}px`,
    top: `${props.position.y - 28}px`,
  }
})
</script>

<style scoped>
.marker-tooltip {
  position: fixed;
  z-index: 1100;
  background: rgba(17,24,39,0.92);
  color: #fff;
  padding: 6px 10px;
  border-radius: 6px;
  font-size: 12px;
  pointer-events: none;
  box-shadow: 0 4px 12px rgba(0,0,0,0.15);
  max-width: 200px;
}
.marker-tooltip__name { font-weight: 600; }
.marker-tooltip__status { margin-top: 2px; opacity: 0.85; }
.marker-tooltip__status.is-alarm { color: #fca5a5; }
.marker-tooltip__status.is-offline { color: #9ca3af; }

.tooltip-fade-enter-active, .tooltip-fade-leave-active {
  transition: opacity 0.12s;
}
.tooltip-fade-enter-from, .tooltip-fade-leave-to { opacity: 0; }
</style>

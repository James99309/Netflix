<!--
  TrackingChipBar.vue — 沉浸式左下跟踪芯片条 (Spec §9)
  Sprint 3 (2026-05-28)
  永久可见: 有跟踪显 chips, 无跟踪显 "未跟踪..." 提示

  Props:
    devices: Array<DeviceWithPosition>  — 来自父组件的 trackedDevices computed
    primaryId: number | null
  Emits:
    set-primary (id)
    untrack (id)
    open-list ()  — 打开左侧列表 (focus 搜索)
-->
<template>
  <div class="tracking-bar lmg-panel lmg-z-tracking">
    <span class="tb-counter">ⓘ 跟踪 {{ devices.length }}/5</span>
    <span class="tb-divider"></span>

    <template v-if="devices.length > 0">
      <button
        v-for="d in devices"
        :key="d.device_id"
        class="tb-chip"
        :class="[
          { 'is-primary': d.device_id === primaryId },
          `is-${d._status || 'online'}`,
        ]"
        :title="`单击设为主目标, Ctrl+单击取消跟踪`"
        @click.stop="onChipClick($event, d)"
        @contextmenu.prevent="onChipContext($event, d)"
      >
        <span class="tb-chip-dot" :class="`is-${d._status || 'online'}`"></span>
        <span class="tb-chip-name">{{ d.name }}</span>
        <span v-if="d.device_id === primaryId" class="tb-chip-star">★</span>
      </button>
    </template>
    <template v-else>
      <span class="tb-empty">未跟踪任何设备</span>
    </template>

    <button class="tb-add" @click="$emit('open-list')" title="打开设备列表">＋</button>
  </div>
</template>

<script setup>
defineProps({
  devices: { type: Array, default: () => [] },
  primaryId: { type: Number, default: null },
})

const emit = defineEmits(['set-primary', 'untrack', 'open-list'])

function onChipClick(ev, d) {
  if (ev.ctrlKey || ev.metaKey) {
    emit('untrack', d.device_id)
  } else {
    emit('set-primary', d.device_id)
  }
}
function onChipContext(_ev, d) {
  // 简化版: 直接 emit set-primary; 完整 mini menu 留待后续 polish
  emit('set-primary', d.device_id)
}
</script>

<style scoped>
.tracking-bar {
  position: absolute;
  left: 16px;
  bottom: 16px;
  height: 40px;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 0 14px;
  font-size: 12px;
  max-width: calc(100vw - 32px - 280px);  /* 避免跟右下工具栏重叠 */
  overflow-x: auto;
  white-space: nowrap;
}

.tb-counter { color: var(--lmg-text-secondary); flex-shrink: 0; }
.tb-divider {
  width: 1px;
  height: 16px;
  background: rgba(15,23,42,0.08);
  flex-shrink: 0;
}

.tb-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border: 1px solid rgba(15,23,42,0.08);
  background: rgba(255,255,255,0.6);
  border-radius: 14px;
  font-size: 12px;
  cursor: pointer;
  color: var(--lmg-text-primary);
  flex-shrink: 0;
  transition: background 0.12s, color 0.12s, border-color 0.12s;
}
.tb-chip:hover { background: var(--lmg-hover-bg); }
.tb-chip.is-primary {
  background: var(--lmg-accent);
  color: var(--lmg-text-on-accent);
  border-color: var(--lmg-accent);
}
.tb-chip.is-alarm {
  background: var(--lmg-status-alarm);
  color: var(--lmg-text-on-accent);
  border-color: var(--lmg-status-alarm);
  animation: tb-pulse 1.2s infinite;
}
.tb-chip.is-offline { opacity: 0.5; }

.tb-chip-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
}
.tb-chip-dot.is-online  { background: var(--lmg-status-online); }
.tb-chip-dot.is-alarm   { background: var(--lmg-text-on-accent); }
.tb-chip-dot.is-offline { background: var(--lmg-status-offline); }
.tb-chip.is-primary .tb-chip-dot { background: var(--lmg-text-on-accent); }

.tb-chip-star { color: #facc15; font-size: 11px; }

.tb-empty { color: var(--lmg-text-muted); font-size: 12px; }

.tb-add {
  width: 28px;
  height: 28px;
  border: 0;
  background: var(--lmg-accent-soft);
  color: var(--lmg-accent-strong);
  border-radius: 50%;
  cursor: pointer;
  font-size: 16px;
  line-height: 1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.tb-add:hover { background: var(--lmg-active-bg); }

@keyframes tb-pulse {
  0%, 100% { box-shadow: 0 0 0 0 rgba(239,68,68,0.5); }
  50%      { box-shadow: 0 0 0 6px rgba(239,68,68,0); }
}
</style>

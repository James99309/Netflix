<!--
  TrackingChipBar.vue — RTP-PL S2 T9: 适配复合 key.
  Chip 展示用户跟踪的实体 (人/独立机), 不直接展示 device.
  数据由父组件派生 (chips), 这里只渲染.

  Props:
    chips: Array<{ key, kind, name, badge, isPrimary, status }>
      key: 复合 key 'person:N' / 'device:N'
      kind: 'person' | 'device'
      name: 显示名 (person.name / device.name)
      badge: 副标 (人员: '2 台' 或 '#talkie_id'; 独立机: '#talkie_id')
      isPrimary: boolean
      status: 'online' | 'offline' | 'alarm'

  Emits:
    set-primary (key)
    untrack (key)
-->
<template>
  <div class="tracking-bar lmg-panel lmg-z-tracking">
    <span class="tb-counter">ⓘ 跟踪 {{ chips.length }}/{{ MAX_TRACKED }}</span>
    <span class="tb-divider"></span>

    <template v-if="chips.length > 0">
      <button
        v-for="c in chips"
        :key="c.key"
        class="tb-chip"
        :class="[
          { 'is-primary': c.isPrimary },
          `is-${effectiveStatus(c)}`,
          `is-kind-${c.kind}`,
        ]"
        :title="`单击设为主目标, Ctrl+单击取消跟踪`"
        type="button"
        @click.stop="onChipClick($event, c)"
        @contextmenu.prevent="onChipContext($event, c)"
      >
        <span class="tb-chip-dot" :class="`is-${effectiveStatus(c)}`"></span>
        <span class="tb-chip-icon">{{ c.kind === 'person' ? '👤' : '📻' }}</span>
        <span class="tb-chip-name">{{ c.name }}</span>
        <span v-if="c.badge" class="tb-chip-badge">{{ c.badge }}</span>
        <span v-if="c.isPrimary" class="tb-chip-star">★</span>
      </button>
    </template>
    <template v-else>
      <span class="tb-empty">未跟踪任何目标</span>
    </template>
  </div>
</template>

<script setup>
const props = defineProps({
  chips: { type: Array, default: () => [] },
  // MAX_TRACKED 显示用 (跟 store 一致)
  MAX_TRACKED: { type: Number, default: 5 },
  // T9: 当 true 时将 alarm 状态视为 online, 隐藏告警样式 (RealtimePositioning 用)
  suppressAlarmStyle: { type: Boolean, default: false },
})

const emit = defineEmits(['set-primary', 'untrack'])

function effectiveStatus(c) {
  const s = c.status || 'online'
  if (props.suppressAlarmStyle && s === 'alarm') return 'online'
  return s
}

function onChipClick(ev, c) {
  if (ev.ctrlKey || ev.metaKey) {
    emit('untrack', c.key)
  } else {
    emit('set-primary', c.key)
  }
}
function onChipContext(_ev, c) {
  emit('set-primary', c.key)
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
  max-width: calc(100vw - 32px - 280px);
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
  gap: 5px;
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

.tb-chip-icon { font-size: 11px; line-height: 1; }

.tb-chip-name { font-size: 12px; }

.tb-chip-badge {
  font-size: 10px;
  color: var(--lmg-text-muted);
  padding: 1px 5px;
  background: rgba(15,23,42,0.06);
  border-radius: 8px;
}
.tb-chip.is-primary .tb-chip-badge {
  color: var(--lmg-text-on-accent);
  background: rgba(255,255,255,0.25);
}

.tb-chip-star { color: #facc15; font-size: 11px; }

.tb-empty { color: var(--lmg-text-muted); font-size: 12px; }

@keyframes tb-pulse {
  0%, 100% { box-shadow: 0 0 0 0 rgba(239,68,68,0.5); }
  50%      { box-shadow: 0 0 0 6px rgba(239,68,68,0); }
}
</style>

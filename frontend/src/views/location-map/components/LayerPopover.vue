<!--
  LayerPopover.vue — 沉浸式右下地图工具栏的"图层"切换 popover.
  S4.3 (2026-05-28).

  Props:
    modelValue: { device, cluster, trail, alarmPulse }  各图层 boolean (受控)
  Emits:
    update:modelValue (next)
    close ()
-->
<template>
  <div class="layer-popover lmg-panel lmg-z-popover" @click.stop>
    <div class="lp-head">
      <span class="lp-title">图层</span>
      <button class="lp-close" @click="$emit('close')" title="关闭" type="button">×</button>
    </div>
    <ul class="lp-list">
      <li v-for="item in LAYERS" :key="item.key" class="lp-row">
        <label class="lp-label">
          <input
            type="checkbox"
            :checked="modelValue[item.key]"
            @change="onToggle(item.key, $event.target.checked)"
          />
          <span class="lp-name">{{ item.label }}</span>
          <span class="lp-hint">{{ item.hint }}</span>
        </label>
      </li>
    </ul>
  </div>
</template>

<script setup>
const LAYERS = [
  { key: 'device', label: '设备 marker', hint: '关闭后地图无设备点' },
  { key: 'cluster', label: '聚合 cluster', hint: '低 zoom 自动聚合' },
  { key: 'trail', label: '跟踪拖尾', hint: '幽灵渐变线' },
  { key: 'alarmPulse', label: '告警脉冲动画', hint: '减少视觉抢戏' },
]

const props = defineProps({
  modelValue: { type: Object, required: true },
})
const emit = defineEmits(['update:modelValue', 'close'])

function onToggle(key, checked) {
  emit('update:modelValue', { ...props.modelValue, [key]: checked })
}
</script>

<style scoped>
.layer-popover {
  position: absolute;
  /* 2026-05-29: MapToolbar 从右下移到顶部水平带, popover 改为顶栏下方弹出 (16 + 40 + 16 = 72) */
  top: 72px;
  right: 16px;
  width: 220px;
  font-size: 12px;
  color: var(--lmg-text-primary);
  overflow: hidden;
}

.lp-head {
  display: flex;
  align-items: center;
  padding: 10px 14px;
  border-bottom: 1px solid rgba(15,23,42,0.06);
}
.lp-title { flex: 1; font-weight: 600; }
.lp-close {
  width: 24px; height: 24px; border: 0;
  background: transparent; font-size: 18px; cursor: pointer;
  color: var(--lmg-text-muted); line-height: 1; border-radius: 4px;
}
.lp-close:hover { background: var(--lmg-hover-bg); color: var(--lmg-text-primary); }

.lp-list { list-style: none; margin: 0; padding: 8px; display: flex; flex-direction: column; gap: 4px; }
.lp-row { padding: 0; }
.lp-label {
  display: flex; align-items: center; gap: 8px;
  padding: 6px 8px; cursor: pointer; border-radius: 4px;
  transition: background 0.12s;
}
.lp-label:hover { background: var(--lmg-hover-bg); }
.lp-label input { cursor: pointer; margin: 0; }
.lp-name { color: var(--lmg-text-primary); font-size: 12px; flex: 1; }
.lp-hint { color: var(--lmg-text-muted); font-size: 10px; }
</style>

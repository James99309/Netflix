<!--
  LayerPopover.vue — 地图工具栏"图层"切换 popover.
  S4.3 (2026-05-28). 2026-06-01: 删"告警脉冲动画"项; 改为锚定到"图层"按钮正下方 (anchorRect, fixed 定位).

  Props:
    modelValue: { device, cluster, trail }  各图层 boolean (受控)
    anchorRect: DOMRect | null — "图层"按钮的视口矩形; 提供时 popover fixed 定位到按钮正下方 (右对齐)
  Emits:
    update:modelValue (next)
    close ()
-->
<template>
  <div class="layer-popover lmg-panel lmg-z-popover" :style="anchorStyle" @click.stop>
    <div class="lp-head">
      <span class="lp-title">图层</span>
      <button class="lp-close" @click="$emit('close')" title="关闭" type="button">×</button>
    </div>
    <ul class="lp-list">
      <li v-for="item in effectiveLayers" :key="item.key" class="lp-row">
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
import { computed } from 'vue'

const LAYERS = [
  { key: 'device', label: '设备 marker', hint: '关闭后地图无设备点' },
  { key: 'cluster', label: '聚合 cluster', hint: '低 zoom 自动聚合' },
  { key: 'landmark', label: '标识物', hint: '设备地图定义的建筑标识' },
  { key: 'sysDevice', label: '系统设备', hint: '固定落图设备位置' },
]

const props = defineProps({
  modelValue: { type: Object, required: true },
  anchorRect: { type: Object, default: null },
  // 2026-06-01: 允许调用方自定义图层项 (室内地图传 设备/人员/聚合); 不传时用户外默认集
  layers: { type: Array, default: null },
})
const emit = defineEmits(['update:modelValue', 'close'])

const effectiveLayers = computed(() => props.layers && props.layers.length ? props.layers : LAYERS)

// 提供 anchorRect 时改用 fixed, 右对齐到"图层"按钮右边缘.
// 按钮在视口下半 (右下角竖排工具栏) → 面板向上弹, 避免下方溢出; 否则向下弹.
const anchorStyle = computed(() => {
  const r = props.anchorRect
  if (!r) return {}
  const right = `${Math.round(window.innerWidth - r.right)}px`
  if (r.bottom > window.innerHeight * 0.6) {
    return { position: 'fixed', top: 'auto', bottom: `${Math.round(window.innerHeight - r.top + 6)}px`, right }
  }
  return { position: 'fixed', bottom: 'auto', top: `${Math.round(r.bottom + 6)}px`, right }
})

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
  /* 2026-06-01: 透明度跟卡片一致, 避免地图信息透出干扰 */
  background: rgba(255, 255, 255, 0.96);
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

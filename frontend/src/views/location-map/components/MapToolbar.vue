<!--
  MapToolbar.vue — 沉浸式右下地图工具栏 (Spec §10)
  Sprint 3 (2026-05-28)
  v1: 复位/跟随/图层 placeholder/测距 placeholder/全屏 + zoom 数值
  v2 (S4 polish): 图层 popover + 测距 AMap.MouseTool 接入

  Props:
    mode: 'outdoor' | 'indoor'
    zoomLevel: number | null
    canFollow: boolean   — 是否有主目标 (= tracking.tracked.length > 0)
  Emits:
    reset-view ()
    follow-primary ()   — 用户主动飞到主目标 (跟取消 auto-pan 后的需求互补)
    toggle-fullscreen ()
    open-layers ()      — S4 placeholder
    open-ruler ()       — S4 placeholder
-->
<template>
  <div class="map-toolbar lmg-panel lmg-z-toolbar">
    <button class="mt-btn" @click="$emit('reset-view')" title="复位视图 (全部区域)">
      <span class="mt-icon">⟲</span><span class="mt-lbl">复位</span>
    </button>
    <button
      class="mt-btn"
      :disabled="!canFollow"
      :title="canFollow ? '跟随主目标 (飞至当前位置)' : '需先勾选跟踪目标'"
      @click="$emit('follow-primary')"
    >
      <span class="mt-icon">⌖</span><span class="mt-lbl">跟随</span>
    </button>
    <button class="mt-btn" @click="$emit('open-layers')" title="图层 (S4 接入)">
      <span class="mt-icon">┃</span><span class="mt-lbl">图层</span>
    </button>
    <button class="mt-btn" @click="$emit('open-ruler')" title="测距 (S4 接入)">
      <span class="mt-icon">📏</span><span class="mt-lbl">测距</span>
    </button>
    <button class="mt-btn" @click="$emit('toggle-fullscreen')" title="全屏">
      <span class="mt-icon">⛶</span>
    </button>
    <div class="mt-meta" v-if="zoomLevel != null">{{ Math.round(zoomLevel) }}x</div>
  </div>
</template>

<script setup>
defineProps({
  mode: { type: String, default: 'outdoor' },
  zoomLevel: { type: Number, default: null },
  canFollow: { type: Boolean, default: false },
})
defineEmits(['reset-view', 'follow-primary', 'toggle-fullscreen', 'open-layers', 'open-ruler'])
</script>

<style scoped>
.map-toolbar {
  position: absolute;
  right: 16px;
  bottom: 16px;
  height: 40px;
  display: inline-flex;
  align-items: center;
  gap: 2px;
  padding: 0 8px;
  font-size: 12px;
  color: var(--lmg-text-primary);
}

.mt-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 6px 10px;
  border: 0;
  background: transparent;
  border-radius: 6px;
  cursor: pointer;
  color: var(--lmg-text-secondary);
  font-size: 12px;
  transition: background 0.12s, color 0.12s;
}
.mt-btn:hover:not(:disabled) {
  background: var(--lmg-hover-bg);
  color: var(--lmg-text-primary);
}
.mt-btn:disabled { opacity: 0.4; cursor: not-allowed; }

.mt-icon { font-size: 14px; line-height: 1; }
.mt-lbl  { font-size: 11px; }

.mt-meta {
  padding: 0 10px;
  border-left: 1px solid rgba(15,23,42,0.08);
  margin-left: 4px;
  color: var(--lmg-text-muted);
  font-variant-numeric: tabular-nums;
  font-size: 11px;
}
</style>

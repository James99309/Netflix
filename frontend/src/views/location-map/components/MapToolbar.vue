<!--
  MapToolbar.vue — 沉浸式右下地图工具栏 (Spec §10)
  Sprint 3 (2026-05-28) v1: 复位/跟随/图层 placeholder/测距 placeholder/全屏 + zoom 数值
  2026-05-28 v3 (用户反馈): **彻底删除测距** (AMap MouseTool/RangingTool 在浅色 3D 底图下卡顿严重),
    内容重排为紧凑 icon+文字 + 分组 divider, 保留功能文字标识.

  Props:
    mode: 'outdoor' | 'indoor'
    zoomLevel: number | null
    canFollow: boolean   — 是否有主目标
    showLayers: boolean default true  — 历史轨迹传 false 隐藏图层
    followLabel: string default '跟随' — 历史轨迹传 '回到当前播放点'
  Emits:
    reset-view ()
    follow-primary ()
    toggle-fullscreen ()
    open-layers ()
-->
<template>
  <div class="map-toolbar lmg-panel lmg-z-toolbar" :class="{ 'map-toolbar--vertical': vertical }">
    <!-- 视图操作组: 复位 / 跟随 / 图层 -->
    <button class="mt-btn" @click="$emit('reset-view')" title="复位视图 (全部区域)">
      <span class="mt-icon">⟲</span><span class="mt-lbl">复位</span>
    </button>
    <button
      v-if="showFollow"
      class="mt-btn"
      :disabled="!canFollow"
      :title="canFollow ? `${followLabel} (飞至当前位置)` : '需先勾选/查询目标'"
      @click="$emit('follow-primary')"
    >
      <span class="mt-icon">⌖</span><span class="mt-lbl">{{ followLabel }}</span>
    </button>
    <button
      v-if="showLayers"
      class="mt-btn"
      @click="$emit('open-layers', $event.currentTarget.getBoundingClientRect())"
      title="图层切换 (设备 marker / 聚合 / 拖尾)"
    >
      <span class="mt-icon">┃</span><span class="mt-lbl">图层</span>
    </button>

    <!-- divider + 系统组: 全屏 (室内传 showFullscreen=false 隐藏) -->
    <template v-if="showFullscreen">
      <div class="mt-divider"></div>
      <button class="mt-btn" @click="$emit('toggle-fullscreen')" title="全屏">
        <span class="mt-icon">⛶</span><span class="mt-lbl">全屏</span>
      </button>
    </template>

    <!-- zoom 数值 (最右) -->
    <div class="mt-meta" v-if="zoomLevel != null" title="当前缩放级别">{{ Math.round(zoomLevel) }}x</div>
  </div>
</template>

<script setup>
defineProps({
  mode: { type: String, default: 'outdoor' },
  zoomLevel: { type: Number, default: null },
  canFollow: { type: Boolean, default: false },
  // HT-S1.2: 跨页面复用 — 历史轨迹传 false 隐藏图层
  showLayers: { type: Boolean, default: true },
  // 2026-06-01: 实时定位取消"跟随"按钮 (传 false); 历史轨迹保留"回到当前播放点"
  showFollow: { type: Boolean, default: true },
  // 2026-06-01: 竖排 (实时定位移到右下角竖向显示, 让出顶部给跟踪卡片)
  vertical: { type: Boolean, default: false },
  // 2026-06-01: 室内地图复用工具栏时隐藏"全屏" (室内无独立全屏概念)
  showFullscreen: { type: Boolean, default: true },
  // 历史轨迹用 "回到当前播放点", 实时定位用 "跟随主目标"
  followLabel: { type: String, default: '跟随' },
})

// 2026-05-28 v3: 删除 open-ruler emit
defineEmits(['reset-view', 'follow-primary', 'toggle-fullscreen', 'open-layers'])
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
  padding: 0 6px;
  font-size: 12px;
  color: var(--lmg-text-primary);
}

.mt-btn {
  display: inline-flex;
  align-items: center;
  gap: 3px;             /* 紧凑: icon 跟 label 贴近 */
  padding: 4px 8px;     /* 紧凑: 12px → 8px 横边距 */
  border: 0;
  background: transparent;
  border-radius: 6px;
  cursor: pointer;
  color: var(--lmg-text-secondary);
  font-size: 11px;
  transition: background 0.12s, color 0.12s;
  white-space: nowrap;
}
.mt-btn:hover:not(:disabled) {
  background: var(--lmg-hover-bg);
  color: var(--lmg-text-primary);
}
.mt-btn:disabled { opacity: 0.4; cursor: not-allowed; }

.mt-icon { font-size: 13px; line-height: 1; }
.mt-lbl  { font-size: 11px; }

.mt-divider {
  width: 1px;
  height: 18px;
  background: rgba(15,23,42,0.08);
  margin: 0 4px;
}

.mt-meta {
  padding: 0 8px;
  margin-left: 4px;
  color: var(--lmg-text-muted);
  font-variant-numeric: tabular-nums;
  font-size: 11px;
  border-left: 1px solid rgba(15,23,42,0.08);
}

/* 2026-06-01: 竖排变体 (实时定位右下角) */
.map-toolbar--vertical {
  flex-direction: column;
  align-items: stretch;
  height: auto;
  gap: 4px;
  padding: 6px;
}
.map-toolbar--vertical .mt-btn {
  justify-content: flex-start;
  padding: 6px 10px;
}
.map-toolbar--vertical .mt-divider {
  width: 100%;
  height: 1px;
  margin: 4px 0;
}
.map-toolbar--vertical .mt-meta {
  margin-left: 0;
  padding: 4px 10px 0;
  border-left: 0;
  border-top: 1px solid rgba(15,23,42,0.08);
  text-align: left;
}
</style>

<!--
  TitleCapsule.vue — 沉浸式左上标题胶囊 (历史轨迹专用).
  历史轨迹 mode 由播放进度自动 flip; 室内外切换靠拖动进度条 (2026-06-02 移除强制室外按钮).

  Props:
    mode: 'outdoor' | 'indoor'   只读, 显示当前 mode (醒目状态徽章)
    pageTitle: string            默认 "历史轨迹"
-->
<template>
  <div class="title-capsule lmg-panel lmg-z-capsule">
    <span class="tc-title">{{ pageTitle }}</span>

    <div
      class="tc-mode"
      :class="`is-${mode}`"
      :title="`当前: ${mode === 'outdoor' ? '室外' : '室内'} (随播放进度自动切换, 拖动进度条可切换室内外)`"
    >
      <span class="tc-mode-dot"></span>
      <span class="tc-mode-label">{{ mode === 'outdoor' ? '室外' : '室内' }}</span>
    </div>
  </div>
</template>

<script setup>
// 2026-06-02: 移除区域下拉 + 强制室外按钮 (室内外切换改由拖进度条); 宽度对齐查询面板 360px; 状态提示更醒目.
defineProps({
  mode: { type: String, default: 'outdoor' },
  pageTitle: { type: String, default: '历史轨迹' },
})
</script>

<style scoped>
.title-capsule {
  position: absolute;
  top: 16px;
  left: 16px;
  width: 360px;
  box-sizing: border-box;
  height: 40px;
  display: inline-flex;
  align-items: center;
  gap: 12px;
  padding: 0 14px;
  font-size: 13px;
  color: var(--lmg-text-primary);
  user-select: none;
  /* 2026-06-02: 透明度对齐其它卡片 (0.96) */
  background: rgba(255, 255, 255, 0.96);
}

.tc-title {
  font-weight: 600;
  color: var(--lmg-text-primary);
  white-space: nowrap;
}

/* 室内外状态徽章 — 右对齐 + 语义色填充, 醒目 */
.tc-mode {
  margin-left: auto;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 12px;
  border-radius: 14px;
  font-size: 13px;
  font-weight: 600;
  border: 1px solid transparent;
  transition: background 0.3s, color 0.3s, border-color 0.3s;
}
.tc-mode-dot {
  width: 9px;
  height: 9px;
  border-radius: 50%;
  flex-shrink: 0;
  animation: tc-mode-pulse 1.6s ease-in-out infinite;
}
.tc-mode-label { line-height: 1; }

/* 室外: 绿 */
.tc-mode.is-outdoor {
  background: rgba(16, 185, 129, 0.14);
  color: #047857;
  border-color: rgba(16, 185, 129, 0.35);
}
.tc-mode.is-outdoor .tc-mode-dot {
  background: #10b981;
  box-shadow: 0 0 8px rgba(16, 185, 129, 0.6);
}
/* 室内: 琥珀 */
.tc-mode.is-indoor {
  background: rgba(245, 158, 11, 0.16);
  color: #b45309;
  border-color: rgba(245, 158, 11, 0.4);
}
.tc-mode.is-indoor .tc-mode-dot {
  background: #f59e0b;
  box-shadow: 0 0 8px rgba(245, 158, 11, 0.65);
}

@keyframes tc-mode-pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.45; }
}
</style>

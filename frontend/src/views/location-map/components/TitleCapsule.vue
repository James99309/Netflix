<!--
  TitleCapsule.vue — 沉浸式左上标题胶囊 (历史轨迹专用, Spec §3)
  HT-S1 (2026-05-28): 跟 ModeCapsule 区别在不允许手动切 mode (历史轨迹 mode 由播放进度自动 flip).
  2026-05-28 修: indoor 时加 "强制室外" 按钮 (用户应急退回看全貌, 暂停播放 + 防 auto-flip 立刻 revert).

  Props:
    mode: 'outdoor' | 'indoor'   只读, 显示当前 mode (●●指示器)
    selectedAreaId: number | null
    areas: Array<{id, name}>
    pageTitle: string            默认 "历史轨迹"

  Emits:
    update:selectedAreaId (id)
    force-outdoor ()             用户在 indoor 模式点 "强制室外" 按钮 (父组件接管: 暂停播放 + currentMode='outdoor' + 防 auto-flip 立刻 revert)
-->
<template>
  <div class="title-capsule lmg-panel lmg-z-capsule">
    <span class="tc-title">{{ pageTitle }}</span>

    <div class="tc-mode" :class="`is-${mode}`" :title="`当前模式: ${mode === 'outdoor' ? '室外' : '室内'} (跟随播放进度自动切换)`">
      <span class="tc-mode-dot tc-mode-dot--l"></span>
      <span class="tc-mode-dot tc-mode-dot--r"></span>
      <span class="tc-mode-label">{{ mode === 'outdoor' ? '室外' : '室内' }}</span>
    </div>

    <button
      v-if="mode === 'indoor'"
      class="tc-force-outdoor"
      title="退出室内看全貌 (会暂停播放, 点播放或拖时间轴恢复自动 flip)"
      @click="$emit('force-outdoor')"
    >⤴ 强制室外</button>
  </div>
</template>

<script setup>
// 2026-06-02: 移除区域下拉 (查询面板接管目标选择); 宽度对齐左侧查询面板 (360px).
defineProps({
  mode: { type: String, default: 'outdoor' },
  pageTitle: { type: String, default: '历史轨迹' },
})

defineEmits(['force-outdoor'])
</script>

<style scoped>
.title-capsule {
  position: absolute;
  top: 16px;
  left: 16px;
  width: 360px;             /* 2026-06-02: 与左侧查询面板同宽 */
  box-sizing: border-box;
  height: 40px;
  display: inline-flex;
  align-items: center;
  gap: 12px;
  padding: 0 14px;
  font-size: 13px;
  color: var(--lmg-text-primary);
  user-select: none;
}

.tc-title {
  font-weight: 600;
  color: var(--lmg-text-primary);
  white-space: nowrap;
}

/* 模式指示器: ●● 双圆点 + 文字 */
.tc-mode {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 8px;
  background: var(--lmg-hover-bg);
  border-radius: 12px;
  color: var(--lmg-text-secondary);
  font-size: 11px;
  transition: color 0.4s;
}
.tc-mode-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--lmg-text-muted);
  transition: background 0.4s, box-shadow 0.4s;
}
.tc-mode.is-outdoor .tc-mode-dot--l {
  background: var(--lmg-accent);
  box-shadow: 0 0 6px rgba(6,182,212,0.5);
}
.tc-mode.is-indoor .tc-mode-dot--r {
  background: var(--lmg-status-warning);
  box-shadow: 0 0 6px rgba(245,158,11,0.5);
}
.tc-mode-label {
  margin-left: 2px;
  font-variant-numeric: tabular-nums;
}

.tc-force-outdoor {
  padding: 4px 10px;
  border: 1px solid var(--lmg-accent);
  background: var(--lmg-accent-soft);
  color: var(--lmg-accent-strong);
  font-size: 11px;
  border-radius: 6px;
  cursor: pointer;
  font-weight: 600;
  white-space: nowrap;
  transition: background 0.15s;
}
.tc-force-outdoor:hover {
  background: var(--lmg-accent);
  color: var(--lmg-text-on-accent);
}
</style>

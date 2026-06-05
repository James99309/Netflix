<!--
  TrackingChipBar.vue — 顶部"跟踪悬浮卡片".
  2026-06-01 改版:
    - 取消"主目标"概念, 改为"激活聚焦" (isFocus): 点 chip 主体 → 父组件居中一次+幽灵拖尾+波形环; 同一时刻仅 1 个聚焦.
    - chip 原 ★(主目标) 改为"取消"按钮: 仅从卡片移除该 chip (不影响跟踪集合/人员列表跟踪 tab).
    - "跟踪 N/MAX" 计数器后加下拉: 列出跟踪集合全部对象, 勾选控制是否在卡片显示.
  2026-06-01 微调:
    - 下拉选项改为 Teleport 独立面板浮在卡片下方 (跟图层 popover 一致, 不再内嵌挤卡片).
    - chip 允许换行 (顶部空间不足时多行显示).

  数据由父组件派生:
    chips:    Array — 卡片当前显示的 chip (跟踪集合中未被隐藏的子集)
      { key, kind, name, badge, isFocus, status }
    allChips: Array — 跟踪集合全部对象 (下拉用)
      { key, kind, name }
    hiddenKeys: Set<string> — 被"取消"/下拉取消勾选而隐藏的 key

  Emits:
    chip-focus (key)         — 点 chip 主体: 激活聚焦 / 再点同一个取消聚焦 (父组件 toggle)
    card-remove (key)        — 点 chip "取消": 从卡片隐藏 (不取消跟踪)
    card-toggle (key)        — 下拉勾选: 切换卡片显示/隐藏
-->
<template>
  <div class="tracking-bar lmg-panel lmg-z-tracking">
    <!-- 2026-06-05 修 #1: 计数器反映真实跟踪集合数 (allChips), 不再被"取消"/卡片隐藏误降为 0.
         卡片可见成员 (chips) 仍由下方 chip 渲染体现, 计数与"跟踪 tab"一致. -->
    <span class="tb-counter">ⓘ 跟踪 {{ allChips.length }}/{{ MAX_TRACKED }}</span>

    <!-- 下拉触发按钮 (面板见下方 Teleport) -->
    <div class="tb-dropdown" v-if="allChips.length > 0">
      <button
        class="tb-dd-btn"
        type="button"
        :class="{ open: ddOpen }"
        title="选择卡片显示的跟踪对象"
        @click.stop="onToggleDd"
      >▾</button>
    </div>

    <span class="tb-divider"></span>

    <template v-if="chips.length > 0">
      <div
        v-for="c in chips"
        :key="c.key"
        class="tb-chip"
        :class="[
          { 'is-focus': c.isFocus },
          `is-${effectiveStatus(c)}`,
          `is-kind-${c.kind}`,
        ]"
      >
        <button
          class="tb-chip-body"
          type="button"
          :title="c.isFocus ? '再次点击取消聚焦' : '点击聚焦: 地图居中 + 幽灵拖尾 + 波形环'"
          @click.stop="$emit('chip-focus', c.key)"
        >
          <span class="tb-chip-dot" :class="`is-${effectiveStatus(c)}`"></span>
          <span class="tb-chip-icon">{{ c.kind === 'person' ? '👤' : '📻' }}</span>
          <span class="tb-chip-name">{{ c.name }}</span>
          <span v-if="c.badge" class="tb-chip-badge">{{ c.badge }}</span>
        </button>
        <button
          class="tb-chip-remove"
          type="button"
          title="从卡片移除 (不取消跟踪)"
          @click.stop="$emit('card-remove', c.key)"
        >取消</button>
      </div>
    </template>
    <template v-else>
      <span class="tb-empty">{{ allChips.length > 0 ? '卡片已隐藏全部对象, 点 ▾ 恢复' : '未跟踪任何目标' }}</span>
    </template>

    <!-- 下拉面板: Teleport 到 body, 独立浮在卡片下方 (跟图层 popover 一致, 不挤卡片) -->
    <Teleport to="body">
      <div v-if="ddOpen" class="tb-dd-backdrop" @click="ddOpen = false"></div>
      <div v-if="ddOpen" class="tb-dd-menu" :style="ddStyle" @click.stop>
        <div class="tb-dd-head">卡片显示 (跟踪 tab 内对象)</div>
        <label
          v-for="c in allChips"
          :key="c.key"
          class="tb-dd-item"
        >
          <input
            type="checkbox"
            :checked="!hiddenKeys.has(c.key)"
            @change="$emit('card-toggle', c.key)"
          />
          <span class="tb-dd-icon">{{ c.kind === 'person' ? '👤' : '📻' }}</span>
          <span class="tb-dd-name">{{ c.name }}</span>
        </label>
      </div>
    </Teleport>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'

const props = defineProps({
  chips: { type: Array, default: () => [] },
  allChips: { type: Array, default: () => [] },
  hiddenKeys: { type: Set, default: () => new Set() },
  // MAX_TRACKED 显示用 (跟 store 一致)
  MAX_TRACKED: { type: Number, default: 5 },
  // 当 true 时将 alarm 状态视为 online, 隐藏告警样式 (RealtimePositioning 用)
  suppressAlarmStyle: { type: Boolean, default: false },
})

defineEmits(['chip-focus', 'card-remove', 'card-toggle'])

const ddOpen = ref(false)
const ddRect = ref(null)
function onToggleDd(e) {
  if (ddOpen.value) { ddOpen.value = false; return }
  ddRect.value = e.currentTarget.getBoundingClientRect()
  ddOpen.value = true
}
// 面板 fixed 定位到 ▾ 按钮正下方 (左对齐)
const ddStyle = computed(() => {
  const r = ddRect.value
  if (!r) return {}
  return { top: `${Math.round(r.bottom + 6)}px`, left: `${Math.round(r.left)}px` }
})

function effectiveStatus(c) {
  const s = c.status || 'online'
  if (props.suppressAlarmStyle && s === 'alarm') return 'online'
  return s
}
</script>

<style scoped>
.tracking-bar {
  position: absolute;
  left: 16px;
  bottom: 16px;
  min-height: 40px;
  height: auto;
  display: inline-flex;
  align-items: center;
  flex-wrap: wrap;          /* 2026-06-01: 顶部空间不足时 chip 换行 */
  gap: 8px;
  row-gap: 6px;
  padding: 6px 14px;
  font-size: 12px;
}

.tb-counter { color: var(--lmg-text-secondary); flex-shrink: 0; }
.tb-divider {
  width: 1px;
  height: 16px;
  background: rgba(15,23,42,0.08);
  flex-shrink: 0;
}

/* 下拉触发按钮 */
.tb-dropdown { position: relative; flex-shrink: 0; }
.tb-dd-btn {
  width: 22px; height: 22px;
  border: 1px solid rgba(15,23,42,0.10);
  background: rgba(255,255,255,0.6);
  border-radius: 6px;
  cursor: pointer;
  color: var(--lmg-text-secondary);
  font-size: 11px;
  line-height: 1;
  display: inline-flex; align-items: center; justify-content: center;
  transition: background 0.12s, color 0.12s, border-color 0.12s;
}
.tb-dd-btn:hover, .tb-dd-btn.open {
  background: var(--lmg-hover-bg);
  color: var(--lmg-accent, #06b6d4);
  border-color: var(--lmg-accent, #06b6d4);
}

/* 下拉面板 (Teleport 到 body, fixed) */
.tb-dd-backdrop {
  position: fixed;
  inset: 0;
  z-index: 1200;
  background: transparent;
}
.tb-dd-menu {
  position: fixed;
  min-width: 220px;
  max-height: 280px;
  overflow-y: auto;
  background: rgba(255,255,255,0.96);   /* 跟卡片一致, 避免地图信息透出 */
  border: 1px solid rgba(15,23,42,0.10);
  border-radius: 10px;
  box-shadow: 0 8px 24px rgba(0,0,0,0.14);
  padding: 8px;
  z-index: 1201;
}
.tb-dd-head {
  font-size: 10px;
  color: var(--lmg-text-muted);
  padding: 2px 6px 6px;
}
.tb-dd-item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 12px;
  color: var(--lmg-text-primary);
}
.tb-dd-item:hover { background: var(--lmg-hover-bg); }
.tb-dd-item input { cursor: pointer; margin: 0; }
.tb-dd-icon { font-size: 11px; line-height: 1; }
.tb-dd-name { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

/* chip = 主体按钮 + 取消按钮 */
.tb-chip {
  display: inline-flex;
  align-items: center;
  border: 1px solid rgba(15,23,42,0.08);
  background: rgba(255,255,255,0.6);
  border-radius: 14px;
  flex-shrink: 0;
  overflow: hidden;
  transition: background 0.12s, color 0.12s, border-color 0.12s;
}
.tb-chip-body {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 4px 6px 4px 10px;
  border: 0;
  background: transparent;
  font-size: 12px;
  cursor: pointer;
  color: var(--lmg-text-primary);
}
.tb-chip:hover { background: var(--lmg-hover-bg); }
/* 聚焦中: cyan 实底 (取代原 is-primary 主目标) */
.tb-chip.is-focus {
  background: var(--lmg-accent);
  border-color: var(--lmg-accent);
}
.tb-chip.is-focus .tb-chip-body { color: var(--lmg-text-on-accent); }
.tb-chip.is-alarm {
  background: var(--lmg-status-alarm);
  border-color: var(--lmg-status-alarm);
  animation: tb-pulse 1.2s infinite;
}
.tb-chip.is-alarm .tb-chip-body { color: var(--lmg-text-on-accent); }
.tb-chip.is-offline { opacity: 0.5; }

.tb-chip-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
}
.tb-chip-dot.is-online  { background: var(--lmg-status-online); }
.tb-chip-dot.is-alarm   { background: var(--lmg-text-on-accent); }
.tb-chip-dot.is-offline { background: var(--lmg-status-offline); }
.tb-chip.is-focus .tb-chip-dot { background: var(--lmg-text-on-accent); }

.tb-chip-icon { font-size: 11px; line-height: 1; }
.tb-chip-name { font-size: 12px; }

.tb-chip-badge {
  font-size: 10px;
  color: var(--lmg-text-muted);
  padding: 1px 5px;
  background: rgba(15,23,42,0.06);
  border-radius: 8px;
}
.tb-chip.is-focus .tb-chip-badge {
  color: var(--lmg-text-on-accent);
  background: rgba(255,255,255,0.25);
}

/* 取消按钮 (取代 ★) */
.tb-chip-remove {
  border: 0;
  background: transparent;
  cursor: pointer;
  font-size: 11px;
  color: var(--lmg-text-muted);
  padding: 4px 8px 4px 4px;
  border-left: 1px solid rgba(15,23,42,0.10);
  align-self: stretch;
  white-space: nowrap;
  transition: color 0.12s, background 0.12s;
}
.tb-chip-remove:hover { color: #ef4444; background: rgba(239,68,68,0.08); }
.tb-chip.is-focus .tb-chip-remove {
  color: rgba(255,255,255,0.85);
  border-left-color: rgba(255,255,255,0.30);
}
.tb-chip.is-focus .tb-chip-remove:hover { color: #fff; background: rgba(255,255,255,0.18); }

.tb-empty { color: var(--lmg-text-muted); font-size: 12px; }

@keyframes tb-pulse {
  0%, 100% { box-shadow: 0 0 0 0 rgba(239,68,68,0.5); }
  50%      { box-shadow: 0 0 0 6px rgba(239,68,68,0); }
}
</style>

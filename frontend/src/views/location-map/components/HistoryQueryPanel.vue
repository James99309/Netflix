<!--
  HistoryQueryPanel.vue — 历史轨迹左侧统一查询面板 (2026-06-02 重构).
  单一玻璃面板 = 收起按钮 + 标题 + 已选目标区(顶部, tab 之上) + 目标列表 + 固定底部(时间范围 + 查询).
  列表本体抽到 HistoryTargetList (list-body-only); 本组件提供面板 chrome / 已选 / 底部固定区.

  Props:
    personnel/devices/departments/positions — 传给列表
    selectedTargets: Array<{key,kind,device_id,name}>  受控已选目标 (≤3)
    favoriteKeys: Set<string>
    timeRange: { mode, preset?, start?, end? }  受控
  Emits:
    toggle-select (target) / remove-target (key) / update:timeRange / query / open-detail (key, btnEl)
-->
<template>
  <div class="history-query-shell">
  <button
    v-if="collapsed"
    class="hqp-fab lmg-panel"
    @click="setCollapsed(false)"
    title="展开查询面板"
    type="button"
  >
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
      <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/>
      <circle cx="9" cy="7" r="4"/>
      <path d="M22 21v-2a4 4 0 0 0-3-3.87"/>
      <path d="M16 3.13a4 4 0 0 1 0 7.75"/>
    </svg>
  </button>

  <div v-else class="history-query-panel lmg-panel">
    <button class="hqp-collapse-btn" @click="setCollapsed(true)" title="收起面板" type="button">
      <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/>
        <circle cx="9" cy="7" r="4"/>
        <path d="M22 21v-2a4 4 0 0 0-3-3.87"/>
        <path d="M16 3.13a4 4 0 0 1 0 7.75"/>
      </svg>
    </button>

    <header class="hqp-header">
      <span class="hqp-title">查询目标</span>
      <span class="hqp-counter">已选 {{ selectedTargets.length }}/3</span>
    </header>

    <!-- 已选目标 (tab 之上) -->
    <div class="hqp-selected">
      <div v-if="selectedTargets.length" class="hqp-chips">
        <span
          v-for="t in selectedTargets"
          :key="t.key"
          class="hqp-chip"
          :style="{ borderColor: colorFor(t), color: colorFor(t) }"
        >
          <span class="hqp-chip-dot" :style="{ background: colorFor(t) }"></span>
          <span class="hqp-chip-name">{{ t.name }}</span>
          <button class="hqp-chip-x" @click="$emit('remove-target', t.key)" title="移除" type="button">×</button>
        </span>
      </div>
      <div v-else class="hqp-empty">未选择目标（点击下方列表添加，最多 3 个）</div>
    </div>

    <!-- 目标列表 -->
    <HistoryTargetList
      class="hqp-list"
      :personnel="personnel"
      :devices="devices"
      :departments="departments"
      :positions="positions"
      :selected-keys="selectedKeysSet"
      :favorite-keys="favoriteKeys"
      :select-max-reached="selectMaxReached"
      @toggle-select="$emit('toggle-select', $event)"
      @open-detail="(k, el) => $emit('open-detail', k, el)"
    />

    <!-- 固定底部: 时间范围 + 查询 -->
    <div class="hqp-footer">
      <div class="hqp-presets">
        <button
          v-for="p in PRESETS"
          :key="p.value"
          class="hqp-preset"
          :class="{ active: timeRange.mode === 'preset' && timeRange.preset === p.value }"
          @click="selectPreset(p.value)"
          type="button"
        >{{ p.label }}</button>
        <button
          class="hqp-preset"
          :class="{ active: timeRange.mode === 'custom' }"
          @click="customOpen = !customOpen"
          type="button"
        >自定义</button>
      </div>
      <div v-if="customOpen" class="hqp-custom">
        <input type="datetime-local" v-model="customStart" />
        <span class="hqp-custom-sep">—</span>
        <input type="datetime-local" v-model="customEnd" />
        <button class="hqp-custom-apply" @click="applyCustom" type="button">应用</button>
      </div>
      <button class="hqp-go" :disabled="!canQuery" @click="$emit('query')" type="button">▶ 查询</button>
    </div>
  </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import HistoryTargetList from './HistoryTargetList.vue'

const props = defineProps({
  personnel: { type: Array, default: () => [] },
  devices: { type: Array, default: () => [] },
  departments: { type: Array, default: () => [] },
  positions: { type: Object, default: () => ({}) },
  selectedTargets: { type: Array, default: () => [] },
  favoriteKeys: { type: Set, default: () => new Set() },
  timeRange: { type: Object, default: () => ({ mode: 'preset', preset: '24h' }) },
})
const emit = defineEmits(['toggle-select', 'remove-target', 'update:timeRange', 'query', 'open-detail'])

// 收起 (localStorage)
const STORAGE_COLLAPSED = 'lmg.htquery.collapsed'
const collapsed = ref(false)
try { if (localStorage.getItem(STORAGE_COLLAPSED) === '1') collapsed.value = true } catch (_) {}
function setCollapsed(v) {
  collapsed.value = !!v
  try { localStorage.setItem(STORAGE_COLLAPSED, v ? '1' : '0') } catch (_) {}
}

// 与 HistoryTrajectory COLOR_POOL 同序 (chip 色 = 播放条色)
const COLOR_POOL = ['#3b82f6', '#a855f7', '#f59e0b']
const selectedKeysSet = computed(() => new Set(props.selectedTargets.map(t => t.key)))
const selectMaxReached = computed(() => props.selectedTargets.length >= 3)
function colorFor(t) {
  const i = props.selectedTargets.findIndex(x => x.key === t.key)
  return COLOR_POOL[(i < 0 ? 0 : i) % COLOR_POOL.length]
}

const PRESETS = [
  { value: '1h', label: '近1h' },
  { value: '6h', label: '近6h' },
  { value: '24h', label: '近24h' },
  { value: '7d', label: '近7d' },
]
const customOpen = ref(false)
const customStart = ref('')
const customEnd = ref('')
function selectPreset(p) {
  emit('update:timeRange', { mode: 'preset', preset: p })
  customOpen.value = false
}
function applyCustom() {
  if (!customStart.value || !customEnd.value) return
  emit('update:timeRange', {
    mode: 'custom',
    start: new Date(customStart.value).toISOString(),
    end: new Date(customEnd.value).toISOString(),
  })
  customOpen.value = false
}
const canQuery = computed(() => props.selectedTargets.length > 0 && !!props.timeRange?.mode)
</script>

<style scoped>
/* shell = 父级 .history__query 的 absolute 定位盒本体 (top/bottom 决定确定高度).
   不在此设 width/height (会与 .history__query 的 width:360 + top/bottom 冲突: 同元素 height/width 百分比会盖掉 top/bottom).
   内部 .history-query-panel height:100% 即可对齐到这个确定高度. */

/* 收起 FAB */
.hqp-fab {
  width: 44px; height: 44px; border-radius: 50%; border: 0; cursor: pointer;
  display: inline-flex; align-items: center; justify-content: center;
  color: var(--lmg-text-secondary); padding: 0;
  background: rgba(255, 255, 255, 0.96); transition: color 0.15s, background 0.15s;
}
.hqp-fab:hover { color: var(--lmg-accent, #06b6d4); background: rgba(255, 255, 255, 1); }
.hqp-fab svg { width: 22px; height: 22px; display: block; }

.history-query-panel {
  position: relative;
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  font-size: 12px;
  color: var(--lmg-text-primary);
  background: rgba(255, 255, 255, 0.96);
}

.hqp-collapse-btn {
  position: absolute; top: 8px; left: 8px; z-index: 5;
  width: 32px; height: 32px; border-radius: 8px; border: 0; background: transparent; cursor: pointer;
  color: var(--lmg-text-secondary); display: inline-flex; align-items: center; justify-content: center; padding: 0;
  transition: background 0.15s, color 0.15s;
}
.hqp-collapse-btn:hover { background: var(--lmg-hover-bg, rgba(15,23,42,0.04)); color: var(--lmg-accent, #06b6d4); }
.hqp-collapse-btn svg { width: 18px; height: 18px; display: block; }

.hqp-header {
  display: flex; align-items: baseline; padding: 12px 14px 8px 48px; flex-shrink: 0;
}
.hqp-title { flex: 1; font-size: 13px; font-weight: 600; color: var(--lmg-text-primary); }
.hqp-counter { color: var(--lmg-text-muted); font-size: 11px; }

/* 已选目标 (顶部, tab 之上) */
.hqp-selected {
  flex-shrink: 0;
  padding: 4px 14px 10px;
  border-bottom: 1px solid rgba(15,23,42,0.06);
}
.hqp-chips { display: flex; flex-wrap: wrap; gap: 4px; }
.hqp-chip {
  display: inline-flex; align-items: center; gap: 4px; padding: 3px 8px;
  border: 1px solid; border-radius: 12px; font-size: 11px; background: rgba(255,255,255,0.6);
  max-width: 100%;
}
.hqp-chip-dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }
.hqp-chip-name { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.hqp-chip-x { border: 0; background: transparent; color: inherit; cursor: pointer; font-size: 14px; line-height: 1; padding: 0 2px; flex-shrink: 0; }
.hqp-chip-x:hover { opacity: 0.6; }
.hqp-empty { font-size: 11px; color: var(--lmg-text-muted); padding: 2px 0; }

/* 列表 (flex 占满, 内部自滚) */
.hqp-list { flex: 1; min-height: 0; }

/* 固定底部 */
.hqp-footer {
  flex-shrink: 0;
  padding: 10px 14px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  border-top: 1px solid rgba(15,23,42,0.08);
  background: rgba(248,250,252,0.6);
}
.hqp-presets { display: flex; flex-wrap: wrap; gap: 6px; }
.hqp-preset {
  height: 36px; padding: 0 14px; display: inline-flex; align-items: center; justify-content: center;
  border: 1px solid rgba(15,23,42,0.08); background: rgba(255,255,255,0.6);
  border-radius: 6px; font-size: 12px; cursor: pointer; color: var(--lmg-text-primary);
  box-sizing: border-box;
}
.hqp-preset:hover { background: var(--lmg-hover-bg); }
.hqp-preset.active { background: var(--lmg-accent); color: var(--lmg-text-on-accent); border-color: var(--lmg-accent); }
.hqp-custom { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
.hqp-custom input {
  height: 36px; font-size: 12px; padding: 0 8px; border: 1px solid rgba(15,23,42,0.08); border-radius: 6px;
  background: rgba(255,255,255,0.6); color: var(--lmg-text-primary); flex: 1; min-width: 0; box-sizing: border-box;
}
.hqp-custom-sep { color: var(--lmg-text-muted); }
.hqp-custom-apply {
  height: 36px; padding: 0 14px; display: inline-flex; align-items: center; justify-content: center;
  background: var(--lmg-status-online); color: #fff; border: 0;
  border-radius: 6px; cursor: pointer; font-size: 12px; box-sizing: border-box;
}
.hqp-go {
  width: 100%; height: 36px; display: flex; align-items: center; justify-content: center;
  padding: 0 18px; background: var(--lmg-accent); color: var(--lmg-text-on-accent);
  border: 0; border-radius: 8px; font-size: 13px; font-weight: 600; cursor: pointer;
  box-sizing: border-box; transition: background 0.15s, opacity 0.15s;
}
.hqp-go:hover:not(:disabled) { background: var(--lmg-accent-strong); }
.hqp-go:disabled { opacity: 0.4; cursor: not-allowed; }
</style>

<!--
  ModeCapsule.vue — 沉浸式左上模式胶囊 (Spec §5)
  Sprint 1 (2026-05-28): 替代 ModeSwitcher, 合并面包屑标题 + 室外/室内 segment + 区域 select.
  "1Hz live" 指示挪到 OverviewPanel, "全部框选" 挪到 MapToolbar.

  Props:
    mode: 'outdoor' | 'indoor'
    selectedAreaId: number | null
    areas: Array<{id, name, hasFloorPlans?}>
    pageTitle: string (默认 "实时定位")

  Emits:
    update:mode (mode)
    update:selectedAreaId (id)
    request-enter-indoor (areaId)   — 用户点 [室内] 时, 父组件决定是否调 cinematic transition
    request-exit-indoor ()          — 用户点 [室外] 时, 父组件决定是否调 cinematic transition
-->
<template>
  <div class="mode-capsule lmg-panel lmg-z-capsule">
    <span class="mc-title">{{ pageTitle }}</span>

    <div class="mc-seg">
      <button
        class="mc-seg-btn"
        :class="{ active: mode === 'outdoor' }"
        @click="onClickOutdoor"
      >室外</button>
      <button
        class="mc-seg-btn"
        :class="{ active: mode === 'indoor' }"
        :disabled="!hasIndoorOption"
        :title="hasIndoorOption ? '' : '当前项目没有可用的室内楼层'"
        @click="onClickIndoor"
      >室内</button>
    </div>

    <select
      class="mc-area"
      :value="selectedAreaId ?? ''"
      @change="onAreaChange"
    >
      <option value="" disabled>选择区域</option>
      <option v-for="a in areas" :key="a.id" :value="a.id">{{ a.name }}</option>
    </select>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  mode: { type: String, default: 'outdoor' },
  selectedAreaId: { type: Number, default: null },
  areas: { type: Array, default: () => [] },
  pageTitle: { type: String, default: '实时定位' },
})

const emit = defineEmits([
  'update:mode',
  'update:selectedAreaId',
  'request-enter-indoor',
  'request-exit-indoor',
])

const hasIndoorOption = computed(() =>
  props.areas.some(a => a.hasFloorPlans || a.hasFloorPlan || (a.floors && a.floors.length))
)

function onAreaChange(e) {
  const v = e.target.value
  const id = v === '' ? null : Number(v)
  emit('update:selectedAreaId', id)
  // 2026-06-01 #3: outdoor 态选区域 → 直接进入该区域室内 (父走雾化淡入); indoor 态仅切区域
  if (id && props.mode === 'outdoor') emit('request-enter-indoor', id)
}

function onClickOutdoor() {
  if (props.mode === 'outdoor') return
  emit('request-exit-indoor')
}

function onClickIndoor() {
  if (!hasIndoorOption.value) return
  if (props.mode === 'indoor') return
  // 没选区域时, 默认进入第一个有楼层的区域 (Spec §4.4)
  let targetAreaId = props.selectedAreaId
  if (!targetAreaId) {
    const first = props.areas.find(a => a.hasFloorPlans || a.hasFloorPlan || (a.floors && a.floors.length))
    targetAreaId = first?.id || null
    if (targetAreaId) emit('update:selectedAreaId', targetAreaId)
  }
  if (targetAreaId) emit('request-enter-indoor', targetAreaId)
}
</script>

<style scoped>
.mode-capsule {
  position: absolute;
  top: 16px;
  left: 16px;
  width: 360px;            /* T11.7: 跟 PersonnelListPanel 列表宽度对齐 */
  height: 40px;
  box-sizing: border-box;
  display: inline-flex;
  align-items: center;
  gap: 12px;
  padding: 0 14px;
  font-size: 13px;
  color: var(--lmg-text-primary);
  user-select: none;
}

.mc-title {
  font-weight: 600;
  color: var(--lmg-text-primary);
  white-space: nowrap;
}

.mc-seg {
  display: inline-flex;
  background: var(--lmg-hover-bg);
  border-radius: 8px;
  padding: 2px;
}
.mc-seg-btn {
  padding: 4px 14px;
  border: 0;
  background: transparent;
  border-radius: 6px;
  cursor: pointer;
  font-size: 12px;
  color: var(--lmg-text-secondary);
  font-weight: 500;
  transition: background 0.15s, color 0.15s;
}
.mc-seg-btn:hover:not(:disabled) {
  color: var(--lmg-text-primary);
}
.mc-seg-btn.active {
  background: #ffffff;
  color: var(--lmg-accent-strong);
  box-shadow: 0 1px 3px rgba(0,0,0,0.08);
}
.mc-seg-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.mc-area {
  padding: 4px 10px;
  border: 1px solid rgba(0,0,0,0.08);
  border-radius: 6px;
  background: rgba(255,255,255,0.6);
  font-size: 12px;
  color: var(--lmg-text-primary);
  min-width: 120px;
  cursor: pointer;
}
</style>

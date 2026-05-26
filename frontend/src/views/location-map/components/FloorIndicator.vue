<!--
  FloorIndicator.vue — 实时定位右下楼层指示器 (原 FloorElevation, 2026-05-26 改名).
  spec §3.8: 垂直楼层堆叠 widget, 每层一色块按钮, 含人数 badge / 告警红边 / 当前层蓝高亮 / 目标层闪烁 + 跨层"目标在 F3 [点击跳转]" 提示.
  注意: 它是一个导航 widget, 不是建筑立面/剖面绘图.

  Props:
    floors: Array<{id, label, person_count, alarm_count}>   — 由当前 indoor 区域的所有楼层
    currentFloorId: number | null         — 当前展示的楼层
    targetFloorIds: Array<number>         — 选中跟踪目标所在层 (≥0 个)
    show: boolean                          — 仅 indoor 模式显示

  Emits:
    switch-floor (floorId)
-->
<template>
  <div v-if="show && floors.length" class="floor-elevation" :class="{ 'has-drawer-open': drawerOpen }">
    <div
      v-for="f in sortedFloors"
      :key="f.id"
      class="floor"
      :class="{
        current: f.id === currentFloorId,
        target: targetFloorIds.includes(f.id),
        alarm: f.alarm_count > 0,
      }"
      :title="`${f.label} · ${f.person_count || 0} 人${f.alarm_count ? ` · ${f.alarm_count} 告警` : ''}`"
      @click="$emit('switch-floor', f.id)"
    >
      <span class="floor__label">{{ f.label }}</span>
      <span v-if="f.person_count" class="floor__badge">{{ f.person_count }}</span>
    </div>

    <div
      v-if="crossFloorTarget"
      class="cross-hint"
      @click="$emit('switch-floor', crossFloorTarget)"
    >已选目标在 {{ floorLabel(crossFloorTarget) }} [点击跳转]</div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  floors: { type: Array, default: () => [] },
  currentFloorId: { type: Number, default: null },
  targetFloorIds: { type: Array, default: () => [] },
  show: { type: Boolean, default: false },
  drawerOpen: { type: Boolean, default: false },
})

defineEmits(['switch-floor'])

// 倒序: 高楼层在最上, 地下在最下. 优先用 floor_num 数值 (后端权威), 没有时退化到 label 解析
const sortedFloors = computed(() => {
  return [...props.floors].sort((a, b) => floorOrder(b) - floorOrder(a))
})

function floorOrder(f) {
  if (typeof f.floor_num === 'number') return f.floor_num
  return parseFloorLabel(f.label)
}

function parseFloorLabel(label) {
  if (!label) return 0
  // F1, F2, F-1 (F 在前)
  const m1 = String(label).match(/^F(-?\d+)/i)
  if (m1) return Number(m1[1])
  // 1F, 2F (数字在前)
  const m1b = String(label).match(/^(\d+)F/i)
  if (m1b) return Number(m1b[1])
  // B1F, B2F (地下层带 F 后缀)
  const m2b = String(label).match(/^B(\d+)F/i)
  if (m2b) return -Number(m2b[1])
  // B1, B2 (地下层无后缀)
  const m2 = String(label).match(/^B(\d+)/i)
  if (m2) return -Number(m2[1])
  // 纯数字
  const m3 = String(label).match(/^(-?\d+)$/)
  if (m3) return Number(m3[1])
  return 0
}

function floorLabel(id) {
  return props.floors.find(f => f.id === id)?.label || ''
}

const crossFloorTarget = computed(() => {
  if (!props.targetFloorIds.length) return null
  // 任何一个目标 floor 不是当前 floor → 提示跳转到第一个不同的
  const off = props.targetFloorIds.find(id => id !== props.currentFloorId)
  return off ?? null
})
</script>

<style scoped>
.floor-elevation {
  position: absolute;
  bottom: 16px;
  right: 16px;
  display: flex;
  flex-direction: column;
  gap: 2px;
  z-index: 25;
  user-select: none;
}
.floor-elevation.has-drawer-open {
  right: auto;
  left: 16px;  /* spec §3.8: 抽屉开了挪到左下 */
  bottom: 16px;
}

.floor {
  width: 56px;
  height: 28px;
  background: rgba(255,255,255,0.85);
  border: 1px solid #d1d5db;
  border-radius: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  cursor: pointer;
  position: relative;
}
.floor.current {
  background: #2563eb;
  color: #fff;
  border-color: #2563eb;
}
.floor.target:not(.current) {
  background: #93c5fd;
  color: #1e3a8a;
  animation: floor-target-pulse 1s infinite;
}
.floor.alarm {
  border-color: #ef4444;
  box-shadow: 0 0 0 2px rgba(239,68,68,0.2);
}
.floor__badge {
  position: absolute;
  right: -6px;
  bottom: -6px;
  background: #f59e0b;
  color: #fff;
  font-size: 10px;
  padding: 0 4px;
  border-radius: 8px;
  min-width: 16px;
  text-align: center;
}

.cross-hint {
  position: absolute;
  right: 64px;
  bottom: 0;
  background: rgba(37,99,235,0.95);
  color: #fff;
  padding: 6px 12px;
  border-radius: 6px;
  font-size: 12px;
  white-space: nowrap;
  cursor: pointer;
}

@keyframes floor-target-pulse {
  0%, 100% { opacity: 1; }
  50%      { opacity: 0.4; }
}
</style>

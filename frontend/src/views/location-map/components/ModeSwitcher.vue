<!--
  ModeSwitcher.vue — 实时定位顶部模式切换栏.
  spec §3.2: [室外][室内] 大 tab + 区域 selector + live 指示 + 群体视图按钮.

  Props:
    modelValue: 'outdoor' | 'indoor'    — 当前模式 (受控)
    areas: Array<{id, name}>            — 区域列表 (indoor 下拉)
    selectedAreaId: number | null       — 当前选中区域 ID (indoor 下拉受控)
    live: boolean                       — 是否正在接收 SSE (默认 true)
    trackedCount: number                — 当前跟踪人数 (用于"全部框选"按钮 disabled)

  Emits:
    update:modelValue (mode)
    update:selectedAreaId (areaId)
    fit-all                             — 群体视图 (右上"⊞ 全部框选" 按钮)
-->
<template>
  <div class="mode-switcher">
    <div class="mode-switcher__tabs">
      <button
        class="mode-switcher__tab"
        :class="{ active: modelValue === 'outdoor' }"
        @click="$emit('update:modelValue', 'outdoor')"
      >室外</button>
      <button
        class="mode-switcher__tab"
        :class="{ active: modelValue === 'indoor' }"
        @click="$emit('update:modelValue', 'indoor')"
      >室内</button>
    </div>

    <div v-if="modelValue === 'indoor'" class="mode-switcher__area">
      <label class="mode-switcher__area-label">区域:</label>
      <select
        class="mode-switcher__area-select"
        :value="selectedAreaId ?? ''"
        @change="onAreaChange"
      >
        <option value="" disabled>选择区域</option>
        <option v-for="a in areas" :key="a.id" :value="a.id">{{ a.name }}</option>
      </select>
    </div>

    <div class="mode-switcher__live" :class="{ 'is-live': live }">
      <span class="mode-switcher__live-dot"></span>
      <span class="mode-switcher__live-text">{{ live ? '1Hz live' : '已断开' }}</span>
    </div>

    <div class="mode-switcher__actions">
      <button
        class="mode-switcher__fit-all"
        :disabled="trackedCount < 2"
        @click="$emit('fit-all')"
        title="全部跟踪目标 bounding box auto-fit"
      >⊞ 全部框选 ({{ trackedCount }})</button>
    </div>
  </div>
</template>

<script setup>
defineProps({
  modelValue: { type: String, default: 'outdoor' },
  areas: { type: Array, default: () => [] },
  selectedAreaId: { type: Number, default: null },
  live: { type: Boolean, default: true },
  trackedCount: { type: Number, default: 0 },
})

const emit = defineEmits(['update:modelValue', 'update:selectedAreaId', 'fit-all'])

function onAreaChange(e) {
  const v = e.target.value
  emit('update:selectedAreaId', v === '' ? null : Number(v))
}
</script>

<style scoped>
.mode-switcher {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 8px 16px;
  background: #fff;
  border-bottom: 1px solid #e5e7eb;
  font-size: 13px;
}
.mode-switcher__tabs {
  display: inline-flex;
  background: #f3f4f6;
  border-radius: 6px;
  padding: 2px;
}
.mode-switcher__tab {
  padding: 6px 16px;
  border: 0;
  background: transparent;
  border-radius: 4px;
  cursor: pointer;
  color: #4b5563;
  font-weight: 500;
}
.mode-switcher__tab.active {
  background: #fff;
  color: #111827;
  box-shadow: 0 1px 2px rgba(0,0,0,0.06);
}

.mode-switcher__area { display: inline-flex; align-items: center; gap: 6px; }
.mode-switcher__area-label { color: #6b7280; }
.mode-switcher__area-select {
  padding: 4px 10px;
  border: 1px solid #d1d5db;
  border-radius: 4px;
  background: #fff;
  min-width: 120px;
}

.mode-switcher__live {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-left: auto;
  color: #9ca3af;
}
.mode-switcher__live-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #9ca3af;
}
.mode-switcher__live.is-live .mode-switcher__live-dot {
  background: #10b981;
  box-shadow: 0 0 0 0 rgba(16,185,129,0.5);
  animation: live-pulse 1.5s infinite;
}
.mode-switcher__live.is-live .mode-switcher__live-text { color: #10b981; }

@keyframes live-pulse {
  0%   { box-shadow: 0 0 0 0   rgba(16,185,129,0.5); }
  100% { box-shadow: 0 0 0 8px rgba(16,185,129,0);   }
}

.mode-switcher__fit-all {
  padding: 6px 12px;
  border: 1px solid #d1d5db;
  background: #fff;
  border-radius: 6px;
  cursor: pointer;
  font-size: 12px;
}
.mode-switcher__fit-all:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}
</style>

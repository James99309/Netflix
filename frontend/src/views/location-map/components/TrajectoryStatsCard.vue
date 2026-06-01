<!--
  TrajectoryStatsCard.vue — 右侧统计 + 多目标 tabs.
  spec §2.8

  Props:
    trajectories: Map<deviceId, { device_id, color, points, stats, stops, _device }>
    activeId:     number | null              当前 tab 选中的 device_id
    mode:         'outdoor' (Sprint 2A) — Sprint 2B 加 indoor 段统计

  Emits:
    update:activeId  (id)
-->
<template>
  <aside class="trajectory-stats-card">
    <header class="tsc-tabs">
      <button v-for="t in tabs" :key="t.id"
              class="tsc-tab"
              :class="{ active: t.id === activeId }"
              @click="$emit('update:activeId', t.id)">
        <span class="tsc-tab-dot" :style="{ background: t.color }"></span>
        {{ t.name }}
      </button>
    </header>

    <div v-if="active" class="tsc-body">
      <div class="row">
        <div class="row__label">总距离</div>
        <div class="row__value">{{ fmtDist(active.stats?.total_distance_m) }}</div>
      </div>
      <div class="row">
        <div class="row__label">总时长</div>
        <div class="row__value">{{ fmtDuration(active.stats?.total_duration_s) }}</div>
      </div>
      <div class="row">
        <div class="row__label">平均速度</div>
        <div class="row__value">{{ fmtSpeed(active.stats?.avg_speed_mps) }}</div>
      </div>
      <div class="row">
        <div class="row__label">最大速度</div>
        <div class="row__value">{{ fmtSpeed(active.stats?.max_speed_mps) }}</div>
      </div>
      <div class="row">
        <div class="row__label">停留点</div>
        <div class="row__value">{{ active.stops?.length || 0 }} 处</div>
      </div>
      <!-- Sprint 2B Plan B: 楼层切换 + 区域停留 Top -->
      <div class="row" v-if="active.stats?.floor_switches != null">
        <div class="row__label">楼层切换</div>
        <div class="row__value">{{ active.stats.floor_switches }} 次</div>
      </div>
      <div class="row row-block" v-if="active.stats?.area_dwell_top?.length">
        <div class="row__label">区域停留 Top</div>
        <ul class="dwell-list">
          <li v-for="d in active.stats.area_dwell_top" :key="d.area_id">
            <span class="dwell-name">{{ d.area_name }}</span>
            <span class="dwell-time">{{ fmtDwellDuration(d.duration_s) }}</span>
          </li>
        </ul>
      </div>

      <details v-if="active.stops?.length" class="stops">
        <summary>停留点详情 (前 5)</summary>
        <ul class="stops-list">
          <li v-for="(s, i) in active.stops.slice(0, 5)" :key="i" class="stops-item">
            <span class="stops-dur">{{ Math.floor((s.duration_s || 0) / 60) }}min</span>
            <span class="stops-loc">
              <template v-if="s.mode === 'outdoor' && s.outdoor">
                <code>{{ s.outdoor.lng.toFixed(5) }}, {{ s.outdoor.lat.toFixed(5) }}</code>
              </template>
              <template v-else-if="s.mode === 'indoor' && s.indoor">
                {{ s.indoor.area_name }} / {{ s.indoor.floor_label }}
              </template>
            </span>
          </li>
        </ul>
      </details>

    </div>
    <div v-else class="tsc-empty">选目标查看统计</div>
  </aside>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  trajectories: { type: Object, default: () => new globalThis.Map() },
  activeId: { type: Number, default: null },
  mode: { type: String, default: 'outdoor' },
})

defineEmits(['update:activeId'])

const tabs = computed(() => {
  const arr = []
  for (const [id, t] of props.trajectories) {
    arr.push({ id, color: t.color, name: t._device?.name || `设备 ${id}` })
  }
  return arr
})

const active = computed(() => props.trajectories.get(props.activeId))

function fmtDist(m) {
  if (m == null) return '-'
  if (m >= 1000) return `${(m / 1000).toFixed(2)} km`
  return `${Math.round(m)} m`
}
function fmtDuration(s) {
  if (s == null) return '-'
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  const ss = Math.floor(s % 60)
  return `${String(h).padStart(2,'0')}:${String(m).padStart(2,'0')}:${String(ss).padStart(2,'0')}`
}
function fmtSpeed(mps) {
  if (mps == null) return '-'
  return `${mps.toFixed(2)} m/s`
}
function fmtDwellDuration(s) {
  if (!s || s < 60) return `${Math.round(s || 0)} 秒`
  const m = Math.floor(s / 60)
  const sec = Math.round(s % 60)
  return `${m} 分 ${sec} 秒`
}
</script>

<style scoped>
.trajectory-stats-card {
  width: 320px;
  /* 2026-06-02: 透明度对齐其它卡片 (player/query 用 0.96) */
  background: rgba(255, 255, 255, 0.96);
  backdrop-filter: var(--lmg-panel-backdrop);
  -webkit-backdrop-filter: var(--lmg-panel-backdrop);
  border: 1px solid var(--lmg-panel-border);
  border-radius: var(--lmg-panel-radius);
  box-shadow: var(--lmg-panel-shadow);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  font-size: 13px;
  color: var(--lmg-text-primary);
}

/* Tabs (跟踪 3 目标) */
.tsc-tabs {
  display: flex;
  gap: 4px;
  padding: 8px;
  border-bottom: 1px solid rgba(15,23,42,0.06);
  overflow-x: auto;
}
.tsc-tab {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 10px;
  border: 1px solid rgba(15,23,42,0.08);
  background: rgba(255,255,255,0.6);
  border-radius: 14px;
  cursor: pointer;
  font-size: 12px;
  white-space: nowrap;
  color: var(--lmg-text-primary);
  transition: background 0.12s, color 0.12s, border-color 0.12s;
}
.tsc-tab:hover { background: var(--lmg-hover-bg); }
.tsc-tab.active {
  background: var(--lmg-accent);
  color: var(--lmg-text-on-accent);
  border-color: var(--lmg-accent);
  box-shadow: none;
}
/* 业务色: tsc-tab-dot 的 background 来自 t.color 内联 style, 不动 */
.tsc-tab-dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }

/* Body */
.tsc-body {
  padding: 12px 16px;
  flex: 1;
  overflow-y: auto;
  font-size: 13px;
}

.row {
  display: flex;
  padding: 8px 0;
  border-bottom: 1px solid rgba(15,23,42,0.04);
}
.row__label {
  width: 80px;
  color: var(--lmg-text-muted);
  font-size: 12px;
  flex-shrink: 0;
}
.row__value {
  flex: 1;
  color: var(--lmg-text-primary);
}

/* 停留点详情折叠 */
.stops { margin-top: 12px; }
.stops summary {
  cursor: pointer;
  color: var(--lmg-text-secondary);
  font-size: 12px;
  padding: 6px 0;
  user-select: none;
}
.stops summary:hover { color: var(--lmg-text-primary); }
.stops-list { list-style: none; margin: 0; padding: 0; }
.stops-item {
  display: flex;
  gap: 8px;
  padding: 4px 0;
  font-size: 12px;
}
.stops-dur {
  color: var(--lmg-status-warning);
  font-weight: 600;
  min-width: 50px;
}
.stops-loc {
  color: var(--lmg-text-secondary);
  font-size: 11px;
}
.stops-loc code {
  font-family: var(--font-mono, monospace);
  font-size: 11px;
}

/* 区域停留 Top */
.row-block {
  flex-direction: column;
  align-items: flex-start;
  gap: 4px;
}
.dwell-list {
  margin: 0;
  padding: 0 0 0 10px;
  font-size: 12px;
  list-style: none;
  width: 100%;
}
.dwell-list li {
  display: flex;
  justify-content: space-between;
  padding: 2px 0;
}
.dwell-name { color: var(--lmg-text-secondary); }
.dwell-time {
  color: var(--lmg-text-muted);
  font-family: var(--font-mono, monospace);
  font-size: 11px;
}

.tsc-empty {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--lmg-text-muted);
  font-size: 13px;
  padding: 24px;
}
</style>

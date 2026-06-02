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
      <div class="tsc-tablist">
        <button v-for="t in tabs" :key="t.id"
                class="tsc-tab"
                :class="{ active: t.id === activeId }"
                @click="$emit('update:activeId', t.id)">
          <span class="tsc-tab-dot" :style="{ background: t.color }"></span>
          {{ t.name }}
        </button>
      </div>
      <button class="tsc-collapse" type="button" @click="$emit('collapse')" title="收起卡片">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <polyline points="9 6 15 12 9 18"/>
        </svg>
      </button>
    </header>

    <div v-if="active" class="tsc-body">
      <!-- 2026-06-02: 指标改 2 列 stat grid, 更紧凑美观 -->
      <div class="tsc-grid">
        <div class="stat"><span class="stat-k">总距离</span><span class="stat-v">{{ fmtDist(active.stats?.total_distance_m) }}</span></div>
        <div class="stat"><span class="stat-k">总时长</span><span class="stat-v">{{ fmtDuration(active.stats?.total_duration_s) }}</span></div>
        <div class="stat"><span class="stat-k">平均速度</span><span class="stat-v">{{ fmtSpeed(active.stats?.avg_speed_mps) }}</span></div>
        <div class="stat"><span class="stat-k">最大速度</span><span class="stat-v">{{ fmtSpeed(active.stats?.max_speed_mps) }}</span></div>
        <div class="stat"><span class="stat-k">停留点</span><span class="stat-v">{{ active.stops?.length || 0 }} 处</span></div>
        <div class="stat" v-if="active.stats?.floor_switches != null"><span class="stat-k">楼层切换</span><span class="stat-v">{{ active.stats.floor_switches }} 次</span></div>
      </div>

      <div class="tsc-section" v-if="areaFloorDwell.length">
        <div class="tsc-section-title">区域停留 Top</div>
        <table class="dwell-table">
          <thead>
            <tr><th class="dt-floor-h">楼层</th><th>开始时间</th><th>结束时间</th><th>停留时间</th></tr>
          </thead>
          <tbody>
            <template v-for="d in areaFloorDwell" :key="d.area_id">
              <tr class="dwell-area-row">
                <td colspan="3" class="dwell-area-name">{{ d.area_name }}</td>
                <td class="dwell-area-dur">{{ fmtDwellDuration(d.duration_s) }}</td>
              </tr>
              <tr v-for="f in d.floors" :key="f.floor_id" class="dwell-floor-row">
                <td class="dt-floor">{{ f.floor_label }}</td>
                <td class="dt-time">{{ fmtClock(f.start_ts) }}</td>
                <td class="dt-time">{{ fmtClock(f.end_ts) }}</td>
                <td class="dt-dur">{{ fmtDwellDuration(f.duration_s) }}</td>
              </tr>
            </template>
          </tbody>
        </table>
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
import { computeAreaFloorDwell } from '../history/trajectoryStats'

const props = defineProps({
  trajectories: { type: Object, default: () => new globalThis.Map() },
  activeId: { type: Number, default: null },
  mode: { type: String, default: 'outdoor' },
})

defineEmits(['update:activeId', 'collapse'])

// 2026-06-02: 区域停留 Top 加楼层维度 (从 active.points 客户端算, 不依赖 mock stats 形状)
const areaFloorDwell = computed(() =>
  active.value?.points ? computeAreaFloorDwell(active.value.points) : []
)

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
// 2026-06-02: 停留列表每层 开始/结束 时刻 (HH:MM:SS)
function fmtClock(ts) {
  if (ts == null) return '--:--:--'
  const d = new Date(ts)
  const p = (n) => String(n).padStart(2, '0')
  return `${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`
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
  align-items: center;
  gap: 6px;
  padding: 8px;
  border-bottom: 1px solid rgba(15,23,42,0.06);
}
/* 2026-06-02: 多对象换行, 不要水平滚动条 */
.tsc-tablist { display: flex; gap: 4px; flex: 1; min-width: 0; flex-wrap: wrap; }
.tsc-collapse {
  flex-shrink: 0; width: 26px; height: 26px; border-radius: 8px;
  border: 1px solid rgba(15,23,42,0.08); background: rgba(255,255,255,0.6);
  color: var(--lmg-text-secondary); cursor: pointer;
  display: inline-flex; align-items: center; justify-content: center; transition: background 0.12s, color 0.12s;
}
.tsc-collapse:hover { background: var(--lmg-hover-bg); color: var(--lmg-accent-strong, #0891b2); }
.tsc-collapse svg { width: 15px; height: 15px; }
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
  padding: 14px 16px;
  flex: 1;
  overflow-y: auto;
  font-size: 13px;
  display: flex; flex-direction: column; gap: 14px;
}
/* 2026-06-02: 指标 2 列卡片 */
.tsc-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.stat {
  display: flex; flex-direction: column; gap: 3px;
  padding: 8px 10px; border-radius: 9px;
  background: rgba(15,23,42,0.03); border: 1px solid rgba(15,23,42,0.05);
}
.stat-k { font-size: 11px; color: var(--lmg-text-muted); }
.stat-v { font-size: 15px; font-weight: 700; color: var(--lmg-text-primary); font-variant-numeric: tabular-nums; }
/* 分区标题 */
.tsc-section-title {
  font-size: 12px; font-weight: 600; color: var(--lmg-text-secondary);
  margin-bottom: 6px; padding-bottom: 4px; border-bottom: 1px solid rgba(15,23,42,0.06);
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
/* 2026-06-02: 区域停留 Top 表格 (每层 开始/结束/停留 三列) */
.dwell-table { width: 100%; border-collapse: collapse; font-size: 11px; }
.dwell-table thead th {
  text-align: right; font-weight: 600; color: var(--lmg-text-muted);
  padding: 2px 4px 6px; white-space: nowrap; border-bottom: 1px solid rgba(15,23,42,0.08);
}
.dwell-table th.dt-floor-h { text-align: left; }
.dwell-area-row td { padding: 7px 4px 3px; }
.dwell-area-name { font-weight: 600; color: var(--lmg-text-secondary); }
.dwell-area-dur { text-align: right; color: var(--lmg-text-muted); font-family: var(--font-mono, monospace); white-space: nowrap; }
.dwell-floor-row td { padding: 4px; line-height: 1.6; }
.dwell-floor-row .dt-floor { color: var(--lmg-text-primary); white-space: nowrap; padding-left: 12px; }
.dwell-floor-row .dt-floor::before { content: '· '; opacity: 0.6; }
.dwell-floor-row .dt-time { text-align: right; color: var(--lmg-text-secondary); font-family: var(--font-mono, monospace); font-variant-numeric: tabular-nums; white-space: nowrap; }
.dwell-floor-row .dt-dur { text-align: right; color: var(--lmg-text-muted); font-family: var(--font-mono, monospace); white-space: nowrap; }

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

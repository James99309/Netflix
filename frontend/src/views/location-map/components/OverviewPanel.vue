<!--
  OverviewPanel.vue — 沉浸式右上概览面板 (Spec §6)
  Sprint 1 (2026-05-28): 替代 OutdoorStatsPanel.vue, 改名以 mode-aware (outdoor + indoor 共用框架).
  S1 仅实现 outdoor 内容 + indoor 占位 (S2 indoor 重构时补 indoor 内容).

  Props:
    mode: 'outdoor' | 'indoor'
    outdoorStats: Object | null    (来自 positionsService.getProjectStats)
    indoorContext: Object | null   (S2 indoor 时填 { areaName, floorLabel, areaStats }, S1 不用)
    live: boolean                  (1Hz SSE 是否健在)

  Emits:
    fly-to-area (areaId)
-->
<template>
  <div class="overview-panel lmg-panel lmg-z-overview" :class="{ collapsed }">
    <header class="ov-head" @click="toggle">
      <span class="ov-head-title">{{ headTitle }}</span>
      <span class="ov-live" :class="{ 'is-live': live }">
        <span class="ov-live-dot"></span>
        <span class="ov-live-text">{{ live ? '1Hz live' : '已断开' }}</span>
      </span>
      <span class="ov-chev">{{ collapsed ? '▼' : '▲' }}</span>
    </header>

    <div v-if="!collapsed" class="ov-body">
      <template v-if="mode === 'outdoor'">
        <div class="ov-overview">
          <div class="ov-cell is-online">
            <div class="ov-num">{{ outdoorStats?.overview?.online ?? '-' }}</div>
            <div class="ov-lbl">在线</div>
          </div>
          <div class="ov-cell is-alarm">
            <div class="ov-num">{{ outdoorStats?.overview?.alarm ?? '-' }}</div>
            <div class="ov-lbl">告警</div>
          </div>
          <div class="ov-cell is-offline">
            <div class="ov-num">{{ outdoorStats?.overview?.offline ?? '-' }}</div>
            <div class="ov-lbl">离线</div>
          </div>
        </div>

        <details v-if="outdoorStats?.areas?.length" open class="ov-section">
          <summary>区域分布 ({{ outdoorStats.areas.length }})</summary>
          <ul class="ov-list">
            <li
              v-for="a in outdoorStats.areas"
              :key="a.area_id"
              class="ov-list-row"
              @click="$emit('fly-to-area', a.area_id)"
            >
              <span class="ov-list-name">{{ a.area_name }}</span>
              <span class="ov-list-cnt">{{ a.device_count }}</span>
              <span v-if="a.alarm_count" class="ov-list-alarm">{{ a.alarm_count }} 告警</span>
              <span class="ov-list-rate">{{ Math.round((a.online_rate ?? 0) * 100) }}%</span>
            </li>
          </ul>
        </details>

        <div v-if="outdoorStats?.timeseries_1h?.length" class="ov-spark">
          <svg viewBox="0 0 100 30" preserveAspectRatio="none">
            <polyline :points="onlinePts" fill="none" stroke="var(--lmg-status-online)" stroke-width="1.2" />
            <polyline :points="alarmPts" fill="none" stroke="var(--lmg-status-alarm)" stroke-width="1.2" />
          </svg>
          <small class="ov-spark-cap">最近 1h</small>
        </div>
      </template>

      <template v-else>
        <!-- S2 indoor 重构时填充, S1 仅占位 -->
        <div class="ov-empty">室内概览将在 Sprint 2 引入</div>
      </template>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'

const props = defineProps({
  mode: { type: String, default: 'outdoor' },
  outdoorStats: { type: Object, default: null },
  indoorContext: { type: Object, default: null },
  live: { type: Boolean, default: true },
})

defineEmits(['fly-to-area'])

const STORAGE_KEY = 'lmg.overview.collapsed'
const collapsed = ref(false)

onMounted(() => {
  try {
    const v = localStorage.getItem(STORAGE_KEY)
    if (v === '1') collapsed.value = true
  } catch (_) {}
})
function toggle() {
  collapsed.value = !collapsed.value
  try { localStorage.setItem(STORAGE_KEY, collapsed.value ? '1' : '0') } catch (_) {}
}

const headTitle = computed(() => {
  if (props.mode === 'outdoor') return '室外概览'
  if (props.indoorContext) {
    return `${props.indoorContext.areaName || ''} · ${props.indoorContext.floorLabel || ''}`
  }
  return '室内概览'
})

function buildPolyPoints(series, key) {
  if (!series || !series.length) return ''
  const max = Math.max(...series.map(p => Number(p[key]) || 0), 1)
  return series.map((p, i) => {
    const x = (i / (series.length - 1 || 1)) * 100
    const y = 30 - ((Number(p[key]) || 0) / max) * 28
    return `${x.toFixed(1)},${y.toFixed(1)}`
  }).join(' ')
}
const onlinePts = computed(() => buildPolyPoints(props.outdoorStats?.timeseries_1h, 'online'))
const alarmPts = computed(() => buildPolyPoints(props.outdoorStats?.timeseries_1h, 'alarm'))
</script>

<style scoped>
.overview-panel {
  position: absolute;
  top: 16px;
  right: 16px;
  width: 280px;
  font-size: 12px;
  color: var(--lmg-text-primary);
  overflow: hidden;
}
/* 2026-05-29: 收起态宽度与展开一致 (280px), 高度精确 40px 跟顶部其他横条对齐 */
.overview-panel.collapsed { height: 40px; }

.ov-head {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 14px;
  cursor: pointer;
  user-select: none;
  border-bottom: 1px solid rgba(0,0,0,0.06);
}
.overview-panel.collapsed .ov-head {
  height: 40px;
  padding: 0 14px;
  border-bottom: 0;
  box-sizing: border-box;
}

.ov-head-title { flex: 1; font-weight: 600; }
.ov-chev { color: var(--lmg-text-muted); font-size: 10px; }

.ov-live {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--lmg-text-muted);
}
.ov-live-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--lmg-text-muted);
}
.ov-live.is-live .ov-live-dot {
  background: var(--lmg-status-online);
  animation: ov-pulse 1.5s infinite;
}
.ov-live.is-live .ov-live-text { color: var(--lmg-status-online); }

@keyframes ov-pulse {
  0%   { box-shadow: 0 0 0 0   rgba(16,185,129,0.5); }
  100% { box-shadow: 0 0 0 6px rgba(16,185,129,0);   }
}

.ov-body { padding: 12px; }

.ov-overview {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
  margin-bottom: 10px;
}
.ov-cell {
  text-align: center;
  padding: 6px 4px;
  border-radius: 8px;
}
.ov-cell.is-online { background: rgba(16,185,129,0.10); color: #047857; }
.ov-cell.is-alarm  { background: rgba(239,68,68,0.10);  color: #b91c1c; }
.ov-cell.is-offline{ background: rgba(107,114,128,0.10); color: #4b5563; }
.ov-num { font-size: 20px; font-weight: 700; }
.ov-lbl { font-size: 11px; opacity: 0.7; }

.ov-section summary {
  cursor: pointer;
  padding: 4px 0;
  color: var(--lmg-text-secondary);
}
.ov-list {
  list-style: none;
  margin: 4px 0 0;
  padding: 0;
  max-height: 180px;
  overflow-y: auto;
}
.ov-list-row {
  display: grid;
  grid-template-columns: 1fr auto auto auto;
  gap: 6px;
  padding: 4px 6px;
  align-items: center;
  cursor: pointer;
  border-radius: 4px;
  font-size: 11px;
}
.ov-list-row:hover { background: var(--lmg-hover-bg); }
.ov-list-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.ov-list-cnt { color: var(--lmg-text-secondary); }
.ov-list-alarm { color: var(--lmg-status-alarm); }
.ov-list-rate { color: var(--lmg-status-online); }

.ov-spark { margin-top: 10px; height: 36px; }
.ov-spark svg { width: 100%; height: 30px; }
.ov-spark-cap { display: block; text-align: right; color: var(--lmg-text-muted); margin-top: 2px; }

.ov-empty { padding: 12px; color: var(--lmg-text-muted); text-align: center; font-size: 11px; }
</style>

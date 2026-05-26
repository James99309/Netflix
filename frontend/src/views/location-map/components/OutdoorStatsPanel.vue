<!--
  OutdoorStatsPanel.vue — 实时定位右上室外浮卡.
  spec §3.6: 概览 (在线/离线/告警) + 区域分布 + 1h sparkline (可选).

  Props:
    stats: {
      overview: { online, offline, alarm },
      areas: Array<{ area_id, area_name, device_count, alarm_count, online_rate, alarm_severity }>,
      timeseries_1h: Array<{ ts, online, alarm }>
    }
    collapsed: boolean (受控)

  Emits:
    update:collapsed
    fly-to-area (area_id)
-->
<template>
  <div class="outdoor-stats-panel" :class="{ collapsed }">
    <header class="head" @click="$emit('update:collapsed', !collapsed)">
      <span class="head__title">室外概览</span>
      <span class="head__chevron">{{ collapsed ? '▼' : '▲' }}</span>
    </header>

    <div v-if="!collapsed" class="body">
      <div class="overview">
        <div class="overview__item is-online">
          <div class="overview__num">{{ stats?.overview?.online ?? '-' }}</div>
          <div class="overview__label">在线</div>
        </div>
        <div class="overview__item is-offline">
          <div class="overview__num">{{ stats?.overview?.offline ?? '-' }}</div>
          <div class="overview__label">离线</div>
        </div>
        <div class="overview__item is-alarm">
          <div class="overview__num">{{ stats?.overview?.alarm ?? '-' }}</div>
          <div class="overview__label">告警</div>
        </div>
      </div>

      <details v-if="stats?.areas?.length" open class="areas">
        <summary>区域分布 ({{ stats.areas.length }})</summary>
        <ul class="areas__list">
          <li
            v-for="a in stats.areas"
            :key="a.area_id"
            class="areas__item"
            @click="$emit('fly-to-area', a.area_id)"
          >
            <span class="areas__name">{{ a.area_name }}</span>
            <span class="areas__count">{{ a.device_count }}</span>
            <span v-if="a.alarm_count" class="areas__alarm">{{ a.alarm_count }} 告警</span>
            <span class="areas__rate">{{ Math.round((a.online_rate ?? 0) * 100) }}%</span>
          </li>
        </ul>
      </details>

      <div v-if="stats?.timeseries_1h?.length" class="sparkline">
        <svg viewBox="0 0 100 30" preserveAspectRatio="none">
          <polyline :points="onlinePts" fill="none" stroke="#10b981" stroke-width="1.2" />
          <polyline :points="alarmPts" fill="none" stroke="#ef4444" stroke-width="1.2" />
        </svg>
        <small class="sparkline__caption">最近 1h</small>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  stats: { type: Object, default: null },
  collapsed: { type: Boolean, default: false },
})

defineEmits(['update:collapsed', 'fly-to-area'])

function buildPolyPoints(series, key) {
  if (!series || !series.length) return ''
  const max = Math.max(...series.map(p => Number(p[key]) || 0), 1)
  return series.map((p, i) => {
    const x = (i / (series.length - 1 || 1)) * 100
    const y = 30 - ((Number(p[key]) || 0) / max) * 28
    return `${x.toFixed(1)},${y.toFixed(1)}`
  }).join(' ')
}

const onlinePts = computed(() => buildPolyPoints(props.stats?.timeseries_1h, 'online'))
const alarmPts = computed(() => buildPolyPoints(props.stats?.timeseries_1h, 'alarm'))
</script>

<style scoped>
.outdoor-stats-panel {
  position: absolute;
  top: 12px;
  right: 12px;
  width: 260px;
  background: rgba(255,255,255,0.95);
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  box-shadow: 0 4px 12px rgba(0,0,0,0.08);
  font-size: 12px;
  z-index: 30;
  overflow: hidden;
}
.outdoor-stats-panel.collapsed { width: 140px; }

.head {
  display: flex;
  justify-content: space-between;
  padding: 8px 12px;
  cursor: pointer;
  border-bottom: 1px solid #f3f4f6;
  user-select: none;
}
.head__title { font-weight: 600; }

.body { padding: 12px; }

.overview {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
  margin-bottom: 12px;
}
.overview__item {
  text-align: center;
  padding: 6px 4px;
  border-radius: 6px;
}
.overview__item.is-online { background: rgba(16,185,129,0.08); color: #047857; }
.overview__item.is-offline { background: rgba(107,114,128,0.08); color: #4b5563; }
.overview__item.is-alarm { background: rgba(239,68,68,0.08); color: #b91c1c; }
.overview__num { font-size: 20px; font-weight: 700; }
.overview__label { font-size: 11px; opacity: 0.7; }

.areas summary { cursor: pointer; padding: 4px 0; color: #6b7280; }
.areas__list { list-style: none; margin: 4px 0 0; padding: 0; max-height: 180px; overflow-y: auto; }
.areas__item {
  display: grid;
  grid-template-columns: 1fr auto auto auto;
  gap: 6px;
  padding: 4px 6px;
  align-items: center;
  cursor: pointer;
  border-radius: 4px;
  font-size: 11px;
}
.areas__item:hover { background: #f9fafb; }
.areas__name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.areas__count { color: #6b7280; }
.areas__alarm { color: #ef4444; }
.areas__rate { color: #10b981; }

.sparkline { margin-top: 12px; height: 36px; }
.sparkline svg { width: 100%; height: 30px; }
.sparkline__caption { display: block; text-align: right; color: #9ca3af; margin-top: 2px; }
</style>

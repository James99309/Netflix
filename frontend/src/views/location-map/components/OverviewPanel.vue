<!--
  OverviewPanel.vue — RTP 定位分布 (2026-05-29 重构).

  Props:
    presence: { ts, overview: {online, offline}, areas: [{ area_id, area_name, online_count, series }] } | null
    live: boolean   1Hz SSE 健康

  Emits:
    fly-to-area (area_id)   仅 area_id != null 时触发
-->
<template>
  <div class="overview-panel lmg-panel lmg-z-overview">
    <header class="ov-head">
      <span class="ov-head-title">定位分布</span>
      <span class="ov-live" :class="{ 'is-live': live }">
        <span class="ov-live-dot"></span>
        <span class="ov-live-text">{{ live ? '1Hz live' : '已断开' }}</span>
      </span>
    </header>

    <div class="ov-body">
      <!-- 顶部 2 大指标: 在线 / 离线 -->
      <div class="ov-overview">
        <div class="ov-cell is-online">
          <div class="ov-num">{{ presence?.overview?.online ?? '-' }}</div>
          <div class="ov-lbl">在线</div>
        </div>
        <div class="ov-cell is-offline">
          <div class="ov-num">{{ presence?.overview?.offline ?? '-' }}</div>
          <div class="ov-lbl">离线</div>
        </div>
      </div>

      <!-- 区域分布: 直显, 不折叠 -->
      <div v-if="presence?.areas?.length" class="ov-section">
        <div class="ov-section-title">区域分布 ({{ presence.areas.length }})</div>
        <ul class="ov-list">
          <li
            v-for="a in presence.areas"
            :key="a.area_id ?? 'outdoor'"
            class="ov-list-row"
            :class="{ 'is-outdoor': a.area_id === null }"
            @click="a.area_id != null && $emit('fly-to-area', a.area_id)"
          >
            <div class="ov-row-left">
              <div class="ov-row-name" :title="a.area_name">{{ a.area_name }}</div>
              <div class="ov-row-count">{{ a.online_count }}<span class="ov-row-count-unit"> 人</span></div>
            </div>
            <div class="ov-row-right">
              <PresenceSparkline :series="a.series" />
            </div>
          </li>
        </ul>
      </div>
      <div v-else class="ov-empty">暂无区域数据</div>
    </div>
  </div>
</template>

<script setup>
import PresenceSparkline from './PresenceSparkline.vue'

defineProps({
  presence: { type: Object, default: null },
  live: { type: Boolean, default: true },
})

defineEmits(['fly-to-area'])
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

.ov-head {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 14px;
  user-select: none;
  border-bottom: 1px solid rgba(0,0,0,0.06);
  height: 40px;
  box-sizing: border-box;
}
.ov-head-title { flex: 1; font-weight: 600; }

.ov-live {
  display: inline-flex; align-items: center; gap: 4px;
  color: var(--lmg-text-muted);
}
.ov-live-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--lmg-text-muted); }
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

/* 顶部 2 列大指标 */
.ov-overview {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 8px;
  margin-bottom: 12px;
}
.ov-cell {
  text-align: center;
  padding: 10px 4px;
  border-radius: 8px;
}
.ov-cell.is-online  { background: rgba(16,185,129,0.10); color: #047857; }
.ov-cell.is-offline { background: rgba(107,114,128,0.10); color: #4b5563; }
.ov-num { font-size: 28px; font-weight: 700; line-height: 1.1; }
.ov-lbl { font-size: 11px; opacity: 0.7; margin-top: 2px; }

.ov-section-title {
  color: var(--lmg-text-secondary);
  font-size: 12px;
  padding: 4px 0 6px;
  font-weight: 500;
}

.ov-list {
  list-style: none;
  margin: 0;
  padding: 0;
  max-height: calc(100vh - 320px);
  overflow-y: auto;
}
.ov-list-row {
  display: grid;
  grid-template-columns: 124px 1fr;
  gap: 10px;
  padding: 8px 6px;
  align-items: center;
  border-radius: 6px;
  cursor: pointer;
  border-bottom: 1px solid rgba(0,0,0,0.04);
}
.ov-list-row:last-child { border-bottom: 0; }
.ov-list-row:hover { background: var(--lmg-hover-bg); }
.ov-list-row.is-outdoor { cursor: default; }
.ov-list-row.is-outdoor:hover { background: transparent; }

.ov-row-left { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.ov-row-name {
  font-size: 13px;
  color: var(--lmg-text-primary);
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.ov-row-count { font-size: 18px; font-weight: 600; line-height: 1.1; }
.ov-row-count-unit { font-size: 11px; color: var(--lmg-text-muted); margin-left: 2px; font-weight: 400; }

.ov-row-right { height: 36px; position: relative; }

.ov-empty { padding: 16px; color: var(--lmg-text-muted); text-align: center; font-size: 11px; }
</style>

<!--
  TrajectoryPlayer.vue — 底部回放控件 dock.
  spec §2.7

  Props:
    startTs:        number(ms)
    endTs:          number(ms)
    currentTs:      number(ms)  受控
    playing:        boolean     受控
    speed:          0.5|1|2|4|8 受控
    indoorSegments: Array<{start_ts, end_ts}>   时间轴灰条 (Sprint 2A 标识 indoor 段)

  Emits:
    update:currentTs   (ts)
    update:playing     (bool)
    update:speed       (speed)
    frame:prev   ()
    frame:next   ()
-->
<template>
  <div class="trajectory-player">
    <button class="tp-play" @click="$emit('update:playing', !playing)" :title="playing ? '暂停' : '播放'">
      <span v-if="!playing">▶</span>
      <span v-else>❚❚</span>
    </button>

    <div class="tp-speeds">
      <button v-for="s in SPEEDS" :key="s"
              class="tp-speed"
              :class="{ active: speed === s }"
              @click="$emit('update:speed', s)">{{ s }}x</button>
    </div>

    <div class="tp-track" ref="trackEl" @click="onTrackClick" @mousemove="onHover" @mouseleave="hoverTs = 0">
      <!-- 时间轴底色 -->
      <div class="tp-track-bg"></div>
      <!-- 已播部分 -->
      <div class="tp-track-played" :style="{ width: progressPct + '%' }"></div>
      <!-- indoor 灰条覆盖 (Sprint 2A) -->
      <div
        v-for="seg in indoorBars"
        :key="seg.key"
        class="tp-track-indoor"
        :style="{ left: seg.leftPct + '%', width: seg.widthPct + '%' }"
        title="indoor 段 (Sprint 2B 渲染)"
      ></div>
      <!-- 播放头 -->
      <div class="tp-track-head" :style="{ left: progressPct + '%' }"></div>
      <!-- hover tooltip -->
      <div v-if="hoverTs" class="tp-hover-tip" :style="{ left: hoverLeftPct + '%' }">{{ fmtTime(hoverTs) }}</div>
    </div>

    <div class="tp-time">{{ fmtTime(currentTs) }} <small>/ {{ fmtTime(endTs) }}</small></div>

    <div class="tp-frame">
      <button class="tp-frame-btn" @click="$emit('frame:prev')" title="上一帧">⋘</button>
      <button class="tp-frame-btn" @click="$emit('frame:next')" title="下一帧">⋙</button>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  startTs: { type: Number, default: 0 },
  endTs: { type: Number, default: 0 },
  currentTs: { type: Number, default: 0 },
  playing: { type: Boolean, default: false },
  speed: { type: Number, default: 1 },
  indoorSegments: { type: Array, default: () => [] },
})

const emit = defineEmits(['update:currentTs', 'update:playing', 'update:speed', 'frame:prev', 'frame:next'])

const SPEEDS = [0.5, 1, 2, 4, 8]
const trackEl = ref(null)
const hoverTs = ref(0)
const hoverLeftPct = ref(0)

const totalSpan = computed(() => Math.max(0, props.endTs - props.startTs))
const progressPct = computed(() => totalSpan.value ? Math.max(0, Math.min(100, ((props.currentTs - props.startTs) / totalSpan.value) * 100)) : 0)

const indoorBars = computed(() => {
  if (!totalSpan.value) return []
  return props.indoorSegments.map((s, i) => {
    const left = ((s.start_ts - props.startTs) / totalSpan.value) * 100
    const width = ((s.end_ts - s.start_ts) / totalSpan.value) * 100
    return { key: `${s.start_ts}-${i}`, leftPct: Math.max(0, left), widthPct: Math.min(100 - left, width) }
  })
})

function onTrackClick(e) {
  if (!trackEl.value || !totalSpan.value) return
  const rect = trackEl.value.getBoundingClientRect()
  const r = (e.clientX - rect.left) / rect.width
  const ts = props.startTs + r * totalSpan.value
  emit('update:currentTs', ts)
}

function onHover(e) {
  if (!trackEl.value || !totalSpan.value) return
  const rect = trackEl.value.getBoundingClientRect()
  const r = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width))
  hoverTs.value = props.startTs + r * totalSpan.value
  hoverLeftPct.value = r * 100
}

function fmtTime(ts) {
  if (!ts) return '--:--:--'
  const d = new Date(ts)
  const h = String(d.getHours()).padStart(2, '0')
  const m = String(d.getMinutes()).padStart(2, '0')
  const s = String(d.getSeconds()).padStart(2, '0')
  return `${h}:${m}:${s}`
}
</script>

<style scoped>
.trajectory-player {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  /* HT-S4.3 (2026-05-28): 0.96 不透明 — 时间轴信息核心, 跟 tooltip 同优先级要求高可读 */
  background: rgba(255, 255, 255, 0.96);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  border: 1px solid var(--lmg-panel-border);
  border-radius: var(--lmg-panel-radius);
  box-shadow: var(--lmg-panel-shadow);
  font-size: 12px;
  color: var(--lmg-text-primary);
}

/* 播放按钮 */
.tp-play {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  border: 0;
  background: var(--lmg-accent);
  color: var(--lmg-text-on-accent);
  cursor: pointer;
  font-size: 14px;
  flex-shrink: 0;
  transition: background 0.15s;
}
.tp-play:hover { background: var(--lmg-accent-strong); }

/* 速度切换 */
.tp-speeds {
  display: inline-flex;
  gap: 2px;
  background: var(--lmg-hover-bg);
  border-radius: 4px;
  padding: 2px;
}
.tp-speed {
  padding: 4px 8px;
  border: 0;
  background: transparent;
  cursor: pointer;
  font-size: 11px;
  color: var(--lmg-text-secondary);
  border-radius: 3px;
}
.tp-speed:hover { color: var(--lmg-text-primary); }
.tp-speed.active {
  background: #fff;
  color: var(--lmg-accent-strong);
  font-weight: 600;
  box-shadow: 0 1px 2px rgba(0,0,0,0.06);
}

/* 时间轴 */
.tp-track {
  flex: 1;
  height: 22px;
  position: relative;
  cursor: pointer;
  display: flex;
  align-items: center;
}
.tp-track-bg {
  position: absolute;
  left: 0;
  right: 0;
  top: 50%;
  transform: translateY(-50%);
  height: 6px;
  background: rgba(15,23,42,0.08);
  border-radius: 3px;
}
.tp-track-played {
  position: absolute;
  left: 0;
  top: 50%;
  transform: translateY(-50%);
  height: 6px;
  background: var(--lmg-accent);
  border-radius: 3px;
  transition: width 0.05s linear;
}
/* indoor 段灰条 (业务标记, 用 muted text 色) */
.tp-track-indoor {
  position: absolute;
  top: 50%;
  transform: translateY(-50%);
  height: 6px;
  background: repeating-linear-gradient(45deg, var(--lmg-text-muted), var(--lmg-text-muted) 3px, rgba(15,23,42,0.08) 3px, rgba(15,23,42,0.08) 6px);
  border-radius: 3px;
  opacity: 0.7;
}
.tp-track-head {
  position: absolute;
  top: 50%;
  transform: translate(-50%, -50%);
  width: 14px;
  height: 14px;
  border-radius: 50%;
  background: var(--lmg-accent);
  border: 2px solid #fff;
  box-shadow: 0 0 0 1px var(--lmg-accent);
}
.tp-hover-tip {
  position: absolute;
  bottom: 24px;
  transform: translateX(-50%);
  padding: 2px 6px;
  background: rgba(15,23,42,0.9);
  color: #fff;
  font-size: 10px;
  border-radius: 3px;
  pointer-events: none;
  white-space: nowrap;
}

/* 时间显示 */
.tp-time {
  font-family: var(--font-mono, monospace);
  color: var(--lmg-text-primary);
  font-size: 13px;
  min-width: 90px;
}
.tp-time small {
  color: var(--lmg-text-muted);
  font-size: 11px;
}

/* 逐帧按钮 */
.tp-frame {
  display: inline-flex;
  gap: 2px;
}
.tp-frame-btn {
  width: 28px;
  height: 28px;
  border: 1px solid rgba(15,23,42,0.08);
  background: rgba(255,255,255,0.6);
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  color: var(--lmg-text-primary);
  transition: background 0.12s, color 0.12s;
}
.tp-frame-btn:hover {
  background: var(--lmg-hover-bg);
  color: var(--lmg-accent-strong);
}
</style>

<!--
  PresenceSparkline.vue — RTP 定位分布: 区域行右侧的最近 1h 在线人数 sparkline.

  Props:
    series: Array<{ ts: ISO string, online: number }>   旧→新, 通常 12 点 / 5min 间隔

  行为:
    - 0~1 点: 显示 "暂无趋势" 灰字
    - >=2 点: 绘平滑曲线 (quadratic midpoint smoothing) + 半透明渐变填充
    - mousemove: 高亮最近点 + 浮层 tooltip (相对时间 + N 人)
-->
<template>
  <div class="psl" ref="rootEl">
    <template v-if="!series || series.length < 2">
      <div class="psl-empty">暂无趋势</div>
    </template>
    <template v-else>
      <svg
        class="psl-svg"
        viewBox="0 0 100 30"
        preserveAspectRatio="none"
        @mousemove="onMove"
        @mouseleave="onLeave"
      >
        <defs>
          <linearGradient id="psl-grad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%"   stop-color="#06b6d4" stop-opacity="0.30" />
            <stop offset="100%" stop-color="#06b6d4" stop-opacity="0.00" />
          </linearGradient>
        </defs>
        <path :d="fillPath" fill="url(#psl-grad)" stroke="none" />
        <path :d="linePath" fill="none" stroke="#06b6d4" stroke-width="1.4" stroke-linejoin="round" stroke-linecap="round" />
        <line v-if="hover" :x1="hover.x" :x2="hover.x" y1="0" y2="30" stroke="#06b6d4" stroke-width="0.5" stroke-dasharray="2,2" opacity="0.4" />
        <circle v-if="hover" :cx="hover.x" :cy="hover.y" r="1.6" fill="#06b6d4" />
      </svg>
      <div v-if="hover" class="psl-tip">{{ hover.label }}</div>
    </template>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'

const props = defineProps({
  series: { type: Array, default: () => [] },
})

const rootEl = ref(null)
const hover = ref(null)

// 数学: 把 series 映射到 viewBox 100x30
const pts = computed(() => {
  if (!props.series || props.series.length === 0) return []
  const max = Math.max(1, ...props.series.map(p => Number(p.online) || 0))
  const n = props.series.length
  return props.series.map((p, i) => ({
    x: (i / (n - 1 || 1)) * 100,
    y: 30 - ((Number(p.online) || 0) / max) * 26 - 2, // 留 2 上下边距
    raw: p,
  }))
})

// 平滑 path (quadratic midpoint smoothing), 避免引入 d3
const linePath = computed(() => {
  const a = pts.value
  if (a.length < 2) return ''
  let d = `M ${a[0].x.toFixed(2)} ${a[0].y.toFixed(2)}`
  for (let i = 1; i < a.length; i++) {
    const prev = a[i - 1]
    const cur = a[i]
    const mx = (prev.x + cur.x) / 2
    d += ` Q ${mx.toFixed(2)} ${prev.y.toFixed(2)} ${cur.x.toFixed(2)} ${cur.y.toFixed(2)}`
  }
  return d
})

const fillPath = computed(() => {
  const a = pts.value
  if (a.length < 2) return ''
  return `${linePath.value} L ${a[a.length - 1].x.toFixed(2)} 30 L ${a[0].x.toFixed(2)} 30 Z`
})

function relativeTime(iso) {
  const now = Date.now()
  const t = new Date(iso).getTime()
  const diffMin = Math.round((now - t) / 60_000)
  if (diffMin < 1) return '刚刚'
  if (diffMin < 60) return `${diffMin} 分钟前`
  const hr = Math.round(diffMin / 60)
  return `${hr} 小时前`
}

function onMove(ev) {
  const a = pts.value
  if (a.length === 0) return
  const svgRect = ev.currentTarget.getBoundingClientRect()
  const xRatio = (ev.clientX - svgRect.left) / svgRect.width
  const xV = Math.max(0, Math.min(100, xRatio * 100))
  // nearest
  let nearest = a[0]
  let minD = Math.abs(a[0].x - xV)
  for (const p of a) {
    const d = Math.abs(p.x - xV)
    if (d < minD) { minD = d; nearest = p }
  }
  hover.value = {
    x: nearest.x,
    y: nearest.y,
    label: `${relativeTime(nearest.raw.ts)} · ${nearest.raw.online} 人`,
  }
}

function onLeave() {
  hover.value = null
}
</script>

<style scoped>
.psl { position: relative; width: 100%; height: 100%; min-height: 30px; }
.psl-svg { width: 100%; height: 100%; display: block; cursor: crosshair; }
.psl-empty {
  width: 100%; height: 100%;
  display: flex; align-items: center; justify-content: center;
  color: var(--lmg-text-muted); font-size: 10px;
  font-style: italic;
}
.psl-tip {
  position: absolute;
  top: -22px;
  right: 0;
  background: rgba(15,23,42,0.92);
  color: #fff;
  font-size: 11px;
  padding: 3px 7px;
  border-radius: 4px;
  pointer-events: none;
  white-space: nowrap;
  z-index: 5;
}
</style>

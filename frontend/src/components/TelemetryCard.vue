<!--
  TelemetryCard.vue (Sprint S4-3, 2026-05-23 — SSE 推送被动版)
  设备中心 / 实时看板 单卡

  数据流: 父组件 useTelemetryStream 维持单条 SSE, 每秒分发 tick prop
         本卡 watch tick → 推 buffer (60 点滑窗) → 折线/数字更新

  Props:
    card: { id, device_id, metric, display_mode }
    deviceName: String
    metricOptions: Array<{ param_code, param_name, unit }>
    tick: { d, m, v, color, stale } | null   父组件按 SSE 帧分发
  Emits:
    close
    change-metric(metric)
    change-mode(mode)
-->
<template>
  <div class="tcard" @click="onCardClick">
    <div class="tcard-head">
      <span class="dev-name" :title="deviceName">{{ deviceName || `#${card.device_id}` }}</span>
      <span v-if="latestStale" class="stale-badge" title="数据延迟 (后端 hold 补出, 非新点)">⚠</span>
      <Maximize2 :size="13" class="btn-expand" title="放大查看" @click.stop="$emit('expand')" />
      <X :size="14" class="btn-close" title="移除卡片" @click.stop="$emit('close')" />
    </div>
    <div class="tcard-controls">
      <select class="ctl-sel"
              :value="card.metric"
              @change="$emit('change-metric', $event.target.value)"
              :title="currentMetric?.param_name || card.metric">
        <option v-for="m in metricOptions" :key="m.param_code" :value="m.param_code">
          {{ m.param_name || m.param_code }}
        </option>
        <option v-if="!metricOptionHas(card.metric)" :value="card.metric">
          {{ card.metric }}（未找到）
        </option>
      </select>
      <select class="ctl-sel"
              :value="card.display_mode"
              @change="$emit('change-mode', $event.target.value)"
              title="显示模式">
        <option value="current">当前值</option>
        <option value="avg">平均</option>
        <option value="max">最大</option>
        <option value="min">最小</option>
      </select>
    </div>
    <div class="tcard-value" :style="{ color: valueColor }">
      <span class="num">{{ displayValue }}</span>
      <span class="unit">{{ unit }}</span>
    </div>
    <div class="tcard-chart-wrap">
      <VChart v-if="chartOption" class="tcard-chart" :option="chartOption" autoresize />
      <div v-else class="tcard-placeholder">等待数据…</div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { X, Maximize2 } from 'lucide-vue-next'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart } from 'echarts/charts'
import { GridComponent } from 'echarts/components'
import VChart from 'vue-echarts'

use([CanvasRenderer, LineChart, GridComponent])

const props = defineProps({
  card: { type: Object, required: true },
  deviceName: { type: String, default: '' },
  metricOptions: { type: Array, default: () => [] },
  tick: { type: Object, default: null },   // SSE 帧 item: {d, m, v, color, stale}
})
const emit = defineEmits(['close', 'change-metric', 'change-mode', 'expand'])

function onCardClick(e) {
  // 仅响应卡片空白区点击, 控件 (select 等) 不触发
  if (e.target.closest('select, button, .btn-close, .btn-expand')) return
  emit('expand')
}

const BUFFER_LEN = 60   // 1Hz × 60s

const buffer = ref([])   // [{ ts, v, color, stale }]

const currentMetric = computed(() =>
  props.metricOptions.find(m => m.param_code === props.card.metric) || null)
const unit = computed(() => currentMetric.value?.unit || '')

function metricOptionHas(code) {
  return props.metricOptions.some(m => m.param_code === code)
}

const displayValue = computed(() => {
  if (!buffer.value.length) return '—'
  const vs = buffer.value.map(p => p.v).filter(v => typeof v === 'number' && !isNaN(v))
  if (!vs.length) return '—'
  let v
  switch (props.card.display_mode) {
    case 'avg': v = vs.reduce((a, b) => a + b, 0) / vs.length; break
    case 'max': v = Math.max(...vs); break
    case 'min': v = Math.min(...vs); break
    default:    v = vs[vs.length - 1]
  }
  return Number(v).toFixed(2)
})

const valueColor = computed(() => {
  const last = buffer.value[buffer.value.length - 1]
  if (!last) return 'var(--text, #111827)'
  return ({
    green: '#10b981',
    yellow: '#f59e0b',
    red: '#ef4444',
  })[last.color] || 'var(--text, #111827)'
})

const latestStale = computed(() => buffer.value[buffer.value.length - 1]?.stale)

const chartOption = computed(() => {
  if (!buffer.value.length) return null
  return {
    xAxis: { type: 'category', show: false, data: buffer.value.map(() => '') },
    yAxis: { type: 'value', show: false, scale: true },
    grid: { left: 4, right: 4, top: 4, bottom: 4 },
    series: [{
      type: 'line',
      smooth: true,
      showSymbol: false,
      sampling: 'lttb',
      lineStyle: { width: 1.5, color: '#3b82f6' },
      // 用 itemStyle 数组按点上色 (stale=true 用淡色, fresh 深色)
      data: buffer.value.map(p => ({
        value: p.v,
        itemStyle: { color: p.stale ? '#cbd5e1' : '#3b82f6' },
      })),
      areaStyle: { opacity: 0.12, color: '#3b82f6', origin: 'start' },  // origin:'start' 防负值反向填充
    }],
  }
})

// 接收 SSE 帧 → 推 buffer
watch(() => props.tick, (t) => {
  if (!t || typeof t.v !== 'number') return
  // 只接受属于本卡的 tick (父分发时已按 key 路由, 这里防御性再校验一次)
  if (t.d !== props.card.device_id || t.m !== props.card.metric) return
  buffer.value.push({
    ts: Date.now(),
    v: t.v,
    color: t.color,
    stale: !!t.stale,
  })
  if (buffer.value.length > BUFFER_LEN) buffer.value.shift()
}, { deep: false })

// 切指标 → 清空 buffer (新 metric 数据从下一帧开始)
watch(() => props.card.metric, () => {
  buffer.value = []
})
</script>

<style scoped>
.tcard {
  background: var(--card-bg, #fff);
  border: 1px solid var(--border, #e5e7eb);
  border-radius: 8px;
  padding: 10px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-height: 180px;
  transition: transform 0.1s, box-shadow 0.1s;
}
.tcard:hover {
  transform: translateY(-1px);
  box-shadow: 0 2px 8px rgba(0,0,0,0.06);
}
.tcard-head { display: flex; justify-content: space-between; align-items: center; min-height: 18px; }
.dev-name {
  font-size: 13px; font-weight: 600; color: var(--text, #111827);
  flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.btn-close, .btn-expand {
  cursor: pointer; color: var(--text-muted, #9ca3af);
  flex-shrink: 0; margin-left: 4px;
}
.btn-close:hover { color: #ef4444; }
.btn-expand:hover { color: var(--primary, #3b82f6); }
.stale-badge {
  font-size: 12px; color: #f59e0b;
  margin-left: 4px; cursor: help;
}
.tcard { cursor: pointer; }

.tcard-controls { display: flex; gap: 4px; }
.ctl-sel {
  font-size: 11px; padding: 2px 4px;
  border: 1px solid var(--border, #e5e7eb);
  border-radius: 3px;
  background: var(--card-bg, #fff);
  flex: 1; min-width: 0;
  cursor: pointer;
}

.tcard-value {
  font-size: 22px; font-weight: 700;
  text-align: center; padding: 4px 0;
  line-height: 1.1;
  color: var(--text, #111827);
}
.tcard-value .num { font-variant-numeric: tabular-nums; }
.tcard-value .unit { font-size: 11px; color: var(--text-muted, #6b7280); margin-left: 4px; font-weight: 500; }

.tcard-chart-wrap { flex: 1; min-height: 60px; position: relative; }
.tcard-chart { width: 100%; height: 100%; }
.tcard-placeholder {
  position: absolute; inset: 0; display: flex;
  align-items: center; justify-content: center;
  color: var(--text-muted, #9ca3af); font-size: 11px;
}
</style>

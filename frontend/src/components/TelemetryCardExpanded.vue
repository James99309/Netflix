<!--
  TelemetryCardExpanded.vue (Sprint S5-1, 2026-05-23)
  设备中心 / 实时看板 — 卡片放大态弹窗

  功能:
    - 时间预设: 5m / 15m / 1h / 6h / 24h / 自定义
    - 切换指标 (复用 metricOptions)
    - 鼠标水平拖选 → zoom 到所选时段, 面包屑回退栈
    - 底部 4 值同时显示 (当前 / 平均 / 最大 / 最小)
  数据源:
    GET /api/devices/<id>/telemetry/history?metric=&hours=...&agg=auto

  Props:
    visible: Boolean
    deviceId: Number
    deviceName: String
    metric: String          (当前指标 code)
    metricOptions: Array
  Emits:
    close
    change-metric(metric)   父组件同步更新 card.metric
-->
<template>
  <Teleport to="body">
    <Transition name="fade">
      <div v-if="visible" class="exp-mask" @click.self="$emit('close')" />
    </Transition>
    <Transition name="zoom">
      <div v-if="visible" class="exp-body" role="dialog">
        <header class="exp-head">
          <div class="exp-title">
            <Maximize2 :size="16" />
            <span class="dev">{{ deviceName || `#${deviceId}` }}</span>
            <span class="sep">·</span>
            <select class="metric-sel"
                    :value="metric"
                    @change="onChangeMetric($event.target.value)">
              <option v-for="m in metricOptions" :key="m.param_code" :value="m.param_code">
                {{ m.param_name || m.param_code }}{{ m.unit ? ` (${m.unit})` : '' }}
              </option>
            </select>
          </div>
          <button class="btn-close" @click="$emit('close')" aria-label="关闭">
            <X :size="18" />
          </button>
        </header>

        <div class="exp-controls">
          <div class="time-preset">
            <button v-for="p in presets" :key="p.label"
                    class="preset-btn"
                    :class="{ active: !customRange && currentPreset?.label === p.label && !breadDeep }"
                    @click="selectPreset(p)">{{ p.label }}</button>
            <button class="preset-btn"
                    :class="{ active: customPickerOpen || customRange }"
                    @click="customPickerOpen = !customPickerOpen"
                    title="自定义时间段">
              <Calendar :size="12" /> 自定义
            </button>
          </div>

          <!-- 自定义时间段 popover -->
          <div v-if="customPickerOpen" class="custom-picker">
            <label>开始
              <input type="datetime-local" v-model="customFromInput" />
            </label>
            <label>结束
              <input type="datetime-local" v-model="customToInput" />
            </label>
            <button class="btn-quick" @click="setQuickRange(1)">近1天</button>
            <button class="btn-quick" @click="setQuickRange(7)">近7天</button>
            <button class="btn-apply" :disabled="!customApplicable" @click="applyCustom">应用</button>
            <button class="btn-ghost" @click="customPickerOpen = false">取消</button>
            <span v-if="customError" class="custom-err">{{ customError }}</span>
          </div>

          <div class="bread-trail" v-if="breadTrail.length > 1">
            <span class="trail-label">下钻:</span>
            <template v-for="(b, i) in breadTrail" :key="i">
              <span class="trail-item"
                    :class="{ active: i === breadTrail.length - 1 }"
                    @click="popToBread(i)">{{ b.label }}</span>
              <span v-if="i < breadTrail.length - 1" class="trail-arrow">▸</span>
            </template>
          </div>
        </div>

        <div class="exp-chart-wrap" v-if="!loading && points.length">
          <VChart class="exp-chart"
                  :option="chartOption"
                  autoresize
                  @datazoom="onZoom" />
        </div>
        <div v-else-if="loading" class="exp-tip">加载中…</div>
        <div v-else class="exp-tip">该时段无数据</div>

        <div class="exp-stats">
          <div class="stat">
            <span class="stat-lbl">当前</span>
            <b class="stat-val">{{ format(stats.current) }}<span class="stat-unit">{{ currentUnit }}</span></b>
          </div>
          <div class="stat">
            <span class="stat-lbl">平均</span>
            <b class="stat-val">{{ format(stats.avg) }}<span class="stat-unit">{{ currentUnit }}</span></b>
          </div>
          <div class="stat">
            <span class="stat-lbl">最大</span>
            <b class="stat-val stat-max">{{ format(stats.max) }}<span class="stat-unit">{{ currentUnit }}</span></b>
          </div>
          <div class="stat">
            <span class="stat-lbl">最小</span>
            <b class="stat-val stat-min">{{ format(stats.min) }}<span class="stat-unit">{{ currentUnit }}</span></b>
          </div>
          <div class="stat stat-meta">
            <span class="stat-lbl">采样</span>
            <b class="stat-val small">{{ points.length }} 点 · agg={{ currentAgg }}</b>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { Maximize2, X, Calendar } from 'lucide-vue-next'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, DataZoomComponent, ToolboxComponent, MarkLineComponent } from 'echarts/components'
import VChart from 'vue-echarts'
import { api } from '../api'

use([CanvasRenderer, LineChart, GridComponent, TooltipComponent, DataZoomComponent, ToolboxComponent, MarkLineComponent])

const props = defineProps({
  visible: { type: Boolean, default: false },
  deviceId: { type: Number, default: null },
  deviceName: { type: String, default: '' },
  metric: { type: String, default: '' },
  metricOptions: { type: Array, default: () => [] },
})
const emit = defineEmits(['close', 'change-metric'])

const presets = [
  { label: '5m',  hours: 5 / 60 },
  { label: '15m', hours: 15 / 60 },
  { label: '1h',  hours: 1 },
  { label: '6h',  hours: 6 },
  { label: '24h', hours: 24 },
]

const currentPreset = ref(presets[2])   // 默认 1h
const breadTrail = ref([{ label: '1h', from: null, to: null, hours: 1 }])
const customRange = ref(null)            // {from: Date, to: Date} 一旦应用 != null
const points = ref([])                   // [{ts: number(ms), value}]
const loading = ref(false)
const currentAgg = ref('1m')
const thresholds = ref(null)

// 自定义时间段选择器
const customPickerOpen = ref(false)
const customFromInput = ref('')          // 'YYYY-MM-DDTHH:mm' (datetime-local 格式)
const customToInput = ref('')
const customError = ref('')

const customApplicable = computed(() => {
  if (!customFromInput.value || !customToInput.value) return false
  const f = new Date(customFromInput.value).getTime()
  const t = new Date(customToInput.value).getTime()
  return !isNaN(f) && !isNaN(t) && t > f
})

const breadDeep = computed(() => breadTrail.value.length > 1)
const currentUnit = computed(() => {
  const m = props.metricOptions.find(x => x.param_code === props.metric)
  return m?.unit || ''
})

function _aggForHours(h) {
  return h > 6 ? '1h' : '1m'
}

function format(v) {
  if (v == null || isNaN(v)) return '—'
  return Number(v).toFixed(2)
}

const stats = computed(() => {
  if (!points.value.length) return {}
  const vs = points.value.map(p => p.value).filter(v => typeof v === 'number' && !isNaN(v))
  if (!vs.length) return {}
  return {
    current: vs[vs.length - 1],
    avg: vs.reduce((a, b) => a + b, 0) / vs.length,
    max: Math.max(...vs),
    min: Math.min(...vs),
  }
})

const chartOption = computed(() => {
  if (!points.value.length) return null
  const data = points.value.map(p => [p.ts, p.value])
  const series = [{
    type: 'line',
    smooth: true,
    showSymbol: false,
    sampling: 'lttb',
    lineStyle: { width: 1.8, color: '#3b82f6' },
    itemStyle: { color: '#3b82f6' },
    areaStyle: { opacity: 0.15, color: '#3b82f6', origin: 'start' },  // origin:'start' 防负值反向填充
    data,
  }]
  // 阈值线 markLine (如果有 thresholds)
  if (thresholds.value) {
    const mls = []
    const t = thresholds.value
    if (t.greenMax != null && t.yellowMin != null) {
      mls.push({ yAxis: t.greenMax, lineStyle: { color: '#10b981', type: 'dashed', width: 1 }, label: { formatter: 'green', position: 'end', fontSize: 10 } })
    }
    if (t.yellowMax != null) {
      mls.push({ yAxis: t.yellowMax, lineStyle: { color: '#f59e0b', type: 'dashed', width: 1 }, label: { formatter: 'yellow', position: 'end', fontSize: 10 } })
    }
    if (mls.length) {
      series[0].markLine = { silent: true, symbol: 'none', data: mls }
    }
  }
  return {
    tooltip: {
      trigger: 'axis',
      formatter: (ps) => {
        const p = ps[0]
        const t = new Date(p.value[0])
        return `${t.toLocaleString('zh-CN', { hour12: false })}<br/><b>${format(p.value[1])}</b> ${currentUnit.value}`
      },
    },
    xAxis: { type: 'time' },
    yAxis: { type: 'value', scale: true },
    grid: { left: 56, right: 30, top: 20, bottom: 56 },
    dataZoom: [
      { type: 'inside', xAxisIndex: 0 },
      { type: 'slider', xAxisIndex: 0, height: 24, bottom: 18 },
    ],
    toolbox: {
      right: 0, top: 0,
      feature: { dataZoom: { yAxisIndex: 'none', title: { zoom: '框选缩放', back: '还原' } } },
    },
    series,
  }
})

async function loadHistory(opts = {}) {
  if (!props.deviceId || !props.metric) return
  loading.value = true
  try {
    const params = new URLSearchParams({ metric: props.metric })
    if (opts.from != null && opts.to != null) {
      // 后端支持 from/to ISO (S5-fix 2026-05-23)
      const toIso = (v) => (v instanceof Date ? v : new Date(v)).toISOString()
      params.set('from', toIso(opts.from))
      params.set('to', toIso(opts.to))
    } else {
      const h = opts.hours ?? currentPreset.value.hours
      params.set('hours', String(Math.max(1, Math.ceil(h))))
    }
    const r = await api.get(`/api/devices/${props.deviceId}/telemetry/history?${params.toString()}`)
    thresholds.value = r.thresholds || null
    currentAgg.value = r.agg || '1m'
    points.value = (r.series || []).map(([ts, v]) => ({ ts: new Date(ts).getTime(), value: v }))
  } catch (e) {
    console.error('[ExpandedCard] history load failed', e)
    points.value = []
  } finally {
    loading.value = false
  }
}

function _localFmt(d) {
  // Date -> 'YYYY-MM-DDTHH:mm' (datetime-local 兼容, 不含时区)
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
}

function setQuickRange(days) {
  const to = new Date()
  const from = new Date(to.getTime() - days * 86400 * 1000)
  customFromInput.value = _localFmt(from)
  customToInput.value = _localFmt(to)
}

function applyCustom() {
  customError.value = ''
  const from = new Date(customFromInput.value)
  const to = new Date(customToInput.value)
  if (isNaN(from.getTime()) || isNaN(to.getTime())) {
    customError.value = '时间格式不正确'; return
  }
  if (to <= from) {
    customError.value = '结束必须晚于开始'; return
  }
  if ((to - from) > 30 * 86400 * 1000) {
    customError.value = '区间不能超过 30 天'; return
  }
  customRange.value = { from, to }
  const label = `${customFromInput.value.slice(5, 16)} ~ ${customToInput.value.slice(5, 16)}`
  breadTrail.value = [{ label, from: from.getTime(), to: to.getTime() }]
  customPickerOpen.value = false
  loadHistory({ from, to })
}

function selectPreset(p) {
  currentPreset.value = p
  customRange.value = null
  customPickerOpen.value = false
  breadTrail.value = [{ label: p.label, from: null, to: null, hours: p.hours }]
  loadHistory({ hours: p.hours })
}

function onChangeMetric(m) {
  emit('change-metric', m)
  // 重置面包屑到当前 preset
  breadTrail.value = [{ label: currentPreset.value.label, from: null, to: null, hours: currentPreset.value.hours }]
}

function onZoom(e) {
  // ECharts datazoom event: 拿到 startValue/endValue (time axis 是 ms)
  const b = (e.batch && e.batch[0]) || e
  const startValue = b.startValue
  const endValue = b.endValue
  if (startValue == null || endValue == null) return
  // 防御: 过窄不进栈
  if (endValue - startValue < 5000) return
  // 跟当前已展示范围比较, 若几乎一致则不进栈
  if (!points.value.length) return
  const fullStart = points.value[0].ts
  const fullEnd = points.value[points.value.length - 1].ts
  if (Math.abs(startValue - fullStart) < 5000 && Math.abs(endValue - fullEnd) < 5000) return

  const fmt = (ms) => {
    const d = new Date(ms)
    return d.toLocaleString('zh-CN', { hour12: false }).slice(5, 16)
  }
  const label = `${fmt(startValue)} ~ ${fmt(endValue)}`
  breadTrail.value.push({ label, from: startValue, to: endValue, hours: (endValue - startValue) / 3600 / 1000 })
  loadHistory({ from: startValue, to: endValue })
}

function popToBread(i) {
  if (i === breadTrail.value.length - 1) return  // 点的就是当前层 - 不动
  breadTrail.value = breadTrail.value.slice(0, i + 1)
  const b = breadTrail.value[i]
  if (b.from != null && b.to != null) {
    loadHistory({ from: b.from, to: b.to })
  } else {
    loadHistory({ hours: b.hours })
  }
}

// 打开 / 切设备 / 切指标 → 重新加载
watch([() => props.visible, () => props.deviceId, () => props.metric], ([v]) => {
  if (v) loadHistory()
})
</script>

<style scoped>
.exp-mask {
  position: fixed; inset: 0;
  background: rgba(0, 0, 0, 0.55);
  z-index: 100;
}
.exp-body {
  position: fixed;
  top: 50%; left: 50%;
  transform: translate(-50%, -50%);
  width: 90vw; max-width: 1400px;
  height: 80vh; max-height: 880px;
  background: var(--card-bg, #fff);
  border-radius: 10px;
  display: flex; flex-direction: column;
  z-index: 101;
  overflow: hidden;
  box-shadow: 0 12px 48px rgba(0, 0, 0, 0.3);
}

.exp-head {
  padding: 12px 16px;
  border-bottom: 1px solid var(--border, #e5e7eb);
  display: flex; justify-content: space-between; align-items: center;
  flex-shrink: 0;
}
.exp-title {
  display: flex; align-items: center; gap: 8px;
  font-size: 14px; font-weight: 600;
}
.exp-title .dev { color: var(--text, #111827); }
.exp-title .sep { color: var(--text-muted, #9ca3af); margin: 0 4px; }
.metric-sel {
  padding: 4px 10px;
  border: 1px solid var(--border, #e5e7eb);
  border-radius: 4px;
  background: var(--card-bg, #fff);
  font-size: 13px; font-weight: 600; cursor: pointer;
}
.btn-close {
  border: none; background: transparent; cursor: pointer;
  color: var(--text-muted, #6b7280); padding: 4px; border-radius: 4px;
}
.btn-close:hover { background: var(--bg-hover, #f3f4f6); color: var(--text, #111827); }

.exp-controls {
  padding: 8px 16px;
  border-bottom: 1px solid var(--border, #e5e7eb);
  display: flex; gap: 16px; align-items: center;
  flex-shrink: 0;
}
.time-preset { display: flex; gap: 4px; }
.preset-btn {
  padding: 4px 12px; border: 1px solid var(--border, #e5e7eb);
  background: var(--card-bg, #fff); border-radius: 4px; cursor: pointer;
  font-size: 12px; color: var(--text, #111827);
}
.preset-btn:hover:not(.active) { background: var(--bg-hover, #f3f4f6); }
.preset-btn.active {
  background: var(--primary, #3b82f6);
  color: white; border-color: var(--primary, #3b82f6);
}

.custom-picker {
  display: flex; gap: 8px; align-items: center; flex-wrap: wrap;
  padding: 8px 12px;
  background: var(--bg-hover, #f9fafb);
  border: 1px solid var(--border, #e5e7eb);
  border-radius: 6px;
  margin-left: 8px;
  font-size: 12px;
}
.custom-picker label {
  display: inline-flex; align-items: center; gap: 4px;
  color: var(--text-muted, #6b7280);
}
.custom-picker input[type="datetime-local"] {
  padding: 3px 6px;
  border: 1px solid var(--border, #d1d5db);
  border-radius: 3px;
  background: var(--card-bg, #fff);
  font-size: 12px;
}
.custom-picker .btn-quick {
  padding: 3px 8px;
  border: 1px solid var(--border, #d1d5db);
  background: var(--card-bg, #fff);
  border-radius: 3px;
  cursor: pointer;
  font-size: 11px;
  color: var(--text-muted, #6b7280);
}
.custom-picker .btn-quick:hover { background: var(--bg-hover, #f3f4f6); }
.custom-picker .btn-apply {
  padding: 3px 10px;
  background: var(--primary, #3b82f6);
  color: white; border: none; border-radius: 3px;
  cursor: pointer; font-size: 12px;
}
.custom-picker .btn-apply:disabled { opacity: 0.4; cursor: not-allowed; }
.custom-picker .btn-ghost {
  padding: 3px 10px;
  background: transparent;
  border: 1px solid var(--border, #d1d5db);
  color: var(--text-muted, #6b7280);
  border-radius: 3px; cursor: pointer; font-size: 12px;
}
.custom-err { color: #ef4444; font-size: 11px; }

.bread-trail { display: flex; gap: 4px; align-items: center; font-size: 12px; }
.trail-label { color: var(--text-muted, #6b7280); margin-right: 4px; }
.trail-item {
  padding: 2px 8px; border-radius: 3px; cursor: pointer;
  color: var(--primary, #3b82f6);
}
.trail-item:hover { background: rgba(59, 130, 246, 0.08); }
.trail-item.active { color: var(--text, #111827); font-weight: 600; cursor: default; }
.trail-item.active:hover { background: transparent; }
.trail-arrow { color: var(--text-muted, #9ca3af); }

.exp-chart-wrap { flex: 1; min-height: 0; padding: 8px 16px; }
.exp-chart { width: 100%; height: 100%; }
.exp-tip {
  flex: 1; display: flex; align-items: center; justify-content: center;
  color: var(--text-muted, #6b7280);
}

.exp-stats {
  padding: 12px 20px;
  border-top: 1px solid var(--border, #e5e7eb);
  display: flex; gap: 28px; flex-wrap: wrap;
  background: var(--bg-hover, #f9fafb);
  flex-shrink: 0;
}
.stat { display: flex; flex-direction: column; gap: 2px; }
.stat-lbl { font-size: 11px; color: var(--text-muted, #6b7280); }
.stat-val { font-size: 18px; font-weight: 700; font-variant-numeric: tabular-nums; color: var(--text, #111827); }
.stat-val.small { font-size: 12px; font-weight: 500; color: var(--text-muted, #6b7280); }
.stat-val.stat-max { color: #ef4444; }
.stat-val.stat-min { color: #10b981; }
.stat-unit { font-size: 11px; color: var(--text-muted, #6b7280); margin-left: 4px; font-weight: 500; }
.stat-meta { margin-left: auto; }

.fade-enter-from, .fade-leave-to { opacity: 0; }
.fade-enter-active, .fade-leave-active { transition: opacity 0.2s; }
.zoom-enter-from, .zoom-leave-to {
  opacity: 0; transform: translate(-50%, -50%) scale(0.96);
}
.zoom-enter-active, .zoom-leave-active {
  transition: opacity 0.2s, transform 0.2s;
}
</style>

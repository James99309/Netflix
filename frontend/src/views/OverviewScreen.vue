<!--
  Sprint 2: 项目总览大屏 (独立路由 /overview-screen, 无 MainLayout).
  顶部 60px bar + 主体区 (S3 地图 / S4 拓扑 占位).
-->
<template>
  <div class="overview-screen">
    <main class="content">
      <!-- 模式切换 (左侧纵向, 按用户截图调子) -->
      <div class="mode-side-switch">
        <button :class="{ active: mode === 'map' }" @click="mode = 'map'" title="地图模式">
          <Map :size="22" />
          <span class="ms-label">地图</span>
        </button>
        <button :class="{ active: mode === 'topo' }" @click="mode = 'topo'" title="拓扑模式">
          <Network :size="22" />
          <span class="ms-label">拓扑</span>
        </button>
      </div>

      <div v-show="mode === 'map'" class="map-wrap">
        <div ref="mapEl" class="map-canvas"></div>
        <div v-if="mapLoading" class="map-state">地图加载中…</div>
        <div v-else-if="!areas.length" class="map-state">该项目暂无区域</div>

        <!-- T3e: NETFLEX + 健康度 + 项目名 合并卡 (替代顶部 header) -->
        <div class="brand-health-card">
          <div class="brand-block">
            <div class="brand-main">NETFLEX</div>
            <div class="brand-sub">SMART BUILDING</div>
          </div>
          <div class="brand-divider"></div>
          <div v-if="projectHealth" class="health-ring" @click="scrollToOps" title="点击查看运维明细">
            <svg width="76" height="76" viewBox="0 0 120 120">
              <circle cx="60" cy="60" r="50" fill="none"
                      stroke="rgba(255,255,255,0.06)" stroke-width="8" />
              <circle cx="60" cy="60" r="50" fill="none"
                      :stroke="projectHealth.grade_color || '#06b6d4'"
                      stroke-width="8" stroke-linecap="round"
                      :stroke-dasharray="ringDash"
                      transform="rotate(-90 60 60)"
                      style="transition: stroke-dasharray 0.6s ease" />
            </svg>
            <div class="health-num" :style="{ color: projectHealth.grade_color || '#06b6d4' }">
              {{ healthScoreDisplay }}
            </div>
            <div class="health-grade">{{ projectHealth.grade || '—' }}</div>
          </div>
          <div class="health-meta">
            <div class="meta-tag">健康度 · HEALTH</div>
            <div class="meta-project-name">{{ projectName || '—' }}</div>
          </div>
        </div>

        <!-- T3c: 右侧 ~50% 平铺信息面板 (Dec 25 修正版) -->
        <transition name="panel-slide">
          <div v-show="panelOpen" class="info-panel-v2"
               @mouseenter="panelHover = true" @mouseleave="panelHover = false">
            <div class="panel-body-v2">
              <div class="panel-top">
                <div class="panel-top-left">
                  <h2>项目总览</h2>
                  <button class="title-toggle" @click="panelOpen = false" title="收起面板">
                    <ChevronRight :size="16" />
                  </button>
                </div>
                <div class="panel-top-right">
                  <div class="page-indicator">
                    <span v-for="i in PAGE_COUNT" :key="i"
                          :class="{ active: panelPage === (i - 1) }"
                          @click="setPage(i - 1)" :title="`第 ${i} 屏`"></span>
                  </div>
                  <button class="indoor-btn" disabled title="Sprint 5 接入: 点击区域 / 缩放至 18+ 进入楼层平面图">
                    <Building2 :size="14" /> 进入室内
                  </button>
                </div>
              </div>
              <div class="page-container">
              <transition name="page-fade">
              <div :key="panelPage" class="page-wrap">
              <template v-if="panelPage === 0">

            <!-- 业务数据 (5 卡, T3d 设计: 主数字 + 完成率小环 + 7d sparkline + DEMO 角标) -->
            <section class="panel-section biz">
              <h3>业务数据 <span v-if="!bizCardsLoaded" class="section-tag">加载中…</span></h3>
              <div class="biz-grid">
                <div v-for="(b, i) in bizCards" :key="b.key || i" class="biz-card-v2">
                  <div class="biz-card-head">
                    <span class="biz-card-label">{{ b.label }}</span>
                  </div>
                  <div class="biz-card-body">
                    <div class="biz-card-num">
                      {{ b.num }}<span v-if="b.unit" class="biz-card-unit">{{ b.unit }}</span>
                    </div>
                    <div v-if="b.ratio !== null" class="biz-card-ratio">
                      <svg width="36" height="36" viewBox="0 0 40 40">
                        <circle cx="20" cy="20" r="16" fill="none"
                                stroke="rgba(255,255,255,0.08)" stroke-width="3" />
                        <circle cx="20" cy="20" r="16" fill="none"
                                stroke="#06b6d4" stroke-width="3" stroke-linecap="round"
                                :stroke-dasharray="ratioDash(b.ratio)"
                                pathLength="100"
                                transform="rotate(-90 20 20)" />
                      </svg>
                      <div class="ratio-num">{{ b.ratio }}%</div>
                    </div>
                  </div>
                  <div class="biz-card-meta" v-if="b.plan !== null">
                    今日 / 计划 {{ b.plan }}{{ b.unit || '' }}
                  </div>
                  <div class="biz-card-meta" v-else>今日累计</div>
                  <div class="biz-card-foot">
                    <svg class="sparkline" viewBox="0 0 100 20" preserveAspectRatio="none">
                      <polyline :points="sparkPoints(b.trend)" fill="none"
                                stroke="#06b6d4" stroke-width="1.5" stroke-linecap="round" />
                    </svg>
                    <span class="sparkline-tag">7d</span>
                  </div>
                </div>
              </div>
            </section>

            <!-- 运维数据 (4 KPI + 状态甜甜圈 + TOP10 + 24h 趋势 + 系统列表) -->
            <section class="panel-section ops">
              <h3>运维数据</h3>
              <div v-if="!alarmStats" class="section-loading">加载中…</div>
              <template v-else>
                <!-- 顶部 4 KPI 小卡 -->
                <div class="grid-4">
                  <div class="kpi-card">
                    <div class="kpi-num healthy">{{ alarmStats.dev_healthy ?? 0 }}</div>
                    <div class="kpi-label">健康设备</div>
                  </div>
                  <div class="kpi-card">
                    <div class="kpi-num offline">{{ alarmStats.dev_offline ?? 0 }}</div>
                    <div class="kpi-label">离线设备</div>
                  </div>
                  <div class="kpi-card">
                    <div class="kpi-num alarm">{{ alarmStats.dev_alarm ?? 0 }}</div>
                    <div class="kpi-label">告警设备</div>
                  </div>
                  <div class="kpi-card">
                    <div class="kpi-num pending">{{ pendingCount }}</div>
                    <div class="kpi-label">待处理告警</div>
                  </div>
                </div>

                <!-- 设备状态甜甜圈 + TOP10 告警设备 横排 -->
                <div class="chart-row">
                  <div class="chart-card chart-donut">
                    <div class="chart-title">设备状态分布</div>
                    <div class="donut-wrap">
                      <v-chart class="chart" :option="statusDonutOpt" autoresize />
                      <div class="donut-center">
                        <div class="donut-num">{{ totalDevices }}</div>
                        <div class="donut-label">设备总数</div>
                      </div>
                    </div>
                    <div class="donut-legend">
                      <span><i class="dot healthy"></i>健康 {{ alarmStats.dev_healthy || 0 }}</span>
                      <span><i class="dot offline"></i>离线 {{ alarmStats.dev_offline || 0 }}</span>
                      <span><i class="dot alarm"></i>告警 {{ alarmStats.dev_alarm || 0 }}</span>
                    </div>
                  </div>
                  <div class="chart-card chart-top10">
                    <div class="chart-title">TOP10 告警设备 · 近 24h</div>
                    <div v-if="!topAlarmsList.length" class="section-empty chart-empty">24h 内无告警 ✓</div>
                    <v-chart v-else class="chart chart-tall" :option="top10Opt" autoresize />
                  </div>
                </div>

                <!-- 24h 告警趋势 (柱 + 折线均值) -->
                <div class="chart-card chart-full">
                  <div class="chart-title">24 小时告警趋势 · 共 {{ alarmStats.last_24h ?? 0 }} 条</div>
                  <v-chart class="chart chart-trend" :option="trend24hOpt" autoresize />
                </div>
              </template>
            </section>
              </template>
              <template v-else>
            <!-- 系统健康度明细 -->
            <section class="panel-section systems">
              <h3>系统健康度明细</h3>
              <div v-if="!projectHealth?.systems?.length" class="section-hint">暂无系统</div>
              <div v-else class="sys-list">
                <div v-for="s in projectHealth.systems" :key="s.system_id" class="sys-row">
                  <div class="sys-info">
                    <span class="sys-name">{{ s.system_name || ('系统 #' + s.system_id) }}</span>
                    <span class="sys-meta">远端 {{ s.system_weight }} · 设备 {{ s.aggregated_count || 0 }} / {{ s.device_count || 0 }}</span>
                  </div>
                  <span class="sys-score" :style="{ color: s.grade_color || '#94a3b8' }">{{ s.score ?? '—' }}</span>
                </div>
              </div>
            </section>

            <!-- 实时遥测 (placeholder) -->
            <section class="panel-section telemetry">
              <h3>实时遥测</h3>
              <p class="section-hint">驻波比 / 温度 / 发射 · 接收功率 实时数字 + 切换时序图<br/>Sprint 7 选定设备后接入</p>
            </section>

            <!-- 活跃告警列表 (真实) -->
            <section class="panel-section alarms">
              <h3>活跃告警</h3>
              <div v-if="!activeAlarms" class="section-loading">加载中…</div>
              <div v-else-if="!activeAlarms.length" class="section-empty">当前无活跃告警 ✓</div>
              <div v-else class="alarm-list">
                <div v-for="a in activeAlarms" :key="a.id" class="alarm-item">
                  <div class="alarm-sev" :class="'sev-' + (a.level || 'medium')"></div>
                  <div class="alarm-info">
                    <div class="alarm-name">{{ a.alarm_name || a.alarm_type }}</div>
                    <div class="alarm-meta">{{ a.device_name || ('设备 #' + a.device_id) }} · {{ formatTime(a.created_at) }}</div>
                  </div>
                </div>
              </div>
            </section>

            <!-- 横向比较 (项目级 placeholder) -->
            <section class="panel-section compare">
              <h3>区域横向比较</h3>
              <p class="section-hint">区域间同类指标对比柱图 (Sprint X 接入)</p>
            </section>
              </template>
              </div>
              </transition>
              </div>
            </div>
          </div>
        </transition>

        <!-- 收起时浮动展开按钮 -->
        <transition name="fade">
          <button v-show="!panelOpen" class="panel-reopen" @click="panelOpen = true" title="展开面板">
            <ChevronLeft :size="20" />
          </button>
        </transition>
      </div>
      <TopologyView v-if="mode === 'topo' && projectId" :project-id="projectId" />
    </main>

    <div v-if="locked" class="lock-overlay">
      <div class="lock-card">
        <Lock :size="48" class="lock-icon" />
        <h3>登录已过期</h3>
        <p>大屏 tab 不会自动跳转, 请回主 tab 重新登录后刷新本页.</p>
        <button class="btn-reload" @click="reload">刷新页面</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '../api'
import { Map, Network, Maximize2, Minimize2, X, Lock, ChevronLeft, ChevronRight, Building2 } from 'lucide-vue-next'
import TopologyView from '../components/TopologyView.vue'

// T3d: ECharts 按需引入 (vue-echarts 8 + echarts 6)
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { BarChart, LineChart, PieChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent } from 'echarts/components'
import VChart from 'vue-echarts'
use([CanvasRenderer, BarChart, LineChart, PieChart, GridComponent, TooltipComponent, LegendComponent])

const route = useRoute()
const projectId = computed(() => Number(route.query.project_id) || null)

// Sprint 3 T1: 地图状态
const mapEl = ref(null)
let map = null
let loca = null               // T4b: Loca.Container
let polygonLayer = null       // T4b: Loca.PolygonLayer (3D 拔起光幕)
let geoSource = null          // T4b: Loca.GeoJSONSource
const markers = []
const areas = ref([])
const mapLoading = ref(false)

// T3c: 右侧平铺面板状态 (Dec 25 修正版, Q1B 默认展开可手动收 40px 把手)
const panelOpen = ref(true)
const alarmStats = ref(null)
const activeAlarms = ref(null)

// T3e: 分屏轮播 (内容超一屏 → 分 2 page 自动切换, 不显示滚动条)
const panelPage = ref(0)
const PAGE_COUNT = 2
const PAGE_INTERVAL_MS = 12000  // 12s 切一次
let pageTimer = null
const panelHover = ref(false)
function setPage(i) {
  panelPage.value = ((i % PAGE_COUNT) + PAGE_COUNT) % PAGE_COUNT
}
function startPageRotation() {
  if (pageTimer) clearInterval(pageTimer)
  pageTimer = setInterval(() => {
    if (panelHover.value) return  // 鼠标在面板上时暂停
    setPage(panelPage.value + 1)
  }, PAGE_INTERVAL_MS)
}
function stopPageRotation() {
  if (pageTimer) { clearInterval(pageTimer); pageTimer = null }
}

// Sprint 3 B (2026-05-12): 业务 5 卡真实数据 (替换 T3d mock)
// 接口: GET /api/overview/kpi-cards/<project_id>
// 字段: key / label / num / plan / ratio / trend(7d) / unit
const bizCards = ref([])
const bizCardsLoaded = ref(false)

// Sprint 3 A: TOP10 告警设备真实数据 (24h 窗口)
const topAlarmsList = ref([])

// T3d: sparkline 7d 折线 SVG points (viewBox 100x20)
function sparkPoints(arr) {
  if (!arr || arr.length < 2) return ''
  const max = Math.max(1, ...arr)
  const min = Math.min(...arr)
  const range = Math.max(1, max - min)
  const step = 100 / (arr.length - 1)
  return arr.map((v, i) => {
    const x = (i * step).toFixed(1)
    const y = (18 - ((v - min) / range) * 14).toFixed(1)
    return `${x},${y}`
  }).join(' ')
}

// T3d: 完成率小圆环 dashArray (周长 100, pathLength=100)
function ratioDash(ratio) {
  if (ratio === null || ratio === undefined) return '0 100'
  const r = Math.min(100, Math.max(0, ratio))
  return `${r} 100`
}

// T3d: 设备状态分布甜甜圈 (真实数据)
const statusDonutOpt = computed(() => {
  const s = alarmStats.value || { dev_healthy: 0, dev_offline: 0, dev_alarm: 0 }
  return {
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    color: ['#22c55e', '#94a3b8', '#ef4444'],
    series: [{
      type: 'pie', radius: ['58%', '85%'], center: ['50%', '50%'],
      avoidLabelOverlap: false,
      itemStyle: { borderRadius: 4, borderColor: 'rgba(15,20,36,0.95)', borderWidth: 2 },
      label: { show: false },
      labelLine: { show: false },
      data: [
        { name: '健康', value: s.dev_healthy || 0 },
        { name: '离线', value: s.dev_offline || 0 },
        { name: '告警', value: s.dev_alarm || 0 },
      ]
    }]
  }
})

// T3d: 设备状态甜甜圈中心总数显示
const totalDevices = computed(() => {
  const s = alarmStats.value
  if (!s) return 0
  return (s.dev_healthy || 0) + (s.dev_offline || 0) + (s.dev_alarm || 0)
})

// Sprint 3 A: TOP10 告警设备横向条形图 (真实数据, 24h 窗口)
const top10Opt = computed(() => {
  const data = topAlarmsList.value.slice().reverse()  // echarts y 倒序: reverse 让最高在顶
  return {
    grid: { left: 88, right: 24, top: 6, bottom: 6, containLabel: false },
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' }, formatter: '{b}: {c} 次' },
    xAxis: {
      type: 'value', show: false,
      splitLine: { lineStyle: { color: 'rgba(255,255,255,0.04)' } }
    },
    yAxis: {
      type: 'category', inverse: false,
      data: data.map(x => x.device_name),
      axisLabel: { color: '#94a3b8', fontSize: 11 },
      axisLine: { show: false }, axisTick: { show: false }
    },
    series: [{
      type: 'bar', barWidth: 10,
      data: data.map(x => x.count),
      itemStyle: {
        borderRadius: [0, 6, 6, 0],
        color: { type: 'linear', x: 0, y: 0, x2: 1, y2: 0,
                 colorStops: [{offset: 0, color: '#06b6d4'}, {offset: 1, color: '#8b5cf6'}] }
      },
      label: { show: true, position: 'right', color: '#e5e7eb', fontSize: 11, formatter: '{c}' }
    }]
  }
})

// T3d: 24h 告警趋势 (柱图 + 折线均值, 真实数据)
const trend24hOpt = computed(() => {
  const arr = alarmStats.value?.trend_24h || Array(24).fill(0)
  const avg = arr.length ? arr.reduce((a, b) => a + b, 0) / arr.length : 0
  const labels = arr.map((_, i) => `${arr.length - 1 - i}h`)
  return {
    grid: { left: 32, right: 16, top: 16, bottom: 24, containLabel: false },
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    xAxis: {
      type: 'category', data: labels,
      axisLabel: { color: '#64748b', fontSize: 10, interval: Math.max(1, Math.floor(arr.length / 8)) },
      axisLine: { lineStyle: { color: 'rgba(255,255,255,0.08)' } },
      axisTick: { show: false }
    },
    yAxis: {
      type: 'value',
      axisLabel: { color: '#64748b', fontSize: 10 },
      splitLine: { lineStyle: { color: 'rgba(255,255,255,0.04)' } }
    },
    series: [
      {
        name: '告警数', type: 'bar', barWidth: '60%', data: arr,
        itemStyle: {
          borderRadius: [2, 2, 0, 0],
          color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1,
                   colorStops: [{offset: 0, color: '#06b6d4'}, {offset: 1, color: 'rgba(6,182,212,0.15)'}] }
        }
      },
      {
        name: '均值', type: 'line', smooth: false,
        data: Array(arr.length).fill(Number(avg.toFixed(2))),
        symbol: 'none', lineStyle: { color: '#f59e0b', width: 1.2, type: 'dashed' },
        z: 10
      }
    ]
  }
})
const pendingCount = computed(() => {
  const sc = alarmStats.value?.status_counts || {}
  return (sc.pending || 0) + (sc.processing || 0)
})
function trendHeight(v) {
  const arr = alarmStats.value?.trend_24h || []
  const max = Math.max(1, ...arr)
  return `${Math.max(4, Math.round(v / max * 100))}%`
}
function formatTime(s) {
  if (!s) return ''
  const d = new Date(s)
  const diff = Math.floor((Date.now() - d.getTime()) / 1000)
  if (diff < 60) return `${diff}秒前`
  if (diff < 3600) return `${Math.floor(diff / 60)}分前`
  if (diff < 86400) return `${Math.floor(diff / 3600)}时前`
  return d.toLocaleString().slice(5, 16)
}

// T3a: 健康度圆环状态
const projectHealth = ref(null)
const ringDash = computed(() => {
  const score = Number(projectHealth.value?.score) || 0
  const R = 50
  const C = 2 * Math.PI * R
  const fill = (Math.min(100, Math.max(0, score)) / 100) * C
  return `${fill} ${C}`
})
const healthScoreDisplay = computed(() => {
  const s = projectHealth.value?.score
  if (s === null || s === undefined) return '—'
  return Math.round(s)
})

// 告警严重度 → polygon 配色
// T4b: Loca PolygonLayer 光幕配色
// top + sideTop 完全透明, sideBottom 实色 → 拔地而起逐渐渐隐的围墙效果
const SEVERITY_STYLE = {
  critical: { top: 'rgba(0,0,0,0)', sideTop: 'rgba(239,68,68,0)',  sideBottom: 'rgba(239,68,68,0.95)' },
  high:     { top: 'rgba(0,0,0,0)', sideTop: 'rgba(245,158,11,0)', sideBottom: 'rgba(245,158,11,0.90)' },
  medium:   { top: 'rgba(0,0,0,0)', sideTop: 'rgba(234,179,8,0)',  sideBottom: 'rgba(234,179,8,0.85)' },
  low:      { top: 'rgba(0,0,0,0)', sideTop: 'rgba(6,182,212,0)',  sideBottom: 'rgba(6,182,212,0.85)' },
  normal:   { top: 'rgba(0,0,0,0)', sideTop: 'rgba(6,182,212,0)',  sideBottom: 'rgba(6,182,212,0.80)' },
}
const projectName = ref('')
const mode = ref('map')
const isFullscreen = ref(false)
const updatedAt = ref(Date.now())
const locked = ref(false)
const now = ref(Date.now())
let nowTimer = null
let refreshTimer = null  // T4a: 10s 持续刷新
const REFRESH_INTERVAL_MS = 10000

const secAgo = computed(() => Math.floor((now.value - updatedAt.value) / 1000))
const updatedHint = computed(() => {
  const s = secAgo.value
  if (s < 5) return '刚刚'
  if (s < 60) return `${s} 秒前`
  if (s < 3600) return `${Math.floor(s / 60)} 分前`
  return `${Math.floor(s / 3600)} 小时前`
})

async function loadProject() {
  if (!projectId.value) {
    projectName.value = '(未指定项目)'
    return
  }
  try {
    const list = await api.get('/api/projects')
    const p = (list || []).find(x => x.id === projectId.value)
    projectName.value = p?.name || `项目 #${projectId.value}`
    updatedAt.value = Date.now()
  } catch (e) {
    if (e?.status === 401) {
      locked.value = true
    } else {
      projectName.value = `项目 #${projectId.value} (加载失败)`
    }
  }
}

// Sprint 3 T1: 地图初始化 + 区域渲染
// T4a: 持续刷新 (10s 一次, 视觉无感)
async function refreshAll() {
  if (locked.value) return  // 401 锁屏后不刷新
  await Promise.all([
    loadAreas().then(() => drawAreas()),
    loadProjectHealth(),
    loadAlarmStats(),
    loadActiveAlarms(),
    loadTopAlarms(),
    loadKpiCards(),
  ])
}

// T3c: 健康度圆环点击 → 滚到运维区
function scrollToOps() {
  if (!panelOpen.value) panelOpen.value = true
  nextTick(() => {
    const el = document.querySelector('.panel-section.ops')
    el?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  })
}

// T3c: 拉运维数据 (健康/离线/告警 + 24h 趋势)
async function loadAlarmStats() {
  if (!projectId.value) return
  try {
    alarmStats.value = await api.get(`/api/alarms/stats?project_id=${projectId.value}`)
  } catch (e) {
    if (e?.status === 401) locked.value = true
    else alarmStats.value = { status_counts: {}, trend_24h: [], dev_healthy: 0, dev_offline: 0, dev_alarm: 0 }
  }
}

// Sprint 3 B (2026-05-12): 拉业务 5 卡聚合数据
async function loadKpiCards() {
  if (!projectId.value) return
  try {
    bizCards.value = await api.get(`/api/overview/kpi-cards/${projectId.value}`)
    bizCardsLoaded.value = true
  } catch (e) {
    if (e?.status === 401) locked.value = true
    else if (!bizCardsLoaded.value) bizCards.value = []
  }
}

// Sprint 3 A: 拉 TOP10 告警设备 (24h)
async function loadTopAlarms() {
  if (!projectId.value) return
  try {
    topAlarmsList.value = await api.get(`/api/overview/top-alarms/${projectId.value}?limit=10&hours=24`)
  } catch (e) {
    if (e?.status === 401) locked.value = true
    else topAlarmsList.value = []
  }
}

// T3c: 拉活跃告警列表 (pending/processing)
async function loadActiveAlarms() {
  if (!projectId.value) return
  try {
    const data = await api.get(`/api/alarms?project_id=${projectId.value}&real_time=1&page_size=15`)
    activeAlarms.value = data.items || []
  } catch (e) {
    if (e?.status === 401) locked.value = true
    else activeAlarms.value = []
  }
}

// T3a: 拉项目健康度
async function loadProjectHealth() {
  if (!projectId.value) return
  try {
    projectHealth.value = await api.get(`/api/overview/health/${projectId.value}`)
    updatedAt.value = Date.now()  // T4a
  } catch (e) {
    if (e?.status === 401) locked.value = true
  }
}

async function initMapWhenReady() {
  // AMap + Loca scripts 已在 index.html 加载, polling 等就绪
  for (let i = 0; i < 80; i++) {
    if (window.AMap && window.AMap.Map && window.Loca && window.Loca.Container) break
    await new Promise(r => setTimeout(r, 100))
  }
  if (!window.AMap || !window.AMap.Map) {
    console.error('AMap SDK 加载失败')
    return
  }
  initMap()
  if (!window.Loca || !window.Loca.Container) {
    console.warn('Loca SDK 未就绪, 降级为 AMap.Polygon')
  }
  await loadAreas()
  drawAreas()
}

function initMap() {
  if (!mapEl.value || map) return
  map = new window.AMap.Map(mapEl.value, {
    viewMode: '3D',
    pitch: 50,            // T4b 修正: 拉到 50° 让光幕墙竖立感更强
    pitchEnable: true,    // 鼠标右键拖拽 / Ctrl+左键拖拽 改 pitch
    rotateEnable: true,   // 鼠标右键拖拽 / Ctrl+左键拖拽 改旋转
    dragEnable: true,
    zoomEnable: true,
    keyboardEnable: true, // 键盘方向键 pan, +/- 缩放, A/D 旋转, W/S pitch
    zoom: 16,
    center: [121.473701, 31.230416],
    mapStyle: 'amap://styles/dark',
    skyColor: '#0a0e1a',
  })
  // T4b: 创建 Loca 容器 (在 map 之后)
  if (window.Loca && window.Loca.Container) {
    loca = new window.Loca.Container({ map })
  }
  // T4b 修正: 加 ControlBar (3D 旋转/俯仰盘) 让用户能直观控制视角
  // 加载 ControlBar 插件后挂到右上角
  if (window.AMap?.plugin) {
    window.AMap.plugin(['AMap.ControlBar'], () => {
      try {
        map.addControl(new window.AMap.ControlBar({
          position: { left: '90px', top: '90px' },  // 避开顶部 brand header + 左侧模式切换栏
          showZoomBar: false,
          showControlButton: true,
        }))
      } catch (_) {}
    })
  }
}

async function loadAreas() {
  if (!projectId.value) return
  mapLoading.value = true
  try {
    areas.value = await api.get(`/api/overview/areas/${projectId.value}`)
  } catch (e) {
    if (e?.status === 401) locked.value = true
    else areas.value = []
  } finally {
    mapLoading.value = false
    updatedAt.value = Date.now()
  }
}

function drawAreas() {
  if (!map || !window.AMap) return
  // 清旧 markers (label)
  for (const m of markers) map.remove(m)
  markers.length = 0

  // T4b: 构建 GeoJSON FeatureCollection (Loca PolygonLayer 数据源)
  const features = []
  for (const a of areas.value) {
    if (!Array.isArray(a.boundary_polygon) || a.boundary_polygon.length < 3) continue
    const style = SEVERITY_STYLE[a.alarm_severity] || SEVERITY_STYLE.normal
    features.push({
      type: 'Feature',
      properties: {
        id: a.id,
        name: a.name,
        severity: a.alarm_severity,
        top: style.top,
        sideTop: style.sideTop,
        sideBottom: style.sideBottom,
        alpha: style.alpha,
      },
      geometry: {
        type: 'Polygon',
        coordinates: [a.boundary_polygon.map(p => Array.isArray(p) ? p : [p.lng, p.lat])],
      },
    })

    // 区域名 marker (顶部, 不变)
    const sevLabel = a.alarm_severity === 'normal' ? '' : `<span class="sev-dot ${a.alarm_severity}"></span>`
    const mk = new window.AMap.Marker({
      position: [a.center_lng, a.center_lat],
      offset: new window.AMap.Pixel(-60, -16),
      content: `<div class="area-label">${sevLabel}<span class="name">${a.name}</span></div>`,
    })
    map.add(mk)
    markers.push(mk)
  }

  // T4b: Loca 路径 - GeoJSONSource + PolygonLayer
  if (loca && window.Loca) {
    if (polygonLayer) {
      loca.remove(polygonLayer)
      try { polygonLayer.destroy() } catch (_) {}
      polygonLayer = null
    }
    geoSource = new window.Loca.GeoJSONSource({
      data: { type: 'FeatureCollection', features },
    })
    polygonLayer = new window.Loca.PolygonLayer({
      zIndex: 110,
      cullface: 'back',
      acceptLight: false,
    })
    polygonLayer.setSource(geoSource)
    // T4b 终版: 光幕墙 - 顶+侧顶透明, 侧底实色 → 拔地而起逐渐渐隐
    polygonLayer.setStyle({
      hasSide: true,
      topColor: (_, f) => f.properties.top,
      sideTopColor: (_, f) => f.properties.sideTop,
      sideBottomColor: (_, f) => f.properties.sideBottom,
      altitude: (_, f) => {
        const sev = f.properties.severity
        if (sev === 'critical') return 130
        if (sev === 'high') return 110
        if (sev === 'medium') return 95
        if (sev === 'low') return 85
        return 75  // normal
      },
      height: (_, f) => {
        const sev = f.properties.severity
        if (sev === 'critical') return 130
        if (sev === 'high') return 110
        if (sev === 'medium') return 95
        if (sev === 'low') return 85
        return 75
      },
    })
    loca.add(polygonLayer)
  } else if (window.AMap) {
    // 降级: Loca 未就绪用 AMap.Polygon (无 3D 光幕)
    for (const a of areas.value) {
      if (!Array.isArray(a.boundary_polygon) || a.boundary_polygon.length < 3) continue
      const s = SEVERITY_STYLE[a.alarm_severity] || SEVERITY_STYLE.normal
      const poly = new window.AMap.Polygon({
        path: a.boundary_polygon,
        strokeColor: s.top, strokeWeight: 2, strokeOpacity: 0.9,
        fillColor: s.top, fillOpacity: s.alpha * 0.5,
      })
      map.add(poly)
    }
  }

  fitMapToAreas()
}

function fitMapToAreas() {
  if (!map || !areas.value?.length) return
  // T3h: 不再用 setFitView (它会立即改变视角导致"跳一下"), 自己算 zoom + center 一次性 setZoomAndCenter
  // T4b: bbox 从 areas.value[].boundary_polygon 直接读 (Loca PolygonLayer 没 getPath API)
  const W = window.innerWidth
  const H = window.innerHeight
  const rightCover = panelOpen.value ? Math.round(W * 0.5) : 0
  const leftCover = 72  // 模式切换栏: 56 + 16
  const padding = 60

  // 1. 计算所有 area 的 bounding box (经纬度)
  let minLng = Infinity, maxLng = -Infinity, minLat = Infinity, maxLat = -Infinity
  for (const a of areas.value) {
    if (!Array.isArray(a.boundary_polygon)) continue
    for (const p of a.boundary_polygon) {
      const lng = Array.isArray(p) ? p[0] : p?.lng
      const lat = Array.isArray(p) ? p[1] : p?.lat
      if (lng == null || lat == null) continue
      if (lng < minLng) minLng = lng
      if (lng > maxLng) maxLng = lng
      if (lat < minLat) minLat = lat
      if (lat > maxLat) maxLat = lat
    }
  }
  if (!isFinite(minLng)) return

  const centerLng = (minLng + maxLng) / 2
  const centerLat = (minLat + maxLat) / 2
  const COS_LAT = Math.cos(centerLat * Math.PI / 180)
  const METERS_PER_DEG_LNG = 111320 * COS_LAT
  const METERS_PER_DEG_LAT = 111320

  // 2. polygon 物理尺寸 (米); 单点退化时给 200m 默认尺寸避免 zoom 爆
  const bboxWidthM = Math.max(200, (maxLng - minLng) * METERS_PER_DEG_LNG)
  const bboxHeightM = Math.max(200, (maxLat - minLat) * METERS_PER_DEG_LAT)

  // 3. inner viewport 尺寸 (像素)
  const innerW = Math.max(200, W - rightCover - leftCover - padding * 2)
  const innerH = Math.max(200, H - padding * 2)

  // 4. 要让 polygon 完整显示, 需要的米/像素分辨率
  const requiredMpp = Math.max(bboxWidthM / innerW, bboxHeightM / innerH)

  // 5. AMap zoom 公式: mpp = 156543.04 * cos(lat) / 2^zoom
  let zoom = Math.log2(156543.04 * COS_LAT / requiredMpp)
  zoom = Math.min(18, Math.max(3, Math.floor(zoom)))

  // 6. 偏移后的 map center: 让 polygon 落在 inner box 中心 (屏幕 W/2 - offsetX)
  //    将 polygon 中心朝右偏 offsetX 个像素的经纬度量
  const mppFinal = 156543.04 * COS_LAT / Math.pow(2, zoom)
  const offsetX = (rightCover - leftCover) / 2
  const offsetLng = offsetX * mppFinal / METERS_PER_DEG_LNG
  const targetCenter = [centerLng + offsetLng, centerLat]

  // 7. 一次性带动画过渡 (immediately 省略 = false = 带过渡动画)
  map.setZoomAndCenter(zoom, targetCenter)
}

function toggleFullscreen() {
  if (!document.fullscreenElement) {
    document.documentElement.requestFullscreen?.()
  } else {
    document.exitFullscreen?.()
  }
}
function onFullscreenChange() { isFullscreen.value = !!document.fullscreenElement }

function exit() {
  window.close()
  setTimeout(() => { window.location.href = '/' }, 100)
}

function reload() { window.location.reload() }

function onKey(e) {
  if (e.key === 'F11') { e.preventDefault(); toggleFullscreen() }
}

onMounted(() => {
  document.title = '项目总览大屏 — NETFLEX'
  loadProject()
  loadProjectHealth()
  loadAlarmStats()
  loadActiveAlarms()
  loadTopAlarms()
  loadKpiCards()
  initMapWhenReady()
  // T3c: 面板开合时 + window resize 时重新 fit 地图视野 (不重画 polygon, 只 setFitView)
  watch(panelOpen, () => fitMapToAreas())
  window.addEventListener('resize', fitMapToAreas)
  // T3e: 启动分屏轮播 (12s 一次, hover 暂停)
  startPageRotation()
  // T4a: 启动 10s 持续刷新 (首次 fetch 由 onMounted 内各 load 函数处理)
  refreshTimer = setInterval(() => { refreshAll() }, REFRESH_INTERVAL_MS)
  document.addEventListener('fullscreenchange', onFullscreenChange)
  window.addEventListener('keydown', onKey)
  nowTimer = setInterval(() => { now.value = Date.now() }, 1000)
  // 暴露锁屏方法给 api 拦截器
  window.__nfBigScreenLock = () => { locked.value = true }
})
onUnmounted(() => {
  document.removeEventListener('fullscreenchange', onFullscreenChange)
  window.removeEventListener('keydown', onKey)
  window.removeEventListener('resize', fitMapToAreas)
  stopPageRotation()
  if (nowTimer) clearInterval(nowTimer)
  if (refreshTimer) clearInterval(refreshTimer)  // T4a
  delete window.__nfBigScreenLock
  // T4b: 销毁 Loca 资源
  if (polygonLayer) { try { polygonLayer.destroy() } catch (_) {}; polygonLayer = null }
  if (loca) { try { loca.destroy() } catch (_) {}; loca = null }
  if (map) { map.destroy(); map = null }
})
</script>

<style scoped>
.overview-screen {
  position: fixed; inset: 0;
  background: #0a0e1a; color: #e5e7eb;
  display: flex; flex-direction: column;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
}

/* 左侧纵向模式切换 (浮在地图左缘, 用户截图调子) */
.mode-side-switch {
  position: absolute; top: 50%; left: 16px; transform: translateY(-50%);
  z-index: 11;
  display: flex; flex-direction: column; gap: 10px;
}
.mode-side-switch button {
  width: 56px; padding: 12px 6px;
  display: flex; flex-direction: column; align-items: center; gap: 6px;
  border: 1px solid rgba(255,255,255,0.08);
  background: rgba(15, 20, 36, 0.7); backdrop-filter: blur(10px);
  color: #94a3b8; cursor: pointer; border-radius: 10px;
  transition: all 0.2s;
}
.mode-side-switch button:hover {
  background: rgba(15, 20, 36, 0.9); color: #e5e7eb;
  transform: translateX(2px);
  border-color: rgba(6,182,212,0.3);
}
.mode-side-switch button.active {
  background: rgba(6, 182, 212, 0.12); color: #06b6d4;
  border-color: rgba(6, 182, 212, 0.4);
  box-shadow: 0 0 16px rgba(6,182,212,0.2);
}
.ms-label {
  font-size: 11px; letter-spacing: 2px;
}

.content { flex: 1; overflow: hidden; position: relative; }
.map-wrap { position: absolute; inset: 0; contain: layout style; }
.map-canvas {
  width: 100%; height: 100%;
  will-change: transform;  /* T3f: GPU 层, 隔离 transition 重绘 */
}
/* T3e: NETFLEX + 健康度 + 项目名 合并卡 (替代顶部 header) */
.brand-health-card {
  position: absolute; top: 20px; left: 90px; z-index: 10;
  display: flex; align-items: center; gap: 16px;
  padding: 12px 20px 12px 16px;
  background: rgba(15, 20, 36, 0.78); backdrop-filter: blur(16px);
  border: 1px solid rgba(255,255,255,0.08); border-radius: 14px;
  box-shadow: 0 12px 36px rgba(0,0,0,0.4);
}
.brand-block { display: flex; flex-direction: column; gap: 2px; }
.brand-main {
  font-size: 22px; font-weight: 800; letter-spacing: 3px; line-height: 1;
  background: linear-gradient(90deg, #06b6d4, #8b5cf6);
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;
  background-clip: text;
}
.brand-sub {
  font-size: 9px; color: #64748b; letter-spacing: 2px;
}
.brand-divider {
  width: 1px; height: 56px; background: rgba(255,255,255,0.08);
}
.health-ring {
  position: relative; width: 76px; height: 76px; cursor: pointer;
  filter: drop-shadow(0 0 10px rgba(6,182,212,0.3));
  transition: transform 0.2s;
}
.health-ring:hover { transform: scale(1.05); }
.health-num {
  position: absolute; inset: 0;
  display: flex; align-items: center; justify-content: center;
  font-size: 24px; font-weight: 700; line-height: 1;
  margin-top: -6px; pointer-events: none;
}
.health-grade {
  position: absolute; bottom: 10px; left: 0; right: 0;
  text-align: center; font-size: 10px; color: #94a3b8;
  pointer-events: none; letter-spacing: 1px;
}
.health-meta { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
.meta-tag {
  font-size: 10px; color: #06b6d4; letter-spacing: 2px;
  padding: 2px 8px; background: rgba(6,182,212,0.1);
  border-radius: 4px; align-self: flex-start;
}
.meta-project-name {
  font-size: 18px; font-weight: 700; letter-spacing: 1px;
  color: #e5e7eb;
  max-width: 220px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}

/* T3c: 右侧 ~50% 平铺信息面板 (Dec 25 修正版, 浮在地图上 + 边距 + 圆角 + 毛玻璃) */
.info-panel-v2 {
  position: absolute; top: 20px; right: 20px; bottom: 20px; z-index: 9;
  width: calc(50vw - 40px); max-width: 920px; min-width: 460px;
  background: rgba(15, 20, 36, 0.75);
  backdrop-filter: blur(20px) saturate(140%);
  -webkit-backdrop-filter: blur(20px) saturate(140%);
  border: 1px solid rgba(255,255,255,0.08); border-radius: 14px;
  box-shadow: 0 16px 48px rgba(0,0,0,0.5);
  overflow: hidden;
}
/* 浮动展开按钮 (面板收起时显示) */
.panel-reopen {
  position: absolute; top: 50%; right: 20px; transform: translateY(-50%);
  z-index: 9; width: 36px; height: 64px; border: none;
  background: rgba(15, 20, 36, 0.75); backdrop-filter: blur(16px);
  border: 1px solid rgba(255,255,255,0.1);
  border-radius: 10px 0 0 10px;
  color: #94a3b8; cursor: pointer;
  display: flex; align-items: center; justify-content: center;
  transition: all 0.2s;
  box-shadow: -4px 0 16px rgba(0,0,0,0.3);
}
.panel-reopen:hover {
  color: #06b6d4; background: rgba(15, 20, 36, 0.9);
  width: 40px;
}
/* slide / fade 动画 */
.panel-slide-enter-active, .panel-slide-leave-active {
  transition: opacity 0.3s ease, transform 0.3s ease;
}
.panel-slide-enter-from, .panel-slide-leave-to {
  opacity: 0; transform: translateX(20px);
}
.fade-enter-active, .fade-leave-active { transition: opacity 0.25s ease; }
.fade-enter-from, .fade-leave-to { opacity: 0; }

.panel-body-v2 {
  position: absolute; inset: 0;
  overflow: hidden; padding: 18px 22px;  /* T3e: 隐藏滚动条, 改分屏轮播 */
  display: flex; flex-direction: column; gap: 16px;
}
.panel-top {
  display: flex; justify-content: space-between; align-items: center;
  padding-bottom: 12px; border-bottom: 1px solid rgba(255,255,255,0.08);
}
.panel-top-left {
  display: flex; align-items: center; gap: 8px;
}
.panel-top-right {
  display: flex; align-items: center; gap: 14px;
}

/* T3e: 分屏轮播 page indicator (小圆点) */
.page-indicator {
  display: inline-flex; align-items: center; gap: 6px;
}
.page-indicator span {
  width: 18px; height: 4px; border-radius: 2px;
  background: rgba(255,255,255,0.15);
  cursor: pointer; transition: all 0.3s;
}
.page-indicator span:hover { background: rgba(255,255,255,0.3); }
.page-indicator span.active {
  width: 28px; background: #06b6d4;
  box-shadow: 0 0 8px rgba(6,182,212,0.6);
}

/* T3f: 轮播分屏容器 (page-container 固定占位, page-wrap absolute 叠加避免 layout reflow) */
.page-container {
  flex: 1; min-height: 0;
  position: relative;
  contain: layout style;  /* 隔离 layout, 防止 transition 时影响外部 */
}
.page-wrap {
  position: absolute; inset: 0;
  display: flex; flex-direction: column; gap: 16px;
  overflow: hidden;
}
.page-fade-enter-active, .page-fade-leave-active {
  transition: opacity 0.5s ease, transform 0.5s ease;
}
.page-fade-enter-from { opacity: 0; transform: translateY(12px); }
.page-fade-leave-to { opacity: 0; transform: translateY(-12px); }
.panel-top h2 {
  margin: 0; font-size: 18px; font-weight: 600; color: #e5e7eb;
  letter-spacing: 1px;
}
.title-toggle {
  width: 26px; height: 26px;
  display: inline-flex; align-items: center; justify-content: center;
  border: none; border-radius: 6px;
  background: rgba(255,255,255,0.05); color: #94a3b8; cursor: pointer;
  transition: all 0.2s;
}
.title-toggle:hover { background: rgba(6,182,212,0.15); color: #06b6d4; }
.indoor-btn {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 6px 14px; border-radius: 6px;
  border: 1px solid rgba(255,255,255,0.1);
  background: rgba(255,255,255,0.04); color: #64748b;
  font-size: 12px; cursor: not-allowed;
}

.panel-section {
  display: flex; flex-direction: column; gap: 10px;
  padding-bottom: 14px;
  border-bottom: 1px dashed rgba(255,255,255,0.06);
}
.panel-section:last-child { border-bottom: none; padding-bottom: 0; }
.panel-section h3 {
  margin: 0; font-size: 12px; color: #06b6d4; font-weight: 600;
  letter-spacing: 2px;
  display: flex; align-items: center; gap: 8px;
}
.panel-section h3::before {
  content: ''; width: 3px; height: 12px; background: #06b6d4;
  border-radius: 2px;
}
.section-loading, .section-empty, .section-hint {
  font-size: 12px; color: #64748b; padding: 6px 0; line-height: 1.6;
}
.section-empty { color: #22c55e; }

/* T3d: section h3 旁边的 DEMO/标签 */
.section-tag {
  display: inline-block; margin-left: 8px;
  padding: 1px 6px; font-size: 9px; font-weight: 700;
  background: rgba(245,158,11,0.15); color: #f59e0b;
  border-radius: 3px; letter-spacing: 1px;
}

/* T3d: 业务 5 卡新设计 (主数字 + 完成率小环 + 7d sparkline) */
.biz-grid {
  display: grid; grid-template-columns: repeat(5, 1fr); gap: 8px;
}
.biz-card-v2 {
  padding: 12px 12px 8px;
  background: rgba(255,255,255,0.03);
  border: 1px solid rgba(255,255,255,0.05);
  border-radius: 8px;
  display: flex; flex-direction: column; gap: 6px;
  transition: background 0.2s, border-color 0.2s;
}
.biz-card-v2:hover {
  background: rgba(255,255,255,0.06);
  border-color: rgba(6,182,212,0.2);
}
.biz-card-head {
  display: flex; justify-content: space-between; align-items: center;
}
.biz-card-label {
  font-size: 11px; color: #94a3b8; letter-spacing: 1px;
}
.biz-card-body {
  display: flex; justify-content: space-between; align-items: flex-end;
  gap: 4px;
}
.biz-card-num {
  font-size: 24px; font-weight: 700; line-height: 1; color: #e5e7eb;
  display: flex; align-items: baseline; gap: 2px;
}
.biz-card-unit {
  font-size: 12px; color: #94a3b8; font-weight: 500;
}
.biz-card-ratio {
  position: relative; flex-shrink: 0;
  width: 36px; height: 36px;
}
.ratio-num {
  position: absolute; inset: 0;
  display: flex; align-items: center; justify-content: center;
  font-size: 9px; color: #06b6d4; font-weight: 600;
}
.biz-card-meta {
  font-size: 10px; color: #64748b;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.biz-card-foot {
  display: flex; align-items: center; gap: 4px; margin-top: 2px;
}
.sparkline {
  flex: 1; height: 20px; overflow: visible;
  filter: drop-shadow(0 0 4px rgba(6,182,212,0.3));
}
.sparkline-tag {
  font-size: 9px; color: #64748b; letter-spacing: 1px;
}

/* T3d: 图表卡 (甜甜圈 / TOP10 / 24h) */
.chart-row {
  display: grid; grid-template-columns: 280px 1fr; gap: 12px;
}
.chart-card {
  padding: 12px 14px;
  background: rgba(255,255,255,0.03);
  border: 1px solid rgba(255,255,255,0.05);
  border-radius: 8px;
  display: flex; flex-direction: column; gap: 8px;
}
.chart-title {
  font-size: 11px; color: #94a3b8; letter-spacing: 1px;
  display: flex; align-items: center;
}
.chart { width: 100%; height: 140px; }
.chart-tall { height: 200px; }
.chart-trend { height: 160px; }
.chart-empty {
  display: flex; align-items: center; justify-content: center;
  height: 200px; font-size: 12px;
}
.chart-full { width: 100%; }

/* 甜甜圈中心叠加层 */
.chart-donut .donut-wrap {
  position: relative; width: 100%; height: 140px;
}
.donut-center {
  position: absolute; inset: 0;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  pointer-events: none;
}
.donut-num { font-size: 26px; font-weight: 700; color: #e5e7eb; line-height: 1; }
.donut-label { font-size: 10px; color: #94a3b8; letter-spacing: 1px; margin-top: 4px; }
.donut-legend {
  display: flex; flex-direction: column; gap: 4px;
  font-size: 11px; color: #94a3b8;
}
.donut-legend span { display: flex; align-items: center; gap: 6px; }
.donut-legend .dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }
.donut-legend .dot.healthy { background: #22c55e; }
.donut-legend .dot.offline { background: #94a3b8; }
.donut-legend .dot.alarm { background: #ef4444; }

/* biz / ops 卡片 (4 列) */
.grid-4 {
  display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px;
}
.kpi-card {
  padding: 12px 14px; background: rgba(255,255,255,0.03);
  border: 1px solid rgba(255,255,255,0.05); border-radius: 8px;
  display: flex; flex-direction: column; gap: 4px;
  transition: background 0.2s;
}
.kpi-card:hover { background: rgba(255,255,255,0.06); }
.kpi-num {
  font-size: 26px; font-weight: 700; line-height: 1; color: #e5e7eb;
}
.kpi-num.healthy { color: #22c55e; }
.kpi-num.offline { color: #94a3b8; }
.kpi-num.alarm { color: #ef4444; }
.kpi-num.pending { color: #f59e0b; }
.kpi-label { font-size: 11px; color: #94a3b8; }

/* 24h 趋势 */
.trend-block { display: flex; flex-direction: column; gap: 6px; margin-top: 4px; }
.trend-label { font-size: 11px; color: #94a3b8; }
.trend-chart {
  height: 64px; display: flex; align-items: flex-end; gap: 2px;
  padding: 4px 0;
}
.trend-item {
  flex: 1; background: linear-gradient(180deg, #06b6d4, rgba(6,182,212,0.2));
  border-radius: 2px 2px 0 0; min-height: 3px;
  transition: height 0.4s ease, background 0.2s;
}
.trend-item:hover { background: linear-gradient(180deg, #f59e0b, rgba(245,158,11,0.3)); }

/* 系统健康度明细 */
.systems-block { display: flex; flex-direction: column; gap: 4px; margin-top: 8px; }
.sys-list { display: flex; flex-direction: column; gap: 4px; }
.sys-row {
  display: flex; justify-content: space-between; align-items: center;
  padding: 8px 12px; background: rgba(255,255,255,0.02);
  border-radius: 6px;
  transition: background 0.2s;
}
.sys-row:hover { background: rgba(255,255,255,0.05); }
.sys-info { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.sys-name {
  font-size: 12px; color: #e5e7eb;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.sys-meta { font-size: 10px; color: #64748b; }
.sys-score {
  font-size: 18px; font-weight: 700; min-width: 36px; text-align: right;
}

/* 活跃告警列表 */
.alarm-list { display: flex; flex-direction: column; gap: 6px; }
.alarm-item {
  display: flex; align-items: center; gap: 10px;
  padding: 8px 10px; background: rgba(255,255,255,0.02);
  border-radius: 6px; transition: background 0.2s;
}
.alarm-item:hover { background: rgba(255,255,255,0.05); }
.alarm-sev { width: 3px; height: 26px; border-radius: 2px; flex-shrink: 0; }
.alarm-sev.sev-critical { background: #ef4444; }
.alarm-sev.sev-high { background: #f59e0b; }
.alarm-sev.sev-medium { background: #eab308; }
.alarm-sev.sev-low { background: #06b6d4; }
.alarm-info { flex: 1; min-width: 0; }
.alarm-name {
  font-size: 12px; color: #e5e7eb;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.alarm-meta { font-size: 10px; color: #64748b; margin-top: 2px; }

.map-state {
  position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%);
  color: #94a3b8; font-size: 14px;
  padding: 12px 20px; background: rgba(15,20,36,0.85); border-radius: 8px;
  border: 1px solid rgba(255,255,255,0.1);
}
.mode-placeholder {
  position: absolute; inset: 0;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  gap: 12px; color: #94a3b8;
}
.placeholder-icon { color: #475569; opacity: 0.5; }
.mode-placeholder h2 { margin: 8px 0 0; font-size: 26px; color: #e5e7eb; font-weight: 500; }
.mode-placeholder p { margin: 0; font-size: 13px; }

.lock-overlay {
  position: absolute; inset: 0;
  background: rgba(10, 14, 26, 0.95); backdrop-filter: blur(8px);
  display: flex; align-items: center; justify-content: center; z-index: 100;
}
.lock-card {
  background: #0f1424; border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 12px; padding: 32px 40px; max-width: 420px;
  display: flex; flex-direction: column; align-items: center; gap: 12px;
  text-align: center;
}
.lock-icon { color: #f59e0b; }
.lock-card h3 { margin: 0; color: #e5e7eb; font-size: 18px; }
.lock-card p { margin: 0; color: #94a3b8; font-size: 13px; line-height: 1.6; }
.btn-reload {
  margin-top: 12px; padding: 8px 20px; border-radius: 6px; border: none;
  background: #06b6d4; color: white; font-size: 13px; cursor: pointer;
}
.btn-reload:hover { background: #0891b2; }
</style>

<style>
/* Sprint 3 T1: 区域 marker 全局样式 (AMap marker content 不受 scoped 限制) */
.area-label {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 4px 10px; background: rgba(15, 20, 36, 0.9);
  border: 1px solid rgba(6, 182, 212, 0.3); border-radius: 16px;
  color: #e5e7eb; font-size: 12px; font-weight: 500;
  white-space: nowrap;
  box-shadow: 0 2px 8px rgba(0,0,0,0.3);
}
.area-label .name { color: #e5e7eb; }
.area-label .sev-dot {
  width: 7px; height: 7px; border-radius: 50%;
  animation: sev-pulse 1.5s ease-in-out infinite;
}
.sev-dot.critical { background: #ef4444; box-shadow: 0 0 8px #ef4444; }
.sev-dot.high { background: #f59e0b; box-shadow: 0 0 8px #f59e0b; }
.sev-dot.medium { background: #eab308; box-shadow: 0 0 6px #eab308; }
.sev-dot.low { background: #06b6d4; }
@keyframes sev-pulse { 50% { opacity: 0.5; } }
</style>

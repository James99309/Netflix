<!--
  Sprint 2: 项目总览大屏 (独立路由 /overview-screen, 无 MainLayout).
  顶部 60px bar + 主体区 (S3 地图 / S4 拓扑 占位).
-->
<template>
  <div class="overview-screen" :style="screenStyle">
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
        <button @click="enterIndoor" title="室内楼层模式">
          <Building2 :size="22" />
          <span class="ms-label">室内</span>
        </button>
      </div>

      <div v-show="mode === 'map'" class="map-wrap">
        <div ref="mapEl" class="map-canvas"></div>
        <!-- T4c v2: 改用 AMap.GroundImage 原生图层 (3D 视角正确透视) -->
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
                  <h2>{{ selectedArea ? `区域：${selectedArea.name}` : '项目总览' }}</h2>
                  <button v-if="selectedArea" class="area-clear-badge"
                          @click="clearAreaSelection"
                          title="取消区域筛选, 回到项目总览">
                    <X :size="12" /> 全项目
                  </button>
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

            <!-- 实时遥测 (S7 接入: 多选 + 2x2 widget + localStorage 持久化, 全局/区域分开) -->
            <section class="panel-section telemetry">
              <OverviewRealtimePanel v-if="projectId"
                                      :project-id="projectId"
                                      :area-id="selectedAreaId" />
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

            <!-- AREA_COMPARE_CHART: 区域横向比较 ECharts -->
            <section class="panel-section compare">
              <h3>区域横向比较</h3>
              <div v-if="!areaCompare" class="section-loading">加载中…</div>
              <div v-else-if="!areaCompare.length" class="section-empty">暂无区域数据</div>
              <v-chart v-else class="compare-chart" :option="compareChartOption" autoresize />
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

    <!-- T1.1: 进入室内的渐黑过渡蒙层 -->
    <div v-if="transitioning" class="transition-overlay"
         :class="{ 'fade-black': blackOut, 'vignette': vignetteOn }"
         :style="vignetteOn ? `--vx: ${vignetteCenter.x}%; --vy: ${vignetteCenter.y}%` : ''"></div>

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
import { ref, computed, onMounted, onUnmounted, watch, nextTick, defineAsyncComponent } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '../api'
import { Map, Network, Maximize2, Minimize2, X, Lock, ChevronLeft, ChevronRight, Building2 } from 'lucide-vue-next'
// S8 perf: TopologyView 只在切到 topo 模式时加载, 默认 map 模式不下载 X6 + 拓扑代码 (~250KB 推迟)
const TopologyView = defineAsyncComponent(() => import('../components/TopologyView.vue'))
import OverviewRealtimePanel from '../components/OverviewRealtimePanel.vue'

// T3d: ECharts 按需引入 (vue-echarts 8 + echarts 6)
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { BarChart, LineChart, PieChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent } from 'echarts/components'
import VChart from 'vue-echarts'
use([CanvasRenderer, BarChart, LineChart, PieChart, GridComponent, TooltipComponent, LegendComponent])

const route = useRoute()
const projectId = computed(() => Number(route.query.project_id) || null)

// Sprint 3 T1: 地图状态 (T4b 光幕方案放弃, 回退 AMap.Polygon 描边, 保留 3D 地图)
const mapEl = ref(null)
let map = null
const polygons = []
const markers = []
// 5.13 screen-space hit-test: hover 状态由手算 point-in-polygon (屏幕像素) 维护, 严格匹配 3D 透视下的视觉边界
let hoveredPoly = null
let mapHandlersInstalled = false

// T4c v2: 区域基准层图纸叠加 - 用 AMap.GroundImage 原生图层 (3D 视角下自动透视)
//   存放: { areaId → { layer: AMap.GroundImage, imgUrl: blob URL } } 用于增量/清理
const groundImages = new globalThis.Map()

// Sprint 3 F (2026-05-12): SSE 实时推送
let sse = null
let sseRetryTimer = null
const SSE_RETRY_MS = 5000

function connectSSE() {
  if (!projectId.value || locked.value) return
  if (sse && sse.readyState !== 2 /* CLOSED */) return
  const token = localStorage.getItem('netflex_token')
  if (!token) return
  const url = `/api/realtime/stream?project_id=${projectId.value}&jwt=${encodeURIComponent(token)}`
  try { sse = new EventSource(url) } catch (e) { sse = null; return }
  sse.addEventListener('ready', () => { console.log('[SSE] connected') })
  sse.addEventListener('message', (e) => {
    let msg
    try { msg = JSON.parse(e.data) } catch { return }
    if (msg.type === 'alarm.new') {
      console.log('[SSE] alarm.new', msg.data)
      loadActiveAlarms(); loadAlarmStats(); loadTopAlarms(); loadKpiCards()
    } else if (msg.type === 'alarm.handled' || msg.type === 'alarm.cleared') {
      console.log('[SSE]', msg.type, msg.data)
      loadActiveAlarms(); loadAlarmStats()
    }
  })
  sse.onerror = () => {
    console.warn('[SSE] error, retry in 5s')
    try { sse?.close() } catch (_) {}
    sse = null
    if (!sseRetryTimer && !locked.value) {
      sseRetryTimer = setTimeout(() => { sseRetryTimer = null; connectSSE() }, SSE_RETRY_MS)
    }
  }
}

function disconnectSSE() {
  if (sseRetryTimer) { clearTimeout(sseRetryTimer); sseRetryTimer = null }
  if (sse) { try { sse.close() } catch (_) {}; sse = null }
}

// Sprint 3 E (2026-05-12): 1920×1080 自适应 - 整体 transform: scale + 居中
// 5.13 改 (stretch 留下 ECharts/数字/文字纵向拉伸的副作用) →
// 5.13 再改: 统一缩放 (Math.min, 圆环/字体不变形) + 把设计画布尺寸反推为 视口/scale,
//   transform 后正好占满窗口无黑边. 内层布局已经全部用 absolute right:X / inset:0 / vw, 自适应新尺寸.
const viewW = ref(typeof window !== 'undefined' ? window.innerWidth : 1920)
const viewH = ref(typeof window !== 'undefined' ? window.innerHeight : 1080)
const screenScaleX = computed(() => viewW.value / 1920)
const screenScaleY = computed(() => viewH.value / 1080)
// 统一缩放比 (二轴中较小者, 保证不拉伸)
const screenScale = computed(() => Math.min(screenScaleX.value, screenScaleY.value) || 1)
const screenStyle = computed(() => {
  const s = screenScale.value
  // 设计画布的实际尺寸 = 视口 / 缩放比; transform scale s 后恰好等于视口, 无留白也不变形
  // 例: 21:9 (2560×1080) 时 s=1.0, 画布 2560×1080 (横向多 640px 空间, 由 .info-panel-v2 (50vw) / .map-wrap (inset:0) 自然吃掉)
  // 例: 16:10 (1920×1200) 时 s=1.0, 画布 1920×1200 (纵向多 120px, 由 inset:0 / bottom:20 等吃掉)
  return {
    width: `${viewW.value / s}px`,
    height: `${viewH.value / s}px`,
    transform: `scale(${s})`,
    transformOrigin: '0 0',
    position: 'fixed',
    top: '0',
    left: '0',
  }
})
function updateViewport() {
  viewW.value = window.innerWidth
  viewH.value = window.innerHeight
}
const areas = ref([])
const mapLoading = ref(false)

// 5.13 区域筛选: 单击 polygon 时把右侧总览数据缩到该区域; 再次单击 / 点空白处取消
const selectedAreaId = ref(null)
const selectedArea = computed(() =>
  selectedAreaId.value ? areas.value.find(a => a.id === selectedAreaId.value) || null : null
)
function _withArea(url) {
  if (!selectedAreaId.value) return url
  const sep = url.includes('?') ? '&' : '?'
  return `${url}${sep}area_id=${selectedAreaId.value}`
}
function selectArea(a) {
  if (!a || !a.id) return
  if (selectedAreaId.value === a.id) {
    clearAreaSelection()
    return
  }
  selectedAreaId.value = a.id
  refreshAreaScopedData()
  _refreshAreaHighlight()
}
function clearAreaSelection() {
  if (!selectedAreaId.value) return
  selectedAreaId.value = null
  refreshAreaScopedData()
  _refreshAreaHighlight()
}
function _refreshAreaHighlight() {
  for (const p of polygons) {
    if (!p?._areaRef) continue
    if (p._areaRef.id === selectedAreaId.value) {
      try {
        p.setOptions({
          strokeColor: '#06b6d4',
          strokeWeight: 5,
          strokeOpacity: 1,
          fillOpacity: Math.min(0.75, (p._origStyle.fillOpacity || 0.3) + 0.35),
        })
      } catch (_) {}
    } else {
      try { p.setOptions(p._origStyle) } catch (_) {}
    }
  }
}
function refreshAreaScopedData() {
  // 重新拉受 area_id 影响的 5 个 API
  loadKpiCards()
  loadTopAlarms()
  loadActiveAlarms()
  loadAlarmStats()
  loadProjectHealth()
}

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
// 区域描边配色 (T4b 光幕方案放弃, 回 2D Polygon)
const SEVERITY_STYLE = {
  critical: { fillColor: '#ef4444', strokeColor: '#dc2626', opacity: 0.45 },
  high:     { fillColor: '#f59e0b', strokeColor: '#d97706', opacity: 0.40 },
  medium:   { fillColor: '#eab308', strokeColor: '#ca8a04', opacity: 0.35 },
  low:      { fillColor: '#06b6d4', strokeColor: '#0891b2', opacity: 0.30 },
  normal:   { fillColor: '#06b6d4', strokeColor: '#0891b2', opacity: 0.25 },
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
    loadAreas().then(() => drawAreas(false)),  // T4b v2: 刷新不复位视角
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
    alarmStats.value = await api.get(_withArea(`/api/alarms/stats?project_id=${projectId.value}`))
  } catch (e) {
    if (e?.status === 401) locked.value = true
    else alarmStats.value = { status_counts: {}, trend_24h: [], dev_healthy: 0, dev_offline: 0, dev_alarm: 0 }
  }
}

// T4c v3 (2026-05-12): 区域基准层图纸 - 用 AMap.ImageLayer (2.0 默认加载, 替代废弃的 GroundImage)
//   ImageLayer 是原生 WebGL 地面图层, 3D 视角自动透视, 不用 plugin
//   T4c v4: 加 canvas 预裁切 - 按 boundary_polygon 把图纸外区域抹成透明, 解决矩形多余露出

// 把图片按 boundary_polygon (地理坐标) 裁成 PNG (图外 alpha=0) + rotate 度预旋转
//   lt: { sw, ne, rotate } - 图片地理 bounds + 旋转角度
//   polygonGeo: [[lng,lat], ...] - 区域边界 (地理坐标)
//   语义对齐 MapManagement.vue: img 在 sw/ne 矩形内以中心点旋转 rotate 度
async function clipImageByPolygon(srcUrl, imgW, imgH, polygonGeo, lt) {
  const rotate = Number(lt?.rotate) || 0
  const hasPoly = Array.isArray(polygonGeo) && polygonGeo.length >= 3
  if (!hasPoly && !rotate) return srcUrl  // 既不裁也不转 → 直接用原图
  const img = new Image()
  await new Promise((res) => { img.onload = res; img.onerror = res; img.src = srcUrl })
  const canvas = document.createElement('canvas')
  canvas.width = imgW; canvas.height = imgH
  const ctx = canvas.getContext('2d')
  if (!ctx) return srcUrl
  const swLng = lt.sw[0], swLat = lt.sw[1]
  const neLng = lt.ne[0], neLat = lt.ne[1]
  const dLng = (neLng - swLng) || 1
  const dLat = (neLat - swLat) || 1

  // 1. 按 boundary_polygon (地理 → 像素, 基于 sw/ne) 做 clip
  if (hasPoly) {
    ctx.beginPath()
    polygonGeo.forEach((pt, i) => {
      const lng = Array.isArray(pt) ? pt[0] : pt.lng
      const lat = Array.isArray(pt) ? pt[1] : pt.lat
      const px = (lng - swLng) / dLng * imgW
      const py = (neLat - lat) / dLat * imgH
      if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py)
    })
    ctx.closePath()
    ctx.clip()
  }

  // 2. 围绕画布中心旋转 rotate 度后绘制 (对齐 MapManagement.vue 的 transform: rotate)
  ctx.save()
  ctx.translate(imgW / 2, imgH / 2)
  ctx.rotate(rotate * Math.PI / 180)
  ctx.translate(-imgW / 2, -imgH / 2)
  ctx.drawImage(img, 0, 0, imgW, imgH)
  ctx.restore()

  return await new Promise(resolve => {
    canvas.toBlob(blob => resolve(blob ? URL.createObjectURL(blob) : srcUrl), 'image/png')
  })
}

async function loadAreaOverlays() {
  if (!map || !window.AMap || !projectId.value) return
  const Ctor = window.AMap.ImageLayer
  if (!Ctor) {
    console.warn('[T4c] AMap.ImageLayer 不可用')
    return
  }
  let list = []
  try {
    list = await api.get('/api/areas')
    if (!Array.isArray(list)) list = list?.items || []
  } catch (e) {
    if (e?.status === 401) locked.value = true
    return
  }
  const token = localStorage.getItem('netflex_token')
  let added = 0
  for (const area of list) {
    if (area.project_id && area.project_id !== projectId.value) continue
    if (groundImages.has(area.id)) continue
    const lt = area.layerTransform
    if (!Array.isArray(lt?.sw) || !Array.isArray(lt?.ne)) continue
    const floors = area.floors || []
    if (!floors.length) continue
    const sorted = [...floors].sort((a, b) => (a.floor_num ?? 999) - (b.floor_num ?? 999))
    const basis = sorted.find(f => f.is_basis) || sorted.find(f => f.floor_num === 1) || sorted[0]
    if (!basis) continue
    try {
      const resp = await fetch(`/api/floors/${basis.id}/image`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      })
      if (!resp.ok) { console.warn('[T4c] 拉图纸失败', basis.id, resp.status); continue }
      const blob = await resp.blob()
      const rawUrl = URL.createObjectURL(blob)
      // 取自然尺寸
      const _img = new Image()
      await new Promise(res => { _img.onload = res; _img.onerror = res; _img.src = rawUrl })
      const imgW = _img.naturalWidth || basis.image_width || 1000
      const imgH = _img.naturalHeight || basis.image_height || 1000
      // T4c v4: 按 boundary_polygon 裁切, 图外透明
      const polyGeo = area.boundary_polygon || area.boundaryPolygon || []
      const clippedUrl = await clipImageByPolygon(rawUrl, imgW, imgH, polyGeo, lt)
      if (clippedUrl !== rawUrl) {
        try { URL.revokeObjectURL(rawUrl) } catch (_) {}
      }
      const bounds = new window.AMap.Bounds(
        new window.AMap.LngLat(lt.sw[0], lt.sw[1]),
        new window.AMap.LngLat(lt.ne[0], lt.ne[1]),
      )
      const layer = new Ctor({
        url: clippedUrl,
        bounds,
        opacity: 1,
        zIndex: 130,
      })
      map.add(layer)
      groundImages.set(area.id, { layer, imgUrl: clippedUrl })
      added++
      console.log('[T4c] ImageLayer added', area.id, area.name, 'clipped=' + (clippedUrl !== rawUrl))
    } catch (err) { console.warn('[T4c] overlay 失败', area.id, err) }
  }
  console.log('[T4c] 加载完成, 共', added, '个图纸')
}

// Sprint 3 B (2026-05-12): 拉业务 5 卡聚合数据
async function loadKpiCards() {
  if (!projectId.value) return
  try {
    bizCards.value = await api.get(_withArea(`/api/overview/kpi-cards/${projectId.value}`))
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
    topAlarmsList.value = await api.get(_withArea(`/api/overview/top-alarms/${projectId.value}?limit=10&hours=24`))
  } catch (e) {
    if (e?.status === 401) locked.value = true
    else topAlarmsList.value = []
  }
}

// T3c: 拉活跃告警列表 (pending/processing)
async function loadActiveAlarms() {
  if (!projectId.value) return
  try {
    const data = await api.get(_withArea(`/api/alarms?project_id=${projectId.value}&real_time=1&page_size=15`))
    activeAlarms.value = data.items || []
  } catch (e) {
    if (e?.status === 401) locked.value = true
    else activeAlarms.value = []
  }
}

// AREA_COMPARE_CHART: 区域横向比较数据
const areaCompare = ref(null)
async function loadAreaCompare() {
  if (!projectId.value) return
  try {
    areaCompare.value = await api.get(`/api/overview/area-compare/${projectId.value}`)
  } catch (_) {
    areaCompare.value = []
  }
}
const compareChartOption = computed(() => {
  const arr = areaCompare.value || []
  if (!arr.length) return {}
  const names = arr.map(a => a.name)
  // 正向归一化: 每个维度以各自最大值=100 映射, tooltip 给原值
  const maxOf = k => Math.max(1, ...arr.map(a => a[k] || 0))
  const norm = (k) => {
    const m = maxOf(k)
    return arr.map(a => Number((((a[k] || 0) / m) * 100).toFixed(1)))
  }
  return {
    backgroundColor: 'transparent',
    tooltip: {
      trigger: 'axis', axisPointer: { type: 'shadow' },
      backgroundColor: 'rgba(15, 23, 42, 0.95)', borderColor: 'rgba(6, 182, 212, 0.4)', borderWidth: 1,
      textStyle: { color: '#e5e7eb', fontSize: 11 },
      formatter: (params) => {
        if (!params?.length) return ''
        const idx = params[0].dataIndex
        const a = arr[idx]
        const rows = [
          ['设备数', a.device_total],
          ['在线率', `${a.online_rate}%`],
          ['告警总', a.alarm_total],
          ['健康度', a.health_score],
          ['人员数', a.personnel_count],
        ].map(r => `<div style="display:flex;justify-content:space-between;gap:18px"><span>${r[0]}</span><b>${r[1]}</b></div>`).join('')
        return `<div style="font-weight:600;color:#67e8f9;margin-bottom:4px">${a.name}</div>${rows}`
      },
    },
    legend: {
      data: ['设备数','在线率','告警数','健康度','人员数'],
      textStyle: { color: '#94a3b8', fontSize: 10 }, top: 0, itemWidth: 10, itemHeight: 8, itemGap: 8,
    },
    grid: { left: 10, right: 10, bottom: 24, top: 28, containLabel: true },
    xAxis: {
      type: 'category', data: names,
      axisLine: { lineStyle: { color: 'rgba(255,255,255,0.12)' } },
      axisLabel: { color: '#cbd5e1', fontSize: 10, interval: 0, rotate: names.length > 4 ? 25 : 0 },
    },
    yAxis: {
      type: 'value', max: 100, min: 0,
      axisLine: { show: false }, axisTick: { show: false },
      splitLine: { lineStyle: { color: 'rgba(255,255,255,0.05)' } },
      axisLabel: { color: '#64748b', fontSize: 10, formatter: '{value}%' },
    },
    series: [
      { name: '设备数', type: 'bar', data: norm('device_total'),
        itemStyle: { color: '#06b6d4', borderRadius: [3,3,0,0] }, barCategoryGap: '35%' },
      { name: '在线率', type: 'bar', data: arr.map(a => a.online_rate || 0),
        itemStyle: { color: '#10b981', borderRadius: [3,3,0,0] } },
      { name: '告警数', type: 'bar', data: norm('alarm_total'),
        itemStyle: { color: '#ef4444', borderRadius: [3,3,0,0] } },
      { name: '健康度', type: 'bar', data: arr.map(a => a.health_score || 0),
        itemStyle: { color: '#a855f7', borderRadius: [3,3,0,0] } },
      { name: '人员数', type: 'bar', data: norm('personnel_count'),
        itemStyle: { color: '#fcd34d', borderRadius: [3,3,0,0] } },
    ],
  }
})
// T3a: 拉项目健康度
async function loadProjectHealth() {
  if (!projectId.value) return
  try {
    projectHealth.value = await api.get(_withArea(`/api/overview/health/${projectId.value}`))
    updatedAt.value = Date.now()  // T4a
  } catch (e) {
    if (e?.status === 401) locked.value = true
  }
}

async function initMapWhenReady() {
  for (let i = 0; i < 50; i++) {
    if (window.AMap && window.AMap.Map) break
    await new Promise(r => setTimeout(r, 100))
  }
  if (!window.AMap || !window.AMap.Map) {
    console.error('AMap SDK 加载失败')
    return
  }
  initMap()
  await loadAreas()
  drawAreas(true)  // 初始进入页面 fit 一次
}

// 5.13 screen-space helpers ────────────────────────────────────────
// 把 polygon 的地理边界点用 map.lngLatToContainer 投影到屏幕像素, 然后 2D point-in-polygon 测试
// 这样 hover/click 命中区域 = 视觉上画出来的多边形, 跟 3D 透视下的镜头姿态完全一致
//
// 重要: AMap.Map.lngLatToContainer 在不同版本对 [lng, lat] 数组兼容不一致
//   (2.0 部分子版本静默退化为 null) → 这里把每个点强转成 AMap.LngLat 实例
//   并在 drawAreas 后预投影一次缓存到 poly._screenPath, 鼠标移动时不需要每像素 reproject
function _projectPath(lnglatPath) {
  if (!map || !window.AMap || !Array.isArray(lnglatPath)) return null
  const out = []
  for (const pt of lnglatPath) {
    const lng = Array.isArray(pt) ? pt[0] : pt?.lng ?? pt?.[0]
    const lat = Array.isArray(pt) ? pt[1] : pt?.lat ?? pt?.[1]
    if (typeof lng !== 'number' || typeof lat !== 'number') return null
    let pix
    try { pix = map.lngLatToContainer(new window.AMap.LngLat(lng, lat)) } catch (_) { return null }
    if (!pix || typeof pix.x !== 'number' || typeof pix.y !== 'number') return null
    out.push({ x: pix.x, y: pix.y })
  }
  return out.length >= 3 ? out : null
}

function _pixInScreenPath(px, py, path) {
  if (!Array.isArray(path) || path.length < 3) return false
  let inside = false
  const n = path.length
  for (let i = 0, j = n - 1; i < n; j = i++) {
    const xi = path[i].x, yi = path[i].y, xj = path[j].x, yj = path[j].y
    const intersect = ((yi > py) !== (yj > py)) &&
                      (px < ((xj - xi) * (py - yi)) / (yj - yi) + xi)
    if (intersect) inside = !inside
  }
  return inside
}

// 每次 mousemove 投影一遍 (视角可能在移动, 不能用 drawAreas 时缓存的)
// 用 frame-local cache 避免同 tick 多次 reproject 同一 poly
function _findPolyAtPixel(px, py) {
  const cache = new globalThis.Map()
  for (const p of polygons) {
    const lnglatPath = p?._areaRef?.boundary_polygon
    if (!lnglatPath) continue
    let screenPath = cache.get(p)
    if (!screenPath) {
      screenPath = _projectPath(lnglatPath)
      if (screenPath) cache.set(p, screenPath)
    }
    if (screenPath && _pixInScreenPath(px, py, screenPath)) return p
  }
  return null
}

function _applyHoverStyle(poly) {
  if (!poly || !poly._origStyle) return
  if (selectedAreaId.value === poly._areaRef?.id) return
  try {
    poly.setOptions({
      strokeColor: '#67e8f9',
      strokeWeight: 4,
      strokeOpacity: 1,
      fillOpacity: Math.min(0.65, (poly._origStyle.fillOpacity || 0.3) + 0.2),
    })
  } catch (_) {}
}

function _restorePolyStyle(poly) {
  if (!poly || !poly._origStyle) return
  if (selectedAreaId.value === poly._areaRef?.id) return
  try { poly.setOptions(poly._origStyle) } catch (_) {}
}

// 5.13 中键拖动 = 旋转 + 俯仰 (替代 AMap 默认右键旋转)
function _setupMiddleMouseRotate() {
  if (!mapEl.value || !map) return
  let dragging = false
  let sX = 0, sY = 0, sRot = 0, sPitch = 50

  mapEl.value.addEventListener('mousedown', (e) => {
    if (e.button !== 1) return   // 仅响应中键
    e.preventDefault()
    dragging = true
    sX = e.clientX; sY = e.clientY
    try { sRot = map.getRotation ? map.getRotation() : 0 } catch (_) { sRot = 0 }
    try { sPitch = map.getPitch ? map.getPitch() : 50 } catch (_) { sPitch = 50 }
  })
  window.addEventListener('mousemove', (e) => {
    if (!dragging) return
    e.preventDefault()
    const dx = e.clientX - sX
    const dy = e.clientY - sY
    // x → 偏航 (yaw); y → 俯仰 (pitch), AMap pitch 范围 [0, 83]
    // 5.13: 水平方向反向 — 拖动方向 = 地图旋转方向 (左拖 = 地图向左转)
    try { map.setRotation && map.setRotation(sRot - dx * 0.5) } catch (_) {}
    try { map.setPitch && map.setPitch(Math.max(0, Math.min(83, sPitch - dy * 0.3))) } catch (_) {}
  })
  window.addEventListener('mouseup', (e) => {
    if (e.button === 1) dragging = false
  })
  // 用户改用中键后, 右键点空白处会冒出浏览器原生菜单 → 屏蔽掉
  mapEl.value.addEventListener('contextmenu', (e) => e.preventDefault())
}

function _installMapHandlers() {
  if (!map || mapHandlersInstalled) return
  mapHandlersInstalled = true

  map.on('mousemove', (e) => {
    if (!mapEl.value) return
    const px = e?.pixel?.x, py = e?.pixel?.y
    if (px == null) return
    const poly = _findPolyAtPixel(px, py)
    if (poly === hoveredPoly) return
    if (hoveredPoly) _restorePolyStyle(hoveredPoly)
    if (poly) _applyHoverStyle(poly)
    hoveredPoly = poly
    mapEl.value.style.cursor = poly ? 'pointer' : ''
  })

  map.on('click', (e) => {
    const px = e?.pixel?.x, py = e?.pixel?.y
    if (px == null) return
    const poly = _findPolyAtPixel(px, py)
    if (!poly) return
    const a = poly._areaRef
    if (poly._clickTimer) clearTimeout(poly._clickTimer)
    poly._clickTimer = setTimeout(() => {
      poly._clickTimer = null
      selectArea(a)
    }, 250)
  })

  map.on('dblclick', (e) => {
    const px = e?.pixel?.x, py = e?.pixel?.y
    if (px == null) return
    const poly = _findPolyAtPixel(px, py)
    if (!poly) return
    if (poly._clickTimer) { clearTimeout(poly._clickTimer); poly._clickTimer = null }
    enterIndoorViaPolygon(poly._areaRef, poly)
  })

  _setupMiddleMouseRotate()
}

function initMap() {
  if (!mapEl.value || map) return
  map = new window.AMap.Map(mapEl.value, {
    viewMode: '3D',         // 保留 3D 地图视角
    pitch: 50,              // 俯视 50°
    // 5.13: 关掉默认右键旋转 / 俯仰手势, 改用自定义中键拖动 (见 _setupMiddleMouseRotate)
    pitchEnable: false,
    rotateEnable: false,
    dragEnable: true,
    zoomEnable: true,
    keyboardEnable: true,
    doubleClickZoom: false,  // T1.1: 双击 polygon 入室内, 关掉地图自带放大
    zoom: 16,
    center: [121.473701, 31.230416],
    mapStyle: 'amap://styles/dark',
    skyColor: '#0a0e1a',
  })
  _installMapHandlers()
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

function drawAreas(fit = false) {
  if (!map || !window.AMap) return
  // 清旧
  for (const p of polygons) map.remove(p)
  for (const m of markers) map.remove(m)
  polygons.length = 0; markers.length = 0
  hoveredPoly = null   // 5.13 重绘后旧 poly 对象作废, 清掉 hover 引用避免 stale

  for (const a of areas.value) {
    if (!Array.isArray(a.boundary_polygon) || a.boundary_polygon.length < 3) continue
    const style = SEVERITY_STYLE[a.alarm_severity] || SEVERITY_STYLE.normal
    const poly = new window.AMap.Polygon({
      path: a.boundary_polygon,
      strokeColor: style.strokeColor,
      strokeWeight: 2,
      strokeOpacity: 0.9,
      fillColor: style.fillColor,
      fillOpacity: style.opacity,
      // 5.13: 不再用 AMap 内置 cursor:'pointer' (它走自带 ground-plane hit-test, 3D 透视下命中区比视觉边界宽几像素)
      //       cursor 由 _installMapHandlers 里 mousemove + 屏幕空间命中测试统一控制
      bubble: true,   // 让 mousemove / click 冒泡到 map, 我们的 screen-space handler 才能拿到事件
    })
    // HOVER_HIT_V1: 存原始 style 给 mouseout 恢复
    poly._origStyle = {
      strokeColor: style.strokeColor,
      strokeWeight: 2,
      strokeOpacity: 0.9,
      fillColor: style.fillColor,
      fillOpacity: style.opacity,
    }
    poly._areaRef = a   // 5.13 selectedAreaId 高亮反查用
    map.add(poly)
    // 5.13: 不再绑定 poly.on(click/dblclick/mouseover/mouseout) — 全部由 map 级 mousemove/click/dblclick
    //   + 屏幕空间 point-in-polygon 命中测试统一处理 (_installMapHandlers), 严格匹配视觉边界
    polygons.push(poly)

    // 区域名 marker (T4d: 立体效果 - 胶囊 + 针 + 落地光晕)
    const sevLabel = a.alarm_severity === 'normal' ? '' : `<span class="sev-dot ${a.alarm_severity}"></span>`
    const mk = new window.AMap.Marker({
      position: [a.center_lng, a.center_lat],
      // anchor 落在最底部光晕中心, 让光晕"贴地"在 polygon 中心
      offset: new window.AMap.Pixel(-60, -82),
      content: `
        <div class="area-pin-stack">
          <div class="area-label">${sevLabel}<span class="name">${a.name}</span></div>
          <div class="area-pin-stick"></div>
          <div class="area-pin-base"></div>
        </div>
      `,
    })
    map.add(mk)
    markers.push(mk)
  }

  // 仅初始/panel toggle 时 fit, refreshAll 不动视角
  if (fit) fitMapToAreas()
  // 5.13 重绘后保持当前选中区域高亮
  if (selectedAreaId.value) _refreshAreaHighlight()
}

function fitMapToAreas() {
  if (!map || !areas.value?.length) return
  // T3h: 不再用 setFitView (它会立即改变视角导致"跳一下"), 自己算 zoom + center 一次性 setZoomAndCenter
  // bbox 从 areas.value[].boundary_polygon 直接读 (省一次 polygon.getPath 调用)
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

// Sprint 5 T1.1: 进入室内 - 入口 A (点"室内"按钮)
// 镜头推进 (zoom 19 + pitch 65) → 渐黑 → 跳转 → IndoorView 入场 fade
const transitioning = ref(false)
const blackOut = ref(false)

async function enterIndoor() {
  // TIMING_V3_WAIT_THEN_FADE: 当前视口中心推进 zoom 19, 等推进完成再渐黑
  if (!projectId.value || transitioning.value) return
  transitioning.value = true
  blackOut.value = false

  // 1. 当前视口中心推进到最大层级
  try {
    const c = map.getCenter()
    map.setPitch(65)
    map.setZoomAndCenter(19, [c.lng, c.lat])
  } catch (_) {}

  // 2. 等镜头推进动画完成 (AMap 默认 ~600ms)
  await new Promise(r => setTimeout(r, 700))

  // 3. 推进完成 → 渐黑 0.4s → 跳转
  blackOut.value = true
  await new Promise(r => setTimeout(r, 400))

  window.location.href = `/indoor-screen?project_id=${projectId.value}`
}

// Sprint 5 T1.1 阶段 2: 入口 C 双击 polygon
// polygon 高亮 + 全屏 vignette 暗化 + zoom 收缩 → 渐黑 → 跳转
const vignetteOn = ref(false)
const vignetteCenter = ref({ x: 50, y: 50 })

async function enterIndoorViaPolygon(area, poly) {
  // TIMING_V3_WAIT_THEN_FADE: 推进到区域中心后再渐黑
  if (!projectId.value || transitioning.value) return
  transitioning.value = true
  blackOut.value = false
  vignetteOn.value = false

  // 1. polygon 高亮
  if (poly) {
    try {
      poly.setOptions({
        strokeColor: '#67e8f9',
        strokeWeight: 4,
        strokeOpacity: 1,
        fillColor: '#22d3ee',
        fillOpacity: 0.35,
      })
    } catch (_) {}
  }

  // 2. 推进到区域中心 zoom 19 + pitch 65
  try {
    map.setPitch(65)
    map.setZoomAndCenter(19, [area.center_lng, area.center_lat])
  } catch (_) {}

  // 3. 等镜头推进完成 (AMap 默认 ~600ms)
  await new Promise(r => setTimeout(r, 700))

  // 4. 推进完成 → 渐黑 0.4s → 跳转
  blackOut.value = true
  await new Promise(r => setTimeout(r, 400))

  window.location.href = `/indoor-screen?project_id=${projectId.value}&area_id=${area.id}`
}

function onKey(e) {
  if (e.key === 'F11') { e.preventDefault(); toggleFullscreen() }
}

onMounted(() => {
  document.title = '项目总览大屏 — NETFLEX'
  loadProject()
  loadProjectHealth()
  loadAlarmStats()
  loadAreaCompare()
  loadActiveAlarms()
  loadTopAlarms()
  loadKpiCards()
  initMapWhenReady().then(() => loadAreaOverlays())
  connectSSE()  // Sprint 3 F: 启动 SSE 长连接
  // T3c: 面板开合时 + window resize 时重新 fit 地图视野 (不重画 polygon, 只 setFitView)
  watch(panelOpen, () => fitMapToAreas())
  window.addEventListener('resize', fitMapToAreas)
  // Sprint 3 E: 视口变化时更新 scale
  window.addEventListener('resize', updateViewport)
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
  window.removeEventListener('resize', updateViewport)
  stopPageRotation()
  if (nowTimer) clearInterval(nowTimer)
  if (refreshTimer) clearInterval(refreshTimer)  // T4a
  delete window.__nfBigScreenLock
  disconnectSSE()  // Sprint 3 F: 关闭 SSE
  // T4c v2: 移除 GroundImage 图层 + 释放 blob URLs
  for (const { layer, imgUrl } of groundImages.values()) {
    if (map && layer) { try { map.remove(layer) } catch (_) {} }
    if (imgUrl) { try { URL.revokeObjectURL(imgUrl) } catch (_) {} }
  }
  groundImages.clear()
  if (map) { map.destroy(); map = null }
})
</script>

<style scoped>
/* Sprint 5 T1.1: 进入室内的渐黑蒙层 (镜头推进 1s + 渐黑 0.6s) */
.transition-overlay {
  position: fixed; inset: 0; background: #000;
  z-index: 9999; pointer-events: none;
  opacity: 0; transition: opacity 0.4s cubic-bezier(0.4, 0, 0.2, 1);
}
.transition-overlay.fade-black { opacity: 1; background: #000; }
/* T1.1 entry C: vignette 径向暗化, 透出选中区域 */
.transition-overlay.vignette {
  opacity: 1;
  background: radial-gradient(
    ellipse 28% 32% at var(--vx, 50%) var(--vy, 50%),
    transparent 0%,
    rgba(0, 0, 0, 0.4) 35%,
    rgba(0, 0, 0, 0.85) 70%,
    rgba(0, 0, 0, 0.96) 100%
  );
  transition: background 0.6s cubic-bezier(0.4, 0, 0.2, 1), opacity 0.3s ease-out;
}

/* Sprint 3 E: 1920×1080 设计基准 + JS 算 transform: scale, 周边背景由 body 兜底 */
body, html { background: #0a0e1a; margin: 0; padding: 0; }
.overview-screen {
  background: #0a0e1a; color: #e5e7eb;
  display: flex; flex-direction: column;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  overflow: hidden;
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
/* T4c v2: 图纸叠加改用 AMap.GroundImage, 无需 CSS overlay */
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
/* 5.13 区域筛选 badge — 显示当前 scope 是某区域, 点击回到全项目 */
.area-clear-badge {
  display: inline-flex; align-items: center; gap: 4px;
  margin-left: 8px;
  padding: 3px 9px;
  border-radius: 999px;
  border: 1px solid rgba(6,182,212,0.45);
  background: rgba(6,182,212,0.12);
  color: #06b6d4;
  font-size: 11px;
  cursor: pointer;
  transition: all 0.15s;
  font-family: inherit;
}
.area-clear-badge:hover {
  background: rgba(6,182,212,0.22);
  border-color: rgba(6,182,212,0.7);
}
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
  min-height: 36px;  /* 5.13 卡片对齐: 与 .biz-card-ratio (36x36) 等高, 让无环卡 (通话统计) 数字与有环卡 (设备利用) 数字同基线 */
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

/* AREA_COMPARE_CHART: ECharts 容器 */
.compare-chart {
  width: 100%; height: 200px; margin-top: 6px;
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
/* Sprint 3 T1 + T4d: 区域 marker 立体效果 (胶囊 + 针 + 落地光晕) */
.area-pin-stack {
  display: flex; flex-direction: column; align-items: center;
  width: 120px;
  pointer-events: none;  /* HOVER_HIT_V1: 事件穿透到下方 polygon */
}
.area-label {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 4px 10px; background: rgba(15, 20, 36, 0.92);
  border: 1px solid rgba(6, 182, 212, 0.5); border-radius: 16px;
  color: #e5e7eb; font-size: 12px; font-weight: 500;
  white-space: nowrap;
  box-shadow: 0 4px 12px rgba(0,0,0,0.6), 0 0 12px rgba(6,182,212,0.25);
}
.area-label .name { color: #e5e7eb; }
.area-label .sev-dot {
  width: 7px; height: 7px; border-radius: 50%;
  animation: sev-pulse 1.5s ease-in-out infinite;
}
/* T4d: 从胶囊垂直伸下的细针 (顶部 cyan → 底部透明渐变) */
.area-pin-stick {
  width: 1.5px; height: 56px;
  background: linear-gradient(to bottom,
    rgba(6,182,212,0.85) 0%,
    rgba(6,182,212,0.55) 60%,
    rgba(6,182,212,0) 100%);
}
/* T4d: 落地光晕 (脉冲动画) */
.area-pin-base {
  width: 12px; height: 12px; border-radius: 50%;
  background: radial-gradient(circle, rgba(6,182,212,0.9) 0%, rgba(6,182,212,0.4) 50%, rgba(6,182,212,0) 100%);
  animation: pin-base-pulse 1.8s ease-in-out infinite;
}
.sev-dot.critical { background: #ef4444; box-shadow: 0 0 8px #ef4444; }
.sev-dot.high { background: #f59e0b; box-shadow: 0 0 8px #f59e0b; }
.sev-dot.medium { background: #eab308; box-shadow: 0 0 6px #eab308; }
.sev-dot.low { background: #06b6d4; }
@keyframes sev-pulse { 50% { opacity: 0.5; } }
@keyframes pin-base-pulse {
  0%, 100% { transform: scale(1); opacity: 1; }
  50%      { transform: scale(1.6); opacity: 0.5; }
}
</style>

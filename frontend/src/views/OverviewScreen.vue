<!--
  Sprint 2: 项目总览大屏 (独立路由 /overview-screen, 无 MainLayout).
  顶部 60px bar + 主体区 (S3 地图 / S4 拓扑 占位).
-->
<template>
  <div class="overview-screen">
    <header class="top-bar">
      <div class="left">
        <span class="brand">NETFLEX</span>
        <span class="project-name">{{ projectName || '加载中...' }}</span>
      </div>
      <div class="center">
        <div class="mode-switch">
          <button :class="{ active: mode === 'map' }" @click="mode = 'map'">
            <Map :size="14" /> 地图
          </button>
          <button :class="{ active: mode === 'topo' }" @click="mode = 'topo'">
            <Network :size="14" /> 拓扑
          </button>
        </div>
      </div>
      <div class="right">
        <span class="updated">
          <span class="updated-dot" :class="{ active: secAgo < 3 }"></span>
          更新于 {{ updatedHint }}
        </span>
        <button class="icon-btn" @click="toggleFullscreen"
                :title="isFullscreen ? '退出全屏 (F11)' : '全屏 (F11)'">
          <Maximize2 v-if="!isFullscreen" :size="16" />
          <Minimize2 v-else :size="16" />
        </button>
        <button class="icon-btn" @click="exit" title="退出大屏">
          <X :size="16" />
        </button>
      </div>
    </header>

    <main class="content">
      <div v-show="mode === 'map'" class="map-wrap">
        <div ref="mapEl" class="map-canvas"></div>
        <div v-if="mapLoading" class="map-state">地图加载中…</div>
        <div v-else-if="!areas.length" class="map-state">该项目暂无区域</div>

        <!-- T3a: 左上角健康度圆环 -->
        <div v-if="projectHealth" class="health-ring" @click="healthOpen = !healthOpen">
          <svg width="120" height="120" viewBox="0 0 120 120">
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

        <!-- T3b: 底部信息面板 (5 tab) -->
        <div class="info-panel" :class="{ collapsed: !infoPanelOpen }">
          <div class="info-tabs">
            <button v-for="t in INFO_TABS" :key="t.key"
                    :class="['info-tab', { active: infoTab === t.key }]"
                    @click="switchTab(t.key)">
              {{ t.label }}
              <span v-if="t.badge" class="tab-badge">{{ t.badge }}</span>
            </button>
            <button class="info-toggle" @click="infoPanelOpen = !infoPanelOpen"
                    :title="infoPanelOpen ? '收起' : '展开'">
              <ChevronDown v-if="infoPanelOpen" :size="16" />
              <ChevronUp v-else :size="16" />
            </button>
          </div>
          <div class="info-content" v-show="infoPanelOpen">
            <!-- 业务 (占位) -->
            <div v-if="infoTab === 'business'" class="tab-placeholder">
              <p>业务数据 — 人员 / 巡更 / 工单 统计</p>
              <p class="hint">Sprint 后续接 patrol / workorder 聚合 API</p>
            </div>
            <!-- 运维 (真实) -->
            <div v-else-if="infoTab === 'maintenance'" class="tab-maintenance">
              <div v-if="!alarmStats" class="tab-loading">加载中…</div>
              <template v-else>
                <div class="stat-row">
                  <div class="stat-card">
                    <div class="stat-num healthy">{{ alarmStats.dev_healthy }}</div>
                    <div class="stat-label">健康设备</div>
                  </div>
                  <div class="stat-card">
                    <div class="stat-num offline">{{ alarmStats.dev_offline }}</div>
                    <div class="stat-label">离线设备</div>
                  </div>
                  <div class="stat-card">
                    <div class="stat-num alarm">{{ alarmStats.dev_alarm }}</div>
                    <div class="stat-label">告警设备</div>
                  </div>
                  <div class="stat-card">
                    <div class="stat-num">{{ alarmStats.last_24h ?? 0 }}</div>
                    <div class="stat-label">24h 新告警</div>
                  </div>
                  <div class="stat-card">
                    <div class="stat-num pending">{{ pendingCount }}</div>
                    <div class="stat-label">待处理</div>
                  </div>
                </div>
                <div class="trend-bar">
                  <div class="trend-label">24 小时告警趋势</div>
                  <div class="trend-chart">
                    <div v-for="(v, i) in (alarmStats.trend_24h || [])" :key="i"
                         class="trend-bar-item"
                         :style="{ height: trendHeight(v) }"
                         :title="`${23-i}h 前: ${v} 条`"></div>
                  </div>
                </div>
              </template>
            </div>
            <!-- 遥测 (占位) -->
            <div v-else-if="infoTab === 'telemetry'" class="tab-placeholder">
              <p>实时遥测 — 设备参数实时数字 + 时序图</p>
              <p class="hint">Sprint 7 真做, 需先选设备</p>
            </div>
            <!-- 告警 (真实) -->
            <div v-else-if="infoTab === 'alarms'" class="tab-alarms">
              <div v-if="!activeAlarms" class="tab-loading">加载中…</div>
              <div v-else-if="!activeAlarms.length" class="tab-empty">当前无活跃告警 ✓</div>
              <div v-else class="alarm-list">
                <div v-for="a in activeAlarms" :key="a.id" class="alarm-item">
                  <div class="alarm-sev" :class="'sev-' + (a.level || 'medium')"></div>
                  <div class="alarm-info">
                    <div class="alarm-name">{{ a.alarm_name || a.alarm_type }}</div>
                    <div class="alarm-meta">{{ a.device_name || ('设备 #' + a.device_id) }} · {{ formatTime(a.created_at) }}</div>
                  </div>
                </div>
              </div>
            </div>
            <!-- 横比 (占位) -->
            <div v-else-if="infoTab === 'compare'" class="tab-placeholder">
              <p>横向比较 — 区域间同类指标对比</p>
              <p class="hint">Sprint X 真做</p>
            </div>
          </div>
        </div>

        <!-- T3a: 健康度下钻 panel -->
        <transition name="slide-right">
          <div v-if="healthOpen && projectHealth" class="health-panel">
            <div class="panel-head">
              <h3>系统健康度</h3>
              <button class="icon-btn" @click="healthOpen = false"><X :size="14" /></button>
            </div>
            <div class="panel-body">
              <div v-if="!projectHealth.systems?.length" class="empty">该项目暂无系统</div>
              <div v-for="s in projectHealth.systems" :key="s.system_id" class="sys-row">
                <div class="sys-info">
                  <span class="sys-name">{{ s.system_name || ('系统 #' + s.system_id) }}</span>
                  <span class="sys-meta">
                    远端 {{ s.system_weight }} · 设备 {{ s.aggregated_count || 0 }} / {{ s.device_count || 0 }}
                  </span>
                </div>
                <span class="sys-score" :style="{ color: s.grade_color || '#94a3b8' }">
                  {{ s.score ?? '—' }}
                </span>
              </div>
            </div>
          </div>
        </transition>
      </div>
      <div v-show="mode === 'topo'" class="mode-placeholder">
        <Network :size="64" class="placeholder-icon" />
        <h2>拓扑模式</h2>
        <p>Sprint 4 实现: X6 + 一级拓扑 + 自动布局 + 流光线</p>
      </div>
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
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '../api'
import { Map, Network, Maximize2, Minimize2, X, Lock, ChevronDown, ChevronUp } from 'lucide-vue-next'

const route = useRoute()
const projectId = computed(() => Number(route.query.project_id) || null)

// Sprint 3 T1: 地图状态
const mapEl = ref(null)
let map = null
const polygons = []
const markers = []
const areas = ref([])
const mapLoading = ref(false)

// T3b: 信息面板状态
const INFO_TABS = [
  { key: 'business',    label: '业务' },
  { key: 'maintenance', label: '运维' },
  { key: 'telemetry',   label: '遥测' },
  { key: 'alarms',      label: '告警' },
  { key: 'compare',     label: '横比' },
]
const infoPanelOpen = ref(true)
const infoTab = ref('maintenance')
const alarmStats = ref(null)
const activeAlarms = ref(null)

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
  const now = new Date()
  const diff = Math.floor((now - d) / 1000)
  if (diff < 60) return `${diff}秒前`
  if (diff < 3600) return `${Math.floor(diff / 60)}分前`
  if (diff < 86400) return `${Math.floor(diff / 3600)}时前`
  return d.toLocaleString().slice(5, 16)
}

// T3a: 健康度圆环状态
const projectHealth = ref(null)
const healthOpen = ref(false)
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
const SEVERITY_STYLE = {
  critical: { fillColor: '#ef4444', strokeColor: '#dc2626', opacity: 0.45 },
  high:     { fillColor: '#f59e0b', strokeColor: '#d97706', opacity: 0.4 },
  medium:   { fillColor: '#eab308', strokeColor: '#ca8a04', opacity: 0.35 },
  low:      { fillColor: '#06b6d4', strokeColor: '#0891b2', opacity: 0.3 },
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
    loadAreas().then(() => drawAreas()),
    loadProjectHealth(),
    // 当前活跃 tab 的数据也刷一下 (其他 tab 切到时再 lazy load)
    infoTab.value === 'maintenance' ? loadAlarmStats() : Promise.resolve(),
    infoTab.value === 'alarms' ? loadActiveAlarms() : Promise.resolve(),
  ])
}

// T3b: tab 切换 + lazy fetch
async function switchTab(key) {
  infoTab.value = key
  if (!infoPanelOpen.value) infoPanelOpen.value = true
  if (key === 'maintenance' && !alarmStats.value) {
    await loadAlarmStats()
    updatedAt.value = Date.now()
  }
  if (key === 'alarms' && !activeAlarms.value) {
    await loadActiveAlarms()
    updatedAt.value = Date.now()
  }
}

async function loadAlarmStats() {
  if (!projectId.value) return
  try {
    alarmStats.value = await api.get(`/api/alarms/stats?project_id=${projectId.value}`)
  } catch (e) {
    if (e?.status === 401) locked.value = true
    else alarmStats.value = { status_counts: {}, trend_24h: [], dev_healthy: 0, dev_offline: 0, dev_alarm: 0 }
  }
}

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
  // AMap script 已在 index.html 加载, 但可能未 ready, polling 检测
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
  drawAreas()
}

function initMap() {
  if (!mapEl.value || map) return
  map = new window.AMap.Map(mapEl.value, {
    viewMode: '3D',
    pitch: 45,
    pitchEnable: true,
    rotateEnable: true,
    zoom: 16,
    center: [121.473701, 31.230416],
    mapStyle: 'amap://styles/dark',
  })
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
  // 清旧
  for (const p of polygons) map.remove(p)
  for (const m of markers) map.remove(m)
  polygons.length = 0; markers.length = 0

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
      cursor: 'pointer',
    })
    map.add(poly)
    polygons.push(poly)

    // 区域名 marker (顶部)
    const sevLabel = a.alarm_severity === 'normal' ? '' : `<span class="sev-dot ${a.alarm_severity}"></span>`
    const m = new window.AMap.Marker({
      position: [a.center_lng, a.center_lat],
      offset: new window.AMap.Pixel(-60, -16),
      content: `<div class="area-label">${sevLabel}<span class="name">${a.name}</span></div>`,
    })
    map.add(m)
    markers.push(m)
  }

  // setFitView 到全部 polygon
  if (polygons.length > 0) {
    map.setFitView(polygons, false, [80, 80, 80, 80])
  }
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
  loadAlarmStats()  // T3b: 默认 tab=maintenance 预加载
  initMapWhenReady()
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
  if (nowTimer) clearInterval(nowTimer)
  if (refreshTimer) clearInterval(refreshTimer)  // T4a
  delete window.__nfBigScreenLock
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

.top-bar {
  height: 60px; flex-shrink: 0;
  display: grid; grid-template-columns: 1fr auto 1fr;
  align-items: center; padding: 0 24px;
  background: linear-gradient(180deg, #0f1424 0%, #0a0e1a 100%);
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
}
.left { display: flex; align-items: center; gap: 16px; }
.brand {
  font-size: 18px; font-weight: 700; letter-spacing: 1px;
  background: linear-gradient(90deg, #06b6d4, #8b5cf6);
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;
}
.project-name {
  font-size: 14px; padding: 4px 12px;
  background: rgba(255, 255, 255, 0.06); border-radius: 6px;
}

.center { display: flex; justify-content: center; }
.mode-switch {
  display: inline-flex; gap: 4px;
  background: rgba(255, 255, 255, 0.05); border-radius: 8px; padding: 4px;
}
.mode-switch button {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 6px 16px; border-radius: 6px; border: none;
  background: transparent; color: #94a3b8; font-size: 13px; cursor: pointer;
  transition: all 0.2s;
}
.mode-switch button.active {
  background: rgba(6, 182, 212, 0.15); color: #06b6d4;
  box-shadow: 0 0 0 1px rgba(6, 182, 212, 0.3);
}
.mode-switch button:hover:not(.active) {
  background: rgba(255, 255, 255, 0.05); color: #e5e7eb;
}

.right { display: flex; justify-content: flex-end; align-items: center; gap: 12px; }
.updated {
  display: inline-flex; align-items: center; gap: 6px;
  font-size: 12px; color: #94a3b8;
}
.updated-dot {
  width: 6px; height: 6px; border-radius: 50%;
  background: #475569; transition: background 0.3s;
}
.updated-dot.active {
  background: #22c55e; box-shadow: 0 0 8px #22c55e;
  animation: pulse 1s ease-in-out infinite;
}
@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.5; }
}

.icon-btn {
  width: 32px; height: 32px;
  display: inline-flex; align-items: center; justify-content: center;
  border-radius: 6px; border: none;
  background: rgba(255, 255, 255, 0.05); color: #94a3b8; cursor: pointer;
  transition: all 0.2s;
}
.icon-btn:hover {
  background: rgba(255, 255, 255, 0.1); color: #e5e7eb;
}

.content { flex: 1; overflow: hidden; position: relative; }
.map-wrap { position: absolute; inset: 0; }
.map-canvas { width: 100%; height: 100%; }
/* T3b: 底部信息面板 */
.info-panel {
  position: absolute; left: 20px; right: 20px; bottom: 20px; z-index: 10;
  background: rgba(15, 20, 36, 0.92); backdrop-filter: blur(12px);
  border: 1px solid rgba(255,255,255,0.1); border-radius: 12px;
  display: flex; flex-direction: column;
  box-shadow: 0 -4px 24px rgba(0,0,0,0.3);
  transition: all 0.3s ease;
}
.info-panel.collapsed { /* 折叠仅显示 tabs 栏 */ }
.info-tabs {
  display: flex; align-items: center; gap: 4px;
  padding: 8px 12px;
  border-bottom: 1px solid rgba(255,255,255,0.08);
}
.info-panel.collapsed .info-tabs { border-bottom: none; }
.info-tab {
  padding: 6px 14px; border-radius: 6px; border: none;
  background: transparent; color: #94a3b8; font-size: 13px; cursor: pointer;
  display: inline-flex; align-items: center; gap: 6px;
  transition: all 0.2s;
}
.info-tab:hover { background: rgba(255,255,255,0.05); color: #e5e7eb; }
.info-tab.active {
  background: rgba(6,182,212,0.15); color: #06b6d4;
  box-shadow: 0 0 0 1px rgba(6,182,212,0.3);
}
.tab-badge {
  padding: 1px 6px; font-size: 10px; border-radius: 8px;
  background: rgba(239,68,68,0.2); color: #ef4444; font-weight: 600;
}
.info-toggle {
  margin-left: auto; width: 28px; height: 28px;
  border-radius: 6px; border: none; background: rgba(255,255,255,0.05);
  color: #94a3b8; cursor: pointer;
  display: inline-flex; align-items: center; justify-content: center;
}
.info-toggle:hover { background: rgba(255,255,255,0.1); color: #e5e7eb; }
.info-content {
  flex: 1; padding: 16px 20px; overflow-y: auto;
  height: 220px;
}
.tab-placeholder, .tab-loading, .tab-empty {
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  height: 100%; color: #64748b; font-size: 13px; gap: 6px;
}
.tab-placeholder p { margin: 0; }
.tab-placeholder p:first-child { color: #e5e7eb; font-size: 15px; }
.tab-placeholder .hint { font-size: 12px; }

/* 运维 tab */
.stat-row { display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; margin-bottom: 16px; }
.stat-card {
  padding: 12px 14px; background: rgba(255,255,255,0.04);
  border: 1px solid rgba(255,255,255,0.06); border-radius: 8px;
  display: flex; flex-direction: column; gap: 4px;
}
.stat-num { font-size: 26px; font-weight: 700; line-height: 1; color: #e5e7eb; }
.stat-num.healthy { color: #22c55e; }
.stat-num.offline { color: #94a3b8; }
.stat-num.alarm { color: #ef4444; }
.stat-num.pending { color: #f59e0b; }
.stat-label { font-size: 12px; color: #94a3b8; }
.trend-bar { display: flex; flex-direction: column; gap: 6px; }
.trend-label { font-size: 12px; color: #94a3b8; }
.trend-chart {
  height: 80px; display: flex; align-items: flex-end; gap: 2px;
}
.trend-bar-item {
  flex: 1; background: linear-gradient(180deg, #06b6d4, rgba(6,182,212,0.3));
  border-radius: 2px 2px 0 0; min-height: 4px;
  transition: height 0.4s ease;
}
.trend-bar-item:hover { background: linear-gradient(180deg, #f59e0b, rgba(245,158,11,0.3)); }

/* 告警 tab */
.alarm-list { display: flex; flex-direction: column; gap: 8px; }
.alarm-item {
  display: flex; align-items: center; gap: 12px;
  padding: 10px 12px; background: rgba(255,255,255,0.03);
  border-radius: 6px; transition: background 0.2s;
}
.alarm-item:hover { background: rgba(255,255,255,0.06); }
.alarm-sev { width: 4px; height: 28px; border-radius: 2px; flex-shrink: 0; }
.alarm-sev.sev-critical { background: #ef4444; }
.alarm-sev.sev-high { background: #f59e0b; }
.alarm-sev.sev-medium { background: #eab308; }
.alarm-sev.sev-low { background: #06b6d4; }
.alarm-info { flex: 1; min-width: 0; }
.alarm-name {
  font-size: 13px; color: #e5e7eb;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.alarm-meta { font-size: 11px; color: #64748b; margin-top: 2px; }

/* T3a: 左上角健康度圆环 */
.health-ring {
  position: absolute; top: 20px; left: 20px; z-index: 10;
  width: 120px; height: 120px; cursor: pointer;
  filter: drop-shadow(0 0 12px rgba(6,182,212,0.3));
  transition: transform 0.2s;
}
.health-ring:hover { transform: scale(1.05); }
.health-num {
  position: absolute; inset: 0;
  display: flex; align-items: center; justify-content: center;
  font-size: 36px; font-weight: 700; line-height: 1;
  margin-top: -8px; pointer-events: none;
}
.health-grade {
  position: absolute; bottom: 24px; left: 0; right: 0;
  text-align: center; font-size: 12px; color: #94a3b8;
  pointer-events: none; letter-spacing: 1px;
}

/* T3a: 健康度下钻 panel */
.health-panel {
  position: absolute; top: 20px; right: 20px; z-index: 10;
  width: 320px; max-height: calc(100% - 40px);
  background: rgba(15, 20, 36, 0.92); backdrop-filter: blur(12px);
  border: 1px solid rgba(255,255,255,0.1); border-radius: 12px;
  display: flex; flex-direction: column; overflow: hidden;
  box-shadow: 0 8px 32px rgba(0,0,0,0.4);
}
.panel-head {
  display: flex; justify-content: space-between; align-items: center;
  padding: 14px 16px; border-bottom: 1px solid rgba(255,255,255,0.08);
}
.panel-head h3 { margin: 0; font-size: 14px; font-weight: 600; color: #e5e7eb; }
.panel-body { flex: 1; overflow-y: auto; padding: 8px; }
.panel-body .empty {
  padding: 24px; text-align: center; color: #64748b; font-size: 13px;
}
.sys-row {
  display: flex; justify-content: space-between; align-items: center;
  padding: 10px 12px; border-radius: 6px;
  transition: background 0.2s;
}
.sys-row:hover { background: rgba(255,255,255,0.04); }
.sys-info { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
.sys-name {
  font-size: 13px; color: #e5e7eb;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.sys-meta { font-size: 11px; color: #64748b; }
.sys-score {
  font-size: 20px; font-weight: 700; min-width: 48px; text-align: right;
}

/* T3a: panel slide 动画 */
.slide-right-enter-from, .slide-right-leave-to {
  opacity: 0; transform: translateX(20px);
}
.slide-right-enter-active, .slide-right-leave-active {
  transition: opacity 0.25s ease, transform 0.25s ease;
}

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

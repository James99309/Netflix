<!--
  Sprint 2: 项目总览大屏 (独立路由 /overview-screen, 无 MainLayout).
  顶部 60px bar + 主体区 (S3 地图 / S4 拓扑 占位).
-->
<template>
  <div class="overview-screen">
    <header class="top-bar">
      <div class="left">
        <span class="brand">NETFLEX</span>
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

        <!-- T3c: 左上角健康度卡片 (圆环 + 项目名组合, 按参考图调子) -->
        <div v-if="projectHealth" class="health-card">
          <div class="health-ring" @click="scrollToOps" title="点击查看运维明细">
            <svg width="88" height="88" viewBox="0 0 120 120">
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
          <div v-show="panelOpen" class="info-panel-v2">
            <div class="panel-body-v2">
              <div class="panel-top">
                <div class="panel-top-left">
                  <h2>项目总览</h2>
                  <button class="title-toggle" @click="panelOpen = false" title="收起面板">
                    <ChevronRight :size="16" />
                  </button>
                </div>
                <button class="indoor-btn" disabled title="Sprint 5 接入: 点击区域 / 缩放至 18+ 进入楼层平面图">
                  <Building2 :size="14" /> 进入室内
                </button>
              </div>

            <!-- 业务数据 (一期 placeholder, 待 patrol / workorder 聚合 API) -->
            <section class="panel-section biz">
              <h3>业务数据</h3>
              <div class="grid-4">
                <div class="kpi-card"><div class="kpi-num">—</div><div class="kpi-label">在岗人员</div></div>
                <div class="kpi-card"><div class="kpi-num">—</div><div class="kpi-label">今日巡更</div></div>
                <div class="kpi-card"><div class="kpi-num">—</div><div class="kpi-label">今日工单</div></div>
                <div class="kpi-card"><div class="kpi-num">—</div><div class="kpi-label">设备利用</div></div>
              </div>
              <p class="section-hint">Sprint 后续接 patrol / workorder 聚合 API</p>
            </section>

            <!-- 运维数据 (真实) -->
            <section class="panel-section ops">
              <h3>运维数据</h3>
              <div v-if="!alarmStats" class="section-loading">加载中…</div>
              <template v-else>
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
                <div class="trend-block">
                  <div class="trend-label">24 小时告警趋势 · 共 {{ alarmStats.last_24h ?? 0 }} 条</div>
                  <div class="trend-chart">
                    <div v-for="(v,i) in (alarmStats.trend_24h || [])" :key="i"
                         class="trend-item" :style="{ height: trendHeight(v) }"
                         :title="`${23-i}h 前: ${v} 条`"></div>
                  </div>
                </div>
                <div v-if="projectHealth?.systems?.length" class="systems-block">
                  <div class="trend-label">系统健康度明细</div>
                  <div class="sys-list">
                    <div v-for="s in projectHealth.systems" :key="s.system_id" class="sys-row">
                      <div class="sys-info">
                        <span class="sys-name">{{ s.system_name || ('系统 #' + s.system_id) }}</span>
                        <span class="sys-meta">远端 {{ s.system_weight }} · 设备 {{ s.aggregated_count || 0 }} / {{ s.device_count || 0 }}</span>
                      </div>
                      <span class="sys-score" :style="{ color: s.grade_color || '#94a3b8' }">{{ s.score ?? '—' }}</span>
                    </div>
                  </div>
                </div>
              </template>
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
import { ref, computed, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '../api'
import { Map, Network, Maximize2, Minimize2, X, Lock, ChevronLeft, ChevronRight, Building2 } from 'lucide-vue-next'

const route = useRoute()
const projectId = computed(() => Number(route.query.project_id) || null)

// Sprint 3 T1: 地图状态
const mapEl = ref(null)
let map = null
const polygons = []
const markers = []
const areas = ref([])
const mapLoading = ref(false)

// T3c: 右侧平铺面板状态 (Dec 25 修正版, Q1B 默认展开可手动收 40px 把手)
const panelOpen = ref(true)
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
    loadAlarmStats(),
    loadActiveAlarms(),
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

  // setFitView 到全部 polygon (T3c: 右侧面板占住时给地图留左半)
  fitMapToAreas()
}

function fitMapToAreas() {
  if (!map || polygons.length === 0) return
  // 面板覆盖区域: 宽 (50vw - 40), 右边距 20, 所以从右边算让 50vw - 20 (+ 40 buffer 防贴边)
  // 收起时只剩 36px 浮动按钮 + 20 边距 → 给 80 right padding
  const rightPad = panelOpen.value ? Math.round(window.innerWidth * 0.5) + 20 : 80
  const leftPad = 100  // 左侧模式切换栏: 56 width + 16 left + 28 buffer
  map.setFitView(polygons, false, [80, rightPad, 80, leftPad])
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
  initMapWhenReady()
  // T3c: 面板开合时 + window resize 时重新 fit 地图视野 (不重画 polygon, 只 setFitView)
  watch(panelOpen, () => fitMapToAreas())
  window.addEventListener('resize', fitMapToAreas)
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
  height: 56px; flex-shrink: 0;
  display: flex; justify-content: space-between;
  align-items: center; padding: 0 24px;
  background: #0a0e1a;
}
.left { display: flex; align-items: center; gap: 16px; }
.brand {
  font-size: 18px; font-weight: 700; letter-spacing: 2px;
  background: linear-gradient(90deg, #06b6d4, #8b5cf6);
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;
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
/* T3c: 左上角健康度卡片 (圆环 + 项目名组合, 按参考图调子) */
.health-card {
  position: absolute; top: 20px; left: 90px; z-index: 10;
  display: flex; align-items: center; gap: 14px;
  padding: 10px 18px 10px 10px;
  background: rgba(15, 20, 36, 0.85); backdrop-filter: blur(12px);
  border: 1px solid rgba(255,255,255,0.08); border-radius: 12px;
  box-shadow: 0 8px 32px rgba(0,0,0,0.3);
}
.health-ring {
  position: relative; width: 88px; height: 88px; cursor: pointer;
  filter: drop-shadow(0 0 10px rgba(6,182,212,0.3));
  transition: transform 0.2s;
}
.health-ring:hover { transform: scale(1.05); }
.health-num {
  position: absolute; inset: 0;
  display: flex; align-items: center; justify-content: center;
  font-size: 28px; font-weight: 700; line-height: 1;
  margin-top: -6px; pointer-events: none;
}
.health-grade {
  position: absolute; bottom: 14px; left: 0; right: 0;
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
  font-size: 20px; font-weight: 700; letter-spacing: 1px;
  background: linear-gradient(90deg, #06b6d4, #8b5cf6);
  -webkit-background-clip: text; -webkit-text-fill-color: transparent;
  background-clip: text;
  max-width: 240px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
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
  overflow-y: auto; padding: 18px 22px;
  display: flex; flex-direction: column; gap: 16px;
}
.panel-top {
  display: flex; justify-content: space-between; align-items: center;
  padding-bottom: 12px; border-bottom: 1px solid rgba(255,255,255,0.08);
}
.panel-top-left {
  display: flex; align-items: center; gap: 8px;
}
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

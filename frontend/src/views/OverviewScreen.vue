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
import { Map, Network, Maximize2, Minimize2, X, Lock } from 'lucide-vue-next'

const route = useRoute()
const projectId = computed(() => Number(route.query.project_id) || null)

// Sprint 3 T1: 地图状态
const mapEl = ref(null)
let map = null
const polygons = []
const markers = []
const areas = ref([])
const mapLoading = ref(false)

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
  initMapWhenReady()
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

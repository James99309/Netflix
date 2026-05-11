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
      <div v-if="mode === 'map'" class="mode-placeholder">
        <Map :size="64" class="placeholder-icon" />
        <h2>地图模式</h2>
        <p>Sprint 3 实现: Loca + 区域光幕 + 信息面板 + 健康度圆环</p>
      </div>
      <div v-else class="mode-placeholder">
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

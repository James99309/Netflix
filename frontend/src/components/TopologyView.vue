<!--
  Sprint 4 T1: 拓扑大屏 X6 画布骨架
  - canvas 渲染 + grid 16px + 深蓝背景
  - 缩放 (shift+滚轮) + 平移 (ctrl+拖动)
  - 拉 /api/topology/canvas/<project_id>?level=1 (一级画布, 空时自动创建)
  - 占位提示: 一级画布尚无节点, 等 T2 自动布局向导接入
-->
<template>
  <div class="topology-view">
    <div ref="graphEl" class="topology-graph"></div>

    <!-- 顶部工具栏 -->
    <div class="topo-toolbar">
      <div class="topo-info">
        <button v-if="level === 2" class="topo-back" @click="backToLevel1" title="返回一级">
          <ChevronLeft :size="16" /> 返回一级
        </button>
        <span class="topo-level">
          {{ level === 1 ? '一级拓扑 · 系统总览' : `二级拓扑 · ${parentDeviceName || '近端机'} 下挂` }}
        </span>
        <span v-if="canvas" class="topo-meta">v{{ canvas.version }} · {{ nodes.length }} 节点 · {{ links.length }} 连线</span>
      </div>
      <div class="topo-actions">
        <button class="topo-btn primary" @click="autoLayout" :disabled="layouting"
                :title="'根据系统/产品库自动生成节点 + 连线'">
          <Wand2 :size="14" /> {{ layouting ? '生成中…' : '自动布局' }}
        </button>
        <button class="topo-btn" :class="{ 'demo-active': demoMode }" @click="toggleDemo"
                title="演示 4 种状态: 在线 / 告警 / 严重告警 / 离线">
          <Sparkles :size="14" /> {{ demoMode ? '演示中' : '状态演示' }}
        </button>
        <button class="topo-btn" disabled title="T3 实现">
          <Plus :size="14" /> 添加节点
        </button>
        <button class="topo-btn" @click="zoomToFit" title="适配视野">
          <Maximize2 :size="14" />
        </button>
      </div>
    </div>

    <!-- 空画布提示 -->
    <transition name="fade">
      <div v-if="loaded && nodes.length === 0" class="topo-empty">
        <Network :size="56" class="empty-icon" />
        <h3>画布尚无节点</h3>
        <p>Sprint 4 T2 接入: 自动布局向导 · 按 系统/网关/产品库 自动生成节点 + 连线</p>
      </div>
    </transition>

    <!-- 加载态 -->
    <div v-if="!loaded" class="topo-loading">画布加载中…</div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted, nextTick } from 'vue'
import { Graph } from '@antv/x6'
import { Network, Wand2, Plus, Maximize2, ChevronLeft, Sparkles } from 'lucide-vue-next'
import { api } from '../api'

const props = defineProps({
  projectId: { type: Number, required: true },
})

const graphEl = ref(null)
let graph = null
const canvas = ref(null)
const nodes = ref([])
const links = ref([])
const loaded = ref(false)
const layouting = ref(false)
const deviceMap = ref({})  // device_id → device info (拉一次 /api/devices 缓存)

// T3 二级拓扑
const level = ref(1)
const parentNodeId = ref(null)
const parentDeviceName = ref('')  // 二级页面顶部显示来源近端机名

// T4.1 设备告警 level 映射: device_id → 'critical'|'high'|'medium'|'low'
const deviceAlarmLevel = ref({})
const LEVEL_RANK = { critical: 4, high: 3, major: 3, medium: 2, minor: 2, low: 1, warning: 1 }

// T4.2 演示模式: 假装 link 按 index 轮流 4 种状态 (normal/link_alarm/critical/offline)
const demoMode = ref(false)
const DEMO_STATUSES = ['normal', 'link_alarm', 'critical', 'offline']

// 设备类型 → 节点配色 / 简称
const TYPE_STYLE = {
  '信道机':   { color: '#06b6d4', label: '信道' },
  '合路器':   { color: '#22c55e', label: '合路' },
  '分路器':   { color: '#8b5cf6', label: '分路' },
  '双工器':   { color: '#f59e0b', label: '双工' },
  '近端机':   { color: '#3b82f6', label: '近端' },
  '远端机':   { color: '#0ea5e9', label: '远端' },
  '天线':     { color: '#94a3b8', label: '天线' },
  '对讲机':   { color: '#a855f7', label: '对讲' },
}
const STATUS_RING = {
  online:   '#22c55e',  // 在线绿
  alarm:    '#f59e0b',  // 链路告警/非 critical 告警 黄
  critical: '#ef4444',  // 严重告警 红
  offline:  '#94a3b8',  // 离线灰
}

const GRID_SIZE = 16

function initGraph() {
  if (!graphEl.value || graph) return
  graph = new Graph({
    container: graphEl.value,
    autoResize: true,
    grid: {
      size: GRID_SIZE,
      visible: true,
      type: 'dot',
      args: { color: 'rgba(255,255,255,0.06)', thickness: 1 },
    },
    background: { color: '#0a1228' },
    panning: { enabled: true, modifiers: ['ctrl'] },
    mousewheel: {
      enabled: true,
      zoomAtMousePosition: true,
      modifiers: ['shift'],
      minScale: 0.3,
      maxScale: 3,
    },
    connecting: { allowBlank: false, allowLoop: false, allowMulti: false },
    translating: { restrict: false },
    // T2.2: 不要 Snapline plugin (它会吸附到其他节点边缘造成"跳")
  })

  // T2.2: 拖动开始 → 节点浮起 (置顶 + 投影 + 亮边)
  graph.on('node:mousedown', ({ node }) => {
    node.toFront()
    node.attr('body/filter', 'drop-shadow(0 8px 20px rgba(6,182,212,0.55))')
    node.attr('body/strokeWidth', 2.5)
    node.attr('body/opacity', 1)
    // 记录原 strokeWidth 留给 mouseup 还原
    node.prop('_dragOrigStroke', 1.5)
  })

  // T2.2: 拖动结束 → 落到最近 grid + 恢复样式
  graph.on('node:mouseup', ({ node }) => {
    node.attr('body/filter', 'none')
    node.attr('body/strokeWidth', node.prop('_dragOrigStroke') ?? 1.5)
    // snap to grid
    const pos = node.position()
    const sx = Math.round(pos.x / GRID_SIZE) * GRID_SIZE
    const sy = Math.round(pos.y / GRID_SIZE) * GRID_SIZE
    if (sx !== pos.x || sy !== pos.y) {
      node.position(sx, sy)
    }
  })

  // T3: 双击近端机节点 → 进入二级拓扑
  graph.on('node:dblclick', ({ node }) => {
    if (level.value !== 1) return  // 二级不支持继续下钻
    const data = node.getData() || {}
    drillDown(data)
  })
}

function zoomToFit() {
  if (!graph) return
  if (nodes.value.length === 0) {
    graph.zoomTo(1)
    graph.centerContent()
  } else {
    graph.zoomToFit({ padding: 60, maxScale: 1.2 })
  }
}

// 拉项目设备列表 → 缓存为 deviceMap (node 渲染需要 device 信息: 名称 / 状态 / 类型)
async function loadDevices() {
  if (!props.projectId) return
  try {
    const list = await api.get(`/api/devices?project_id=${props.projectId}`)
    const items = Array.isArray(list) ? list : (list.items || [])
    const map = {}
    for (const d of items) map[d.id] = d
    deviceMap.value = map
  } catch (e) {
    deviceMap.value = {}
  }
}

// T4.1 拉活跃告警 → device_id → 最高 level
async function loadActiveAlarms() {
  if (!props.projectId) return
  try {
    const data = await api.get(`/api/alarms?project_id=${props.projectId}&real_time=1&page_size=200`)
    const items = data?.items || []
    const m = {}
    for (const a of items) {
      const lvl = (a.level || 'medium').toLowerCase()
      const prev = m[a.device_id]
      if (!prev || (LEVEL_RANK[lvl] || 0) > (LEVEL_RANK[prev] || 0)) {
        m[a.device_id] = lvl
      }
    }
    deviceAlarmLevel.value = m
  } catch (e) {
    deviceAlarmLevel.value = {}
  }
}

function deviceTypeName(device) {
  // /api/devices 返回的字段: product_type (从 ProductType.product_type) + type (legacy)
  return device?.product_type || device?.type || '设备'
}

function nodeStatusKey(device) {
  if (!device) return 'offline'
  const lvl = deviceAlarmLevel.value[device.id]
  if (lvl === 'critical') return 'critical'
  if (lvl) return 'alarm'  // high/medium/low 统称 alarm (节点环用同色)
  if (device.is_online || device.status === 'online') return 'online'
  return 'offline'
}

// T4.1 链路状态: 4 档 (plan §6.5)
//   - critical: 任一端 critical 级告警 → 红色 2x 速度
//   - link_alarm: 任一端有告警但非 critical (黄色 0.5x), 模拟驻波比/链路异常
//   - offline: 任一端离线 (灰色虚线静止)
//   - normal: 都在线无告警 (蓝/青双向流光)
function linkStatusKey(fromDev, toDev) {
  const ranks = []
  for (const d of [fromDev, toDev]) {
    if (!d) { ranks.push({ kind: 'offline' }); continue }
    const lvl = deviceAlarmLevel.value[d.id]
    if (lvl === 'critical') { ranks.push({ kind: 'critical' }); continue }
    if (lvl) { ranks.push({ kind: 'alarm' }); continue }
    if (!(d.is_online || d.status === 'online')) { ranks.push({ kind: 'offline' }); continue }
    ranks.push({ kind: 'normal' })
  }
  const kinds = ranks.map(r => r.kind)
  if (kinds.includes('critical')) return 'critical'
  if (kinds.includes('offline')) return 'offline'
  if (kinds.includes('alarm')) return 'link_alarm'
  return 'normal'
}

// 把 nodes + links 同步到 X6
function renderToGraph() {
  if (!graph) return
  graph.clearCells()
  // 节点 (T4.2: demo 模式按 idx 轮转 4 状态)
  const NODE_DEMO = ['online', 'alarm', 'critical', 'offline']
  let nIdx = 0
  for (const n of nodes.value) {
    const dev = deviceMap.value[n.device_id]
    const typeName = deviceTypeName(dev) || ''
    const style = TYPE_STYLE[typeName] || { color: '#64748b', label: '其他' }
    const statusKey = demoMode.value ? NODE_DEMO[nIdx % NODE_DEMO.length] : nodeStatusKey(dev)
    nIdx++
    const ringColor = STATUS_RING[statusKey] || '#94a3b8'
    const labelName = dev?.name || `#${n.id}`
    graph.addNode({
      id: `node-${n.id}`,
      shape: 'rect',
      x: n.grid_x,
      y: n.grid_y,
      width: 96,
      height: 48,
      attrs: {
        body: {
          fill: 'rgba(15, 20, 36, 0.92)',
          stroke: ringColor,
          strokeWidth: 1.5,
          rx: 8,
          ry: 8,
          class: `topo-node-body topo-status-${statusKey}`,  // T4: 状态环 CSS 类
        },
        label: {
          text: `${style.label} · ${labelName}`,
          fill: '#e5e7eb',
          fontSize: 11,
          textWrap: { width: 84, height: 38, ellipsis: true, breakWord: true },
        },
      },
      data: { dbId: n.id, deviceId: n.device_id, typeName, statusKey },
    })
  }
  // 连线 (T4.1: 上下行双向流光 + 4 级状态色; T4.2: 两根边用 vertices 错开)
  const nodeDevMap = {}
  const nodePosMap = {}  // node id → 中心点 (用于算 vertices)
  for (const n of nodes.value) {
    nodeDevMap[n.id] = deviceMap.value[n.device_id]
    nodePosMap[n.id] = { cx: n.grid_x + 48, cy: n.grid_y + 24 }  // 节点 96×48 中心
  }
  let lkIdx = 0
  for (const lk of links.value) {
    const fromDev = nodeDevMap[lk.from_node_id]
    const toDev = nodeDevMap[lk.to_node_id]
    let linkStatus
    if (demoMode.value) {
      linkStatus = DEMO_STATUSES[lkIdx % DEMO_STATUSES.length]
    } else {
      linkStatus = linkStatusKey(fromDev, toDev)
    }
    lkIdx++
    // T4.2: 两根边各加一个中点 vertex, 垂直错开 8px 让它们视觉分开
    const sp = nodePosMap[lk.from_node_id]
    const tp = nodePosMap[lk.to_node_id]
    const mx = (sp.cx + tp.cx) / 2
    const my = (sp.cy + tp.cy) / 2
    // 法线方向偏移 (避免完全水平时上下叠)
    const dx = tp.cx - sp.cx, dy = tp.cy - sp.cy
    const len = Math.max(1, Math.hypot(dx, dy))
    const nx = -dy / len, ny = dx / len  // 法线
    const OFFSET = 7
    const downV = { x: mx + nx * OFFSET, y: my + ny * OFFSET }
    const upV   = { x: mx - nx * OFFSET, y: my - ny * OFFSET }
    // 状态 → 配色: 下行 / 上行 (plan §6.5)
    // normal: 蓝 + 青; link_alarm: 双向黄; critical: 双向红; offline: 双向灰
    const palette = {
      normal:     { down: '#3b82f6', up: '#06b6d4', dasharray: '6 4', width: 1.5 },
      link_alarm: { down: '#fbbf24', up: '#f59e0b', dasharray: '6 4', width: 2 },
      critical:   { down: '#ef4444', up: '#dc2626', dasharray: '6 4', width: 2.5 },
      offline:    { down: '#64748b', up: '#64748b', dasharray: '4 4', width: 1.5 },
    }[linkStatus] || { down: '#06b6d4', up: '#06b6d4', dasharray: '6 4', width: 1.5 }

    // 下行: from → to, 中点偏一侧
    graph.addEdge({
      id: `edge-${lk.id}-down`,
      source: { cell: `node-${lk.from_node_id}` },
      target: { cell: `node-${lk.to_node_id}` },
      vertices: [downV],
      connector: { name: 'smooth' },
      attrs: {
        line: {
          stroke: palette.down,
          strokeWidth: palette.width,
          strokeDasharray: palette.dasharray,
          targetMarker: { name: 'classic', size: 7 },
          class: `topo-link topo-link-${linkStatus} topo-link-down`,
        },
      },
      data: { dbId: lk.id, direction: 'down', linkStatus },
    })
    // 上行: to → from, 中点偏另一侧
    graph.addEdge({
      id: `edge-${lk.id}-up`,
      source: { cell: `node-${lk.to_node_id}` },
      target: { cell: `node-${lk.from_node_id}` },
      vertices: [upV],
      connector: { name: 'smooth' },
      attrs: {
        line: {
          stroke: palette.up,
          strokeWidth: palette.width,
          strokeDasharray: palette.dasharray,
          targetMarker: { name: 'classic', size: 7 },
          class: `topo-link topo-link-${linkStatus} topo-link-up`,
        },
      },
      data: { dbId: lk.id, direction: 'up', linkStatus },
    })
  }
  // 适配视野
  if (nodes.value.length > 0) {
    zoomToFit()
  }
}

async function loadCanvas() {
  if (!props.projectId) return
  try {
    let url = `/api/topology/canvas/${props.projectId}?level=${level.value}`
    if (level.value === 2 && parentNodeId.value) {
      url += `&parent_node_id=${parentNodeId.value}`
    }
    const data = await api.get(url)
    canvas.value = data.canvas
    nodes.value = data.nodes || []
    links.value = data.links || []
  } catch (e) {
    canvas.value = null
    nodes.value = []
    links.value = []
  } finally {
    loaded.value = true
    renderToGraph()
  }
}

async function autoLayout() {
  if (!props.projectId || layouting.value) return
  layouting.value = true
  try {
    const body = { level: level.value }
    if (level.value === 2 && parentNodeId.value) body.parent_node_id = parentNodeId.value
    const data = await api.post(`/api/topology/canvas/${props.projectId}/auto-layout`, body)
    canvas.value = data.canvas
    nodes.value = data.nodes || []
    links.value = data.links || []
    renderToGraph()
  } catch (e) {
    console.error('auto-layout failed', e)
  } finally {
    layouting.value = false
  }
}

// T3: 双击近端机 → 进入二级拓扑
async function drillDown(nodeData) {
  const dev = deviceMap.value[nodeData.deviceId]
  if (!dev) return
  const typeName = deviceTypeName(dev)
  if (typeName !== '近端机') return
  parentNodeId.value = nodeData.dbId
  parentDeviceName.value = dev.name || `近端机 #${dev.id}`
  level.value = 2
  loaded.value = false
  await loadCanvas()
  // 如果二级画布是空 (首次进入), 自动跑一次 auto-layout 生成远端机
  if (nodes.value.length === 0) {
    await autoLayout()
  }
}

// T4.2: 演示模式 toggle
function toggleDemo() {
  demoMode.value = !demoMode.value
  renderToGraph()
}

// T3: 返回一级
async function backToLevel1() {
  level.value = 1
  parentNodeId.value = null
  parentDeviceName.value = ''
  loaded.value = false
  await loadCanvas()
}

onMounted(async () => {
  await nextTick()
  initGraph()
  await Promise.all([loadDevices(), loadActiveAlarms()])
  await loadCanvas()
})

onUnmounted(() => {
  if (graph) { graph.dispose(); graph = null }
})
</script>

<style scoped>
.topology-view {
  position: absolute; inset: 0;
  background: #0a1228;
  overflow: hidden;
}
.topology-graph {
  position: absolute; inset: 0;
  background: #0a1228;
}

/* 顶部工具栏 */
.topo-toolbar {
  position: absolute; top: 20px; left: 90px; right: 20px; z-index: 10;
  display: flex; justify-content: space-between; align-items: center;
  padding: 10px 16px;
  background: rgba(15, 20, 36, 0.78); backdrop-filter: blur(14px);
  border: 1px solid rgba(255,255,255,0.08); border-radius: 12px;
  box-shadow: 0 8px 32px rgba(0,0,0,0.4);
}
.topo-info { display: flex; align-items: center; gap: 12px; }
.topo-back {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 4px 10px; border-radius: 6px;
  background: rgba(255,255,255,0.05);
  border: 1px solid rgba(255,255,255,0.08);
  color: #94a3b8; font-size: 12px; cursor: pointer;
  transition: all 0.2s;
}
.topo-back:hover { background: rgba(6,182,212,0.12); color: #06b6d4; border-color: rgba(6,182,212,0.3); }
.topo-level {
  font-size: 15px; color: #e5e7eb; font-weight: 600; letter-spacing: 1px;
}
.topo-meta { font-size: 11px; color: #64748b; }
.topo-actions { display: flex; gap: 8px; }
.topo-btn {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 6px 12px; border-radius: 6px;
  border: 1px solid rgba(255,255,255,0.08);
  background: rgba(255,255,255,0.04); color: #94a3b8;
  font-size: 12px; cursor: pointer; transition: all 0.2s;
}
.topo-btn:hover:not([disabled]) {
  background: rgba(6,182,212,0.12); color: #06b6d4;
  border-color: rgba(6,182,212,0.3);
}
.topo-btn[disabled] { opacity: 0.5; cursor: not-allowed; }
.topo-btn.primary {
  background: linear-gradient(90deg, rgba(6,182,212,0.18), rgba(139,92,246,0.18));
  color: #06b6d4; border-color: rgba(6,182,212,0.4);
}
.topo-btn.primary:hover:not([disabled]) {
  background: linear-gradient(90deg, rgba(6,182,212,0.28), rgba(139,92,246,0.28));
  border-color: rgba(6,182,212,0.6);
}
.topo-btn.demo-active {
  background: rgba(245,158,11,0.18); color: #f59e0b;
  border-color: rgba(245,158,11,0.5);
}

/* 空态 / loading */
.topo-empty, .topo-loading {
  position: absolute; inset: 0;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  gap: 14px; pointer-events: none;
}
.topo-empty .empty-icon { color: #475569; opacity: 0.5; }
.topo-empty h3 { margin: 4px 0 0; font-size: 20px; color: #e5e7eb; font-weight: 500; }
.topo-empty p { margin: 0; font-size: 13px; color: #94a3b8; max-width: 540px; text-align: center; }
.topo-loading { color: #94a3b8; font-size: 14px; }

.fade-enter-active, .fade-leave-active { transition: opacity 0.3s ease; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
</style>

<!-- T4.1: X6 SVG 元素的全局 class (scoped 选不到 X6 内部 path/rect) -->
<style>
/* === 节点状态环 === */
.topo-node-body.topo-status-alarm {
  animation: topo-pulse-alarm 1.2s ease-in-out infinite;
}
.topo-node-body.topo-status-critical {
  animation: topo-pulse-critical 0.5s ease-in-out infinite;
}
@keyframes topo-pulse-alarm {
  0%, 100% { stroke-width: 1.5; stroke-opacity: 1; }
  50%      { stroke-width: 3.5; stroke-opacity: 0.6; }
}
@keyframes topo-pulse-critical {
  0%, 100% { stroke-width: 1.5; stroke: #ef4444; stroke-opacity: 1; }
  50%      { stroke-width: 4;   stroke: #fb7185; stroke-opacity: 0.5; }
}
.topo-node-body.topo-status-offline { opacity: 0.6; }

/* === 链路流光 ===
   下行 (down): dashoffset 0 → -20 (正向流动)
   上行 (up):   dashoffset 0 → +20 (反向流动)
*/
@keyframes topo-flow-down {
  from { stroke-dashoffset: 0; }
  to   { stroke-dashoffset: -20; }
}
@keyframes topo-flow-up {
  from { stroke-dashoffset: 0; }
  to   { stroke-dashoffset: 20; }
}

/* 正常: 1.4s 周期 (plan §6.5 1.0x) */
.topo-link.topo-link-normal.topo-link-down { animation: topo-flow-down 1.4s linear infinite; }
.topo-link.topo-link-normal.topo-link-up   { animation: topo-flow-up   1.4s linear infinite; }

/* 链路告警 (驻波比/链路异常): 2.8s 周期 (plan §6.5 0.5x, 慢) */
.topo-link.topo-link-link_alarm.topo-link-down { animation: topo-flow-down 2.8s linear infinite; }
.topo-link.topo-link-link_alarm.topo-link-up   { animation: topo-flow-up   2.8s linear infinite; }

/* 严重告警: 0.7s 周期 (plan §6.5 2.0x, 快) + stroke 抖动 */
.topo-link.topo-link-critical.topo-link-down {
  animation: topo-flow-down 0.7s linear infinite, topo-shake-stroke 0.4s ease-in-out infinite;
}
.topo-link.topo-link-critical.topo-link-up {
  animation: topo-flow-up   0.7s linear infinite, topo-shake-stroke 0.4s ease-in-out infinite;
}
@keyframes topo-shake-stroke {
  0%, 100% { stroke-width: 2.5; }
  50%      { stroke-width: 3.5; }
}

/* 离线: 虚线静止, 不动画 */
.topo-link.topo-link-offline {
  stroke-opacity: 0.5;
}
</style>

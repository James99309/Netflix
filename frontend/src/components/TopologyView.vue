<!--
  Sprint 4 T1: 拓扑大屏 X6 画布骨架
  - canvas 渲染 + grid 16px + 深蓝背景
  - 缩放 (shift+滚轮) + 平移 (ctrl+拖动)
  - 拉 /api/topology/canvas/<project_id>?level=1 (一级画布, 空时自动创建)
  - 占位提示: 一级画布尚无节点, 等 T2 自动布局向导接入
-->
<template>
  <div class="topology-view">
    <div ref="graphEl" class="topology-graph" :style="graphInlineStyle"></div>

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

    <!-- S5.A 二级拓扑: 一级缩略图 + 当前位置回溯 (plan §6.2)
         详情面板打开时让位 (避免与 panel 重叠) -->
    <div v-if="level === 2 && !selectedDeviceId" class="topo-minimap" title="一级拓扑总览, ▲ 标当前位置">
      <div class="minimap-title">一级总览</div>
      <div class="minimap-row">
        <div v-for="s in level1Snapshot" :key="s.key" class="minimap-cell"
             :class="{ 'minimap-current': s.isCurrent, 'minimap-crossband': s.isCrossBand }"
             :title="s.tooltip">
          <span class="minimap-dot" :style="{ background: s.statusColor }"></span>
          <span class="minimap-label">{{ s.label }}</span>
          <span class="minimap-count">{{ s.deviceCount }}</span>
          <span v-if="s.isCurrent" class="minimap-arrow">▲</span>
        </div>
        <div v-if="level1Snapshot.length === 0" class="minimap-empty">无一级数据</div>
      </div>
      <div class="minimap-current-line" v-if="currentSystemLabel">
        📍 {{ currentSystemLabel }} / {{ parentDeviceName }}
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

    <!-- S7.C 单击节点弹出设备详情面板 (右侧浮起) -->
    <transition name="topo-ddp-slide">
      <div v-if="selectedDeviceId" class="topo-ddp-wrap">
        <DeviceDetailPanel
          :device-id="selectedDeviceId"
          :device="selectedDeviceData"
          @close="closeDetailPanel"
        />
      </div>
    </transition>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted, nextTick } from 'vue'
import { Graph } from '@antv/x6'
import { Network, Wand2, Plus, Maximize2, ChevronLeft, Sparkles } from 'lucide-vue-next'
import { api } from '../api'
import DeviceDetailPanel from './DeviceDetailPanel.vue'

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
const parentDeviceId = ref(null)  // S5.A 用来在缩略图标记当前 system

// S5.A 一级缩略图: 项目 systems 列表 (id+name+spectrum_type), 拉一次缓存
const projectSystems = ref([])

// S7.C 设备详情面板: 单击节点弹出
const selectedDeviceId = ref(null)
const selectedDeviceData = computed(() =>
  selectedDeviceId.value ? deviceMap.value[selectedDeviceId.value] || null : null
)
function closeDetailPanel() { selectedDeviceId.value = null; clearNodeSelection() }

// S7.C inline style 强制 width, panel 宽 480 + 间距 20 = 500 (graph 紧贴 panel 左缘)
const graphInlineStyle = computed(() => ({
  width: selectedDeviceId.value ? 'calc(100% - 500px)' : '100%',
  transition: 'width 0.28s cubic-bezier(0.4, 0, 0.2, 1)',
}))

// S7.C panel 弹出/关闭 → 画布让位 + 自适应; padding 收紧到 12 让节点贴近 panel
watch(selectedDeviceId, async (id) => {
  if (!graph) return
  await new Promise(r => setTimeout(r, 320))
  if (!graph) return
  const rect = graphEl.value?.getBoundingClientRect()
  try {
    graph.resize(rect?.width, rect?.height)
    if (nodes.value.length > 0) {
      graph.zoomToFit({ padding: 12 })
    }
  } catch (e) {
    console.error('[topo] resize/fit error:', e)
  }
})

// S7.C 选中节点视觉标识 (青色高亮 + 描边发光)
let lastSelectedNodeKey = null
function _restoreNodeStyle(cell) {
  if (!cell) return
  const data = cell.getData() || {}
  const baseClass = data.isAggregate
    ? `topo-node-body topo-node-aggregate topo-status-${data.statusKey || 'online'}`
    : data.isCrossBand
      ? `topo-node-body topo-node-crossband topo-status-${data.statusKey || 'online'}`
      : `topo-node-body topo-status-${data.statusKey || 'online'}`
  cell.attr('body/class', baseClass)
  cell.attr('body/strokeWidth', data.isAggregate ? 2.5 : (data.isCrossBand ? 2 : 1.5))
}
function clearNodeSelection() {
  if (!graph || !lastSelectedNodeKey) { lastSelectedNodeKey = null; return }
  _restoreNodeStyle(graph.getCellById(lastSelectedNodeKey))
  lastSelectedNodeKey = null
}
function markNodeSelected(node) {
  clearNodeSelection()
  if (!node) return
  const data = node.getData() || {}
  const baseClass = data.isAggregate
    ? `topo-node-body topo-node-aggregate topo-status-${data.statusKey || 'online'}`
    : data.isCrossBand
      ? `topo-node-body topo-node-crossband topo-status-${data.statusKey || 'online'}`
      : `topo-node-body topo-status-${data.statusKey || 'online'}`
  node.attr('body/class', `${baseClass} topo-node-selected`)
  node.attr('body/strokeWidth', 3.5)
  lastSelectedNodeKey = node.id
}

// T4.1 设备告警 level 映射: device_id → 'critical'|'high'|'medium'|'low'
const deviceAlarmLevel = ref({})
const LEVEL_RANK = { critical: 4, high: 3, major: 3, medium: 2, minor: 2, low: 1, warning: 1 }

// T4.2 演示模式: 假装 link 按 index 轮流 4 种状态 (normal/link_alarm/critical/offline)
const demoMode = ref(false)
const DEMO_STATUSES = ['normal', 'link_alarm', 'critical', 'offline']

// T5 聚合节点展开 view state (前端临时, 不持久化)
const expandedAggregates = ref(new Set())  // aggregate node id 集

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
    panning: { enabled: true },  // T5.2: 空白处直接拖动平移 (无需 ctrl)
    mousewheel: {
      enabled: true,
      zoomAtMousePosition: true,
      minScale: 0.3,
      maxScale: 3,
      // T5.2: 直接滚轮缩放 (无需 shift)
    },
    connecting: { allowBlank: false, allowLoop: false, allowMulti: false },
    translating: { restrict: false },
    // T2.2: 不要 Snapline plugin (它会吸附到其他节点边缘造成"跳")
  })

  // T2.2: 拖动开始 → 节点浮起 (置顶 + 投影 + 亮边); T5.1: 同时启动长按计时
  graph.on('node:mousedown', ({ node }) => {
    node.toFront()
    node.attr('body/filter', 'drop-shadow(0 8px 20px rgba(6,182,212,0.55))')
    node.attr('body/strokeWidth', 2.5)
    node.attr('body/opacity', 1)
    node.prop('_dragOrigStroke', 1.5)
    startLongPress(node)
  })

  // T2.2: 拖动结束 → 落到最近 grid + 恢复样式; T5.1: 取消长按计时
  graph.on('node:mouseup', ({ node }) => {
    node.attr('body/filter', 'none')
    node.attr('body/strokeWidth', node.prop('_dragOrigStroke') ?? 1.5)
    cancelLongPress()
    // snap to grid
    const pos = node.position()
    const sx = Math.round(pos.x / GRID_SIZE) * GRID_SIZE
    const sy = Math.round(pos.y / GRID_SIZE) * GRID_SIZE
    if (sx !== pos.x || sy !== pos.y) {
      node.position(sx, sy)
    }
  })

  // T5.1: 节点位置变化 (用户在拖动) → 取消长按计时
  graph.on('node:change:position', ({ node, options }) => {
    // 仅在用户操作时取消 (排除程序设置 silent)
    if (options?.ui !== false) cancelLongPress()
  })

  // AGG_MEMBER_FRONTEND_OK: 双击普通近端机 + 聚合成员都可进二级（聚合成员用 -device_id 作 parent_node_id）
  graph.on('node:dblclick', ({ node }) => {
    if (level.value !== 1) return
    const data = node.getData() || {}
    if (data.isAggregate) {
      console.warn('[topo] 折叠的聚合节点：请先长按展开，再双击具体成员')
      return
    }
    drillDown(data)
  })

  // S7.C 单击节点 → 弹设备详情面板 + 选中视觉 (聚合节点不响应)
  graph.on('node:click', ({ node }) => {
    const data = node.getData() || {}
    if (data.isAggregate) return  // 聚合节点单击不弹 panel (要先展开)
    if (!data.deviceId) return
    selectedDeviceId.value = data.deviceId
    markNodeSelected(node)
  })
  // 点画布空白处关闭面板 + 清选中
  graph.on('blank:click', () => {
    selectedDeviceId.value = null
    clearNodeSelection()
  })
}

// T5.1 + PRESS_DELAY_MS: 长按聚合，加豁免期避免双击污染
const PRESS_DELAY_MS = 400         // mousedown 后等 180ms 才算"持续按住"
const LONG_PRESS_HOLD_MS = 700     // 进入持续按住后再 820ms 触发 (总 1000ms)
let pressDelayTimer = null
let longPressTimer = null
let longPressNode = null
function startLongPress(node) {
  cancelLongPress()
  longPressNode = node
  // 阶段 1: 等 PRESS_DELAY_MS 判定是否"真持续按住", 期间有任何 mouseup 则取消
  pressDelayTimer = setTimeout(() => {
    pressDelayTimer = null
    if (longPressNode !== node) return  // 已被取消
    const data = node.getData() || {}
    if (data.isAggregate || data.isAggregateMember) {
      node.attr('body/class', `topo-node-body topo-status-${data.statusKey || 'online'} topo-longpress`)
    }
    // 阶段 2: 再等 LONG_PRESS_HOLD_MS 触发聚合 toggle
    longPressTimer = setTimeout(() => {
      if (longPressNode === node) handleLongPress(node)
      longPressTimer = null
      longPressNode = null
    }, LONG_PRESS_HOLD_MS)
  }, PRESS_DELAY_MS)
}
function cancelLongPress() {
  if (pressDelayTimer) { clearTimeout(pressDelayTimer); pressDelayTimer = null }
  if (longPressTimer) { clearTimeout(longPressTimer); longPressTimer = null }
  if (longPressNode) {
    const data = longPressNode.getData() || {}
    const base = data.isAggregate
      ? `topo-node-body topo-node-aggregate topo-status-${data.statusKey || 'online'}`
      : `topo-node-body topo-status-${data.statusKey || 'online'}`
    longPressNode.attr('body/class', base)
  }
  longPressNode = null
}
function handleLongPress(node) {
  const data = node.getData() || {}
  if (data.isAggregate) {
    // 折叠 → 展开
    expandedAggregates.value.add(data.dbId)
    renderToGraph()
  } else if (data.isAggregateMember) {
    // 展开成员 → 折叠回 (解析父聚合 id)
    const m = String(node.id).match(/^node-(\d+)-m\d+$/)
    if (m) {
      expandedAggregates.value.delete(Number(m[1]))
      renderToGraph()
    }
  }
  // 单设备节点长按: 无行为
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

// S5.A 一级缩略图: 拉项目 systems (一级总览用), 失败容错
async function loadSystems() {
  if (!props.projectId) return
  try {
    const res = await api.get(`/api/systems?project_id=${props.projectId}`)
    projectSystems.value = res?.items || []
  } catch (e) {
    projectSystems.value = []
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
  // 节点 (T4.2: demo 模式按 idx 轮转 4 状态; T5: 聚合节点 ×N 角标 + 双击展开)
  const NODE_DEMO = ['online', 'alarm', 'critical', 'offline']
  let nIdx = 0
  // 渲染单个 device 节点的辅助函数 (聚合展开时复用)
  // S5.B: cross_system 设备特殊样式 (紫色 stroke + ⚡ 角标), 状态独立显示, 不参与算分由后端 health 模块兜
  function addDeviceNode(nodeKey, dev, x, y, statusOverride) {
    const typeName = deviceTypeName(dev) || ''
    const style = TYPE_STYLE[typeName] || { color: '#64748b', label: '其他' }
    const statusKey = statusOverride
      ? statusOverride
      : (demoMode.value ? NODE_DEMO[nIdx % NODE_DEMO.length] : nodeStatusKey(dev))
    nIdx++
    const isCrossBand = !!(dev && dev.is_cross_system)
    // 跨频合路器: 紫色 stroke 覆盖状态环色 (状态独立显示, 不主导节点配色)
    const ringColor = isCrossBand ? '#a855f7' : (STATUS_RING[statusKey] || '#94a3b8')
    const labelName = dev?.name || ''
    const labelText = isCrossBand
      ? `⚡跨频 · ${labelName}`
      : `${style.label} · ${labelName}`
    const bodyClass = isCrossBand
      ? `topo-node-body topo-node-crossband topo-status-${statusKey}`
      : `topo-node-body topo-status-${statusKey}`
    graph.addNode({
      id: nodeKey,
      shape: 'rect',
      x, y, width: 96, height: 48,
      attrs: {
        body: {
          fill: isCrossBand ? 'rgba(76, 29, 149, 0.65)' : 'rgba(15, 20, 36, 0.92)',
          stroke: ringColor,
          strokeWidth: isCrossBand ? 2 : 1.5,
          rx: 8, ry: 8,
          class: bodyClass,
        },
        label: {
          text: labelText,
          fill: '#e5e7eb',
          fontSize: 11,
          fontWeight: isCrossBand ? 600 : 400,
          textWrap: { width: 84, height: 38, ellipsis: true, breakWord: true },
        },
      },
      data: {
        dbId: null,
        deviceId: dev?.id,
        typeName,
        statusKey,
        isAggregateMember: true,
        isCrossBand,
      },
    })
  }

  for (const n of nodes.value) {
    // T5: 聚合节点
    if (n.is_aggregate) {
      const memberIds = n.aggregate_device_ids || []
      const memberDevs = memberIds.map(id => deviceMap.value[id]).filter(Boolean)
      const firstDev = memberDevs[0]
      const typeName = deviceTypeName(firstDev) || ''
      const style = TYPE_STYLE[typeName] || { color: '#64748b', label: '其他' }

      if (expandedAggregates.value.has(n.id)) {
        // 展开: N 个 device 节点纵向排; m0 占聚合节点原位置, 保证第一行不变
        // 不同列展开数量可能不同, 但各列互不影响, 永远向下延伸
        memberDevs.forEach((dev, i) => {
          addDeviceNode(`node-${n.id}-m${i}`, dev, n.grid_x, n.grid_y + i * 56)
        })
      } else {
        // 折叠: 1 个聚合节点 + ×N 角标
        // 状态: 取成员中最高严重度
        let aggStatus = 'online'
        for (const dev of memberDevs) {
          const sk = demoMode.value ? NODE_DEMO[nIdx % NODE_DEMO.length] : nodeStatusKey(dev)
          if (sk === 'critical') { aggStatus = 'critical'; break }
          if (sk === 'alarm' && aggStatus !== 'critical') aggStatus = 'alarm'
          if (sk === 'offline' && aggStatus === 'online') aggStatus = 'offline'
        }
        nIdx++
        const ringColor = STATUS_RING[aggStatus] || '#94a3b8'
        graph.addNode({
          id: `node-${n.id}`,
          shape: 'rect',
          x: n.grid_x, y: n.grid_y,
          width: 96, height: 48,
          attrs: {
            body: {
              fill: 'rgba(15, 20, 36, 0.92)',
              stroke: ringColor, strokeWidth: 1.5, rx: 8, ry: 8,
              class: `topo-node-body topo-node-aggregate topo-status-${aggStatus}`,
            },
            label: {
              text: `${style.label} ×${memberIds.length}`,
              fill: '#e5e7eb', fontSize: 13, fontWeight: 700,
            },
          },
          data: { dbId: n.id, isAggregate: true, members: memberIds, typeName, statusKey: aggStatus },
        })
      }
      continue
    }
    // 普通设备节点
    const dev = deviceMap.value[n.device_id]
    addDeviceNode(`node-${n.id}`, dev, n.grid_x, n.grid_y)
    // 修正 data: 普通节点要带 dbId
    const cell = graph.getCellById(`node-${n.id}`)
    if (cell) cell.setData({ ...cell.getData(), dbId: n.id, isAggregateMember: false })
  }
  // 连线 (T4.3: 单根直线 + 双向箭头 + 流光; 节点移动 X6 自动重算路径)
  // T5: 聚合展开时, link 端点重定向到展开后的第一个 member 节点
  const nodeDevMap = {}
  function resolveNodeKey(nodeId) {
    const n = nodes.value.find(x => x.id === nodeId)
    if (n && n.is_aggregate && expandedAggregates.value.has(n.id)) {
      return `node-${n.id}-m0`  // 展开时连第一个成员
    }
    return `node-${nodeId}`
  }
  function resolveDev(nodeId) {
    const n = nodes.value.find(x => x.id === nodeId)
    if (!n) return null
    if (n.is_aggregate) {
      const firstId = (n.aggregate_device_ids || [])[0]
      return deviceMap.value[firstId]
    }
    return deviceMap.value[n.device_id]
  }
  for (const n of nodes.value) nodeDevMap[n.id] = deviceMap.value[n.device_id]
  let lkIdx = 0
  for (const lk of links.value) {
    const fromDev = resolveDev(lk.from_node_id)
    const toDev = resolveDev(lk.to_node_id)
    let linkStatus
    if (demoMode.value) {
      linkStatus = DEMO_STATUSES[lkIdx % DEMO_STATUSES.length]
    } else {
      linkStatus = linkStatusKey(fromDev, toDev)
    }
    lkIdx++
    // 状态 → 配色 (plan §6.5 单线版)
    const palette = {
      normal:     { color: '#06b6d4', dasharray: '6 4', width: 1.5 },
      link_alarm: { color: '#f59e0b', dasharray: '6 4', width: 2 },
      critical:   { color: '#ef4444', dasharray: '6 4', width: 2.5 },
      offline:    { color: '#64748b', dasharray: '4 4', width: 1.5 },
    }[linkStatus] || { color: '#06b6d4', dasharray: '6 4', width: 1.5 }

    graph.addEdge({
      id: `edge-${lk.id}`,
      source: { cell: resolveNodeKey(lk.from_node_id) },
      target: { cell: resolveNodeKey(lk.to_node_id) },
      // 不指定 router/connector/vertices → X6 默认直线, 节点移动时自动从边缘重算
      attrs: {
        line: {
          stroke: palette.color,
          strokeWidth: palette.width,
          strokeDasharray: palette.dasharray,
          sourceMarker: { name: 'classic', size: 6 },  // 双端箭头表示双向
          targetMarker: { name: 'classic', size: 6 },
          class: `topo-link topo-link-${linkStatus}`,
        },
      },
      data: { dbId: lk.id, linkStatus },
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

// S5.A 一级缩略图聚合: 按 system 桶聚合 deviceMap, 算每桶的设备数 + 状态色
// 状态色规则: critical 任一 → 红, alarm 任一 → 黄, 全在线 → 绿, 全离线 → 灰
const STATUS_COLOR = {
  critical: '#ef4444',
  alarm:    '#f59e0b',
  online:   '#22c55e',
  offline:  '#94a3b8',
  empty:    'rgba(148,163,184,0.3)',
}

function _bucketStatus(devices) {
  if (devices.length === 0) return 'empty'
  let hasCritical = false, hasAlarm = false, hasOnline = false
  for (const d of devices) {
    const lvl = deviceAlarmLevel.value[d.id]
    if (lvl === 'critical') hasCritical = true
    else if (lvl) hasAlarm = true
    if (d.is_online || d.status === 'online') hasOnline = true
  }
  if (hasCritical) return 'critical'
  if (hasAlarm) return 'alarm'
  if (hasOnline) return 'online'
  return 'offline'
}

const level1Snapshot = computed(() => {
  if (level.value !== 2) return []
  const devices = Object.values(deviceMap.value)
  if (devices.length === 0) return []
  // 当前系统 id (parent 近端机所属)
  const curDev = parentDeviceId.value ? deviceMap.value[parentDeviceId.value] : null
  const curSysId = curDev?.system_id ?? null

  const out = []
  // 1) 各 system 桶
  for (const sys of projectSystems.value) {
    const sysDevs = devices.filter(d => d.system_id === sys.id && !d.is_cross_system)
    const status = _bucketStatus(sysDevs)
    out.push({
      key: `sys-${sys.id}`,
      label: sys.name || `系统 ${sys.id}`,
      deviceCount: sysDevs.length,
      statusColor: STATUS_COLOR[status],
      isCurrent: sys.id === curSysId,
      isCrossBand: false,
      tooltip: `${sys.name || ''}: ${sysDevs.length} 设备 / 状态 ${status}`,
    })
  }
  // 2) 未分配系统桶 (system_id IS NULL 的非 cross_band 设备, 非空才显)
  const orphan = devices.filter(d => !d.system_id && !d.is_cross_system)
  if (orphan.length > 0) {
    const status = _bucketStatus(orphan)
    out.push({
      key: 'sys-none',
      label: '未分配',
      deviceCount: orphan.length,
      statusColor: STATUS_COLOR[status],
      isCurrent: curSysId === null && curDev !== null,
      isCrossBand: false,
      tooltip: `未分配系统: ${orphan.length} 设备`,
    })
  }
  // 3) 跨频合路器桶 (项目级, 独立显示, 不参与算分 — 决策 13)
  const crossBand = devices.filter(d => d.is_cross_system)
  if (crossBand.length > 0) {
    const status = _bucketStatus(crossBand)
    out.push({
      key: 'cross-band',
      label: '⚡ 跨频合路',
      deviceCount: crossBand.length,
      statusColor: STATUS_COLOR[status],
      isCurrent: false,  // 跨频固定不参与"当前位置"标记
      isCrossBand: true,
      tooltip: `跨频合路器: ${crossBand.length} 台 (独立显示, 不参与健康度算分)`,
    })
  }
  return out
})

const currentSystemLabel = computed(() => {
  if (level.value !== 2 || !parentDeviceId.value) return ''
  const dev = deviceMap.value[parentDeviceId.value]
  if (!dev) return ''
  if (!dev.system_id) return '未分配系统'
  const sys = projectSystems.value.find(s => s.id === dev.system_id)
  return sys?.name || `系统 ${dev.system_id}`
})

// DRILL_DOWN_RELAXED: 双击近端机 → 二级, 兼容多种命名 + dbId fallback
function _isJfrp(typeName) {
  const t = String(typeName || '').toLowerCase()
  return t.includes('近端') || t === 'frp' || t.includes('jfrp') || t.includes('回拉')
}
async function drillDown(nodeData) {
  const dev = deviceMap.value[nodeData.deviceId]
  if (!dev) {
    console.warn('[topo] drillDown skip: device not in map', nodeData)
    return
  }
  const typeName = deviceTypeName(dev)
  if (!_isJfrp(typeName)) {
    console.warn('[topo] drillDown skip: not a near-end device', { typeName, dev })
    return
  }
  // 聚合成员 dbId=null → 用 deviceId fallback (后端未兼容则 autoLayout 重建)
  // AGG_MEMBER_FRONTEND_OK: 聚合成员 dbId=null → -dev.id (负数)，后端已识别
  parentNodeId.value = nodeData.dbId ?? (-dev.id)
  parentDeviceName.value = dev.name || `近端机 #${dev.id}`
  parentDeviceId.value = dev.id  // S5.A 缩略图当前位置标记
  level.value = 2
  loaded.value = false
  await loadCanvas()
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
  parentDeviceId.value = null
  loaded.value = false
  await loadCanvas()
}

onMounted(async () => {
  await nextTick()
  initGraph()
  await Promise.all([loadDevices(), loadActiveAlarms(), loadSystems()])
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
/* S7.C width 由 :style 内联控制 (避开 PostCSS shorthand 合并 + class binding 问题) */
.topology-graph {
  position: absolute;
  top: 0; left: 0; bottom: 0;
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

/* === S5.A 一级缩略图 (二级拓扑顶部, plan §6.2) === */
.topo-minimap {
  position: absolute;
  top: 92px;          /* 在 toolbar (top:20+~44=~64) 下方留 28px 间隔 */
  right: 20px;
  min-width: 220px;
  max-width: 360px;
  padding: 10px 12px;
  background: rgba(15, 20, 36, 0.92);
  backdrop-filter: blur(10px);
  border: 1px solid rgba(168, 85, 247, 0.25);
  border-radius: 10px;
  box-shadow: 0 6px 24px rgba(0,0,0,0.5);
  pointer-events: auto;
  z-index: 9;
}
.minimap-title {
  font-size: 10px;
  color: #94a3b8;
  letter-spacing: 1px;
  text-transform: uppercase;
  margin-bottom: 6px;
}
.minimap-row {
  display: flex; flex-wrap: wrap; gap: 6px;
}
.minimap-cell {
  position: relative;
  display: inline-flex; align-items: center; gap: 6px;
  padding: 4px 8px;
  background: rgba(255,255,255,0.04);
  border: 1px solid rgba(255,255,255,0.08);
  border-radius: 6px;
  font-size: 11px; color: #cbd5e1;
  cursor: default;
  transition: all 0.2s;
}
.minimap-cell:hover { background: rgba(255,255,255,0.08); }
.minimap-cell.minimap-current {
  background: rgba(6,182,212,0.18);
  border-color: rgba(6,182,212,0.6);
  color: #06b6d4;
  box-shadow: 0 0 12px rgba(6,182,212,0.4);
}
.minimap-cell.minimap-crossband {
  border-color: rgba(168,85,247,0.45);
  background: rgba(168,85,247,0.10);
}
.minimap-dot {
  width: 8px; height: 8px; border-radius: 50%;
  flex-shrink: 0;
  box-shadow: 0 0 6px currentColor;
}
.minimap-label { font-weight: 500; }
.minimap-count {
  font-size: 10px; color: #64748b;
  padding: 1px 5px;
  background: rgba(255,255,255,0.05);
  border-radius: 3px;
}
.minimap-arrow {
  position: absolute;
  bottom: -10px; left: 50%;
  transform: translateX(-50%);
  color: #06b6d4;
  font-size: 10px;
  text-shadow: 0 0 4px rgba(6,182,212,0.8);
  animation: minimap-arrow-bounce 1.4s ease-in-out infinite;
}
@keyframes minimap-arrow-bounce {
  0%, 100% { transform: translateX(-50%) translateY(0); }
  50%      { transform: translateX(-50%) translateY(-3px); }
}
.minimap-empty {
  font-size: 11px; color: #64748b; padding: 4px 8px;
  font-style: italic;
}
.minimap-current-line {
  margin-top: 8px;
  padding-top: 6px;
  border-top: 1px dashed rgba(255,255,255,0.08);
  font-size: 11px;
  color: #06b6d4;
}

/* === S7.C 设备详情面板 浮动右侧 (5.13 加宽到 480) === */
.topo-ddp-wrap {
  position: absolute;
  top: 92px; right: 20px;
  bottom: 20px;
  width: 480px;
  z-index: 20;
}
.topo-ddp-wrap > * { height: 100%; max-height: 100%; }

.topo-ddp-slide-enter-active, .topo-ddp-slide-leave-active {
  transition: opacity 0.25s, transform 0.25s;
}
.topo-ddp-slide-enter-from, .topo-ddp-slide-leave-to {
  opacity: 0;
  transform: translateX(20px);
}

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

/* T5 聚合节点: stroke 加粗 + 实线 (区别于单设备) */
.topo-node-body.topo-node-aggregate {
  stroke-width: 2.5 !important;
}

/* S7.C 单击选中节点视觉 — 青色描边 + 双层光晕 (覆盖告警呼吸动画) */
.topo-node-body.topo-node-selected {
  stroke: #06b6d4 !important;
  stroke-width: 3.5 !important;
  filter: drop-shadow(0 0 14px rgba(6, 182, 212, 0.85))
          drop-shadow(0 0 4px rgba(6, 182, 212, 1));
  animation: none !important;  /* 选中时停告警呼吸 */
}

/* S5.B 跨频合路器: 紫色脉冲 + 状态独立 (决策 13: 不参与算分) */
.topo-node-body.topo-node-crossband {
  stroke: #a855f7 !important;
  filter: drop-shadow(0 0 8px rgba(168,85,247,0.55));
  animation: topo-crossband-glow 2.4s ease-in-out infinite;
}
@keyframes topo-crossband-glow {
  0%, 100% { stroke-width: 2; stroke-opacity: 1; }
  50%      { stroke-width: 3; stroke-opacity: 0.7; }
}
/* 跨频合路器自身的告警状态走 stroke + 内描边双层 (告警时再加 dashed 内圈) — 简化第一期就用紫色覆盖 */
.topo-node-body.topo-node-crossband.topo-status-critical { animation-duration: 0.8s; }
.topo-node-body.topo-node-crossband.topo-status-alarm    { animation-duration: 1.4s; }
.topo-node-body.topo-node-crossband.topo-status-offline  { opacity: 0.55; animation: none; }


/* T5.2 长按 1s 视觉反馈: 一段亮色沿边框走一圈 (进度条感觉)
   节点 96×48, 周长 ≈ 288, rx 8 圆角忽略;
   stroke-dasharray = 一段 48px 亮 + 240px 透明, stroke-dashoffset 288 → 0 走一圈
*/
.topo-node-body.topo-longpress {
  stroke: #06b6d4 !important;
  stroke-width: 3 !important;
  stroke-dasharray: 48 240;
  stroke-dashoffset: 288;
  animation: topo-longpress-walk 1s linear forwards;
  filter: drop-shadow(0 0 8px rgba(6,182,212,0.6));
}
@keyframes topo-longpress-walk {
  from { stroke-dashoffset: 288; }
  to   { stroke-dashoffset: 0; }
}

/* === 链路流光 (T4.3 单线版) ===
   dashoffset 0 → -20 一个方向, 不区分上下行
*/
@keyframes topo-flow {
  from { stroke-dashoffset: 0; }
  to   { stroke-dashoffset: -20; }
}
.topo-link.topo-link-normal     { animation: topo-flow 1.4s linear infinite; }
.topo-link.topo-link-link_alarm { animation: topo-flow 2.8s linear infinite; }
.topo-link.topo-link-critical {
  animation: topo-flow 0.7s linear infinite, topo-shake-stroke 0.4s ease-in-out infinite;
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

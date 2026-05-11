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
        <span class="topo-level">一级拓扑 · 系统总览</span>
        <span v-if="canvas" class="topo-meta">v{{ canvas.version }} · {{ nodes.length }} 节点 · {{ links.length }} 连线</span>
      </div>
      <div class="topo-actions">
        <button class="topo-btn" disabled title="T2 实现">
          <Wand2 :size="14" /> 自动布局
        </button>
        <button class="topo-btn" disabled title="T2 实现">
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
import { Snapline } from '@antv/x6-plugin-snapline'
import { Network, Wand2, Plus, Maximize2 } from 'lucide-vue-next'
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

function initGraph() {
  if (!graphEl.value || graph) return
  graph = new Graph({
    container: graphEl.value,
    autoResize: true,
    grid: {
      size: 16,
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
  })
  graph.use(new Snapline({ sharp: true }))
}

function zoomToFit() {
  if (!graph) return
  if (nodes.value.length === 0) {
    graph.zoomTo(1)
    graph.centerContent()
  } else {
    graph.zoomToFit({ padding: 40, maxScale: 1.2 })
  }
}

async function loadCanvas() {
  if (!props.projectId) return
  try {
    const data = await api.get(`/api/topology/canvas/${props.projectId}?level=1`)
    canvas.value = data.canvas
    nodes.value = data.nodes || []
    links.value = data.links || []
  } catch (e) {
    canvas.value = null
    nodes.value = []
    links.value = []
  } finally {
    loaded.value = true
  }
}

onMounted(async () => {
  await nextTick()
  initGraph()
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
.topo-info { display: flex; align-items: baseline; gap: 12px; }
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

<!--
  FloorCalibrationView — T11 模式 A 楼层标定 (Phase A: 静态渲染骨架)

  Phase A 范围 (本切片):
    ✓ 楼层选择 (项目 + 区域+楼层 联级)
    ✓ scale=NULL 楼层挡门 (中央卡引导)
    ✓ 楼层图加载 (Blob → object URL, PNG + SVG 同路径)
    ✓ 已标定 markers 静态渲染
    ✓ 未标定设备列表 (左侧)
    ✓ Footer 统计 (已/应/率)
    ✓ 初始 fit-to-container
    ✗ 拖拽 (Phase B)
    ✗ 缩放/平移 (Phase C)
-->
<template>
  <div class="cal-view">
    <!-- 顶部工具栏 -->
    <div class="cal-toolbar">
      <div class="tb-group">
        <label class="tb-label">楼层:</label>
        <select v-model="selectedFloorId" @change="onFloorChange" class="tb-select">
          <option :value="null">— 选择楼层 —</option>
          <optgroup v-for="a in areas" :key="a.id" :label="a.name">
            <option
              v-for="f in a.floors"
              :key="f.id"
              :value="f.id"
              :disabled="!f.scale"
            >
              {{ f.name }}{{ !f.scale ? ' ⚠ 未配比例尺' : '' }}
            </option>
          </optgroup>
        </select>
      </div>

      <div class="tb-group" v-if="floor && floor.scale">
        <label class="tb-label">
          <input type="checkbox" v-model="showCalibrated" />
          显示已标定 ({{ calibrated.length }})
        </label>
      </div>

      <button v-if="floor && floor.scale" class="tb-btn" @click="resetView">复位视图</button>

      <div class="tb-spacer"></div>

      <div class="tb-info" v-if="floor && floor.scale">
        比例尺: <span class="mono">{{ floor.scale.toFixed(2) }} px/m</span>,
        尺寸: <span class="mono">{{ floor.image_width }}×{{ floor.image_height }}</span>
        <span v-if="floor.image_type === 'svg'" class="badge-svg">SVG</span>
        <span v-else class="badge-png">PNG</span>
      </div>
    </div>

    <!-- 主体: 左侧未标定 + 右侧画布 -->
    <div class="cal-body">
      <!-- 左侧: 未标定设备 -->
      <aside class="pending-pane">
        <h4 class="pane-title">
          未标定设备
          <span class="count-badge">{{ pending.length }}</span>
        </h4>
        <div v-if="!floor" class="pane-empty">先选择楼层</div>
        <div v-else-if="pending.length === 0" class="pane-empty">无未标定设备</div>
        <ul v-else class="pending-list">
          <li v-for="d in pending" :key="d.id" class="pending-item">
            <IconAssetThumb v-if="d.icon_asset" :asset="d.icon_asset" :size="22" />
            <span v-else class="pending-icon-empty">📍</span>
            <div class="pending-info">
              <div class="pending-name">{{ d.name }}</div>
              <div class="pending-meta">
                {{ d.type || d.device_type || '—' }}
                <span v-if="d.floor_id == null" class="meta-flag">未分配楼层</span>
                <span v-else-if="d.floor_id !== floor.id" class="meta-flag">他楼层</span>
              </div>
            </div>
          </li>
        </ul>
      </aside>

      <!-- 右侧: 画布 -->
      <div class="canvas-container" ref="canvasRef">
        <!-- scale=NULL 拦截卡 -->
        <div v-if="floor && !floor.scale" class="canvas-block">
          <div class="block-card">
            <div class="block-icon">⚠️</div>
            <h3>该楼层未配置比例尺</h3>
            <p>设备坐标存储为<strong>米制</strong>, 必须先在楼层管理为该楼层配置比例尺 (px/m), 才能进行标定.</p>
            <p class="block-hint">楼层: <strong>{{ floor.name }}</strong> ({{ floor.image_width }}×{{ floor.image_height }} {{ floor.image_type }})</p>
            <button class="ctrl-primary" @click="goToFloorMgmt">前往楼层管理 →</button>
          </div>
        </div>

        <!-- 无楼层选中提示 -->
        <div v-else-if="!floor" class="canvas-block">
          <div class="block-card light">
            <div class="block-icon">📍</div>
            <h3>请先选择楼层</h3>
            <p>从顶部选择要标定的楼层, 比例尺已配置的楼层即可拖拽设备落图.</p>
          </div>
        </div>

        <!-- 楼层图 + markers -->
        <div v-else class="stage-wrap" :style="stageStyle">
          <img
            :src="imageUrl"
            class="stage-img"
            :width="floor.image_width"
            :height="floor.image_height"
            @load="onImageLoad"
            @dragstart.prevent
          />
          <!-- 已标定 markers -->
          <template v-if="showCalibrated">
            <div
              v-for="m in calibrated"
              :key="'cal-' + m.id"
              class="marker calibrated"
              :style="markerImagePxStyle(m)"
              :title="`${m.name} (${m.indoor_pos_x?.toFixed(2)}m, ${m.indoor_pos_y?.toFixed(2)}m)`"
            >
              <IconAssetThumb v-if="m.icon_asset" :asset="m.icon_asset" :size="24" />
              <span v-else class="marker-fallback">●</span>
            </div>
          </template>
        </div>

        <!-- Loading -->
        <div v-if="loading" class="canvas-loading">加载中…</div>
      </div>
    </div>

    <!-- Footer 统计 -->
    <footer class="cal-footer" v-if="floor && floor.scale">
      已标定 <strong>{{ stats.tagged }}</strong> /
      应落图 <strong>{{ stats.total }}</strong>,
      标定率 <strong>{{ ratePct }}%</strong>
      <span class="footer-hint">(本楼层 {{ calibrated.length }} 已标 / {{ pending.length }} 未标)</span>
    </footer>
  </div>
</template>

<script setup>
import { ref, computed, reactive, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'
import { useProjectStore } from '../stores/project'
import IconAssetThumb from '../components/IconAssetThumb.vue'
import { fitTransform } from '../utils/floor-coords.js'

const router = useRouter()
const projectStore = useProjectStore()

// ── 状态 ──────────────────────────────────────────
const areas = ref([])               // [{id, name, floors: [...]}]
const selectedFloorId = ref(null)   // 当前楼层 id
const floor = ref(null)             // 当前楼层完整对象
const imageUrl = ref(null)          // Blob object URL
const loading = ref(false)
const showCalibrated = ref(true)
const canvasRef = ref(null)

const pending = ref([])             // 未标定 (本楼层未标定 + 项目内未分楼层)
const calibrated = ref([])          // 本楼层已标定
const stats = ref({ total: 0, tagged: 0, untagged: 0, rate: 0 })

const view = reactive({ scale: 1, tx: 0, ty: 0 })

// ── computed ──────────────────────────────────────
const ratePct = computed(() => Math.round((stats.value.rate || 0) * 100))

const stageStyle = computed(() => ({
  transform: `translate(${view.tx}px, ${view.ty}px) scale(${view.scale})`,
  transformOrigin: '0 0',
  width: floor.value ? floor.value.image_width + 'px' : '0',
  height: floor.value ? floor.value.image_height + 'px' : '0',
}))

// ── 方法 ──────────────────────────────────────────
async function loadAreas() {
  const pid = projectStore.currentProjectId
  if (!pid) { areas.value = []; return }
  try {
    areas.value = await api.get(`/api/areas?project_id=${pid}`)
  } catch (e) {
    console.error('areas load error', e)
    areas.value = []
  }
}

async function onFloorChange() {
  // 切换楼层: 释放旧 imageUrl, 重置 view, 加载新 floor
  releaseImageUrl()
  floor.value = null
  pending.value = []
  calibrated.value = []
  if (!selectedFloorId.value) return

  // 找楼层对象
  for (const a of areas.value) {
    const f = (a.floors || []).find(x => x.id === selectedFloorId.value)
    if (f) { floor.value = f; break }
  }
  if (!floor.value) return

  if (!floor.value.scale) return  // scale=NULL 不加载图
  if (!floor.value.hasFloorPlan) return // 没图也不加载

  loading.value = true
  try {
    // 加载图片 (PNG/SVG 同路径)
    const r = await fetch(`/api/floors/${floor.value.id}/image`, {
      credentials: 'include',
    })
    if (!r.ok) throw new Error('image fetch failed: ' + r.status)
    const blob = await r.blob()
    imageUrl.value = URL.createObjectURL(blob)
    // 加载设备
    await loadDevices()
    await loadStats()
  } catch (e) {
    console.error('floor load error', e)
  } finally {
    loading.value = false
  }
}

async function loadDevices() {
  const pid = projectStore.currentProjectId
  if (!pid) return
  try {
    const r = await api.get(`/api/devices/positionable?project_id=${pid}`)
    const all = r.items || []
    const fid = floor.value.id
    calibrated.value = all.filter(d =>
      d.floor_id === fid && d.calibration_status !== 'untagged' &&
      d.indoor_pos_x != null && d.indoor_pos_y != null
    )
    pending.value = all.filter(d =>
      (d.floor_id === fid && d.calibration_status === 'untagged') ||
      d.floor_id == null
    )
  } catch (e) {
    console.error('devices load error', e)
  }
}

async function loadStats() {
  const pid = projectStore.currentProjectId
  if (!pid || !floor.value) return
  try {
    const r = await api.get(`/api/devices/positionable/stats?project_id=${pid}&floor_id=${floor.value.id}`)
    stats.value = {
      total: r.total ?? 0,
      tagged: r.tagged ?? 0,
      untagged: r.untagged ?? 0,
      rate: r.rate ?? 0,
    }
  } catch (e) {
    console.error('stats load error', e)
  }
}

function onImageLoad() {
  resetView()
}

function resetView() {
  if (!canvasRef.value || !floor.value) return
  const rect = canvasRef.value.getBoundingClientRect()
  const t = fitTransform(rect.width, rect.height, floor.value.image_width, floor.value.image_height)
  view.scale = t.scale
  view.tx = t.tx
  view.ty = t.ty
}

function markerImagePxStyle(m) {
  // marker 在 stage 内, 用图像像素直接定位 (transform 由父级 stage 应用)
  const px = (m.indoor_pos_x || 0) * floor.value.scale
  const py = (m.indoor_pos_y || 0) * floor.value.scale
  return {
    left: px + 'px',
    top: py + 'px',
  }
}

function releaseImageUrl() {
  if (imageUrl.value) {
    URL.revokeObjectURL(imageUrl.value)
    imageUrl.value = null
  }
}

function goToFloorMgmt() {
  // 楼层管理在 /map (MapManagement)
  router.push('/map')
}

// ── 生命周期 ──────────────────────────────────────
onMounted(async () => {
  if (projectStore.projects.length === 0) {
    await projectStore.fetchProjects()
  }
  await loadAreas()
})

onBeforeUnmount(() => {
  releaseImageUrl()
})

// 项目切换 → 重新拉 areas, 清空当前楼层
watch(() => projectStore.currentProjectId, async () => {
  selectedFloorId.value = null
  floor.value = null
  releaseImageUrl()
  pending.value = []
  calibrated.value = []
  await loadAreas()
})
</script>

<style scoped>
.cal-view {
  display: flex; flex-direction: column;
  height: calc(100vh - 240px);  /* 留出 header + stats + tabs */
  min-height: 480px;
  background: var(--white, #fff);
  border: 1px solid var(--border-light, #e0e0e0);
  border-radius: var(--radius-md, 6px);
  overflow: hidden;
}

/* ── Toolbar ────────────────────────── */
.cal-toolbar {
  display: flex; align-items: center; gap: 16px;
  padding: 10px 14px;
  background: var(--bg-2, #f5f7fa);
  border-bottom: 1px solid var(--border-light, #e0e0e0);
  font-size: 13px;
}
.tb-group { display: flex; align-items: center; gap: 6px; }
.tb-label { color: var(--text-2, #555); }
.tb-select {
  padding: 5px 10px; border: 1px solid var(--border, #ccd); border-radius: 4px;
  background: #fff; min-width: 220px;
}
.tb-btn {
  padding: 5px 12px; border: 1px solid var(--border, #ccd);
  border-radius: 4px; background: #fff; cursor: pointer;
}
.tb-btn:hover { background: var(--bg-3, #eef2f7); }
.tb-spacer { flex: 1; }
.tb-info { color: var(--text-3, #888); font-size: 12px; }
.tb-info .mono { font-family: ui-monospace, Menlo, monospace; }
.badge-svg, .badge-png {
  display: inline-block; padding: 1px 6px; margin-left: 6px;
  font-size: 10px; border-radius: 8px;
}
.badge-svg { background: #fef3c7; color: #92400e; }
.badge-png { background: #dbeafe; color: #1e40af; }

/* ── 主体 ──────────────────────────── */
.cal-body { display: flex; flex: 1; min-height: 0; }
.pending-pane {
  width: 280px; flex-shrink: 0;
  border-right: 1px solid var(--border-light, #e0e0e0);
  display: flex; flex-direction: column;
  background: #fafbfc;
}
.pane-title {
  margin: 0; padding: 10px 14px;
  font-size: 13px; font-weight: 600; color: var(--text, #222);
  border-bottom: 1px solid var(--border-light, #e0e0e0);
  display: flex; justify-content: space-between; align-items: center;
}
.count-badge {
  background: var(--primary, #1976D2); color: #fff;
  font-size: 11px; padding: 1px 8px; border-radius: 10px;
}
.pane-empty {
  padding: 32px 16px; text-align: center;
  color: var(--text-3, #888); font-size: 12px;
}
.pending-list { list-style: none; padding: 6px 0; margin: 0; overflow-y: auto; flex: 1; }
.pending-item {
  display: flex; align-items: center; gap: 10px;
  padding: 8px 14px; cursor: grab;
  border-left: 3px solid transparent;
  transition: background 0.15s, border-left-color 0.15s;
}
.pending-item:hover {
  background: #fff;
  border-left-color: var(--primary, #1976D2);
}
.pending-icon-empty {
  width: 22px; height: 22px;
  display: inline-flex; align-items: center; justify-content: center;
  font-size: 14px;
}
.pending-info { flex: 1; min-width: 0; }
.pending-name {
  font-size: 13px; color: var(--text, #222);
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.pending-meta {
  font-size: 11px; color: var(--text-3, #888); margin-top: 2px;
}
.meta-flag {
  margin-left: 6px; padding: 0 6px;
  background: #fef3c7; color: #92400e; border-radius: 8px; font-size: 10px;
}

/* ── 画布 ──────────────────────────── */
.canvas-container {
  flex: 1; position: relative; overflow: hidden;
  background:
    repeating-linear-gradient(45deg, #f4f4f4 0 8px, #fff 8px 16px);
}
.stage-wrap {
  position: absolute; top: 0; left: 0;
  user-select: none;
}
.stage-img {
  display: block; pointer-events: none;
  user-select: none; -webkit-user-drag: none;
}
.marker {
  position: absolute;
  transform: translate(-50%, -50%);
  pointer-events: auto;
  cursor: pointer;
}
.marker.calibrated {
  /* 已标定 marker 半透明边圈, 视觉区分待标定 */
  filter: drop-shadow(0 1px 3px rgba(0,0,0,0.3));
}
.marker-fallback {
  display: inline-block; width: 24px; height: 24px;
  font-size: 18px; line-height: 24px; text-align: center;
  background: var(--primary, #1976D2); color: #fff; border-radius: 50%;
}

/* ── 拦截/空状态卡 ───────────────── */
.canvas-block {
  position: absolute; inset: 0;
  display: flex; align-items: center; justify-content: center;
  padding: 20px;
}
.block-card {
  background: #fff;
  border: 1px solid var(--border-light, #e0e0e0);
  border-radius: 12px;
  padding: 32px 40px;
  max-width: 480px;
  text-align: center;
  box-shadow: 0 4px 16px rgba(0,0,0,0.06);
}
.block-card.light { border-style: dashed; }
.block-icon { font-size: 40px; margin-bottom: 12px; }
.block-card h3 { margin: 0 0 12px; font-size: 16px; color: var(--text, #222); }
.block-card p { margin: 6px 0; color: var(--text-2, #555); font-size: 13px; line-height: 1.6; }
.block-hint { font-size: 12px; color: var(--text-3, #888); }
.ctrl-primary {
  margin-top: 16px;
  padding: 8px 20px;
  background: var(--primary, #1976D2); color: #fff;
  border: none; border-radius: 4px; cursor: pointer;
  font-size: 13px;
}
.ctrl-primary:hover { background: #1565C0; }

.canvas-loading {
  position: absolute; top: 12px; right: 12px;
  background: rgba(0,0,0,0.7); color: #fff;
  padding: 6px 12px; border-radius: 4px; font-size: 12px;
}

/* ── Footer ───────────────────────── */
.cal-footer {
  padding: 8px 14px;
  background: var(--bg-2, #f5f7fa);
  border-top: 1px solid var(--border-light, #e0e0e0);
  font-size: 12px; color: var(--text-2, #555);
}
.cal-footer strong { color: var(--text, #222); }
.footer-hint { margin-left: 16px; color: var(--text-3, #888); }
</style>

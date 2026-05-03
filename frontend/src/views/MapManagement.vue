<!--
  地图区域 Tab — 重构版骨架 (P2)
  - 左: 区域列表 (区域 -> 楼层树形)
  - 右: 共享主地图, 所有区域多边形同时叠加
  - P3/P4/P5 入口暂用 toast 占位
-->
<template>
  <div class="map-tab">
    <!-- P4: 楼层批量添加向导 (全屏接管 Tab 内容区) -->
    <FloorBatchWizard v-if="floorWizardArea"
                      :area="floorWizardArea"
                      :map="map"
                      @done="onFloorWizardDone"
                      @cancel="onFloorWizardCancel" />

    <!-- 用 v-show 保持 layout 始终挂载, 避免地图实例丢失 -->
    <div v-show="!floorWizardArea" class="layout">
      <!-- 左: 区域 / 楼层 列表 -->
      <aside class="panel panel-tree" :class="{ disabled: createAreaVisible }">
        <div class="panel-head">
          <strong>项目区域</strong>
          <button class="ctrl ctrl-primary ctrl-sm" @click="onCreateArea">
            <Plus :size="13" /> 新建区域
          </button>
        </div>
        <div class="tree-body">
          <div v-if="loading && !areas.length" class="muted center pad">加载中…</div>
          <div v-else-if="!areas.length" class="muted center pad">
            还没有区域, 点 "+ 新建区域" 开始
          </div>
          <div v-else>
            <div v-for="a in areas" :key="a.id" class="area-block">
              <!-- 区域行 -->
              <div class="area-row" :class="{ active: selectedAreaId === a.id }"
                   @click="selectArea(a)">
                <span class="chev"
                      :class="{ open: openAreas.has(a.id) }"
                      @click.stop="toggleArea(a.id)">
                  <ChevronRight :size="13" v-if="!openAreas.has(a.id)" />
                  <ChevronDown :size="13" v-else />
                </span>
                <Building2 :size="14" class="area-icon" />
                <span class="area-name">{{ a.name }}</span>
                <span class="badge"
                      :title="`${(a.floors || []).length} 个楼层`">
                  {{ (a.floors || []).length }}
                </span>
                <button class="btn-icon-mini" @click.stop="onEditArea(a)" title="编辑区域边界">
                  <Pencil :size="12" />
                </button>
                <button class="btn-icon-mini" @click.stop="onEditFloors(a)" title="楼层编辑 (新建/修改楼层数据)">
                  <Layers :size="12" />
                </button>
                <button class="btn-icon-mini btn-danger" @click.stop="onDeleteArea(a)" title="删除区域">
                  <Trash2 :size="12" />
                </button>
              </div>

              <!-- 楼层子列表 -->
              <div v-if="openAreas.has(a.id)" class="floors-wrap">
                <div v-if="!(a.floors || []).length" class="muted sm floor-empty">
                  暂无楼层 · 点击区域行的 <Layers :size="11" style="vertical-align:-2px" /> 进入楼层编辑
                </div>
                <div v-else>
                  <div v-for="f in sortedFloors(a)" :key="f.id" class="floor-row"
                       @click="onSelectFloor(a, f)">
                    <Layers :size="12" class="floor-icon" />
                    <span class="floor-name">{{ f.name }}</span>
                    <span v-if="f.is_basis" class="badge-basis" title="基准楼层">基准</span>
                    <span class="floor-meta muted sm">
                      <span v-if="f.image_type === 'svg'" class="badge-svg" title="矢量 SVG">SVG</span>
                      <span v-else-if="f.hasFloorPlan" class="badge-png" title="位图 PNG">PNG</span>
                      <span v-else class="muted">无图纸</span>
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
        <div class="tree-foot muted sm">
          {{ areas.length }} 个区域 · {{ totalFloors }} 个楼层
        </div>
      </aside>

      <!-- 右: 共享主地图 -->
      <section class="panel panel-map">
        <div ref="mapEl" class="map-canvas"></div>
        <!-- 图纸叠加层（layerTransform 已保存的区域）-->
        <div v-for="ov in overlayPositions" :key="ov.areaId"
             class="map-floor-overlay"
             :style="ov.style">
          <img :src="ov.imgUrl"
               :style="{ transform: `rotate(${ov.rotate}deg)`, clipPath: ov.clipPath, WebkitClipPath: ov.clipPath }"
               class="map-floor-overlay-img"
               draggable="false" />
        </div>
        <div v-if="!areas.length && !loading" class="map-overlay-empty muted">
          <MapPin :size="40" />
          <p>暂无区域可展示</p>
        </div>
      </section>
    </div>

    <!-- P3: 创建/编辑 区域向导抽屉 -->
    <CreateAreaDrawer
      v-model:visible="createAreaVisible"
      :map="map"
      :project-id="projectId"
      :editing-area="editingArea"
      @created="onAreaCreated"
      @updated="onAreaUpdated" />

    <NfToast v-model:visible="toast.visible" :message="toast.msg" :type="toast.type" />
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onBeforeUnmount, nextTick, watch } from 'vue'
import {
  Plus, Pencil, Trash2, Building2, Layers, MapPin, ChevronRight, ChevronDown,
} from 'lucide-vue-next'
import { api } from '../api'
import NfToast from '../components/NfToast.vue'
import CreateAreaDrawer from '../components/CreateAreaDrawer.vue'
import FloorBatchWizard from './FloorBatchWizard.vue'

// ── State ──
const loading = ref(true)
const areas = ref([])
const openAreas = reactive(new Set())
const selectedAreaId = ref(null)

// P3: 创建/编辑 区域向导
const createAreaVisible = ref(false)
const editingArea = ref(null)        // null=创建; 对象=编辑

// P4: 楼层批量添加向导. 非 null 时全屏接管 Tab
const floorWizardArea = ref(null)

// 当前项目 ID (从路由 / 全局 store 取; 本地单项目暂从 area.project_id 推)
const projectId = ref(null)

const toast = reactive({ visible: false, msg: '', type: 'success' })
function showToast(msg, type = 'success') {
  toast.msg = msg; toast.type = type; toast.visible = true
}

// ── 图纸叠加层 ──
const mapTick = ref(0)
const areaOverlays = ref(new Map())   // areaId → { imgUrl, sw, ne, rotate, opacity }
const overlayPositions = computed(() => {
  void mapTick.value
  if (!map || !window.AMap) return []
  const result = []
  for (const [areaId, od] of areaOverlays.value) {
    const sw = map.lngLatToContainer(new window.AMap.LngLat(od.sw[0], od.sw[1]))
    const ne = map.lngLatToContainer(new window.AMap.LngLat(od.ne[0], od.ne[1]))
    const left = Math.min(sw.x, ne.x)
    const top  = Math.min(sw.y, ne.y)
    const w    = Math.abs(ne.x - sw.x)
    const h    = Math.abs(ne.y - sw.y)
    // clip-path 优先用 cropPolygon (图纸像素 → 百分比), 没有时 fallback 到 boundaryPolygon
    let clipPath = 'none'
    const cp = od.cropPolygon
    if (Array.isArray(cp) && cp.length >= 3 && od.imgW && od.imgH) {
      // crop polygon 在图纸自然像素空间, 图片以 100%×100% 填充 overlay,
      // 所以 polygon 点 (px, py) → (px/imgW*100%, py/imgH*100%)
      const pts = cp.map(p => {
        const px = p.x ?? p[0]
        const py = p.y ?? p[1]
        const cx = (px / od.imgW * 100).toFixed(2)
        const cy = (py / od.imgH * 100).toFixed(2)
        return `${cx}% ${cy}%`
      })
      clipPath = `polygon(${pts.join(', ')})`
    } else {
      // Fallback: boundary polygon 地理 → 百分比
      const bp = od.boundaryPolygon
      if (Array.isArray(bp) && bp.length >= 3 && w > 0 && h > 0) {
        const pts = bp.map(p => {
          const ll = map.lngLatToContainer(new window.AMap.LngLat(p[0], p[1]))
          const cx = ((ll.x - left) / w * 100).toFixed(2)
          const cy = ((ll.y - top) / h * 100).toFixed(2)
          return `${cx}% ${cy}%`
        })
        clipPath = `polygon(${pts.join(', ')})`
      }
    }
    console.log('[MainMap overlay]', { areaId, rotate: od.rotate, sw: od.sw, ne: od.ne, hasCropPoly: !!od.cropPolygon, imgW: od.imgW, imgH: od.imgH, clipPath })
    result.push({
      areaId,
      imgUrl:  od.imgUrl,
      rotate:  od.rotate || 0,
      clipPath,
      style:   { position: 'absolute', left: left + 'px', top: top + 'px', width: w + 'px', height: h + 'px', pointerEvents: 'none', zIndex: 50 },
    })
  }
  return result
})

async function loadAreaOverlays() {
  const token = localStorage.getItem('netflex_token')
  for (const area of areas.value) {
    const lt = area.layerTransform
    if (!Array.isArray(lt?.sw) || !Array.isArray(lt?.ne)) continue
    const floors = area.floors || []
    if (!floors.length) continue
    if (areaOverlays.value.has(area.id)) continue   // 已加载跳过
    const sorted = [...floors].sort((a, b) => (a.floor_num ?? 999) - (b.floor_num ?? 999))
    const basis = sorted.find(f => f.is_basis) || sorted.find(f => f.floor_num === 1) || sorted[0]
    if (!basis) continue
    try {
      const resp = await fetch(`/api/floors/${basis.id}/image`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      })
      if (!resp.ok) continue
      const blob = await resp.blob()
      const imgUrl = URL.createObjectURL(blob)
      // 读取真实自然尺寸 (crop_polygon 同坐标空间)
      const _img = new Image()
      await new Promise((res) => { _img.onload = res; _img.onerror = res; _img.src = imgUrl })
      const imgW = _img.naturalWidth || basis.image_width || 1000
      const imgH = _img.naturalHeight || basis.image_height || 1000
      const next = new Map(areaOverlays.value)
      next.set(area.id, {
        imgUrl,
        sw: lt.sw, ne: lt.ne,
        rotate: lt.rotate || 0,
        boundaryPolygon: area.boundaryPolygon || [],
        cropPolygon: basis.crop_polygon || null,    // 基准层选框 (图纸像素)
        imgW, imgH,                                  // 自然图尺寸
      })
      areaOverlays.value = next
    } catch { /* skip */ }
  }
}

function refreshAreaOverlay(area) {
  // 更新单个区域的叠加层坐标（wizard 关闭后调用）
  const lt = area?.layerTransform
  if (!lt?.sw || !lt?.ne) return
  if (!areaOverlays.value.has(area.id)) return   // 图片未加载，走 loadAreaOverlays 流程
  const next = new Map(areaOverlays.value)
  const existing = next.get(area.id)
  // 更新 cropPolygon (用户可能在 wizard 中改了基准层选框)
  const floors = area.floors || []
  const basis = floors.find(f => f.is_basis) || floors.find(f => f.floor_num === 1) || floors[0]
  next.set(area.id, {
    ...existing,
    sw: lt.sw, ne: lt.ne,
    rotate: lt.rotate || 0,
    boundaryPolygon: area.boundaryPolygon || [],
    cropPolygon: basis?.crop_polygon || existing.cropPolygon || null,
  })
  areaOverlays.value = next
}

// ── 加载 ──
async function loadAreas() {
  loading.value = true
  try {
    const list = await api.get('/api/areas')
    areas.value = Array.isArray(list) ? list : (list.items || [])
    // 推断项目 id (本地单项目, 任一区域的 project_id 即可)
    if (areas.value.length && areas.value[0].project_id) {
      projectId.value = areas.value[0].project_id
    } else {
      // 兜底: 拉一次项目列表取首个
      try {
        const projs = await api.get('/api/projects')
        const arr = Array.isArray(projs) ? projs : (projs.items || [])
        if (arr.length) projectId.value = arr[0].id
      } catch { /* ignore */ }
    }
    if (areas.value.length && openAreas.size === 0) openAreas.add(areas.value[0].id)
    await nextTick()
    drawAllPolygons()
    loadAreaOverlays()
    if (areas.value.length && !selectedAreaId.value) {
      selectArea(areas.value[0], { skipFly: true })
    }
  } catch (e) {
    showToast(e.message || '加载失败', 'error')
  } finally {
    loading.value = false
  }
}

const totalFloors = computed(() =>
  areas.value.reduce((acc, a) => acc + (a.floors || []).length, 0)
)

function sortedFloors(area) {
  return (area.floors || []).slice().sort((a, b) => {
    if (a.floor_num != null && b.floor_num != null) return a.floor_num - b.floor_num
    if (a.floor_num != null) return -1
    if (b.floor_num != null) return 1
    return (a.sort_order || 0) - (b.sort_order || 0) || a.id - b.id
  })
}

// ── AMap ──
const mapEl = ref(null)
let map = null
const polygons = new Map()

const POLY_STYLE_DEFAULT = {
  strokeColor: '#3b82f6', strokeWeight: 2, strokeOpacity: 0.8,
  fillColor: '#3b82f6', fillOpacity: 0.10,
}
const POLY_STYLE_ACTIVE = {
  strokeColor: '#1d4ed8', strokeWeight: 3, strokeOpacity: 1,
  fillColor: '#3b82f6', fillOpacity: 0.30,
}

function initMap() {
  if (!mapEl.value || !window.AMap) return
  map = new window.AMap.Map(mapEl.value, {
    zoom: 16,
    center: [121.473701, 31.230416],
    viewMode: '2D',
  })
  map.on('mapmove', () => { mapTick.value++ })
  map.on('zoomchange', () => { mapTick.value++ })
}

function drawAllPolygons() {
  if (!map) return
  for (const p of polygons.values()) map.remove(p)
  polygons.clear()

  for (const a of areas.value) {
    if (!Array.isArray(a.boundaryPolygon) || a.boundaryPolygon.length < 3) continue
    const isActive = a.id === selectedAreaId.value
    const poly = new window.AMap.Polygon({
      path: a.boundaryPolygon,
      ...(isActive ? POLY_STYLE_ACTIVE : POLY_STYLE_DEFAULT),
      cursor: 'pointer',
      bubble: false,
    })
    poly.on('click', () => selectArea(a))
    map.add(poly)
    polygons.set(a.id, poly)
  }
  if (areas.value.length && !selectedAreaId.value && polygons.size > 0) {
    map.setFitView(Array.from(polygons.values()), false, [40, 40, 40, 40])
  }
}

function refreshPolygonStyles() {
  for (const [aid, poly] of polygons.entries()) {
    poly.setOptions(aid === selectedAreaId.value ? POLY_STYLE_ACTIVE : POLY_STYLE_DEFAULT)
  }
}

function flyToArea(area) {
  if (!map || !area) return
  const center = area.center || (area.boundaryPolygon?.length ? area.boundaryPolygon[0] : null)
  if (!center) return
  map.setZoomAndCenter(18, center, false, 400)
}

// ── 列表交互 ──
function selectArea(area, opts = {}) {
  if (!area) return
  selectedAreaId.value = area.id
  openAreas.add(area.id)
  refreshPolygonStyles()
  if (!opts.skipFly) flyToArea(area)
}
function toggleArea(id) {
  openAreas.has(id) ? openAreas.delete(id) : openAreas.add(id)
}

// ── 入口 ──
function onCreateArea() {
  editingArea.value = null
  createAreaVisible.value = true
}
function onEditArea(a) {
  // 传入完整区域对象, 抽屉直接打开 Step 3 锁定预览态
  editingArea.value = {
    id: a.id,
    name: a.name,
    center: a.center,
    boundaryPolygon: a.boundaryPolygon || [],
    layerTransform: a.layerTransform || null,
    floors: a.floors || [],
    scale: a.scale ?? null,  // Issue 1: 区域级比例尺透传
  }
  createAreaVisible.value = true
}
function onEditFloors(a) {
  // 楼层编辑入口: 区域有楼层 → 加载现有数据进每一步; 没有 → 从 Step 1 开始
  // 全字段透传 (含 center / bounds / boundaryPolygon / layerTransform), Step 5 地图位置校准依赖这些
  floorWizardArea.value = {
    ...a,
    floors: a.floors || [],
  }
}
function onFloorWizardCancel() { floorWizardArea.value = null }
async function onFloorWizardDone(addedFloors) {
  showToast(`楼层编辑已保存`, 'success')
  const editedId = floorWizardArea.value?.id
  floorWizardArea.value = null
  // 清除旧叠加层缓存，让 loadAreas → loadAreaOverlays 重新拉取最新 layerTransform
  if (editedId) {
    const next = new Map(areaOverlays.value)
    const old = next.get(editedId)
    if (old?.imgUrl) URL.revokeObjectURL(old.imgUrl)
    next.delete(editedId)
    areaOverlays.value = next
  }
  await loadAreas()
}
function onSelectFloor(a, f) { selectArea(a) /* P4 后续: 加载平面图叠加 */ }

async function onAreaCreated(newId) {
  showToast('区域创建成功', 'success')
  await loadAreas()
  const created = areas.value.find(a => a.id === newId)
  if (created) selectArea(created)
}
async function onAreaUpdated(id) {
  showToast('区域已更新', 'success')
  await loadAreas()
  const updated = areas.value.find(a => a.id === id)
  if (updated) selectArea(updated)
}
async function onDeleteArea(a) {
  const floorCount = (a.floors || []).length
  const msg = floorCount > 0
    ? `确认删除区域「${a.name}」？该区域包含 ${floorCount} 个楼层及其上传图纸，删除后不可恢复。`
    : `确认删除区域「${a.name}」？此操作不可恢复。`
  if (!confirm(msg)) return
  try {
    await api.delete(`/api/areas/${a.id}`)
    showToast('区域已删除', 'success')
    if (selectedAreaId.value === a.id) selectedAreaId.value = null
    openAreas.delete(a.id)
    await loadAreas()
  } catch (e) {
    showToast(e.message || '删除失败', 'error')
  }
}

// 向导关闭后, layout 从 display:none 恢复, AMap 容器尺寸可能未自动刷
watch(floorWizardArea, async (n, o) => {
  if (o && !n) {
    await nextTick()
    if (map && typeof map.resize === 'function') {
      try { map.resize() } catch { /* ignore */ }
    }
  }
})

// ── 生命周期 ──
onMounted(async () => {
  initMap()
  await loadAreas()
})
onBeforeUnmount(() => {
  if (map) { map.destroy(); map = null }
  polygons.clear()
  for (const od of areaOverlays.value.values()) {
    if (od.imgUrl) URL.revokeObjectURL(od.imgUrl)
  }
  areaOverlays.value = new Map()
})
</script>

<style scoped>
.map-tab {
  padding: 0;
  display: flex; flex-direction: column;
  flex: 1; min-height: 0;
  width: 100%;
}
.layout {
  display: grid; grid-template-columns: 360px 1fr; gap: 16px;
  flex: 1; min-height: 0;
  width: 100%;  /* Chrome 下 flex column + grid 子元素 cross-axis 不会自动撑满, 显式声明 */
}
@media (max-width: 900px) { .layout { grid-template-columns: 1fr; } }

.panel {
  background: var(--white); border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
  display: flex; flex-direction: column;
  overflow: hidden;
  min-height: 0;
  height: 100%;
}

/* ── 左侧 ── */
.panel-tree .panel-head {
  padding: 10px 14px;
  display: flex; justify-content: space-between; align-items: center;
  border-bottom: 1px solid var(--border-light);
  background: var(--surface);
  flex-shrink: 0;
}
.tree-body { flex: 1; overflow-y: auto; padding: 6px 4px; }
.tree-foot {
  padding: 8px 14px; flex-shrink: 0;
  border-top: 1px solid var(--border-light);
  background: var(--surface);
  font-size: 11px;
}

.area-block { margin: 2px 0; }
.area-row {
  display: flex; align-items: center; gap: 6px;
  height: 32px; padding: 0 8px;
  cursor: pointer;
  font-size: 13px; color: var(--text);
  border-radius: var(--radius-sm);
  margin: 1px 4px;
  position: relative;
}
.area-row:hover { background: var(--surface); }
.area-row.active {
  background: var(--accent-bg); color: var(--accent); font-weight: 500;
}
.area-row.active::before {
  content: ''; position: absolute; left: 0; top: 4px; bottom: 4px; width: 3px;
  background: var(--accent); border-radius: 2px;
}
.chev {
  width: 16px; height: 22px;
  display: inline-flex; align-items: center; justify-content: center;
  color: var(--text-3); border-radius: 3px;
}
.chev:hover { background: var(--border-light); color: var(--text); }
.area-icon { color: var(--text-3); flex-shrink: 0; }
.area-row.active .area-icon { color: var(--accent); }
.area-name {
  flex: 1; min-width: 0;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.badge {
  padding: 1px 7px; font-size: 11px; font-weight: 500;
  background: var(--border-light); color: var(--text-3);
  border-radius: 10px; min-width: 22px; text-align: center;
  font-family: var(--font-num);
  line-height: 1.4; flex-shrink: 0;
}
.area-row.active .badge {
  background: rgba(59, 130, 246, 0.18); color: var(--accent);
}

/* 楼层列表 */
.floors-wrap { padding-left: 26px; padding-bottom: 4px; }
.floor-row {
  display: flex; align-items: center; gap: 6px;
  height: 28px; padding: 0 8px;
  cursor: pointer;
  font-size: 12px; color: var(--text-2);
  border-radius: var(--radius-sm);
  margin: 1px 0;
}
.floor-row:hover { background: var(--surface); }
.floor-icon { color: var(--text-3); flex-shrink: 0; }
.floor-name {
  flex: 1; min-width: 0;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.floor-meta { flex-shrink: 0; }
.badge-svg, .badge-png {
  display: inline-block;
  padding: 1px 5px; font-size: 10px; font-weight: 600;
  border-radius: 3px;
}
.badge-svg { background: rgba(34, 197, 94, 0.15); color: #16a34a; }
.badge-png { background: rgba(148, 163, 184, 0.18); color: var(--text-3); }
.badge-basis {
  display: inline-block;
  padding: 1px 6px; font-size: 10px; font-weight: 600;
  border-radius: 3px;
  background: rgba(245, 158, 11, 0.18);
  color: #d97706;
  flex-shrink: 0;
}
.floor-empty { padding: 6px 10px; }

/* 抽屉打开时禁用区域列表 */
.panel-tree.disabled {
  pointer-events: none;
  opacity: 0.55;
  filter: grayscale(0.2);
}

.btn-icon-mini {
  width: 22px; height: 22px; border: none; background: transparent;
  color: var(--text-3); cursor: pointer; border-radius: 3px;
  display: inline-flex; align-items: center; justify-content: center;
  visibility: hidden; flex-shrink: 0;
}
.area-row:hover .btn-icon-mini,
.floor-row:hover .btn-icon-mini { visibility: visible; }
.btn-icon-mini:hover {
  background: var(--white); box-shadow: 0 0 0 1px var(--border-light);
  color: var(--text);
}
.btn-icon-mini.btn-danger:hover {
  background: #fee2e2; color: #dc2626;
  box-shadow: 0 0 0 1px #fca5a5;
}

/* ── 右侧地图 ── */
.panel-map {
  position: relative;
  padding: 0;
}
.map-canvas { width: 100%; height: 100%; }
.map-floor-overlay {
  position: absolute;
  pointer-events: none;
  z-index: 50;
}
.map-floor-overlay-img {
  width: 100%; height: 100%;
  display: block;
  transform-origin: center center;
}
.map-overlay-empty {
  position: absolute; inset: 0;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  gap: 10px;
  pointer-events: none;
  color: var(--text-3);
}

.muted { color: var(--text-3); }
.sm { font-size: 11px; }
.center { text-align: center; }
.pad { padding: 30px 10px; }
</style>

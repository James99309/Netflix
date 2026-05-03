<!--
  创建区域 向导抽屉 (P3)
  - 3 步: 基本信息 → 边界绘制 → 预览提交
  - 通过 map prop 接管父组件的 AMap 实例,
    自己挂/卸载 click handler, 关闭时清理 marker / polygon / polyline
-->
<template>
  <Teleport to="body">
    <!-- 不放遮罩: 抽屉旁边的地图保持可点, 用户能继续点地图调中心点/画多边形 -->
    <Transition name="drawer-slide">
      <aside class="drawer-panel create-area-drawer" v-if="visible">
        <header class="drawer-header">
          <h3 class="drawer-title">
            <Building2 :size="16" />
            {{ isEdit ? '编辑项目区域' : '创建项目区域' }}
          </h3>
          <button class="btn-icon" @click="confirmClose"><X :size="18" /></button>
        </header>

        <!-- 步骤进度条 (已完成步骤可点击回退, 未来步骤需走 "下一步")
             编辑现有区域时不显示进度条, 直达 Step 3 -->
        <div class="step-bar" v-if="!isEdit">
          <div class="step"
               :class="{ active: step === 1, done: step > 1, clickable: step > 1 }"
               @click="step > 1 && goToStep(1)">
            <span class="step-dot">{{ step > 1 ? '✓' : '1' }}</span>
            <span class="step-label">基本信息</span>
          </div>
          <div class="step-sep" :class="{ done: step > 1 }"></div>
          <div class="step"
               :class="{ active: step === 2, done: step > 2, clickable: step > 2 }"
               @click="step > 2 && goToStep(2)">
            <span class="step-dot">{{ step > 2 ? '✓' : '2' }}</span>
            <span class="step-label">边界绘制</span>
          </div>
          <div class="step-sep" :class="{ done: step > 2 }"></div>
          <div class="step" :class="{ active: step === 3 }">
            <span class="step-dot">3</span>
            <span class="step-label">预览提交</span>
          </div>
        </div>

        <div class="drawer-body">
          <!-- ── Step 1: 基本信息 ── -->
          <div v-if="step === 1" class="step-content">
            <div class="form-row">
              <label>区域名称 <span class="req">*</span></label>
              <input v-model="form.name" class="ctrl ctrl-input"
                     placeholder="如: 公司大楼 / 主航站楼 / 1#仓库" />
            </div>

            <div class="form-row">
              <label>地址搜索 (可选)</label>
              <div class="addr-row">
                <input v-model="addrQuery" class="ctrl ctrl-input"
                       placeholder="输入关键字定位中心点"
                       @keyup.enter="doSearch" />
                <button class="ctrl ctrl-primary" @click="doSearch" :disabled="searching">
                  <Search :size="13" /> {{ searching ? '搜索中…' : '搜索' }}
                </button>
              </div>
              <div v-if="searchResults.length" class="search-results">
                <div v-for="(poi, i) in searchResults" :key="i" class="search-item"
                     @click="pickPoi(poi)">
                  <div class="poi-name">{{ poi.name }}</div>
                  <div class="poi-addr muted sm">{{ poi.address || poi.district || '' }}</div>
                </div>
              </div>
            </div>

            <div class="form-row">
              <label>中心点</label>
              <div class="coord-row">
                <span class="muted sm">经度</span>
                <input :value="form.center?.[0] ?? ''" class="ctrl ctrl-input readonly-coord"
                       readonly style="max-width:140px" />
                <span class="muted sm">纬度</span>
                <input :value="form.center?.[1] ?? ''" class="ctrl ctrl-input readonly-coord"
                       readonly style="max-width:140px" />
              </div>
              <div v-if="!form.center" class="muted sm">
                点击地图任意位置取中心点, 或先用上方搜索定位
              </div>
              <div v-else class="muted sm">已选中, 可继续点地图调整, 或拖动 marker 微调</div>
            </div>
          </div>

          <!-- ── Step 2: 边界绘制 ── -->
          <div v-else-if="step === 2" class="step-content">
            <div class="info-banner" :class="{ accent: form.polygon.length >= 3 }">
              <Pencil :size="14" />
              <span>{{ drawTip }}</span>
            </div>

            <div class="vertex-panel">
              <div class="vertex-head">
                <span>顶点列表 <span class="muted">({{ form.polygon.length }})</span></span>
                <div class="vertex-tools">
                  <button class="ctrl ctrl-ghost ctrl-sm" @click="undoLastPoint"
                          :disabled="!form.polygon.length" title="撤销最后一个">
                    <Undo2 :size="12" /> 撤销
                  </button>
                  <button class="ctrl ctrl-ghost ctrl-sm" @click="resetPolygon"
                          :disabled="!form.polygon.length" title="全部清空">
                    <RotateCcw :size="12" /> 清空
                  </button>
                </div>
              </div>

              <div v-if="!form.polygon.length" class="vertex-empty muted sm">
                还未放置任何顶点 · 点击地图开始
              </div>
              <ol v-else class="vertex-list">
                <li v-for="(p, i) in form.polygon" :key="i"
                    :class="{ hover: hoveredVertexIdx === i, start: i === 0 && form.polygon.length >= 3 }"
                    @mouseenter="hoveredVertexIdx = i"
                    @mouseleave="hoveredVertexIdx = -1">
                  <span class="vertex-num">{{ i + 1 }}</span>
                  <span class="mono sm vertex-coord">
                    {{ p[0].toFixed(6) }}, {{ p[1].toFixed(6) }}
                  </span>
                  <button class="btn-icon-mini" @click="removePoint(i)"
                          title="删除该点"><X :size="11" /></button>
                </li>
              </ol>

              <div class="vertex-hint muted sm">
                · 地图上 <strong>拖动</strong> 编号圆圈可调位置<br>
                · <strong>点击</strong> 编号圆圈删除该点 (起点绿色圆圈点一下 = 闭合)
              </div>
            </div>

            <div class="actions-inline">
              <button class="ctrl ctrl-primary" @click="closePolygon"
                      :disabled="form.polygon.length < 3">
                闭合多边形 ({{ form.polygon.length }}/3+)
              </button>
            </div>
          </div>

          <!-- ── Step 3: 预览 / 编辑多边形 ── -->
          <div v-else class="step-content">
            <div class="info-banner" :class="editingPolygon ? 'editing' : 'success'">
              <Pencil v-if="editingPolygon" :size="14" />
              <Check v-else :size="14" />
              <span v-if="editingPolygon">
                编辑模式: <strong>拖动</strong>顶点移位 · <strong>点击</strong>顶点删除 ·
                <strong>点击中点</strong>插入新顶点
              </span>
              <span v-else>
                多边形已闭合, {{ form.polygon.length }} 个顶点. 检查无误后 <strong>确认创建</strong>;
                需调整点 <strong>编辑</strong>
              </span>
            </div>

            <!-- 名称 / 中心点 概览 -->
            <div class="preview-card">
              <div class="preview-row">
                <span class="muted sm">名称</span>
                <strong>{{ form.name }}</strong>
              </div>
              <div class="preview-row">
                <span class="muted sm">中心点</span>
                <span class="mono sm">
                  {{ form.center?.[0]?.toFixed(6) }}, {{ form.center?.[1]?.toFixed(6) }}
                </span>
              </div>
            </div>

            <!-- Issue 1 根治: 区域级比例尺 (px/m) + cascade 到楼层 -->
            <div class="preview-card scale-card">
              <div class="preview-row scale-row">
                <span class="muted sm">区域比例尺 <span class="hint">(px/m)</span></span>
                <input type="number" v-model.number="form.scale"
                       placeholder="如 12.34 (室内定位必填)"
                       min="0" step="0.01" class="ctrl ctrl-input scale-input" />
              </div>
              <div v-if="isEdit && (props.editingArea?.floors?.length || 0) > 0" class="cascade-row">
                <label class="cascade-check">
                  <input type="checkbox" v-model="form.syncScaleToFloors" />
                  <span>同时应用到本区域所有楼层 ({{ props.editingArea.floors.length }} 个)</span>
                </label>
                <div class="muted sm cascade-hint">
                  保存后, 区域内含未设比例尺的楼层全部同步为该值. 防止室内定位丢失关键参数
                </div>
              </div>
              <div v-else-if="!isEdit" class="muted sm cascade-hint">
                创建后新增楼层时, 未填比例尺会自动取此值
              </div>
            </div>

            <!-- 顶点列表 (一直可见) -->
            <div class="vertex-panel">
              <div class="vertex-head">
                <span>顶点列表 <span class="muted">({{ form.polygon.length }})</span></span>
                <div v-if="editingPolygon" class="vertex-tools">
                  <button class="ctrl ctrl-ghost ctrl-sm" @click="undoLastPoint"
                          :disabled="!form.polygon.length">
                    <Undo2 :size="12" /> 撤销
                  </button>
                </div>
              </div>
              <ol class="vertex-list">
                <li v-for="(p, i) in form.polygon" :key="i"
                    :class="{ hover: hoveredVertexIdx === i, start: i === 0 }"
                    @mouseenter="hoveredVertexIdx = i"
                    @mouseleave="hoveredVertexIdx = -1">
                  <span class="vertex-num">{{ i + 1 }}</span>
                  <span class="mono sm vertex-coord">
                    {{ p[0].toFixed(6) }}, {{ p[1].toFixed(6) }}
                  </span>
                  <button v-if="editingPolygon" class="btn-icon-mini" @click="removePoint(i)"
                          title="删除该点"><X :size="11" /></button>
                </li>
              </ol>
              <div v-if="editingPolygon" class="vertex-hint muted sm">
                · 顶点之间的虚线圆 = 中点, 点击可在该位置插入新顶点
              </div>
            </div>

            <!-- 编辑/重绘 按钮 -->
            <div class="actions-inline">
              <template v-if="!editingPolygon">
                <button class="ctrl ctrl-ghost" @click="startEditing">
                  <Pencil :size="13" /> 编辑多边形
                </button>
                <button class="ctrl ctrl-danger" @click="redrawPolygon">
                  <RotateCcw :size="13" /> 重绘
                </button>
              </template>
              <template v-else>
                <button class="ctrl ctrl-ghost" @click="cancelEditing">
                  <X :size="13" /> 取消编辑
                </button>
                <button class="ctrl ctrl-primary" @click="finishEditing">
                  <Check :size="13" /> 完成编辑
                </button>
              </template>
            </div>

            <div v-if="submitError" class="error-box">{{ submitError }}</div>
          </div>
        </div>

        <!-- ── 底部操作 ── -->
        <footer class="drawer-footer">
          <button class="ctrl ctrl-ghost" @click="confirmClose" :disabled="submitting">
            取消
          </button>
          <button v-if="step > 1 && !isEdit" class="ctrl ctrl-ghost" @click="prevStep" :disabled="submitting">
            上一步
          </button>
          <button v-if="step === 1" class="ctrl ctrl-primary"
                  :disabled="!canNextStep1" @click="goStep2">
            下一步 <ChevronRight :size="13" />
          </button>
          <button v-else-if="step === 2" class="ctrl ctrl-primary"
                  :disabled="form.polygon.length < 3" @click="goStep3">
            下一步 <ChevronRight :size="13" />
          </button>
          <button v-else class="ctrl ctrl-primary"
                  :disabled="submitting || editingPolygon"
                  :title="editingPolygon ? '请先 完成编辑 / 取消编辑' : ''"
                  @click="submit">
            <Save :size="13" /> {{ submitting ? (isEdit ? '保存中…' : '创建中…') : (isEdit ? '保存修改' : '确认创建') }}
          </button>
        </footer>
      </aside>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, reactive, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { Building2, X, Search, Pencil, ChevronRight, Save, Undo2, RotateCcw, Check } from 'lucide-vue-next'
import { api } from '../api'

const props = defineProps({
  visible: { type: Boolean, default: false },
  map: { type: Object, default: null },          // AMap.Map 实例
  projectId: { type: Number, default: null },
  // 传入则进入"编辑模式": 直接打开 Step 3 锁定预览, 提交走 PUT /api/areas/:id
  // 形如 { id, name, center, boundaryPolygon }
  editingArea: { type: Object, default: null },
})
const emit = defineEmits(['update:visible', 'created', 'updated'])

const isEdit = computed(() => !!props.editingArea)

// ── State ──
const step = ref(1)
const form = reactive({
  name: '',
  center: null,        // [lng, lat]
  polygon: [],         // [[lng, lat], ...]
  scale: null,         // 区域级比例尺 (px/m), Issue 1 根治
  syncScaleToFloors: true,  // 改 scale 时是否下发到本区域所有楼层 (默认勾)
})
const addrQuery = ref('')
const searchResults = ref([])
const searching = ref(false)
const submitting = ref(false)
const submitError = ref('')

// Step 2 动态提示
const drawTip = computed(() => {
  const n = form.polygon.length
  if (n === 0) return '点击地图开始绘制第 1 个顶点 (至少 3 个才能闭合)'
  if (n === 1) return `已放第 1 个顶点. 继续点击添加下一个`
  if (n === 2) return `已放 2 个顶点. 至少需要 3 个, 继续点击`
  return `已放 ${n} 个顶点. 点 起点绿圈 或底部 "闭合多边形" 结束`
})

// ── 地图操作 (与父组件共享 props.map) ──
let marker = null              // Step 1 中心点 marker
let polygonObj = null          // Step 2/3 已确定多边形 (visualization)
let polylineObj = null         // 旧版用; 仅 2 个点时画线
let previewLine = null         // Step 2 鼠标 hover 实时预览线
let vertexMarkers = []         // 顶点编号 marker (可拖/可点删)
let midpointMarkers = []       // Step 3 编辑模式下的中点 marker (点击在边上插入顶点)
let _lastMarkerInteractAt = 0  // 防止 marker click 穿透到地图
let mapShifted = 0             // 抽屉打开时已经向左平移的像素 (关闭恢复)
let polygonSnapshot = null     // 进入编辑模式时的快照, 取消时还原

// 列表 hover 高亮对应 map marker. 必须在任何 watch/computed 使用前声明 (避免 TDZ)
const hoveredVertexIdx = ref(-1)
const editingPolygon = ref(false)   // Step 3 子状态: false=锁定预览 / true=可拖删插

watch(hoveredVertexIdx, () => {
  // Step 2 始终绘制 marker; Step 3 仅编辑模式下绘制
  if (step.value === 2 || (step.value === 3 && editingPolygon.value)) {
    drawVertices()
  }
})

const DRAWER_WIDTH = 460

function _removeAll() {
  if (!props.map) return
  for (const obj of [marker, polygonObj, polylineObj, previewLine]) {
    if (obj) props.map.remove(obj)
  }
  marker = polygonObj = polylineObj = previewLine = null
  _removeVertexMarkers()
  _removeMidpointMarkers()
}
function _removeVertexMarkers() {
  if (!props.map) return
  vertexMarkers.forEach(m => props.map.remove(m))
  vertexMarkers = []
}
function _removeMidpointMarkers() {
  if (!props.map) return
  midpointMarkers.forEach(m => props.map.remove(m))
  midpointMarkers = []
}
// 在每条边的中点放半透明 marker, 点击 = 在该位置插入新顶点
function drawMidpointMarkers() {
  if (!props.map || form.polygon.length < 2) return
  _removeMidpointMarkers()
  for (let i = 0; i < form.polygon.length; i++) {
    const a = form.polygon[i]
    const b = form.polygon[(i + 1) % form.polygon.length]
    const mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]
    const insertAt = i + 1
    const m = new window.AMap.Marker({
      position: mid,
      offset: new window.AMap.Pixel(-7, -7),
      content: `<div class="vertex-midpoint" title="点击在此插入新顶点"></div>`,
      zIndex: 110,
      bubble: false,
      cursor: 'crosshair',
    })
    m.on('click', () => {
      _lastMarkerInteractAt = Date.now()
      form.polygon.splice(insertAt, 0, mid)
      drawPolygon()
      drawVertices()
      drawMidpointMarkers()
    })
    props.map.add(m)
    midpointMarkers.push(m)
  }
}

function _detachClicks() {
  if (!props.map) return
  props.map.off('click', onMapClickStep1)
  props.map.off('click', onMapClickStep2)
  props.map.off('mousemove', onMapMoveStep2)
}

function cleanup() {
  _detachClicks()
  _removeAll()
  // 还原抽屉打开时的平移
  if (mapShifted && props.map) {
    props.map.panBy(mapShifted, 0)
    mapShifted = 0
  }
}

// 抽屉打开时把可视中心平移到地图当前 center: panBy 负 x
function adjustMapForDrawer() {
  if (!props.map || mapShifted) return
  const shift = -DRAWER_WIDTH / 2   // 视觉上把 center 推到左侧 (avoid 抽屉遮挡)
  props.map.panBy(shift, 0)
  mapShifted = -shift               // 记录正值, 关闭时再 panBy(+) 恢复
}

// ── Step 1: 中心点 ──
function enterStep1() {
  _detachClicks()
  if (props.map) props.map.on('click', onMapClickStep1)
}
function onMapClickStep1(e) {
  if (!e.lnglat) return
  const ll = [e.lnglat.getLng(), e.lnglat.getLat()]
  form.center = ll
  if (!marker) {
    marker = new window.AMap.Marker({
      position: ll, draggable: true, map: props.map,
      icon: new window.AMap.Icon({
        size: new window.AMap.Size(28, 36),
        image: 'https://webapi.amap.com/theme/v1.3/markers/n/mark_r.png',
        imageSize: new window.AMap.Size(28, 36),
      }),
    })
    marker.on('dragend', (ev) => {
      const p = ev.lnglat || marker.getPosition()
      form.center = [p.getLng(), p.getLat()]
    })
  } else {
    marker.setPosition(ll)
  }
}

// POI 搜索 (手动点按钮 OR 输入时自动 debounce)
async function doSearch() {
  if (!addrQuery.value.trim() || !window.AMap) { searchResults.value = []; return }
  searching.value = true
  try {
    await new Promise((resolve) => {
      window.AMap.plugin('AMap.PlaceSearch', () => {
        const ps = new window.AMap.PlaceSearch({ city: '全国', pageSize: 8 })
        ps.search(addrQuery.value.trim(), (status, result) => {
          if (status === 'complete' && result?.poiList?.pois?.length) {
            searchResults.value = result.poiList.pois
          } else {
            searchResults.value = []
          }
          resolve()
        })
      })
    })
  } finally { searching.value = false }
}

// 输入动态搜索 (debounce 400ms)
let _searchDebounce = null
watch(() => addrQuery.value, (v) => {
  if (_searchDebounce) clearTimeout(_searchDebounce)
  if (!v.trim()) { searchResults.value = []; return }
  _searchDebounce = setTimeout(() => {
    if (step.value === 1 && props.visible) doSearch()
  }, 400)
})
function pickPoi(poi) {
  if (!poi?.location) return
  const ll = [poi.location.lng, poi.location.lat]
  form.center = ll
  if (!marker) onMapClickStep1({ lnglat: { getLng: () => ll[0], getLat: () => ll[1] } })
  else marker.setPosition(ll)
  if (props.map) props.map.setZoomAndCenter(18, ll, false, 400)
  searchResults.value = []
}

// ── Step 2: 多边形 ──
function enterStep2() {
  _detachClicks()
  if (!props.map) return
  props.map.on('click', onMapClickStep2)
  props.map.on('mousemove', onMapMoveStep2)
  drawPolygon()
  drawVertices()
}
function onMapClickStep2(e) {
  if (!e.lnglat) return
  // 点击在 vertex marker 上时跳过 (已由 marker click 处理, 避免穿透)
  if (Date.now() - _lastMarkerInteractAt < 200) return
  const ll = [e.lnglat.getLng(), e.lnglat.getLat()]
  form.polygon.push(ll)
  drawPolygon()
  drawVertices()
}
function onMapMoveStep2(e) {
  if (!form.polygon.length || !e.lnglat) return
  if (previewLine) { props.map.remove(previewLine); previewLine = null }
  const cursor = [e.lnglat.getLng(), e.lnglat.getLat()]
  const last = form.polygon[form.polygon.length - 1]
  const path = [last, cursor]
  if (form.polygon.length >= 2) path.push(form.polygon[0])
  previewLine = new window.AMap.Polyline({
    path,
    strokeColor: '#ef4444',
    strokeStyle: 'dashed',
    strokeWeight: 1.5,
    strokeOpacity: 0.55,
    bubble: true,
    map: props.map,
  })
}
function drawPolygon() {
  if (polygonObj) { props.map.remove(polygonObj); polygonObj = null }
  if (polylineObj) { props.map.remove(polylineObj); polylineObj = null }
  if (form.polygon.length >= 3) {
    polygonObj = new window.AMap.Polygon({
      path: form.polygon,
      strokeColor: '#ef4444', strokeWeight: 2,
      fillColor: '#ef4444', fillOpacity: 0.2,
      map: props.map,
      bubble: true,
    })
  } else if (form.polygon.length >= 2) {
    polylineObj = new window.AMap.Polyline({
      path: form.polygon,
      strokeColor: '#ef4444', strokeWeight: 2,
      map: props.map,
      bubble: true,
    })
  }
}
// 绘制所有顶点的编号 marker (可拖, 点击删除, 起点绿色提示闭合)
function drawVertices() {
  if (!props.map) return
  _removeVertexMarkers()
  form.polygon.forEach((ll, idx) => {
    const isStart = idx === 0 && form.polygon.length >= 3
    const isHovered = hoveredVertexIdx.value === idx
    const cls = ['vertex-marker']
    if (isStart) cls.push('vertex-start')
    if (isHovered) cls.push('vertex-hover')
    const num = idx + 1
    const title = isStart ? '起点 - 点击可闭合多边形' : '拖动调整位置 · 点击删除'
    const m = new window.AMap.Marker({
      position: ll,
      draggable: true,
      offset: new window.AMap.Pixel(-11, -11),
      content: `<div class="${cls.join(' ')}" title="${title}">${num}</div>`,
      zIndex: 130,
      bubble: false,
      cursor: 'move',
    })
    m.on('click', () => {
      _lastMarkerInteractAt = Date.now()
      if (isStart) {
        closePolygon()
      } else {
        removePoint(idx)
      }
    })
    m.on('dragging', (ev) => {
      _lastMarkerInteractAt = Date.now()
      const p = ev.lnglat || m.getPosition()
      form.polygon[idx] = [p.getLng(), p.getLat()]
      drawPolygon()
    })
    m.on('dragend', (ev) => {
      _lastMarkerInteractAt = Date.now()
      const p = ev.lnglat || m.getPosition()
      form.polygon[idx] = [p.getLng(), p.getLat()]
      drawPolygon()
      if (editingPolygon.value) drawMidpointMarkers()
    })
    props.map.add(m)
    vertexMarkers.push(m)
  })
}
// 撤销最后一个顶点
function undoLastPoint() {
  if (!form.polygon.length) return
  form.polygon.pop()
  drawPolygon()
  drawVertices()
}
function removePoint(i) {
  form.polygon.splice(i, 1)
  drawPolygon()
  drawVertices()
  if (editingPolygon.value) drawMidpointMarkers()
}
function resetPolygon() {
  form.polygon = []
  drawPolygon()
  drawVertices()
}
function closePolygon() {
  if (form.polygon.length < 3) return
  goStep3()
}

// ── Step 切换 ──
const canNextStep1 = computed(() => form.name.trim() && form.center)
async function goStep2() {
  // Item 1: 名称查重预检 (避免到 submit 时才发现 409)
  const name = form.name.trim()
  if (!name) return
  try {
    const params = new URLSearchParams({ name })
    if (props.projectId != null) params.set('project_id', String(props.projectId))
    if (props.editingArea?.id != null) params.set('exclude_id', String(props.editingArea.id))
    const r = await api.get(`/api/areas/check-name?${params.toString()}`)
    if (r?.data?.exists) {
      submitError.value = `区域名称 "${name}" 已存在, 请换一个名字`
      return
    }
  } catch (e) {
    // 网络失败时不阻塞, 让用户继续 (后端 submit 时还会再校验)
    console.warn('[CreateAreaDrawer] check-name failed', e)
  }
  submitError.value = ''
  step.value = 2
  enterStep2()
}
function goStep3() {
  step.value = 3
  editingPolygon.value = false
  _detachClicks()
  // Step 3 默认锁定预览: 清掉 vertex marker / midpoint / preview line, 只留多边形
  _removeVertexMarkers()
  _removeMidpointMarkers()
  if (previewLine) { props.map.remove(previewLine); previewLine = null }
  drawPolygon()
}

// ── Step 3 子状态: 编辑多边形 ──
function startEditing() {
  // 拍快照供取消还原
  polygonSnapshot = form.polygon.map(p => [...p])
  editingPolygon.value = true
  // 不开 map.on('click') 加新顶点 (Step 3 只允许中点插入), 但 vertex 可拖/可删
  drawVertices()
  drawMidpointMarkers()
}
function finishEditing() {
  editingPolygon.value = false
  polygonSnapshot = null
  _removeVertexMarkers()
  _removeMidpointMarkers()
  drawPolygon()
}
function cancelEditing() {
  if (polygonSnapshot) {
    form.polygon = polygonSnapshot
    polygonSnapshot = null
  }
  editingPolygon.value = false
  _removeVertexMarkers()
  _removeMidpointMarkers()
  drawPolygon()
}
function redrawPolygon() {
  if (!confirm('清空当前多边形并重新绘制? 现有顶点将丢失.')) return
  form.polygon = []
  editingPolygon.value = false
  polygonSnapshot = null
  step.value = 2
  enterStep2()
}
function prevStep() {
  if (step.value === 2) goToStep(1)
  else if (step.value === 3) goToStep(2)
}
// 进度条点击回退专用 (target 必须小于当前步)
function goToStep(target) {
  if (target >= step.value) return
  step.value = target
  if (target === 1) enterStep1()
  else if (target === 2) enterStep2()
}

// ── 提交 ──
async function submit() {
  if (submitting.value) return
  submitting.value = true
  submitError.value = ''
  try {
    // 多边形有效时，用几何重心覆盖 form.center（比手动点击更准确）
    if (form.polygon.length >= 3) {
      const cx = form.polygon.reduce((s, p) => s + p[0], 0) / form.polygon.length
      const cy = form.polygon.reduce((s, p) => s + p[1], 0) / form.polygon.length
      form.center = [cx, cy]
    }
    if (isEdit.value) {
      // 若室内地图已定位，检测新边界是否导致叠加层异常裁剪（部分重叠或完全分离）
      if (props.editingArea.layerTransform && form.polygon.length >= 3) {
        const lt = props.editingArea.layerTransform
        if (lt.sw && lt.ne) {
          const sw = lt.sw, ne = lt.ne
          // Q5: 优先用各楼层 crop_polygon 投影顶点，无则 fallback 到 4角
          const rot = (lt.rotate || 0) * Math.PI / 180
          const centerLng = (sw[0] + ne[0]) / 2, centerLat = (sw[1] + ne[1]) / 2
          const spanLng = ne[0] - sw[0], spanLat = ne[1] - sw[1]
          const ptsToCheck = []
          const floorsWithCrop = (props.editingArea.floors || []).filter(fl =>
            Array.isArray(fl.crop_polygon) && fl.crop_polygon.length >= 3 && fl.image_width && fl.image_height)
          if (floorsWithCrop.length > 0) {
            const pixelToGeo = (px, py, W, H) => {
              const xn = px / W - 0.5, yn = py / H - 0.5
              const xr = xn * Math.cos(rot) - yn * Math.sin(rot)
              const yr = xn * Math.sin(rot) + yn * Math.cos(rot)
              return [centerLng + xr * spanLng, centerLat - yr * spanLat]
            }
            for (const fl of floorsWithCrop)
              for (const p of fl.crop_polygon)
                ptsToCheck.push(pixelToGeo(p.x ?? p[0], p.y ?? p[1], fl.image_width, fl.image_height))
          } else {
            ptsToCheck.push(sw, ne, [sw[0], ne[1]], [ne[0], sw[1]])
          }
          const pip = (pt, poly) => {
            let inside = false
            for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
              const xi = poly[i][0], yi = poly[i][1], xj = poly[j][0], yj = poly[j][1]
              if (((yi > pt[1]) !== (yj > pt[1])) && (pt[0] < (xj - xi) * (pt[1] - yi) / (yj - yi) + xi))
                inside = !inside
            }
            return inside
          }
          const insideCount = ptsToCheck.filter(c => pip(c, form.polygon)).length
          const partialOverlap = insideCount > 0 && insideCount < ptsToCheck.length
          const bcx = form.polygon.reduce((s, p) => s + p[0], 0) / form.polygon.length
          const bcy = form.polygon.reduce((s, p) => s + p[1], 0) / form.polygon.length
          const centroidInOverlay = bcx >= sw[0] && bcx <= ne[0] && bcy >= sw[1] && bcy <= ne[1]
          const disjoint = insideCount === 0 && !centroidInOverlay
          if (partialOverlap || disjoint) {
            submitting.value = false
            const judgeNote = floorsWithCrop.length > 0
              ? `📐 判断依据: ${floorsWithCrop.length} 个楼层选框 (黄虚线) 顶点投影到地图坐标做点-多边形测试`
              : '⚠️ 判断依据: 室内地图叠加层 4 角点 — 楼层尚未配置选框, 或图纸尺寸缺失. 建议在 Wizard Step 4 配置选框后再编辑边界'
            const msg = disjoint
              ? `${judgeNote}

新边界与室内地图选框区域完全不重叠，保存后地图上将看不到室内地图。建议保存后重新进入楼层编辑 → Step 5 重新校准位置。

确认继续保存？`
              : `${judgeNote}

新边界边缘穿过了室内地图选框区域，保存后地图显示将被异常裁剪。建议保存后重新进入楼层编辑 → Step 5 重新校准位置。

确认继续保存？`
            if (!confirm(msg)) return
            submitting.value = true
          }
        }
      }
      // 编辑现有区域: 一次 PUT 把 name/center/boundaryPolygon/scale 全更新
      const id = props.editingArea.id
      const putBody = {
        name: form.name.trim(),
        center: form.center,
        boundaryPolygon: form.polygon.length >= 3 ? form.polygon : null,
      }
      // Issue 1: 比例尺有变化时带 scale + sync_to_floors
      const oldScale = props.editingArea.scale ?? null
      const newScale = (form.scale === '' || form.scale == null) ? null : Number(form.scale)
      if (newScale !== oldScale) {
        putBody.scale = newScale
        putBody.sync_to_floors = !!form.syncScaleToFloors
      }
      await api.put(`/api/areas/${id}`, putBody)
      emit('updated', id)
    } else {
      // 创建: POST 名+中心+scale -> PUT 多边形 (POST 不接受 boundaryPolygon)
      const created = await api.post('/api/areas', {
        name: form.name.trim(),
        center: form.center,
        project_id: props.projectId,
        scale: (form.scale === '' || form.scale == null) ? null : Number(form.scale),
      })
      if (form.polygon.length >= 3) {
        await api.put(`/api/areas/${created.id}`, {
          boundaryPolygon: form.polygon,
        })
      }
      emit('created', created.id)
    }
    closeDrawer()
  } catch (e) {
    submitError.value = e.message || '提交失败'
  } finally {
    submitting.value = false
  }
}

// ── 关闭 ──
function confirmClose() {
  if (submitting.value) return
  // 编辑模式 + 多边形编辑中: 强提醒
  if (editingPolygon.value) {
    if (!confirm('正在编辑多边形, 关闭将丢弃改动. 确定关闭?')) return
  } else if (!isEdit.value && (form.name || form.center || form.polygon.length)) {
    // 创建模式 + 已填部分内容
    if (!confirm('已编辑的内容将丢失, 确定关闭?')) return
  }
  closeDrawer()
}
function closeDrawer() {
  cleanup()
  emit('update:visible', false)
}

// ── 监听 visible 切换 ──
watch(() => props.visible, (v) => {
  if (v) {
    addrQuery.value = ''
    searchResults.value = []
    submitError.value = ''
    if (isEdit.value && props.editingArea) {
      // 编辑模式: 跳过 Step 1/2, 直达 Step 3 锁定预览
      const a = props.editingArea
      form.name = a.name || ''
      form.center = a.center || (a.boundaryPolygon?.[0] || null)
      form.polygon = (a.boundaryPolygon || []).map(p => [...p])
      form.scale = a.scale ?? null  // Issue 1: 编辑时回填
      form.syncScaleToFloors = true
      step.value = 3
      editingPolygon.value = false
      _detachClicks()
      drawPolygon()
      // 飞到该区域
      if (props.map && form.center) {
        props.map.setZoomAndCenter(18, form.center, false, 200)
      }
    } else {
      // 创建模式: 正常 Step 1
      step.value = 1
      form.name = ''
      form.center = null
      form.polygon = []
      form.scale = null
      form.syncScaleToFloors = true
      enterStep1()
    }
    setTimeout(() => { if (props.visible) adjustMapForDrawer() }, 250)
  } else {
    cleanup()
  }
})

// Esc 关闭抽屉 (取代之前 mask 点击)
function _onEsc(e) { if (e.key === 'Escape' && props.visible) confirmClose() }
onMounted(() => document.addEventListener('keydown', _onEsc))
onBeforeUnmount(() => {
  document.removeEventListener('keydown', _onEsc)
  cleanup()
})
</script>

<style scoped>
.drawer-panel {
  position: fixed; top: 0; right: 0; bottom: 0;
  width: 460px; max-width: 100vw;
  background: var(--white); box-shadow: -2px 0 20px rgba(0,0,0,0.15);
  display: flex; flex-direction: column; z-index: 541;
}
.drawer-header {
  padding: 16px 20px; border-bottom: 1px solid var(--border-light);
  display: flex; justify-content: space-between; align-items: center;
}
.drawer-title {
  display: flex; align-items: center; gap: 8px;
  font-size: 16px; font-weight: 600;
}
.btn-icon {
  width: 28px; height: 28px; border: none; background: transparent;
  color: var(--text-3); cursor: pointer;
  border-radius: var(--radius-sm);
  display: inline-flex; align-items: center; justify-content: center;
}
.btn-icon:hover { background: var(--surface); color: var(--text); }

/* 步骤进度条 */
.step-bar {
  display: flex; align-items: center;
  padding: 14px 20px;
  background: var(--surface);
  border-bottom: 1px solid var(--border-light);
  flex-shrink: 0;
}
.step {
  display: flex; align-items: center; gap: 6px;
  color: var(--text-3); font-size: 12px;
  padding: 2px 4px; border-radius: 3px;
  user-select: none;
}
.step.clickable {
  cursor: pointer;
}
.step.clickable:hover {
  background: rgba(34, 197, 94, 0.10);
}
.step.clickable:hover .step-dot {
  filter: brightness(1.1);
}
.step-dot {
  width: 22px; height: 22px;
  display: inline-flex; align-items: center; justify-content: center;
  border-radius: 50%;
  background: var(--border-light); color: var(--text-3);
  font-weight: 600; font-size: 11px;
}
.step.active .step-dot { background: var(--accent); color: white; }
.step.done .step-dot { background: #16a34a; color: white; }
.step.active .step-label { color: var(--accent); font-weight: 500; }
.step.done .step-label { color: #16a34a; }
.step-sep {
  flex: 1; height: 1px;
  background: var(--border-light);
  margin: 0 8px;
}
.step-sep.done { background: #16a34a; }

.drawer-body {
  flex: 1; overflow-y: auto;
  padding: 18px 20px;
}
.step-content { }

.form-row { display: flex; flex-direction: column; gap: 6px; margin-bottom: 14px; }
.form-row label { font-size: 12px; font-weight: 500; color: var(--text-2); }
.req { color: var(--danger); }
.ctrl-input { width: 100%; }

.addr-row { display: grid; grid-template-columns: 1fr auto; gap: 8px; }
.coord-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.readonly-coord {
  background: var(--surface); color: var(--text-3); cursor: default;
}

.search-results {
  margin-top: 8px;
  border: 1px solid var(--border-light);
  border-radius: var(--radius-sm);
  max-height: 200px; overflow-y: auto;
}
.search-item {
  padding: 8px 10px; cursor: pointer;
  border-bottom: 1px solid var(--border-light);
  font-size: 12px;
}
.search-item:last-child { border-bottom: none; }
.search-item:hover { background: var(--surface); }
.poi-name { color: var(--text); font-weight: 500; }
.poi-addr { margin-top: 2px; }

.info-banner {
  display: flex; align-items: center; gap: 8px;
  padding: 10px 12px; margin-bottom: 14px;
  background: var(--accent-bg); color: var(--accent);
  font-size: 12px; border-radius: var(--radius-sm); line-height: 1.5;
}
.info-banner strong { font-weight: 600; }

/* 顶点面板 */
.vertex-panel {
  border: 1px solid var(--border-light);
  border-radius: var(--radius-sm);
  background: var(--surface);
  margin-bottom: 12px;
  overflow: hidden;
}
.vertex-head {
  display: flex; justify-content: space-between; align-items: center;
  padding: 8px 12px;
  background: var(--white);
  border-bottom: 1px solid var(--border-light);
  font-size: 12px; font-weight: 500;
}
.vertex-tools { display: flex; gap: 6px; }
.vertex-tools .ctrl-sm { height: 24px; padding: 0 8px; font-size: 11px; display: inline-flex; align-items: center; gap: 3px; }

.vertex-empty { padding: 14px 12px; text-align: center; }

.vertex-list {
  list-style: none; padding: 4px 0; margin: 0;
  max-height: 220px; overflow-y: auto;
  background: var(--white);
}
.vertex-list li {
  display: flex; align-items: center; gap: 8px;
  padding: 5px 10px; font-size: 12px;
  color: var(--text-2);
  cursor: default;
  transition: background 0.1s;
}
.vertex-list li.hover {
  background: rgba(59, 130, 246, 0.10);
  color: var(--accent);
}
.vertex-num {
  display: inline-flex; align-items: center; justify-content: center;
  width: 22px; height: 22px; border-radius: 50%;
  background: #ef4444; color: white;
  font-weight: 600; font-size: 11px;
  flex-shrink: 0;
  font-family: var(--font-num);
}
.vertex-list li.start .vertex-num { background: #16a34a; }
.vertex-list li.hover .vertex-num { outline: 2px solid rgba(59, 130, 246, 0.5); outline-offset: 1px; }
.vertex-coord { flex: 1; }
.vertex-hint {
  padding: 8px 12px;
  border-top: 1px dashed var(--border-light);
  background: var(--surface);
  line-height: 1.6;
  font-size: 11px;
}

.actions-inline { display: flex; gap: 8px; }
.btn-icon-mini {
  width: 20px; height: 20px; border: none; background: transparent;
  color: var(--text-3); cursor: pointer; border-radius: 3px;
  display: inline-flex; align-items: center; justify-content: center;
  margin-left: auto;
}
.btn-icon-mini:hover { background: var(--danger-bg); color: var(--danger); }

.preview-card {
  border: 1px solid var(--border-light);
  border-radius: var(--radius-sm);
  background: var(--surface);
  padding: 14px 16px;
}
.preview-row {
  display: flex; justify-content: space-between; align-items: center;
  padding: 6px 0;
  border-bottom: 1px dashed var(--border-light);
  font-size: 13px;
}
.preview-row:last-child { border-bottom: none; }
.preview-row strong { color: var(--text); font-weight: 600; }

.error-box {
  padding: 8px 12px; margin-top: 10px;
  background: var(--danger-bg); color: var(--danger);
  font-size: 12px; border-radius: var(--radius-sm);
}

.drawer-footer {
  padding: 12px 20px; border-top: 1px solid var(--border-light);
  display: flex; justify-content: flex-end; gap: 10px;
  flex-shrink: 0;
}
.drawer-footer .ctrl { display: inline-flex; align-items: center; gap: 4px; }

.muted { color: var(--text-3); }
.sm { font-size: 11px; }
.mono { font-family: var(--font-num); }

.drawer-slide-enter-active, .drawer-slide-leave-active {
  transition: transform .22s cubic-bezier(.22,.61,.36,1);
}
.drawer-slide-enter-from, .drawer-slide-leave-to { transform: translateX(100%); }

/* Issue 1: 区域比例尺 + cascade UX */
.scale-card { margin-top: 10px; padding: 10px 12px; background: var(--bg-2); border-radius: 6px; }
.scale-row { align-items: center; gap: 12px; }
.scale-input { width: 140px; }
.scale-input::placeholder { font-size: 11px; color: var(--text-3); }
.scale-row .hint { font-size: 11px; color: var(--text-3); }
.cascade-row { margin-top: 8px; padding-top: 8px; border-top: 1px dashed var(--border-1); }
.cascade-check { display: flex; align-items: center; gap: 6px; cursor: pointer; user-select: none; }
.cascade-check input[type="checkbox"] { cursor: pointer; }
.cascade-hint { margin-top: 4px; line-height: 1.5; }
</style>

<!-- 非 scoped: AMap 的 Marker content 渲染到 scope 外的 div, 必须用全局 class -->
<style>
.vertex-marker {
  width: 22px; height: 22px;
  background: #ef4444;
  color: white;
  border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-size: 11px; font-weight: 700;
  cursor: move;
  border: 2px solid white;
  box-shadow: 0 1px 4px rgba(0,0,0,0.3);
  user-select: none;
  font-family: 'SF Mono', Consolas, monospace;
  transition: transform 0.1s, box-shadow 0.1s;
}
.vertex-marker:hover {
  transform: scale(1.15);
  box-shadow: 0 2px 8px rgba(0,0,0,0.4);
}
.vertex-marker.vertex-start {
  background: #16a34a;
  cursor: pointer;
}
.vertex-marker.vertex-hover {
  transform: scale(1.25);
  box-shadow: 0 0 0 4px rgba(59, 130, 246, 0.4), 0 2px 10px rgba(0,0,0,0.4);
}

/* 中点 marker (Step 3 编辑模式: 点击在边中插入新顶点) */
.vertex-midpoint {
  width: 14px; height: 14px;
  background: rgba(239, 68, 68, 0.4);
  border: 1.5px dashed white;
  border-radius: 50%;
  cursor: crosshair;
  transition: transform 0.1s, background 0.1s;
  box-shadow: 0 1px 3px rgba(0,0,0,0.25);
}
.vertex-midpoint:hover {
  background: #ef4444;
  transform: scale(1.4);
}
</style>

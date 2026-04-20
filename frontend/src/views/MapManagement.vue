<template>
  <div class="map-management-page">
    <!-- Page Header -->
    <div class="page-header animate-in">
      <h1 class="page-title">区域列表</h1>
      <button class="btn-primary" @click="openCreateAreaModal">
        <Plus :size="16" />
        创建区域
      </button>
    </div>

    <!-- Tree Table -->
    <div class="animate-in" style="animation-delay:0.08s">
      <div class="tree-header">
        <span>区域名称</span>
        <span>楼层名称</span>
        <span>位置坐标</span>
        <span style="text-align:right">操作</span>
      </div>
      <div ref="treeBodyRef">
        <template v-for="area in areas" :key="area.id">
          <!-- Area row -->
          <div class="tree-row area-row">
            <div class="tree-name" @click="toggleArea(area.id)">
              <template v-if="area.floors.length > 0">
                <ChevronDown :size="16" class="chevron" :class="{ collapsed: !area.expanded }" />
              </template>
              <span v-else style="width:16px"></span>
              <MapPin :size="18" class="area-icon" />
              <strong>{{ area.name }}</strong>
            </div>
            <div class="tree-floor-placeholder">/</div>
            <div class="tree-coords">{{ area.center ? `${area.center[0].toFixed(4)}, ${area.center[1].toFixed(4)}` : '—' }}</div>
            <div class="tree-actions">
              <button class="action-link" @click="openBoundaryEditor(area.id)">调整边界</button>
              <button class="action-link" @click="openCreateFloorModal(area.id)">添加楼层</button>
              <button class="action-link" @click="openEditAreaModal(area.id)">编辑</button>
              <button class="action-link danger" @click="confirmDeleteArea(area)">删除</button>
            </div>
          </div>
          <!-- Floor rows -->
          <div
            v-if="area.floors.length > 0"
            :ref="el => setFloorContainerRef(area.id, el)"
            class="floor-rows"
            :class="{ collapsed: !area.expanded }"
            :style="{ maxHeight: area.expanded ? (area.floors.length * 60 + 20) + 'px' : '0' }"
          >
            <div v-for="(floor, idx) in area.floors" :key="floor.id" class="tree-row floor-row">
              <div class="tree-name indent">
                <Layers :size="16" class="floor-icon" />
                {{ area.name }}
              </div>
              <div class="tree-floor-name">
                {{ floor.name }}
                <span v-if="floor.scale" class="scale-badge">1m={{ floor.scale.toFixed(0) }}px</span>
              </div>
              <div></div>
              <div class="tree-actions">
                <button class="action-link" :class="{ disabled: idx === 0 }" :disabled="idx === 0" @click="moveFloor(area.id, floor.id, -1)" title="上移">
                  <ChevronUp :size="14" />
                </button>
                <button class="action-link" :class="{ disabled: idx === area.floors.length - 1 }" :disabled="idx === area.floors.length - 1" @click="moveFloor(area.id, floor.id, 1)" title="下移">
                  <ChevronDown :size="14" />
                </button>
                <button class="action-link" @click="editFloorCalibration(area.id, floor.id)">编辑比例</button>
                <button class="action-link" @click="renameFloor(area.id, floor.id)">重命名</button>
                <button class="action-link danger" @click="confirmDeleteFloor(area, floor)">删除</button>
              </div>
            </div>
          </div>
        </template>
      </div>
    </div>

    <!-- Pagination -->
    <div class="pagination animate-in" style="animation-delay:0.15s">
      <span class="pagination-info">共计 <span class="num">{{ areas.length }}</span> 条</span>
      <div style="display:flex;align-items:center;">
        <div class="pagination-pages">
          <button class="page-btn"><ChevronLeft :size="16" /></button>
          <button class="page-btn active num">1</button>
          <button class="page-btn"><ChevronRight :size="16" /></button>
        </div>
        <div class="page-jump">
          跳至 <input type="text" value="1" class="num"> 页
        </div>
      </div>
    </div>

    <!-- ========== MODAL: 创建区域 ========== -->
    <div class="modal-overlay" :class="{ active: createAreaVisible }" @click.self="createAreaVisible = false">
      <div class="modal" style="width:620px">
        <div class="modal-header">
          <span class="modal-title">创建区域</span>
          <button class="modal-close" @click="createAreaVisible = false"><X :size="20" /></button>
        </div>
        <div class="modal-body">
          <div class="form-group">
            <label class="form-label">区域名称</label>
            <input class="form-input" type="text" placeholder="输入建筑/区域名称" v-model="areaNameInput">
          </div>
          <div class="form-group">
            <label class="form-label">搜索地点定位</label>
            <div style="position:relative;">
              <input class="form-input" type="text" placeholder="输入地址或建筑名称搜索" v-model="areaSearchInput" @input="onAreaSearch" style="padding-right:36px;">
              <Search :size="16" style="position:absolute;right:12px;top:50%;transform:translateY(-50%);color:var(--text-3);pointer-events:none;" />
            </div>
            <div class="poi-results" :class="{ open: poiResultsOpen }">
              <div v-if="poiList.length === 0 && poiResultsOpen" style="padding:12px 14px;color:var(--text-3);font-size:13px;">未找到结果</div>
              <div v-for="poi in poiList" :key="poi.id || poi.name" class="poi-item" @click="selectPOI(poi)">
                <div class="poi-icon"><MapPin :size="16" /></div>
                <div>
                  <div class="poi-name">{{ poi.name }}</div>
                  <div class="poi-addr">{{ poi.address }}</div>
                </div>
              </div>
            </div>
          </div>
          <div class="form-group">
            <label class="form-label">地图位置 <span style="font-weight:400;color:var(--text-3)">（点击地图或搜索定位）</span></label>
            <div class="modal-map-container" style="height:280px;">
              <div ref="areaMapRef" class="modal-map"></div>
            </div>
            <div style="margin-top:6px;font-size:12px;color:var(--text-3);font-family:var(--font-num);">{{ areaCoordDisplay }}</div>
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn-secondary" @click="createAreaVisible = false">取消</button>
          <button class="btn-primary" @click="submitCreateArea">提交</button>
        </div>
      </div>
    </div>

    <!-- ========== MODAL: 创建楼层 ========== -->
    <div class="modal-overlay" :class="{ active: createFloorVisible }" @click.self="createFloorVisible = false">
      <div class="modal" style="width:540px">
        <div class="modal-header">
          <span class="modal-title">创建楼层</span>
          <button class="modal-close" @click="createFloorVisible = false"><X :size="20" /></button>
        </div>
        <div class="modal-body">
          <div class="form-group">
            <label class="form-label">楼层</label>
            <input class="form-input" type="text" placeholder="如 1层、B1" v-model="floorNameInput">
          </div>
          <div class="form-group">
            <label class="form-label">地图文件</label>
            <div class="upload-area" :class="{ 'has-file': !!pendingFloorFile }" @click="triggerFileUpload">
              <template v-if="pendingFloorFile">
                <CheckCircle :size="40" />
                <span>{{ pendingFloorFile.name }}</span>
              </template>
              <template v-else>
                <ImagePlus :size="40" />
                <span>点击上传 PNG 或 PDF 文件</span>
              </template>
            </div>
            <input type="file" ref="floorFileInputRef" accept="image/png,image/jpeg,application/pdf" style="display:none" @change="handleFloorFileUpload">
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn-secondary" @click="createFloorVisible = false">取消</button>
          <button class="btn-primary" @click="submitCreateFloor">提交</button>
        </div>
      </div>
    </div>

    <!-- ========== MODAL: 编辑区域 ========== -->
    <div class="modal-overlay" :class="{ active: editAreaVisible }" @click.self="editAreaVisible = false">
      <div class="modal" style="width:540px">
        <div class="modal-header">
          <span class="modal-title">编辑区域</span>
          <button class="modal-close" @click="editAreaVisible = false"><X :size="20" /></button>
        </div>
        <div class="modal-body">
          <div class="form-group">
            <label class="form-label">区域名称</label>
            <input class="form-input" type="text" v-model="editAreaNameInput">
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn-secondary" @click="editAreaVisible = false">取消</button>
          <button class="btn-primary" @click="submitEditArea">保存</button>
        </div>
      </div>
    </div>

    <!-- ========== MODAL: 重命名楼层 ========== -->
    <div class="modal-overlay" :class="{ active: renameFloorVisible }" @click.self="renameFloorVisible = false">
      <div class="modal" style="width:540px">
        <div class="modal-header">
          <span class="modal-title">重命名楼层</span>
          <button class="modal-close" @click="renameFloorVisible = false"><X :size="20" /></button>
        </div>
        <div class="modal-body">
          <div class="form-group">
            <label class="form-label">楼层名称</label>
            <input class="form-input" type="text" v-model="renameFloorInput">
          </div>
        </div>
        <div class="modal-footer">
          <button class="btn-secondary" @click="renameFloorVisible = false">取消</button>
          <button class="btn-primary" @click="submitRenameFloor">保存</button>
        </div>
      </div>
    </div>

    <!-- ========== FULLSCREEN: 编辑图层 ========== -->
    <div class="layer-editor" :class="{ active: layerEditorVisible }">
      <div class="layer-editor-header">
        <span class="layer-editor-title">编辑图层</span>
        <button class="layer-editor-close" @click="closeLayerEditor"><X :size="20" /></button>
      </div>
      <div class="layer-map-container">
        <div ref="layerMapRef"></div>
        <div ref="layerBoundaryRef" id="layerBoundary"></div>
        <div ref="layerFloorPlanRef" id="layerFloorPlan" @mousedown="onFloorPlanMouseDown"></div>
        <!-- Control panel -->
        <div class="layer-controls">
          <div class="control-group">
            <div class="control-label">透明度 <span class="control-hint">（仅用于调整边界不保存数据）</span></div>
            <div class="slider-row">
              <input type="range" min="0" max="100" v-model.number="layerCtrl.opacity" @input="updateLayerTransform">
            </div>
          </div>
          <div class="control-group">
            <div class="control-label">缩放</div>
            <div class="slider-row">
              <input type="range" min="10" max="300" v-model.number="layerCtrl.scale" @input="updateLayerTransform">
              <div class="num-control">
                <button class="num-btn" @click="adjustCtrl('scale', -5)">−</button>
                <input type="text" class="num-value" :value="layerCtrl.scale" @change="syncCtrl('scale', $event.target.value)">
                <button class="num-btn" @click="adjustCtrl('scale', 5)">+</button>
              </div>
            </div>
          </div>
          <div class="control-group">
            <div class="control-label">X轴偏移</div>
            <div class="slider-row">
              <input type="range" min="-800" max="800" v-model.number="layerCtrl.x" @input="updateLayerTransform">
              <div class="num-control">
                <button class="num-btn" @click="adjustCtrl('x', -5)">−</button>
                <input type="text" class="num-value" :value="layerCtrl.x" @change="syncCtrl('x', $event.target.value)">
                <button class="num-btn" @click="adjustCtrl('x', 5)">+</button>
              </div>
            </div>
          </div>
          <div class="control-group">
            <div class="control-label">Y轴偏移</div>
            <div class="slider-row">
              <input type="range" min="-800" max="800" v-model.number="layerCtrl.y" @input="updateLayerTransform">
              <div class="num-control">
                <button class="num-btn" @click="adjustCtrl('y', -5)">−</button>
                <input type="text" class="num-value" :value="layerCtrl.y" @change="syncCtrl('y', $event.target.value)">
                <button class="num-btn" @click="adjustCtrl('y', 5)">+</button>
              </div>
            </div>
          </div>
          <div class="control-group">
            <div class="control-label">旋转</div>
            <div class="slider-row">
              <input type="range" min="-180" max="180" v-model.number="layerCtrl.rotate" @input="updateLayerTransform">
              <div class="num-control">
                <button class="num-btn" @click="adjustCtrl('rotate', -1)">−</button>
                <input type="text" class="num-value" :value="layerCtrl.rotate" @change="syncCtrl('rotate', $event.target.value)">
                <button class="num-btn" @click="adjustCtrl('rotate', 1)">+</button>
              </div>
            </div>
          </div>
          <div class="layer-control-actions">
            <button class="btn-primary" @click="saveLayerBounds">保存边界</button>
            <button class="btn-secondary" @click="closeLayerEditor">取消</button>
          </div>
        </div>
      </div>
    </div>

    <!-- ========== FULLSCREEN: 绘制边界 ========== -->
    <div class="layer-editor" :class="{ active: polygonEditorVisible }">
      <div class="layer-editor-header">
        <span class="layer-editor-title">绘制边界 — <span>{{ polyEditorAreaName }}</span></span>
        <button class="layer-editor-close" @click="closePolygonEditor"><X :size="20" /></button>
      </div>
      <div class="layer-map-container">
        <div ref="polyEditorMapRef"></div>
        <div class="layer-controls">
          <div class="control-group">
            <div class="control-label">操作说明</div>
            <div style="font-size:13px;color:var(--text-2);line-height:1.8;">
              <div>&#8226; 点击地图添加顶点</div>
              <div>&#8226; 点击起点或双击闭合</div>
              <div>&#8226; 闭合后可拖拽顶点调整</div>
            </div>
          </div>
          <div :style="{ fontSize: '13px', color: polyClosed ? 'var(--accent)' : 'var(--text-3)' }">
            {{ polyClosed ? `已闭合，${polyPoints.length} 个顶点（可拖拽调整）` : `已添加 ${polyPoints.length} 个顶点` }}
          </div>
          <div class="layer-control-actions">
            <button class="btn-secondary" @click="resetPolygonDraw">重新绘制</button>
            <button class="btn-primary" :disabled="!polyClosed || polyPoints.length < 3" @click="savePolygonBoundary">保存边界</button>
            <button class="btn-secondary" @click="closePolygonEditor">取消</button>
          </div>
        </div>
      </div>
    </div>

    <!-- ========== FULLSCREEN: 标尺校准 ========== -->
    <div class="calibration-view" :class="{ active: calibrationVisible }">
      <div class="calibration-header">
        <span class="calibration-title">标尺校准 — <span>{{ calFloorLabel }}</span></span>
        <div class="calibration-hint">
          <Info :size="14" />
          <span>{{ calHint }}</span>
        </div>
        <div class="calibration-toolbar">
          <button class="cal-btn" @click="calZoom(-0.15)" title="缩小"><ZoomOut :size="16" /></button>
          <span class="calibration-zoom-label">{{ calZoomLabel }}</span>
          <button class="cal-btn" @click="calZoom(0.15)" title="放大"><ZoomIn :size="16" /></button>
          <button class="cal-btn" @click="calFitView" title="适应窗口"><Maximize2 :size="16" /></button>
          <div class="cal-divider"></div>
          <button class="cal-btn" :class="{ active: calMode === 'ruler' }" @click="toggleRulerMode" title="标尺工具"><Ruler :size="16" /></button>
          <button class="cal-btn" :class="{ active: calMode === 'crop' }" @click="toggleCropMode" title="框选区域" :disabled="!calState.pxPerMeter"><Scan :size="16" /></button>
          <div class="cal-divider"></div>
          <button class="cal-btn" @click="closeCalibration" title="关闭"><X :size="16" /></button>
        </div>
      </div>
      <div
        ref="calWrapRef"
        class="calibration-canvas-wrap"
        :class="{ 'mode-ruler': calMode === 'ruler', 'mode-crop': calMode === 'crop' }"
        @wheel.prevent="onCalWheel"
        @mousedown="onCalMouseDown"
        @contextmenu.prevent
        @dblclick="onCalDblClick"
      >
        <canvas ref="calCanvasRef"></canvas>
        <svg ref="calSvgRef" v-html="calOverlayHtml"></svg>
        <!-- Loading -->
        <div class="cal-loading" :class="{ visible: calLoading }">
          <div class="cal-loading-spinner"></div>
          <div class="cal-loading-text">正在加载图纸...</div>
        </div>
        <!-- Scale bar -->
        <div class="cal-scale-bar" :class="{ visible: calScaleBarVisible }">
          <div class="cal-scale-bar-line" :style="{ width: calScaleBarWidth + 'px' }"></div>
          <span>{{ calScaleBarText }}</span>
        </div>
      </div>
      <!-- Ruler panel -->
      <div class="cal-bottom-panel" :class="{ visible: calRulerPanelVisible }">
        <div>
          <div class="cal-panel-label">像素距离</div>
          <div style="font-size:18px;font-weight:700;font-family:var(--font-num);margin-top:2px;">{{ calPixelDist }}</div>
        </div>
        <div class="cal-divider-v"></div>
        <div style="display:flex;align-items:center;gap:6px;">
          <div class="cal-panel-label">实际距离</div>
          <input class="cal-panel-input" type="number" step="0.1" min="0.1" v-model.number="calRealDist" @input="updateCalResult" placeholder="0">
          <span class="cal-panel-unit">米</span>
        </div>
        <div class="cal-divider-v"></div>
        <div>
          <div class="cal-panel-label">比例</div>
          <div class="cal-panel-result">{{ calResultRatio }}</div>
        </div>
        <button class="btn-primary" :disabled="!calConfirmScaleEnabled" @click="confirmScale" style="margin-left:auto;">确认比例</button>
      </div>
      <!-- Crop panel -->
      <div class="cal-bottom-panel" :class="{ visible: calCropPanelVisible }">
        <div class="cal-panel-label">在图纸上拖拽框选需要保留的区域</div>
        <button class="btn-secondary" @click="resetCrop" style="margin-left:auto;">重新框选</button>
        <button class="btn-primary" :disabled="calFinishDisabled" @click="finishCalibration">完成</button>
      </div>
    </div>

    <!-- Delete Confirm: Area -->
    <NfConfirm
      v-model:visible="deleteAreaConfirmVisible"
      title="确认删除"
      :message="`确认删除区域「${deletingArea?.name}」？此操作不可恢复。`"
      confirm-text="删除"
      @confirm="doDeleteArea"
    />

    <!-- Delete Confirm: Floor -->
    <NfConfirm
      v-model:visible="deleteFloorConfirmVisible"
      title="确认删除"
      :message="`确认删除楼层「${deletingFloor?.name}」？`"
      confirm-text="删除"
      @confirm="doDeleteFloor"
    />

    <!-- Inherited Scale Confirm -->
    <NfConfirm
      v-model:visible="inheritScaleConfirmVisible"
      title="继承比例"
      :message="inheritScaleMsg"
      confirm-text="应用"
      @confirm="applyInheritedScale"
    />

    <!-- Toast -->
    <NfToast v-model:visible="toastVisible" :message="toastMsg" :type="toastType" />
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onBeforeUnmount, nextTick, watch } from 'vue'
import { api } from '../api'
import { useProjectStore } from '../stores/project'
import {
  Plus, X, MapPin, ChevronDown, ChevronUp, ChevronLeft, ChevronRight,
  Layers, Search, ImagePlus, CheckCircle, Info, ZoomIn, ZoomOut,
  Maximize2, Ruler, Scan
} from 'lucide-vue-next'
import NfConfirm from '../components/NfConfirm.vue'
import NfToast from '../components/NfToast.vue'

// ===== Toast =====
const toastVisible = ref(false)
const toastMsg = ref('')
const toastType = ref('error')
function showToast(msg, type = 'error') { toastMsg.value = msg; toastType.value = type; toastVisible.value = true }

// ===== Inherited scale confirm =====
const inheritScaleConfirmVisible = ref(false)
const inheritScaleMsg = ref('')
function applyInheritedScale() {
  calState.pxPerMeter = calState.inheritedScale
  onScaleConfirmed()
}

// ===== Project context =====
const projectStore = useProjectStore()

// ===== REACTIVE STATE =====
const areas = ref([])

// Template refs
const treeBodyRef = ref(null)
const areaMapRef = ref(null)
const layerMapRef = ref(null)
const layerBoundaryRef = ref(null)
const layerFloorPlanRef = ref(null)
const polyEditorMapRef = ref(null)
const floorFileInputRef = ref(null)
const calWrapRef = ref(null)
const calCanvasRef = ref(null)
const calSvgRef = ref(null)

// Floor container refs
const floorContainerRefs = {}
function setFloorContainerRef(areaId, el) {
  if (el) floorContainerRefs[areaId] = el
}

// Modal visibility
const createAreaVisible = ref(false)
const createFloorVisible = ref(false)
const editAreaVisible = ref(false)
const renameFloorVisible = ref(false)
const layerEditorVisible = ref(false)
const polygonEditorVisible = ref(false)
const calibrationVisible = ref(false)

// Create Area form
const areaNameInput = ref('')
const areaSearchInput = ref('')
const areaCoordDisplay = ref('未选择位置')
const poiResultsOpen = ref(false)
const poiList = ref([])
let selectedLngLat = null
let areaMap = null
let areaMarker = null
let areaPlaceSearch = null
let searchTimer = null

// Create Floor form
const floorNameInput = ref('')
const pendingFloorFile = ref(null)
let addingFloorToAreaId = null

// Edit Area form
const editAreaNameInput = ref('')
let editingAreaId = null

// Rename Floor
const renameFloorVisible2 = ref(false)
const renameFloorInput = ref('')
let renamingFloorAreaId = null
let renamingFloorId = null

// Delete confirm
const deleteAreaConfirmVisible = ref(false)
const deletingArea = ref(null)
const deleteFloorConfirmVisible = ref(false)
const deletingFloor = ref(null)
let deletingFloorAreaId = null

// Layer Editor
const layerCtrl = reactive({ opacity: 100, scale: 100, x: 0, y: 0, rotate: 0 })
let layerMap = null
let layerEditorAreaId = null

// Polygon Editor
const polyEditorAreaName = ref('')
const polyClosed = ref(false)
const polyPoints = ref([])
let polyMap = null
let polyAreaId = null
let polyAMapPoly = null
let polyMarkers = []
let polyEditor = null
let polyTempLine = null

// Calibration
const calFloorLabel = ref('')
const calHint = ref('点击标尺工具，在图纸上标定比例')
const calMode = ref('view')
const calLoading = ref(false)
const calZoomLabel = ref('100%')
const calScaleBarVisible = ref(false)
const calScaleBarWidth = ref(50)
const calScaleBarText = ref('1m')
const calRulerPanelVisible = ref(false)
const calCropPanelVisible = ref(false)
const calPixelDist = ref('0 px')
const calRealDist = ref(null)
const calResultRatio = ref('—')
const calConfirmScaleEnabled = ref(false)
const calFinishDisabled = ref(true)
const calOverlayHtml = ref('')

const calState = reactive({
  scale: 1, viewX: 0, viewY: 0, imgW: 0, imgH: 0, image: null,
  rulerPoints: [], pxPerMeter: null,
  cropPolygon: [], cropClosed: false,
  floorName: '', inheritedScale: null, mouseImg: null
})

let calPan = null
let calPanMoved = false
let editingFloorAreaId = null
let editingFloorId = null

// Floor plan drag state
let fpDragging = false
let fpDragStartX = 0
let fpDragStartY = 0
let fpStartOffsetX = 0
let fpStartOffsetY = 0

// ===== API HELPERS =====
function floorImageUrl(floorId) { return `/api/floors/${floorId}/image` }

async function apiUpload(path, formData, method = 'POST') {
  const token = localStorage.getItem('netflex_token')
  const headers = {}
  if (token) headers['Authorization'] = `Bearer ${token}`
  const r = await fetch(path, { method, body: formData, headers })
  if (r.status === 401) {
    localStorage.removeItem('netflex_token')
    localStorage.removeItem('netflex_user')
    window.location.href = '/login'
    throw new Error('未授权')
  }
  const data = await r.json()
  if (!r.ok) throw new Error(data.error || '请求失败')
  return data
}

async function loadFloorImageAsDataUrl(floorId) {
  try {
    const token = localStorage.getItem('netflex_token')
    const headers = {}
    if (token) headers['Authorization'] = `Bearer ${token}`
    const r = await fetch(`/api/floors/${floorId}/image`, { headers })
    if (!r.ok) return null
    const blob = await r.blob()
    return new Promise(resolve => {
      const reader = new FileReader()
      reader.onloadend = () => resolve(reader.result)
      reader.readAsDataURL(blob)
    })
  } catch (e) { return null }
}

async function uploadFloorImageFromDataUrl(floorId, dataUrl) {
  const blob = await (await fetch(dataUrl)).blob()
  const fd = new FormData()
  fd.append('image', blob, `floor_${floorId}.jpg`)
  return apiUpload(`/api/floors/${floorId}/image`, fd, 'PUT')
}

// ===== LOAD AREAS =====
async function loadAreasFromAPI() {
  try {
    const qs = projectStore.currentProjectId ? '?project_id=' + projectStore.currentProjectId : ''
    const data = await api.get('/api/areas' + qs)
    const list = Array.isArray(data) ? data : []
    list.forEach((a, i) => { if (a.expanded === undefined) a.expanded = i === 0 })
    areas.value = list
  } catch (e) {
    console.error('Failed to load areas from API', e)
    areas.value = []
  }
}

watch(() => projectStore.currentProjectId, () => { loadAreasFromAPI() })

// ===== TREE INTERACTION =====
function toggleArea(id) {
  const area = areas.value.find(a => a.id === id)
  if (!area || area.floors.length === 0) return
  area.expanded = !area.expanded
}

// ===== CREATE AREA =====
function openCreateAreaModal() {
  areaNameInput.value = ''
  areaSearchInput.value = ''
  poiResultsOpen.value = false
  poiList.value = []
  areaCoordDisplay.value = '未选择位置'
  selectedLngLat = null
  createAreaVisible.value = true

  nextTick(() => {
    setTimeout(() => {
      if (!areaMap) {
        areaMap = new AMap.Map(areaMapRef.value, {
          center: [121.3780, 31.2785],
          zoom: 15,
          zooms: [3, 20],
          viewMode: '2D',
          resizeEnable: true
        })
        areaMap.on('click', (e) => placeAreaPin(e.lnglat.getLng(), e.lnglat.getLat()))
      } else {
        areaMap.setCenter([121.3780, 31.2785])
        areaMap.setZoom(15)
      }
      if (areaMarker) { areaMarker.setMap(null); areaMarker = null }
    }, 100)
  })
}

function placeAreaPin(lng, lat) {
  selectedLngLat = [lng, lat]
  if (areaMarker) areaMarker.setMap(null)
  areaMarker = new AMap.Marker({
    position: new AMap.LngLat(lng, lat),
    map: areaMap,
    anchor: 'bottom-center',
    content: `<div style="display:flex;flex-direction:column;align-items:center;">
      <div style="width:32px;height:32px;border-radius:50%;background:#d97757;display:flex;align-items:center;justify-content:center;box-shadow:0 2px 8px rgba(217,119,87,0.4);">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/></svg>
      </div>
      <div style="width:2px;height:8px;background:#d97757;border-radius:1px;"></div>
    </div>`
  })
  areaCoordDisplay.value = `${lng.toFixed(6)}, ${lat.toFixed(6)}`
  areaMap.setCenter([lng, lat])
}

function onAreaSearch() {
  clearTimeout(searchTimer)
  const query = areaSearchInput.value
  if (!query.trim()) { poiResultsOpen.value = false; poiList.value = []; return }

  searchTimer = setTimeout(() => {
    if (!areaPlaceSearch) return
    areaPlaceSearch.search(query, (status, result) => {
      if (status !== 'complete' || !result.poiList || result.poiList.pois.length === 0) {
        poiList.value = []
        poiResultsOpen.value = true
        return
      }
      poiList.value = result.poiList.pois.map(poi => ({
        name: poi.name,
        address: poi.address || poi.cityname + poi.adname,
        lng: poi.location.getLng(),
        lat: poi.location.getLat()
      }))
      poiResultsOpen.value = true
    })
  }, 300)
}

function selectPOI(poi) {
  poiResultsOpen.value = false
  areaSearchInput.value = poi.name
  if (!areaNameInput.value.trim()) {
    areaNameInput.value = poi.name
  }
  placeAreaPin(poi.lng, poi.lat)
  areaMap.setZoomAndCenter(17, [poi.lng, poi.lat], true, 400)
}

async function submitCreateArea() {
  const name = areaNameInput.value.trim()
  if (!name) { showToast('请输入区域名称'); return }
  if (!selectedLngLat) { showToast('请在地图上选择位置'); return }

  const lng = selectedLngLat[0], lat = selectedLngLat[1]
  const spread = 0.0005
  const payload = {
    name,
    center: [lng, lat],
    bounds: { ne: [lng + spread, lat + spread], sw: [lng - spread, lat - spread] },
  }
  if (projectStore.currentProjectId) payload.project_id = projectStore.currentProjectId
  const newArea = await api.post('/api/areas', payload)
  newArea.expanded = false
  areas.value.push(newArea)
  createAreaVisible.value = false
}

// ===== EDIT AREA =====
function openEditAreaModal(id) {
  const area = areas.value.find(a => a.id === id)
  if (!area) return
  editingAreaId = id
  editAreaNameInput.value = area.name
  editAreaVisible.value = true
}

async function submitEditArea() {
  const area = areas.value.find(a => a.id === editingAreaId)
  if (!area) return
  const newName = editAreaNameInput.value.trim() || area.name
  await api.put(`/api/areas/${area.id}`, { name: newName })
  area.name = newName
  editAreaVisible.value = false
}

// ===== DELETE AREA =====
function confirmDeleteArea(area) {
  deletingArea.value = area
  deleteAreaConfirmVisible.value = true
}

async function doDeleteArea() {
  if (!deletingArea.value) return
  try {
    await api.delete(`/api/areas/${deletingArea.value.id}`)
    areas.value = areas.value.filter(a => a.id !== deletingArea.value.id)
  } catch (e) {
    showToast(e.message)
  }
  deletingArea.value = null
}

// ===== CREATE FLOOR =====
function openCreateFloorModal(areaId) {
  addingFloorToAreaId = areaId
  floorNameInput.value = ''
  pendingFloorFile.value = null
  if (floorFileInputRef.value) floorFileInputRef.value.value = ''
  createFloorVisible.value = true
}

function triggerFileUpload() {
  floorFileInputRef.value?.click()
}

function handleFloorFileUpload(e) {
  const file = e.target.files[0]
  if (file) {
    pendingFloorFile.value = file
  }
}

function submitCreateFloor() {
  const name = floorNameInput.value.trim()
  if (!name) { showToast('请输入楼层名称'); return }
  if (!pendingFloorFile.value) { showToast('请上传楼层图纸'); return }
  createFloorVisible.value = false
  openCalibration(pendingFloorFile.value, name)
}

async function finalizeFloorCreation(floorName, scale, rulerData) {
  const area = areas.value.find(a => a.id === addingFloorToAreaId)
  if (!area) return

  const canvas = calCanvasRef.value
  const imageDataUrl = canvas.toDataURL('image/jpeg', 0.85)
  const blob = await (await fetch(imageDataUrl)).blob()
  const fd = new FormData()
  fd.append('name', floorName)
  fd.append('scale', scale)
  fd.append('ruler_data', JSON.stringify(rulerData))
  fd.append('sort_order', area.floors.length)
  fd.append('image', blob, 'floor.jpg')

  const newFloor = await apiUpload(`/api/areas/${area.id}/floors`, fd)
  area.floors.push(newFloor)

  // Adjust area bounds aspect ratio to match image
  if (area.floors.length === 1 && rulerData?._imgW && rulerData?._imgH) {
    const imgRatio = rulerData._imgW / rulerData._imgH
    const cLng = (area.bounds.ne[0] + area.bounds.sw[0]) / 2
    const cLat = (area.bounds.ne[1] + area.bounds.sw[1]) / 2
    const cosLat = Math.cos(cLat * Math.PI / 180)
    const dLng = area.bounds.ne[0] - area.bounds.sw[0]
    const dLat = area.bounds.ne[1] - area.bounds.sw[1]
    const boundsRatio = (dLng * cosLat) / dLat
    if (Math.abs(imgRatio - boundsRatio) > 0.05) {
      if (imgRatio > boundsRatio) {
        const newDLng = (dLat * imgRatio) / cosLat
        area.bounds.sw[0] = cLng - newDLng / 2
        area.bounds.ne[0] = cLng + newDLng / 2
      } else {
        const newDLat = (dLng * cosLat) / imgRatio
        area.bounds.sw[1] = cLat - newDLat / 2
        area.bounds.ne[1] = cLat + newDLat / 2
      }
      await api.put(`/api/areas/${area.id}`, { bounds: area.bounds })
    }
  }

  area.expanded = true
}

// ===== RENAME FLOOR =====
function renameFloor(areaId, floorId) {
  const area = areas.value.find(a => a.id === areaId)
  if (!area) return
  const floor = area.floors.find(f => f.id === floorId)
  if (!floor) return
  renamingFloorAreaId = areaId
  renamingFloorId = floorId
  renameFloorInput.value = floor.name
  renameFloorVisible.value = true
}

async function submitRenameFloor() {
  const newName = renameFloorInput.value.trim()
  if (!newName) return
  const area = areas.value.find(a => a.id === renamingFloorAreaId)
  if (!area) return
  const floor = area.floors.find(f => f.id === renamingFloorId)
  if (!floor) return
  await api.put(`/api/floors/${renamingFloorId}`, { name: newName })
  floor.name = newName
  renameFloorVisible.value = false
}

// ===== DELETE FLOOR =====
function confirmDeleteFloor(area, floor) {
  deletingFloor.value = floor
  deletingFloorAreaId = area.id
  deleteFloorConfirmVisible.value = true
}

async function doDeleteFloor() {
  if (!deletingFloor.value) return
  try {
    await api.delete(`/api/floors/${deletingFloor.value.id}`)
    const area = areas.value.find(a => a.id === deletingFloorAreaId)
    if (area) {
      area.floors = area.floors.filter(f => f.id !== deletingFloor.value.id)
    }
  } catch (e) {
    showToast(e.message)
  }
  deletingFloor.value = null
}

// ===== MOVE FLOOR =====
async function moveFloor(areaId, floorId, direction) {
  const area = areas.value.find(a => a.id === areaId)
  if (!area) return
  const idx = area.floors.findIndex(f => f.id === floorId)
  if (idx < 0) return
  const newIdx = idx + direction
  if (newIdx < 0 || newIdx >= area.floors.length) return
  ;[area.floors[idx], area.floors[newIdx]] = [area.floors[newIdx], area.floors[idx]]
  const orders = area.floors.map((f, i) => ({ id: f.id, sort_order: i }))
  await api.put('/api/floors/reorder', { orders })
}

// ===== EDIT FLOOR CALIBRATION =====
async function editFloorCalibration(areaId, floorId) {
  const area = areas.value.find(a => a.id === areaId)
  const floor = area?.floors.find(f => f.id === floorId)
  if (!area || !floor) return

  editingFloorAreaId = areaId
  editingFloorId = floorId
  addingFloorToAreaId = areaId

  if (!floor.hasFloorPlan) {
    showToast('该楼层没有存储图纸数据，请重新上传。')
    return
  }

  const savedPoly = floor.rulerData?.cropPolygon || []
  Object.assign(calState, {
    scale: 1, viewX: 0, viewY: 0,
    rulerPoints: [], pxPerMeter: floor.scale || null,
    cropPolygon: savedPoly, cropClosed: savedPoly.length >= 3,
    floorName: floor.name, inheritedScale: null, mouseImg: null
  })
  calMode.value = 'view'
  calFloorLabel.value = floor.name
  calRulerPanelVisible.value = false
  calCropPanelVisible.value = false
  calScaleBarVisible.value = false
  calFinishDisabled.value = !floor.scale
  calLoading.value = true
  calibrationVisible.value = true

  const imageDataUrl = await loadFloorImageAsDataUrl(floorId)
  if (!imageDataUrl) {
    showToast('无法加载图纸数据。')
    calLoading.value = false
    return
  }

  const img = new Image()
  img.onload = () => {
    calState.image = img
    calState.imgW = img.width
    calState.imgH = img.height
    const canvas = calCanvasRef.value
    canvas.width = img.width
    canvas.height = img.height
    canvas.getContext('2d').drawImage(img, 0, 0)
    calLoading.value = false
    calFitView()
    if (calState.pxPerMeter) {
      calScaleBarVisible.value = true
      calCropPanelVisible.value = true
      calFinishDisabled.value = false
      updateScaleBar()
      if (calState.cropClosed && calState.cropPolygon.length >= 3) {
        calMode.value = 'crop'
        calHint.value = `当前比例: 1m = ${calState.pxPerMeter.toFixed(1)} px — 已有边界，可重新框选或直接完成`
      } else {
        calHint.value = `当前比例: 1m = ${calState.pxPerMeter.toFixed(1)} px — 可重新标尺或框选`
      }
      drawOverlay()
    } else {
      calHint.value = '点击标尺工具标定比例'
    }
  }
  img.src = imageDataUrl
}

// ===== BOUNDARY EDITOR ROUTING =====
function openBoundaryEditor(areaId) {
  const area = areas.value.find(a => a.id === areaId)
  if (!area) return
  const hasFloorPlanImages = area.floors.some(f => f.hasFloorPlan)
  if (hasFloorPlanImages) {
    openLayerEditor(areaId)
  } else {
    openPolygonEditor(areaId)
  }
}

// ===== LAYER EDITOR =====
function createFloorPlanSVG(areaName, floorName) {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 500 380">
    <defs><style>
      .room { fill: #f5f3ea; stroke: #d5d3ca; stroke-width: 1.5; }
      .label { font-family: sans-serif; font-size: 12px; fill: #9c9a93; text-anchor: middle; }
      .title { font-family: sans-serif; font-size: 14px; fill: #5f5e5a; text-anchor: middle; font-weight: 600; }
      .corridor { fill: #eae7de; }
    </style></defs>
    <rect width="500" height="360" rx="8" fill="#ffffff" stroke="#c8c6be" stroke-width="2.5"/>
    <rect class="room" x="15" y="15" width="155" height="130" rx="3"/>
    <text class="label" x="92" y="85">会议室 A</text>
    <rect class="room" x="180" y="15" width="145" height="130" rx="3"/>
    <text class="label" x="252" y="85">开放办公区</text>
    <rect class="room" x="335" y="15" width="150" height="130" rx="3"/>
    <text class="label" x="410" y="85">总经理办公室</text>
    <rect class="room" x="15" y="195" width="120" height="150" rx="3"/>
    <text class="label" x="75" y="278">休息室</text>
    <rect class="room" x="145" y="195" width="130" height="150" rx="3"/>
    <text class="label" x="210" y="278">设备间</text>
    <rect class="room" x="285" y="195" width="100" height="150" rx="3"/>
    <text class="label" x="335" y="278">卫生间</text>
    <rect class="room" x="395" y="195" width="90" height="150" rx="3"/>
    <text class="label" x="440" y="278">电梯厅</text>
    <rect class="corridor" x="15" y="150" width="470" height="40" rx="2"/>
    <text class="label" x="250" y="175">走廊</text>
    <text class="title" x="250" y="376">${areaName} · ${floorName}</text>
  </svg>`
  return 'data:image/svg+xml;base64,' + btoa(unescape(encodeURIComponent(svg)))
}

function openLayerEditor(areaId) {
  layerEditorAreaId = areaId
  const area = areas.value.find(a => a.id === areaId)
  if (!area) return
  const floorLabel = area.floors.length > 0 ? area.floors[0].name : '1层'
  layerEditorVisible.value = true

  const t = area.layerTransform || { opacity: 100, scale: 100, x: 0, y: 0, rotate: 0 }
  Object.assign(layerCtrl, t)

  const fpEl = layerFloorPlanRef.value
  const bdEl = layerBoundaryRef.value
  const firstFloor = area.floors[0]
  if (firstFloor?.hasFloorPlan) {
    fpEl.style.backgroundImage = `url("/api/floors/${firstFloor.id}/image")`
    const poly = firstFloor.rulerData?.cropPolygon
    const iw = firstFloor.rulerData?._imgW
    const ih = firstFloor.rulerData?._imgH
    if (poly && poly.length >= 3 && iw && ih) {
      const clipPts = poly.map(p => `${(p.x / iw * 100).toFixed(2)}% ${(p.y / ih * 100).toFixed(2)}%`).join(', ')
      fpEl.style.clipPath = `polygon(${clipPts})`
      fpEl.classList.add('has-polygon')
      bdEl.classList.add('has-polygon')
      const pts = poly.map(p => `${p.x},${p.y}`).join(' ')
      bdEl.innerHTML = `<svg viewBox="0 0 ${iw} ${ih}" preserveAspectRatio="none"><polygon points="${pts}" fill="none" stroke="rgba(80,140,255,0.6)" stroke-width="${Math.max(iw, ih) * 0.006}" stroke-linejoin="round"/></svg>`
    } else {
      fpEl.style.clipPath = ''
      fpEl.classList.remove('has-polygon')
      bdEl.classList.remove('has-polygon')
      bdEl.innerHTML = ''
    }
  } else {
    fpEl.style.backgroundImage = 'url("' + createFloorPlanSVG(area.name, floorLabel) + '")'
    bdEl.classList.remove('has-polygon')
    bdEl.innerHTML = ''
  }

  nextTick(() => {
    setTimeout(() => {
      const center = [
        (area.bounds.ne[0] + area.bounds.sw[0]) / 2,
        (area.bounds.ne[1] + area.bounds.sw[1]) / 2
      ]

      function fitToBounds() {
        const firstFloor = area.floors[0]
        const imgW = firstFloor?.rulerData?._imgW
        const imgH = firstFloor?.rulerData?._imgH
        if (imgW && imgH) {
          const imgRatio = imgW / imgH
          const cLng = (area.bounds.ne[0] + area.bounds.sw[0]) / 2
          const cLat = (area.bounds.ne[1] + area.bounds.sw[1]) / 2
          const cosLat = Math.cos(cLat * Math.PI / 180)
          const dLng = area.bounds.ne[0] - area.bounds.sw[0]
          const dLat = area.bounds.ne[1] - area.bounds.sw[1]
          const boundsRatio = (dLng * cosLat) / dLat
          if (Math.abs(imgRatio - boundsRatio) > 0.05) {
            if (imgRatio > boundsRatio) {
              const newDLng = (dLat * imgRatio) / cosLat
              area.bounds.sw[0] = cLng - newDLng / 2
              area.bounds.ne[0] = cLng + newDLng / 2
            } else {
              const newDLat = (dLng * cosLat) / imgRatio
              area.bounds.sw[1] = cLat - newDLat / 2
              area.bounds.ne[1] = cLat + newDLat / 2
            }
          }
        }
        const sw = new AMap.LngLat(area.bounds.sw[0], area.bounds.sw[1])
        const ne = new AMap.LngLat(area.bounds.ne[0], area.bounds.ne[1])
        const bounds = new AMap.Bounds(sw, ne)
        layerMap.setBounds(bounds, false, [60, 320, 60, 60])
        setTimeout(() => {
          positionLayerFloorPlan()
          updateLayerTransform()
        }, 300)
      }

      if (!layerMap) {
        layerMap = new AMap.Map(layerMapRef.value, {
          center, zoom: 19, zooms: [3, 30], viewMode: '2D', resizeEnable: true
        })
        layerMap.on('mapmove', positionLayerFloorPlan)
        layerMap.on('zoomchange', positionLayerFloorPlan)
        layerMap.on('zoomend', positionLayerFloorPlan)
        layerMap.on('moveend', positionLayerFloorPlan)
        layerMap.on('complete', fitToBounds)
      } else {
        fitToBounds()
      }
    }, 100)
  })
}

function positionLayerFloorPlan() {
  if (!layerMap || layerEditorAreaId === null) return
  const area = areas.value.find(a => a.id === layerEditorAreaId)
  if (!area) return

  const fpEl = layerFloorPlanRef.value
  const bdEl = layerBoundaryRef.value
  const { x: xPx, y: yPx, scale, rotate, opacity } = layerCtrl

  const swPx = layerMap.lngLatToContainer(new AMap.LngLat(area.bounds.sw[0], area.bounds.sw[1]))
  const nePx = layerMap.lngLatToContainer(new AMap.LngLat(area.bounds.ne[0], area.bounds.ne[1]))

  const left = Math.min(swPx.x, nePx.x)
  const top = Math.min(swPx.y, nePx.y)
  const w = Math.abs(nePx.x - swPx.x)
  const h = Math.abs(nePx.y - swPx.y)

  fpEl.style.left = (left + xPx) + 'px'
  fpEl.style.top = (top + yPx) + 'px'
  fpEl.style.width = w + 'px'
  fpEl.style.height = h + 'px'
  fpEl.style.opacity = opacity / 100
  fpEl.style.transform = `scale(${scale / 100}) rotate(${rotate}deg)`
  fpEl.style.transformOrigin = 'center center'

  bdEl.style.left = (left + xPx) + 'px'
  bdEl.style.top = (top + yPx) + 'px'
  bdEl.style.width = w + 'px'
  bdEl.style.height = h + 'px'
  bdEl.style.transform = `scale(${scale / 100}) rotate(${rotate}deg)`
  bdEl.style.transformOrigin = 'center center'
}

function updateLayerTransform() {
  positionLayerFloorPlan()
}

function adjustCtrl(prop, delta) {
  const limits = { opacity: [0, 100], scale: [10, 300], x: [-800, 800], y: [-800, 800], rotate: [-180, 180] }
  const [min, max] = limits[prop]
  layerCtrl[prop] = Math.max(min, Math.min(max, layerCtrl[prop] + delta))
  updateLayerTransform()
}

function syncCtrl(prop, val) {
  const limits = { opacity: [0, 100], scale: [10, 300], x: [-800, 800], y: [-800, 800], rotate: [-180, 180] }
  const [min, max] = limits[prop]
  layerCtrl[prop] = Math.max(min, Math.min(max, parseInt(val) || 0))
  updateLayerTransform()
}

async function saveLayerBounds() {
  const area = areas.value.find(a => a.id === layerEditorAreaId)
  if (!area) return

  const { x: xPx, y: yPx, scale, rotate } = layerCtrl

  if (xPx !== 0 || yPx !== 0) {
    const center = layerMap.getCenter()
    const cPx = layerMap.lngLatToContainer(center)
    const shifted = layerMap.containerToLngLat(new AMap.Pixel(cPx.x + xPx, cPx.y + yPx))
    const dLng = shifted.getLng() - center.getLng()
    const dLat = shifted.getLat() - center.getLat()
    area.bounds.sw[0] += dLng; area.bounds.sw[1] += dLat
    area.bounds.ne[0] += dLng; area.bounds.ne[1] += dLat
    area.center[0] += dLng; area.center[1] += dLat
  }

  if (scale !== 100) {
    const s = scale / 100
    const cLng = (area.bounds.ne[0] + area.bounds.sw[0]) / 2
    const cLat = (area.bounds.ne[1] + area.bounds.sw[1]) / 2
    const halfLng = (area.bounds.ne[0] - area.bounds.sw[0]) / 2
    const halfLat = (area.bounds.ne[1] - area.bounds.sw[1]) / 2
    area.bounds.sw[0] = cLng - halfLng * s
    area.bounds.sw[1] = cLat - halfLat * s
    area.bounds.ne[0] = cLng + halfLng * s
    area.bounds.ne[1] = cLat + halfLat * s
  }

  area.layerTransform = { opacity: 100, scale: 100, x: 0, y: 0, rotate }
  await api.put(`/api/areas/${area.id}`, {
    center: area.center,
    bounds: area.bounds,
    layerTransform: area.layerTransform
  })

  showToast(`已保存「${area.name}」的边界设置`, 'success')
  closeLayerEditor()
}

function closeLayerEditor() {
  layerEditorVisible.value = false
}

// ===== FLOOR PLAN DRAG =====
function onFloorPlanMouseDown(e) {
  if (e.button !== 0) return
  fpDragging = true
  layerFloorPlanRef.value.classList.add('dragging')
  fpDragStartX = e.clientX
  fpDragStartY = e.clientY
  fpStartOffsetX = layerCtrl.x
  fpStartOffsetY = layerCtrl.y
  e.preventDefault()
  e.stopPropagation()
}

function onDocumentMouseMove(e) {
  if (!fpDragging) return
  const dx = e.clientX - fpDragStartX
  const dy = e.clientY - fpDragStartY
  layerCtrl.x = Math.max(-800, Math.min(800, fpStartOffsetX + dx))
  layerCtrl.y = Math.max(-800, Math.min(800, fpStartOffsetY + dy))
  updateLayerTransform()
}

function onDocumentMouseUp() {
  if (fpDragging) {
    fpDragging = false
    layerFloorPlanRef.value?.classList.remove('dragging')
  }
  // Calibration pan end
  if (calPan) {
    const wasClick = !calPanMoved
    calPan = null
    if (calWrapRef.value) calWrapRef.value.style.cursor = ''

    if (wasClick) {
      handleCalClick(lastCalMouseEvent)
    }
  }
}

let lastCalMouseEvent = null

// ===== POLYGON BOUNDARY EDITOR =====
function openPolygonEditor(areaId) {
  const area = areas.value.find(a => a.id === areaId)
  if (!area) return
  polyAreaId = areaId
  polyEditorAreaName.value = area.name
  polygonEditorVisible.value = true
  polyClosed.value = false
  polyPoints.value = []

  nextTick(() => {
    setTimeout(() => {
      if (polyMap) { polyMap.destroy(); polyMap = null }
      polyMap = new AMap.Map(polyEditorMapRef.value, {
        center: area.center,
        zoom: 18, viewMode: '2D', resizeEnable: true, zooms: [3, 26]
      })

      if (area.boundaryPolygon && area.boundaryPolygon.length >= 3) {
        polyPoints.value = area.boundaryPolygon.map(p => [...p])
        polyClosed.value = true
        drawPolygonFromPoints()
        enablePolygonEditing()
        const lngs = polyPoints.value.map(p => p[0]), lats = polyPoints.value.map(p => p[1])
        const sw = new AMap.LngLat(Math.min(...lngs), Math.min(...lats))
        const ne = new AMap.LngLat(Math.max(...lngs), Math.max(...lats))
        polyMap.setBounds(new AMap.Bounds(sw, ne), false, [80, 80, 80, 80])
      } else {
        resetPolygonDraw()
      }

      polyMap.on('click', onPolyMapClick)
      polyMap.on('dblclick', onPolyMapDblClick)
      polyMap.on('mousemove', onPolyMapMouseMove)
    }, 200)
  })
}

function onPolyMapClick(e) {
  if (polyClosed.value) return
  const pt = [e.lnglat.getLng(), e.lnglat.getLat()]

  if (polyPoints.value.length >= 3) {
    const firstPx = polyMap.lngLatToContainer(new AMap.LngLat(polyPoints.value[0][0], polyPoints.value[0][1]))
    const clickPx = polyMap.lngLatToContainer(e.lnglat)
    const dist = Math.sqrt((firstPx.x - clickPx.x) ** 2 + (firstPx.y - clickPx.y) ** 2)
    if (dist < 15) {
      closePolygon()
      return
    }
  }

  polyPoints.value.push(pt)
  addVertexMarker(pt, polyPoints.value.length - 1)
  drawPolygonFromPoints()
}

function onPolyMapDblClick(e) {
  if (polyClosed.value || polyPoints.value.length < 3) return
  e.originEvent?.preventDefault?.()
  closePolygon()
}

function onPolyMapMouseMove(e) {
  if (polyClosed.value || polyPoints.value.length === 0) return
  const lastPt = polyPoints.value[polyPoints.value.length - 1]
  const path = [new AMap.LngLat(lastPt[0], lastPt[1]), e.lnglat]
  if (!polyTempLine) {
    polyTempLine = new AMap.Polyline({
      path, strokeColor: '#508CFF', strokeWeight: 2,
      strokeOpacity: 0.5, strokeStyle: 'dashed', map: polyMap
    })
  } else {
    polyTempLine.setPath(path)
  }

  if (polyPoints.value.length >= 3 && polyMarkers[0]) {
    const firstPx = polyMap.lngLatToContainer(new AMap.LngLat(polyPoints.value[0][0], polyPoints.value[0][1]))
    const curPx = polyMap.lngLatToContainer(e.lnglat)
    const dist = Math.sqrt((firstPx.x - curPx.x) ** 2 + (firstPx.y - curPx.y) ** 2)
    const near = dist < 15
    if (near && !polyMarkers[0]._highlighted) {
      polyMarkers[0]._highlighted = true
      polyMarkers[0].setContent('<div style="width:18px;height:18px;background:#3b82f6;border:3px solid #fff;border-radius:50%;box-shadow:0 0 0 6px rgba(80,140,255,0.3),0 1px 4px rgba(0,0,0,0.3);cursor:pointer;transition:all 0.15s ease"></div>')
      polyMarkers[0].setOffset(new AMap.Pixel(-12, -12))
    } else if (!near && polyMarkers[0]._highlighted) {
      polyMarkers[0]._highlighted = false
      polyMarkers[0].setContent('<div style="width:12px;height:12px;background:#508CFF;border:2px solid #fff;border-radius:50%;box-shadow:0 1px 4px rgba(0,0,0,0.3);cursor:pointer"></div>')
      polyMarkers[0].setOffset(new AMap.Pixel(-8, -8))
    }
  }
}

function addVertexMarker(pt, idx) {
  const isFirst = idx === 0
  const size = isFirst ? 12 : 8
  const marker = new AMap.Marker({
    position: new AMap.LngLat(pt[0], pt[1]),
    content: `<div style="width:${size}px;height:${size}px;background:#508CFF;border:2px solid #fff;border-radius:50%;box-shadow:0 1px 4px rgba(0,0,0,0.3);cursor:${isFirst && polyPoints.value.length >= 3 ? 'pointer' : 'default'}"></div>`,
    offset: new AMap.Pixel(-size / 2 - 1, -size / 2 - 1),
    map: polyMap, zIndex: 200
  })
  if (isFirst) {
    marker.on('click', () => { if (polyPoints.value.length >= 3 && !polyClosed.value) closePolygon() })
  }
  polyMarkers.push(marker)
}

function closePolygon() {
  polyClosed.value = true
  if (polyTempLine) { polyTempLine.setMap(null); polyTempLine = null }
  drawPolygonFromPoints()
  enablePolygonEditing()
}

function drawPolygonFromPoints() {
  const path = polyPoints.value.map(p => new AMap.LngLat(p[0], p[1]))
  if (polyAMapPoly) {
    polyAMapPoly.setPath(path)
  } else {
    polyAMapPoly = new AMap.Polygon({
      path,
      fillColor: '#508CFF', fillOpacity: polyClosed.value ? 0.12 : 0.06,
      strokeColor: '#508CFF', strokeWeight: 2.5, strokeOpacity: 0.7,
      bubble: true, map: polyMap
    })
  }
  if (polyClosed.value) polyAMapPoly.setOptions({ fillOpacity: 0.12 })
}

function enablePolygonEditing() {
  polyMarkers.forEach(m => m.setMap(null))
  polyMarkers = []
  if (polyEditor) polyEditor.close()
  polyEditor = new AMap.PolygonEditor(polyMap, polyAMapPoly)
  polyEditor.open()
  polyEditor.on('adjust', () => {
    const path = polyAMapPoly.getPath()
    polyPoints.value = path.map(p => [p.getLng(), p.getLat()])
  })
  polyEditor.on('addnode', () => {
    const path = polyAMapPoly.getPath()
    polyPoints.value = path.map(p => [p.getLng(), p.getLat()])
  })
  polyEditor.on('removenode', () => {
    const path = polyAMapPoly.getPath()
    polyPoints.value = path.map(p => [p.getLng(), p.getLat()])
  })
}

function resetPolygonDraw() {
  polyClosed.value = false
  polyPoints.value = []
  if (polyAMapPoly) { polyAMapPoly.setMap(null); polyAMapPoly = null }
  if (polyTempLine) { polyTempLine.setMap(null); polyTempLine = null }
  if (polyEditor) { polyEditor.close(); polyEditor = null }
  polyMarkers.forEach(m => m.setMap(null))
  polyMarkers = []
}

async function savePolygonBoundary() {
  if (!polyAreaId || polyPoints.value.length < 3) return

  const lngs = polyPoints.value.map(p => p[0])
  const lats = polyPoints.value.map(p => p[1])
  const bounds = {
    sw: [Math.min(...lngs), Math.min(...lats)],
    ne: [Math.max(...lngs), Math.max(...lats)]
  }
  const center = [
    (bounds.sw[0] + bounds.ne[0]) / 2,
    (bounds.sw[1] + bounds.ne[1]) / 2
  ]

  try {
    await api.put(`/api/areas/${polyAreaId}`, { boundaryPolygon: polyPoints.value, bounds, center })
    closePolygonEditor()
    showToast('边界已保存', 'success')
    await loadAreasFromAPI()
  } catch (e) {
    showToast('保存失败')
  }
}

function closePolygonEditor() {
  if (polyEditor) { polyEditor.close(); polyEditor = null }
  if (polyMap) { polyMap.destroy(); polyMap = null }
  polyAMapPoly = null; polyTempLine = null
  polyMarkers = []; polyPoints.value = []
  polyClosed.value = false; polyAreaId = null
  polygonEditorVisible.value = false
}

// ===== CALIBRATION =====
function openCalibration(file, floorName) {
  Object.assign(calState, {
    scale: 1, viewX: 0, viewY: 0, rulerPoints: [], pxPerMeter: null,
    cropPolygon: [], cropClosed: false, floorName, inheritedScale: null, mouseImg: null
  })
  calMode.value = 'view'
  calFloorLabel.value = floorName
  calRulerPanelVisible.value = false
  calCropPanelVisible.value = false
  calScaleBarVisible.value = false
  calFinishDisabled.value = true
  calOverlayHtml.value = ''
  calLoading.value = true
  calibrationVisible.value = true

  const area = areas.value.find(a => a.id === addingFloorToAreaId)
  if (area) {
    const pf = area.floors.find(f => f.scale)
    if (pf) calState.inheritedScale = pf.scale
  }

  if (file.type === 'application/pdf') {
    loadPdfAsImage(file)
  } else {
    loadImageFile(file)
  }
}

function loadImageFile(file) {
  const r = new FileReader()
  r.onload = (e) => {
    const img = new Image()
    img.onload = () => onImageReady(img)
    img.src = e.target.result
  }
  r.readAsDataURL(file)
}

function loadPdfAsImage(file) {
  const r = new FileReader()
  r.onload = async (e) => {
    if (typeof pdfjsLib === 'undefined') {
      showToast('PDF.js 未加载')
      calLoading.value = false
      return
    }
    pdfjsLib.GlobalWorkerOptions.workerSrc = 'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js'
    const pdf = await pdfjsLib.getDocument(new Uint8Array(e.target.result)).promise
    const page = await pdf.getPage(1)
    const vp1 = page.getViewport({ scale: 1.0 })
    const targetPx = 5000
    const autoScale = Math.max(3, Math.min(6, targetPx / Math.max(vp1.width, vp1.height)))
    const vp = page.getViewport({ scale: autoScale })
    const tc = document.createElement('canvas')
    tc.width = vp.width; tc.height = vp.height
    await page.render({ canvasContext: tc.getContext('2d'), viewport: vp }).promise
    const img = new Image()
    img.onload = () => onImageReady(img)
    img.src = tc.toDataURL('image/png')
  }
  r.readAsArrayBuffer(file)
}

function onImageReady(img) {
  calState.image = img
  calState.imgW = img.width
  calState.imgH = img.height
  const canvas = calCanvasRef.value
  canvas.width = img.width
  canvas.height = img.height
  canvas.getContext('2d').drawImage(img, 0, 0)
  calLoading.value = false
  calFitView()
  if (calState.inheritedScale) {
    inheritScaleMsg.value = `上一楼层的比例为 1m = ${calState.inheritedScale.toFixed(1)} px，是否应用相同比例？`
    inheritScaleConfirmVisible.value = true
    return
  }
  calHint.value = '点击工具栏中的标尺按钮，放大图纸后标定比例'
}

function calFitView() {
  const wrap = calWrapRef.value
  if (!wrap) return
  const wW = wrap.clientWidth, wH = wrap.clientHeight
  calState.scale = Math.min((wW - 40) / calState.imgW, (wH - 40) / calState.imgH, 2)
  calState.viewX = (wW - calState.imgW * calState.scale) / 2
  calState.viewY = (wH - calState.imgH * calState.scale) / 2
  applyCalView()
}

function calZoom(delta) {
  const wrap = calWrapRef.value
  if (!wrap) return
  const old = calState.scale
  calState.scale = Math.max(0.05, Math.min(8, calState.scale + delta))
  const wW = wrap.clientWidth, wH = wrap.clientHeight, cx = wW / 2, cy = wH / 2
  calState.viewX = cx - (cx - calState.viewX) * (calState.scale / old)
  calState.viewY = cy - (cy - calState.viewY) * (calState.scale / old)
  applyCalView()
}

function applyCalView() {
  const canvas = calCanvasRef.value
  if (!canvas) return
  canvas.style.transform = `translate(${calState.viewX}px,${calState.viewY}px) scale(${calState.scale})`
  calZoomLabel.value = Math.round(calState.scale * 100) + '%'
  drawOverlay()
  updateScaleBar()
}

function onCalWheel(e) {
  const wrap = calWrapRef.value
  if (!wrap) return
  const f = e.deltaY > 0 ? 1 / 1.06 : 1.06
  const old = calState.scale
  calState.scale = Math.max(0.05, Math.min(8, calState.scale * f))
  const rect = wrap.getBoundingClientRect()
  const mx = e.clientX - rect.left, my = e.clientY - rect.top
  calState.viewX = mx - (mx - calState.viewX) * (calState.scale / old)
  calState.viewY = my - (my - calState.viewY) * (calState.scale / old)
  applyCalView()
}

function toggleRulerMode() {
  if (calMode.value === 'ruler') { calMode.value = 'view' } else { calMode.value = 'ruler'; calState.rulerPoints = [] }
  calRulerPanelVisible.value = false
  calCropPanelVisible.value = false
  calHint.value = calMode.value === 'ruler' ? '在图纸上点击两个点标定距离' : '点击标尺工具标定比例'
  drawOverlay()
}

function toggleCropMode() {
  if (calMode.value === 'crop') { calMode.value = 'view' } else { calMode.value = 'crop'; calState.cropPolygon = []; calState.cropClosed = false }
  calRulerPanelVisible.value = false
  calCropPanelVisible.value = calMode.value === 'crop'
  calFinishDisabled.value = true
  calHint.value = calMode.value === 'crop' ? '点击图纸添加边界顶点，双击或点击起点闭合多边形' : '比例已设定，可绘制边界或直接完成'
  drawOverlay()
}

function onCalMouseDown(e) {
  if (e.button !== 0) return
  calPan = { startX: e.clientX, startY: e.clientY, startVX: calState.viewX, startVY: calState.viewY }
  calPanMoved = false
  lastCalMouseEvent = e
  e.preventDefault()
}

function onCalDocMouseMove(e) {
  const wrap = calWrapRef.value
  if (!wrap) return
  const rect = wrap.getBoundingClientRect()
  const imgX = (e.clientX - rect.left - calState.viewX) / calState.scale
  const imgY = (e.clientY - rect.top - calState.viewY) / calState.scale

  if (calPan) {
    const dx = e.clientX - calPan.startX, dy = e.clientY - calPan.startY
    if (Math.abs(dx) > 3 || Math.abs(dy) > 3) calPanMoved = true
    if (calPanMoved) {
      calState.viewX = calPan.startVX + dx
      calState.viewY = calPan.startVY + dy
      wrap.style.cursor = 'grabbing'
      applyCalView()
    }
    lastCalMouseEvent = e
    return
  }

  if (calMode.value === 'ruler' && calState.rulerPoints.length === 1) {
    calState.mouseImg = { x: imgX, y: imgY }
    drawOverlay()
  }

  if (calMode.value === 'crop' && calState.cropPolygon.length > 0 && !calState.cropClosed) {
    calState.mouseImg = { x: imgX, y: imgY }
    drawOverlay()
  }
}

function handleCalClick(e) {
  if (!e) return
  const wrap = calWrapRef.value
  if (!wrap) return
  const rect = wrap.getBoundingClientRect()
  const imgX = (e.clientX - rect.left - calState.viewX) / calState.scale
  const imgY = (e.clientY - rect.top - calState.viewY) / calState.scale
  if (imgX < 0 || imgX > calState.imgW || imgY < 0 || imgY > calState.imgH) return

  if (calMode.value === 'ruler') {
    if (calState.rulerPoints.length === 0) {
      calState.rulerPoints = [{ x: imgX, y: imgY }]
      calHint.value = '点击第二个点确定标尺距离'
      drawOverlay()
    } else if (calState.rulerPoints.length === 1) {
      const p1 = calState.rulerPoints[0]
      const dist = Math.sqrt((imgX - p1.x) ** 2 + (imgY - p1.y) ** 2)
      if (dist < 10) { calHint.value = '线段太短，请重新点击更远的位置'; return }
      calState.rulerPoints.push({ x: imgX, y: imgY })
      calState.mouseImg = null
      showRulerPanel()
      drawOverlay()
    }
  }

  if (calMode.value === 'crop' && !calState.cropClosed) {
    if (calState.cropPolygon.length >= 3) {
      const p0 = calState.cropPolygon[0]
      const distToStart = Math.sqrt((imgX - p0.x) ** 2 + (imgY - p0.y) ** 2)
      if (distToStart < 20 / calState.scale) {
        calState.cropClosed = true
        calState.mouseImg = null
        calFinishDisabled.value = false
        calHint.value = '边界已闭合，点击「完成」保存'
        drawOverlay()
        return
      }
    }
    calState.cropPolygon.push({ x: imgX, y: imgY })
    calHint.value = calState.cropPolygon.length < 3 ? `已添加 ${calState.cropPolygon.length} 个顶点，至少需要 3 个` : '继续添加顶点，或点击起点闭合多边形'
    drawOverlay()
  }
}

function onCalDblClick(e) {
  if (calMode.value === 'crop' && calState.cropPolygon.length >= 3 && !calState.cropClosed) {
    calState.cropPolygon.pop()
    calState.cropClosed = true
    calState.mouseImg = null
    calFinishDisabled.value = false
    calHint.value = '边界已闭合，点击「完成」保存'
    drawOverlay()
    e.preventDefault()
  }
}

function drawOverlay() {
  const wrap = calWrapRef.value
  if (!wrap) return
  let html = ''
  const s = calState.scale, vx = calState.viewX, vy = calState.viewY
  const wrapW = wrap.clientWidth, wrapH = wrap.clientHeight

  const svg = calSvgRef.value
  if (svg) {
    svg.setAttribute('width', wrapW)
    svg.setAttribute('height', wrapH)
    svg.setAttribute('viewBox', `0 0 ${wrapW} ${wrapH}`)
  }

  calState.rulerPoints.forEach(p => {
    html += `<circle class="ruler-point" cx="${p.x * s + vx}" cy="${p.y * s + vy}" r="6"/>`
  })

  if (calState.rulerPoints.length === 1 && calState.mouseImg) {
    const p1 = calState.rulerPoints[0], p2 = calState.mouseImg
    const x1 = p1.x * s + vx, y1 = p1.y * s + vy, x2 = p2.x * s + vx, y2 = p2.y * s + vy
    const dist = Math.sqrt((p2.x - p1.x) ** 2 + (p2.y - p1.y) ** 2)
    const mx = (x1 + x2) / 2, my = (y1 + y2) / 2
    html += `<line class="ruler-line" x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" style="opacity:0.5"/>`
    html += `<rect class="ruler-label-bg" x="${mx - 36}" y="${my - 14}" width="72" height="24" rx="6" style="opacity:0.7"/>`
    html += `<text class="ruler-label" x="${mx}" y="${my + 4}" style="opacity:0.7">${Math.round(dist)} px</text>`
  }

  if (calState.rulerPoints.length === 2) {
    const [p1, p2] = calState.rulerPoints
    const x1 = p1.x * s + vx, y1 = p1.y * s + vy, x2 = p2.x * s + vx, y2 = p2.y * s + vy
    const mx = (x1 + x2) / 2, my = (y1 + y2) / 2
    const dist = Math.sqrt((p2.x - p1.x) ** 2 + (p2.y - p1.y) ** 2)
    html += `<line class="ruler-line" x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}"/>`
    html += `<rect class="ruler-label-bg" x="${mx - 40}" y="${my - 14}" width="80" height="24" rx="6"/>`
    html += `<text class="ruler-label" x="${mx}" y="${my + 4}">${Math.round(dist)} px</text>`
  }

  if (calMode.value === 'crop' && calState.cropPolygon.length > 0) {
    const pts = calState.cropPolygon.map(p => ({ sx: p.x * s + vx, sy: p.y * s + vy }))

    let nearStart = false
    if (calState.mouseImg && pts.length >= 3 && !calState.cropClosed) {
      const p0 = calState.cropPolygon[0]
      nearStart = Math.sqrt((calState.mouseImg.x - p0.x) ** 2 + (calState.mouseImg.y - p0.y) ** 2) < 20 / calState.scale
    }

    if (calState.cropClosed) {
      const polyPath = pts.map((p, i) => (i === 0 ? 'M' : 'L') + p.sx + ',' + p.sy).join(' ') + ' Z'
      html += `<path d="M0,0 H${wrapW} V${wrapH} H0 Z ${polyPath}" fill="rgba(0,0,0,0.45)" fill-rule="evenodd"/>`
    }

    for (let i = 1; i < pts.length; i++) {
      html += `<line x1="${pts[i - 1].sx}" y1="${pts[i - 1].sy}" x2="${pts[i].sx}" y2="${pts[i].sy}" stroke="var(--accent)" stroke-width="2" stroke-dasharray="6 3"/>`
    }
    if (calState.cropClosed || pts.length >= 3) {
      html += `<line x1="${pts[pts.length - 1].sx}" y1="${pts[pts.length - 1].sy}" x2="${pts[0].sx}" y2="${pts[0].sy}" stroke="var(--accent)" stroke-width="2" stroke-dasharray="6 3" opacity="${calState.cropClosed ? 1 : 0.3}"/>`
    }

    if (calState.mouseImg && !calState.cropClosed && pts.length > 0) {
      const last = pts[pts.length - 1]
      const mx2 = calState.mouseImg.x * s + vx, my2 = calState.mouseImg.y * s + vy
      html += `<line x1="${last.sx}" y1="${last.sy}" x2="${mx2}" y2="${my2}" stroke="var(--accent)" stroke-width="1.5" stroke-dasharray="4 3" opacity="0.5"/>`
    }

    for (let i = 0; i < pts.length; i++) {
      const isFirst = i === 0
      const r = isFirst ? (nearStart ? 12 : 8) : 5
      const fill = isFirst ? (nearStart ? '#fff' : 'var(--accent)') : 'var(--white)'
      const sw = nearStart && isFirst ? 3 : 2
      html += `<circle cx="${pts[i].sx}" cy="${pts[i].sy}" r="${r}" fill="${fill}" stroke="var(--accent)" stroke-width="${sw}"/>`
    }
    if (nearStart) {
      html += `<circle cx="${pts[0].sx}" cy="${pts[0].sy}" r="18" fill="none" stroke="var(--accent)" stroke-width="2" opacity="0.3"/>`
    }
  }

  calOverlayHtml.value = html
}

function showRulerPanel() {
  const [p1, p2] = calState.rulerPoints
  const dist = Math.sqrt((p2.x - p1.x) ** 2 + (p2.y - p1.y) ** 2)
  calPixelDist.value = Math.round(dist) + ' px'
  calRealDist.value = null
  calResultRatio.value = '—'
  calConfirmScaleEnabled.value = false
  calRulerPanelVisible.value = true
  calHint.value = '在下方输入实际距离'
}

function updateCalResult() {
  const val = calRealDist.value
  if (!val || val <= 0 || calState.rulerPoints.length < 2) {
    calResultRatio.value = '—'
    calConfirmScaleEnabled.value = false
    return
  }
  const [p1, p2] = calState.rulerPoints
  calResultRatio.value = `1m = ${(Math.sqrt((p2.x - p1.x) ** 2 + (p2.y - p1.y) ** 2) / val).toFixed(1)} px`
  calConfirmScaleEnabled.value = true
}

function confirmScale() {
  const val = calRealDist.value
  const [p1, p2] = calState.rulerPoints
  calState.pxPerMeter = Math.sqrt((p2.x - p1.x) ** 2 + (p2.y - p1.y) ** 2) / val
  onScaleConfirmed()
}

function onScaleConfirmed() {
  calMode.value = 'view'
  calRulerPanelVisible.value = false
  updateScaleBar()
  calScaleBarVisible.value = true
  calCropPanelVisible.value = true
  calFinishDisabled.value = false
  calHint.value = '比例已设定 - 可框选裁剪区域，或直接点击「完成」'
}

function updateScaleBar() {
  if (!calState.pxPerMeter) return
  let barPx = calState.pxPerMeter * calState.scale, meters = 1
  if (barPx < 40) { meters = Math.ceil(40 / barPx); barPx *= meters }
  else if (barPx > 200) { meters = 0.5; barPx *= 0.5; if (barPx > 200) { meters = 0.2; barPx *= 0.4 } }
  calScaleBarWidth.value = Math.round(barPx)
  calScaleBarText.value = meters >= 1 ? meters + 'm' : (meters * 100) + 'cm'
}

function resetCrop() {
  calState.cropPolygon = []
  calState.cropClosed = false
  calState.mouseImg = null
  calFinishDisabled.value = true
  drawOverlay()
  calHint.value = '点击图纸添加边界顶点，双击或点击起点闭合'
}

async function finishCalibration() {
  if (editingFloorId) {
    const area = areas.value.find(a => a.id === editingFloorAreaId)
    const floor = area?.floors.find(f => f.id === editingFloorId)
    if (floor) {
      const rulerData = {
        rulerPoints: calState.rulerPoints,
        pxPerMeter: Math.round(calState.pxPerMeter * 10) / 10,
        cropPolygon: calState.cropPolygon.length >= 3 ? calState.cropPolygon : null,
        _imgW: calState.imgW, _imgH: calState.imgH
      }
      await api.put(`/api/floors/${editingFloorId}`, { scale: calState.pxPerMeter, rulerData })
      const imageDataUrl = calCanvasRef.value.toDataURL('image/jpeg', 0.85)
      await uploadFloorImageFromDataUrl(editingFloorId, imageDataUrl)
      floor.scale = calState.pxPerMeter
      floor.rulerData = rulerData
      floor.hasFloorPlan = true
    }
    editingFloorAreaId = null
    editingFloorId = null
    closeCalibration()
  } else {
    await finalizeFloorCreation(calState.floorName, calState.pxPerMeter, {
      rulerPoints: calState.rulerPoints,
      pxPerMeter: Math.round(calState.pxPerMeter * 10) / 10,
      cropPolygon: calState.cropPolygon.length >= 3 ? calState.cropPolygon : null,
      _imgW: calState.imgW, _imgH: calState.imgH
    })
    closeCalibration()
  }
}

function closeCalibration() {
  calibrationVisible.value = false
  pendingFloorFile.value = null
}

// ===== LIFECYCLE =====
onMounted(async () => {
  // Load AMap PlaceSearch plugin
  if (typeof AMap !== 'undefined') {
    AMap.plugin('AMap.PlaceSearch', () => {
      areaPlaceSearch = new AMap.PlaceSearch({ pageSize: 6, city: '上海' })
    })
  }

  // Global mouse listeners for floor plan drag + calibration
  document.addEventListener('mousemove', onDocumentMouseMove)
  document.addEventListener('mousemove', onCalDocMouseMove)
  document.addEventListener('mouseup', onDocumentMouseUp)

  await loadAreasFromAPI()
})

onBeforeUnmount(() => {
  document.removeEventListener('mousemove', onDocumentMouseMove)
  document.removeEventListener('mousemove', onCalDocMouseMove)
  document.removeEventListener('mouseup', onDocumentMouseUp)

  // Clean up map instances
  if (areaMap) { areaMap.destroy(); areaMap = null }
  if (layerMap) { layerMap.destroy(); layerMap = null }
  if (polyMap) { polyMap.destroy(); polyMap = null }
})
</script>

<style scoped>
/* Page Header */
.page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 24px;
}
.page-title {
  font-size: 28px; font-weight: 700; color: var(--text);
  display: flex; align-items: center; gap: 12px;
}
.page-title::before {
  content: '';
  width: 4px; height: 28px;
  background: var(--accent);
  border-radius: 2px;
}

/* Button */
.btn-primary {
  height: 40px; padding: 0 24px;
  background: var(--black); color: var(--bg);
  border: none; border-radius: var(--radius-btn);
  font-size: 14px; font-weight: 550; font-family: var(--font-cn);
  cursor: pointer; transition: all var(--duration) var(--ease);
  display: inline-flex; align-items: center; gap: 8px;
}
.btn-primary:hover { opacity: 0.85; }
.btn-primary:disabled { opacity: 0.5; cursor: not-allowed; }
.btn-secondary {
  height: 40px; padding: 0 24px;
  background: var(--white); color: var(--text-2);
  border: 1px solid var(--border); border-radius: var(--radius-btn);
  font-size: 14px; font-weight: 450; font-family: var(--font-cn);
  cursor: pointer; transition: all var(--duration) var(--ease);
  display: inline-flex; align-items: center; gap: 8px;
}
.btn-secondary:hover { background: var(--surface-hover); color: var(--text); border-color: var(--text-3); }

/* Tree Table */
.tree-table { width: 100%; }
.tree-header {
  display: grid;
  grid-template-columns: 1fr 100px 180px 340px;
  padding: 12px 16px;
  font-size: 12px; font-weight: 600;
  color: var(--text-3);
  letter-spacing: 0.3px;
  border-bottom: 1px solid var(--border);
}
.tree-row {
  display: grid;
  grid-template-columns: 1fr 100px 180px 340px;
  align-items: center;
  padding: 14px 16px;
  border-bottom: 1px solid var(--border-light);
  transition: background var(--duration) var(--ease);
}
.tree-coords {
  font-size: 12px; color: var(--text-3); font-family: var(--font-num);
}
.tree-row:hover { background: var(--surface-hover); }
.tree-row.area-row { cursor: pointer; }
.tree-name {
  display: flex; align-items: center; gap: 8px;
  font-size: 14px; font-weight: 500; color: var(--text);
}
.tree-name .chevron {
  transition: transform var(--duration) var(--ease);
  flex-shrink: 0; color: var(--text-3);
}
.tree-name .chevron.collapsed { transform: rotate(-90deg); }
.tree-name .area-icon { color: var(--accent); flex-shrink: 0; }
.tree-name .floor-icon { color: var(--text-3); flex-shrink: 0; }
.tree-name.indent { padding-left: 40px; }
.tree-floor-name {
  font-size: 14px; color: var(--text-2); font-family: var(--font-num);
}
.tree-floor-placeholder { color: var(--text-3); }
.scale-badge {
  font-size: 11px; color: var(--success); background: var(--success-bg);
  padding: 1px 8px; border-radius: 6px; margin-left: 6px;
}
.tree-actions {
  display: flex; align-items: center; gap: 4px;
  justify-content: flex-end; white-space: nowrap;
}
.action-link {
  font-size: 13px; font-weight: 500; color: var(--accent);
  cursor: pointer; padding: 4px 10px; border-radius: 6px;
  transition: all var(--duration) var(--ease);
  background: none; border: none; font-family: var(--font-cn);
  display: inline-flex; align-items: center;
}
.action-link:hover { background: var(--accent-bg); }
.action-link.danger { color: var(--danger); }
.action-link.danger:hover { background: var(--danger-bg); }
.action-link.disabled, .action-link:disabled { opacity: 0.3; pointer-events: none; }
.floor-rows { overflow: hidden; transition: max-height 0.3s var(--ease); }
.floor-rows.collapsed { max-height: 0 !important; }

/* Pagination */
.pagination {
  display: flex; align-items: center; justify-content: space-between;
  padding: 20px 16px 0;
}
.pagination-info { font-size: 13px; color: var(--text-3); }
.pagination-pages { display: flex; align-items: center; gap: 4px; }
.page-btn {
  min-width: 34px; height: 34px; padding: 0 8px;
  border: none; border-radius: var(--radius-sm);
  font-size: 14px; font-family: var(--font-num);
  color: var(--text-2); background: none;
  cursor: pointer; transition: all var(--duration) var(--ease);
  display: flex; align-items: center; justify-content: center;
}
.page-btn:hover { background: var(--surface-hover); }
.page-btn.active { background: var(--black); color: var(--bg); font-weight: 600; }
.page-jump {
  display: flex; align-items: center; gap: 6px;
  font-size: 13px; color: var(--text-3); margin-left: 16px;
}
.page-jump input {
  width: 44px; height: 30px; text-align: center;
  border: 1px solid var(--border); border-radius: 6px;
  font-size: 13px; font-family: var(--font-num);
  color: var(--text); background: var(--bg); outline: none;
}
.num { font-family: var(--font-num); }

/* Modal Overlay */
.modal-overlay {
  position: fixed; inset: 0;
  background: rgba(0,0,0,0.35);
  backdrop-filter: blur(4px); -webkit-backdrop-filter: blur(4px);
  z-index: 2000;
  display: none; align-items: center; justify-content: center;
  animation: fadeIn 0.2s var(--ease) both;
}
.modal-overlay.active { display: flex; }
@keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
.modal {
  background: var(--white);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-dropdown);
  width: 560px; max-height: 90vh; overflow: hidden;
  animation: modalIn 0.25s var(--ease) both;
}
@keyframes modalIn {
  from { opacity: 0; transform: translateY(12px) scale(0.97); }
  to { opacity: 1; transform: translateY(0) scale(1); }
}
.modal-header {
  display: flex; align-items: center; justify-content: space-between;
  padding: 20px 28px 16px;
}
.modal-title { font-size: 20px; font-weight: 600; color: var(--text); }
.modal-close {
  width: 32px; height: 32px; border-radius: 50%;
  border: none; background: none;
  display: flex; align-items: center; justify-content: center;
  cursor: pointer; color: var(--text-3);
  transition: all var(--duration) var(--ease);
}
.modal-close:hover { background: var(--surface); color: var(--text); }
.modal-body { padding: 0 28px 24px; }
.modal-footer {
  padding: 16px 28px 24px;
  display: flex; align-items: center; justify-content: center; gap: 12px;
}
.form-group { margin-bottom: 16px; }
.form-label {
  display: block; font-size: 13px; font-weight: 550;
  color: var(--text-2); margin-bottom: 6px;
}
.form-input {
  width: 100%; height: 42px; padding: 0 14px;
  border: 1px solid var(--border); border-radius: var(--radius-sm);
  font-size: 14px; font-family: var(--font-cn);
  color: var(--text); background: var(--bg); outline: none;
  transition: border-color var(--duration) var(--ease);
}
.form-input:focus { border-color: var(--text-3); }
.form-input::placeholder { color: var(--text-3); }

/* Map in modal */
.modal-map-container {
  width: 100%; height: 260px;
  border-radius: var(--radius-sm);
  overflow: hidden; position: relative;
  border: 1px solid var(--border);
}
.modal-map { width: 100%; height: 100%; }

/* POI search results */
.poi-results {
  position: relative;
  max-height: 0; overflow: hidden;
  transition: max-height 0.25s var(--ease);
}
.poi-results.open { max-height: 200px; overflow-y: auto; }
.poi-results .poi-item {
  display: flex; align-items: center; gap: 10px;
  padding: 10px 14px; cursor: pointer;
  border-bottom: 1px solid var(--border-light);
  transition: background var(--duration) var(--ease);
}
.poi-results .poi-item:hover { background: var(--surface-hover); }
.poi-results .poi-item:last-child { border-bottom: none; }
.poi-results .poi-icon {
  width: 32px; height: 32px; border-radius: var(--radius-sm);
  background: var(--accent-bg); color: var(--accent);
  display: flex; align-items: center; justify-content: center; flex-shrink: 0;
}
.poi-results .poi-name { font-size: 14px; font-weight: 500; color: var(--text); }
.poi-results .poi-addr { font-size: 12px; color: var(--text-3); margin-top: 1px; }

/* Upload area */
.upload-area {
  width: 100%; height: 180px;
  border: 2px dashed var(--border);
  border-radius: var(--radius-md);
  display: flex; flex-direction: column;
  align-items: center; justify-content: center; gap: 8px;
  cursor: pointer; transition: all var(--duration) var(--ease);
  color: var(--text-3);
}
.upload-area:hover { border-color: var(--text-3); background: var(--surface); }
.upload-area span { font-size: 14px; }
.upload-area.has-file {
  border-style: solid; border-color: var(--success);
  background: var(--success-bg);
}
.upload-area.has-file span { color: var(--success); font-weight: 500; }

/* Layer Editor */
.layer-editor {
  position: fixed; inset: 0;
  z-index: 3000; display: none;
  background: var(--bg);
}
.layer-editor.active { display: block; }
.layer-editor-header {
  position: absolute; top: 0; left: 0; right: 0;
  height: 56px; background: var(--nav-bg);
  backdrop-filter: blur(20px); -webkit-backdrop-filter: blur(20px);
  display: flex; align-items: center; justify-content: space-between;
  padding: 0 24px; z-index: 10;
  border-bottom: 1px solid var(--border-light);
}
.layer-editor-title { font-size: 18px; font-weight: 600; color: var(--text); }
.layer-editor-close {
  width: 32px; height: 32px; border-radius: 50%;
  border: none; background: none;
  display: flex; align-items: center; justify-content: center;
  cursor: pointer; color: var(--text-3);
  transition: all var(--duration) var(--ease);
}
.layer-editor-close:hover { background: var(--surface); color: var(--text); }
.layer-map-container {
  position: absolute; top: 56px; left: 0; right: 0; bottom: 0;
}
.layer-map-container > div:first-child { width: 100%; height: 100%; }

/* Indoor boundary outline */
:deep(#layerBoundary) {
  position: absolute; z-index: 6; pointer-events: none; overflow: visible;
}
:deep(#layerBoundary:not(.has-polygon)) {
  border: 2.5px solid rgba(80, 140, 255, 0.55); border-radius: 4px;
}
:deep(#layerBoundary svg) {
  position: absolute; top: 0; left: 0;
  width: 100%; height: 100%; overflow: visible;
}

/* Floor plan in layer editor */
:deep(#layerFloorPlan) {
  position: absolute; z-index: 5;
  pointer-events: auto; cursor: move;
  border-radius: 4px; transition: opacity 0.3s ease;
  background-size: contain; background-repeat: no-repeat;
  background-position: center; border: none; image-rendering: auto;
}
:deep(#layerFloorPlan.dragging) { cursor: grabbing; }

/* Control panel */
.layer-controls {
  position: absolute; top: 72px; right: 20px;
  width: 320px; background: var(--white);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-panel);
  padding: 20px; z-index: 20;
}
.control-group { margin-bottom: 18px; }
.control-group:last-of-type { margin-bottom: 0; }
.control-label {
  font-size: 13px; font-weight: 550; color: var(--text);
  margin-bottom: 8px;
  display: flex; align-items: center; gap: 6px;
}
.control-hint { font-weight: 400; font-size: 12px; color: var(--text-3); }
.slider-row { display: flex; align-items: center; gap: 10px; }
.slider-row input[type="range"] {
  flex: 1; height: 6px;
  -webkit-appearance: none; appearance: none;
  background: var(--border); border-radius: 3px; outline: none; cursor: pointer;
}
.slider-row input[type="range"]::-webkit-slider-thumb {
  -webkit-appearance: none; appearance: none;
  width: 18px; height: 18px; border-radius: 50%;
  background: var(--white); border: 2px solid var(--accent);
  box-shadow: 0 1px 4px rgba(0,0,0,0.15); cursor: pointer;
}
.num-control { display: flex; align-items: center; gap: 2px; flex-shrink: 0; }
.num-btn {
  width: 28px; height: 28px; border: 1px solid var(--border);
  border-radius: 6px; background: var(--bg);
  display: flex; align-items: center; justify-content: center;
  cursor: pointer; color: var(--text-2); font-size: 16px;
  transition: all var(--duration) var(--ease); font-family: var(--font-cn);
}
.num-btn:hover { background: var(--surface-hover); color: var(--text); border-color: var(--text-3); }
.num-value {
  width: 42px; height: 28px; text-align: center;
  border: 1px solid var(--border); border-radius: 6px;
  font-size: 13px; font-family: var(--font-num); font-weight: 500;
  color: var(--text); background: var(--bg); outline: none;
}
.layer-control-actions { display: flex; gap: 12px; margin-top: 24px; }
.layer-control-actions .btn-primary,
.layer-control-actions .btn-secondary { flex: 1; justify-content: center; }

/* Calibration View */
.calibration-view {
  position: fixed; inset: 0; z-index: 4000;
  background: var(--bg); display: none;
}
.calibration-view.active { display: flex; flex-direction: column; }
.calibration-header {
  height: 56px; flex-shrink: 0;
  background: var(--nav-bg); backdrop-filter: blur(20px);
  display: flex; align-items: center;
  padding: 0 24px; border-bottom: 1px solid var(--border-light); gap: 16px;
}
.calibration-title { font-size: 18px; font-weight: 600; }
.calibration-hint {
  font-size: 13px; color: var(--accent); font-weight: 500;
  display: flex; align-items: center; gap: 6px;
  background: var(--accent-bg); padding: 6px 14px; border-radius: 20px;
  margin-left: auto; margin-right: auto;
}
.calibration-toolbar { display: flex; align-items: center; gap: 6px; }
.calibration-zoom-label {
  font-size: 13px; font-family: var(--font-num); color: var(--text-2);
  min-width: 48px; text-align: center;
}
.cal-btn {
  width: 34px; height: 34px; border-radius: var(--radius-sm);
  border: 1px solid var(--border); background: var(--bg);
  display: flex; align-items: center; justify-content: center;
  cursor: pointer; color: var(--text-2); transition: all var(--duration) var(--ease);
}
.cal-btn:hover { background: var(--surface-hover); color: var(--text); border-color: var(--text-3); }
.cal-btn.active { background: var(--accent); color: #fff; border-color: var(--accent); }
.cal-btn.active:hover { background: var(--accent-hover); }
.cal-btn:disabled { opacity: 0.35; pointer-events: none; }
.cal-divider { width: 1px; height: 20px; background: var(--border); }

.calibration-canvas-wrap {
  flex: 1; overflow: hidden; position: relative; cursor: grab;
  background: var(--surface);
  background-image: radial-gradient(circle, var(--border) 1px, transparent 1px);
  background-size: 20px 20px;
  touch-action: none;
  -webkit-user-select: none; user-select: none;
}
.calibration-canvas-wrap.mode-ruler { cursor: crosshair; }
.calibration-canvas-wrap.mode-crop { cursor: crosshair; }

.calibration-canvas-wrap canvas {
  position: absolute; top: 0; left: 0; transform-origin: 0 0;
}
.calibration-canvas-wrap svg {
  position: absolute; inset: 0; z-index: 5;
  width: 100%; height: 100%;
  pointer-events: none; overflow: visible;
}

/* SVG overlay classes */
:deep(.ruler-line) { stroke: var(--accent); stroke-width: 2; stroke-dasharray: 6 4; }
:deep(.ruler-point) { fill: var(--accent); stroke: #fff; stroke-width: 2; }
:deep(.ruler-label-bg) { fill: var(--white); }
:deep(.ruler-label) { font-family: var(--font-num); font-size: 13px; font-weight: 600; fill: var(--accent); text-anchor: middle; }

/* Loading overlay */
.cal-loading {
  position: absolute; inset: 0; z-index: 20;
  background: var(--bg); display: none;
  align-items: center; justify-content: center; flex-direction: column; gap: 16px;
}
.cal-loading.visible { display: flex; }
.cal-loading-spinner {
  width: 40px; height: 40px; border: 3px solid var(--border);
  border-top-color: var(--accent); border-radius: 50%;
  animation: cal-spin 0.8s linear infinite;
}
@keyframes cal-spin { to { transform: rotate(360deg); } }
.cal-loading-text { font-size: 14px; color: var(--text-2); }

/* Scale bar */
.cal-scale-bar {
  position: absolute; bottom: 16px; left: 16px; z-index: 8;
  background: rgba(255,255,255,0.9); border-radius: 8px;
  padding: 6px 14px; box-shadow: var(--shadow-sm);
  display: none; align-items: center; gap: 8px;
  font-size: 12px; font-family: var(--font-num); color: var(--text-2); font-weight: 600;
}
.cal-scale-bar.visible { display: flex; }
.cal-scale-bar-line {
  height: 2px; background: var(--text); border-radius: 1px; position: relative;
}
.cal-scale-bar-line::before, .cal-scale-bar-line::after {
  content: ''; position: absolute; width: 2px; height: 8px;
  background: var(--text); top: -3px; border-radius: 1px;
}
.cal-scale-bar-line::before { left: 0; }
.cal-scale-bar-line::after { right: 0; }

/* Bottom panels */
.cal-bottom-panel {
  position: absolute; bottom: 24px; left: 50%; transform: translateX(-50%);
  background: var(--white); border-radius: var(--radius-lg);
  box-shadow: var(--shadow-panel); padding: 16px 24px;
  display: none; align-items: center; gap: 16px; z-index: 10;
}
.cal-bottom-panel.visible { display: flex; }
.cal-panel-label { font-size: 13px; color: var(--text-2); font-weight: 500; white-space: nowrap; }
.cal-panel-input {
  width: 80px; height: 36px; padding: 0 10px;
  border: 1px solid var(--border); border-radius: var(--radius-sm);
  font-size: 15px; font-family: var(--font-num); font-weight: 600;
  color: var(--text); background: var(--bg); outline: none; text-align: center;
}
.cal-panel-input:focus { border-color: var(--accent); }
.cal-panel-unit { font-size: 14px; color: var(--text-3); margin-left: -6px; }
.cal-panel-result {
  font-size: 13px; font-family: var(--font-num); color: var(--success);
  font-weight: 600; white-space: nowrap;
  padding: 4px 12px; background: var(--success-bg); border-radius: 8px;
}
.cal-divider-v { width: 1px; height: 28px; background: var(--border); }

/* Entry animation */
@keyframes fadeUp {
  from { opacity: 0; transform: translateY(12px); }
  to { opacity: 1; transform: translateY(0); }
}
.animate-in { animation: fadeUp 0.5s var(--ease) both; }
.animate-in:nth-child(2) { animation-delay: 0.05s; }
.animate-in:nth-child(3) { animation-delay: 0.1s; }
</style>

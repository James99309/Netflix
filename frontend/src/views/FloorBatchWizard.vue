<!--
  楼层批量添加向导 (P4) — 5 步 workspace, 全屏接管 Tab
  - Step 1 上传图纸 (批量 PDF, 文件名解析楼层号)
  - Step 2 基准比例尺 + 参考点 anchor
  - Step 3 选框 cropPolygon (同尺寸默认套用)
  - Step 4 上下层水平对齐 (anchor 自动 + x/y 微调)
  - Step 5 整 stack 在地图上 layer_transform 校准
-->
<template>
  <div class="floor-wizard">
    <!-- 顶栏 -->
    <header class="wizard-head">
      <button class="ctrl ctrl-ghost" @click="onCancel">
        <ArrowLeft :size="14" /> 退出
      </button>
      <h2 class="wizard-title">
        <Layers :size="16" />
        添加楼层 <span class="muted">→</span>
        <span class="area-name">{{ area?.name || '' }}</span>
      </h2>
      <div class="step-num muted sm">Step {{ step }} / {{ STEPS.length }}</div>
      <div class="head-buttons">
        <button v-if="step > 1" class="ctrl ctrl-ghost" @click="prevStep">
          上一步
        </button>
        <button v-if="step < STEPS.length" class="ctrl ctrl-primary"
                :disabled="!canNext" @click="nextStep">
          下一步 <ChevronRight :size="13" />
        </button>
        <button v-else class="ctrl ctrl-primary" @click="onFinish">
          <Check :size="13" /> 完成
        </button>
      </div>
    </header>

    <!-- 步骤进度条 -->
    <div class="step-bar">
      <template v-for="(s, i) in STEPS" :key="s.key">
        <div class="step"
             :class="{
               active: step === i + 1,
               done: step > i + 1,
               clickable: step > i + 1,
             }"
             @click="step > i + 1 && goToStep(i + 1)">
          <span class="step-dot">
            <component :is="step > i + 1 ? Check : null" :size="13" v-if="step > i + 1" />
            <template v-else>{{ i + 1 }}</template>
          </span>
          <span class="step-label">{{ s.label }}</span>
        </div>
        <div v-if="i < STEPS.length - 1"
             class="step-sep"
             :class="{ done: step > i + 1 }"></div>
      </template>
    </div>

    <!-- 主工作区 -->
    <div class="wizard-body">
      <!-- ── Step 1: 上传图纸 ── -->
      <div v-if="step === 1" class="step-content step-upload">
        <!-- 标题 + 上传按钮 (一行) -->
        <div class="upload-bar">
          <div class="upload-title-row">
            <span class="upload-title-txt">上传图纸</span>
            <span class="muted sm">
              ({{ uploads.length }} 个 · 成功
              <strong class="t-ok">{{ successCount }}</strong> ·
              处理中 <strong>{{ uploadingCount }}</strong> ·
              失败 <strong class="t-err">{{ failedCount }}</strong>)
            </span>
          </div>
          <div class="upload-actions">
            <input ref="fileInput" type="file"
                   accept=".pdf,.png,.jpg,.jpeg"
                   multiple style="display:none"
                   @change="onFileInput" />
            <button class="ctrl ctrl-primary" @click="$refs.fileInput.click()">
              <Upload :size="13" /> 选择文件
            </button>
          </div>
        </div>

        <!-- 表格 (内部滚动) -->
        <div class="table-card scrollable">
          <table class="data-table">
            <colgroup>
              <col style="width:56px" />
              <col style="width:130px" />
              <col style="width:80px" />
              <col style="width:96px" />
              <col />
              <col style="width:70px" />
              <col style="width:90px" />
              <col style="width:130px" />
            </colgroup>
            <thead>
              <tr>
                <th>序号</th><th>楼层名</th><th>层号</th>
                <th>状态</th><th>文件名</th><th>转换类型</th><th>大小</th><th>操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="!uploads.length">
                <td colspan="8" class="muted center" style="padding:30px">
                  还没添加文件 · 点击右上角 <strong>选择文件</strong>
                </td>
              </tr>
              <tr v-for="(u, i) in pagedUploads" :key="u.uid"
                  :class="{ ok: u.status === 'ok', failed: u.status === 'failed', uploading: u.status === 'uploading' }">
                <td class="mono">{{ (pgPage - 1) * pgSize + i + 1 }}</td>
                <!-- 楼层名 -->
                <td>
                  <input v-if="u.status === 'ok'"
                         v-model="u.name" class="ctrl ctrl-input ctrl-cell"
                         placeholder="楼层名" @blur="renameUpload(u)" />
                  <span v-else class="muted sm">{{ u.parsedName }}</span>
                </td>
                <!-- 层号 -->
                <td>
                  <input v-if="u.status === 'ok'"
                         v-model.number="u.floor_num" type="number"
                         class="ctrl ctrl-input ctrl-cell mono"
                         placeholder="层号" @blur="renameUpload(u)" />
                  <span v-else class="muted sm mono">{{ u.parsedNum ?? '—' }}</span>
                </td>
                <!-- 状态 -->
                <td>
                  <span v-if="u.status === 'uploading'" class="status-tag uploading">
                    <Loader2 :size="12" class="spin" /> 处理中
                  </span>
                  <span v-else-if="u.status === 'ok'" class="status-tag ok">
                    <CheckCircle2 :size="12" /> 成功
                  </span>
                  <span v-else class="status-tag failed" :title="u.error">
                    <XCircle :size="12" /> 失败
                  </span>
                </td>
                <!-- 文件名 -->
                <td class="filename-cell" :title="u.file.name">{{ u.file.name }}</td>
                <!-- 类型 -->
                <td>
                  <span v-if="u.image_type" class="badge-type" :class="u.image_type">
                    {{ u.image_type.toUpperCase() }}
                  </span>
                  <span v-else class="muted sm">—</span>
                </td>
                <!-- 大小 -->
                <td class="mono sm">{{ fmtBytes(u.file.size) }}</td>
                <!-- 操作 -->
                <td>
                  <button v-if="u.status === 'ok'" class="btn-icon" @click="openPreview(u)" title="预览">
                    <Eye :size="14" />
                  </button>
                  <button v-if="u.status === 'failed'" class="btn-icon" @click="retryUpload(u)" title="重试">
                    <RotateCcw :size="14" />
                  </button>
                  <button v-if="u.status === 'ok'" class="btn-icon" @click="triggerReupload(u)" title="更新图纸">
                    <RefreshCw :size="14" />
                  </button>
                  <button class="btn-icon danger" @click="removeUpload(u)" title="删除">
                    <Trash2 :size="14" />
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- 失败原因显示 (在表格下面, 可展开) -->
        <div v-if="failedCount" class="failed-summary">
          <details>
            <summary>展开 {{ failedCount }} 个失败原因</summary>
            <ul>
              <li v-for="u in uploads.filter(x => x.status === 'failed')" :key="u.uid">
                <strong>{{ u.file.name }}</strong>: {{ u.error }}
              </li>
            </ul>
          </details>
        </div>

        <!-- 分页 -->
        <NfPagination class="pg-bar"
                      :total="uploads.length"
                      :page="pgPage"
                      :page-size="pgSize"
                      :page-sizes="[10, 20, 50, 100]"
                      @update:page="pgPage = $event"
                      @update:pageSize="pgSize = $event" />
      </div>

      <!-- ── Step 2: 基准比例尺 + 参考点 ── -->
      <div v-else-if="step === 2" class="step-content step-scale">
        <!-- 楼层选择 -->
        <div class="basis-row">
          <span class="muted sm">基准楼层 (在此设置比例尺与参考点, 其它楼层将以此对齐):</span>
          <div class="floor-chips">
            <button v-for="f in floorsSorted" :key="f.id"
                    class="floor-chip"
                    :class="{ active: basisFloorId === f.id }"
                    @click="setBasis(f.id)">
              <Star v-if="basisFloorId === f.id" :size="11" />
              {{ f.name }}
              <span v-if="f.floor_num != null" class="muted sm mono">({{ f.floor_num }})</span>
            </button>
          </div>
        </div>

        <!-- 主区域: 图纸 + 工具 -->
        <div class="scale-workspace">
          <!-- SVG 视口 -->
          <div ref="scaleViewerEl" class="scale-viewer"
               :class="{ 'mode-scale': scaleMode === 'scale', 'mode-anchor': scaleMode === 'anchor' }"
               @wheel.prevent="onScaleWheel"
               @mousedown="onStageDown"
               @mousemove="onStageMove"
               @mouseup="onStageUp"
               @mouseleave="onStageUp">
            <div class="scale-stage" :style="stageStyle">
              <svg v-if="scaleImgUrl"
                   :width="imgNatW" :height="imgNatH"
                   class="scale-svg"
                   @click="onSvgClick"
                   @mousemove="onSvgMouseMove">
                <image :href="scaleImgUrl" :width="imgNatW" :height="imgNatH" />
                <!-- 比例尺线 -->
                <g v-if="scaleP1">
                  <line :x1="scaleP1.x" :y1="scaleP1.y"
                        :x2="(scaleP2 || hoverPt || scaleP1).x"
                        :y2="(scaleP2 || hoverPt || scaleP1).y"
                        stroke="#ef4444" :stroke-width="3 / stageScale"
                        :stroke-dasharray="!scaleP2 ? `${6 / stageScale},${4 / stageScale}` : 'none'" />
                  <circle :cx="scaleP1.x" :cy="scaleP1.y" :r="6 / stageScale" fill="#ef4444" />
                  <circle v-if="scaleP2" :cx="scaleP2.x" :cy="scaleP2.y" :r="6 / stageScale" fill="#ef4444" />
                  <text v-if="scaleP2 && pixelsPerMeter"
                        :x="(scaleP1.x + scaleP2.x) / 2"
                        :y="(scaleP1.y + scaleP2.y) / 2 - 10 / stageScale"
                        fill="#ef4444"
                        :font-size="14 / stageScale"
                        font-weight="700"
                        text-anchor="middle"
                        :stroke="'white'" :stroke-width="3 / stageScale" paint-order="stroke">
                    {{ scaleMetersInput }}m
                  </text>
                </g>
                <!-- 参考点 -->
                <g v-if="anchorPoint">
                  <circle :cx="anchorPoint.x" :cy="anchorPoint.y" :r="14 / stageScale"
                          fill="rgba(34,197,94,0.25)" stroke="#16a34a" :stroke-width="2 / stageScale" />
                  <circle :cx="anchorPoint.x" :cy="anchorPoint.y" :r="3 / stageScale" fill="#16a34a" />
                  <line :x1="anchorPoint.x - 20 / stageScale" :y1="anchorPoint.y"
                        :x2="anchorPoint.x + 20 / stageScale" :y2="anchorPoint.y"
                        stroke="#16a34a" :stroke-width="1 / stageScale" />
                  <line :x1="anchorPoint.x" :y1="anchorPoint.y - 20 / stageScale"
                        :x2="anchorPoint.x" :y2="anchorPoint.y + 20 / stageScale"
                        stroke="#16a34a" :stroke-width="1 / stageScale" />
                </g>
              </svg>
            </div>
            <div v-if="loadingImg" class="img-overlay muted">加载图纸中...</div>
            <!-- 视口工具按钮 (右下) -->
            <div class="viewer-actions">
              <button class="btn-icon" @click="zoomScale(1.25)" title="放大"><Plus :size="14" /></button>
              <button class="btn-icon" @click="zoomScale(1 / 1.25)" title="缩小"><Minus :size="14" /></button>
              <button class="btn-icon" @click="fitToView" title="适应窗口"><Maximize2 :size="14" /></button>
              <span class="zoom-pct mono sm">{{ Math.round(stageScale * 100) }}%</span>
            </div>
          </div>

          <!-- 工具侧栏 -->
          <aside class="scale-tools">
            <div class="tool-group">
              <h4>工具</h4>
              <button class="tool-btn"
                      :class="{ active: scaleMode === 'scale' }"
                      @click="setScaleMode('scale')">
                <Ruler :size="14" />
                <span>
                  <strong>比例尺</strong>
                  <span class="muted sm">点 2 个点画一条已知距离的线</span>
                </span>
              </button>
              <button class="tool-btn"
                      :class="{ active: scaleMode === 'anchor' }"
                      @click="setScaleMode('anchor')">
                <MapPin :size="14" />
                <span>
                  <strong>参考点</strong>
                  <span class="muted sm">点击对齐用的固定锚点 (电梯井等)</span>
                </span>
              </button>
            </div>

            <div v-if="scaleP1 && scaleP2" class="tool-group">
              <h4>实际距离</h4>
              <div class="meters-row">
                <input ref="metersInputRef" type="number" min="0" step="0.01"
                       class="ctrl ctrl-input" v-model="scaleMetersInput"
                       placeholder="米" @keyup.enter="metersInputRef?.blur()" />
                <span class="muted sm">米</span>
              </div>
              <div v-if="scaleLinePixels" class="muted sm mono">
                像素长度: {{ scaleLinePixels.toFixed(1) }} px
              </div>
            </div>

            <div class="tool-group">
              <h4>当前数据</h4>
              <div class="data-row">
                <span class="muted sm">比例尺</span>
                <strong v-if="pixelsPerMeter" class="mono t-ok">{{ pixelsPerMeter.toFixed(2) }} px/m</strong>
                <span v-else class="muted">未设置</span>
              </div>
              <div class="data-row">
                <span class="muted sm">参考点</span>
                <strong v-if="anchorPoint" class="mono t-ok">
                  ({{ Math.round(anchorPoint.x) }}, {{ Math.round(anchorPoint.y) }})
                </strong>
                <span v-else class="muted">未设置</span>
              </div>
            </div>

            <div class="tool-group">
              <button v-if="scaleP1 || anchorPoint"
                      class="ctrl ctrl-ghost" @click="clearAnnotations">
                <RotateCcw :size="13" /> 清空全部标注
              </button>
              <button v-if="scaleP1 || scaleP2"
                      class="ctrl ctrl-ghost" @click="clearScale">
                <RotateCcw :size="13" /> 仅清空比例尺
              </button>
              <button v-if="anchorPoint"
                      class="ctrl ctrl-ghost" @click="clearAnchor">
                <RotateCcw :size="13" /> 仅清空参考点
              </button>
            </div>
          </aside>
        </div>
      </div>

      <!-- ── Step 3: 选框 (P4.4 实现) ── -->
      <div v-else-if="step === 3" class="step-content">
        <div class="ph muted center" style="padding:80px">
          <Crop :size="40" />
          <p>Step 3 选框 cropPolygon — 待 P4.4 实现</p>
        </div>
      </div>

      <!-- ── Step 4: 上下层对齐 (P4.5 实现) ── -->
      <div v-else-if="step === 4" class="step-content">
        <div class="ph muted center" style="padding:80px">
          <ArrowDownUp :size="40" />
          <p>Step 4 上下层水平对齐 — 待 P4.5 实现</p>
        </div>
      </div>

      <!-- ── Step 5: 地图位置 (P4.6 实现) ── -->
      <div v-else-if="step === 5" class="step-content">
        <div class="ph muted center" style="padding:80px">
          <MapPin :size="40" />
          <p>Step 5 地图位置校准 — 待 P4.6 实现</p>
        </div>
      </div>
    </div>

    <!-- 底栏 (仅状态信息, 按钮已迁移到顶栏) -->
    <footer class="wizard-foot">
      <div class="foot-info muted sm">
        <template v-if="floors.length">
          已添加 {{ floors.length }} 个楼层
        </template>
        <template v-else>
          请先在 Step 1 上传图纸
        </template>
      </div>
    </footer>

    <!-- 图纸预览弹窗 (支持滚轮缩放 + 拖拽平移) -->
    <div v-if="previewVisible" class="preview-modal" @click.self="closePreview">
      <div class="preview-box">
        <header class="preview-head">
          <div class="preview-title">
            <span>{{ previewU?.name || '' }}</span>
            <span v-if="previewU?.image_type" class="badge-type" :class="previewU.image_type">
              {{ previewU.image_type.toUpperCase() }}
            </span>
            <span class="muted sm mono">缩放 {{ Math.round(previewScale * 100) }}%</span>
          </div>
          <div class="preview-controls">
            <button class="btn-icon" @click="previewZoom(1 / 1.25)" title="缩小">
              <Minus :size="14" />
            </button>
            <button class="btn-icon" @click="previewZoom(1.25)" title="放大">
              <Plus :size="14" />
            </button>
            <button class="btn-icon" @click="previewReset" title="复位">
              <Maximize2 :size="14" />
            </button>
            <button class="btn-icon" @click="closePreview" title="关闭 (Esc)">
              <X :size="14" />
            </button>
          </div>
        </header>
        <div class="preview-canvas"
             @wheel.prevent="onPreviewWheel"
             @mousedown="onPreviewDown"
             @mousemove="onPreviewMove"
             @mouseup="onPreviewUp"
             @mouseleave="onPreviewUp">
          <img v-if="previewUrl" :src="previewUrl"
               :style="previewImgStyle" draggable="false" />
          <div v-else class="muted preview-loading">加载图纸中...</div>
        </div>
        <footer class="preview-foot muted sm">
          滚轮缩放 · 拖动平移 · Esc 关闭
        </footer>
      </div>
    </div>

    <NfToast v-model:visible="toast.visible" :message="toast.msg" :type="toast.type" />
  </div>
</template>

<script setup>
import { ref, reactive, computed, watch, onMounted, onUnmounted, nextTick } from 'vue'
import {
  ArrowLeft, Layers, Check, ChevronRight,
  Upload, Ruler, Crop, ArrowDownUp, MapPin,
  CheckCircle2, XCircle, Loader2, RotateCcw, X,
  RefreshCw, Trash2,
  Eye, Plus, Minus, Maximize2, Star,
} from 'lucide-vue-next'
import { api } from '../api'
import NfToast from '../components/NfToast.vue'
import NfPagination from '../components/NfPagination.vue'

const props = defineProps({
  area: { type: Object, required: true },     // { id, name, ... }
  // 主地图 instance, Step 5 需要; 其它 step 用各自的 canvas
  map: { type: Object, default: null },
})
const emit = defineEmits(['done', 'cancel'])

const STEPS = [
  { key: 'upload',   label: '上传图纸' },
  { key: 'scale',    label: '基准比例 + 参考点' },
  { key: 'crop',     label: '选框' },
  { key: 'align',    label: '上下层对齐' },
  { key: 'position', label: '地图位置' },
]

const step = ref(1)
const floors = ref([])  // 已上传成功的楼层数据 [{id, name, floor_num, image_path, ...}, ...]

// ── Step 1 状态 ──
const uploads = ref([])     // [{ uid, file, status: 'uploading'|'ok'|'failed', error, parsedName, parsedNum, id, name, floor_num, image_type }]
let _uidSeq = 0
const fileInput = ref(null)
const pgPage = ref(1)
const pgSize = ref(10)

const successCount = computed(() => uploads.value.filter(u => u.status === 'ok').length)
const failedCount = computed(() => uploads.value.filter(u => u.status === 'failed').length)
const uploadingCount = computed(() => uploads.value.filter(u => u.status === 'uploading').length)

// 按 floor_num 升序; 没有 floor_num 的项放到末尾. 允许重复值.
const sortedUploads = computed(() => {
  return uploads.value.slice().sort((a, b) => {
    const an = a.floor_num
    const bn = b.floor_num
    if (an == null && bn == null) return a.uid - b.uid
    if (an == null) return 1
    if (bn == null) return -1
    return an - bn || a.uid - b.uid
  })
})
const pagedUploads = computed(() => {
  const s = (pgPage.value - 1) * pgSize.value
  return sortedUploads.value.slice(s, s + pgSize.value)
})
watch(pgSize, () => { pgPage.value = 1 })
// uploads 数量变化时, 如果当前页超出 → 回到最后一页
watch(() => uploads.value.length, (n) => {
  const totalPages = Math.max(1, Math.ceil(n / pgSize.value))
  if (pgPage.value > totalPages) pgPage.value = totalPages
})
const toast = reactive({ visible: false, msg: '', type: 'success' })
function showToast(msg, type = 'success') {
  toast.msg = msg; toast.type = type; toast.visible = true
}

// 下一步是否可用 (各 step 的前置条件)
const canNext = computed(() => {
  if (step.value === 1) return successCount.value > 0
  if (step.value === 2) return pixelsPerMeter.value != null && anchorPoint.value != null
  if (step.value === 3) return true   // 占位, P4.4
  if (step.value === 4) return true   // 占位, P4.5
  return false
})

// ── Step 1: 上传 ──
function fmtBytes(n) {
  if (!n) return '—'
  const u = ['B', 'KB', 'MB', 'GB']
  let i = 0
  while (n >= 1024 && i < u.length - 1) { n /= 1024; i++ }
  return `${n.toFixed(n >= 10 ? 0 : 1)} ${u[i]}`
}

// 从文件名解析楼层名 + floor_num: "1F.pdf" / "B1.pdf" / "F12.pdf" / "basement-1.pdf" / "L3.pdf"
function parseFilename(name) {
  const stem = name.replace(/\.[^.]+$/, '').trim()
  // 试模式 (按优先级):
  // 1. F12 / 12F / L12 / 12L  (上层)
  // 2. B1 / -1F (地下)
  // 3. G / GF / G/F (一层)
  // 4. 纯数字 12 → 12F
  let m
  m = stem.match(/^(?:F|L)(\d+)$/i)
  if (m) return { name: `${m[1]}F`, num: parseInt(m[1]) }
  m = stem.match(/^(\d+)(?:F|L)$/i)
  if (m) return { name: `${m[1]}F`, num: parseInt(m[1]) }
  m = stem.match(/^B(\d+)$/i)
  if (m) return { name: `B${m[1]}`, num: -parseInt(m[1]) }
  m = stem.match(/^-(\d+)F?$/i)
  if (m) return { name: `B${m[1]}`, num: -parseInt(m[1]) }
  if (/^G(F)?$/i.test(stem)) return { name: '1F', num: 1 }
  m = stem.match(/^\d+$/)
  if (m) return { name: `${stem}F`, num: parseInt(stem) }
  // 兜底: 用 stem 作楼层名, 不解析号
  return { name: stem, num: null }
}

function onFileInput(e) {
  const files = Array.from(e.target.files || [])
  e.target.value = ''  // 允许同名文件再次选择
  addFiles(files)
}
function addFiles(files) {
  for (const f of files) {
    const ext = f.name.split('.').pop().toLowerCase()
    if (!['pdf', 'png', 'jpg', 'jpeg'].includes(ext)) {
      showToast(`跳过不支持的格式: ${f.name}`, 'error')
      continue
    }
    const parsed = parseFilename(f.name)
    const u = reactive({
      uid: ++_uidSeq,
      file: f,
      status: 'uploading',
      error: '',
      parsedName: parsed.name,
      parsedNum: parsed.num,
      id: null,
      name: parsed.name,
      floor_num: parsed.num,
      image_type: null,
    })
    uploads.value.push(u)
    doUpload(u)
  }
}

async function doUpload(u) {
  u.status = 'uploading'
  u.error = ''
  const fd = new FormData()
  fd.append('image', u.file)
  fd.append('name', u.name || u.parsedName)
  if (u.floor_num != null && u.floor_num !== '') fd.append('floor_num', String(u.floor_num))
  try {
    const created = await api.upload(`/api/areas/${props.area.id}/floors`, fd)
    u.status = 'ok'
    u.id = created.id
    u.name = created.name
    u.floor_num = created.floor_num
    u.image_type = created.image_type
    // 同步加入 floors 集合
    if (!floors.value.find(f => f.id === created.id)) floors.value.push(created)
  } catch (e) {
    u.status = 'failed'
    u.error = e.message || '上传失败'
  }
}

function retryUpload(u) { doUpload(u) }

// 已成功上传的楼层 → 选新文件覆盖原图纸 (PUT /api/floors/:id/image)
function triggerReupload(u) {
  if (u.status !== 'ok' || !u.id) return
  const fi = document.createElement('input')
  fi.type = 'file'
  fi.accept = '.pdf,.png,.jpg,.jpeg'
  fi.onchange = async (e) => {
    const f = e.target.files?.[0]
    if (!f) return
    u.status = 'uploading'
    u.error = ''
    const fd = new FormData()
    fd.append('image', f)
    try {
      const updated = await api.uploadPut(`/api/floors/${u.id}/image`, fd)
      u.file = f
      u.image_type = updated.image_type
      u.status = 'ok'
      const idx = floors.value.findIndex(f2 => f2.id === u.id)
      if (idx >= 0) floors.value[idx] = updated
      showToast('图纸已更新', 'success')
    } catch (err) {
      u.status = 'failed'
      u.error = err.message || '更新失败'
    }
  }
  fi.click()
}

async function removeUpload(u) {
  // 已上传成功 → 调 DELETE
  if (u.status === 'ok' && u.id) {
    try {
      await api.delete(`/api/floors/${u.id}`)
      floors.value = floors.value.filter(f => f.id !== u.id)
    } catch (e) {
      showToast(e.message || '删除失败', 'error')
      return
    }
  }
  uploads.value = uploads.value.filter(x => x.uid !== u.uid)
}

async function renameUpload(u) {
  if (u.status !== 'ok' || !u.id) return
  const body = {}
  if (u.name) body.name = u.name
  if (u.floor_num !== '' && u.floor_num != null) body.floor_num = parseInt(u.floor_num)
  try {
    const updated = await api.put(`/api/floors/${u.id}`, body)
    const idx = floors.value.findIndex(f => f.id === u.id)
    if (idx >= 0) floors.value[idx] = updated
  } catch (e) {
    showToast('改名失败: ' + (e.message || ''), 'error')
  }
}

// ── Step 2: 基准比例尺 + 参考点 ──
const basisFloorId = ref(null)
const scaleImgUrl = ref('')
const imgNatW = ref(1000)
const imgNatH = ref(1000)
const loadingImg = ref(false)
const scaleViewerEl = ref(null)
const metersInputRef = ref(null)

// SVG 视口的 zoom/pan
const stageScale = ref(1)
const stageTx = ref(0)
const stageTy = ref(0)
const stageStyle = computed(() => ({
  transform: `translate(${stageTx.value}px, ${stageTy.value}px) scale(${stageScale.value})`,
  transformOrigin: 'top left',
}))

// 比例尺 / 参考点 标注
const scaleMode = ref('idle')   // 'idle' | 'scale' | 'anchor'
const scaleP1 = ref(null)
const scaleP2 = ref(null)
const hoverPt = ref(null)
const scaleMetersInput = ref('')
const anchorPoint = ref(null)

const floorsSorted = computed(() => {
  return uploads.value
    .filter(u => u.status === 'ok')
    .slice()
    .sort((a, b) => {
      if (a.floor_num == null && b.floor_num == null) return a.uid - b.uid
      if (a.floor_num == null) return 1
      if (b.floor_num == null) return -1
      return a.floor_num - b.floor_num
    })
})

const scaleLinePixels = computed(() => {
  if (!scaleP1.value || !scaleP2.value) return null
  const dx = scaleP2.value.x - scaleP1.value.x
  const dy = scaleP2.value.y - scaleP1.value.y
  return Math.sqrt(dx * dx + dy * dy)
})
const pixelsPerMeter = computed(() => {
  const px = scaleLinePixels.value
  const m = Number(scaleMetersInput.value)
  if (!px || !m || m <= 0) return null
  return px / m
})

// 进入 Step 2 时初始化
watch(step, async (n) => {
  if (n === 2) {
    if (!basisFloorId.value && floorsSorted.value.length) {
      // 默认选第 1 个 (排序后最低层)
      basisFloorId.value = floorsSorted.value[0].id
    }
    if (basisFloorId.value) await loadBasisImage()
  } else {
    // 离开 Step 2: 不释放 url, 用户回来还要看
  }
})

async function loadBasisImage() {
  if (!basisFloorId.value) return
  loadingImg.value = true
  try {
    const token = localStorage.getItem('netflex_token')
    const resp = await fetch(`/api/floors/${basisFloorId.value}/image`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {}
    })
    if (!resp.ok) throw new Error('加载图纸失败')
    const blob = await resp.blob()
    if (scaleImgUrl.value) URL.revokeObjectURL(scaleImgUrl.value)
    scaleImgUrl.value = URL.createObjectURL(blob)
    // 取自然尺寸
    const img = new Image()
    await new Promise((res, rej) => {
      img.onload = res; img.onerror = rej; img.src = scaleImgUrl.value
    })
    imgNatW.value = img.naturalWidth || 1000
    imgNatH.value = img.naturalHeight || 1000
    await nextTick()
    fitToView()
  } catch (e) {
    showToast(e.message || '加载图纸失败', 'error')
  } finally {
    loadingImg.value = false
  }
}

function fitToView() {
  if (!scaleViewerEl.value) return
  const rect = scaleViewerEl.value.getBoundingClientRect()
  if (!rect.width || !rect.height) return
  const sx = rect.width / imgNatW.value
  const sy = rect.height / imgNatH.value
  const s = Math.min(sx, sy) * 0.92
  stageScale.value = s
  stageTx.value = (rect.width - imgNatW.value * s) / 2
  stageTy.value = (rect.height - imgNatH.value * s) / 2
}

function setBasis(id) {
  if (basisFloorId.value === id) return
  if (scaleP1.value || anchorPoint.value) {
    showToast('切换基准已清空之前的标注', 'info')
    clearAnnotations()
  }
  basisFloorId.value = id
  loadBasisImage()
}

function setScaleMode(m) {
  scaleMode.value = scaleMode.value === m ? 'idle' : m
}

function clearAnnotations() {
  scaleP1.value = null; scaleP2.value = null
  scaleMetersInput.value = ''
  anchorPoint.value = null
  scaleMode.value = 'idle'
}
function clearScale() {
  scaleP1.value = null; scaleP2.value = null
  scaleMetersInput.value = ''
}
function clearAnchor() { anchorPoint.value = null }

// SVG 点击 → 取图纸像素坐标
function svgPointFromEvent(e) {
  const svg = e.currentTarget
  const pt = svg.createSVGPoint()
  pt.x = e.clientX; pt.y = e.clientY
  return pt.matrixTransform(svg.getScreenCTM().inverse())
}

function onSvgClick(e) {
  if (scaleMode.value === 'idle') return
  if (_panMoved) { _panMoved = false; return }   // 拖动结束的 click 不计数
  const p = svgPointFromEvent(e)
  if (scaleMode.value === 'scale') {
    if (!scaleP1.value) {
      scaleP1.value = { x: p.x, y: p.y }
    } else if (!scaleP2.value) {
      scaleP2.value = { x: p.x, y: p.y }
      hoverPt.value = null
      nextTick(() => metersInputRef.value?.focus())
    } else {
      // 已有线 → 重画
      scaleP1.value = { x: p.x, y: p.y }
      scaleP2.value = null
      scaleMetersInput.value = ''
    }
  } else if (scaleMode.value === 'anchor') {
    anchorPoint.value = { x: p.x, y: p.y }
    scaleMode.value = 'idle'
  }
}

function onSvgMouseMove(e) {
  if (scaleMode.value === 'scale' && scaleP1.value && !scaleP2.value) {
    const p = svgPointFromEvent(e)
    hoverPt.value = { x: p.x, y: p.y }
  }
}

// 视口缩放 (鼠标位置为锚)
function zoomScale(factor) {
  if (!scaleViewerEl.value) return
  const rect = scaleViewerEl.value.getBoundingClientRect()
  const cx = rect.width / 2, cy = rect.height / 2
  zoomAt(factor, cx, cy)
}
function zoomAt(factor, cx, cy) {
  const ns = Math.max(0.05, Math.min(40, stageScale.value * factor))
  const ratio = ns / stageScale.value
  stageTx.value = cx - (cx - stageTx.value) * ratio
  stageTy.value = cy - (cy - stageTy.value) * ratio
  stageScale.value = ns
}
function onScaleWheel(e) {
  if (!scaleViewerEl.value) return
  const rect = scaleViewerEl.value.getBoundingClientRect()
  const cx = e.clientX - rect.left
  const cy = e.clientY - rect.top
  zoomAt(e.deltaY < 0 ? 1.15 : 1 / 1.15, cx, cy)
}

// 视口拖动平移 (在 idle 模式 OR 鼠标中键 OR 按住 Space — 这里简单用空模式拖)
let _panStart3 = null
let _panMoved = false
function onStageDown(e) {
  // 只在 idle 模式接受拖动 (避免与点击冲突)
  if (scaleMode.value !== 'idle') return
  _panStart3 = { x: e.clientX - stageTx.value, y: e.clientY - stageTy.value }
  _panMoved = false
}
function onStageMove(e) {
  if (!_panStart3) return
  const nx = e.clientX - _panStart3.x
  const ny = e.clientY - _panStart3.y
  if (Math.abs(nx - stageTx.value) > 1 || Math.abs(ny - stageTy.value) > 1) {
    _panMoved = true
  }
  stageTx.value = nx; stageTy.value = ny
}
function onStageUp() { _panStart3 = null }

// 切换 step 离开时, 如果是 ok 状态 → PUT 保存到基准 floor
async function persistBasisData() {
  if (!basisFloorId.value || !pixelsPerMeter.value || !anchorPoint.value) return
  try {
    await api.put(`/api/floors/${basisFloorId.value}`, {
      scale: pixelsPerMeter.value,
      rulerData: {
        p1: scaleP1.value, p2: scaleP2.value,
        meters: Number(scaleMetersInput.value),
      },
      align_anchor: anchorPoint.value,
    })
  } catch (e) {
    showToast('保存基准数据失败: ' + (e.message || ''), 'error')
    throw e
  }
}

// ── Step 1 校验 (查重 + 查缺) ──
function validateStep1() {
  const oks = uploads.value.filter(u => u.status === 'ok')
  if (oks.length === 0) {
    showToast('请先成功上传至少一个图纸', 'error')
    return false
  }

  const missingName = []
  const missingNum = []
  const nameMap = new Map()    // name → [u, ...]
  const numMap = new Map()     // floor_num → [u, ...]

  for (const u of oks) {
    const nm = (u.name == null) ? '' : String(u.name).trim()
    const fn = (u.floor_num === '' || u.floor_num == null) ? null : Number(u.floor_num)

    if (!nm) {
      missingName.push(u.file?.name || `#${u.uid}`)
    } else {
      if (!nameMap.has(nm)) nameMap.set(nm, [])
      nameMap.get(nm).push(u)
    }
    if (fn == null || Number.isNaN(fn)) {
      missingNum.push(nm || u.file?.name || `#${u.uid}`)
    } else {
      if (!numMap.has(fn)) numMap.set(fn, [])
      numMap.get(fn).push(u)
    }
  }

  const errs = []
  if (missingName.length) errs.push(`缺楼层名: ${missingName.slice(0, 5).join('、')}${missingName.length > 5 ? ' 等' : ''}`)
  if (missingNum.length)  errs.push(`缺层号: ${missingNum.slice(0, 5).join('、')}${missingNum.length > 5 ? ' 等' : ''}`)
  for (const [k, arr] of nameMap) {
    if (arr.length > 1) errs.push(`楼层名重复 "${k}" (${arr.length} 处)`)
  }
  for (const [k, arr] of numMap) {
    if (arr.length > 1) errs.push(`层号重复 ${k} (${arr.length} 处)`)
  }

  if (errs.length) {
    showToast(errs.join('；'), 'error')
    return false
  }
  return true
}

// ── Step 切换 ──
async function nextStep() {
  if (!canNext.value) return
  if (step.value === 1 && !validateStep1()) return
  if (step.value === 2) {
    try { await persistBasisData() } catch { return }
  }
  if (step.value < STEPS.length) step.value += 1
}
function prevStep() { if (step.value > 1) step.value -= 1 }
function goToStep(target) {
  if (target < step.value) step.value = target
}

// ── 预览弹窗 (滚轮缩放 + 拖动平移) ──
const previewVisible = ref(false)
const previewU = ref(null)
const previewUrl = ref('')
const previewScale = ref(1)
const previewTx = ref(0)
const previewTy = ref(0)
let _panStart = null

const previewImgStyle = computed(() => ({
  position: 'absolute',
  left: '50%',
  top: '50%',
  maxWidth: 'none',
  maxHeight: 'none',
  transformOrigin: 'center center',
  transform: `translate(calc(-50% + ${previewTx.value}px), calc(-50% + ${previewTy.value}px)) scale(${previewScale.value})`,
  userSelect: 'none',
  pointerEvents: 'none',
}))

async function openPreview(u) {
  if (u.status !== 'ok' || !u.id) return
  previewU.value = u
  previewScale.value = 1
  previewTx.value = 0
  previewTy.value = 0
  previewVisible.value = true
  // 用 fetch 带 Bearer 拉, 转 blob URL (满足后端 auth)
  try {
    const token = localStorage.getItem('netflex_token')
    const resp = await fetch(`/api/floors/${u.id}/image`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {}
    })
    if (!resp.ok) throw new Error('加载图纸失败')
    const blob = await resp.blob()
    if (previewUrl.value) URL.revokeObjectURL(previewUrl.value)
    previewUrl.value = URL.createObjectURL(blob)
  } catch (e) {
    showToast(e.message || '预览失败', 'error')
    closePreview()
  }
}

function closePreview() {
  previewVisible.value = false
  previewU.value = null
  if (previewUrl.value) {
    URL.revokeObjectURL(previewUrl.value)
    previewUrl.value = ''
  }
}

function previewZoom(factor) {
  previewScale.value = Math.max(0.1, Math.min(20, previewScale.value * factor))
}

function previewReset() {
  previewScale.value = 1
  previewTx.value = 0
  previewTy.value = 0
}

function onPreviewWheel(e) {
  const factor = e.deltaY < 0 ? 1.1 : 1 / 1.1
  previewZoom(factor)
}
function onPreviewDown(e) {
  _panStart = { x: e.clientX - previewTx.value, y: e.clientY - previewTy.value }
}
function onPreviewMove(e) {
  if (!_panStart) return
  previewTx.value = e.clientX - _panStart.x
  previewTy.value = e.clientY - _panStart.y
}
function onPreviewUp() { _panStart = null }

function _onKeyDown(e) {
  if (e.key === 'Escape' && previewVisible.value) closePreview()
}
onMounted(() => window.addEventListener('keydown', _onKeyDown))
onUnmounted(() => {
  window.removeEventListener('keydown', _onKeyDown)
  if (previewUrl.value) URL.revokeObjectURL(previewUrl.value)
})

// ── 退出 / 完成 ──
function onCancel() {
  if (floors.value.length) {
    if (!confirm(`已添加 ${floors.value.length} 个楼层. 退出会保留它们 (但可能未完成全部配置). 确定退出?`)) return
  }
  emit('cancel')
}
function onFinish() {
  emit('done', floors.value)
}
</script>

<style scoped>
.floor-wizard {
  display: flex; flex-direction: column;
  flex: 1; min-height: 0;
  background: var(--white);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
  overflow: hidden;
}

/* 顶栏 */
.wizard-head {
  display: flex; align-items: center; gap: 16px;
  padding: 10px 20px;
  border-bottom: 1px solid var(--border-light);
  background: var(--surface);
  flex-shrink: 0;
  height: 52px;
}
.wizard-title {
  display: flex; align-items: center; gap: 8px;
  font-size: 15px; font-weight: 600;
  flex: 1; min-width: 0;
}
.area-name { color: var(--accent); }
.step-num { font-family: var(--font-num); }

.head-buttons {
  display: flex; gap: 8px; align-items: center;
  flex-shrink: 0;
}
.head-buttons .ctrl {
  display: inline-flex; align-items: center; gap: 4px;
}

/* 进度条 */
.step-bar {
  display: flex; align-items: center;
  padding: 14px 24px;
  background: var(--surface);
  border-bottom: 1px solid var(--border-light);
  flex-shrink: 0;
}
.step {
  display: flex; align-items: center; gap: 6px;
  color: var(--text-3); font-size: 12px;
  padding: 2px 4px; border-radius: 3px;
  user-select: none;
  white-space: nowrap;
}
.step.clickable { cursor: pointer; }
.step.clickable:hover { background: rgba(34, 197, 94, 0.10); }
.step-dot {
  width: 22px; height: 22px;
  display: inline-flex; align-items: center; justify-content: center;
  border-radius: 50%;
  background: var(--border-light); color: var(--text-3);
  font-weight: 600; font-size: 11px;
  font-family: var(--font-num);
}
.step.active .step-dot { background: var(--accent); color: white; }
.step.done .step-dot { background: #16a34a; color: white; }
.step.active .step-label { color: var(--accent); font-weight: 500; }
.step.done .step-label { color: #16a34a; }
.step-sep {
  flex: 1; height: 1px;
  background: var(--border-light);
  margin: 0 10px;
  max-width: 60px;
}
.step-sep.done { background: #16a34a; }

/* 主工作区 (步骤内容) */
.wizard-body {
  flex: 1; min-height: 0;
  overflow: auto;
  background: var(--white);
}
.step-content {
  height: 100%;
  display: flex; flex-direction: column;
  padding: 16px 24px;
}
.ph {
  flex: 1;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  gap: 12px; color: var(--text-3);
}

/* 底栏 */
.wizard-foot {
  display: flex; justify-content: space-between; align-items: center;
  padding: 10px 20px;
  border-top: 1px solid var(--border-light);
  background: var(--surface);
  flex-shrink: 0;
  height: 52px;
}
/* ── Step 1 上传 ── */
.step-upload {
  display: flex; flex-direction: column;
  flex: 1; min-height: 0;
}
.upload-bar {
  display: flex; align-items: center; gap: 16px;
  margin-bottom: 12px;
  flex-shrink: 0;
}
.upload-title-row {
  display: flex; align-items: baseline; gap: 8px;
  flex: 1; min-width: 0;
}
.upload-title-txt { font-size: 14px; font-weight: 600; color: var(--text); }
.t-ok { color: #16a34a; }
.t-err { color: var(--danger); }
.upload-actions { display: flex; gap: 8px; flex-shrink: 0; }
.upload-actions .ctrl { display: inline-flex; align-items: center; gap: 4px; }

.spin { animation: spin 1s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

/* 表格 */
.table-card {
  background: var(--white); border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
  flex: 1; min-height: 0;
  overflow: auto;
}
.data-table { width: 100%; border-collapse: collapse; table-layout: fixed; }
.data-table th, .data-table td {
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  padding: 8px 12px; text-align: left; font-size: 13px;
  border-bottom: 1px solid var(--border-light);
}
.data-table thead th {
  position: sticky; top: 0; z-index: 1;
  font-size: 12px; font-weight: 500; color: var(--text-3);
  background: var(--surface);
}
.data-table tbody tr.ok { background: rgba(34, 197, 94, 0.04); }
.data-table tbody tr.failed { background: rgba(239, 68, 68, 0.05); }
.data-table tbody tr.uploading { background: rgba(59, 130, 246, 0.04); }
.data-table tbody tr:hover td { background: rgba(0,0,0,0.025); }
.mono { font-family: var(--font-num); }
.filename-cell {
  font-family: var(--font-num);
  color: var(--text-2);
}

.ctrl-cell {
  height: 28px; padding: 2px 8px; font-size: 12px;
  width: 100%;
}

/* 状态 tag */
.status-tag {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 2px 8px; font-size: 11px; font-weight: 500;
  border-radius: 10px;
}
.status-tag.uploading { background: rgba(59, 130, 246, 0.15); color: var(--accent); }
.status-tag.ok { background: rgba(34, 197, 94, 0.15); color: #16a34a; }
.status-tag.failed { background: var(--danger-bg); color: var(--danger); }

/* 类型 badge */
.badge-type {
  display: inline-block;
  padding: 1px 7px; font-size: 10px; font-weight: 600;
  border-radius: 3px; font-family: var(--font-num);
}
.badge-type.svg { background: rgba(34, 197, 94, 0.15); color: #16a34a; }
.badge-type.png { background: rgba(148, 163, 184, 0.18); color: var(--text-3); }

/* 操作按钮 */
.btn-icon {
  width: 28px; height: 28px; border: none; background: transparent;
  color: var(--text-3); cursor: pointer; border-radius: var(--radius-sm);
  display: inline-flex; align-items: center; justify-content: center;
}
.btn-icon:hover { background: var(--surface); color: var(--text); }
.btn-icon.danger:hover { background: var(--danger-bg); color: var(--danger); }

/* 失败摘要 */
.failed-summary {
  margin-top: 8px;
  padding: 8px 12px;
  background: var(--danger-bg);
  border-radius: var(--radius-sm);
  font-size: 12px;
  flex-shrink: 0;
}
.failed-summary summary { cursor: pointer; color: var(--danger); font-weight: 500; }
.failed-summary ul { margin: 8px 0 0; padding-left: 20px; }
.failed-summary li { margin-bottom: 4px; color: var(--text-2); }

/* 分页吸底 */
.pg-bar {
  flex-shrink: 0;
  border-top: 1px solid var(--border-light);
  padding: 8px 0 4px;
  margin-top: 8px;
}

.muted { color: var(--text-3); }
.sm { font-size: 11px; }
.center { text-align: center; }

/* ── Step 2 比例尺 + 参考点 ── */
.step-scale {
  display: flex; flex-direction: column;
  flex: 1; min-height: 0;
  padding: 12px 20px;
}
.basis-row {
  display: flex; align-items: center; gap: 12px;
  margin-bottom: 10px; flex-shrink: 0;
  flex-wrap: wrap;
}
.floor-chips { display: flex; flex-wrap: wrap; gap: 6px; }
.floor-chip {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 5px 12px; border-radius: 14px;
  background: var(--surface);
  border: 1px solid var(--border-light);
  font-size: 12px; cursor: pointer;
  color: var(--text-2);
  transition: all 0.15s;
}
.floor-chip:hover { background: rgba(34, 197, 94, 0.08); }
.floor-chip.active {
  background: var(--accent); color: white;
  border-color: var(--accent);
}
.floor-chip.active .muted { color: rgba(255,255,255,0.7); }

.scale-workspace {
  flex: 1; min-height: 0;
  display: grid; grid-template-columns: 1fr 280px;
  gap: 12px;
}
.scale-viewer {
  position: relative; overflow: hidden;
  background:
    linear-gradient(45deg, #e2e8f0 25%, transparent 25%) 0 0/16px 16px,
    linear-gradient(-45deg, #e2e8f0 25%, transparent 25%) 0 8px/16px 16px,
    linear-gradient(45deg, transparent 75%, #e2e8f0 75%) 8px -8px/16px 16px,
    linear-gradient(-45deg, transparent 75%, #e2e8f0 75%) -8px 0/16px 16px,
    #f8fafc;
  border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
  cursor: grab;
}
.scale-viewer.mode-scale,
.scale-viewer.mode-anchor { cursor: crosshair; }
.scale-viewer:active { cursor: grabbing; }
.scale-viewer.mode-scale:active,
.scale-viewer.mode-anchor:active { cursor: crosshair; }

.scale-stage {
  position: absolute; left: 0; top: 0;
  pointer-events: auto;
}
.scale-svg {
  display: block;
  user-select: none;
}
.img-overlay {
  position: absolute; inset: 0;
  display: flex; align-items: center; justify-content: center;
  background: rgba(255,255,255,0.7);
  font-size: 13px;
  pointer-events: none;
}
.viewer-actions {
  position: absolute; bottom: 12px; right: 12px;
  display: flex; align-items: center; gap: 4px;
  background: rgba(255,255,255,0.95);
  padding: 4px 8px; border-radius: var(--radius-sm);
  box-shadow: 0 2px 8px rgba(0,0,0,0.1);
}
.zoom-pct {
  padding: 0 6px;
  color: var(--text-3);
  min-width: 38px; text-align: right;
}

.scale-tools {
  background: var(--surface);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
  padding: 14px;
  display: flex; flex-direction: column;
  gap: 16px;
  overflow-y: auto;
}
.scale-tools h4 {
  margin: 0 0 8px;
  font-size: 12px; font-weight: 600;
  color: var(--text-3);
  text-transform: uppercase;
  letter-spacing: 0.5px;
}
.tool-group { display: flex; flex-direction: column; gap: 8px; }
.tool-btn {
  display: flex; align-items: flex-start; gap: 10px;
  width: 100%; padding: 10px 12px;
  background: var(--white);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-sm);
  cursor: pointer; text-align: left;
  font-size: 13px; color: var(--text);
  transition: all 0.15s;
}
.tool-btn:hover { background: rgba(34, 197, 94, 0.06); border-color: var(--accent); }
.tool-btn.active {
  background: var(--accent); color: white;
  border-color: var(--accent);
}
.tool-btn.active .muted { color: rgba(255,255,255,0.85); }
.tool-btn span { display: flex; flex-direction: column; gap: 2px; }
.tool-btn strong { font-size: 13px; font-weight: 600; }

.meters-row { display: flex; align-items: center; gap: 6px; }
.meters-row .ctrl-input { flex: 1; }

.data-row {
  display: flex; justify-content: space-between; align-items: center;
  padding: 6px 0;
  border-bottom: 1px dashed var(--border-light);
}
.data-row:last-child { border-bottom: none; }
.data-row .t-ok { color: #16a34a; }
.basis-star { color: white; }

/* ── 预览弹窗 ── */
.preview-modal {
  position: fixed; inset: 0;
  background: rgba(0, 0, 0, 0.65);
  z-index: 2000;
  display: flex; align-items: center; justify-content: center;
  padding: 24px;
}
.preview-box {
  width: 90vw; max-width: 1280px;
  height: 88vh;
  background: var(--white);
  border-radius: var(--radius-md);
  display: flex; flex-direction: column;
  overflow: hidden;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.4);
}
.preview-head {
  display: flex; justify-content: space-between; align-items: center;
  padding: 10px 16px;
  background: var(--surface);
  border-bottom: 1px solid var(--border-light);
  flex-shrink: 0;
}
.preview-title {
  display: flex; align-items: center; gap: 10px;
  font-size: 14px; font-weight: 600;
  min-width: 0;
}
.preview-controls { display: flex; gap: 4px; align-items: center; }
.preview-canvas {
  flex: 1; min-height: 0;
  position: relative; overflow: hidden;
  background:
    linear-gradient(45deg, #e2e8f0 25%, transparent 25%) 0 0/20px 20px,
    linear-gradient(-45deg, #e2e8f0 25%, transparent 25%) 0 10px/20px 20px,
    linear-gradient(45deg, transparent 75%, #e2e8f0 75%) 10px -10px/20px 20px,
    linear-gradient(-45deg, transparent 75%, #e2e8f0 75%) -10px 0/20px 20px,
    #f8fafc;
  cursor: grab;
}
.preview-canvas:active { cursor: grabbing; }
.preview-loading {
  position: absolute; left: 50%; top: 50%;
  transform: translate(-50%, -50%);
  font-size: 13px;
}
.preview-foot {
  padding: 6px 16px;
  text-align: center;
  border-top: 1px solid var(--border-light);
  background: var(--surface);
  flex-shrink: 0;
}
</style>

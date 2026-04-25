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
      <div v-if="step === 1" class="step-content">
        <!-- 拖拽/点选 区 -->
        <div class="upload-zone"
             :class="{ dragover: isDragOver }"
             @dragover.prevent="isDragOver = true"
             @dragleave.prevent="isDragOver = false"
             @drop.prevent="onDrop"
             @click="$refs.fileInput.click()">
          <Upload :size="36" />
          <div class="upload-title">拖拽 PDF/PNG/JPG 文件到此处</div>
          <div class="muted sm">或点击选择文件 (支持多选)</div>
          <input ref="fileInput" type="file"
                 accept=".pdf,.png,.jpg,.jpeg"
                 multiple style="display:none"
                 @change="onFileInput" />
        </div>

        <!-- 上传列表 -->
        <div v-if="uploads.length" class="upload-list">
          <div class="list-head">
            <span>{{ uploads.length }} 个文件 · 成功 {{ successCount }} · 失败 {{ failedCount }} · 处理中 {{ uploadingCount }}</span>
          </div>
          <div v-for="(u, i) in uploads" :key="u.uid" class="upload-item"
               :class="{ ok: u.status === 'ok', failed: u.status === 'failed', uploading: u.status === 'uploading' }">
            <!-- 状态图标 -->
            <div class="item-status">
              <Loader2 v-if="u.status === 'uploading'" :size="16" class="spin" />
              <CheckCircle2 v-else-if="u.status === 'ok'" :size="16" />
              <XCircle v-else-if="u.status === 'failed'" :size="16" />
            </div>
            <!-- 文件信息 -->
            <div class="item-info">
              <div class="item-line1">
                <span class="filename">{{ u.file.name }}</span>
                <span class="filesize muted sm">{{ fmtBytes(u.file.size) }}</span>
              </div>
              <!-- 上传成功后显示可编辑的楼层名 / 楼层号 -->
              <div v-if="u.status === 'ok'" class="item-meta">
                <input v-model="u.name" class="ctrl ctrl-input ctrl-sm"
                       placeholder="楼层名" @blur="renameUpload(u)" />
                <input v-model="u.floor_num" type="number" class="ctrl ctrl-input ctrl-sm"
                       placeholder="层号" style="width:70px"
                       @blur="renameUpload(u)" />
                <span v-if="u.image_type" class="badge-type"
                      :class="u.image_type">{{ u.image_type.toUpperCase() }}</span>
              </div>
              <div v-else-if="u.status === 'failed'" class="item-error">
                <span class="error-msg">{{ u.error }}</span>
              </div>
              <div v-else class="muted sm">解析为楼层 "{{ u.parsedName }}"<span v-if="u.parsedNum != null"> / 层号 {{ u.parsedNum }}</span> · 上传中…</div>
            </div>
            <!-- 操作 -->
            <div class="item-actions">
              <button v-if="u.status === 'failed'" class="ctrl ctrl-ghost ctrl-sm" @click="retryUpload(u)">
                <RotateCcw :size="12" /> 重试
              </button>
              <button class="btn-icon-mini" @click="removeUpload(u)" title="删除">
                <X :size="13" />
              </button>
            </div>
          </div>
        </div>

        <div v-else class="upload-empty muted">
          还没添加文件 · 拖拽或点击上方区域选择
        </div>
      </div>

      <!-- ── Step 2: 基准比例尺 + 参考点 (P4.3 实现) ── -->
      <div v-else-if="step === 2" class="step-content">
        <div class="ph muted center" style="padding:80px">
          <Ruler :size="40" />
          <p>Step 2 基准比例尺 + 参考点 — 待 P4.3 实现</p>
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

    <!-- 底栏 -->
    <footer class="wizard-foot">
      <div class="foot-info muted sm">
        <template v-if="floors.length">
          已添加 {{ floors.length }} 个楼层
        </template>
        <template v-else>
          请先在 Step 1 上传图纸
        </template>
      </div>
      <div class="foot-buttons">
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
    </footer>

    <NfToast v-model:visible="toast.visible" :message="toast.msg" :type="toast.type" />
  </div>
</template>

<script setup>
import { ref, reactive, computed } from 'vue'
import {
  ArrowLeft, Layers, Check, ChevronRight,
  Upload, Ruler, Crop, ArrowDownUp, MapPin,
  CheckCircle2, XCircle, Loader2, RotateCcw, X,
} from 'lucide-vue-next'
import { api } from '../api'
import NfToast from '../components/NfToast.vue'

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
const isDragOver = ref(false)
const uploads = ref([])     // [{ uid, file, status: 'uploading'|'ok'|'failed', error, parsedName, parsedNum, id, name, floor_num, image_type }]
let _uidSeq = 0
const fileInput = ref(null)

const successCount = computed(() => uploads.value.filter(u => u.status === 'ok').length)
const failedCount = computed(() => uploads.value.filter(u => u.status === 'failed').length)
const uploadingCount = computed(() => uploads.value.filter(u => u.status === 'uploading').length)
const toast = reactive({ visible: false, msg: '', type: 'success' })
function showToast(msg, type = 'success') {
  toast.msg = msg; toast.type = type; toast.visible = true
}

// 下一步是否可用 (各 step 的前置条件)
const canNext = computed(() => {
  if (step.value === 1) return successCount.value > 0
  if (step.value === 2) return true   // 占位, P4.3 完善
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
function onDrop(e) {
  isDragOver.value = false
  const files = Array.from(e.dataTransfer?.files || [])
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

// ── Step 切换 ──
function nextStep() {
  if (!canNext.value) return
  if (step.value < STEPS.length) step.value += 1
}
function prevStep() { if (step.value > 1) step.value -= 1 }
function goToStep(target) {
  if (target < step.value) step.value = target
}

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
.foot-buttons {
  display: flex; gap: 10px;
}
.foot-buttons .ctrl {
  display: inline-flex; align-items: center; gap: 4px;
}

/* ── Step 1 上传 ── */
.upload-zone {
  border: 2px dashed var(--border-light);
  border-radius: var(--radius-md);
  padding: 40px;
  text-align: center;
  cursor: pointer;
  background: var(--surface);
  color: var(--text-3);
  display: flex; flex-direction: column; align-items: center; gap: 8px;
  transition: all 0.15s;
  flex-shrink: 0;
}
.upload-zone:hover {
  border-color: var(--accent);
  color: var(--accent);
}
.upload-zone.dragover {
  border-color: var(--accent);
  background: var(--accent-bg);
  color: var(--accent);
}
.upload-title { font-size: 14px; font-weight: 500; }

.upload-list {
  margin-top: 16px;
  border: 1px solid var(--border-light);
  border-radius: var(--radius-sm);
  background: var(--white);
  overflow: hidden;
}
.list-head {
  padding: 8px 14px; font-size: 12px;
  background: var(--surface);
  border-bottom: 1px solid var(--border-light);
  color: var(--text-2);
}
.upload-item {
  display: flex; align-items: center; gap: 12px;
  padding: 10px 14px;
  border-bottom: 1px solid var(--border-light);
  font-size: 13px;
}
.upload-item:last-child { border-bottom: none; }
.upload-item.ok { background: rgba(34, 197, 94, 0.04); }
.upload-item.failed { background: rgba(239, 68, 68, 0.06); }
.upload-item.uploading { background: rgba(59, 130, 246, 0.04); }

.item-status { width: 20px; flex-shrink: 0; }
.item-status :deep(svg) { display: block; }
.upload-item.ok .item-status { color: #16a34a; }
.upload-item.failed .item-status { color: var(--danger); }
.upload-item.uploading .item-status { color: var(--accent); }

.spin { animation: spin 1s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

.item-info { flex: 1; min-width: 0; }
.item-line1 {
  display: flex; align-items: center; gap: 8px;
  font-weight: 500; color: var(--text);
}
.filename { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.filesize { font-family: var(--font-num); flex-shrink: 0; }

.item-meta {
  display: flex; gap: 8px; align-items: center;
  margin-top: 4px;
}
.item-meta .ctrl-input { height: 26px; padding: 0 8px; font-size: 12px; max-width: 180px; }
.badge-type {
  display: inline-block;
  padding: 1px 6px; font-size: 10px; font-weight: 600;
  border-radius: 3px;
  font-family: var(--font-num);
}
.badge-type.svg { background: rgba(34, 197, 94, 0.15); color: #16a34a; }
.badge-type.png { background: rgba(148, 163, 184, 0.18); color: var(--text-3); }

.item-error {
  margin-top: 4px;
  font-size: 12px; color: var(--danger);
  white-space: pre-wrap;
}

.item-actions { display: flex; gap: 6px; flex-shrink: 0; }
.item-actions .ctrl-sm {
  display: inline-flex; align-items: center; gap: 4px;
  height: 26px; padding: 0 10px; font-size: 12px;
}
.btn-icon-mini {
  width: 26px; height: 26px; border: none; background: transparent;
  color: var(--text-3); cursor: pointer; border-radius: 3px;
  display: inline-flex; align-items: center; justify-content: center;
}
.btn-icon-mini:hover { background: var(--danger-bg); color: var(--danger); }

.upload-empty {
  margin-top: 30px; text-align: center; padding: 20px;
}

.muted { color: var(--text-3); }
.sm { font-size: 11px; }
.center { text-align: center; }
</style>

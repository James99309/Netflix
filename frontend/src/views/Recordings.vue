<template>
  <div class="recordings-page">
    <!-- Page Header -->
    <div class="page-header">
      <h1 class="page-title">录音管理</h1>
      <button class="btn-primary" @click="openUpload">
        <Upload :size="16" />
        上传录音
      </button>
    </div>

    <!-- Filter Bar -->
    <div class="filter-bar">
      <div class="filter-group">
        <span class="filter-label">通话类型</span>
        <NfSelect v-model="filterCallType" :options="callTypeFilterOpts" placeholder="全部" compact />
      </div>
      <div class="filter-group">
        <span class="filter-label">设备</span>
        <NfSelect v-model="filterDevice" :options="deviceOpts" placeholder="全部" compact />
      </div>
      <div class="filter-group">
        <span class="filter-label">人员</span>
        <NfSelect v-model="filterPersonnel" :options="personnelOpts" placeholder="全部" compact />
      </div>
      <div class="filter-group">
        <span class="filter-label">日期</span>
        <input type="date" v-model="filterSince" class="filter-input" />
        <span class="filter-sep">-</span>
        <input type="date" v-model="filterUntil" class="filter-input" />
      </div>
      <div class="filter-divider"></div>
      <div class="filter-actions">
        <button class="btn-filter primary" @click="loadList">
          <Search :size="14" />
          查询
        </button>
        <button class="btn-filter secondary" @click="resetFilters">
          <RotateCcw :size="14" />
          重置
        </button>
      </div>
    </div>

    <!-- Data Table -->
    <div class="data-table">
      <div class="table-header">
        <span>ID</span>
        <span>通话类型</span>
        <span>设备</span>
        <span>通话人员</span>
        <span>时长</span>
        <span>开始时间</span>
        <span>标签</span>
        <span class="text-right">操作</span>
      </div>
      <div v-if="list.length === 0 && !loading" class="empty-state">
        <Mic :size="48" class="icon" />
        <p>暂无录音数据</p>
      </div>
      <div v-for="r in list" :key="r.id" class="table-row">
        <div class="table-cell id-col">#{{ r.id }}</div>
        <div class="table-cell">
          <span class="type-tag" :class="callTypeCls[r.call_type]">{{ r.call_type_label }}</span>
        </div>
        <div class="table-cell muted">{{ r.device_name || '—' }}</div>
        <div class="table-cell muted">{{ r.personnel_name || '—' }}</div>
        <div class="table-cell font-num">{{ fmtDuration(r.duration) }}</div>
        <div class="table-cell muted font-num">{{ fmtDatetime(r.start_time) }}</div>
        <div class="table-cell muted">{{ r.tag || '—' }}</div>
        <div class="table-cell table-actions">
          <button class="action-link" @click="openPlayer(r)">播放</button>
          <button class="action-link danger" @click="confirmDelete(r)">删除</button>
        </div>
      </div>
    </div>

    <!-- Pagination -->
    <div class="pagination" v-if="total > 0">
      <span class="pagination-info">共 <span class="font-num">{{ total }}</span> 条</span>
      <div class="pagination-btns">
        <button class="page-btn" :disabled="page <= 1" @click="page--; loadList()">
          <ChevronLeft :size="16" />
        </button>
        <span class="page-num">{{ page }} / {{ totalPages }}</span>
        <button class="page-btn" :disabled="page >= totalPages" @click="page++; loadList()">
          <ChevronRight :size="16" />
        </button>
      </div>
    </div>

    <!-- Player Modal -->
    <div class="dialog-mask" v-if="playerVisible" @click.self="closePlayer">
      <div class="dialog" style="width: 480px">
        <div class="dialog-header">
          <h3>录音播放 #{{ playing?.id }}</h3>
          <button class="btn-icon" @click="closePlayer"><X :size="18" /></button>
        </div>
        <div class="dialog-body">
          <div class="player-info">
            <div class="info-row"><span class="info-label">通话类型</span><span>{{ playing?.call_type_label }}</span></div>
            <div class="info-row"><span class="info-label">设备</span><span>{{ playing?.device_name || '—' }}</span></div>
            <div class="info-row"><span class="info-label">人员</span><span>{{ playing?.personnel_name || '—' }}</span></div>
            <div class="info-row"><span class="info-label">时长</span><span class="font-num">{{ fmtDuration(playing?.duration) }}</span></div>
            <div class="info-row"><span class="info-label">开始时间</span><span class="font-num">{{ fmtDatetime(playing?.start_time) }}</span></div>
            <div class="info-row"><span class="info-label">结束时间</span><span class="font-num">{{ fmtDatetime(playing?.over_time) }}</span></div>
            <div class="info-row"><span class="info-label">标签</span><span>{{ playing?.tag || '—' }}</span></div>
          </div>
          <audio v-if="playing?.file_url" :src="playing.file_url" controls class="audio-player"></audio>
          <div class="player-actions">
            <a v-if="playing?.file_url" :href="playing.file_url" download class="btn-secondary download-link">
              <Download :size="14" />
              下载
            </a>
          </div>
        </div>
      </div>
    </div>

    <!-- Upload Modal -->
    <div class="dialog-mask" v-if="uploadVisible" @click.self="uploadVisible = false">
      <div class="dialog" style="width: 520px">
        <div class="dialog-header">
          <h3>上传录音</h3>
          <button class="btn-icon" @click="uploadVisible = false"><X :size="18" /></button>
        </div>
        <form @submit.prevent="doUpload" class="dialog-body">
          <div class="form-row">
            <label>音频文件 <span class="required">*</span></label>
            <input type="file" accept="audio/*" @change="onFileChange" class="form-input" />
          </div>
          <div class="form-row">
            <label>通话类型</label>
            <NfSelect v-model="uploadForm.call_type" :options="callTypeOpts" placeholder="请选择" />
          </div>
          <div class="form-row">
            <label>设备</label>
            <NfSelect v-model="uploadForm.device_id" :options="deviceOpts" placeholder="请选择" />
          </div>
          <div class="form-row">
            <label>人员</label>
            <NfSelect v-model="uploadForm.personnel_id" :options="personnelOpts" placeholder="请选择" />
          </div>
          <div class="form-row two-col">
            <div>
              <label>开始时间</label>
              <input type="datetime-local" v-model="uploadForm.start_time" class="form-input" />
            </div>
            <div>
              <label>结束时间</label>
              <input type="datetime-local" v-model="uploadForm.over_time" class="form-input" />
            </div>
          </div>
          <div class="form-row two-col">
            <div>
              <label>时长(秒)</label>
              <input type="number" v-model="uploadForm.duration" class="form-input" placeholder="自动计算或手填" />
            </div>
            <div>
              <label>标签</label>
              <input v-model="uploadForm.tag" class="form-input" placeholder="可选标签" />
            </div>
          </div>
          <div class="dialog-footer">
            <button type="button" class="btn-secondary" @click="uploadVisible = false">取消</button>
            <button type="submit" class="btn-primary" :disabled="uploading">{{ uploading ? '上传中...' : '上传' }}</button>
          </div>
          <div class="form-error" v-if="formError">{{ formError }}</div>
        </form>
      </div>
    </div>

    <NfConfirm
      v-model:visible="deleteConfirmVisible"
      title="确认删除"
      :message="`确定删除录音 #${deletingRec?.id}？文件将同时被删除。`"
      confirm-text="确定删除"
      @confirm="doDelete"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { api } from '../api'
import {
  Upload, X, Search, RotateCcw, Download, Mic,
  ChevronLeft, ChevronRight,
} from 'lucide-vue-next'
import NfSelect from '../components/NfSelect.vue'
import NfConfirm from '../components/NfConfirm.vue'
import { useProjectStore } from '../stores/project'

const projectStore = useProjectStore()

const CALL_TYPES = { 0: '全呼', 1: '私呼', 2: '组呼' }
const callTypeCls = { 0: 'broadcast', 1: 'private', 2: 'group' }

const callTypeOpts = [
  { value: 0, label: '全呼' },
  { value: 1, label: '私呼' },
  { value: 2, label: '组呼' },
]
const callTypeFilterOpts = [{ value: '', label: '全部' }, ...callTypeOpts]

// ===== Data =====
const list = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const loading = ref(false)
const devices = ref([])
const personnel = ref([])

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize.value)))

const deviceOpts = computed(() => [
  { value: '', label: '全部' },
  ...devices.value.map(d => ({ value: d.id, label: d.name })),
])
const personnelOpts = computed(() => [
  { value: '', label: '全部' },
  ...personnel.value.map(p => ({ value: p.id, label: p.name })),
])

// ===== Filters =====
const filterCallType = ref('')
const filterDevice = ref('')
const filterPersonnel = ref('')
const filterSince = ref('')
const filterUntil = ref('')

// ===== Helpers =====
function fmtDatetime(s) {
  if (!s) return '—'
  return s.replace('T', ' ').replace(/:\d{2}(\.\d+)?Z?$/, '')
}

function fmtDuration(sec) {
  if (sec == null) return '—'
  const m = Math.floor(sec / 60)
  const s = sec % 60
  return `${m}:${String(s).padStart(2, '0')}`
}

// ===== Load =====
async function loadList() {
  loading.value = true
  try {
    const params = new URLSearchParams()
    params.set('page', String(page.value))
    params.set('page_size', String(pageSize.value))
    if (filterCallType.value !== '') params.set('call_type', filterCallType.value)
    if (filterDevice.value) params.set('device_id', filterDevice.value)
    if (filterPersonnel.value) params.set('personnel_id', filterPersonnel.value)
    if (filterSince.value) params.set('since', filterSince.value)
    if (filterUntil.value) params.set('until', filterUntil.value)
    if (projectStore.currentProjectId) params.set('project_id', projectStore.currentProjectId)
    const res = await api.get('/api/recordings?' + params.toString())
    list.value = res.items || []
    total.value = res.total || 0
  } catch { list.value = []; total.value = 0 }
  loading.value = false
}

watch(() => projectStore.currentProjectId, () => { loadList() })

async function loadDevices() {
  try {
    const res = await api.get('/api/devices')
    devices.value = (res.items || res || []).filter(d => d.device_type === 'walkie_talkie')
  } catch { devices.value = [] }
}

async function loadPersonnel() {
  try {
    const res = await api.get('/api/personnel')
    personnel.value = res || []
  } catch { personnel.value = [] }
}

function resetFilters() {
  filterCallType.value = ''
  filterDevice.value = ''
  filterPersonnel.value = ''
  filterSince.value = ''
  filterUntil.value = ''
  page.value = 1
  loadList()
}

// ===== Player =====
const playerVisible = ref(false)
const playing = ref(null)

function openPlayer(r) {
  playing.value = r
  playerVisible.value = true
}

function closePlayer() {
  playerVisible.value = false
  playing.value = null
}

// ===== Upload =====
const uploadVisible = ref(false)
const uploading = ref(false)
const formError = ref('')
const uploadFile = ref(null)
const uploadForm = ref({
  call_type: 0,
  device_id: '',
  personnel_id: '',
  start_time: '',
  over_time: '',
  duration: '',
  tag: '',
})

function openUpload() {
  uploadFile.value = null
  uploadForm.value = { call_type: 0, device_id: '', personnel_id: '', start_time: '', over_time: '', duration: '', tag: '' }
  formError.value = ''
  uploadVisible.value = true
}

function onFileChange(e) {
  uploadFile.value = e.target.files[0] || null
}

async function doUpload() {
  formError.value = ''
  if (!uploadFile.value) { formError.value = '请选择音频文件'; return }
  uploading.value = true
  try {
    const fd = new FormData()
    fd.append('file', uploadFile.value)
    fd.append('call_type', uploadForm.value.call_type)
    if (uploadForm.value.device_id) fd.append('device_id', uploadForm.value.device_id)
    if (uploadForm.value.personnel_id) fd.append('personnel_id', uploadForm.value.personnel_id)
    if (uploadForm.value.start_time) fd.append('start_time', uploadForm.value.start_time)
    if (uploadForm.value.over_time) fd.append('over_time', uploadForm.value.over_time)
    if (uploadForm.value.duration) fd.append('duration', uploadForm.value.duration)
    if (uploadForm.value.tag) fd.append('tag', uploadForm.value.tag)
    await api.upload('/api/recordings', fd)
    uploadVisible.value = false
    page.value = 1
    loadList()
  } catch (e) {
    formError.value = e.message || '上传失败'
  }
  uploading.value = false
}

// ===== Delete =====
const deleteConfirmVisible = ref(false)
const deletingRec = ref(null)

function confirmDelete(r) {
  deletingRec.value = r
  deleteConfirmVisible.value = true
}

async function doDelete() {
  if (!deletingRec.value) return
  try {
    await api.delete(`/api/recordings/${deletingRec.value.id}`)
    loadList()
  } catch { /* ignore */ }
  deletingRec.value = null
}

onMounted(() => Promise.all([loadList(), loadDevices(), loadPersonnel()]))
</script>

<style scoped>
.page-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 24px; }
.page-title { font-size: 28px; font-weight: 700; }

.btn-primary {
  display: flex; align-items: center; gap: 8px;
  padding: 10px 20px; border: none; border-radius: var(--radius-btn);
  background: var(--black); color: var(--bg); font-size: 14px; font-weight: 600; cursor: pointer;
}
.btn-primary:hover { opacity: 0.85; }
.btn-primary:disabled { opacity: 0.5; cursor: not-allowed; }
.btn-secondary {
  display: inline-flex; align-items: center; gap: 8px;
  padding: 10px 20px; border: 1px solid var(--border); border-radius: var(--radius-btn);
  background: var(--white); color: var(--text); font-size: 14px; cursor: pointer;
}
.btn-secondary:hover { background: var(--surface); }
.btn-icon {
  width: 32px; height: 32px; border: none; border-radius: var(--radius-sm);
  background: transparent; color: var(--text-3); cursor: pointer;
  display: flex; align-items: center; justify-content: center;
}
.btn-icon:hover { background: var(--surface); color: var(--text); }

/* Filter */
.filter-bar {
  display: flex; align-items: center; gap: 16px;
  background: var(--card-bg); border-radius: var(--radius-lg);
  padding: 14px 18px; margin-bottom: 20px; flex-wrap: wrap;
}
.filter-group { display: flex; align-items: center; gap: 8px; }
.filter-label { font-size: 13px; color: var(--text-2); white-space: nowrap; }
.filter-input {
  height: 36px; padding: 0 10px; border: 1px solid var(--border); border-radius: var(--radius-sm);
  background: var(--white); color: var(--text); font-size: 13px; font-family: var(--font-num);
}
.filter-sep { color: var(--text-3); }
.filter-divider { flex: 1; }
.filter-actions { display: flex; gap: 8px; }
.btn-filter {
  display: inline-flex; align-items: center; gap: 6px;
  height: 36px; padding: 0 16px; border: none; border-radius: var(--radius-sm);
  font-size: 13px; font-weight: 500; cursor: pointer;
}
.btn-filter.primary { background: var(--black); color: var(--bg); }
.btn-filter.primary:hover { opacity: 0.85; }
.btn-filter.secondary { background: var(--surface); color: var(--text-2); }
.btn-filter.secondary:hover { background: var(--surface-hover); color: var(--text); }

/* Table */
.data-table { width: 100%; }
.table-header {
  display: grid; grid-template-columns: 60px 90px 1fr 1fr 80px 160px 100px 120px;
  padding: 12px 16px; font-size: 13px; font-weight: 500; color: var(--text-3);
  border-bottom: 1px solid var(--border);
}
.table-row {
  display: grid; grid-template-columns: 60px 90px 1fr 1fr 80px 160px 100px 120px;
  align-items: center; padding: 14px 16px; border-bottom: 1px solid var(--border-light);
}
.table-row:hover { background: var(--surface-hover); }
.table-cell { font-size: 14px; color: var(--text); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.table-cell.id-col { font-family: var(--font-num); color: var(--text-3); font-size: 13px; }
.table-cell.muted { color: var(--text-2); }
.font-num { font-family: var(--font-num); }
.text-right { text-align: right; }

.type-tag {
  display: inline-block; padding: 3px 10px; border-radius: 10px; font-size: 12px; font-weight: 550;
}
.type-tag.broadcast { background: var(--accent-bg); color: var(--accent); }
.type-tag.private { background: var(--success-bg); color: var(--success); }
.type-tag.group { background: var(--warning-bg); color: var(--warning); }

.table-actions { display: flex; align-items: center; gap: 4px; justify-content: flex-end; }
.action-link {
  font-size: 13px; font-weight: 500; color: var(--accent); cursor: pointer;
  padding: 4px 10px; border-radius: 6px; background: none; border: none;
}
.action-link:hover { background: var(--accent-bg); }
.action-link.danger { color: var(--danger); }
.action-link.danger:hover { background: var(--danger-bg); }

.empty-state { padding: 80px 20px; text-align: center; color: var(--text-3); }
.empty-state .icon { margin-bottom: 16px; opacity: 0.4; }
.empty-state p { font-size: 14px; }

/* Pagination */
.pagination { display: flex; align-items: center; justify-content: space-between; padding: 20px 16px 0; }
.pagination-info { font-size: 13px; color: var(--text-3); }
.pagination-btns { display: flex; align-items: center; gap: 8px; }
.page-btn {
  width: 32px; height: 32px; border: 1px solid var(--border); border-radius: var(--radius-sm);
  background: var(--white); cursor: pointer; display: flex; align-items: center; justify-content: center;
  color: var(--text-2);
}
.page-btn:hover:not(:disabled) { background: var(--surface); color: var(--text); }
.page-btn:disabled { opacity: 0.4; cursor: not-allowed; }
.page-num { font-size: 13px; color: var(--text-2); font-family: var(--font-num); min-width: 60px; text-align: center; }

/* Dialog */
.dialog-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.3); backdrop-filter: blur(4px);
  display: flex; align-items: center; justify-content: center; z-index: 500;
}
.dialog {
  background: var(--white); border-radius: var(--radius-lg); box-shadow: var(--shadow-dropdown);
  max-height: 90vh; overflow-y: auto;
}
.dialog-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 20px 24px; border-bottom: 1px solid var(--border-light);
}
.dialog-header h3 { font-size: 18px; font-weight: 600; }
.dialog-body { padding: 24px; }
.dialog-footer { display: flex; justify-content: flex-end; gap: 12px; margin-top: 24px; }

.form-row { margin-bottom: 18px; }
.form-row label { display: block; font-size: 14px; font-weight: 500; color: var(--text-2); margin-bottom: 8px; }
.required { color: var(--danger); }
.form-input {
  width: 100%; min-height: 42px; padding: 10px 14px;
  border: 1px solid var(--border); border-radius: var(--radius-md);
  background: var(--white); color: var(--text); font-size: 14px; font-family: var(--font-cn);
}
.form-input:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-bg); outline: none; }
.form-error {
  margin-top: 12px; padding: 10px 14px; background: var(--danger-bg); color: var(--danger);
  font-size: 14px; border-radius: var(--radius-sm);
}
.two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }

/* Player */
.player-info { margin-bottom: 20px; }
.info-row { display: flex; gap: 12px; margin-bottom: 10px; font-size: 14px; }
.info-label { width: 80px; flex-shrink: 0; color: var(--text-3); font-size: 13px; }
.audio-player { width: 100%; margin-bottom: 16px; }
.player-actions { display: flex; justify-content: flex-end; }
.download-link { text-decoration: none; }
</style>

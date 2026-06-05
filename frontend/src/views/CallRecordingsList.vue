<!-- src/views/CallRecordingsList.vue — 通话录音 · 通话列表 (巡更范式: PageLayout + 面包屑 + loc-tbl) -->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '通话录音' }, { label: '通话列表' }]" />
      <div class="lst-head">
        <span class="page-title">通话列表</span>
      </div>
      <div class="toolbar">
        <div class="filters">
          <span class="filter-label">日期</span>
          <input type="date" v-model="filterFrom" class="ctrl" />
          <span class="unit">-</span>
          <input type="date" v-model="filterTo" class="ctrl" />
          <span class="filter-label">系统</span>
          <NfSelect v-model="filterSystem" :options="systemOpts" placeholder="全部" compact />
          <span class="filter-label">类型</span>
          <NfSelect v-model="filterCallType" :options="callTypeFilterOpts" placeholder="全部" compact />
          <span class="filter-label">人员</span>
          <NfSelect v-model="filterPersonnel" :options="personnelOpts" placeholder="全部" compact />
          <span class="filter-label">关键词</span>
          <input v-model="filterKeyword" class="ctrl" placeholder="文件名/编号/标签" />
          <label class="toggle-row" :title="'信道机短按未实际通话产生的空录音'">
            <input type="checkbox" v-model="hideZeroDuration" @change="onHideZeroToggle" />
            <span>隐藏空录音 (0s)</span>
          </label>
          <button class="ctrl ctrl-primary" @click="page = 1; loadList()">
            <Search :size="14" />查询
          </button>
          <button class="ctrl" @click="resetFilters">
            <RotateCcw :size="14" />重置
          </button>
        </div>
      </div>
    </template>

    <!-- ===== 列表 ===== -->
    <div class="table-wrap">
      <table class="loc-tbl">
        <thead>
          <tr>
            <th class="col-seq">#</th>
            <th>类型</th>
            <th>呼叫方设备</th>
            <th>设备ID</th>
            <th>呼叫方</th>
            <th>部门</th>
            <th>被叫方</th>
            <th>信道机</th>
            <th>时隙</th>
            <th>时长</th>
            <th>开始时间</th>
            <th>结束时间</th>
            <th class="col-ops">操作</th>
          </tr>
        </thead>
        <tbody>
          <template v-if="loading && !list.length"><tr><td colspan="13" class="state-cell">加载中…</td></tr></template>
          <template v-else-if="!list.length"><tr><td colspan="13" class="state-cell">暂无录音数据</td></tr></template>
          <template v-else>
            <tr v-for="(r, idx) in list" :key="r.id" class="row-main">
              <td class="col-seq muted">{{ (page - 1) * pageSize + idx + 1 }}</td>
              <td><span class="type-tag" :class="callTypeCls[r.call_type_label]">{{ r.call_type_label }}</span></td>
              <td>{{ r.device_name || r.device_code || '—' }}</td>
              <td class="muted">{{ r.speaker_talkie_id != null ? r.speaker_talkie_id : '—' }}</td>
              <td class="muted">{{ r.personnel_name || '—' }}</td>
              <td class="muted">{{ r.speaker_department || '—' }}</td>
              <td class="muted">
                <span v-if="r.call_type_label === '全呼'">全体</span>
                <template v-else-if="r.call_type_label === '私呼'">
                  <span v-if="r.receiver_personnel_name">{{ r.receiver_personnel_name }}</span>
                  <span v-else-if="r.receiver_device_name">{{ r.receiver_device_name }}</span>
                  <span v-else-if="r.receiver_talkie_id != null">ID {{ r.receiver_talkie_id }}</span>
                  <span v-else>—</span>
                </template>
                <template v-else-if="r.call_type_label === '组呼'">
                  <span>组 {{ r.receiver_talkie_id ?? '—' }}</span>
                </template>
                <span v-else>—</span>
              </td>
              <td class="muted" :title="r.channel_machine_code">{{ r.channel_machine_name || '—' }}</td>
              <td>{{ r.communication_timeslot != null ? '时隙 ' + r.communication_timeslot : '—' }}</td>
              <td>{{ fmtDuration(r.duration) }}</td>
              <td class="muted">{{ formatDate(r.start_time) }}</td>
              <td class="muted">{{ formatDate(r.over_time) }}</td>
              <td class="col-ops">
                <button class="action-link" :disabled="!r.stream_url" @click="openPlayer(r)">播放</button>
                <button class="action-link" :disabled="!r.download_url" @click="doDownload(r)">下载</button>
                <button v-if="canDelete" class="action-link danger" @click="confirmDelete(r)">删除</button>
              </td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>

    <template #bottom>
      <NfPagination
        :total="total"
        :page="page"
        :page-size="pageSize"
        :page-sizes="[20, 50, 100, 200]"
        @update:page="onPage"
        @update:page-size="onPageSize"
      />
    </template>
  </PageLayout>

  <!-- ===== 播放抽屉 ===== -->
  <div class="drawer-mask" v-if="playerVisible" @click.self="closePlayer">
    <div class="drawer-panel">
      <div class="drawer-header">
        <h3>录音 #{{ playing?.id }}</h3>
        <button class="btn-icon" @click="closePlayer"><X :size="18" /></button>
      </div>
      <div class="drawer-body">
        <div class="player-info">
          <div class="info-row"><span class="info-label">类型</span>
            <span class="type-tag" :class="callTypeCls[playing?.call_type_label]">{{ playing?.call_type_label }}</span>
          </div>
          <div class="info-row"><span class="info-label">呼叫方设备</span><span>{{ playing?.device_name || playing?.device_code || '—' }}<span class="cell-sub" v-if="playing?.speaker_talkie_id != null">  ID: {{ playing.speaker_talkie_id }}</span></span></div>
          <div class="info-row"><span class="info-label">呼叫方</span><span>{{ playing?.personnel_name || '—' }}<span class="cell-sub" v-if="playing?.speaker_department">  /  {{ playing.speaker_department }}</span></span></div>
          <div class="info-row" v-if="playing?.receiver_talkie_id != null">
            <span class="info-label">被叫方</span>
            <span>
              {{ playing?.receiver_device_name || '—' }}
              <span class="cell-sub" v-if="playing?.receiver_display !== '全体'">ID: {{ playing.receiver_talkie_id }}</span>
              <span v-if="playing?.receiver_personnel_name">  /  {{ playing.receiver_personnel_name }}<span v-if="playing?.receiver_department"> / {{ playing.receiver_department }}</span></span>
            </span>
          </div>
          <div class="info-row" v-if="playing?.channel_machine_name"><span class="info-label">信道机</span><span :title="playing?.channel_machine_code">{{ playing.channel_machine_name }}</span></div>
          <div class="info-row" v-if="playing?.frequency_mhz != null"><span class="info-label">频率</span><span class="font-num">{{ playing.frequency_mhz }} MHz</span></div>
          <div class="info-row" v-if="playing?.communication_timeslot != null"><span class="info-label">时隙</span><span class="font-num">{{ playing.communication_timeslot }}</span></div>
          <div class="info-row"><span class="info-label">时长</span><span class="font-num">{{ fmtDuration(playing?.duration) }}</span></div>
          <div class="info-row"><span class="info-label">开始时间</span><span class="font-num">{{ formatDate(playing?.start_time) }}</span></div>
          <div class="info-row"><span class="info-label">结束时间</span><span class="font-num">{{ formatDate(playing?.over_time) }}</span></div>
          <div class="info-row"><span class="info-label">文件</span><span class="ellipsis" :title="playing?.original_name">{{ playing?.original_name || '—' }}</span></div>
          <div class="info-row" v-if="playing?.file_size != null"><span class="info-label">大小</span><span class="font-num">{{ fmtSize(playing.file_size) }}</span></div>
        </div>
        <audio
          v-if="audioSrc"
          ref="audioRef"
          :src="audioSrc"
          controls
          preload="metadata"
          class="audio-player"
        />
        <div v-else class="audio-empty">
          <AlertCircle :size="20" />
          <span>无可播放的音频文件</span>
        </div>
        <div class="drawer-footer">
          <button class="ctrl" @click="closePlayer">关闭</button>
          <button class="ctrl ctrl-primary" :disabled="!playing?.download_url" @click="doDownload(playing)">
            <Download :size="14" />下载
          </button>
        </div>
      </div>
    </div>
  </div>

  <NfConfirm
    v-model:visible="deleteConfirmVisible"
    title="确认删除"
    :message="`确定删除录音 #${deletingRec?.id}？`"
    confirm-text="确定删除"
    @confirm="doDelete"
  />
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, watch } from 'vue'
import { api } from '../api'
import { formatDate } from '../utils/formatDate'
import {
  Download, RotateCcw, Search, X, AlertCircle,
} from 'lucide-vue-next'
import NfSelect from '../components/NfSelect.vue'
import NfConfirm from '../components/NfConfirm.vue'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'
import NfPagination from '../components/NfPagination.vue'
import { useProjectStore } from '../stores/project'

const projectStore = useProjectStore()

// ───── Permissions ─────
const auth = computed(() => {
  try {
    return JSON.parse(localStorage.getItem('netflex_user') || '{}')
  } catch { return {} }
})
const canDelete = computed(() => (auth.value.permissions || []).includes('recording:delete'))

// ───── 列表状态 ─────
const list = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const loading = ref(false)
const personnel = ref([])

const filterFrom = ref('')
const filterTo = ref('')
const filterCallType = ref('')
const filterPersonnel = ref('')
const filterKeyword = ref('')
const filterSystem = ref('')
const hideZeroDuration = ref(localStorage.getItem('nf_rec_hide_zero') !== '0')

// Sprint E: call_type 派生 enum: broadcast (全呼) / private (私呼) / group (组呼)
const callTypeOpts = [
  { value: 'broadcast', label: '全呼' },
  { value: 'private', label: '私呼' },
  { value: 'group', label: '组呼' },
]
const callTypeFilterOpts = [{ value: '', label: '全部' }, ...callTypeOpts]
const callTypeCls = { '全呼': 'broadcast', '私呼': 'private', '组呼': 'group' }

const personnelOpts = computed(() => [
  { value: '', label: '全部' },
  ...personnel.value.map(p => ({ value: p.id, label: p.name })),
])
const systemOpts = computed(() => [
  { value: '', label: '全部' },
  ...(projectStore.systems || []).map(s => ({ value: s.id, label: s.name })),
])

// ───── 分页处理 ─────
function onPage(p) {
  page.value = p
  loadList()
}
function onPageSize(s) {
  pageSize.value = s
  page.value = 1
  loadList()
}

// ───── 工具 ─────
function fmtDuration(sec) {
  if (sec == null) return '—'
  const m = Math.floor(sec / 60)
  const s = sec % 60
  return `${m}:${String(s).padStart(2, '0')}`
}
function fmtSize(b) {
  if (b == null) return '—'
  if (b < 1024) return b + 'B'
  if (b < 1024 * 1024) return (b / 1024).toFixed(1) + 'KB'
  return (b / 1024 / 1024).toFixed(2) + 'MB'
}

// ───── 列表加载 ─────
async function loadList() {
  loading.value = true
  try {
    const params = new URLSearchParams()
    params.set('page', String(page.value))
    params.set('page_size', String(pageSize.value))
    if (filterCallType.value !== '') params.set('call_kind', filterCallType.value)
    if (filterSystem.value) params.set('system_id', filterSystem.value)
    if (filterPersonnel.value) params.set('personnel_id', filterPersonnel.value)
    if (filterFrom.value) params.set('date_from', filterFrom.value)
    if (filterTo.value) params.set('date_to', filterTo.value)
    if (filterKeyword.value) params.set('keyword', filterKeyword.value)
    if (hideZeroDuration.value) params.set('min_duration', '1')
    if (projectStore.currentProjectId) params.set('project_id', projectStore.currentProjectId)
    const res = await api.get('/api/recordings?' + params.toString())
    list.value = res.items || []
    total.value = res.total || 0
  } catch { list.value = []; total.value = 0 }
  loading.value = false
}

function onHideZeroToggle() {
  localStorage.setItem('nf_rec_hide_zero', hideZeroDuration.value ? '1' : '0')
  page.value = 1
  loadList()
}

async function loadPersonnel() {
  try {
    const params = new URLSearchParams()
    if (projectStore.currentProjectId) params.set('project_id', projectStore.currentProjectId)
    const qs = params.toString()
    const res = await api.get('/api/personnel' + (qs ? '?' + qs : ''))
    personnel.value = res || []
  } catch { personnel.value = [] }
}

function resetFilters() {
  filterFrom.value = ''
  filterTo.value = ''
  filterCallType.value = ''
  filterSystem.value = ''
  filterPersonnel.value = ''
  filterKeyword.value = ''
  page.value = 1
  loadList()
}

// ───── 播放抽屉 ─────
const playerVisible = ref(false)
const playing = ref(null)
const audioRef = ref(null)
const audioSrc = ref('')

function openPlayer(r) {
  playing.value = r
  fetchAudioBlob(r)
  playerVisible.value = true
}

async function fetchAudioBlob(r) {
  audioSrc.value = ''
  if (!r?.stream_url) return
  try {
    const token = localStorage.getItem('netflex_token')
    const resp = await fetch(r.stream_url, { headers: { Authorization: `Bearer ${token}` } })
    if (!resp.ok) {
      audioSrc.value = ''
      return
    }
    const blob = await resp.blob()
    audioSrc.value = URL.createObjectURL(blob)
  } catch {
    audioSrc.value = ''
  }
}

function closePlayer() {
  if (audioRef.value) { audioRef.value.pause() }
  if (audioSrc.value) URL.revokeObjectURL(audioSrc.value)
  audioSrc.value = ''
  playerVisible.value = false
  playing.value = null
}

async function doDownload(r) {
  if (!r?.download_url) return
  try {
    const token = localStorage.getItem('netflex_token')
    const resp = await fetch(r.download_url, { headers: { Authorization: `Bearer ${token}` } })
    if (!resp.ok) return
    const blob = await resp.blob()
    const cd = resp.headers.get('Content-Disposition') || ''
    const m = cd.match(/filename="([^"]+)"/i)
    const name = m ? m[1] : (r.original_name || `recording-${r.id}.mp3`)
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = name
    a.click()
    URL.revokeObjectURL(a.href)
  } catch { /* ignore */ }
}

// ───── 软删 ─────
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

// ───── 列表自动刷新 (30s 轮询) ─────
let listTimer = null
onMounted(() => {
  loadPersonnel()
  loadList()
  listTimer = setInterval(loadList, 30000)
})

// ───── 项目切换联动 ─────
watch(() => projectStore.currentProjectId, () => {
  filterSystem.value = ''
  loadPersonnel()
  loadList()
})

onBeforeUnmount(() => {
  if (listTimer) clearInterval(listTimer)
  if (audioSrc.value) URL.revokeObjectURL(audioSrc.value)
})
</script>

<style scoped>
/* ── 头部 (巡更范式) ── */
.lst-head { display: flex; align-items: center; gap: 8px; padding: 8px 0 10px; font-family: var(--font-cn); }
.page-title { font-size: 15px; font-weight: 600; color: var(--text); font-family: var(--font-cn); }

.toolbar { display: flex; gap: 12px; margin-bottom: 4px; font-family: var(--font-cn); }
.filters { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.filter-label { font-size: 13px; color: var(--text-2); white-space: nowrap; }
.unit { font-size: 12px; color: var(--text-3); }
.ctrl {
  display: inline-flex; align-items: center; gap: 6px; height: 32px; padding: 0 12px;
  border-radius: var(--radius-sm); border: 1px solid var(--border); background: var(--white);
  color: var(--text); font-size: 13px; font-family: var(--font-cn); cursor: pointer;
}
.ctrl:hover { background: var(--surface); }
input.ctrl { font-family: var(--font-num); min-width: 140px; cursor: text; }
.ctrl-primary { background: var(--black); color: var(--bg); border-color: var(--black); font-weight: 600; }
.ctrl-primary:hover { opacity: 0.85; background: var(--black); }
.toggle-row { display: flex; align-items: center; gap: 6px; font-size: 13px; color: var(--text-2); cursor: pointer; }
.toggle-row input[type=checkbox] { cursor: pointer; }

/* ── Table (巡更 .loc-tbl 风格) ──
   table-wrap 自身作为滚动容器(双向): 这样 sticky 表头才会相对它固定,
   纵向滚动时表头不被滚走; 同时保留横向滚动. */
.table-wrap { width: 100%; height: 100%; overflow: auto; }
.loc-tbl { width: 100%; min-width: 1360px; border-collapse: separate; border-spacing: 0; font-size: 13px; font-family: var(--font-cn); background: var(--white); }
.loc-tbl thead th { position: sticky; top: 0; z-index: 2; background: var(--surface); text-align: left; font-weight: 600; font-size: 12px; color: var(--text-3); padding: 10px; border-bottom: 1px solid var(--border-light); white-space: nowrap; }
.loc-tbl tbody td { padding: 10px; border-bottom: 1px solid var(--border-light); color: var(--text); background: var(--white); white-space: nowrap; }
.loc-tbl tbody tr.row-main:hover td { background: var(--surface-hover); }
.loc-tbl .state-cell { text-align: center; padding: 60px 10px; color: var(--text-3); }
.col-seq { width: 48px; }
.col-ops { white-space: nowrap; }
.muted { color: var(--text-3); }
.font-num { font-family: var(--font-num); }

.type-tag { display: inline-block; padding: 2px 9px; border-radius: 10px; font-size: 11.5px; font-weight: 550; }
.type-tag.broadcast { background: var(--accent-bg); color: var(--accent); }
.type-tag.private { background: var(--success-bg); color: var(--success); }
.type-tag.group { background: var(--warning-bg); color: var(--warning); }

.action-link { font-size: 12.5px; font-weight: 500; color: var(--accent); cursor: pointer; padding: 4px 8px; border-radius: 4px; background: none; border: none; font-family: var(--font-cn); }
.action-link:hover { background: var(--surface); }
.action-link:disabled { color: var(--text-3); cursor: not-allowed; background: none; }
.action-link.danger { color: var(--danger); }
.action-link.danger:hover { background: var(--danger-bg); }

/* ── Drawer (右侧抽屉) ── */
.drawer-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.3); backdrop-filter: blur(4px);
  display: flex; justify-content: flex-end; z-index: 500;
}
.drawer-panel {
  background: var(--white); width: 500px; max-width: 100vw; height: 100vh;
  box-shadow: var(--shadow-dropdown); display: flex; flex-direction: column;
  animation: slideIn 0.18s ease-out; font-family: var(--font-cn);
}
@keyframes slideIn {
  from { transform: translateX(40px); opacity: 0; }
  to { transform: translateX(0); opacity: 1; }
}
.drawer-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 20px 24px; border-bottom: 1px solid var(--border-light);
}
.drawer-header h3 { font-size: 16px; font-weight: 600; }
.drawer-body { padding: 24px; overflow-y: auto; flex: 1; display: flex; flex-direction: column; }
.btn-icon {
  width: 32px; height: 32px; border: none; border-radius: var(--radius-sm);
  background: transparent; color: var(--text-3); cursor: pointer;
  display: flex; align-items: center; justify-content: center;
}
.btn-icon:hover { background: var(--surface); color: var(--text); }
.player-info { margin-bottom: 20px; }
.info-row { display: flex; gap: 12px; margin-bottom: 10px; font-size: 13px; }
.info-label { width: 80px; flex-shrink: 0; color: var(--text-3); font-size: 13px; }
.cell-sub { color: var(--text-3); }
.ellipsis { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; min-width: 0; }
.audio-player { width: 100%; margin-bottom: 16px; }
.audio-empty {
  display: flex; align-items: center; justify-content: center; gap: 8px;
  padding: 24px; background: var(--surface); border-radius: var(--radius-md);
  color: var(--text-3); font-size: 13px; margin-bottom: 16px;
}
.drawer-footer {
  display: flex; justify-content: flex-end; gap: 12px;
  padding-top: 16px; margin-top: auto; border-top: 1px solid var(--border-light);
}
.drawer-footer .ctrl { height: 36px; padding: 0 18px; }
</style>

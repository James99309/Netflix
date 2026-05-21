<template>
  <div class="alarms-page">
    <!-- Page Header -->
    <div class="page-header">
      <h1 class="page-title">实时告警</h1>
      <div class="header-stats">
        <div class="stat-chip danger">
          <AlertTriangle :size="14" />
          <span>待处理</span>
          <span class="stat-num">{{ stats.pending }}</span>
        </div>
        <div class="stat-chip">
          <Clock :size="14" />
          <span>24 小时</span>
          <span class="stat-num">{{ stats.last_24h }}</span>
        </div>
        <button class="btn-secondary" @click="loadAll">
          <RefreshCw :size="16" />
          刷新
        </button>
      </div>
    </div>

    <!-- Filter Bar -->
    <div class="filter-bar">
      <NfSelect
        v-model="filters.device_type"
        :options="deviceTypeOptions"
        placeholder="全部设备类型"
        compact
        class="filter-select"
      />
      <div class="search-input-wrap">
        <Search :size="16" class="search-icon" />
        <input
          v-model="filters.sn"
          type="text"
          class="search-input"
          placeholder="设备 SN"
          @keyup.enter="applyFilters"
        />
      </div>
      <input
        v-model="filters.since"
        type="datetime-local"
        class="date-input"
        @change="applyFilters"
      />
      <span class="date-sep">—</span>
      <input
        v-model="filters.until"
        type="datetime-local"
        class="date-input"
        @change="applyFilters"
      />
      <button class="btn-secondary btn-compact" @click="applyFilters">查询</button>
      <button class="btn-link" @click="resetFilters">重置</button>
    </div>

    <!-- G-031: 抑制 Tab -->
    <div class="g031-suppress-tabs">
      <button :class="['g031-stab', { active: suppressTab === 'hidden' }]" @click="switchSuppressTab('hidden')">未屏蔽</button>
      <button :class="['g031-stab', { active: suppressTab === 'all' }]" @click="switchSuppressTab('all')">全部</button>
      <button :class="['g031-stab', { active: suppressTab === 'only' }]" @click="switchSuppressTab('only')">已屏蔽</button>
      <span v-if="suppressTab !== 'hidden'" class="g031-stab-hint">已屏蔽告警来自降噪规则, 默认不参与健康度算分</span>
    </div>

    <!-- Data Table -->
    <div class="data-table">
      <div class="table-header">
        <span>等级</span>
        <span>设备名称</span>
        <span>设备类型</span>
        <span>设备 SN</span>
        <span>告警类型</span>
        <span class="text-right">次数</span>
        <span>所属系统</span>
        <span>位置描述</span>
        <span>最近活动</span>
        <span>状态</span>
        <span class="text-right">操作</span>
      </div>

      <template v-if="alarms.length > 0">
        <div v-for="a in alarms" :key="a.id" :class="['table-row', { 'row-suppressed': a.suppressed_by }]">
          <div class="table-cell">
            <span class="level-badge" :style="alarmLevelStyle(a.level)">
              {{ alarmLevelLabel(a.level) }}
            </span>
            <!-- G-031: 抑制标签 + 根因链 -->
            <span v-if="a.suppressed_by" :class="['suppress-tag', 'sr-' + a.suppressed_reason]" :title="'来自降噪规则 #' + a.suppressed_by">
              {{ suppressReasonLabel(a.suppressed_reason) }}
            </span>
            <span v-if="a.correlation_root" class="corr-link" :title="'根因告警'">
              -&gt; #{{ a.correlation_root }}
            </span>
          </div>
          <div class="table-cell name-col">{{ a.product_name || '—' }}</div>
          <div class="table-cell">{{ deviceTypeLabel(a.device_type) }}</div>
          <div class="table-cell font-num">{{ a.device_name || '—' }}</div>
          <div class="table-cell">
            <span class="alarm-code font-num">[{{ a.alarm_type }}]</span>
            {{ a.alarm_name || '—' }}
          </div>
          <div class="table-cell num-col text-right">{{ a.alarm_times }}</div>
          <div class="table-cell">{{ a.system_id ? `系统 ${a.system_id}` : '—' }}</div>
          <div class="table-cell location-col">{{ a.location_desc || '—' }}</div>
          <div class="table-cell time-col">
            <div class="time-primary">{{ formatRelative(a.updated_at || a.created_at) }}</div>
            <div v-if="a.alarm_times > 1" class="time-secondary" :title="'首次发生 ' + a.created_at">
              首次 {{ formatRelative(a.created_at) }}
            </div>
          </div>
          <div class="table-cell">
            <span class="status-text" :style="{ color: alarmStatusColor(a.status) }">
              {{ alarmStatusLabel(a.status) }}
            </span>
          </div>
          <div class="table-cell table-actions">
            <button
              v-if="a.status === 'pending'"
              class="action-link"
              @click="claim(a)"
            >认领</button>
            <button class="action-link danger" @click="openClose(a)">完成</button>
          </div>
        </div>
      </template>

      <div v-else class="empty-state">
        <ShieldCheck :size="48" class="empty-icon" />
        <p>{{ loading ? '加载中…' : '暂无待处理告警' }}</p>
      </div>
    </div>

    <!-- Pagination -->
    <div class="pagination" v-if="total > 0">
      <span class="pagination-info">共计 <span class="font-num">{{ total }}</span> 条</span>
      <div class="pagination-controls">
        <button class="page-btn" :disabled="page <= 1" @click="changePage(page - 1)">
          <ChevronLeft :size="16" />
        </button>
        <span class="page-info font-num">{{ page }} / {{ totalPages }}</span>
        <button class="page-btn" :disabled="page >= totalPages" @click="changePage(page + 1)">
          <ChevronRight :size="16" />
        </button>
      </div>
    </div>

    <!-- Close Confirm -->
    <NfConfirm
      v-model:visible="closeFlow.visible.value"
      :title="closeFlow.title"
      :message="closeFlow.buildMessage()"
      :confirm-text="closeFlow.confirmText"
      @confirm="closeFlow.onConfirm"
    />
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch } from 'vue'
import {
  AlertTriangle, Clock, RefreshCw, Search, ShieldCheck,
  ChevronLeft, ChevronRight,
} from 'lucide-vue-next'
import { api } from '../api'
import NfConfirm from '../components/NfConfirm.vue'
import NfSelect from '../components/NfSelect.vue'
import { useConfirmFlow } from '../composables/useConfirmFlow'
import { formatRelative } from '../utils/formatDate'
import {
  DEVICE_TYPES_FOR_ALARM,
  alarmLevelLabel,
  alarmLevelStyle,
  alarmStatusLabel,
  alarmStatusColor,
  deviceTypeLabel,
} from '../utils/constants'
import { useProjectStore } from '../stores/project'

const projectStore = useProjectStore()

const alarms = ref([])
const total = ref(0)
const page = ref(1)
// G-031: 抑制 Tab (hidden=未屏蔽 / all=全部 / only=已屏蔽)
const suppressTab = ref('hidden')
function switchSuppressTab(v) {
  suppressTab.value = v
  page.value = 1
  loadAlarms()
}
function suppressReasonLabel(r) {
  return {
    flapping: '抖动',
    storm: '风暴',
    maintenance: '维护',
    silence: '静默',
    correlation: '关联',
    rate_limit: '限频',
  }[r] || r
}
const pageSize = ref(20)
const loading = ref(false)
const stats = ref({ pending: 0, handled: 0, last_24h: 0 })

const filters = reactive({
  device_type: '',
  sn: '',
  since: '',
  until: '',
})

const deviceTypeOptions = [
  { value: '', label: '全部设备类型' },
  ...DEVICE_TYPES_FOR_ALARM,
]

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize.value)))

async function loadAlarms() {
  loading.value = true
  try {
    const params = new URLSearchParams()
    params.set('real_time', '1')
    params.set('page', String(page.value))
    params.set('page_size', String(pageSize.value))
    if (filters.device_type) params.set('device_type', filters.device_type)
    if (filters.sn) params.set('sn', filters.sn)
    if (filters.since) params.set('since', new Date(filters.since).toISOString())
    if (filters.until) params.set('until', new Date(filters.until).toISOString())
    if (projectStore.currentProjectId) params.set('project_id', projectStore.currentProjectId)
    // G-031: 抑制筛选 (默认隐藏被抑制告警)
    if (suppressTab.value === 'hidden') params.set('suppress', 'hidden')
    else if (suppressTab.value === 'only') params.set('suppress', 'only')

    const data = await api.get(`/api/alarms?${params.toString()}`)
    alarms.value = data.items || []
    total.value = data.total || 0
  } finally {
    loading.value = false
  }
}

async function loadStats() {
  stats.value = await api.get('/api/alarms/stats' + (projectStore.currentProjectId ? '?project_id=' + projectStore.currentProjectId : ''))
}

function loadAll() {
  loadAlarms()
  loadStats()
}

watch(() => projectStore.currentProjectId, () => { loadAll() })

function applyFilters() {
  page.value = 1
  loadAlarms()
}

function resetFilters() {
  filters.device_type = ''
  filters.sn = ''
  filters.since = ''
  filters.until = ''
  page.value = 1
  loadAlarms()
}

function changePage(p) {
  if (p < 1 || p > totalPages.value) return
  page.value = p
  loadAlarms()
}

const closeFlow = useConfirmFlow({
  title: '完成告警',
  confirmText: '确认完成',
  message: (a) => `确认将「[${a.alarm_type}] ${a.alarm_name}」标记为已处理？`,
  action: async (a) => {
    await api.post(`/api/alarms/${a.id}/handle`, { status: 'handled', note: '手动处理' })
    loadAll()
  },
})

function openClose(a) {
  closeFlow.open(a)
}

async function claim(a) {
  await api.post(`/api/alarms/${a.id}/handle`, { status: 'processing' })
  loadAll()
}

onMounted(loadAll)
</script>

<style scoped>
.alarms-page { padding: 24px 32px; }

/* Page Header */
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
}
.page-title {
  font-size: 24px;
  font-weight: 600;
  color: var(--text);
  display: flex;
  align-items: center;
  gap: 12px;
}
.page-title::before {
  content: '';
  width: 4px;
  height: 28px;
  background: var(--accent);
  border-radius: 2px;
}
.header-stats {
  display: flex;
  align-items: center;
  gap: 12px;
}
.stat-chip {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 14px;
  border-radius: var(--radius-btn);
  background: var(--white);
  border: 1px solid var(--border);
  font-size: 13px;
  color: var(--text-2);
}
.stat-chip.danger { color: var(--danger); background: var(--danger-bg); border-color: transparent; }
.stat-num { font-family: var(--font-num); font-weight: 600; color: var(--text); }
.stat-chip.danger .stat-num { color: var(--danger); }

/* Buttons */
.btn-secondary {
  height: 40px;
  padding: 0 20px;
  background: var(--white);
  color: var(--text-2);
  border: 1px solid var(--border);
  border-radius: var(--radius-btn);
  font-size: 14px;
  font-weight: 450;
  font-family: var(--font-cn);
  cursor: pointer;
  transition: all var(--duration) var(--ease);
  display: inline-flex;
  align-items: center;
  gap: 8px;
}
.btn-secondary:hover { background: var(--surface-hover); color: var(--text); border-color: var(--text-3); }
.btn-secondary.btn-compact { height: 36px; padding: 0 16px; }
.btn-link {
  background: none;
  border: none;
  color: var(--text-3);
  font-size: 13px;
  cursor: pointer;
  font-family: var(--font-cn);
  padding: 4px 8px;
}
.btn-link:hover { color: var(--text); }

/* Filter Bar */
.filter-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
  flex-wrap: wrap;
}
.filter-select { min-width: 160px; }
.search-input-wrap {
  position: relative;
  width: 220px;
}
.search-icon {
  position: absolute;
  left: 12px;
  top: 50%;
  transform: translateY(-50%);
  color: var(--text-3);
}
.search-input {
  width: 100%;
  height: 36px;
  padding: 0 12px 0 36px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--bg);
  color: var(--text);
  font-size: 13px;
  font-family: var(--font-cn);
  outline: none;
  transition: border-color 0.2s;
}
.search-input:focus { border-color: var(--accent); }

.date-input {
  height: 36px;
  padding: 0 12px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--bg);
  color: var(--text);
  font-size: 13px;
  font-family: var(--font-num);
  outline: none;
}
.date-input:focus { border-color: var(--accent); }
.date-sep { color: var(--text-3); font-size: 13px; }

/* Data Table */
.data-table { width: 100%; }
.table-header {
  display: grid;
  grid-template-columns: 70px 1.2fr 100px 130px 1.4fr 60px 100px 1.1fr 120px 80px 110px;
  padding: 12px 16px;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-3);
  letter-spacing: 0.3px;
  border-bottom: 1px solid var(--border);
}
.table-row {
  display: grid;
  grid-template-columns: 70px 1.2fr 100px 130px 1.4fr 60px 100px 1.1fr 120px 80px 110px;
  align-items: center;
  padding: 14px 16px;
  border-bottom: 1px solid var(--border-light);
  transition: background var(--duration) var(--ease);
}
.table-row:hover { background: var(--surface-hover); }
.table-cell {
  font-size: 14px;
  color: var(--text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.table-cell.num-col {
  font-family: var(--font-num);
  color: var(--text-3);
}
.table-cell.name-col { font-weight: 500; }
.font-num { font-family: var(--font-num); }
.location-col { color: var(--text-2); }
.time-col { color: var(--text-2); font-size: 13px; line-height: 1.35; }
.time-col .time-primary { color: var(--text-1); font-weight: 500; }
.time-col .time-secondary { color: var(--text-3); font-size: 11px; margin-top: 2px; }
.text-right { text-align: right; }

.alarm-code {
  color: var(--text-3);
  font-size: 12px;
  margin-right: 4px;
}
.level-badge {
  display: inline-block;
  padding: 3px 10px;
  border-radius: 10px;
  font-size: 12px;
  font-weight: 600;
}
.status-text { font-size: 13px; font-weight: 500; }

/* Table actions */
.table-actions {
  display: flex;
  align-items: center;
  gap: 4px;
  justify-content: flex-end;
  white-space: nowrap;
}
.action-link {
  font-size: 13px;
  font-weight: 500;
  color: var(--accent);
  cursor: pointer;
  padding: 4px 10px;
  border-radius: 6px;
  transition: all var(--duration) var(--ease);
  background: none;
  border: none;
  font-family: var(--font-cn);
}
.action-link:hover { background: var(--accent-bg); }

/* Empty state */
.empty-state {
  padding: 80px 20px;
  text-align: center;
  color: var(--text-3);
}
.empty-icon { margin-bottom: 16px; opacity: 0.4; }
.empty-state p { font-size: 14px; }

/* Pagination */
.pagination {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20px 16px 0;
}
.pagination-info { font-size: 13px; color: var(--text-3); }
.pagination-controls {
  display: flex;
  align-items: center;
  gap: 12px;
}
.page-btn {
  width: 32px;
  height: 32px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--white);
  color: var(--text-2);
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  transition: all var(--duration) var(--ease);
}
.page-btn:hover:not(:disabled) { background: var(--surface-hover); color: var(--text); }
.page-btn:disabled { opacity: 0.4; cursor: not-allowed; }
.page-info { font-size: 13px; color: var(--text-2); }

/* G-031: 抑制 Tab */
.g031-suppress-tabs {
  display: flex;
  gap: 4px;
  align-items: center;
  padding: 8px 0;
  border-bottom: 1px solid var(--border-light);
  margin-bottom: 8px;
}
.g031-stab {
  padding: 6px 14px;
  font-size: 12px;
  color: var(--text-3);
  background: none;
  border: 1px solid transparent;
  border-radius: 4px;
  cursor: pointer;
}
.g031-stab:hover { color: var(--text-2); }
.g031-stab.active {
  background: var(--accent-bg);
  color: var(--accent);
  font-weight: 600;
}
.g031-stab-hint {
  margin-left: 12px;
  font-size: 12px;
  color: var(--text-3);
}
.table-row.row-suppressed {
  opacity: 0.55;
  background: var(--surface-2);
}
.suppress-tag {
  display: inline-block;
  margin-left: 6px;
  padding: 1px 6px;
  font-size: 10px;
  border-radius: 3px;
  background: #e5e7eb;
  color: #6b7280;
  cursor: help;
}
.suppress-tag.sr-flapping    { background: #e0e7ff; color: #4338ca; }
.suppress-tag.sr-storm       { background: #fee2e2; color: #b91c1c; }
.suppress-tag.sr-maintenance { background: #fef3c7; color: #b45309; }
.suppress-tag.sr-silence     { background: #f3e8ff; color: #7e22ce; }
.suppress-tag.sr-correlation { background: #ccfbf1; color: #0f766e; }
.suppress-tag.sr-rate_limit  { background: #fce7f3; color: #be185d; }
.corr-link {
  display: inline-block;
  margin-left: 4px;
  font-size: 11px;
  color: var(--accent);
  cursor: help;
  font-variant-numeric: tabular-nums;
}
</style>

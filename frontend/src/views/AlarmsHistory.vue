<template>
  <div class="alarms-page">
    <!-- Page Header -->
    <div class="page-header">
      <h1 class="page-title">历史告警</h1>
      <div class="header-stats">
        <div class="stat-chip">
          <History :size="14" />
          <span>共</span>
          <span class="stat-num">{{ total }}</span>
          <span>条</span>
        </div>
        <button class="btn-secondary" @click="handleExport">
          <Download :size="16" />
          导出
        </button>
        <button class="btn-secondary" @click="loadAlarms">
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
      <NfSelect
        v-model="filters.status"
        :options="statusOptions"
        placeholder="全部状态"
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
        <span>发生时间</span>
        <span>完结时间</span>
        <span>状态</span>
        <span>处理人</span>
      </div>

      <template v-if="alarms.length > 0">
        <div v-for="a in alarms" :key="a.id" class="table-row">
          <div class="table-cell">
            <span class="level-badge" :style="alarmLevelStyle(a.level)">
              {{ alarmLevelLabel(a.level) }}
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
          <div class="table-cell time-col">{{ formatDate(a.created_at, 'YYYY-MM-DD HH:mm') }}</div>
          <div class="table-cell time-col">{{ a.handled_at ? formatDate(a.handled_at, 'YYYY-MM-DD HH:mm') : '—' }}</div>
          <div class="table-cell">
            <span class="status-text" :style="{ color: alarmStatusColor(a.status) }">
              {{ alarmStatusLabel(a.status) }}
            </span>
          </div>
          <div class="table-cell">{{ a.handled_by_name || '—' }}</div>
        </div>
      </template>

      <div v-else class="empty-state">
        <History :size="48" class="empty-icon" />
        <p>{{ loading ? '加载中…' : '暂无告警记录' }}</p>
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
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch } from 'vue'
import {
  History, RefreshCw, Search, Download,
  ChevronLeft, ChevronRight,
} from 'lucide-vue-next'
import { api, download } from '../api'
import NfSelect from '../components/NfSelect.vue'
import { formatDate } from '../utils/formatDate'
import {
  DEVICE_TYPES_FOR_ALARM,
  ALARM_STATUSES,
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
const pageSize = ref(20)
const loading = ref(false)

const filters = reactive({
  device_type: '',
  status: '',
  sn: '',
  since: '',
  until: '',
})

const deviceTypeOptions = [
  { value: '', label: '全部设备类型' },
  ...DEVICE_TYPES_FOR_ALARM,
]

const statusOptions = [
  { value: '', label: '全部状态' },
  ...ALARM_STATUSES.map((s) => ({ value: s.value, label: s.label })),
]

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize.value)))

async function handleExport() {
  const params = new URLSearchParams()
  if (filters.status) params.set('status', filters.status)
  if (filters.device_type) params.set('device_type', filters.device_type)
  if (filters.since) params.set('since', filters.since)
  if (filters.until) params.set('until', filters.until)
  const qs = params.toString()
  await download('/api/alarms/export' + (qs ? '?' + qs : ''))
}

async function loadAlarms() {
  loading.value = true
  try {
    const params = new URLSearchParams()
    params.set('page', String(page.value))
    params.set('page_size', String(pageSize.value))
    if (filters.device_type) params.set('device_type', filters.device_type)
    if (filters.status) params.set('status', filters.status)
    if (filters.sn) params.set('sn', filters.sn)
    if (filters.since) params.set('since', new Date(filters.since).toISOString())
    if (filters.until) params.set('until', new Date(filters.until).toISOString())
    if (projectStore.currentProjectId) params.set('project_id', projectStore.currentProjectId)

    const data = await api.get(`/api/alarms?${params.toString()}`)
    alarms.value = data.items || []
    total.value = data.total || 0
  } finally {
    loading.value = false
  }
}

watch(() => projectStore.currentProjectId, () => { loadAlarms() })

function applyFilters() {
  page.value = 1
  loadAlarms()
}

function resetFilters() {
  filters.device_type = ''
  filters.status = ''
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

onMounted(loadAlarms)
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
.stat-num { font-family: var(--font-num); font-weight: 600; color: var(--text); }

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
.filter-select { min-width: 140px; }
.search-input-wrap {
  position: relative;
  width: 200px;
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

/* Data Table — 12 columns */
.data-table { width: 100%; }
.table-header {
  display: grid;
  grid-template-columns: 60px 1fr 90px 120px 1.3fr 55px 90px 1fr 115px 115px 75px 90px;
  padding: 12px 16px;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-3);
  letter-spacing: 0.3px;
  border-bottom: 1px solid var(--border);
}
.table-row {
  display: grid;
  grid-template-columns: 60px 1fr 90px 120px 1.3fr 55px 90px 1fr 115px 115px 75px 90px;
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
.time-col { color: var(--text-2); font-size: 12px; font-family: var(--font-num); }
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
</style>

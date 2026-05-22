<!--
  AlarmCenterHistory.vue — 告警中心 / 历史 (v0.6 B.13)
  仅显示终态 (resolved + closed + ignored), 与 Realtime 互补
  layout: PageLayout (#top=breadcrumb+filter; default=table; #bottom=分页吸底)
  过滤: 状态 tabs / 系统多选 / 严重度 / 时间范围 (chips + 自定义) / 设备名 / 导出 xlsx
  只读: 不带状态机操作, 只有 详情 跳转
-->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[
        { label: 'NetFlex', to: '/' },
        { label: '告警中心', to: '/alarm-center' },
        { label: '历史告警' },
      ]" />

      <AlarmFilterBar
        v-model="filters"
        :systems="systems"
        :status-opts="statusOpts"
        show-statuses
        show-severities
        show-systems
      >
        <template #trailing>
          <!-- 时间范围 chips -->
          <div class="range-chips">
            <button
              v-for="r in rangeOpts" :key="r.value"
              class="chip" :class="{ active: dateRange === r.value }"
              @click="setRange(r.value)"
            >{{ r.label }}</button>
          </div>

          <!-- 自定义时间面板 -->
          <div v-if="dateRange === 'custom'" class="date-range-panel">
            <input type="date" v-model="customSince" class="date-inp" />
            <span class="dash">—</span>
            <input type="date" v-model="customUntil" class="date-inp" />
          </div>

          <!-- 设备名搜索 -->
          <input
            v-model="searchSn"
            type="text"
            class="search-inp"
            placeholder="设备名 (精确)"
            @keyup.enter="reload"
          />

          <!-- 导出 -->
          <button class="btn-export" :disabled="exporting" @click="doExport">
            <Download :size="13" :class="{ spinning: exporting }" />
            {{ exporting ? '导出中…' : '导出 xlsx' }}
          </button>

          <button class="btn-refresh" @click="reload" :disabled="loading">
            <RefreshCw :size="13" :class="{ spinning: loading }" /> 刷新
          </button>
        </template>
      </AlarmFilterBar>
    </template>

    <div class="table-wrap">
      <table class="alarm-table">
        <thead>
          <tr>
            <th class="th-sev">严重度</th>
            <th class="th-status">状态</th>
            <th>告警名称</th>
            <th>设备</th>
            <th>系统</th>
            <th class="th-time">告警时间</th>
            <th class="th-time">结束时间</th>
            <th class="th-user">处理人</th>
            <th class="th-act">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="loading"><td colspan="9" class="empty">加载中…</td></tr>
          <tr v-else-if="!alarms.length"><td colspan="9" class="empty">没有符合条件的历史告警</td></tr>
          <tr
            v-else
            v-for="a in alarms" :key="a.id"
            :class="`row-sev-${sevOf(a)}`"
          >
            <td>
              <span class="sev-dot" :class="`sev-${sevOf(a)}`"></span>
              <span class="sev-lbl">{{ sevLabel(sevOf(a)) }}</span>
            </td>
            <td>
              <span class="status-chip" :class="`st-${a.status}`">{{ statusLabel(a.status) }}</span>
            </td>
            <td class="cell-msg">
              <div class="msg-main" :title="a.message || a.alarm_name || a.alarm_type">
                {{ a.message || a.alarm_name || a.alarm_type || '—' }}
              </div>
              <div v-if="a.alarm_type" class="msg-code">{{ a.alarm_type }}</div>
            </td>
            <td :title="a.device_name">{{ a.device_name || `#${a.device_id}` }}</td>
            <td>{{ sysName(a.system_id) || '—' }}</td>
            <td class="cell-time">{{ fmtShort(a.created_at) }}</td>
            <td class="cell-time">{{ fmtShort(a.handled_at) || '—' }}</td>
            <td :title="a.handled_by_name">{{ a.handled_by_name || '—' }}</td>
            <td class="cell-act">
              <button class="act-btn" @click="goDetail(a.id)">详情</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <template #bottom>
      <NfPagination
        :total="total"
        :page="page"
        :page-size="pageSize"
        @update:page="onPage"
        @update:page-size="onPageSize"
      />
    </template>
  </PageLayout>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { storeToRefs } from 'pinia'
import { useProjectStore } from '../stores/project'
import { api } from '../api'
import { RefreshCw, Download } from 'lucide-vue-next'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'
import NfPagination from '../components/NfPagination.vue'
import AlarmFilterBar from '../components/AlarmFilterBar.vue'

const router = useRouter()
const projectStore = useProjectStore()
const { systems, currentProjectId } = storeToRefs(projectStore)

// ─── filters ─────────
const filters = ref({
  statuses: [],        // 空 = 全部终态
  severities: [],      // 空 = 全部
  systemIds: [],
  suppress: '',        // 历史不用降噪过滤
})

const dateRange = ref('7d')  // today / 7d / 30d / all / custom
const customSince = ref('')
const customUntil = ref('')
const searchSn = ref('')

const rangeOpts = [
  { value: 'today', label: '今日' },
  { value: '7d',    label: '近 7 日' },
  { value: '30d',   label: '近 30 日' },
  { value: 'all',   label: '全部' },
  { value: 'custom',label: '自定义' },
]

const TERMINAL_STATUSES = ['resolved', 'closed', 'ignored']

const statusOpts = computed(() => ([
  { value: 'resolved', label: '已恢复' },
  { value: 'closed',   label: '已关闭' },
  { value: 'ignored',  label: '已忽略' },
]))

// ─── 数据 ─────────
const alarms = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const loading = ref(false)
const exporting = ref(false)

function sinceUntil() {
  // 返回 [sinceISO, untilISO] (date strings, 端点字符串比较)
  if (dateRange.value === 'all') return ['', '']
  if (dateRange.value === 'custom') {
    return [customSince.value || '', customUntil.value || '']
  }
  const now = new Date()
  const end = new Date(now.getFullYear(), now.getMonth(), now.getDate(), 23, 59, 59)
  let start = new Date(end)
  if (dateRange.value === 'today') {
    start = new Date(now.getFullYear(), now.getMonth(), now.getDate(), 0, 0, 0)
  } else if (dateRange.value === '7d') {
    start = new Date(end.getTime() - 7 * 86400 * 1000)
  } else if (dateRange.value === '30d') {
    start = new Date(end.getTime() - 30 * 86400 * 1000)
  }
  return [toISO(start), toISO(end)]
}

function toISO(d) {
  if (!d) return ''
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

function buildParams({ forExport = false } = {}) {
  const p = new URLSearchParams()
  if (!currentProjectId.value) return p
  p.set('project_id', currentProjectId.value)
  // status: 用户选了用用户的, 否则限定终态
  const selStatuses = filters.value.statuses.length
    ? filters.value.statuses.filter(s => TERMINAL_STATUSES.includes(s))
    : TERMINAL_STATUSES
  p.set('status', selStatuses.join(','))
  if (filters.value.systemIds.length) {
    p.set('system_ids', filters.value.systemIds.join(','))
  }
  if (searchSn.value.trim()) p.set('sn', searchSn.value.trim())
  const [since, until] = sinceUntil()
  if (since) p.set('since', since)
  if (until) p.set('until', until)
  if (!forExport) {
    p.set('page', page.value)
    p.set('page_size', pageSize.value)
  }
  return p
}

async function loadAlarms() {
  if (!currentProjectId.value) { alarms.value = []; total.value = 0; return }
  loading.value = true
  try {
    const res = await api.get(`/api/alarms?${buildParams()}`)
    let items = res.items || []
    if (filters.value.severities.length > 0) {
      const set = new Set(filters.value.severities)
      items = items.filter(a => set.has(sevOf(a)))
    }
    alarms.value = items
    total.value = res.total || 0
  } catch (e) {
    console.warn('[alarm-history] load failed', e)
    alarms.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

function reload() {
  page.value = 1
  loadAlarms()
}

function onPage(v) { page.value = v; loadAlarms() }
function onPageSize(v) { pageSize.value = v; page.value = 1; loadAlarms() }

function setRange(v) {
  dateRange.value = v
  if (v !== 'custom') {
    page.value = 1
    loadAlarms()
  }
}

async function doExport() {
  if (!currentProjectId.value) return
  exporting.value = true
  try {
    const url = `/api/alarms/export?${buildParams({ forExport: true })}`
    // 用 fetch 拿 blob, 因为 api.get 默认是 JSON
    const token = localStorage.getItem('netflex_token')
    const resp = await fetch(url, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    })
    if (!resp.ok) throw new Error('导出失败 ' + resp.status)
    const blob = await resp.blob()
    const ts = new Date().toISOString().slice(0, 19).replace(/[T:]/g, '').replace(/-/g, '')
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = `告警历史_${ts}.xlsx`
    document.body.appendChild(a)
    a.click()
    a.remove()
    setTimeout(() => URL.revokeObjectURL(a.href), 1000)
  } catch (e) {
    console.warn('[alarm-history] export failed', e)
    alert('导出失败: ' + (e?.message || e))
  } finally {
    exporting.value = false
  }
}

// ─── helpers (与 Realtime 同) ─────────
function sevOf(a) { return a.severity_at_create || a.level || 'medium' }
const SEV_LABEL = { critical: '严重', high: '高', medium: '中', low: '低' }
function sevLabel(v) { return SEV_LABEL[v] || v }
const STATUS_LABEL = {
  triggered: '待处理', acknowledged: '已确认', processing: '处理中',
  resolved: '已恢复', closed: '已关闭', ignored: '已忽略',
}
function statusLabel(s) { return STATUS_LABEL[s] || s }
function sysName(sid) {
  if (!sid) return ''
  const s = (systems.value || []).find(x => x.id === sid)
  return s ? s.name : ''
}
function fmtShort(iso) {
  if (!iso) return ''
  const s = String(iso).replace('T', ' ')
  return s.slice(5, 16)
}

function goDetail(id) { router.push(`/alarm-center/detail/${id}`) }

// ─── lifecycle ─────────
watch(filters, () => { page.value = 1; loadAlarms() }, { deep: true })
watch([customSince, customUntil], () => {
  if (dateRange.value === 'custom') { page.value = 1; loadAlarms() }
})
watch(currentProjectId, (v, o) => { if (v && v !== o) { page.value = 1; loadAlarms() } })

onMounted(() => {
  if (!systems.value || systems.value.length === 0) projectStore.fetchSystems?.()
  loadAlarms()
})
</script>

<style scoped>
.range-chips { display: inline-flex; gap: 4px; }
.chip {
  font-size: 12px; padding: 4px 10px;
  border: 1px solid var(--border); background: var(--white);
  border-radius: 4px; cursor: pointer; color: var(--text-2);
}
.chip:hover { background: var(--bg-2, #f3f4f6); }
.chip.active {
  background: #3b82f6; color: #fff; border-color: #3b82f6;
}

.date-range-panel {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 4px 8px; background: var(--bg-2, #f3f4f6); border-radius: 4px;
}
.date-inp {
  font-size: 12px; padding: 3px 6px;
  border: 1px solid var(--border); border-radius: 3px; background: var(--white);
  color: var(--text-2);
}
.dash { color: var(--text-3); font-size: 12px; }

.search-inp {
  font-size: 12px; padding: 5px 10px;
  border: 1px solid var(--border); border-radius: 4px; background: var(--white);
  color: var(--text); width: 140px;
}
.search-inp:focus { outline: none; border-color: #3b82f6; }

.btn-export, .btn-refresh {
  display: inline-flex; align-items: center; gap: 4px;
  font-size: 12.5px; padding: 5px 12px;
  border: 1px solid var(--border); background: var(--white);
  border-radius: 4px; cursor: pointer; color: var(--text-2);
}
.btn-export:hover:not(:disabled), .btn-refresh:hover:not(:disabled) { background: var(--bg-2, #f3f4f6); }
.btn-export:disabled, .btn-refresh:disabled { opacity: 0.55; cursor: not-allowed; }
.btn-export {
  border-color: #3b82f6; color: #3b82f6;
}
.btn-export:hover:not(:disabled) {
  background: rgba(59, 130, 246, 0.08);
}
.spinning { animation: spin 1s linear infinite; }
@keyframes spin { from { transform: rotate(0); } to { transform: rotate(360deg); } }

.table-wrap {
  background: var(--white);
  border: 1px solid var(--border-light);
  border-radius: 6px;
  overflow: hidden;
}
.alarm-table {
  width: 100%; border-collapse: collapse;
  font-size: 13px; color: var(--text);
}
.alarm-table thead th {
  background: var(--bg-2, #f8fafc);
  text-align: left; font-weight: 600; font-size: 12px;
  color: var(--text-2);
  padding: 9px 12px;
  border-bottom: 1px solid var(--border-light);
  white-space: nowrap;
}
.alarm-table tbody td {
  padding: 8px 12px;
  border-bottom: 1px solid var(--border-light);
  vertical-align: middle;
}
.alarm-table tbody tr:last-child td { border-bottom: none; }
.alarm-table tbody tr:hover { background: var(--bg-2, #f8fafc); }

.row-sev-critical { background: rgba(220, 38, 38, 0.03); }
.row-sev-high     { background: rgba(249, 115, 22, 0.02); }

.th-sev { width: 80px; }
.th-status { width: 90px; }
.th-time { width: 130px; }
.th-user { width: 100px; }
.th-act { width: 70px; text-align: right; }
.cell-time { font-family: var(--font-num, ui-monospace); color: var(--text-2); font-size: 12px; }
.cell-act { text-align: right; }

.sev-dot {
  display: inline-block; width: 7px; height: 7px; border-radius: 50%;
  margin-right: 5px; vertical-align: middle; background: #9ca3af;
}
.sev-dot.sev-critical { background: #dc2626; }
.sev-dot.sev-high     { background: #f97316; }
.sev-dot.sev-medium   { background: #f59e0b; }
.sev-dot.sev-low      { background: #3b82f6; }
.sev-lbl { font-size: 12px; color: var(--text-2); }

.status-chip {
  display: inline-block; padding: 2px 8px;
  border-radius: 10px; font-size: 11px; font-weight: 600;
  background: var(--bg-2, #f3f4f6); color: var(--text-2);
}
.status-chip.st-resolved { background: #dcfce7; color: #15803d; }
.status-chip.st-closed   { background: #e5e7eb; color: #4b5563; }
.status-chip.st-ignored  { background: #f3f4f6; color: #6b7280; }

.cell-msg .msg-main {
  font-weight: 500; color: var(--text);
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  max-width: 360px;
}
.cell-msg .msg-code {
  font-size: 11px; color: var(--text-3);
  font-family: var(--font-num, ui-monospace);
}

.act-btn {
  font-size: 12px; padding: 3px 10px;
  border: 1px solid var(--border); background: var(--white);
  border-radius: 4px; cursor: pointer; color: var(--text-2);
}
.act-btn:hover { background: var(--bg-2, #f3f4f6); border-color: #3b82f6; color: #3b82f6; }

.empty { text-align: center; padding: 40px 12px; color: var(--text-3); font-size: 13px; }
</style>

<!--
  AlarmCenterRealtime.vue — 实时告警 (v0.6 B.12, 2026-05-22)
  五态状态机操作 + system/severity/降噪过滤 + SSE 实时刷新
  状态机: triggered → acknowledged → processing → resolved → closed (+ ignored 旁路)
  layout: PageLayout (#top=breadcrumb+filter; default=table; #bottom=分页吸底)
-->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[
        { label: 'NetFlex', to: '/' },
        { label: '告警中心', to: '/alarm-center' },
        { label: '实时告警' },
      ]" />
      <AlarmFilterBar
        v-model="filters"
        :systems="systems"
        :status-opts="statusOpts"
        show-statuses
        show-severities
        show-systems
        show-suppress
      >
        <template #trailing>
          <span class="sse-indicator" :class="`sse-${sseStatus}`" :title="sseTip">
            <Wifi :size="12" />
            SSE: {{ sseLabel }}
          </span>
          <button class="btn-refresh" @click="reload" :disabled="loading">
            <RefreshCw :size="13" :class="{ spinning: loading }" /> 刷新
          </button>
        </template>
      </AlarmFilterBar>
    </template>

    <!-- 表格 (随主滚动条走, 分页器吸底, 不嵌套 overflow) -->
    <div class="table-wrap">
      <table class="alarm-table">
        <thead>
          <tr>
            <th style="width: 90px">严重度</th>
            <th style="width: 130px">时间</th>
            <th style="width: 120px">系统</th>
            <th style="width: 140px">设备</th>
            <th>告警</th>
            <th style="width: 160px">位置</th>
            <th style="width: 100px">状态</th>
            <th style="width: 260px">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="loading && alarms.length === 0">
            <td colspan="8" class="row-empty">加载中…</td>
          </tr>
          <tr v-else-if="alarms.length === 0">
            <td colspan="8" class="row-empty">当前无告警</td>
          </tr>
          <tr
            v-for="a in alarms" :key="a.id"
            class="alarm-row"
            :class="{
              [`sev-row-${sevOf(a)}`]: true,
              suppressed: !!a.suppressed_by,
            }"
          >
            <td>
              <span class="sev-cell" :class="`sev-${sevOf(a)}`">
                <span class="sev-dot" :class="`sev-dot-${sevOf(a)}`"></span>
                {{ sevLabel(sevOf(a)) }}
              </span>
            </td>
            <td class="cell-time">{{ fmtShort(a.created_at) }}</td>
            <td>{{ sysName(a.system_id) || '—' }}</td>
            <td>
              <span class="device-cell">{{ a.device_name || a.device_id || '—' }}</span>
              <div class="cell-sub" v-if="a.device_type">{{ a.device_type }}</div>
            </td>
            <td>
              <div class="alarm-name">{{ a.alarm_name || a.alarm_type }}</div>
              <div class="cell-sub mono">{{ a.alarm_type }}<span v-if="a.alarm_times && a.alarm_times > 1"> · ×{{ a.alarm_times }}</span></div>
            </td>
            <td class="cell-loc">{{ a.location_desc || '—' }}</td>
            <td>
              <span class="status-cell" :class="`status-${a.status}`">{{ statusLabel(a.status) }}</span>
              <div class="cell-sub" v-if="a.handled_by_name">{{ a.handled_by_name }}</div>
              <span class="badge-suppressed" v-if="a.suppressed_by" :title="`被压: ${a.suppressed_reason || ''}`">
                <Volume2 :size="11" /> 被压
              </span>
            </td>
            <td class="cell-actions">
              <button v-if="a.status === 'triggered'" class="act act-primary" @click="doAction(a, 'acknowledge')">认领</button>
              <button v-if="a.status === 'acknowledged'" class="act act-primary" @click="doAction(a, 'start_processing')">开始处理</button>
              <button v-if="['triggered','acknowledged','processing'].includes(a.status)"
                      class="act act-success" @click="doAction(a, 'resolve')">标记已恢复</button>
              <button v-if="a.status === 'triggered'" class="act act-ghost" @click="doIgnore(a)">忽略</button>
              <button class="act act-link" @click="goDetail(a.id)">详情</button>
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
        @update:page="(v) => { page = v; loadAlarms() }"
        @update:pageSize="(v) => { pageSize = v; page = 1; loadAlarms() }"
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
import { RefreshCw, Wifi, Volume2 } from 'lucide-vue-next'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'
import NfPagination from '../components/NfPagination.vue'
import AlarmFilterBar from '../components/AlarmFilterBar.vue'
import { useAlarmSSE } from '../composables/useAlarmSSE'

const router = useRouter()
const projectStore = useProjectStore()
const { systems, currentProjectId } = storeToRefs(projectStore)

const filters = ref({
  statuses: [],         // 空 = 全部 (active 3 态)
  severities: [],       // 空 = 全部
  systemIds: [],        // 空 = 全部
  suppress: 'hidden',   // 默认隐藏被压
})

const alarms = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const loading = ref(false)

const statusCounts = ref({ triggered: 0, acknowledged: 0, processing: 0 })

const statusOpts = computed(() => ([
  { value: 'triggered',    label: '待处理', count: statusCounts.value.triggered },
  { value: 'acknowledged', label: '已确认', count: statusCounts.value.acknowledged },
  { value: 'processing',   label: '处理中', count: statusCounts.value.processing },
]))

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

async function loadAlarms() {
  if (!currentProjectId.value) { alarms.value = []; total.value = 0; return }
  loading.value = true
  try {
    const params = new URLSearchParams()
    params.set('project_id', currentProjectId.value)
    params.set('page', page.value)
    params.set('page_size', pageSize.value)
    if (filters.value.statuses.length === 0) {
      params.set('real_time', '1')
    } else {
      params.set('status', filters.value.statuses.join(','))
    }
    if (filters.value.systemIds.length > 0) {
      params.set('system_ids', filters.value.systemIds.join(','))
    }
    if (filters.value.suppress) {
      params.set('suppress', filters.value.suppress === 'mark' ? '' : filters.value.suppress)
    }
    const res = await api.get(`/api/alarms?${params}`)
    let items = res.items || []
    if (filters.value.severities.length > 0) {
      const set = new Set(filters.value.severities)
      items = items.filter(a => set.has(sevOf(a)))
    }
    alarms.value = items
    total.value = res.total || 0
  } catch (e) {
    console.warn('[alarm-realtime] load failed', e)
    alarms.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

async function loadStats() {
  if (!currentProjectId.value) return
  try {
    const res = await api.get(`/api/alarms/stats?project_id=${currentProjectId.value}`)
    statusCounts.value = {
      triggered: res.triggered || 0,
      acknowledged: res.acknowledged || 0,
      processing: res.processing || 0,
    }
  } catch { /* ignore */ }
}

function reload() { loadAlarms(); loadStats() }

async function doAction(a, action) {
  try {
    let url = ''
    if (action === 'acknowledge') url = `/api/alarms/${a.id}/acknowledge`
    else if (action === 'start_processing') url = `/api/alarms/${a.id}/start`
    else if (action === 'resolve') url = `/api/alarms/${a.id}/resolve`
    else return
    await api.post(url, {})
    reload()
  } catch (e) {
    alert(`操作失败: ${e?.message || e}`)
  }
}

async function doIgnore(a) {
  const reason = window.prompt('忽略原因 (必填):', '')
  if (!reason || !reason.trim()) return
  try {
    await api.post(`/api/alarms/${a.id}/ignore`, { reason: reason.trim() })
    reload()
  } catch (e) {
    alert(`忽略失败: ${e?.message || e}`)
  }
}

function goDetail(id) { router.push(`/alarm-center/detail/${id}`) }

const { sseStatus } = useAlarmSSE(currentProjectId, () => { reload() })
const sseLabel = computed(() => ({
  connected: '已连接', connecting: '连接中', error: '断线', disconnected: '未连接',
}[sseStatus.value] || sseStatus.value))
const sseTip = computed(() => `SSE 状态: ${sseStatus.value}`)

watch(filters, () => { page.value = 1; loadAlarms() }, { deep: true })

onMounted(() => {
  if (!systems.value || systems.value.length === 0) projectStore.fetchSystems?.()
  loadAlarms()
  loadStats()
})
</script>

<style scoped>
.sse-indicator {
  display: inline-flex; align-items: center; gap: 4px;
  font-size: 12px;
  padding: 3px 8px;
  border-radius: 10px;
  background: var(--surface, #f1f5f9);
  color: var(--text-3, #6b7280);
}
.sse-indicator.sse-connected { background: #dcfce7; color: #15803d; }
.sse-indicator.sse-connecting { background: #fef9c3; color: #a16207; }
.sse-indicator.sse-error { background: #fee2e2; color: #b91c1c; }

.btn-refresh {
  display: inline-flex; align-items: center; gap: 4px;
  font-size: 12.5px; padding: 4px 10px;
  border: 1px solid var(--border, #d1d5db);
  background: var(--white, #fff);
  border-radius: 4px; cursor: pointer;
  color: var(--text-2, #4b5563);
}
.btn-refresh:hover:not(:disabled) { border-color: var(--primary, #2563eb); color: var(--primary, #2563eb); }
.btn-refresh:disabled { opacity: 0.6; cursor: not-allowed; }
.spinning { animation: spin 1s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

.table-wrap {
  background: var(--white, #fff);
  border: 1px solid var(--border-light, #e5e7eb);
  border-radius: 6px;
}
.alarm-table {
  width: 100%; border-collapse: collapse;
  font-size: 13px;
}
.alarm-table thead {
  position: sticky; top: 0; z-index: 1;
  background: var(--surface, #f8fafc);
}
.alarm-table th {
  text-align: left;
  padding: 9px 12px;
  font-weight: 600; font-size: 12px;
  color: var(--text-3, #6b7280);
  border-bottom: 1px solid var(--border, #e5e7eb);
}
.alarm-table td {
  padding: 10px 12px;
  vertical-align: top;
  border-bottom: 1px solid var(--border-light, #f1f5f9);
  color: var(--text, #1f2937);
}
.alarm-row:hover { background: var(--surface-hover, rgba(0,0,0,0.02)); }
.alarm-row.suppressed { opacity: 0.65; }

.cell-time { color: var(--text-2, #4b5563); font-variant-numeric: tabular-nums; }
.cell-sub { font-size: 11px; color: var(--text-3, #9ca3af); margin-top: 2px; }
.mono { font-family: ui-monospace, 'SFMono-Regular', Menlo, monospace; }
.cell-loc { color: var(--text-2, #4b5563); }
.alarm-name { font-weight: 500; }
.device-cell { color: var(--text, #1f2937); }
.row-empty {
  text-align: center; padding: 40px 12px;
  color: var(--text-3, #9ca3af);
}

.sev-cell {
  display: inline-flex; align-items: center; gap: 5px;
  font-size: 12.5px; font-weight: 500;
}
.sev-dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
.sev-dot-critical { background: #dc2626; }
.sev-dot-high     { background: #f97316; }
.sev-dot-medium   { background: #1d4ed8; }
.sev-dot-low      { background: #15803d; }
.sev-critical     { color: #b91c1c; }
.sev-high         { color: #c2410c; }
.sev-medium       { color: #1d4ed8; }
.sev-low          { color: #15803d; }

.sev-row-critical { background: rgba(220,38,38,0.04); }
.sev-row-high     { background: rgba(249,115,22,0.03); }

.status-cell {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 10px;
  font-size: 12px;
  font-weight: 500;
}
.status-triggered    { background: #fee2e2; color: #b91c1c; }
.status-acknowledged { background: #dbeafe; color: #1d4ed8; }
.status-processing   { background: #fef9c3; color: #a16207; }
.status-resolved     { background: #dcfce7; color: #15803d; }
.status-closed       { background: #e5e7eb; color: #4b5563; }
.status-ignored      { background: #f3f4f6; color: #6b7280; }

.badge-suppressed {
  display: inline-flex; align-items: center; gap: 3px;
  margin-top: 3px; padding: 1px 6px;
  background: #f3f4f6; color: #6b7280;
  border-radius: 8px; font-size: 11px;
}

.cell-actions {
  display: flex; flex-wrap: wrap; gap: 4px;
}
.act {
  display: inline-flex; align-items: center;
  padding: 3px 9px;
  font-size: 12px;
  border: 1px solid var(--border, #d1d5db);
  background: var(--white, #fff);
  border-radius: 4px; cursor: pointer;
  color: var(--text-2, #4b5563);
  white-space: nowrap;
  line-height: 1.5;
}
.act:hover { border-color: var(--primary, #2563eb); color: var(--primary, #2563eb); }
.act-primary { background: var(--primary, #2563eb); border-color: var(--primary, #2563eb); color: #fff; }
.act-primary:hover { background: #1d4ed8; color: #fff; }
.act-success { background: #10b981; border-color: #10b981; color: #fff; }
.act-success:hover { background: #059669; color: #fff; }
.act-ghost { color: var(--text-3, #6b7280); }
.act-link { border-color: transparent; color: var(--primary, #2563eb); padding: 3px 6px; }
.act-link:hover { background: var(--surface, #f1f5f9); border-color: transparent; }
</style>

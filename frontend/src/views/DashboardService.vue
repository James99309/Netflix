<template>
  <div class="dash-service">
    <!-- Header -->
    <div class="dash-header">
      <div>
        <h1 class="page-title">
          服务工作台
          <span v-if="projectStore.currentProject" class="page-project">
            / {{ projectStore.currentProject.name }}
          </span>
        </h1>
        <p class="page-desc">
          欢迎回来，{{ auth.user?.realname || auth.user?.account }}
          <span v-if="projectStore.projects.length > 1" class="page-hint">
            · 共关联 {{ projectStore.projects.length }} 个项目,可在顶部切换
          </span>
        </p>
      </div>
      <button class="btn-refresh" :disabled="loading" @click="loadAll">
        <RefreshCw :size="16" :class="{ spin: loading }" />
        刷新
      </button>
    </div>

    <!-- Top stat row -->
    <div class="stat-row">
      <div class="stat-card" v-for="s in statCards" :key="s.label">
        <div class="stat-icon" :style="{ background: s.bg }">
          <component :is="s.icon" :size="20" :color="s.color" />
        </div>
        <div class="stat-info">
          <div class="stat-value font-num">{{ s.value }}</div>
          <div class="stat-label">{{ s.label }}</div>
        </div>
      </div>
    </div>

    <!-- Row 1: three analysis panels -->
    <div class="analysis-row">
      <!-- Device type distribution -->
      <section class="panel">
        <div class="panel-title">
          <Radio :size="16" />
          设备类型分布
        </div>
        <div class="dist-body">
          <div v-if="deviceTypeRows.length === 0" class="empty">暂无设备</div>
          <div
            v-for="row in deviceTypeRows"
            :key="row.label"
            class="dist-row"
          >
            <div class="dist-label">{{ row.label }}</div>
            <div class="dist-bar-wrap">
              <div class="dist-bar" :style="{ width: row.pct + '%', background: row.color }" />
            </div>
            <div class="dist-val font-num">{{ row.value }}</div>
          </div>
        </div>
      </section>

      <!-- Alarm level distribution -->
      <section class="panel">
        <div class="panel-title">
          <AlertTriangle :size="16" />
          告警等级分布
          <span class="panel-sub">未处理 {{ pendingAlarmList.length }}</span>
        </div>
        <div class="dist-body">
          <div v-if="pendingAlarmList.length === 0" class="empty">暂无未处理告警</div>
          <div
            v-for="row in levelRows"
            :key="row.key"
            class="dist-row"
          >
            <div class="dist-label">
              <span class="level-dot" :style="{ background: row.color }"></span>
              {{ row.label }}
            </div>
            <div class="dist-bar-wrap">
              <div class="dist-bar" :style="{ width: row.pct + '%', background: row.color }" />
            </div>
            <div class="dist-val font-num">{{ row.value }}</div>
          </div>
        </div>
      </section>

      <!-- Top alarm devices -->
      <section class="panel">
        <div class="panel-title">
          <TrendingUp :size="16" />
          告警 TOP5 设备
        </div>
        <div class="top-body">
          <div v-if="topAlarmDevices.length === 0" class="empty">暂无告警</div>
          <div
            v-for="(d, i) in topAlarmDevices"
            :key="d.device_id"
            class="top-row"
          >
            <div class="top-rank" :class="`r${Math.min(i + 1, 3)}`">{{ i + 1 }}</div>
            <div class="top-info">
              <div class="top-name">{{ d.name }}</div>
              <div class="top-meta">{{ d.type }}</div>
            </div>
            <div class="top-count font-num">{{ d.count }}</div>
          </div>
        </div>
      </section>
    </div>

    <!-- Row 2: full-width trend -->
    <section class="panel trend-panel">
      <div class="panel-title">
        <Activity :size="16" />
        告警趋势
        <div class="trend-toggle">
          <button
            v-for="t in trendTabs"
            :key="t.value"
            class="trend-btn"
            :class="{ active: trendView === t.value }"
            @click="trendView = t.value"
          >{{ t.label }}</button>
        </div>
      </div>
      <div class="trend-body">
        <div class="trend-bars wide">
          <div
            v-for="(v, i) in currentTrend"
            :key="i"
            class="bar-wrap"
            :title="`${trendTickLabel(i)}：${v} 条`"
          >
            <div
              class="bar"
              :class="{ zero: v === 0 }"
              :style="{ height: barHeight(v) + '%' }"
            />
          </div>
        </div>
        <div class="trend-axis">
          <span>{{ trendAxisLeft }}</span>
          <span>{{ trendAxisRight }}</span>
        </div>
      </div>
    </section>

    <!-- Row 3: recent alarms table -->
    <section class="panel table-panel">
      <div class="panel-title">
        <ClipboardList :size="16" />
        近期未处理告警
        <router-link to="/alarms/realtime" class="panel-link">查看全部 →</router-link>
      </div>
      <div class="table-wrap">
        <table class="alarm-table">
          <thead>
            <tr>
              <th>时间</th>
              <th>设备</th>
              <th>类型</th>
              <th>告警名称</th>
              <th>等级</th>
              <th>状态</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="recentAlarms.length === 0">
              <td colspan="6" class="empty-row">暂无未处理告警</td>
            </tr>
            <tr v-for="a in recentAlarms" :key="a.id">
              <td class="font-num">{{ formatTime(a.created_at) }}</td>
              <td>{{ a.device_name || '—' }}</td>
              <td>{{ a.device_type || '—' }}</td>
              <td>{{ a.alarm_name || a.alarm_type }}</td>
              <td>
                <span class="level-pill" :style="{ background: LEVEL_BG[a.level || 'medium'], color: LEVEL_COLOR[a.level || 'medium'] }">
                  {{ LEVEL_LABEL[a.level || 'medium'] }}
                </span>
              </td>
              <td>
                <span class="status-pill" :class="`s-${a.status}`">
                  {{ STATUS_LABEL[a.status] || a.status }}
                </span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <!-- Row 4: work orders -->
    <section class="panel wo-panel">
      <div class="panel-title">
        <Wrench :size="16" />
        维修工单
        <router-link to="/work-orders" class="panel-link">查看全部 →</router-link>
      </div>
      <div class="wo-summary">
        <div class="wo-stat" v-for="s in workOrderStatCards" :key="s.label">
          <div class="wo-stat-value font-num" :style="{ color: s.color }">{{ s.value }}</div>
          <div class="wo-stat-label">{{ s.label }}</div>
        </div>
      </div>
      <div class="table-wrap">
        <table class="alarm-table">
          <thead>
            <tr>
              <th>工单号</th>
              <th>标题</th>
              <th>类型</th>
              <th>状态</th>
              <th>负责人</th>
              <th>创建时间</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="recentOrders.length === 0">
              <td colspan="6" class="empty-row">暂无维修工单</td>
            </tr>
            <tr
              v-for="o in recentOrders"
              :key="o.id"
              class="wo-row"
              @click="$router.push(`/work-orders/${o.id}`)"
            >
              <td class="font-num">{{ o.order_no }}</td>
              <td>{{ o.name || '—' }}</td>
              <td>{{ o.type_label || '—' }}</td>
              <td>
                <span class="status-pill" :class="`wo-s-${o.status}`">{{ o.status_label }}</span>
              </td>
              <td>{{ (o.personnel_names || []).join('、') || '—' }}</td>
              <td class="font-num">{{ formatTime(o.created_at) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { useAuthStore } from '../stores/auth'
import { useProjectStore } from '../stores/project'
import { api } from '../api'
import {
  Radio, AlertTriangle, TrendingUp, Activity,
  ClipboardList, CheckCircle2, WifiOff, Zap, RefreshCw, Wrench,
} from 'lucide-vue-next'

const auth = useAuthStore()
const projectStore = useProjectStore()
const loading = ref(false)

const stats = reactive({
  devices_total: 0,
  healthy: 0,
  alarm: 0,
  offline: 0,
  last_24h: 0,
})
const deviceList = ref([])
const pendingAlarmList = ref([])
const trend24h = ref(new Array(24).fill(0))
const trend7d = ref(new Array(7).fill(0))
const workOrderStats = reactive({ pending: 0, in_progress: 0, completed: 0, cancelled: 0 })
const recentOrders = ref([])

const workOrderStatCards = computed(() => [
  { label: '待处理', value: workOrderStats.pending,     color: '#e04c4c' },
  { label: '处理中', value: workOrderStats.in_progress, color: '#b88630' },
  { label: '已完成', value: workOrderStats.completed,   color: '#3d8c5c' },
  { label: '已取消', value: workOrderStats.cancelled,   color: '#8a8a85' },
])

const TYPE_COLORS = ['#5a7abf', '#3d8c5c', '#b88630', '#d97757', '#8b5cf6', '#0891b2']

const LEVEL_LABEL = { critical: '紧急', high: '高', medium: '中', low: '低' }
const LEVEL_COLOR = {
  critical: '#dc2626', high: '#e04c4c', medium: '#b88630', low: '#5a7abf',
}
const LEVEL_BG = {
  critical: 'rgba(220,38,38,0.10)',
  high:     'rgba(224,76,76,0.10)',
  medium:   'rgba(184,134,48,0.10)',
  low:      'rgba(90,122,191,0.10)',
}
const STATUS_LABEL = { pending: '待处理', processing: '处理中', handled: '已处理' }

const statCards = computed(() => [
  { label: '设备总数', value: stats.devices_total, icon: Radio,         color: '#5a7abf', bg: 'rgba(90,122,191,0.08)' },
  { label: '正常运行', value: stats.healthy,       icon: CheckCircle2,  color: '#3d8c5c', bg: 'rgba(61,140,92,0.08)' },
  { label: '告警设备', value: stats.alarm,         icon: AlertTriangle, color: '#e04c4c', bg: 'rgba(224,76,76,0.08)' },
  { label: '离线设备', value: stats.offline,       icon: WifiOff,       color: '#b88630', bg: 'rgba(184,134,48,0.08)' },
  { label: '24h新增告警', value: stats.last_24h,   icon: Zap,           color: '#d97757', bg: 'rgba(217,119,87,0.08)' },
])

// ── Device type distribution ──
const deviceTypeRows = computed(() => {
  const groups = {}
  for (const d of deviceList.value) {
    const key = d.type || d.device_type || '未分类'
    groups[key] = (groups[key] || 0) + 1
  }
  const entries = Object.entries(groups).sort((a, b) => b[1] - a[1])
  const max = Math.max(1, ...entries.map(([, v]) => v))
  return entries.map(([label, value], i) => ({
    label,
    value,
    pct: Math.round(100 * value / max),
    color: TYPE_COLORS[i % TYPE_COLORS.length],
  }))
})

// ── Alarm level distribution (from pending alarms) ──
const levelRows = computed(() => {
  const order = [
    { key: 'critical', label: '紧急' },
    { key: 'high',     label: '高'   },
    { key: 'medium',   label: '中'   },
    { key: 'low',      label: '低'   },
  ]
  const counts = { critical: 0, high: 0, medium: 0, low: 0 }
  for (const a of pendingAlarmList.value) {
    const lv = a.level || 'medium'
    if (counts[lv] !== undefined) counts[lv]++
  }
  const max = Math.max(1, ...Object.values(counts))
  return order.map((row) => ({
    ...row,
    value: counts[row.key],
    pct: Math.round(100 * counts[row.key] / max),
    color: LEVEL_COLOR[row.key],
  }))
})

// ── Top alarm devices (from pending) ──
const topAlarmDevices = computed(() => {
  const byDev = {}
  for (const a of pendingAlarmList.value) {
    if (!a.device_id) continue
    const k = a.device_id
    if (!byDev[k]) {
      byDev[k] = {
        device_id: k,
        name: a.device_name || `#${k}`,
        type: a.device_type || '—',
        count: 0,
      }
    }
    byDev[k].count++
  }
  return Object.values(byDev).sort((a, b) => b.count - a.count).slice(0, 5)
})

const recentAlarms = computed(() =>
  [...pendingAlarmList.value]
    .sort((a, b) => (b.created_at || '').localeCompare(a.created_at || ''))
    .slice(0, 10)
)

// ── Trend ──
const trendView = ref('day')
const trendTabs = [
  { value: 'day', label: '24小时' },
  { value: 'week', label: '7天' },
]
const currentTrend = computed(() => trendView.value === 'day' ? trend24h.value : trend7d.value)
const maxTrendVal = computed(() => Math.max(1, ...currentTrend.value))
function barHeight(v) {
  return Math.max(4, Math.round(100 * v / maxTrendVal.value))
}
function trendTickLabel(i) {
  if (trendView.value === 'day') {
    const hoursAgo = 23 - i
    return hoursAgo === 0 ? '当前' : `${hoursAgo}小时前`
  }
  const daysAgo = 6 - i
  return daysAgo === 0 ? '今天' : `${daysAgo}天前`
}
const trendAxisLeft = computed(() => trendView.value === 'day' ? '23小时前' : '6天前')
const trendAxisRight = computed(() => trendView.value === 'day' ? '当前' : '今天')

function formatTime(iso) {
  if (!iso) return '—'
  const d = new Date(iso)
  if (isNaN(d)) return iso
  const pad = (n) => String(n).padStart(2, '0')
  return `${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

async function loadAll() {
  loading.value = true
  try {
    const qs = projectStore.currentProjectId ? '?project_id=' + projectStore.currentProjectId : ''
    const qs2 = projectStore.currentProjectId ? '&project_id=' + projectStore.currentProjectId : ''
    const [devList, alarmStats, alarmList, woStats, woList] = await Promise.all([
      api.get('/api/devices' + qs),
      api.get('/api/alarms/stats' + qs),
      api.get('/api/alarms?real_time=1&page=1&page_size=200' + qs2),
      api.get('/api/work-orders/stats' + qs),
      api.get('/api/work-orders?page=1&page_size=10' + qs2),
    ])

    deviceList.value = devList
    stats.devices_total = devList.length
    stats.healthy = alarmStats.devices?.healthy || 0
    stats.alarm = alarmStats.devices?.alarm || 0
    stats.offline = alarmStats.devices?.offline || 0
    stats.last_24h = alarmStats.last_24h || 0
    trend24h.value = alarmStats.trend_24h || new Array(24).fill(0)
    trend7d.value = alarmStats.trend_7d || new Array(7).fill(0)

    pendingAlarmList.value = alarmList.items || []

    workOrderStats.pending = woStats.pending || 0
    workOrderStats.in_progress = woStats.in_progress || 0
    workOrderStats.completed = woStats.completed || 0
    workOrderStats.cancelled = woStats.cancelled || 0
    recentOrders.value = woList.items || []
  } finally {
    loading.value = false
  }
}

watch(() => projectStore.currentProjectId, () => { loadAll() })

onMounted(loadAll)
</script>

<style scoped>
.dash-service { padding: 20px 28px; }

.dash-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 20px;
}
.page-title {
  font-size: 24px;
  font-weight: 700;
  margin: 0 0 4px;
  color: var(--text);
  display: flex;
  align-items: center;
  gap: 12px;
}
.page-title::before {
  content: '';
  width: 4px;
  height: 24px;
  background: var(--accent);
  border-radius: 2px;
}
.page-project {
  font-size: 16px;
  font-weight: 500;
  color: var(--text-2);
}
.page-hint {
  font-size: 12px;
  color: var(--text-3);
  margin-left: 4px;
}
.page-desc {
  font-size: 13px;
  color: var(--text-3);
  margin: 0 0 0 16px;
}
.btn-refresh {
  height: 36px;
  padding: 0 16px;
  background: var(--white);
  border: 1px solid var(--border);
  border-radius: var(--radius-btn);
  color: var(--text-2);
  font-size: 13px;
  font-family: var(--font-cn);
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  transition: all var(--duration) var(--ease);
}
.btn-refresh:hover { background: var(--surface-hover); color: var(--text); }
.btn-refresh:disabled { opacity: 0.5; cursor: not-allowed; }
.spin { animation: spin 1s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

/* Stat row */
.stat-row {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 14px;
  margin-bottom: 18px;
}
.stat-card {
  background: var(--white);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-lg);
  padding: 18px 20px;
  display: flex;
  align-items: center;
  gap: 14px;
  transition: box-shadow var(--duration) var(--ease);
}
.stat-card:hover { box-shadow: var(--shadow-sm); }
.stat-icon {
  width: 44px; height: 44px;
  border-radius: var(--radius-md);
  display: flex; align-items: center; justify-content: center;
  flex-shrink: 0;
}
.stat-value {
  font-size: 24px;
  font-weight: 700;
  color: var(--text);
  line-height: 1.1;
}
.stat-label {
  font-size: 12px;
  color: var(--text-3);
  margin-top: 4px;
}

/* Analysis row */
.analysis-row {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
  gap: 16px;
  margin-bottom: 16px;
}

.panel {
  background: var(--white);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-lg);
  padding: 18px;
}
.panel-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  font-weight: 600;
  color: var(--text);
  margin-bottom: 14px;
}
.panel-sub {
  margin-left: auto;
  font-size: 11px;
  font-weight: 400;
  color: var(--text-3);
}
.panel-link {
  margin-left: auto;
  font-size: 12px;
  color: var(--accent);
  text-decoration: none;
  font-weight: 500;
}
.panel-link:hover { text-decoration: underline; }

/* Distribution bars (device type / alarm level) */
.dist-body {
  display: flex;
  flex-direction: column;
  gap: 12px;
  min-height: 140px;
}
.dist-row {
  display: grid;
  grid-template-columns: 72px 1fr 36px;
  align-items: center;
  gap: 10px;
}
.dist-label {
  font-size: 12px;
  color: var(--text-2);
  display: flex;
  align-items: center;
  gap: 6px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.level-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}
.dist-bar-wrap {
  height: 8px;
  background: var(--surface);
  border-radius: 4px;
  overflow: hidden;
}
.dist-bar {
  height: 100%;
  border-radius: 4px;
  transition: width var(--duration) var(--ease);
  min-width: 2px;
}
.dist-val {
  font-size: 12px;
  font-weight: 600;
  color: var(--text);
  text-align: right;
}

/* Top devices */
.top-body {
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-height: 140px;
}
.top-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 10px;
  background: var(--surface);
  border-radius: var(--radius-sm);
}
.top-rank {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: var(--border);
  color: var(--text-2);
  font-size: 11px;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  font-family: var(--font-num);
}
.top-rank.r1 { background: #e04c4c; color: #fff; }
.top-rank.r2 { background: #d97757; color: #fff; }
.top-rank.r3 { background: #b88630; color: #fff; }
.top-info { flex: 1; min-width: 0; }
.top-name {
  font-size: 13px;
  font-weight: 500;
  color: var(--text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.top-meta {
  font-size: 11px;
  color: var(--text-3);
  margin-top: 2px;
}
.top-count {
  font-size: 16px;
  font-weight: 700;
  color: var(--danger);
}
.empty {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-3);
  font-size: 13px;
  min-height: 120px;
}

/* Trend */
.trend-panel { margin-bottom: 16px; }
.trend-toggle {
  margin-left: auto;
  display: inline-flex;
  gap: 4px;
  background: var(--surface);
  border-radius: 6px;
  padding: 2px;
}
.trend-btn {
  background: none;
  border: none;
  padding: 4px 10px;
  font-size: 11px;
  font-family: var(--font-cn);
  color: var(--text-3);
  cursor: pointer;
  border-radius: 4px;
  transition: all var(--duration) var(--ease);
}
.trend-btn.active {
  background: var(--white);
  color: var(--text);
  font-weight: 600;
}
.trend-body { display: flex; flex-direction: column; gap: 6px; }
.trend-bars {
  display: flex;
  align-items: flex-end;
  height: 120px;
  gap: 3px;
}
.trend-bars.wide { height: 140px; }
.bar-wrap {
  flex: 1;
  height: 100%;
  display: flex;
  align-items: flex-end;
}
.bar {
  width: 100%;
  background: linear-gradient(to top, var(--accent), #eaa478);
  border-radius: 2px 2px 0 0;
  transition: height var(--duration) var(--ease);
  min-height: 2px;
}
.bar.zero { background: var(--border); opacity: 0.5; }
.trend-axis {
  display: flex;
  justify-content: space-between;
  font-size: 10px;
  color: var(--text-3);
  font-family: var(--font-num);
}

/* Alarm table */
.table-panel .panel-title { margin-bottom: 12px; }
.table-wrap {
  overflow-x: auto;
}
.alarm-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}
.alarm-table th {
  text-align: left;
  padding: 10px 12px;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-3);
  background: var(--surface);
  border-bottom: 1px solid var(--border-light);
}
.alarm-table td {
  padding: 12px;
  border-bottom: 1px solid var(--border-light);
  color: var(--text-2);
}
.alarm-table tbody tr:last-child td { border-bottom: none; }
.alarm-table tbody tr:hover td { background: var(--surface); }
.empty-row {
  text-align: center;
  color: var(--text-3);
  padding: 32px !important;
}
.level-pill {
  display: inline-block;
  padding: 3px 10px;
  border-radius: 10px;
  font-size: 11px;
  font-weight: 600;
}
.status-pill {
  display: inline-block;
  padding: 3px 10px;
  border-radius: 10px;
  font-size: 11px;
  font-weight: 500;
}
.status-pill.s-pending { background: rgba(224,76,76,0.10); color: #e04c4c; }
.status-pill.s-processing { background: rgba(184,134,48,0.10); color: #b88630; }
.status-pill.s-handled { background: rgba(61,140,92,0.10); color: #3d8c5c; }

/* Work orders panel */
.wo-panel { margin-top: 16px; }
.wo-summary {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 10px;
  margin-bottom: 14px;
}
.wo-stat {
  background: var(--surface);
  border-radius: var(--radius-md);
  padding: 12px 14px;
  text-align: center;
}
.wo-stat-value { font-size: 22px; font-weight: 700; line-height: 1.1; }
.wo-stat-label { font-size: 11px; color: var(--text-3); margin-top: 4px; }
.wo-row { cursor: pointer; }
.status-pill.wo-s-0 { background: rgba(224,76,76,0.10); color: #e04c4c; }
.status-pill.wo-s-1,
.status-pill.wo-s-2 { background: rgba(184,134,48,0.10); color: #b88630; }
.status-pill.wo-s-3 { background: rgba(139,92,246,0.10); color: #8b5cf6; }
.status-pill.wo-s-4 { background: rgba(61,140,92,0.10); color: #3d8c5c; }
.status-pill.wo-s-5 { background: rgba(138,138,133,0.10); color: #8a8a85; }

/* Responsive */
@media (max-width: 1200px) {
  .analysis-row { grid-template-columns: 1fr; }
  .stat-row { grid-template-columns: repeat(3, 1fr); }
  .wo-summary { grid-template-columns: repeat(2, 1fr); }
}
</style>

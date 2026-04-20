<template>
  <div class="dash-fire">
    <!-- Header -->
    <div class="dash-header">
      <div>
        <h1 class="page-title">
          消防值守台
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
          <div class="stat-value font-num" :style="s.valueColor ? { color: s.valueColor } : null">
            {{ s.value }}
          </div>
          <div class="stat-label">{{ s.label }}</div>
        </div>
      </div>
    </div>

    <!-- Urgent alarm board -->
    <section class="panel urgent-panel">
      <div class="panel-title">
        <AlertOctagon :size="18" color="#dc2626" />
        <span class="urgent-title">紧急告警看板</span>
        <span class="urgent-count">{{ urgentAlarms.length }}</span>
        <router-link to="/alarms/realtime" class="panel-link">处理告警 →</router-link>
      </div>
      <div v-if="urgentAlarms.length === 0" class="urgent-empty">
        <Shield :size="32" color="#3d8c5c" />
        <div class="urgent-empty-text">当前无紧急告警</div>
        <div class="urgent-empty-sub">系统运行正常</div>
      </div>
      <div v-else class="urgent-grid">
        <div
          v-for="a in urgentAlarms"
          :key="a.id"
          class="urgent-card"
          :class="`lv-${a.level || 'medium'}`"
          @click="$router.push('/alarms/realtime')"
        >
          <div class="urgent-card-head">
            <span class="level-tag" :class="`lv-${a.level || 'medium'}`">
              {{ LEVEL_LABEL[a.level || 'medium'] }}
            </span>
            <span class="urgent-time font-num">{{ formatRelativeTime(a.created_at) }}</span>
          </div>
          <div class="urgent-alarm-name">{{ a.alarm_name || a.alarm_type }}</div>
          <div class="urgent-device">
            <Radio :size="12" />
            <span class="urgent-device-name">{{ a.device_name || `#${a.device_id || '-'}` }}</span>
            <span class="urgent-device-type">{{ a.device_type || '—' }}</span>
          </div>
          <div class="urgent-location">
            <MapPin :size="12" />
            <span>{{ a.location_desc || '位置未记录' }}</span>
          </div>
          <div class="urgent-status">
            <span class="urgent-pill" :class="`s-${a.status}`">{{ STATUS_LABEL[a.status] || a.status }}</span>
            <span class="urgent-alarm-times font-num" v-if="a.alarm_times > 1">× {{ a.alarm_times }}</span>
          </div>
        </div>
      </div>
    </section>

    <!-- Row: trend + level distribution -->
    <div class="row row-2">
      <section class="panel">
        <div class="panel-title">
          <TrendingUp :size="16" />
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
          <div class="trend-bars">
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

      <section class="panel">
        <div class="panel-title">
          <Layers :size="16" />
          告警等级分布
          <span class="panel-sub">待处理 {{ pendingAlarmList.length }}</span>
        </div>
        <div class="dist-body">
          <div v-if="pendingAlarmList.length === 0" class="empty">暂无未处理告警</div>
          <div v-for="row in levelRows" :key="row.key" class="dist-row">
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
    </div>

    <!-- Handled records -->
    <section class="panel table-panel">
      <div class="panel-title">
        <CheckCircle2 :size="16" />
        近期处理记录
        <router-link to="/alarms/history" class="panel-link">历史告警 →</router-link>
      </div>
      <div class="table-wrap">
        <table class="alarm-table">
          <thead>
            <tr>
              <th>处理时间</th>
              <th>设备</th>
              <th>告警名称</th>
              <th>等级</th>
              <th>处理人</th>
              <th>处理备注</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="handledList.length === 0">
              <td colspan="6" class="empty-row">暂无处理记录</td>
            </tr>
            <tr v-for="a in handledList" :key="a.id">
              <td class="font-num">{{ formatTime(a.handled_at) }}</td>
              <td>{{ a.device_name || '—' }}</td>
              <td>{{ a.alarm_name || a.alarm_type }}</td>
              <td>
                <span class="level-pill" :style="{ background: LEVEL_BG[a.level || 'medium'], color: LEVEL_COLOR[a.level || 'medium'] }">
                  {{ LEVEL_LABEL[a.level || 'medium'] }}
                </span>
              </td>
              <td>{{ a.handled_by_name || '—' }}</td>
              <td class="note-cell">{{ a.handle_note || '—' }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <!-- Recordings section -->
    <section class="panel rec-panel">
      <div class="panel-title">
        <Mic :size="16" />
        最近录音
        <span class="panel-sub">今日 {{ stats.rec_today }} 条 · 共 {{ stats.rec_total }} 条</span>
        <router-link to="/recordings" class="panel-link">查看全部 →</router-link>
      </div>
      <div class="table-wrap">
        <table class="alarm-table">
          <thead>
            <tr>
              <th>时间</th>
              <th>设备</th>
              <th>通话类型</th>
              <th>时长</th>
              <th>文件</th>
              <th>播放</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="recordings.length === 0">
              <td colspan="6" class="empty-row">暂无录音</td>
            </tr>
            <tr v-for="r in recordings" :key="r.id">
              <td class="font-num">{{ formatTime(r.start_time || r.created_at) }}</td>
              <td>{{ r.device_name || (r.device_id ? `#${r.device_id}` : '—') }}</td>
              <td>{{ r.call_type_label || '—' }}</td>
              <td class="font-num">{{ formatDuration(r.duration) }}</td>
              <td class="file-cell" :title="r.file_name">{{ r.file_name || '—' }}</td>
              <td>
                <button
                  class="play-btn"
                  :class="{ active: playingId === r.id }"
                  :disabled="!r.file_url"
                  @click="togglePlay(r)"
                >
                  <Play v-if="playingId !== r.id" :size="14" />
                  <Pause v-else :size="14" />
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <audio ref="audioEl" @ended="playingId = null" />
    </section>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { useAuthStore } from '../stores/auth'
import { useProjectStore } from '../stores/project'
import { api } from '../api'
import {
  AlertOctagon, AlertTriangle, Flame, Shield, CheckCircle2,
  Activity, TrendingUp, Layers, Radio, MapPin, RefreshCw,
  Mic, Play, Pause,
} from 'lucide-vue-next'

const auth = useAuthStore()
const projectStore = useProjectStore()
const loading = ref(false)

const stats = reactive({
  critical: 0,
  pending: 0,
  processing: 0,
  handled_today: 0,
  last_24h: 0,
  rec_total: 0,
  rec_today: 0,
})

const pendingAlarmList = ref([])
const handledList = ref([])
const trend24h = ref(new Array(24).fill(0))
const trend7d = ref(new Array(7).fill(0))
const recordings = ref([])
const audioEl = ref(null)
const playingId = ref(null)

function formatDuration(sec) {
  if (!sec && sec !== 0) return '—'
  const s = Number(sec)
  if (isNaN(s)) return '—'
  const mm = Math.floor(s / 60)
  const ss = s % 60
  return `${String(mm).padStart(2, '0')}:${String(ss).padStart(2, '0')}`
}

function togglePlay(r) {
  const el = audioEl.value
  if (!el || !r.file_url) return
  if (playingId.value === r.id) {
    el.pause()
    playingId.value = null
    return
  }
  el.src = r.file_url
  el.play().then(() => { playingId.value = r.id }).catch(() => { playingId.value = null })
}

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
  { label: '紧急告警', value: stats.critical, icon: AlertOctagon, color: '#dc2626', bg: 'rgba(220,38,38,0.10)', valueColor: '#dc2626' },
  { label: '待处理', value: stats.pending, icon: AlertTriangle, color: '#e04c4c', bg: 'rgba(224,76,76,0.10)' },
  { label: '处理中', value: stats.processing, icon: Activity, color: '#b88630', bg: 'rgba(184,134,48,0.10)' },
  { label: '今日已处理', value: stats.handled_today, icon: CheckCircle2, color: '#3d8c5c', bg: 'rgba(61,140,92,0.10)' },
  { label: '24h告警量', value: stats.last_24h, icon: Flame, color: '#d97757', bg: 'rgba(217,119,87,0.10)' },
])

// ── Urgent alarms: critical + high, sorted by created_at desc, top 8 ──
const urgentAlarms = computed(() => {
  const LEVEL_ORDER = { critical: 0, high: 1, medium: 2, low: 3 }
  return [...pendingAlarmList.value]
    .filter((a) => ['critical', 'high'].includes(a.level || 'medium'))
    .sort((a, b) => {
      const la = LEVEL_ORDER[a.level || 'medium']
      const lb = LEVEL_ORDER[b.level || 'medium']
      if (la !== lb) return la - lb
      return (b.created_at || '').localeCompare(a.created_at || '')
    })
    .slice(0, 8)
})

// ── Alarm level distribution ──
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
function formatRelativeTime(iso) {
  if (!iso) return '—'
  const d = new Date(iso)
  if (isNaN(d)) return iso
  const diff = Math.max(0, Date.now() - d.getTime())
  const mins = Math.floor(diff / 60000)
  if (mins < 1) return '刚刚'
  if (mins < 60) return `${mins}分钟前`
  const hours = Math.floor(mins / 60)
  if (hours < 24) return `${hours}小时前`
  const days = Math.floor(hours / 24)
  return `${days}天前`
}

function todayIsoDate() {
  const d = new Date()
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

async function loadAll() {
  loading.value = true
  try {
    const qs = projectStore.currentProjectId ? '?project_id=' + projectStore.currentProjectId : ''
    const qs2 = projectStore.currentProjectId ? '&project_id=' + projectStore.currentProjectId : ''
    const todayPrefix = todayIsoDate()
    const [alarmStats, alarmsData, handledData, recData, recTodayData] = await Promise.all([
      api.get('/api/alarms/stats' + qs),
      api.get('/api/alarms?real_time=1&page=1&page_size=200' + qs2),
      api.get('/api/alarms?status=handled&page=1&page_size=10' + qs2),
      api.get('/api/recordings?page=1&page_size=10' + qs2),
      api.get(`/api/recordings?page=1&page_size=1&since=${todayPrefix}T00:00:00` + qs2),
    ])

    stats.last_24h = alarmStats.last_24h || 0
    trend24h.value = alarmStats.trend_24h || new Array(24).fill(0)
    trend7d.value = alarmStats.trend_7d || new Array(7).fill(0)

    pendingAlarmList.value = alarmsData.items || []
    handledList.value = handledData.items || []

    // stat counts from pending list
    stats.pending = pendingAlarmList.value.filter((a) => a.status === 'pending').length
    stats.processing = pendingAlarmList.value.filter((a) => a.status === 'processing').length
    stats.critical = pendingAlarmList.value.filter((a) => a.level === 'critical').length

    stats.handled_today = handledList.value.filter((a) => (a.handled_at || '').startsWith(todayPrefix)).length

    recordings.value = recData.items || []
    stats.rec_total = recData.total || 0
    stats.rec_today = recTodayData.total || 0
  } finally {
    loading.value = false
  }
}

watch(() => projectStore.currentProjectId, () => { loadAll() })

onMounted(loadAll)
</script>

<style scoped>
.dash-fire { padding: 20px 28px; }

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
  background: #dc2626;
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

/* Row grids */
.row {
  display: grid;
  gap: 16px;
  margin-bottom: 16px;
}
.row-2 { grid-template-columns: 1fr 1fr; }

/* Panel */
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

/* Urgent alarm board */
.urgent-panel {
  margin-bottom: 16px;
  border-left: 3px solid #dc2626;
}
.urgent-title { color: #dc2626; font-weight: 700; }
.urgent-count {
  background: #dc2626;
  color: #fff;
  padding: 2px 10px;
  border-radius: 10px;
  font-size: 12px;
  font-weight: 700;
  font-family: var(--font-num);
  min-width: 24px;
  text-align: center;
}
.urgent-empty {
  padding: 40px 20px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}
.urgent-empty-text {
  font-size: 15px;
  font-weight: 600;
  color: #3d8c5c;
  margin-top: 4px;
}
.urgent-empty-sub {
  font-size: 12px;
  color: var(--text-3);
}
.urgent-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 12px;
}
.urgent-card {
  padding: 14px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-light);
  cursor: pointer;
  transition: all var(--duration) var(--ease);
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.urgent-card.lv-critical {
  background: rgba(220,38,38,0.04);
  border-color: rgba(220,38,38,0.3);
  animation: pulseBg 2s ease-in-out infinite;
}
.urgent-card.lv-high {
  background: rgba(224,76,76,0.04);
  border-color: rgba(224,76,76,0.3);
}
.urgent-card:hover {
  transform: translateY(-2px);
  box-shadow: var(--shadow-md);
}
@keyframes pulseBg {
  0%, 100% { background: rgba(220,38,38,0.04); }
  50%      { background: rgba(220,38,38,0.10); }
}
.urgent-card-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.level-tag {
  padding: 3px 10px;
  border-radius: 10px;
  font-size: 11px;
  font-weight: 700;
  color: #fff;
}
.level-tag.lv-critical { background: #dc2626; }
.level-tag.lv-high     { background: #e04c4c; }
.level-tag.lv-medium   { background: #b88630; }
.level-tag.lv-low      { background: #5a7abf; }
.urgent-time {
  font-size: 11px;
  color: var(--text-3);
}
.urgent-alarm-name {
  font-size: 15px;
  font-weight: 700;
  color: var(--text);
  line-height: 1.3;
}
.urgent-device, .urgent-location {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--text-2);
}
.urgent-device-name {
  font-weight: 600;
  color: var(--text);
}
.urgent-device-type {
  color: var(--text-3);
  font-size: 11px;
  margin-left: 2px;
}
.urgent-status {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-top: 4px;
  border-top: 1px dashed var(--border-light);
}
.urgent-pill {
  display: inline-block;
  padding: 3px 10px;
  border-radius: 10px;
  font-size: 11px;
  font-weight: 500;
}
.urgent-pill.s-pending { background: rgba(224,76,76,0.10); color: #e04c4c; }
.urgent-pill.s-processing { background: rgba(184,134,48,0.10); color: #b88630; }
.urgent-alarm-times {
  font-size: 11px;
  color: var(--text-3);
  font-weight: 600;
}

/* Trend (smaller than admin) */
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
  height: 130px;
  gap: 3px;
}
.bar-wrap {
  flex: 1;
  height: 100%;
  display: flex;
  align-items: flex-end;
}
.bar {
  width: 100%;
  background: linear-gradient(to top, #dc2626, #e04c4c);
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

/* Distribution bars */
.dist-body {
  display: flex;
  flex-direction: column;
  gap: 14px;
  min-height: 130px;
}
.dist-row {
  display: grid;
  grid-template-columns: 60px 1fr 36px;
  align-items: center;
  gap: 10px;
}
.dist-label {
  font-size: 12px;
  color: var(--text-2);
  display: flex;
  align-items: center;
  gap: 6px;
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
.empty {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-3);
  font-size: 13px;
  min-height: 120px;
}

/* Handled records table */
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
.note-cell {
  max-width: 240px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* Recordings panel */
.rec-panel { margin-top: 16px; }
.file-cell {
  max-width: 220px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-family: var(--font-num);
  color: var(--text-3);
}
.play-btn {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  border: 1px solid var(--border);
  background: var(--white);
  color: var(--text-2);
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  transition: all var(--duration) var(--ease);
}
.play-btn:hover:not(:disabled) { border-color: var(--accent); color: var(--accent); }
.play-btn:disabled { opacity: 0.4; cursor: not-allowed; }
.play-btn.active { background: var(--accent); color: var(--white); border-color: var(--accent); }

/* Responsive */
@media (max-width: 1200px) {
  .row-2 { grid-template-columns: 1fr; }
  .stat-row { grid-template-columns: repeat(3, 1fr); }
}
</style>

<template>
  <div class="dash-admin">
    <!-- Header -->
    <div class="dash-header">
      <div>
        <h1 class="page-title">管理工作台</h1>
        <p class="page-desc">欢迎回来，{{ auth.user?.realname || auth.user?.account }}</p>
      </div>
      <button class="btn-refresh" :disabled="loading" @click="loadAll">
        <RefreshCw :size="16" :class="{ spin: loading }" />
        刷新
      </button>
    </div>

    <!-- Top stat row -->
    <div class="stat-row">
      <div
        class="stat-card"
        v-for="s in statCards"
        :key="s.label"
        @click="s.to && $router.push(s.to)"
        :class="{ clickable: !!s.to }"
      >
        <div class="stat-icon" :style="{ background: s.bg }">
          <component :is="s.icon" :size="20" :color="s.color" />
        </div>
        <div class="stat-info">
          <div class="stat-value font-num">{{ s.value }}</div>
          <div class="stat-label">{{ s.label }}</div>
        </div>
      </div>
    </div>

    <!-- Row 1: role distribution + health ring -->
    <div class="row row-2">
      <section class="panel">
        <div class="panel-title">
          <Shield :size="16" />
          账号角色分布
          <router-link to="/users" class="panel-link">管理账号 →</router-link>
        </div>
        <div class="dist-body">
          <div v-if="userList.length === 0" class="empty">暂无账号</div>
          <div v-for="row in roleRows" :key="row.key" class="dist-row">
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

      <section class="panel">
        <div class="panel-title">
          <Activity :size="16" />
          设备健康概览
        </div>
        <div class="health-body">
          <div class="health-ring" :style="ringStyle">
            <div class="health-ring-inner">
              <div class="health-score font-num">{{ healthScore }}</div>
              <div class="health-label">健康指数</div>
            </div>
          </div>
          <ul class="health-legend">
            <li>
              <span class="dot" style="background: var(--success)"></span>
              <span class="legend-label">正常</span>
              <span class="legend-val font-num">{{ devices.healthy }}</span>
            </li>
            <li>
              <span class="dot" style="background: var(--text-3)"></span>
              <span class="legend-label">离线</span>
              <span class="legend-val font-num">{{ devices.offline }}</span>
            </li>
            <li>
              <span class="dot" style="background: var(--danger)"></span>
              <span class="legend-label">告警</span>
              <span class="legend-val font-num">{{ devices.alarm }}</span>
            </li>
          </ul>
        </div>
      </section>
    </div>

    <!-- Row 2: recent alarms feed + recent logins -->
    <div class="row row-2">
      <section class="panel feed-panel">
        <div class="panel-title">
          <Bell :size="16" />
          近期系统消息
          <router-link to="/alarms/realtime" class="panel-link">查看全部 →</router-link>
        </div>
        <div class="feed-body">
          <div v-if="recentAlarms.length === 0" class="empty">暂无消息</div>
          <div v-for="a in recentAlarms" :key="a.id" class="feed-row">
            <div class="feed-dot" :style="{ background: LEVEL_COLOR[a.level || 'medium'] }"></div>
            <div class="feed-info">
              <div class="feed-title">
                <span class="feed-name">{{ a.device_name || `设备#${a.device_id || '-'}` }}</span>
                ·
                <span class="feed-alarm">{{ a.alarm_name || a.alarm_type }}</span>
              </div>
              <div class="feed-meta">
                <span>{{ a.device_type || '—' }}</span>
                <span>·</span>
                <span>{{ formatTime(a.created_at) }}</span>
                <span class="feed-badge" :class="`s-${a.status}`">{{ STATUS_LABEL[a.status] || a.status }}</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section class="panel feed-panel">
        <div class="panel-title">
          <UserCheck :size="16" />
          最近登录账号
          <router-link to="/users" class="panel-link">账号管理 →</router-link>
        </div>
        <div class="feed-body">
          <div v-if="recentLogins.length === 0" class="empty">暂无登录记录</div>
          <div v-for="u in recentLogins" :key="u.id" class="feed-row">
            <div class="login-avatar" :style="{ background: ROLE_COLOR[u.role] || '#5a7abf' }">
              {{ (u.realname || u.account).slice(0, 1) }}
            </div>
            <div class="feed-info">
              <div class="feed-title">
                <span class="feed-name">{{ u.realname || u.account }}</span>
                <span class="feed-alarm">（{{ u.account }}）</span>
              </div>
              <div class="feed-meta">
                <span>{{ ROLE_LABEL[u.role] || u.role }}</span>
                <span>·</span>
                <span>{{ formatTime(u.last_login_at) }}</span>
              </div>
            </div>
          </div>
        </div>
      </section>
    </div>

    <!-- Row 3: alarm trend full-width -->
    <section class="panel trend-panel">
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
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { useAuthStore } from '../stores/auth'
import { useProjectStore } from '../stores/project'
import { api } from '../api'
import {
  Radio, Users, UserCog, Building, AlertTriangle, Package,
  Shield, Activity, Bell, UserCheck, TrendingUp, RefreshCw,
} from 'lucide-vue-next'

const auth = useAuthStore()
const projectStore = useProjectStore()
const loading = ref(false)

const counts = reactive({
  devices: 0,
  personnel: 0,
  users: 0,
  areas: 0,
  product_types: 0,
  pending: 0,
})
const devices = reactive({ healthy: 0, offline: 0, alarm: 0, total: 0 })
const userList = ref([])
const alarmList = ref([])
const trend24h = ref(new Array(24).fill(0))
const trend7d = ref(new Array(7).fill(0))

const ROLE_LABEL = { admin: '管理员', service: '服务单位', fire: '消防单位', operator: '运营单位' }
const ROLE_COLOR = { admin: '#5a7abf', service: '#3d8c5c', fire: '#e04c4c', operator: '#b88630' }
const LEVEL_COLOR = {
  critical: '#dc2626', high: '#e04c4c', medium: '#b88630', low: '#5a7abf',
}
const STATUS_LABEL = { pending: '待处理', processing: '处理中', handled: '已处理' }

const statCards = computed(() => [
  { label: '设备总数', value: counts.devices, icon: Radio,        color: '#5a7abf', bg: 'rgba(90,122,191,0.08)',  to: '/devices' },
  { label: '人员总数', value: counts.personnel, icon: Users,      color: '#3d8c5c', bg: 'rgba(61,140,92,0.08)',   to: '/personnel' },
  { label: '账号总数', value: counts.users, icon: UserCog,        color: '#8b5cf6', bg: 'rgba(139,92,246,0.08)',  to: '/users' },
  { label: '区域总数', value: counts.areas, icon: Building,       color: '#0891b2', bg: 'rgba(8,145,178,0.08)',   to: '/map-management' },
  { label: '产品类型', value: counts.product_types, icon: Package, color: '#b88630', bg: 'rgba(184,134,48,0.08)', to: '/product-types' },
])

// ── Role distribution ──
const roleRows = computed(() => {
  const order = [
    { key: 'admin',    label: '管理员' },
    { key: 'service',  label: '服务单位' },
    { key: 'fire',     label: '消防单位' },
    { key: 'operator', label: '运营单位' },
  ]
  const byRole = {}
  for (const u of userList.value) byRole[u.role] = (byRole[u.role] || 0) + 1
  const max = Math.max(1, ...Object.values(byRole))
  return order.map((row) => ({
    ...row,
    value: byRole[row.key] || 0,
    pct: Math.round(100 * (byRole[row.key] || 0) / max),
    color: ROLE_COLOR[row.key],
  }))
})

// ── Device health ring ──
const totalDevForPct = computed(() => devices.healthy + devices.offline + devices.alarm || 1)
const healthScore = computed(() => Math.round(100 * devices.healthy / totalDevForPct.value))
const ringStyle = computed(() => {
  const total = totalDevForPct.value
  const healthyPct = 100 * devices.healthy / total
  const offlinePct = 100 * devices.offline / total
  const stop1 = healthyPct
  const stop2 = healthyPct + offlinePct
  return {
    background: `conic-gradient(var(--success) 0% ${stop1}%, var(--text-3) ${stop1}% ${stop2}%, var(--danger) ${stop2}% 100%)`,
  }
})

// ── Recent alarms feed (top 8) ──
const recentAlarms = computed(() =>
  [...alarmList.value]
    .sort((a, b) => (b.created_at || '').localeCompare(a.created_at || ''))
    .slice(0, 8)
)

// ── Recent logins (top 6, filter out null last_login_at) ──
const recentLogins = computed(() =>
  userList.value
    .filter((u) => u.last_login_at)
    .sort((a, b) => (b.last_login_at || '').localeCompare(a.last_login_at || ''))
    .slice(0, 6)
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
    const [devList, personnelList, usersData, areaList, productTypes, alarmStats, alarmsData] = await Promise.all([
      api.get('/api/devices' + qs),
      api.get('/api/personnel' + qs),
      api.get('/api/users'),
      api.get('/api/areas' + qs),
      api.get('/api/product-types'),
      api.get('/api/alarms/stats' + qs),
      api.get('/api/alarms?real_time=1&page=1&page_size=50' + qs2),
    ])

    counts.devices = devList.length
    counts.personnel = personnelList.length
    counts.users = usersData.length
    counts.areas = areaList.length
    counts.product_types = productTypes.length
    counts.pending = alarmStats.pending || 0

    devices.total = alarmStats.devices?.total || 0
    devices.healthy = alarmStats.devices?.healthy || 0
    devices.offline = alarmStats.devices?.offline || 0
    devices.alarm = alarmStats.devices?.alarm || 0

    userList.value = usersData
    alarmList.value = alarmsData.items || []
    trend24h.value = alarmStats.trend_24h || new Array(24).fill(0)
    trend7d.value = alarmStats.trend_7d || new Array(7).fill(0)
  } finally {
    loading.value = false
  }
}

watch(() => projectStore.currentProjectId, () => { loadAll() })
onMounted(loadAll)
</script>

<style scoped>
.dash-admin { padding: 20px 28px; }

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
  transition: all var(--duration) var(--ease);
}
.stat-card.clickable { cursor: pointer; }
.stat-card:hover { box-shadow: var(--shadow-sm); }
.stat-card.clickable:hover { transform: translateY(-1px); }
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
.panel-link {
  margin-left: auto;
  font-size: 12px;
  color: var(--accent);
  text-decoration: none;
  font-weight: 500;
}
.panel-link:hover { text-decoration: underline; }

/* Distribution bars (role) */
.dist-body {
  display: flex;
  flex-direction: column;
  gap: 14px;
  min-height: 150px;
}
.dist-row {
  display: grid;
  grid-template-columns: 90px 1fr 36px;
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

/* Health ring */
.health-body {
  display: flex;
  align-items: center;
  gap: 24px;
  min-height: 150px;
}
.health-ring {
  width: 130px;
  height: 130px;
  border-radius: 50%;
  position: relative;
  flex-shrink: 0;
}
.health-ring-inner {
  position: absolute;
  inset: 14px;
  border-radius: 50%;
  background: var(--white);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}
.health-score {
  font-size: 26px;
  font-weight: 700;
  color: var(--text);
  line-height: 1;
}
.health-label {
  font-size: 11px;
  color: var(--text-3);
  margin-top: 4px;
}
.health-legend {
  list-style: none;
  padding: 0;
  margin: 0;
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.health-legend li {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
}
.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}
.legend-label {
  flex: 1;
  color: var(--text-2);
}
.legend-val {
  font-weight: 600;
  color: var(--text);
}

/* Feed panels */
.feed-panel .feed-body {
  display: flex;
  flex-direction: column;
  gap: 4px;
  max-height: 320px;
  overflow-y: auto;
}
.feed-row {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 10px 12px;
  border-radius: var(--radius-sm);
  transition: background var(--duration) var(--ease);
}
.feed-row:hover { background: var(--surface); }
.feed-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-top: 6px;
  flex-shrink: 0;
}
.login-avatar {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  color: #fff;
  font-size: 13px;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.feed-info { flex: 1; min-width: 0; }
.feed-title {
  font-size: 13px;
  color: var(--text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.feed-name { font-weight: 600; }
.feed-alarm { color: var(--text-2); }
.feed-meta {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 11px;
  color: var(--text-3);
  margin-top: 3px;
  font-family: var(--font-num);
}
.feed-badge {
  margin-left: auto;
  padding: 2px 8px;
  border-radius: 10px;
  font-size: 10px;
  font-family: var(--font-cn);
}
.feed-badge.s-pending { background: rgba(224,76,76,0.10); color: #e04c4c; }
.feed-badge.s-processing { background: rgba(184,134,48,0.10); color: #b88630; }
.feed-badge.s-handled { background: rgba(61,140,92,0.10); color: #3d8c5c; }
.empty {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-3);
  font-size: 13px;
  min-height: 150px;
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
  height: 140px;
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

/* Responsive */
@media (max-width: 1200px) {
  .row-2 { grid-template-columns: 1fr; }
  .stat-row { grid-template-columns: repeat(3, 1fr); }
}
</style>

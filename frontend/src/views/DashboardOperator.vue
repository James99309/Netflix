<template>
  <div class="dash-operator">
    <!-- Header -->
    <div class="dash-header">
      <div>
        <h1 class="page-title">
          运营工作台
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

    <!-- Main two-column layout -->
    <div class="dash-grid">
      <!-- ── Left column ─────────────────────────── -->
      <div class="left-col">
        <!-- Health index -->
        <section class="panel health-panel">
          <div class="panel-title">
            <Activity :size="16" />
            健康指数
          </div>
          <div class="health-body">
            <div
              class="health-ring"
              :style="ringStyle"
            >
              <div class="health-ring-inner">
                <div class="health-score font-num">{{ healthScore }}</div>
                <div class="health-label">健康指数</div>
              </div>
            </div>
            <ul class="health-legend">
              <li>
                <span class="dot" style="background: var(--success)"></span>
                <span class="legend-label">正常运行</span>
                <span class="legend-val font-num">{{ pct(devices.healthy) }}</span>
              </li>
              <li>
                <span class="dot" style="background: var(--text-3)"></span>
                <span class="legend-label">离线</span>
                <span class="legend-val font-num">{{ pct(devices.offline) }}</span>
              </li>
              <li>
                <span class="dot" style="background: var(--danger)"></span>
                <span class="legend-label">故障</span>
                <span class="legend-val font-num">{{ pct(devices.alarm) }}</span>
              </li>
            </ul>
          </div>
        </section>

        <!-- Alarm trend -->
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

        <!-- Area list -->
        <section class="panel area-panel">
          <div class="panel-title">
            <Building :size="16" />
            区域监测
          </div>
          <div class="area-list">
            <div
              v-for="a in areaRows"
              :key="a.id"
              class="area-row"
              @click="$router.push(`/map?area=${a.id}`)"
            >
              <div class="area-name">{{ a.name }}</div>
              <div class="area-stat">
                <span class="stat-pill">
                  <Radio :size="12" />
                  {{ a.device_count }}
                </span>
                <span
                  class="stat-pill"
                  :class="{ danger: a.alarm_count > 0 }"
                >
                  <AlertTriangle :size="12" />
                  {{ a.alarm_count }}
                </span>
              </div>
            </div>
            <div v-if="areaRows.length === 0" class="area-empty">
              暂无区域数据
            </div>
          </div>
        </section>
      </div>

      <!-- ── Right column: map ───────────────────── -->
      <div class="right-col">
        <section class="panel map-panel">
          <div class="panel-title">
            <Map :size="16" />
            项目地图
            <router-link to="/map" class="map-link">查看完整地图 →</router-link>
          </div>
          <div ref="mapContainer" class="map-container"></div>
        </section>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onBeforeUnmount, nextTick, watch } from 'vue'
import { useAuthStore } from '../stores/auth'
import { useProjectStore } from '../stores/project'
import { api } from '../api'
import {
  Radio, Users, MapPin, ClipboardList, AlertTriangle,
  Activity, TrendingUp, Building, Map, RefreshCw,
} from 'lucide-vue-next'

const auth = useAuthStore()
const projectStore = useProjectStore()
const loading = ref(false)

const stats = reactive({
  devices_total: 0,
  personnel_total: 0,
  checkpoints_total: 0,
  tasks_today: 0,
  pending: 0,
})
const devices = reactive({ healthy: 0, offline: 0, alarm: 0, total: 0 })
const trend24h = ref(new Array(24).fill(0))
const trend7d = ref(new Array(7).fill(0))
const areas = ref([])
const devicesByArea = ref({})
const alarmsByArea = ref({})

const trendView = ref('day')
const trendTabs = [
  { value: 'day', label: '24小时' },
  { value: 'week', label: '7天' },
]

const statCards = computed(() => [
  { label: '设备总数', value: stats.devices_total, icon: Radio,          color: '#d97757', bg: 'rgba(217,119,87,0.08)' },
  { label: '人员总数', value: stats.personnel_total, icon: Users,         color: '#3d8c5c', bg: 'rgba(61,140,92,0.08)' },
  { label: '巡检点位', value: stats.checkpoints_total, icon: MapPin,      color: '#b88630', bg: 'rgba(184,134,48,0.08)' },
  { label: '今日任务', value: stats.tasks_today, icon: ClipboardList,     color: '#5a7abf', bg: 'rgba(90,122,191,0.08)' },
  { label: '未处理告警', value: stats.pending, icon: AlertTriangle,       color: '#e04c4c', bg: 'rgba(224,76,76,0.08)' },
])

const totalDevForPct = computed(() => devices.healthy + devices.offline + devices.alarm || 1)
const healthScore = computed(() => Math.round(100 * devices.healthy / totalDevForPct.value))
function pct(n) {
  return Math.round(100 * n / totalDevForPct.value) + '%'
}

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

const areaRows = computed(() => areas.value.map((a) => ({
  id: a.id,
  name: a.name,
  device_count: devicesByArea.value[a.id] || 0,
  alarm_count: alarmsByArea.value[a.id] || 0,
})))

// ── AMap instance ──
const mapContainer = ref(null)
let map = null
const CENTER = [121.377459, 31.278464]

function initMap() {
  if (!window.AMap || !mapContainer.value) return
  map = new window.AMap.Map(mapContainer.value, {
    center: CENTER,
    zoom: 16,
    viewMode: '2D',
    resizeEnable: true,
  })
}

function renderAreaMarkers() {
  if (!map || !window.AMap) return
  map.clearMap()
  const bounds = []
  for (const a of areas.value) {
    if (!a.bounds) continue
    const center = [
      (a.bounds.ne[0] + a.bounds.sw[0]) / 2,
      (a.bounds.ne[1] + a.bounds.sw[1]) / 2,
    ]
    bounds.push(center)
    const alarmCount = alarmsByArea.value[a.id] || 0
    const color = alarmCount > 0 ? '#e04c4c' : '#3d8c5c'
    const marker = new window.AMap.Marker({
      position: new window.AMap.LngLat(center[0], center[1]),
      content: `
        <div style="display:flex;flex-direction:column;align-items:center;">
          <div style="background:${color};color:#fff;padding:4px 10px;border-radius:12px;font-size:12px;font-weight:600;white-space:nowrap;box-shadow:0 2px 6px rgba(0,0,0,0.2);">
            ${a.name}${alarmCount > 0 ? ` · ${alarmCount}告警` : ''}
          </div>
          <div style="width:0;height:0;border-left:6px solid transparent;border-right:6px solid transparent;border-top:8px solid ${color};"></div>
        </div>`,
      offset: new window.AMap.Pixel(-40, -30),
    })
    marker.setMap(map)

    if (a.boundaryPolygon && a.boundaryPolygon.length >= 3) {
      const poly = new window.AMap.Polygon({
        path: a.boundaryPolygon.map((p) => new window.AMap.LngLat(p[0], p[1])),
        strokeColor: color,
        strokeWeight: 2,
        strokeOpacity: 0.8,
        fillColor: color,
        fillOpacity: 0.1,
      })
      poly.setMap(map)
    }
  }
  if (bounds.length > 0) {
    map.setFitView(null, false, [40, 40, 40, 40])
  }
}

async function loadAll() {
  loading.value = true
  try {
    const qs = projectStore.currentProjectId ? '?project_id=' + projectStore.currentProjectId : ''
    const qs2 = projectStore.currentProjectId ? '&project_id=' + projectStore.currentProjectId : ''
    const [devList, personnelList, checkpointList, patrolStats, alarmStats, areaList, alarmList] = await Promise.all([
      api.get('/api/devices' + qs),
      api.get('/api/personnel' + qs),
      api.get('/api/patrol/checkpoints' + qs),
      api.get('/api/patrol/stats' + qs),
      api.get('/api/alarms/stats' + qs),
      api.get('/api/areas' + qs),
      api.get('/api/alarms?real_time=1&page=1&page_size=200' + qs2),
    ])

    stats.devices_total = devList.length
    stats.personnel_total = personnelList.length
    stats.checkpoints_total = checkpointList.length
    stats.tasks_today = patrolStats.today?.total_tasks || 0
    stats.pending = alarmStats.pending || 0

    devices.total = alarmStats.devices?.total || 0
    devices.healthy = alarmStats.devices?.healthy || 0
    devices.offline = alarmStats.devices?.offline || 0
    devices.alarm = alarmStats.devices?.alarm || 0

    trend24h.value = alarmStats.trend_24h || new Array(24).fill(0)
    trend7d.value = alarmStats.trend_7d || new Array(7).fill(0)

    areas.value = areaList

    const byArea = {}
    for (const d of devList) {
      if (d.area_id) byArea[d.area_id] = (byArea[d.area_id] || 0) + 1
    }
    devicesByArea.value = byArea

    const byAreaAlarms = {}
    for (const a of (alarmList.items || [])) {
      if (a.area_id) byAreaAlarms[a.area_id] = (byAreaAlarms[a.area_id] || 0) + 1
    }
    alarmsByArea.value = byAreaAlarms

    await nextTick()
    renderAreaMarkers()
  } finally {
    loading.value = false
  }
}

watch(() => projectStore.currentProjectId, () => { loadAll() })

onMounted(async () => {
  initMap()
  await loadAll()
})

onBeforeUnmount(() => {
  if (map) {
    map.destroy()
    map = null
  }
})
</script>

<style scoped>
.dash-operator { padding: 20px 28px; }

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

/* Two-column grid */
.dash-grid {
  display: grid;
  grid-template-columns: 380px 1fr;
  gap: 16px;
}
.left-col {
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.right-col { min-width: 0; }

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

/* Health panel */
.health-body {
  display: flex;
  align-items: center;
  gap: 20px;
}
.health-ring {
  width: 140px;
  height: 140px;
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
  font-size: 28px;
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

/* Trend */
.trend-panel .panel-title { justify-content: flex-start; }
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
  height: 90px;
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

/* Areas */
.area-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-height: 180px;
  overflow-y: auto;
}
.area-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 12px;
  background: var(--surface);
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: background var(--duration) var(--ease);
}
.area-row:hover { background: var(--surface-hover); }
.area-name {
  font-size: 13px;
  color: var(--text);
  font-weight: 500;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.area-stat { display: flex; gap: 8px; }
.stat-pill {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 8px;
  background: var(--white);
  border: 1px solid var(--border);
  border-radius: 10px;
  font-size: 11px;
  font-family: var(--font-num);
  color: var(--text-2);
}
.stat-pill.danger {
  color: var(--danger);
  border-color: var(--danger);
  background: rgba(224,76,76,0.06);
}
.area-empty {
  padding: 20px;
  text-align: center;
  color: var(--text-3);
  font-size: 13px;
}

/* Map */
.right-col .panel { height: 100%; display: flex; flex-direction: column; }
.map-panel .panel-title { flex-shrink: 0; }
.map-link {
  margin-left: auto;
  font-size: 12px;
  color: var(--accent);
  text-decoration: none;
  font-weight: 500;
}
.map-link:hover { text-decoration: underline; }
.map-container {
  flex: 1;
  min-height: 480px;
  border-radius: var(--radius-md);
  overflow: hidden;
  background: var(--surface);
}

/* Responsive */
@media (max-width: 1200px) {
  .dash-grid { grid-template-columns: 1fr; }
  .stat-row { grid-template-columns: repeat(3, 1fr); }
}
</style>

<!--
  MyProject.vue — 本地项目的聚合视图 (观察为主, 非规则维护)
  Tab: 概览 / 系统拓扑 / 人员定位 / 告警中心
  默认 Tab = 概览 (D-7)
-->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '我的项目' }]" />
      <div class="project-head">
        <div class="project-title">
          <Briefcase :size="18" />
          <strong>{{ project?.name || '—' }}</strong>
          <span class="muted mono sm" v-if="project?.code">{{ project.code }}</span>
          <span v-if="project?.address" class="muted sm">· {{ project.address }}</span>
        </div>
        <div class="project-meta muted sm">
          <span v-if="lastUpdated">更新于 {{ lastUpdated }}</span>
          <button class="ctrl ctrl-sm ctrl-ghost" @click="reloadAll" :disabled="loading">
            <RefreshCw :size="13" :class="{ spinning: loading }" /> 刷新
          </button>
        </div>
      </div>

      <div class="tabs-bar">
        <div
          v-for="t in tabs"
          :key="t.key"
          class="tab"
          :class="{ active: activeTab === t.key }"
          @click="activeTab = t.key"
        >
          <component :is="t.icon" :size="15" />
          {{ t.label }}
        </div>
      </div>
    </template>

    <!-- ══════ Tab 1: 概览 ══════ -->
    <div v-if="activeTab === 'overview'" class="panel">
      <!-- 统计卡阵 -->
      <div class="stats-row">
        <div class="stat-card">
          <div class="stat-lbl"><Server :size="13" /> 业务系统</div>
          <div class="stat-val num">{{ stats.system_count ?? '—' }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-lbl"><Network :size="13" /> 网关</div>
          <div class="stat-val num">{{ stats.gateway_count ?? '—' }}
            <span v-if="stats.gateway_online !== undefined" class="stat-sub">
              ({{ stats.gateway_online }} 在线)
            </span>
          </div>
        </div>
        <div class="stat-card">
          <div class="stat-lbl"><Radio :size="13" /> 设备</div>
          <div class="stat-val num">{{ stats.device_count ?? '—' }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-lbl"><Users :size="13" /> 人员</div>
          <div class="stat-val num">{{ stats.personnel_count ?? '—' }}
            <span v-if="stats.personnel_online !== undefined" class="stat-sub">
              ({{ stats.personnel_online }} 在线)
            </span>
          </div>
        </div>
        <div class="stat-card alarm-card" :class="{ alarm: stats.pending_alarm_count > 0 }">
          <div class="stat-lbl"><AlertTriangle :size="13" /> 未处理告警</div>
          <div class="stat-val num">{{ stats.pending_alarm_count ?? '—' }}</div>
        </div>
      </div>

      <!-- 项目信息快览 -->
      <div class="info-section">
        <h3 class="section-title">项目信息</h3>
        <div class="info-grid">
          <div class="kv"><span class="k">项目名称</span><span class="v">{{ project?.name || '—' }}</span></div>
          <div class="kv"><span class="k">项目编码</span><span class="v mono">{{ project?.code || '—' }}</span></div>
          <div class="kv"><span class="k">地址</span><span class="v">{{ project?.address || '—' }}</span></div>
          <div class="kv"><span class="k">运营单位</span><span class="v">{{ unitName(project?.operating_unit_id) || '—' }}</span></div>
          <div class="kv"><span class="k">工程单位</span><span class="v">{{ unitName(project?.engineering_unit_id) || '—' }}</span></div>
        </div>
      </div>

      <!-- 最近告警摘要 (Top 5) -->
      <div class="info-section">
        <div style="display:flex; justify-content:space-between; align-items:baseline">
          <h3 class="section-title">最近告警</h3>
          <a class="action-link" @click="activeTab = 'alarm-center'">查看全部 →</a>
        </div>
        <div v-if="!recentAlarms.length" class="muted center" style="padding:20px">暂无告警</div>
        <table v-else class="mini-tbl">
          <thead><tr><th>时间</th><th>类型</th><th>设备</th><th>位置</th><th>状态</th></tr></thead>
          <tbody>
            <tr v-for="a in recentAlarms" :key="a.id">
              <td class="mono muted">{{ fmtTime(a.alarm_times) }}</td>
              <td>{{ a.alarm_name || a.alarm_type }}</td>
              <td class="mono">{{ a.device_id }}</td>
              <td class="muted">{{ a.location_desc || '—' }}</td>
              <td>
                <span class="pill" :class="alarmStatusClass(a.status)">{{ alarmStatusLabel(a.status) }}</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- ══════ Tab 2: 系统拓扑 ══════ -->
    <div v-else-if="activeTab === 'topology'" class="panel">
      <p class="muted sm" style="margin:0 0 16px">本项目内"系统 → 网关 → 设备"的层级视图。此处只读,维护动作去系统管理页。</p>
      <div v-if="!systems.length" class="muted center" style="padding:40px">
        尚未配置任何业务系统。到 <router-link to="/gateways" class="action-link">系统管理 → 系统与网关</router-link> 创建第一个系统。
      </div>
      <div v-else class="topo-tree">
        <div v-for="sys in systems" :key="sys.id" class="topo-system">
          <div class="topo-system-head">
            <Network :size="14" />
            <strong>{{ sys.name }}</strong>
            <code class="mono dim">{{ sys.code || '' }}</code>
            <span class="muted sm">· {{ gatewaysOfSystem(sys.id).length }} 网关</span>
          </div>
          <div class="topo-gateways">
            <div v-if="!gatewaysOfSystem(sys.id).length" class="muted sm" style="padding:10px 20px">
              此系统下尚无网关
            </div>
            <div v-for="gw in gatewaysOfSystem(sys.id)" :key="gw.id" class="topo-gw">
              <Server :size="13" />
              <router-link :to="`/gateways/${gw.id}`" class="gw-link">{{ gw.name }}</router-link>
              <span class="gw-status" :class="gwStatusClass(gw)">{{ gwStatusLabel(gw) }}</span>
              <span class="muted sm">· {{ devicesOfGateway(gw.id).length }} 设备</span>
            </div>
          </div>
        </div>
        <div v-if="orphanGateways.length" class="topo-system">
          <div class="topo-system-head">
            <AlertTriangle :size="14" style="color:var(--warning)" />
            <strong>未归属系统的网关</strong>
            <span class="muted sm">· 建议在系统管理里分配到某个系统</span>
          </div>
          <div class="topo-gateways">
            <div v-for="gw in orphanGateways" :key="gw.id" class="topo-gw">
              <Server :size="13" />
              <router-link :to="`/gateways/${gw.id}`" class="gw-link">{{ gw.name }}</router-link>
              <span class="gw-status" :class="gwStatusClass(gw)">{{ gwStatusLabel(gw) }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- ══════ Tab 3: 人员定位 (复用 MapView) ══════ -->
    <div v-else-if="activeTab === 'locations'" class="panel panel-flush">
      <MapView />
    </div>

    <!-- ══════ Tab 4: 告警中心 (实时 + 历史统一) ══════ -->
    <div v-else-if="activeTab === 'alarm-center'" class="panel panel-flush">
      <div class="sub-tabs">
        <div class="sub-tab" :class="{ active: alarmSub === 'realtime' }" @click="alarmSub = 'realtime'">
          实时告警
          <span v-if="stats.pending_alarm_count" class="badge-count">{{ stats.pending_alarm_count }}</span>
        </div>
        <div class="sub-tab" :class="{ active: alarmSub === 'history' }" @click="alarmSub = 'history'">
          历史告警
        </div>
      </div>
      <div class="alarm-sub-body">
        <AlarmsRealtime v-if="alarmSub === 'realtime'" />
        <AlarmsHistory v-else />
      </div>
    </div>
  </PageLayout>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api'
import {
  Briefcase, RefreshCw, Server, Network, Radio, Users, AlertTriangle,
  MapPin, Activity,
} from 'lucide-vue-next'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'
import MapView from './MapView.vue'
import AlarmsRealtime from './AlarmsRealtime.vue'
import AlarmsHistory from './AlarmsHistory.vue'

const TABS = ['overview', 'topology', 'locations', 'alarm-center']
const route = useRoute()
const router = useRouter()

// 菜单进来带 :tab 参数 → 同步 activeTab
const activeTab = computed({
  get() {
    const t = route.params.tab
    return TABS.includes(t) ? t : 'overview'
  },
  set(v) {
    if (!TABS.includes(v)) v = 'overview'
    router.push({ name: 'MyProject', params: { tab: v } })
  },
})

const tabs = [
  { key: 'overview',     label: '概览',     icon: Activity },
  { key: 'topology',     label: '系统拓扑', icon: Network },
  { key: 'locations',    label: '人员定位', icon: MapPin },
  { key: 'alarm-center', label: '告警中心', icon: AlertTriangle },
]
const alarmSub = ref('realtime')

const loading = ref(false)
const project = ref(null)
const systems = ref([])
const gateways = ref([])
const devices = ref([])
const personnel = ref([])
const pendingAlarms = ref([])
const recentAlarms = ref([])
const units = ref([])
const lastUpdated = ref('')

const stats = computed(() => ({
  system_count: systems.value.length,
  gateway_count: gateways.value.length,
  gateway_online: gateways.value.filter(g => isOnline(g)).length,
  device_count: devices.value.length,
  personnel_count: personnel.value.length,
  personnel_online: personnel.value.filter(p => p.is_online).length,
  pending_alarm_count: pendingAlarms.value.length,
}))

function parseTimeUtc(s) {
  if (!s) return null
  const hasTz = /[zZ]|[+-]\d{2}:?\d{2}$/.test(s)
  return new Date(hasTz ? s : s + 'Z')
}
function fmtTime(iso) {
  const d = parseTimeUtc(iso)
  return d ? d.toLocaleString('zh-CN', { hour12: false }) : '—'
}
function isOnline(gw) {
  const d = parseTimeUtc(gw.last_used_at)
  if (!d) return false
  return Date.now() - d.getTime() < 30_000   // 默认 30s 内算在线
}
function gwStatusClass(gw) {
  return isOnline(gw) ? 'ok' : 'muted'
}
function gwStatusLabel(gw) {
  if (isOnline(gw)) return '在线'
  if (!gw.last_used_at) return '未激活'
  return '离线'
}

function gatewaysOfSystem(systemId) {
  return gateways.value.filter(g => g.system_id === systemId)
}
function devicesOfGateway(gatewayId) {
  // 目前 Device 通过 project+system 关联, 与 gateway 间接关联。
  // 待阶段 3 gateway.system_id 完善后精确。先按 system 粗略算。
  return devices.value.filter(d => d.gateway_id === gatewayId)
}
const orphanGateways = computed(() => gateways.value.filter(g => !g.system_id))

function unitName(id) {
  return units.value.find(u => u.id === id)?.name
}
function alarmStatusClass(s) {
  return { pending: 'err', processing: 'warn', handled: 'ok' }[s] || 'muted'
}
function alarmStatusLabel(s) {
  return { pending: '未处理', processing: '处理中', handled: '已处理' }[s] || s || '—'
}

async function reloadAll() {
  loading.value = true
  try {
    const [projs, sysArr, edges, devRes, persRes, pendRes, unitsRes] = await Promise.all([
      api.get('/api/projects').catch(() => []),
      api.get('/api/systems').catch(() => []),
      api.get('/api/edges').catch(() => []),
      api.get('/api/devices?page_size=1000').catch(() => ({ items: [] })),
      api.get('/api/personnel?page_size=1000').catch(() => ({ items: [] })),
      api.get('/api/alarms?status=pending&page_size=5').catch(() => ({ items: [] })),
      api.get('/api/work_units').catch(() => []),
    ])
    const projList = Array.isArray(projs) ? projs : (projs?.items || [])
    project.value = projList[0] || null
    systems.value = Array.isArray(sysArr) ? sysArr : (sysArr?.items || [])
    gateways.value = Array.isArray(edges) ? edges : (edges?.items || [])
    devices.value = devRes.items || (Array.isArray(devRes) ? devRes : [])
    personnel.value = persRes.items || (Array.isArray(persRes) ? persRes : [])
    pendingAlarms.value = pendRes.items || (Array.isArray(pendRes) ? pendRes : [])
    recentAlarms.value = pendingAlarms.value.slice(0, 5)
    units.value = Array.isArray(unitsRes) ? unitsRes : (unitsRes?.items || [])
    lastUpdated.value = new Date().toLocaleTimeString('zh-CN', { hour12: false })
  } finally { loading.value = false }
}

let pollTimer = null
onMounted(() => {
  reloadAll()
  pollTimer = setInterval(reloadAll, 15000)  // 15s 轮询
})
onUnmounted(() => { if (pollTimer) clearInterval(pollTimer) })
</script>

<style scoped>
.project-head {
  display: flex; justify-content: space-between; align-items: center;
  padding: 4px 0 8px; flex-wrap: wrap; gap: 8px;
}
.project-title { display: flex; align-items: center; gap: 8px; font-size: 14px; }
.project-title strong { font-size: 15px; }
.project-meta { display: flex; align-items: center; gap: 12px; }
.project-meta .ctrl { padding: 4px 8px; }
.spinning { animation: spin 1s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

.tabs-bar {
  display: flex; gap: 2px; border-bottom: 1px solid var(--border);
  margin-top: 4px;
}
.tab {
  padding: 8px 14px; cursor: pointer; color: var(--text-2);
  border-bottom: 2px solid transparent; font-size: 13px;
  display: flex; align-items: center; gap: 6px;
}
.tab:hover { color: var(--text); }
.tab.active { color: var(--accent); border-bottom-color: var(--accent); font-weight: 600; }

.panel { padding: 16px 24px; }
.panel.center { text-align: center; }
/* 嵌入 MapView / AlarmCenter 等完整组件时去掉 padding, 让子组件撑满 */
.panel.panel-flush { padding: 0; display: flex; flex-direction: column; height: 100%; }
.panel.panel-flush > :deep(*) { flex: 1; min-height: 0; }

.alarm-sub-body { flex: 1; overflow: auto; }
.badge-count {
  display: inline-block; min-width: 18px; padding: 0 5px; margin-left: 6px;
  background: var(--danger); color: #fff; border-radius: 9px;
  font-size: 10px; line-height: 16px; font-family: var(--font-num);
  text-align: center;
}

.stats-row {
  display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px;
  margin-bottom: 20px;
}
.stat-card {
  background: var(--white); border: 1px solid var(--border-light);
  border-radius: var(--radius-md); padding: 12px 14px;
}
.stat-card.alarm-card.alarm {
  background: var(--danger-bg); border-color: var(--danger);
}
.stat-lbl {
  font-size: 12px; color: var(--text-3); margin-bottom: 6px;
  display: flex; align-items: center; gap: 5px;
}
.stat-val {
  font-size: 22px; font-weight: 700; color: var(--text);
  font-family: var(--font-num);
}
.stat-sub { font-size: 12px; color: var(--text-3); font-weight: 400; margin-left: 4px; }

.info-section { margin-bottom: 20px; }
.section-title { font-size: 14px; font-weight: 600; color: var(--text-2); margin: 0 0 10px; }
.info-grid {
  display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 10px 20px; padding: 12px 14px; background: var(--surface);
  border-radius: var(--radius-sm);
}
.kv { display: flex; flex-direction: column; font-size: 13px; }
.kv .k { font-size: 11px; color: var(--text-3); }
.kv .v { color: var(--text); }

.mini-tbl {
  width: 100%; border-collapse: collapse; font-size: 13px;
  background: var(--white); border: 1px solid var(--border-light);
  border-radius: var(--radius-sm); overflow: hidden;
}
.mini-tbl th, .mini-tbl td { padding: 8px 12px; border-bottom: 1px solid var(--border-light); text-align: left; }
.mini-tbl th { background: var(--surface); color: var(--text-3); font-weight: 600; font-size: 12px; }

.topo-tree { display: flex; flex-direction: column; gap: 10px; }
.topo-system {
  background: var(--white); border: 1px solid var(--border-light);
  border-radius: var(--radius-sm);
}
.topo-system-head {
  display: flex; align-items: center; gap: 8px;
  padding: 10px 14px; background: var(--surface);
  border-bottom: 1px solid var(--border-light);
  font-size: 13px;
}
.topo-system-head strong { font-size: 14px; }
.topo-gateways { padding: 4px 0; }
.topo-gw {
  display: flex; align-items: center; gap: 8px;
  padding: 8px 28px; border-bottom: 1px solid var(--border-light);
  font-size: 13px;
}
.topo-gw:last-child { border-bottom: none; }
.gw-link { color: var(--accent); text-decoration: none; }
.gw-link:hover { text-decoration: underline; }
.gw-status {
  font-size: 11px; padding: 1px 8px; border-radius: 10px;
  background: var(--surface);
}
.gw-status.ok { background: var(--success-bg); color: var(--success); }
.gw-status.muted { background: var(--surface); color: var(--text-3); }

.sub-tabs {
  display: flex; gap: 10px; padding: 4px 0;
  border-bottom: 1px solid var(--border-light);
}
.sub-tab {
  padding: 6px 12px; cursor: pointer; font-size: 13px; color: var(--text-2);
  border-bottom: 2px solid transparent;
}
.sub-tab.active { color: var(--accent); border-bottom-color: var(--accent); font-weight: 600; }

.pill {
  display: inline-block; padding: 1px 8px; border-radius: 10px; font-size: 11px;
  background: var(--surface); color: var(--text-2);
}
.pill.ok { background: var(--success-bg); color: var(--success); }
.pill.warn { background: var(--warning-bg); color: var(--warning); }
.pill.err { background: var(--danger-bg); color: var(--danger); }
.pill.muted { color: var(--text-3); }

.action-link {
  color: var(--accent); text-decoration: none; font-size: 13px; cursor: pointer;
}
.action-link:hover { text-decoration: underline; }

.muted { color: var(--text-3); }
.mono { font-family: var(--font-num); }
.sm { font-size: 12px; }
.num { font-family: var(--font-num); }
.dim { color: var(--text-3); font-size: 11px; }
</style>

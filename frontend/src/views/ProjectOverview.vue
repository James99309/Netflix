<!--
  ProjectOverview.vue — 项目总览 (2026-05-22 从 MyProject.vue 拆出)
  统计卡 + 项目信息 + 最近告警
-->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '项目总览' }]" />
      <div class="page-head">
        <p class="tip">
          查看项目整体运行情况, 含系统 / 网关 / 设备 / 人员 / 告警等核心指标。
        </p>
        <div class="page-meta muted sm">
          <span v-if="lastUpdated">更新于 {{ lastUpdated }}</span>
          <button class="ctrl ctrl-sm ctrl-ghost" @click="reloadAll" :disabled="loading">
            <RefreshCw :size="13" :class="{ spinning: loading }" /> 刷新
          </button>
        </div>
      </div>
    </template>

    <div class="panel">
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
          <router-link to="/alarm-center" class="action-link">查看全部 →</router-link>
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
  </PageLayout>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { api } from '../api'
import {
  RefreshCw, Server, Network, Radio, Users, AlertTriangle,
} from 'lucide-vue-next'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'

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
  return Date.now() - d.getTime() < 30_000
}

function unitName(id) {
  return units.value.find(u => u.id === id)?.name
}
function alarmStatusClass(s) {
  return {
    triggered: 'err',
    acknowledged: 'warn',
    processing: 'warn',
    resolved: 'ok',
    closed: 'ok',
    ignored: 'muted',
  }[s] || 'muted'
}
function alarmStatusLabel(s) {
  return {
    triggered: '未处理',
    acknowledged: '已确认',
    processing: '处理中',
    resolved: '已恢复',
    closed: '已关闭',
    ignored: '已忽略',
  }[s] || s || '—'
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
      api.get('/api/alarms?real_time=1&page_size=5').catch(() => ({ items: [] })),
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
  pollTimer = setInterval(reloadAll, 15000)
})
onUnmounted(() => { if (pollTimer) clearInterval(pollTimer) })
</script>

<style scoped>
.page-head {
  display: flex; justify-content: space-between; align-items: baseline;
  flex-wrap: wrap; gap: 8px; padding: 4px 0 8px;
}
.tip { color: var(--text-3); font-size: 13px; margin: 0; }
.page-meta { display: flex; align-items: center; gap: 12px; }
.page-meta .ctrl { padding: 4px 8px; }
.spinning { animation: spin 1s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

.panel { padding: 16px 24px; }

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
.center { text-align: center; }
</style>

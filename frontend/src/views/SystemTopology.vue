<!--
  SystemTopology.vue — 系统拓扑 (2026-05-22 从 MyProject.vue 拆出)
  系统 → 网关 → 设备 层级只读视图
-->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '系统拓扑' }]" />
      <div class="page-head">
        <p class="tip">
          本项目内 "系统 → 网关 → 设备" 的层级视图。此处只读, 维护动作请去系统管理页。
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
      <div v-if="!systems.length" class="muted center" style="padding:40px">
        尚未配置任何业务系统。到
        <router-link to="/gateways" class="action-link">系统管理 → 系统与网关</router-link>
        创建第一个系统。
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
  </PageLayout>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { api } from '../api'
import { RefreshCw, Server, Network, AlertTriangle } from 'lucide-vue-next'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'

const loading = ref(false)
const systems = ref([])
const gateways = ref([])
const devices = ref([])
const lastUpdated = ref('')

function parseTimeUtc(s) {
  if (!s) return null
  const hasTz = /[zZ]|[+-]\d{2}:?\d{2}$/.test(s)
  return new Date(hasTz ? s : s + 'Z')
}
function isOnline(gw) {
  const d = parseTimeUtc(gw.last_used_at)
  if (!d) return false
  return Date.now() - d.getTime() < 30_000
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
  return devices.value.filter(d => d.gateway_id === gatewayId)
}
const orphanGateways = computed(() => gateways.value.filter(g => !g.system_id))

async function reloadAll() {
  loading.value = true
  try {
    const [sysArr, edges, devRes] = await Promise.all([
      api.get('/api/systems').catch(() => []),
      api.get('/api/edges').catch(() => []),
      api.get('/api/devices?page_size=1000').catch(() => ({ items: [] })),
    ])
    systems.value = Array.isArray(sysArr) ? sysArr : (sysArr?.items || [])
    gateways.value = Array.isArray(edges) ? edges : (edges?.items || [])
    devices.value = devRes.items || (Array.isArray(devRes) ? devRes : [])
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

.action-link {
  color: var(--accent); text-decoration: none; font-size: 13px; cursor: pointer;
}
.action-link:hover { text-decoration: underline; }

.muted { color: var(--text-3); }
.mono { font-family: var(--font-num); }
.sm { font-size: 12px; }
.center { text-align: center; }
.dim { color: var(--text-3); font-size: 11px; }
</style>

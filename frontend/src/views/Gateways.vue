<!--
  网关列表 — G-010
  数据源: GET /api/edges (现有接口)
-->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '网关管理' }, { label: '网关列表' }]" />

      <div class="toolbar">
        <div class="filters">
          <span class="ctrl-wrap">
            <Search :size="14" class="ctrl-icon" />
            <input
              v-model="search"
              class="ctrl ctrl-with-icon"
              placeholder="搜索网关名称 / IP"
              style="width: 260px"
            />
          </span>

          <select class="ctrl" v-model="filters.project_id" title="按项目筛选">
            <option :value="''">项目：全部</option>
            <option v-for="p in projects" :key="p.id" :value="p.id">项目：{{ p.name }}</option>
          </select>

          <select class="ctrl" v-model="filters.status" title="按运行状态筛选">
            <option :value="''">运行状态：全部</option>
            <option value="online">运行状态：在线</option>
            <option value="unstable">运行状态：网络不稳</option>
            <option value="offline">运行状态：离线</option>
            <option value="unactivated">运行状态：未激活</option>
            <option value="pending_pairing">运行状态：等待配对</option>
          </select>

          <select class="ctrl" v-model="filters.enabled" title="按启用状态筛选">
            <option :value="''">启用状态：全部</option>
            <option value="enabled">启用状态：已启用</option>
            <option value="disabled">启用状态：已禁用</option>
          </select>

          <button class="ctrl ctrl-ghost" @click="reload" title="重新从服务器拉取数据">
            <Search :size="14" />
            搜索
          </button>

          <button class="ctrl ctrl-ghost" @click="clearFilters" title="清空所有搜索/筛选条件">
            <X :size="14" />
            清空条件
          </button>
        </div>

        <div style="display:flex; gap:8px">
          <button class="ctrl ctrl-ghost" @click="thresholdsDrawerVisible = true" title="配置在线/心跳慢/离线阈值">
            <Sliders :size="14" /> 状态阈值
          </button>
          <button class="ctrl ctrl-primary" @click="pairingDrawerVisible = true">
            <Plus :size="14" /> 新增网关
          </button>
        </div>
      </div>
    </template>

    <div class="table-wrap">
      <table v-data-table="'gateways'" class="t">
        <thead>
          <tr>
            <th class="col-idx">#</th>
            <th class="col-gw-name">网关名称</th>
            <th class="col-project">所属项目</th>
            <th class="col-ip">IP</th>
            <th class="col-enabled">启用状态</th>
            <th class="col-runtime">运行状态</th>
            <th class="col-num">驱动数</th>
            <th class="col-drv-status">驱动状态</th>
            <th class="col-heartbeat">最近心跳</th>
            <th class="col-ops">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="loading">
            <td colspan="10" class="muted center">加载中...</td>
          </tr>
          <tr v-else-if="pagedItems.length === 0">
            <td colspan="10" class="muted center">暂无网关</td>
          </tr>
          <tr v-for="(g, i) in pagedItems" :key="g.id">
            <td class="col-idx mono">{{ (page - 1) * pageSize + i + 1 }}</td>
            <td class="col-name">
              <router-link :to="'/gateways/' + g.id" class="name-link">{{ g.name }}</router-link>
            </td>
            <td>{{ projectName(g.project_id) || '—' }}</td>
            <td class="mono">{{ isPending(g) ? '—' : (g.last_used_ip || '—') }}</td>
            <td>
              <span v-if="isPending(g)" class="badge badge-muted">—</span>
              <span v-else-if="g.enabled" class="badge badge-ok">已启用</span>
              <span v-else class="badge badge-muted">已禁用</span>
            </td>
            <td>
              <template v-if="isPending(g)">
                <span class="badge badge-warn">等待配对</span>
                <span class="muted" style="font-size:12px; margin-left:6px">剩 {{ countdown(pendingCode(g)) }}</span>
              </template>
              <template v-else>
                <span class="status-dot" :class="statusClass(runtimeStatus(g))"></span>
                {{ statusLabel(runtimeStatus(g)) }}
              </template>
            </td>
            <td class="mono col-num">{{ g.targets.length }}</td>
            <td>
              <span v-if="g.targets.length === 0" class="muted">—</span>
              <span v-else-if="driverStatus(g) === 'all_running'" class="badge badge-ok">全部运行</span>
              <span v-else-if="driverStatus(g) === 'partial_issue'" class="badge badge-warn">部分异常</span>
              <span v-else-if="driverStatus(g) === 'all_stopped'" class="badge badge-err">全部停止</span>
              <span v-else class="badge badge-muted">混合</span>
            </td>
            <td class="mono">{{ isPending(g) ? '—' : fmtTime(g.last_used_at) }}</td>
            <td class="col-ops">
              <router-link :to="'/gateways/' + g.id" class="ctrl ctrl-sm ctrl-ghost">
                <Eye :size="14" /> 详情
              </router-link>
              <button class="ctrl ctrl-sm ctrl-danger" @click="deleteGateway(g)">
                <Trash2 :size="14" /> 删除
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- 吸底分页 -->
    <template #bottom>
      <NfPagination
        :total="filtered.length"
        :page="page"
        :page-size="pageSize"
        :page-sizes="[10, 20, 50]"
        @update:page="v => page = v"
        @update:page-size="v => { pageSize = v; page = 1 }"
      />
    </template>

    <!-- 新增网关(配对码) -->
    <GatewayPairingDrawer
      v-model:visible="pairingDrawerVisible"
      :projects="projects"
      @created="reload"
    />

    <!-- 状态阈值设置 -->
    <StatusThresholdsDrawer
      v-model:visible="thresholdsDrawerVisible"
      @saved="loadThresholds"
    />
  </PageLayout>
</template>

<script setup>
import { ref, reactive, computed, watch, onMounted, onUnmounted } from 'vue'
import { api } from '../api'
import { Plus, Search, Eye, X, Trash2, Sliders } from 'lucide-vue-next'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'
import NfPagination from '../components/NfPagination.vue'
import GatewayPairingDrawer from '../components/GatewayPairingDrawer.vue'
import StatusThresholdsDrawer from '../components/StatusThresholdsDrawer.vue'

const loading = ref(true)
const gateways = ref([])
const projects = ref([])
const pairingCodes = ref([])  // pending pairing codes, 用于在列表中显示"等待配对"状态
const search = ref('')
const filters = reactive({ status: '', project_id: '', enabled: '' })
const page = ref(1)
const pageSize = ref(10)

const pairingDrawerVisible = ref(false)
const thresholdsDrawerVisible = ref(false)

// G-014 状态阈值 (从后端拉, 默认兜底) — 周期制
const thresholds = reactive({
  heartbeat_period_sec: 3,
  unstable_threshold_sec: 9,       // 3 × 3
  offline_threshold_sec: 30,       // 10 × 3
  long_offline_threshold_sec: 180, // 60 × 3
})
async function loadThresholds() {
  try {
    const cfg = await api.get('/api/admin/gateway-status-config')
    thresholds.heartbeat_period_sec = cfg.heartbeat_period_sec
    thresholds.unstable_threshold_sec = cfg.unstable_threshold_sec
    thresholds.offline_threshold_sec = cfg.offline_threshold_sec
    thresholds.long_offline_threshold_sec = cfg.long_offline_threshold_sec
  } catch (e) { /* 用默认 */ }
}

// 每秒 tick 一次让倒计时实时刷新
const clockNow = ref(Date.now())
setInterval(() => { clockNow.value = Date.now() }, 1000)

async function reload() {
  loading.value = true
  try {
    const [edges, projs, codes] = await Promise.all([
      api.get('/api/edges'),
      api.get('/api/projects').catch(() => []),
      api.get('/api/admin/pairing-codes').catch(() => ({ items: [] })),
    ])
    gateways.value = Array.isArray(edges) ? edges : (edges?.items || [])
    projects.value = Array.isArray(projs) ? projs : (projs?.items || [])
    pairingCodes.value = codes.items || []
  } catch (e) {
    console.error('reload gateways failed', e)
    gateways.value = []
  } finally {
    loading.value = false
  }
}

// 找该网关对应的 pending 配对码 (status=pending, 未兑换/未撤销/未过期)
function pendingCode(g) {
  return pairingCodes.value.find(
    c => c.claimed_sa_id === g.id && c.status === 'pending'
  )
}
function isPending(g) {
  return !!pendingCode(g)
}

function countdown(pc) {
  if (!pc?.expires_at) return '—'
  const exp = parseTimeUtc(pc.expires_at)?.getTime() || 0
  const left = Math.max(0, Math.floor((exp - clockNow.value) / 1000))
  const m = Math.floor(left / 60), s = left % 60
  return `${m}:${String(s).padStart(2, '0')}`
}

async function deleteGateway(g) {
  const pending = isPending(g)
  const msg = pending
    ? `确定删除网关 "${g.name}"？\n\n此网关尚未配对,删除将同时作废对应的配对码。`
    : `确定删除网关 "${g.name}"？\n\n此操作会:\n- 删除网关记录\n- 撤销所有驱动指派\n- 不可恢复`
  if (!confirm(msg)) return
  try {
    await api.delete(`/api/admin/service-accounts/${g.id}`)
    await reload()
  } catch (e) {
    alert('删除失败: ' + (e.message || '未知错误'))
  }
}

function clearFilters() {
  search.value = ''
  filters.status = ''
  filters.project_id = ''
  filters.enabled = ''
}

function projectName(id) {
  const p = projects.value.find(x => x.id === id)
  return p ? p.name : null
}

function parseTimeUtc(s) {
  if (!s) return null
  const hasTz = /[zZ]|[+-]\d{2}:?\d{2}$/.test(s)
  return new Date(hasTz ? s : s + 'Z')
}

function fmtTime(s) {
  const d = parseTimeUtc(s)
  if (!d) return '—'
  return d.toLocaleString('zh-CN', { hour12: false })
}

function runtimeStatus(g) {
  if (isPending(g)) return 'pending_pairing'
  const d = parseTimeUtc(g.last_used_at)
  if (!d) return 'unactivated'
  // 使用 clockNow.value (每秒刷新) 让模板随心跳滴答重新计算 runtimeStatus
  const ageSec = Math.floor((clockNow.value - d.getTime()) / 1000)
  if (ageSec < thresholds.unstable_threshold_sec) return 'online'
  if (ageSec < thresholds.offline_threshold_sec) return 'unstable'
  if (ageSec < thresholds.long_offline_threshold_sec) return 'offline'
  return 'offline_long'
}

function statusLabel(s) {
  return {
    online: '在线',
    unstable: '网络不稳',
    offline: '离线',
    offline_long: '长时间离线',
    unactivated: '未激活',
    pending_pairing: '等待配对',
  }[s] || s
}

function statusClass(s) {
  return {
    online: 'ok',
    unstable: 'warn',
    offline: 'warn2',
    offline_long: 'err',
    unactivated: 'muted',
    pending_pairing: 'warn',
  }[s] || 'muted'
}

function driverStatus(g) {
  if (g.targets.length === 0) return 'none'
  const running = g.targets.filter(t => ['running', 'active'].includes(t.status)).length
  const stopped = g.targets.filter(t => ['stopped'].includes(t.status)).length
  const issue = g.targets.filter(t => ['failed', 'port_conflict', 'rolled_back'].includes(t.status)).length
  if (running === g.targets.length) return 'all_running'
  if (stopped === g.targets.length) return 'all_stopped'
  if (issue > 0) return 'partial_issue'
  return 'mixed'
}

const filtered = computed(() => {
  const q = search.value.trim().toLowerCase()
  return gateways.value.filter(g => {
    if (q) {
      const hay = `${g.name} ${g.last_used_ip || ''}`.toLowerCase()
      if (!hay.includes(q)) return false
    }
    if (filters.status) {
      const s = runtimeStatus(g)
      if (filters.status === 'online' && s !== 'online') return false
      if (filters.status === 'unstable' && s !== 'unstable') return false
      if (filters.status === 'offline' && s !== 'offline' && s !== 'offline_long') return false
      if (filters.status === 'unactivated' && s !== 'unactivated') return false
      if (filters.status === 'pending_pairing' && s !== 'pending_pairing') return false
    }
    if (filters.project_id && g.project_id !== filters.project_id) return false
    // 待配对网关既非"已启用"也非"已禁用",任一过滤都把它排除
    if (filters.enabled === 'enabled' && (!g.enabled || isPending(g))) return false
    if (filters.enabled === 'disabled' && (g.enabled || isPending(g))) return false
    return true
  })
})

// 分页切片
const pagedItems = computed(() => {
  const start = (page.value - 1) * pageSize.value
  return filtered.value.slice(start, start + pageSize.value)
})

// 筛选变化时回到第 1 页
watch(filtered, () => {
  const maxPage = Math.max(1, Math.ceil(filtered.value.length / pageSize.value))
  if (page.value > maxPage) page.value = maxPage
})

// 5 秒轮询 last_used_at, 保证状态跟实际心跳同步 (心跳周期默认 3s, 5s 轮询足够)
let pollTimer = null
onMounted(() => {
  loadThresholds()
  reload()
  pollTimer = setInterval(reload, 5000)
})
onUnmounted(() => { if (pollTimer) clearInterval(pollTimer) })
</script>

<style scoped>
.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-top: 8px;
  flex-wrap: wrap;
}
.filters {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 1;
  flex-wrap: wrap;
}

.table-wrap {
  overflow: auto;
  background: var(--bg);
}
.t {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
  table-layout: auto; /* H.7+ spec */
}
.t thead th {
  background: var(--surface);
  position: sticky;
  top: 0;
  padding: 10px 12px;
  text-align: left;
  font-weight: 600;
  border-bottom: 1px solid var(--border);
  color: var(--text-2);
  white-space: nowrap;
}
.t tbody td {
  padding: 10px 12px;
  border-bottom: 1px solid var(--border);
  vertical-align: middle;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* 列宽 (合计 100%) */
.col-idx { width: 48px; }
.col-gw-name { width: 190px; }
.col-project { width: 140px; }
.col-ip { width: 130px; }
.col-enabled { width: 90px; }
.col-runtime { width: 170px; }
.col-num { width: 70px; /* text-align 跟随表头 (默认 left) */ }
.col-drv-status { width: 110px; }
.col-heartbeat { width: 160px; }
.col-ops { width: 180px; }
.t tbody tr:hover {
  background: var(--surface);
}
.muted { color: var(--text-3); }
.center { text-align: center; }
.mono { font-family: monospace; }
.col-idx { color: var(--text-3); }
.col-name { font-weight: 500; }

/* 可点击链接 - 统一蓝色系(与行业习惯一致) */
.name-link {
  color: #2563eb;
  text-decoration: none;
  font-weight: 500;
}
.name-link:hover {
  color: #1d4ed8;
  text-decoration: underline;
}
.name-link-pending {
  color: var(--text-3); font-weight: 500; font-style: italic;
}
.pairing-code {
  font-size: 13px; font-weight: 600; color: #6366f1;
  margin-left: 8px; letter-spacing: 1px;
}
.col-ops { white-space: nowrap; }
.col-ops .ctrl { margin-right: 4px; }
.ctrl-danger {
  background: transparent; color: var(--danger);
  border: 1px solid transparent;
}
.ctrl-danger:hover {
  background: var(--danger-bg); border-color: var(--danger);
}

/* 状态点/徽章 */
.status-dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-right: 6px;
  vertical-align: middle;
}
.status-dot.ok { background: #22c55e; }
.status-dot.warn { background: #eab308; }
.status-dot.warn2 { background: #f97316; }
.status-dot.err { background: #ef4444; }
.status-dot.muted { background: var(--text-3); }

.badge {
  display: inline-block;
  padding: 2px 8px;
  font-size: 12px;
  border-radius: 4px;
  font-weight: 500;
  margin-left: 6px;
}
.badge-ok { background: rgba(34, 197, 94, 0.15); color: #16a34a; }
.badge-warn { background: rgba(245, 158, 11, 0.15); color: #d97706; }
.badge-err { background: rgba(239, 68, 68, 0.15); color: #dc2626; }
.badge-muted { background: var(--surface); color: var(--text-3); }

.ctrl-sm {
  font-size: 12px;
  padding: 4px 8px;
  height: auto;
}

.ctrl-wrap {
  position: relative;
  display: inline-block;
}
.ctrl-icon {
  position: absolute;
  left: 10px;
  top: 50%;
  transform: translateY(-50%);
  color: var(--text-3);
  pointer-events: none;
}
.ctrl-with-icon {
  padding-left: 30px;
}

/* 对话框 */
.dialog-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.4);
  display: flex; align-items: center; justify-content: center; z-index: 500;
}
.dialog {
  background: var(--bg);
  border-radius: 8px;
  width: 520px;
  max-width: 90vw;
  max-height: 90vh;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.dialog-header {
  padding: 16px 20px;
  border-bottom: 1px solid var(--border);
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.dialog-header h3 {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
}
.dialog-close {
  background: transparent;
  border: none;
  cursor: pointer;
  color: var(--text-3);
  padding: 4px;
  border-radius: 4px;
}
.dialog-close:hover {
  background: var(--surface);
  color: var(--text);
}
.dialog-body {
  padding: 20px;
  overflow: auto;
}
.dialog-footer {
  padding: 12px 20px;
  border-top: 1px solid var(--border);
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}
.tip {
  background: var(--surface);
  padding: 10px 12px;
  border-radius: 6px;
  font-size: 13px;
  color: var(--text-2);
  margin: 0 0 16px 0;
  line-height: 1.6;
}
.field {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-bottom: 16px;
}
.field label {
  font-size: 13px;
  color: var(--text-2);
  font-weight: 500;
}
.ctrl-full {
  width: 100%;
}
.result {
  margin-top: 8px;
  padding: 12px;
  background: rgba(34, 197, 94, 0.08);
  border: 1px solid rgba(34, 197, 94, 0.3);
  border-radius: 6px;
}
.success-msg {
  color: #16a34a;
  font-weight: 500;
  font-size: 13px;
  margin-bottom: 8px;
}
.key-box {
  display: flex;
  align-items: center;
  gap: 8px;
  background: var(--bg);
  padding: 8px 10px;
  border-radius: 4px;
  border: 1px solid var(--border);
}
.key-box code {
  flex: 1;
  font-family: monospace;
  font-size: 12px;
  word-break: break-all;
}
</style>

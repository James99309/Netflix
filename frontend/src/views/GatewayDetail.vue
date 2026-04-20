<!--
  网关详情 — G-010
  Tab: 基本信息 ✓ / 驱动 ✓ / 告警 (占位) / 通信日志 (占位) / 系统信息 (占位)
-->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="breadcrumbs" />

      <div class="header-bar" v-if="gateway">
        <div class="header-main">
          <h2 class="h-title">{{ gateway.name }}</h2>
          <span class="status-dot" :class="statusClass(runtimeStatus(gateway))"></span>
          <span class="status-text">{{ statusLabel(runtimeStatus(gateway)) }}</span>
          <span v-if="!gateway.enabled" class="badge badge-muted">已禁用</span>
        </div>
        <div class="header-actions">
          <button class="ctrl ctrl-ghost" @click="reload" title="刷新">
            <RotateCcw :size="14" />
            刷新
          </button>
          <button v-if="gateway.enabled" class="ctrl ctrl-ghost" @click="toggleEnabled(false)" title="禁用网关（禁用后云端会拒绝该网关认证）">
            <PowerOff :size="14" />
            禁用
          </button>
          <button v-else class="ctrl ctrl-primary" @click="toggleEnabled(true)" title="启用网关">
            <Power :size="14" />
            启用
          </button>
          <button class="ctrl ctrl-ghost" :disabled="true" title="重启网关容器（待 G-013 网关 Web 管理接口支持）">
            <RefreshCw :size="14" />
            重启 (开发中)
          </button>
        </div>
      </div>

      <div class="tabs-bar">
        <div
          v-for="tab in tabs"
          :key="tab.key"
          class="tab"
          :class="{ active: activeTab === tab.key }"
          @click="activeTab = tab.key"
        >
          {{ tab.label }}
          <span v-if="tab.disabled" class="muted tab-sub">(开发中)</span>
        </div>
      </div>
    </template>

    <div v-if="loading" class="center muted" style="padding: 40px">加载中...</div>
    <div v-else-if="!gateway" class="center muted" style="padding: 40px">网关不存在</div>

    <!-- Tab 1: 基本信息 -->
    <div v-else-if="activeTab === 'basic'" class="panel">
      <div class="info-section">
        <h3 class="section-title">身份信息</h3>
        <div class="info-grid">
          <div class="info-item">
            <span class="info-label">网关 ID</span>
            <span class="info-value mono">{{ gateway.id }}</span>
          </div>
          <div class="info-item">
            <span class="info-label">网关名称</span>
            <span class="info-value">{{ gateway.name }}</span>
          </div>
          <div class="info-item">
            <span class="info-label">所属项目</span>
            <span class="info-value">{{ projectName(gateway.project_id) || '—' }}</span>
          </div>
          <div class="info-item">
            <span class="info-label">角色</span>
            <span class="info-value mono">{{ gateway.role }}</span>
          </div>
        </div>
      </div>

      <div class="info-section">
        <h3 class="section-title">运行状态</h3>
        <div class="info-grid">
          <div class="info-item">
            <span class="info-label">运行状态</span>
            <span class="info-value">
              <span class="status-dot" :class="statusClass(runtimeStatus(gateway))"></span>
              {{ statusLabel(runtimeStatus(gateway)) }}
            </span>
          </div>
          <div class="info-item">
            <span class="info-label">启用状态</span>
            <span class="info-value">
              <span v-if="gateway.enabled" class="badge badge-ok">已启用</span>
              <span v-else class="badge badge-muted">已禁用</span>
            </span>
          </div>
          <div class="info-item">
            <span class="info-label">最近心跳时间</span>
            <span class="info-value mono">{{ fmtTime(gateway.last_used_at) }}</span>
          </div>
          <div class="info-item">
            <span class="info-label">最近来源 IP</span>
            <span class="info-value mono">{{ gateway.last_used_ip || '—' }}</span>
          </div>
        </div>
      </div>

      <div class="info-section">
        <h3 class="section-title">驱动摘要</h3>
        <div class="info-grid">
          <div class="info-item">
            <span class="info-label">指派驱动数</span>
            <span class="info-value mono">{{ gateway.targets.length }}</span>
          </div>
          <div class="info-item">
            <span class="info-label">驱动汇总状态</span>
            <span class="info-value">
              <span v-if="gateway.targets.length === 0" class="muted">—</span>
              <span v-else-if="driverStatusAgg === 'all_running'" class="badge badge-ok">全部运行</span>
              <span v-else-if="driverStatusAgg === 'partial_issue'" class="badge badge-warn">部分异常</span>
              <span v-else-if="driverStatusAgg === 'all_stopped'" class="badge badge-err">全部停止</span>
              <span v-else class="badge badge-muted">混合</span>
            </span>
          </div>
        </div>
      </div>
    </div>

    <!-- Tab 2: 驱动列表 -->
    <div v-else-if="activeTab === 'drivers'" class="panel">
      <div v-if="gateway.targets.length === 0" class="center muted" style="padding: 40px">
        该网关暂无指派驱动
      </div>
      <table v-else class="t">
        <thead>
          <tr>
            <th class="col-idx">#</th>
            <th>驱动名称</th>
            <th>期望版本</th>
            <th>当前版本</th>
            <th>状态</th>
            <th>端口</th>
            <th>错误信息</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(t, i) in gateway.targets" :key="t.id">
            <td class="col-idx mono">{{ i + 1 }}</td>
            <td class="col-name mono">{{ t.driver_name }}</td>
            <td class="mono">{{ t.desired_version || '—' }}</td>
            <td class="mono">{{ t.applied_version || '—' }}</td>
            <td>
              <span class="status-dot" :class="driverStatusClass(t.status)"></span>
              {{ driverStatusLabel(t.status) }}
            </td>
            <td class="mono">{{ t.applied_spring_port || '—' }}</td>
            <td class="muted err-cell">{{ t.last_error || '—' }}</td>
            <td>
              <span class="muted" style="font-size: 12px">启停操作 (开发中)</span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Tab 3/4/5: 占位 -->
    <div v-else-if="activeTab === 'alarms'" class="panel center muted" style="padding: 40px">
      告警 Tab 开发中 (将展示活跃告警 + 历史告警)
    </div>
    <div v-else-if="activeTab === 'commlog'" class="panel center muted" style="padding: 40px">
      通信日志 Tab 开发中 (将复用 CommLogPanel 组件，按本网关过滤)
    </div>
    <div v-else-if="activeTab === 'system'" class="panel center muted" style="padding: 40px">
      系统信息 Tab 开发中 (依赖 G-013 网关侧上报自身健康)
    </div>
  </PageLayout>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '../api'
import { RotateCcw, Power, PowerOff, RefreshCw } from 'lucide-vue-next'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'

const route = useRoute()
const saId = computed(() => Number(route.params.id))

const loading = ref(true)
const gateway = ref(null)
const projects = ref([])
const activeTab = ref('basic')

const tabs = [
  { key: 'basic', label: '基本信息' },
  { key: 'drivers', label: '驱动' },
  { key: 'alarms', label: '告警', disabled: true },
  { key: 'commlog', label: '通信日志', disabled: true },
  { key: 'system', label: '系统信息', disabled: true },
]

const breadcrumbs = computed(() => [
  { label: 'NetFlex', to: '/' },
  { label: '网关管理' },
  { label: '网关列表', to: '/gateways' },
  { label: gateway.value?.name || `网关 #${saId.value}` },
])

async function reload() {
  loading.value = true
  try {
    const [edges, projs] = await Promise.all([
      api.get('/api/edges'),
      api.get('/api/projects').catch(() => []),
    ])
    const all = Array.isArray(edges) ? edges : (edges?.items || [])
    gateway.value = all.find(g => g.id === saId.value) || null
    projects.value = Array.isArray(projs) ? projs : (projs?.items || [])
  } catch (e) {
    console.error('reload gateway failed', e)
    gateway.value = null
  } finally {
    loading.value = false
  }
}

async function toggleEnabled(enabled) {
  if (!gateway.value) return
  const action = enabled ? '启用' : '禁用'
  if (!confirm(`确定要${action}网关 "${gateway.value.name}" 吗？${!enabled ? '\n禁用后云端会拒绝该网关的所有 API 请求。' : ''}`)) return
  try {
    await api.request?.(`/api/admin/service-accounts/${gateway.value.id}`, {
      method: 'PATCH',
      body: JSON.stringify({ enabled }),
    })
    // 因为 api 客户端没显式导出 PATCH，我们用 fetch 直接实现
    await reload()
  } catch (e) {
    // 回退方案：直接 fetch
    try {
      const token = localStorage.getItem('netflex_token')
      const resp = await fetch(`/api/admin/service-accounts/${gateway.value.id}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
        body: JSON.stringify({ enabled }),
      })
      if (!resp.ok) {
        const err = await resp.json().catch(() => ({}))
        throw new Error(err.error || '请求失败')
      }
      await reload()
    } catch (err) {
      alert(`${action}失败：${err.message}`)
    }
  }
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
  const d = parseTimeUtc(g.last_used_at)
  if (!d) return 'unactivated'
  const ageMs = Date.now() - d.getTime()
  if (ageMs < 3 * 60 * 1000) return 'online'
  if (ageMs < 180 * 60 * 1000) return 'offline'
  return 'offline_long'
}

function statusLabel(s) {
  return {
    online: '在线',
    offline: '离线',
    offline_long: '长时间离线',
    unactivated: '未激活',
  }[s] || s
}

function statusClass(s) {
  return {
    online: 'ok',
    offline: 'warn',
    offline_long: 'err',
    unactivated: 'muted',
  }[s] || 'muted'
}

function driverStatusLabel(s) {
  return {
    pending: '待装',
    installed: '已安装',
    running: '运行中',
    active: '运行中',
    starting: '启动中',
    downloading: '下载中',
    installing: '安装中',
    failed: '失败',
    port_conflict: '端口冲突',
    rolled_back: '已回滚',
    stopped: '已停用',
  }[s] || s
}

function driverStatusClass(s) {
  if (['running', 'active', 'installed'].includes(s)) return 'ok'
  if (['failed', 'port_conflict', 'rolled_back'].includes(s)) return 'err'
  if (['pending', 'starting', 'downloading', 'installing'].includes(s)) return 'warn'
  return 'muted'
}

const driverStatusAgg = computed(() => {
  if (!gateway.value || gateway.value.targets.length === 0) return 'none'
  const ts = gateway.value.targets
  const running = ts.filter(t => ['running', 'active'].includes(t.status)).length
  const stopped = ts.filter(t => ['stopped'].includes(t.status)).length
  const issue = ts.filter(t => ['failed', 'port_conflict', 'rolled_back'].includes(t.status)).length
  if (running === ts.length) return 'all_running'
  if (stopped === ts.length) return 'all_stopped'
  if (issue > 0) return 'partial_issue'
  return 'mixed'
})

onMounted(reload)
</script>

<style scoped>
/* 顶部页头 */
.header-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 0 8px 0;
  border-bottom: 1px solid var(--border);
  gap: 12px;
  flex-wrap: wrap;
}
.header-main {
  display: flex;
  align-items: center;
  gap: 12px;
}
.h-title {
  font-size: 18px;
  font-weight: 600;
  margin: 0;
  color: var(--text);
}
.status-text {
  font-size: 13px;
  color: var(--text-2);
}
.header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* Tabs */
.tabs-bar {
  display: flex;
  gap: 0;
  border-bottom: 1px solid var(--border);
  margin-top: 8px;
}
.tab {
  padding: 10px 16px;
  cursor: pointer;
  border-bottom: 2px solid transparent;
  color: var(--text-2);
  font-size: 13px;
  font-weight: 500;
  user-select: none;
}
.tab:hover {
  color: var(--text);
}
.tab.active {
  color: var(--text);
  border-bottom-color: var(--accent);
}
.tab-sub { font-size: 12px; }

/* 内容面板 */
.panel {
  padding: 20px;
}

/* 分组信息卡片（字体大小统一） */
.info-section {
  margin-bottom: 24px;
}
.section-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--text);
  margin: 0 0 12px 0;
  padding-bottom: 6px;
  border-bottom: 1px solid var(--border);
}
.info-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 16px 24px;
}
.info-item {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 13px;
  min-height: 28px;
}
.info-label {
  color: var(--text-3);
  min-width: 100px;
  flex-shrink: 0;
  font-weight: 400;
}
.info-value {
  color: var(--text);
  font-weight: 500;
  word-break: break-all;
}

/* 表格 */
.t {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}
.t thead th {
  background: var(--surface);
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
}
.t tbody tr:hover { background: var(--surface); }
.col-idx { width: 48px; color: var(--text-3); }
.col-name { font-weight: 500; }

.muted { color: var(--text-3); }
.center { text-align: center; }
.mono { font-family: monospace; }
.err-cell { max-width: 300px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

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
.status-dot.warn { background: #f59e0b; }
.status-dot.err { background: #ef4444; }
.status-dot.muted { background: var(--text-3); }

.badge {
  display: inline-block;
  padding: 2px 8px;
  font-size: 12px;
  border-radius: 4px;
  font-weight: 500;
}
.badge-ok { background: rgba(34, 197, 94, 0.15); color: #16a34a; }
.badge-warn { background: rgba(245, 158, 11, 0.15); color: #d97706; }
.badge-err { background: rgba(239, 68, 68, 0.15); color: #dc2626; }
.badge-muted { background: var(--surface); color: var(--text-3); }
</style>
